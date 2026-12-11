#!/usr/bin/env python3
"""Regenerate input/growth_form.csv, the growth form of each species in the build.

Reads the WCVP names file (wcvp_names.csv from the Kew bulk download, '|'
separated) and the species of the last build (labelled, every species the send
queue predicts, every top-1 prediction on a labelled frame, and every row of the page's species table), keeps every
species the file already has, and writes one row per species: tree, liana,
palm, shrub or unknown. Palms come from the family Arecaceae; climbers (liana,
climbing, scrambling, vine) are lianas. A free-standing "shrub or tree" is a
tree. A lifeform that is missing, mixed any other way or not listed below is
unknown, never guessed. A variety with no WCVP match takes its species' row.

input/growth_form_overrides.csv (species, growth_form, source) is applied last,
so a botanist's correction survives a rebuild; a species the build does not
have or a form not in the list stops the run. Lianas and unknowns also go to
input/growth_form_review.csv with the WCVP lifeform and the override source,
so a botanist can see why each got its form. Rows are never removed: a species
already in growth_form.csv stays even when a build no longer names it.

WCVP: Govaerts R (ed.). World Checklist of Vascular Plants, Royal Botanic
Gardens, Kew, https://doi.org/10.34885/egs6-cp24, CC BY 3.0 per its README.
The bulk file is not committed.

    python bin/build_growth_form.py path/to/wcvp_names.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPECIES_CSV = REPO / "build" / "tables" / "per_species_health.csv"
QUEUE_CSV = REPO / "build" / "tables" / "send_first_queue.csv"
OUT = REPO / "input" / "growth_form.csv"
REVIEW = REPO / "input" / "growth_form_review.csv"
OVERRIDES = REPO / "input" / "growth_form_overrides.csv"
FIELDS = ("species", "growth_form", "source")
REVIEW_FIELDS = (*FIELDS, "wcvp_lifeform", "override_source")
FORMS = ("tree", "liana", "palm", "shrub", "unknown")

CLIMBER = re.compile(r"\b(liana|climber|climbing|vine|scrambling)\b")
# WCVP writes a free-standing woody mix as exactly "shrub or tree" (17,948 accepted
# species); one with a prefix such as "hemiepiphytic" is not free-standing, so unknown.
EXACT = {"tree": "tree", "shrub": "shrub", "shrub or tree": "tree", "tree or shrub": "tree"}
INFRA = re.compile(r"\s+(?:var|subsp|f)\.\s.*$")


def growth_form(family: str, lifeform: str) -> str:
    """Palm by family, then climbers, then the exact tree/shrub terms, else unknown."""
    if family == "Arecaceae":
        return "palm"
    lifeform = lifeform.strip().lower()
    if CLIMBER.search(lifeform):
        return "liana"
    return EXACT.get(lifeform, "unknown")


def source(family: str, lifeform: str) -> str:
    wcvp = f"WCVP:{lifeform or '(none)'}"
    return f"family:Arecaceae;{wcvp}" if family == "Arecaceae" else wcvp


def species_of(name: str) -> str:
    """The binomial a variety or subspecies belongs to."""
    return INFRA.sub("", name)


def read_wcvp(path: Path, wanted: set[str]) -> dict[str, dict[str, str]]:
    """Accepted rows for the wanted lowercase names, by that name. The species of
    a wanted variety is wanted too, for the variety with no match of its own."""
    wanted = wanted | {species_of(n) for n in wanted}
    found: dict[str, dict[str, str]] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="|", quoting=csv.QUOTE_NONE):
            name = row["taxon_name"].lower()
            if (
                name in wanted
                and row["taxon_status"] == "Accepted"
                and row["taxon_rank"] in ("Species", "Variety", "Subspecies")
            ):
                found[name] = row
    return found


def rows_for(
    species: list[str], wcvp: dict[str, dict[str, str]]
) -> list[dict[str, str]]:
    out = []
    for name in species:
        rec = wcvp.get(name) or wcvp.get(species_of(name))
        if rec is None:
            out.append(
                {"species": name, "growth_form": "unknown", "source": "no WCVP match",
                 "wcvp_lifeform": "", "override_source": ""}
            )
            continue
        family, lifeform = rec["family"], rec["lifeform_description"]
        out.append(
            {
                "species": name,
                "growth_form": growth_form(family, lifeform),
                "source": source(family, lifeform)
                + ("" if name in wcvp else f";of {species_of(name)}"),
                "wcvp_lifeform": lifeform,
                "override_source": "",
            }
        )
    return out


def read_overrides(path: Path, species: list[str]) -> dict[str, dict[str, str]]:
    """The botanist's corrections by species. A name the build does not have, a
    form outside ``FORMS`` or a missing source stops the run: a correction that
    silently applies to nothing is worse than none."""
    with open(path, newline="", encoding="utf-8") as f:
        found = list(csv.DictReader(f))
    bad = [f"{r['species']!r}: unknown species" for r in found if r["species"] not in species]
    bad += [f"{r['species']!r}: growth form {r['growth_form']!r} is not one of {', '.join(FORMS)}"
            for r in found if r["growth_form"] not in FORMS]
    bad += [f"{r['species']!r}: no source" for r in found if not r["source"].strip()]
    if bad:
        sys.exit(f"{path}: " + "; ".join(bad))
    return {r["species"]: r for r in found}


def apply_overrides(rows: list[dict[str, str]], overrides: dict[str, dict[str, str]]) -> None:
    """Set the corrected form on each row, in place, keeping the WCVP text it replaced."""
    for r in rows:
        o = overrides.get(r["species"])
        if o:
            r["growth_form"] = o["growth_form"]
            r["source"] = f"override;{r['source']}"
            r["override_source"] = o["source"].strip()


def seed(health: Path, queue: Path | None, kept: Path | None = None,
         predicted: list[str] = ()) -> list[str]:
    """Species already in ``kept`` first, so a build scored on fewer labels drops
    none, then labelled species, then queue-predicted ones, then the top-1
    predictions on labelled frames (``predicted``) not already there."""
    names = []
    for path, col in ((kept, "species"), (health, "species"), (queue, "predicted_species")):
        if path is None:
            continue
        with open(path, newline="", encoding="utf-8") as f:
            names += [r[col] for r in csv.DictReader(f) if r[col]]
    return list(dict.fromkeys(names + list(predicted)))


def labelled_top1() -> list[str]:
    """Every species the model names first on a labelled frame, and every row the
    page's species table has (the corpus vocabulary, varieties included): the
    names the dashboard needs a growth form for."""
    sys.path.insert(0, str(REPO / "dashboard"))
    import health

    h = health.load_health()
    return sorted({r["ranked"][0][0] for r in h.sp_recs} | {d["species"] for d in h.per_species})


def write(path: Path, rows: list[dict[str, str]], fields=FIELDS) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wcvp_names", type=Path)
    ap.add_argument("--species", type=Path, default=SPECIES_CSV)
    ap.add_argument("--queue", type=Path, default=QUEUE_CSV, help="send queue whose predicted species are seeded too")
    ap.add_argument("--no-queue", action="store_true", help="seed from labelled species only")
    ap.add_argument("--no-predictions", action="store_true", help="skip the top-1 predictions on labelled frames")
    ap.add_argument("--overrides", type=Path, default=OVERRIDES)
    args = ap.parse_args(argv)
    species = seed(args.species, None if args.no_queue else args.queue, OUT if OUT.exists() else None,
                   [] if args.no_predictions else labelled_top1())
    if not species:
        sys.exit(f"no species in {args.species}")
    rows = rows_for(species, read_wcvp(args.wcvp_names, set(species)))
    if args.overrides.exists():
        apply_overrides(rows, read_overrides(args.overrides, species))
    write(OUT, rows)
    write(REVIEW, [r for r in rows if r["growth_form"] in ("liana", "unknown")], REVIEW_FIELDS)
    for r in rows:
        if r["source"] == "no WCVP match":
            print(f"no WCVP match: {r['species']}", file=sys.stderr)
    counts = {
        g: sum(r["growth_form"] == g for r in rows)
        for g in sorted({r["growth_form"] for r in rows})
    }
    print(f"{len(rows)} species: {counts}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
