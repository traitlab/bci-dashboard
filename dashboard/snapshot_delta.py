"""Then and now: what the last labelling export changed.

Every page reports the latest state. The refresh manifest (``manifest.py``) keeps
one line per Labelbox export, and this compares the last two: new labelled
frames, new species, the species whose count moved, and the test top-1 with the
frame count behind it. It also keeps the last few lines as a short history.

A pair of lines scored against other reference labels is not compared on top-1:
a change across it is the labels', not the model's. ``reference.break_sentence``
names the break.

Read with the standard library only, like everything under dashboard/.
"""

from __future__ import annotations

import csv
import re
from datetime import date

HISTORY_RUNS = 8
# Build dates are free text on the command line ("2026-08-25-test" in the tests),
# and a model version starts with its date, so only a leading date is read.
DATE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def _date(text: str):
    m = DATE_RE.match(text or "")
    try:
        return date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


STALE_DAYS = 14
# A DJI file name carries the capture time: DJI_<YYYYMMDDhhmmss>_...
PHOTO_DATE_RE = re.compile(r"DJI_(\d{4})(\d{2})(\d{2})\d{6}_")


def _newest(days):
    return max((d for d in days if d), default=None)


def freshness(photo_keys, label_dates_csv: str, built: str) -> list[dict]:
    """Newest photo and newest label in the snapshot, and whether each is older
    than STALE_DAYS on the build date. A date that cannot be found is stale: a
    stalled feed and an unrecorded one look the same on the page.

    Photos are dated by capture, read off the frame names. Labels are dated by
    the ``gt_label_dates.csv`` sidecar (when the botanist drew), absent until
    ``gt_from_export.py`` has written it.
    """
    found = (PHOTO_DATE_RE.search(k) for k in photo_keys)
    photo = _newest(f"{m[1]}-{m[2]}-{m[3]}" for m in found if m)
    try:
        with open(label_dates_csv, newline="", encoding="utf-8") as f:
            label = _newest(r["labelled_at"][:10] for r in csv.DictReader(f))
    except OSError:
        label = None
    now = _date(built)
    out = []
    for what, newest in (("photo", photo), ("label", label)):
        then = _date(newest)
        age = (now - then).days if then and now else None
        out.append({"what": what, "newest": newest, "age": age,
                    "stale": then is None or (age is not None and age > STALE_DAYS)})
    return out


def model_age_words(version: str, built: str) -> str | None:
    """How old the model was on the build date, in whole months, or None when
    either date cannot be read or the model is dated after the build."""
    then, now = _date(version), _date(built)
    if then is None or now is None or then > now:
        return None
    months = (now.year - then.year) * 12 + now.month - then.month - (now.day < then.day)
    if months < 1:
        return "under a month old"
    return f"{months} month{'' if months == 1 else 's'} old"


def rate(n: int, k: int):
    """Right first guesses over labelled frames, None with no frames."""
    return k / n if n else None


def rate_changes(prev: dict, cur: dict):
    """Per species in both lines, whose labelled frames or right first guesses
    moved: ``(species, n_before, k_before, n_now, k_now)``, biggest change in
    the rate first, a species with no rate on either side last. None when either
    line did not record right first guesses, or the lines were scored against
    other reference labels (the change would be the labels', not the model's)."""
    kb, ka = prev.get("species_correct"), cur.get("species_correct")
    if kb is None or ka is None or prev.get("reference") != cur.get("reference"):
        return None
    nb, na = prev["species_counts"], cur["species_counts"]
    rows = [(sp, nb[sp], kb[sp], na[sp], ka[sp]) for sp in sorted(set(nb) & set(na) & set(kb) & set(ka))
            if (nb[sp], kb[sp]) != (na[sp], ka[sp])]

    def change(r):
        a, b = rate(r[1], r[2]), rate(r[3], r[4])
        return None if a is None or b is None else b - a
    rows.sort(key=lambda r: (change(r) is None, -abs(change(r) or 0), r[0]))
    return rows


def diff(prev: dict, cur: dict) -> dict:
    """What changed from manifest line ``prev`` to the later line ``cur``."""
    before, after = prev["species_counts"], cur["species_counts"]
    moved = [(sp, before.get(sp, 0), after.get(sp, 0))
             for sp in sorted(set(before) | set(after))
             if before.get(sp, 0) != after.get(sp, 0)]
    # Biggest gain first, then biggest loss, so the rows that matter lead.
    moved.sort(key=lambda m: (-(m[2] - m[1]), m[0]))
    crossed = ((prev.get("reference"), cur.get("reference"))
               if prev.get("reference") != cur.get("reference") else None)
    top1 = (None if crossed or prev["test_top1"] is None or cur["test_top1"] is None
            else cur["test_top1"] - prev["test_top1"])
    return {
        "prev": prev, "cur": cur,
        "new_labelled": cur["labelled"] - prev["labelled"],
        "new_frames": cur["frames"] - prev["frames"],
        "new_species": [(sp, after[sp]) for sp in sorted(set(after) - set(before))],
        "lost_species": sorted(set(before) - set(after)),
        "moved": moved,
        "rate_changes": rate_changes(prev, cur),
        "top1_delta": top1,
        "crossed": crossed,
        "version_changed": ((prev["model_version"], cur["model_version"])
                            if prev["model_version"] != cur["model_version"] else None),
    }


def compute(lines: list[dict]) -> dict:
    """``lines`` are manifest lines. ``diff`` is None until there are two, and
    ``runs`` is the last HISTORY_RUNS, newest first. Order is by export, not by
    file position."""
    lines = sorted(lines, key=lambda e: e["export"])
    return {"runs": lines[-HISTORY_RUNS:][::-1],
            "diff": diff(lines[-2], lines[-1]) if len(lines) >= 2 else None}
