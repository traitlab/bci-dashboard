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
POPULATION = "unlabelled crowns of the whole-island map that a model run has predicted"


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


# The audit bands as bci-crown-ops names them, in reading order, and as the page says them.
BANDS = {"audit, under 0.4 of runs disagree": "Runs mostly agree (under 40% differ)",
         "audit, 0.4 to 0.6 disagree": "Runs split (40% to 60% differ)",
         "audit, over 0.6 disagree": "Runs mostly disagree (over 60% differ)",
         "all eligible crowns": "All bands together"}


def _species(r) -> str:
    """The predicted name in words, in italics unless it is a family."""
    name = esc(r.get("top1_name") or r["pred_sp6"])
    return name if name.endswith("aceae") else f'<span class="sp">{name}</span>'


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
    headers = [("Rank", True), ("Predicted species", False), ("Model runs that disagree", True),
               ("Chance the prediction is wrong", True), ("Model confidence", True), ("Tree ID", False)]
    out = []
    for r in sorted(rows, key=lambda r: int(r["rank"]))[:SHOWN]:
        k = round(float(r["disagreement"]) * int(r["n_runs"]))
        out.append([r["rank"], _species(r), f"{k} of {r['n_runs']}", _pct(float(r["expected_error"])),
                    _pct(float(r["confidence"])), esc(r["tree_id"][:8])])
    # a column that says the same on every row is said once, above the table
    same = [i for i in (2, 3) if len(out) > 1 and len({row[i] for row in out}) == 1]
    said = {2: "{} model runs disagree on the name", 3: "the chance the prediction is wrong is {}"}
    once = (" For every crown shown, " + " and ".join(said[i].format(out[0][i]) for i in same) + "."
            if same else "")
    headers = [h for i, h in enumerate(headers) if i not in same]
    out = [[cell for i, cell in enumerate(row) if i not in same] for row in out]
    note = (f'<p class="note">The queue holds {n:,} crowns; the first {min(n, SHOWN)} are shown, '
            "the prediction most likely wrong first. "
            "The chance a prediction is wrong is how often already labelled crowns, with the same "
            "number of model runs and the same disagreement between them, had a wrong prediction. "
            "Model confidence is how sure the model is of the name it gave. Tree ID is the first "
            "8 characters of the crown's ID in the queue file.</p>")
    return panel("Crowns to label next",
                 f"<b>Which crowns to label next.</b> Work down the list from the top.{once}",
                 note + table(headers, out), anchor="crowns-to-label-next")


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
    order = {g: i for i, g in enumerate(BANDS)}
    # a band this page has no words for keeps its own name, above the total
    for r in sorted(rows, key=lambda r: order.get(r["group"], len(BANDS) - 1.5)):
        r_, l_, h_ = _num(r["rate"]), _num(r["lo"]), _num(r["hi"])
        share = "-" if r_ is None else f"{_pct(r_)} ({_pct(l_)} to {_pct(h_)})"
        band = BANDS.get(r["group"]) or cap(r["group"].removeprefix("audit, "))
        # no wrong count before a crown is labelled: 0 would read as "none wrong"
        out.append([esc(band), _count(r["crowns"]), _count(r["queued"]), _count(r["n"]),
                    _count(r["errors"]) if _num(r["n"]) else "-", share])
    note = (f'<p class="note">Counted over the {POPULATION}, and labelled crowns drawn at random '
            "within three bands of how much the model runs differ. A crown the labeller cannot "
            "name is left out, which assumes such crowns are wrong as often as the others in "
            "their band.</p>")
    return panel("Share of the island's crowns named wrong",
                 f"<b>How often a model prediction is wrong.</b> {lead}",
                 note + table([("How much the model runs differ", False),
                               ("Crowns on the island", True), ("Drawn for the audit", True),
                               ("Labelled so far", True), ("Named wrong", True),
                               ("Share wrong, with 95% interval", True)], out),
                 anchor="share-of-the-islands-crowns-named-wrong")
