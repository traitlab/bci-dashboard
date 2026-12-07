"""Two panels fed by the sibling tool bci-crown-ops: the crowns to label next
(``label_queue.csv``) and the share of the island's crowns named wrong
(``audit_estimate.csv``). Each is absent when its file is, so a checkout without
that tool builds as before. Standard library only."""

from __future__ import annotations

import csv
import math
import os

import core as hc
from assets import cap, esc, panel, table

DIR = os.path.join(hc.BASE, "crown_ops")
SHOWN = 50
# The population every number in the second panel is counted over.
POPULATION = "unlabelled crowns of the whole-island map that a model run has guessed"


def _read(name):
    """The rows of ``name`` under ``DIR``, or None when the file is not there."""
    try:
        with open(os.path.join(DIR, name), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return None


def _num(x):
    """A float, or None for an empty or NaN cell."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _pct(x) -> str:
    return f"{100 * x:.0f}%"


def _count(x) -> str:
    v = _num(x)
    return "-" if v is None else f"{v:,.0f}"


def p_crown_queue(c):
    """The first rows of the crown label queue, most likely wrong first."""
    rows = _read("label_queue.csv")
    # a queue written before bci-crown-ops ranked by expected error has no such column
    if not rows or "expected_error" not in rows[0]:
        return ""
    n = len(rows)
    out = []
    for r in sorted(rows, key=lambda r: int(r["rank"]))[:SHOWN]:
        k = round(float(r["disagreement"]) * int(r["n_runs"]))
        out.append([r["rank"], esc(r["tree_id"]), esc(r["pred_sp6"] or r.get("top1_name", "")), f"{k} of {r['n_runs']}",
                    _pct(float(r["expected_error"])), f"{float(r['confidence']):.2f}"])
    note = (f'<p class="note">The file has {n:,} crowns; the first {min(n, SHOWN)} are shown. '
            "The crowns whose guess is most likely wrong come first. Likely wrong is the share "
            "of already labelled crowns with the same number of model runs and the same "
            "disagreement between runs whose guess was wrong.</p>")
    return panel("Crowns to label next",
                 "<b>Which crowns to label next.</b> Work down the list from the top.",
                 note + table([("Rank", True), ("Tree", False), ("Guessed species", False),
                               ("Runs that differ", True), ("Such guesses are wrong", True),
                               ("Model confidence", True)], out),
                 anchor="crowns-to-label-next")


def p_crown_audit(c):
    """The share of the island's crowns named wrong, from a random audit batch."""
    rows = _read("audit_estimate.csv")
    if not rows:
        return ""
    last = rows[-1]
    rate, lo, hi = _num(last["rate"]), _num(last["lo"]), _num(last["hi"])
    if rate is None:
        lead = (f"The batch of {_count(last['queued'])} crowns is drawn and {_count(last['n'])} "
                "are labelled so far. The estimate appears when every band has a labelled crown.")
    else:
        lead = (f"About {_pct(rate)} of the island's unlabelled crowns are named wrong "
                f"(95% interval {_pct(lo)} to {_pct(hi)}), from {_count(last['n'])} randomly "
                "drawn crowns that the lab labelled.")
    out = []
    for r in rows:
        r_, l_, h_ = _num(r["rate"]), _num(r["lo"]), _num(r["hi"])
        share = "-" if r_ is None else f"{_pct(r_)} ({_pct(l_)} to {_pct(h_)})"
        out.append([esc(cap(r["group"].removeprefix("audit, "))), _count(r["crowns"]), _count(r["queued"]), _count(r["n"]),
                    _count(r["errors"]), share])
    note = (f'<p class="note">Counted over the {POPULATION}, and labelled crowns drawn at random '
            "within three bands of how much the model runs differ. A crown the labeller cannot "
            "name is left out, which assumes such crowns are wrong as often as the others in "
            "their band.</p>")
    return panel("Share of the island's crowns named wrong",
                 f"<b>How often a model guess is wrong.</b> {lead}",
                 note + table([("Band", False), ("Crowns it stands for", True), ("Drawn", True),
                               ("Labelled", True), ("Wrong", True),
                               ("Share wrong, with 95% interval", True)], out),
                 anchor="share-of-the-islands-crowns-named-wrong")
