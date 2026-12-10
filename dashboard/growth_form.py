"""Growth form per species (input/growth_form.csv): the column on per_species_health.csv
and the send file, the accuracy panel on the model-health page, and the split of wrong
top predictions into tree-vs-liana pairs and the rest. Standard library only."""

from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

from assets import esc, panel, pctf, table
from core import MIN_CROP_COVERAGE, REPO, coverage_split, ratio

PATH = os.path.join(REPO, "input", "growth_form.csv")
NAME = "per_species_health.csv"
UNKNOWN = "unknown"
ORDER = ("tree", "liana", "palm", "shrub", "herb", UNKNOWN)
TREE_LIANA = frozenset(("tree", "liana"))


def load(path=None) -> dict[str, str]:
    with open(path or PATH, newline="", encoding="utf-8") as f:
        return {r["species"]: r["growth_form"] for r in csv.DictReader(f)}


def attach(per_species, forms=None) -> list[str]:
    """Set ``growth_form`` on every species row. A species the file lacks reads
    ``unknown`` and is named on stderr, so a new label does not stop the weekly
    refresh; returns those species."""
    forms = load() if forms is None else forms
    missing = [d["species"] for d in per_species if d["species"] not in forms]
    if missing:
        print(f"growth_form.csv has no row for {len(missing)} species, shown as {UNKNOWN}: "
              f"{', '.join(missing)}. Run bin/build_growth_form.py.", file=sys.stderr)
    for d in per_species:
        d["growth_form"] = forms.get(d["species"], UNKNOWN)
    return missing


def rows(sp_recs, forms: dict[str, str]) -> list[dict]:
    """One row per growth form over the frames labelled to a species, the same
    population as ``mission_scope.rows``: frames, those whose top prediction is the
    label, and the species they cover."""
    n = defaultdict(lambda: [0, 0, set()])
    for r in sp_recs:
        c = n[forms.get(r["gt"], UNKNOWN)]
        c[0] += 1
        c[1] += r["ranked"][0][0] == r["gt"]
        c[2].add(r["gt"])
    return [{"growth_form": g, "n_scored": n[g][0], "n_correct_top1": n[g][1],
             "n_species": len(n[g][2])}
            for g in sorted(n, key=lambda g: (ORDER.index(g) if g in ORDER else len(ORDER), g))]


def tree_liana(r, forms) -> bool:
    """The label and the top prediction are a tree and a liana, either way round.
    On a close-up that is most often a liana over the labelled crown, two plants
    in one photo, not a misidentification."""
    return {forms.get(r["gt"], UNKNOWN), forms.get(r["ranked"][0][0], UNKNOWN)} == TREE_LIANA


def _macro(recs):
    """(top-1 averaged over the labelled species, how many species)."""
    by = defaultdict(list)
    for r in recs:
        by[r["gt"]].append(r["ranked"][0][0] == r["gt"])
    return (sum(sum(v) / len(v) for v in by.values()) / len(by) if by else None), len(by)


def disagreement(recs, forms) -> dict:
    """Wrong top predictions over ``recs`` split by the growth forms of label and
    prediction, and top-1 with the tree-vs-liana frames counted and left out."""
    wrong = [r for r in recs if r["ranked"][0][0] != r["gt"]]
    n_tl = sum(tree_liana(r, forms) for r in wrong)
    n_same = sum(UNKNOWN != forms.get(r["gt"], UNKNOWN) == forms.get(r["ranked"][0][0], UNKNOWN)
                 for r in wrong)
    kept = [r for r in recs if not tree_liana(r, forms)]
    macro, n_sp = _macro(recs)
    macro_kept, n_sp_kept = _macro(kept)
    return {"n": len(recs), "n_species": n_sp, "n_correct": len(recs) - len(wrong),
            "n_wrong": len(wrong), "n_tree_liana": n_tl, "n_same_form": n_same,
            "n_other_form": len(wrong) - n_tl - n_same,
            "n_kept": len(kept), "n_species_kept": n_sp_kept,
            "macro_top1": macro, "macro_top1_kept": macro_kept}


def split(sp_recs, forms) -> dict:
    """``disagreement`` over every frame labelled to a species and over those whose
    crop shows the labelled tree, so the gated and ungated sides sit together."""
    return {"all": disagreement(sp_recs, forms),
            "gated": disagreement(coverage_split(sp_recs)[0], forms)}


