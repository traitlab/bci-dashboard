#!/usr/bin/env python3
"""What to label next: the labelling team's own page.

Orders the unlabelled pool and says why that order is right. Thin on purpose:
the deliverable is ``send_batches.csv`` beside it, and the page exists so the
order can be argued with first. Accuracy reporting is ``build_external.py``.

    python3 dashboard/build_internal.py [--out PATH]

One page for every reader. What to send comes first and why comes after it,
closed. The commands that need the repository checked out sit in one closed
block for the labelling team, under the photos they send. A small redirect from
the retired label_queue_team.html is written beside the page.

Every number is recomputed from source, then cross-checked against the snapshot
CSVs; a mismatch aborts the build. It gates on the two send-queue CSVs.

One file that opens from file://.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import catalog_queue
import core as hc
import figures
import page as pg
import queues
import reference
from assets import esc, hero, more
from build_index import scope_byline
from queue_filters import next_batch_block, send_filters
from queue_panels import TEAM_BLOCK_ID, photo_links_note
from queues import BATCH_SIZE
from selection_panels import selection_complaint
from history import fail, verify_snapshot

OUT_NAME = "label_queue_dashboard.html"
TITLE = "BCI labelling: what to label next"

# Redirect from the retired team page to the team block on this page.
MOVED_NAME = "label_queue_team.html"


def redirect_stub() -> str:
    """The file left at ``MOVED_NAME``: a meta refresh, and a link for a
    browser that does not follow one."""
    to = f"{OUT_NAME}#{TEAM_BLOCK_ID}"
    return ("<!DOCTYPE html>\n"
            '<html lang="en"><head><meta charset="utf-8">'
            f'<meta http-equiv="refresh" content="0; url={to}">'
            f"<title>{TITLE}</title></head><body>"
            f'<p>This page has moved to <a href="{to}">{OUT_NAME}</a>.</p>'
            "</body></html>\n")


def build(h, *, generated, verify_dir, fallback_tag, available_pages=None):
    """The queue page: which photos to label next, and why that order.

    The review queue belongs to the model-health page, so it is not gated here.
    """
    c = figures.prepare(h, verify_dir=verify_dir, fallback_tag=fallback_tag)
    c.available_pages = pg.OPERATIONAL_PAGES | frozenset(available_pages or ())
    c.verify_dir = verify_dir  # the send CSVs the filter block embeds
    # The catalog batches, when catalog_batches.py wrote them into these tables,
    # replace the main pool's queue: its counts, its rows and its wording.
    catalog = catalog_queue.load(verify_dir)
    vars(c).update(catalog or {"catalog": None})

    # Before anything is rendered. This page's leading claim is that inside each
    # queue the photo least like anything labelled, or already ranked, comes
    # first, and that ordering is read from a file bin/refresh.sh does not
    # write. Missing, the loader falls back to confidence order without a word
    # and the sentence above becomes false. Refuse the build instead: nobody reads a page for the
    # ordering it quietly stopped using.
    # The catalog queue is not ordered by look, so neither gate applies to it.
    complaint = (not catalog and queues.novelty_complaint(hc.QUEUE_NOVELTY_CSV, c.n_ranked,
                                                          c.n_unlab))
    if complaint:
        fail(complaint)
    # Same refusal for the evidence beside the ordering: an audit or confound
    # file run against a different pool, or different labelled photos, from
    # the ones the ordering file names is stale evidence under a fresh order.
    complaint = not catalog and selection_complaint(
        c.selection_audit, c.selection_confound,
        queues.novelty_provenance(hc.QUEUE_NOVELTY_CSV))
    if complaint:
        fail(complaint)

    main_queue = {} if catalog else {"queue_counts": c.queue_counts,
                                     "n_no_answer": c.n_no_answer, "queue_keys": c.queue_keys}
    c.checks = verify_snapshot(
        verify_dir, per_species=c.per_species, buckets=c.buckets, bins_all=c.bins_all,
        never_all=c.never_all, unscoreable=c.unscoreable, strict_hits=c.strict1,
        scored_against=c.reference, populations=c.populations, scope=c.scope, **main_queue)
    if catalog:
        c.checks.append(catalog_queue.check(verify_dir))

    # Two counts and one line: the reasoning lives in the panels that state it.
    send_now = c.queue_counts.get("long_tail", 0) + c.queue_counts.get("low_conf_known", 0)
    # `c.n` is the species-level evaluation set the per-species statuses (and so
    # the queues) are measured on. The order inside a queue is anchored on the
    # labelled frames that have an embedding, a smaller and differently-selected
    # set. Both are named, each against its own work.
    prov = queues.novelty_provenance(hc.QUEUE_NOVELTY_CSV)
    anchors, unembedded = (0, 0) if catalog else (prov["anchors"], prov["unembedded"])
    anchor_clause = (f"&middot; {anchors:,} labelled frames with an embedding anchor the ranking "
                     if anchors else "")
    if anchors and unembedded:
        anchor_clause += f"({unembedded:,} more named frames have no embedding yet) "
    P = ['<h1>What to label next</h1>',
         f'<div class="subtitle">refreshed {esc(generated)} &middot; Labelbox labels merged {esc(c.snap_date)} &middot; '
         f'Pl@ntNet model {esc(c.tag)} '
         f'{anchor_clause}&middot; {c.n:,} frames scored against '
         f'{reference.WORDS[c.reference]} behind the species statuses that sort the '
         f'queues</div>',
         # Second, never first: build_index.build_stamp reads the first subtitle.
         scope_byline(verify_dir, c.available_pages),
         # The answer to "what do I send next" is the first thing on the page,
         # then the filters; the numbers behind it follow.
         photo_links_note(verify_dir),
         next_batch_block(c),
         send_filters(c),
         # Batch 1 leads, not the pool. A botanist works through a few hundred
         # a month, so leading with the pool prices the whole queue as the
         # next task and it is many months of them. The number a
         # reader can inspect is the first saved batch, regardless of send status.
         # Each card links the file its own number is counted off, so the reader
         # who wants the photos behind a headline takes them from the card. Batch
         # 1 is a batch, so it comes off send_batches.csv; the other two count
         # the pool in queue order, which is send_first_queue.csv.
         hero([("First saved batch", f"{c.n_batch1:,}", "photos in batch 1",
                "", "send_batches.csv"),
               # Every catalog photo is in a batch, so the batches are the work.
               ("Batches", f"{c.n_batches:,}", f"of at most {BATCH_SIZE} photos",
                "", "send_batches.csv") if catalog else
               ("Worth sending first", f"{send_now:,}", "unlabelled photos",
                "", "send_first_queue.csv"),
               ("Queued", f"{c.n_unlab:,}", "unlabelled photos",
                "", "send_first_queue.csv")], cls="wide",
              tile=f"{c.n_unlab:,} photos queued for labelling"),
         more("About the batch files and this saved queue",
              batches_note(c)
              + '<p class="note"><strong>This is a saved queue.</strong> It changes after '
                'labels, predictions or ranking data are refreshed. Reloading this '
                'browser page does not refresh the data. '
                'The pages do not update in real time. The site refreshes by itself every Tuesday and Friday (UTC), '
                'fetching new labels and ranking the queue again. '
                'Sending status is not recorded here. Check the batch in Labelbox '
                'before sending it.</p>'),
         pg.render(c, pg.CATALOG_PANELS if catalog else pg.INTERNAL_PANELS),
         pg.footer(c)]

    return pg.document(TITLE, "\n".join(P), current=OUT_NAME,
                       available=c.available_pages, merged=c.snap_date), c.checks


def batches_note(c):
    """Where the batches are, in words any reader can act on.

    It links the served copy of the file, which is the one that resolves from
    the site. The path in the repository and the column Labelbox is given are
    in the team block, ``queue_panels.DISPATCH``.
    """
    return (f'<p class="note"><strong>The prioritised batches are in '
            f'<a href="send_batches.csv">send_batches.csv</a>.</strong> '
            f'Send from that file: it holds {c.n_batches} batches of at most '
            f'{BATCH_SIZE} photos, {queues.GROUP_PHRASE[queues.GROUP_BY]}. '
            f'How Pl@ntNet scores against the labels is a separate page, '
            f'<a href="model_health_dashboard.html">Model health</a>.</p>')


def main() -> None:
    out = pg.run(__doc__, OUT_NAME, build)
    stub = os.path.join(os.path.dirname(os.path.abspath(out)), MOVED_NAME)
    with open(stub, "w", encoding="utf-8") as f:
        f.write(redirect_stub())
    print(f"  wrote     {stub}  (redirect to {OUT_NAME}#{TEAM_BLOCK_ID})")


if __name__ == "__main__":
    main()
