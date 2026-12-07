#!/usr/bin/env python3
"""How Pl@ntNet does against the labels: the page that leaves the lab.

For people outside the labelling team: how well Pl@ntNet names BCI drone
close-ups, per species, and what the ceilings on that number are. What to label
next is ``build_internal.py``.

    python3 dashboard/build_external.py [--out PATH]

Every number is recomputed from source, then cross-checked against the snapshot
CSVs; a mismatch aborts the build. It gates only on the CSVs behind a number it
prints, so not on the send queue.

One file that opens from file://.
"""

from __future__ import annotations

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import core as hc
import figures
import landing
import manifest
import page as pg
import snapshot_delta
from assets import esc
from build_index import scope_byline
from history import fail, verify_snapshot

OUT_NAME = "model_health_dashboard.html"
TITLE = "How well does Pl@ntNet name BCI trees?"


def build(h, *, generated, verify_dir, fallback_tag, available_pages=None):
    """The model-health page: how well Pl@ntNet names the trees, and what that
    number does not cover.

    Every figure is checked against the snapshot CSVs before any HTML is written.
    """
    c = figures.prepare(h, verify_dir=verify_dir, fallback_tag=fallback_tag)
    c.available_pages = pg.OPERATIONAL_PAGES | frozenset(available_pages or ())

    # Four claims on this page come off files bin/refresh.sh does not write:
    # what would help each species, why each review pair differs, the
    # plausible-name sweep and the species-richness line. A file that is
    # missing, or computed from a ground truth other than today's, is refused
    # by name rather than rendered as if current. Same rule as the queue page.
    for msg in c.assessment_complaints:
        fail(msg)

    # No send queue printed here, so none gated on. The review queue is.
    c.checks = verify_snapshot(
        verify_dir, per_species=c.per_species, buckets=c.buckets, bins_all=c.bins_all,
        never_all=c.never_all, unscoreable=c.unscoreable, strict_hits=c.strict1,
        review_counts=c.review_counts, limits=c.limits,
        review_mechanisms=c.review_mechanisms, reject_sweep=c.reject_sweep,
        held_out=c.held_out,
        flight_holdout=c.flight_holdout,
        scored_against=c.reference, populations=c.populations, scope=c.scope,
        confused=c.confused)

    # What the last export changed, off the refresh manifest. Here and not in
    # figures.prepare because the manifest is a refresh artifact, not a table.
    c.generated = generated
    c.changes = snapshot_delta.compute(manifest.read(hc.MANIFEST))
    # Graded frames stop at the last evaluation flight; the catalog shows new uploads.
    keys = [r["global_key"] for r in h.split_rows]
    try:
        with open(hc.CATALOG_INPUT_CSV, newline="", encoding="utf-8") as f:
            keys += [r["global_key"] for r in csv.DictReader(f)]
    except OSError:
        pass
    c.freshness = snapshot_delta.freshness(keys, hc.GT_LABEL_DATES_CSV, generated)

    # The first screen is landing.py: the rates, the correction they are read
    # against, the species by status, and the review list. Everything that
    # qualifies them is a panel below.
    P = [f'<h1>{esc(TITLE)}</h1>',
         (f'<div class="subtitle">refreshed {esc(generated)} &middot; Labelbox labels merged {esc(c.snap_date)} &middot; '
          f'Pl@ntNet model {esc(c.tag)}</div>'),
         scope_byline(verify_dir, c.available_pages),
         landing.landing(c)]
    P.append(pg.render(c, pg.EXTERNAL_PANELS))
    P.append(pg.footer(c))

    return pg.document(TITLE, "\n".join(P), current=OUT_NAME,
                       available=c.available_pages, merged=c.snap_date), c.checks


def main() -> None:
    pg.run(__doc__, OUT_NAME, build)


if __name__ == "__main__":
    main()