def _kept(d) -> str:
    return (f'{pctf(d["macro_top1_kept"])} per species ({d["n_species_kept"]} species) and '
            f'{pctf(ratio(d["n_correct"], d["n_kept"]))} per frame ({d["n_kept"]:,} frames)')


def headline_note(c) -> str:
    """The landing line under the rates: how many of their errors are tree-vs-liana
    pairs, and the rates with those frames left out, gated beside ungated."""
    a, g = c.growth_split["all"], c.growth_split["gated"]
    if not a["n_tree_liana"]:
        return ""
    return (f'<p class="note"><b>{a["n_tree_liana"]:,} of the {a["n_wrong"]:,} wrong top '
            f'predictions pair a tree with a liana</b>, over {a["n"]:,} frames, most often two '
            f"plants in one close-up rather than a misidentification. The rates above count "
            f"them as errors; leaving them out, top-1 is {_kept(a)}. Where the crop shows the "
            f'labelled tree, it is {g["n_tree_liana"]:,} of {g["n_wrong"]:,} over {g["n"]:,} '
            f"frames. Leaving those out, top-1 there is {_kept(g)} "
            f'(<a href="#by-growth-form">by growth form</a>).</p>')


def _split_table(s) -> str:
    """Every labelled frame beside the gated frames, one row per count or rate."""
    a, g = s["all"], s["gated"]
    rows = [[label, f(a), f(g)] for label, f in (
        ("Frames labelled to a species", lambda d: f'{d["n"]:,}'),
        ("Top prediction wrong", lambda d: f'{d["n_wrong"]:,}'),
        ("&nbsp;&nbsp;a tree and a liana", lambda d: f'{d["n_tree_liana"]:,}'),
        ("&nbsp;&nbsp;the same growth form", lambda d: f'{d["n_same_form"]:,}'),
        ("&nbsp;&nbsp;other or unknown growth form", lambda d: f'{d["n_other_form"]:,}'),
        ("Top-1 per species, tree-vs-liana counted wrong",
         lambda d: f'{pctf(d["macro_top1"])} of {d["n_species"]} species'),
        ("Top-1 per species, tree-vs-liana frames left out",
         lambda d: f'{pctf(d["macro_top1_kept"])} of {d["n_species_kept"]} species'),
        ("Top-1 per frame, tree-vs-liana counted wrong",
         lambda d: f'{pctf(ratio(d["n_correct"], d["n"]))} of {d["n"]:,}'),
        ("Top-1 per frame, tree-vs-liana frames left out",
         lambda d: f'{pctf(ratio(d["n_correct"], d["n_kept"]))} of {d["n_kept"]:,}'))]
    return (f'<p class="note"><b>Wrong top predictions by growth form.</b> A tree and a '
            f"liana, either way round, most often means two plants in one close-up rather "
            f"than a model error. Same growth form is tree for tree, liana for liana or palm "
            f"for palm; other is any other mix or a form not known. The right-hand column "
            f"keeps frames whose centre crop is at least {MIN_CROP_COVERAGE:.2f} the labelled "
            f"tree.</p>"
            + table([("", False), ("Every labelled frame", True),
                     ("Crop shows the labelled tree", True)], rows))


def p_growth_form(c):
    """Labels and accuracy split by growth form."""
    if not c.growth_forms:
        body = '<p class="note">No frame is labelled to a species.</p>'
    else:
        out = []
        for r in c.growth_forms:
            rate = ratio(r["n_correct_top1"], r["n_scored"])
            out.append([esc(r["growth_form"]), f"{r['n_species']:,}", f"{r['n_scored']:,}",
                        f"{r['n_correct_top1']:,}", f"{pctf(rate)} of {r['n_scored']:,}"])
        body = ('<p class="note">Over the frames labelled to a species, the headline '
                "population; a growth form with few says little. Growth form is from WCVP "
                "(input/growth_form.csv), and unknown where it is mixed or missing.</p>"
                + table([("Growth form", False), ("Species", True), ("Labelled to a species", True),
                         ("Top prediction right", True), ("Rate", True)], out, source=NAME)
                + _split_table(c.growth_split))
    return panel("By growth form",
                 "<b>Which kinds of plant the model gets right.</b> Labelled frames and the "
                 "top-prediction rate for each growth form.",
                 body, anchor="by-growth-form")
