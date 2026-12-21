"""Growth form per species (input/growth_form.csv): the column on per_species_health.csv
and the send file, the accuracy panel on the model-health page, and the split of wrong
top predictions into tree-vs-liana pairs and the rest. Standard library only."""

from __future__ import annotations

import csv
import os
import sys
from collections import defaultdict

import crop_overlap
from assets import esc, panel, pctf, table
from core import GT_KEY_PREFIX, MIN_CROP_COVERAGE, REPO, coverage_split, ratio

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
    n: defaultdict[str, list] = defaultdict(lambda: [0, 0, set()])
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
    A pair with an unknown form on either side is not one, so the count is a lower bound."""
    return {forms.get(r["gt"], UNKNOWN), forms.get(r["ranked"][0][0], UNKNOWN)} == TREE_LIANA


def direction(r, forms) -> str:
    """Which of the two the botanist labelled, for a tree-and-liana frame, else ''."""
    if not tree_liana(r, forms):
        return ""
    label = forms.get(r["gt"], UNKNOWN)
    return f"label is the {label}, prediction the {'liana' if label == 'tree' else 'tree'}"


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
    n_unknown = sum(UNKNOWN in (forms.get(r["gt"], UNKNOWN), forms.get(r["ranked"][0][0], UNKNOWN))
                    for r in wrong)
    n_same = sum(UNKNOWN != forms.get(r["gt"], UNKNOWN) == forms.get(r["ranked"][0][0], UNKNOWN)
                 for r in wrong)
    kept = [r for r in recs if not tree_liana(r, forms)]
    macro, n_sp = _macro(recs)
    macro_kept, n_sp_kept = _macro(kept)
    return {"n": len(recs), "n_species": n_sp, "n_correct": len(recs) - len(wrong),
            "n_wrong": len(wrong), "n_tree_liana": n_tl, "n_same_form": n_same,
            "n_other_form": len(wrong) - n_tl - n_same, "n_unknown_form": n_unknown,
            "n_kept": len(kept), "n_species_kept": n_sp_kept,
            "macro_top1": macro, "macro_top1_kept": macro_kept}


def split(sp_recs, forms) -> dict:
    """``disagreement`` over every frame labelled to a species and over those whose
    crop shows the labelled plant, so the gated and ungated sides sit together."""
    return {"all": disagreement(sp_recs, forms),
            "gated": disagreement(coverage_split(sp_recs)[0], forms)}


def _kept(d) -> str:
    """The rates with the tree-and-liana frames out. A species whose every frame is
    one has none left, which is why the species count falls."""
    return (f'{pctf(d["macro_top1_kept"])} per species ({d["n_species_kept"]} of '
            f'{d["n_species"]} species, the rest having no other frame) and '
            f'{pctf(ratio(d["n_correct"], d["n_kept"]))} per frame ({d["n_kept"]:,} frames)')


CROP_WORDS = (f"the centre crop is at least {MIN_CROP_COVERAGE:.0%} covered by the labelled "
              f"plant and that plant is the largest thing outlined in it")


def headline_note(c) -> str:
    """The landing line under the rates: how many of their errors are a tree and a
    liana, and the rates with those frames left out, gated beside ungated."""
    a, g = c.growth_split["all"], c.growth_split["gated"]
    if not a["n_tree_liana"]:
        return ""
    return (f'<p class="note"><b>{a["n_tree_liana"]:,} of the {a["n_wrong"]:,} wrong top '
            f'predictions are a tree and a liana</b>, one labelled and the other predicted, '
            f'over {a["n"]:,} frames. A botanist who looked at some of these close-ups found two plants '
            f"in the frame, a tree and a liana growing on it, so both names can be right. The "
            f"rates above count them as errors; leaving them out, top-1 is {_kept(a)}. On frames where "
            f'{CROP_WORDS}, {g["n_tree_liana"]:,} of {g["n_wrong"]:,} wrong top predictions are '
            f'a tree and a liana, over {g["n"]:,} frames. Leaving those out, top-1 on those frames is '
            f'{_kept(g)}. A pair with an unknown growth form on either side is not counted, so '
            f'the tree-and-liana count is a lower bound: {a["n_unknown_form"]:,} wrong top '
            f'predictions have an unknown form on one side or both '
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
        ("&nbsp;&nbsp;&nbsp;&nbsp;of which an unknown form on either side", lambda d: f'{d["n_unknown_form"]:,}'),
        ("Top-1 per species, tree-and-liana counted wrong",
         lambda d: f'{pctf(d["macro_top1"])} of {d["n_species"]} species'),
        ("Top-1 per species, tree-and-liana frames left out",
         lambda d: f'{pctf(d["macro_top1_kept"])} of {d["n_species_kept"]} species'),
        ("Top-1 per frame, tree-and-liana counted wrong",
         lambda d: f'{pctf(ratio(d["n_correct"], d["n"]))} of {d["n"]:,}'),
        ("Top-1 per frame, tree-and-liana frames left out",
         lambda d: f'{pctf(ratio(d["n_correct"], d["n_kept"]))} of {d["n_kept"]:,}'))]
    return (f'<p class="note"><b>Wrong top predictions by growth form.</b> A tree and a '
            f"liana means the label is one and the prediction the other, either way round. "
            f"A botanist who looked at some of these close-ups found two plants in the frame, a tree "
            f"and a liana growing on it, so both names can be right. Same growth form is "
            f"tree for tree, liana for liana or palm for palm; other is any other mix or a "
            f"form not known. A pair with an unknown form on either side is not counted as a "
            f"tree and a liana, so that count is a lower bound. The left-out rows count "
            f"fewer species because a species whose every frame is a tree and a liana has "
            f"none left. The "
            f"right-hand column keeps frames where {CROP_WORDS}.</p>"
            + table([("Count or rate", False), ("Every labelled frame", True),
                     ("Crop shows the labelled plant", True)], rows))


def boxed_taxa(canon, path=None):
    """global key -> the distinct canonical names boxed on that frame in the
    export, or None when the file is missing."""
    path = path or crop_overlap.EXPORT_BOXES_CSV
    if not os.path.exists(path):
        return None
    return {GT_KEY_PREFIX + k: {canon(b[4]) for b in v}
            for k, v in crop_overlap._read_boxes(path).items()}


def any_boxed(recs, forms, boxed) -> dict:
    """Top prediction against every taxon boxed on the frame. A single-taxon frame is
    scored by its label alone, since its box can be a name a later review superseded;
    a mixed frame also hits when the prediction is any of its boxed taxa."""
    d = dict.fromkeys(("n_boxed", "n_single", "single_hit", "n_mixed", "mixed_hit",
                       "mixed_any", "gained_tl", "single_box_only"), 0)
    d["n"] = len(recs)
    for r in recs:
        names = boxed and boxed.get(r["global_key"])
        if not names:
            continue
        top = r["ranked"][0][0]
        hit = top == r["gt"]
        d["n_boxed"] += 1
        if len(names) == 1:
            d["n_single"] += 1
            d["single_hit"] += hit
            d["single_box_only"] += not hit and top in names
        else:
            d["n_mixed"] += 1
            d["mixed_hit"] += hit
            d["mixed_any"] += hit or top in names
            d["gained_tl"] += not hit and top in names and tree_liana(r, forms)
    return d


def boxes_split(sp_recs, forms, boxed) -> dict:
    """``any_boxed`` over every labelled frame and over the gated ones."""
    return {"all": any_boxed(sp_recs, forms, boxed),
            "gated": any_boxed(coverage_split(sp_recs)[0], forms, boxed)}


def _rate(k, n) -> str:
    return f"{pctf(ratio(k, n))} of {n:,}"


def _boxes_table(s) -> str:
    """Every labelled frame beside the gated frames, one row per count or rate."""
    a, g = s["all"], s["gated"]
    rows = [[label, f(a), f(g)] for label, f in (
        ("Frames with boxes", lambda d: f'{d["n_boxed"]:,} of {d["n"]:,}'),
        ("Frames without boxes in the export", lambda d: f'{d["n"] - d["n_boxed"]:,}'),
        ("Single-taxon frames, top-1 on the label", lambda d: _rate(d["single_hit"], d["n_single"])),
        ("Mixed frames, top-1 on the label", lambda d: _rate(d["mixed_hit"], d["n_mixed"])),
        ("Mixed frames, top-1 on any boxed taxon", lambda d: _rate(d["mixed_any"], d["n_mixed"])),
        ("&nbsp;&nbsp;mixed frames gained that are a tree and a liana",
         lambda d: f'{d["gained_tl"]:,} of {d["mixed_any"] - d["mixed_hit"]:,}'),
        ("Single-taxon frames where the prediction matches the box, not the label",
         lambda d: f'{d["single_box_only"]:,}'))]
    return ('<p class="note"><b>Against every boxed taxon.</b> A botanist draws one box per plant '
            "but the label is the largest taxon, so a model that names the smaller plant is "
            "counted wrong. On a mixed frame, with two or more boxed taxa, a top prediction "
            "that names any of them also counts here. A single-taxon frame is scored on its "
            "label alone: its box can carry a name a later review replaced. The strict rates "
            "above are unchanged.</p>"
            + table([("Count or rate", False), ("Every labelled frame", True),
                     ("Crop shows the labelled plant", True)], rows))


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
                "population; a growth form with few says little. Growth form is from the World "
                "Checklist of Vascular Plants (WCVP), with shrub or tree counted as tree and "
                "corrections from a list a botanist can review; it is unknown where WCVP is "
                "missing or mixed any other way.</p>"
                + table([("Growth form", False), ("Species", True), ("Frames labelled to a species", True),
                         ("Frames with the top prediction right", True), ("Share right", True)], out, source=NAME)
                + _split_table(c.growth_split)
                + (_boxes_table(c.boxes_split) if c.boxes_split["all"]["n_boxed"] else
                   '<p class="note">No frame scored here has boxes in the export, so '
                   "there is no score against every boxed taxon.</p>"))
    return panel("By growth form",
                 "<b>Which kinds of plant the model gets right.</b> Labelled frames and the "
                 "top-prediction rate for each growth form.",
                 body, anchor="by-growth-form")
