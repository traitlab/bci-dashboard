"""The vocabulary every other module works in.

Input paths, thresholds, name normalisation, and the helpers that turn counts
into page strings. Deterministic. ``health.py`` joins those files
into one ``Health``; ``queues.py`` decides what to send a botanist next.
"""

from __future__ import annotations

import csv
import datetime as _dt
import glob
import json
import os
import re
import unicodedata
from collections import defaultdict
from urllib.parse import quote

# --- INPUT PATHS ---
# Derived from the checkout so a clone runs anywhere, each with an override:
#   BCI_DASHBOARD_REPO      checkout root            (default: one level up)
#   BCI_DASHBOARD_DATA      measurement inputs       (default: <repo>/data)
#   BCI_DASHBOARD_SNAPSHOTS dated snapshot store     (default: <repo>/snapshots)
#   BCI_DASHBOARD_TABLES    live measurement tables  (default: <repo>/build/tables)
#   BCI_WCVP_CACHE          WCVP resolution cache    (default: <repo>/data/wcvp_cache.json)
REPO = os.environ.get("BCI_DASHBOARD_REPO") or os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("BCI_DASHBOARD_DATA") or os.path.join(REPO, "data")

GT_CSV = os.path.join(BASE, "gt_dominant_taxon.csv")
# When each frame was labelled, written beside GT_CSV by gt_from_export.py.
GT_LABEL_DATES_CSV = os.path.join(BASE, "gt_label_dates.csv")
# The 2026 catalog pool: photos in Labelbox not yet sent for labelling.
CATALOG_INPUT_CSV = os.path.join(BASE, "predictions_catalog_2026", "input.csv")
# The reviewed-label ground truth ``labelling/gt_from_publication.py`` writes.
# Same two columns as GT_CSV plus ``label_source``, which splits the frames into
# two populations measure.py reports side by side and never pools silently: a
# frame whose label is the publication's reviewed name, and a frame no reviewed
# crown matched, which keeps its Labelbox label.
PUBLICATION_GT_CSV = os.path.join(BASE, "gt_publication_reviewed.csv")
LABEL_SOURCE_COLUMN = "label_source"
LABEL_SOURCE_REVIEWED = "publication_reviewed"
LABEL_SOURCE_UNREVIEWED = "labelbox_unreviewed"
# The Labelbox label a reviewed row replaced. The crown boxes were drawn and
# named in Labelbox, so this is the name the frame's own crown carries there.
LABELBOX_NAME_COLUMN = "labelbox_name"
# Every row of the file, both populations pooled. Only for a GT without the
# column, the Labelbox one, or for asking what the pooled number would be.
LABEL_SOURCE_ALL = "all"
# The BCI Raw Data Publication final list the reviewed labels are read from.
# Gitignored like the rest of data/; bin/refresh.sh refuses to run without it
# rather than publish a headline on the Labelbox labels it replaced.
PUBLICATION_WORKBOOK = os.path.join(BASE, "publication_final_list.xlsx")
# The published headline is scored on the reviewed population alone, and the
# unreviewed one is reported beside it. Until REFERENCE_SWITCHED_ON it was
# scored on every Labelbox label; a snapshot from before then carries no
# reference file and is read as that (see reference.py).
HEADLINE_LABEL_SOURCE = LABEL_SOURCE_REVIEWED
REFERENCE_SWITCHED_ON = "2026-09-29"
SPLITS_CSV = os.path.join(BASE, "splits.csv")
# One round_<N>.csv per round sent, written by labelling/dispatch_round.py. The
# queue drops what is in them: sent to Labelbox, not labelled yet.
LEDGER_DIR = os.path.join(REPO, "input", "rounds")
CACHE_DIR = os.path.join(BASE, "predictions", "cache")

# The flight holdout labelling/draw_holdout.py drew: whole flights, tracked and
# versioned under input/ because the pool it was drawn from moves. A frame it
# holds carries HOLDOUT_SPLIT in place of its splits.csv value, so every place
# that holds a split-tagged frame out of the queue holds these out as well and
# nothing that grades on `test` sees them.
HOLDOUT_VERSION = "v1"
HOLDOUT_CSV = os.path.join(REPO, "input", f"holdout_{HOLDOUT_VERSION}.csv")
HOLDOUT_SPLIT = "holdout"
HOLDOUT_HELD_ROLE = "held"

# global_key -> how unlike the labelled frames a photo looks, from
# labelling/rank_queue.py. Orders the send-first queue inside each queue.
# Optional: absent, every frame ties and the order falls back to confidence.
QUEUE_NOVELTY_CSV = os.path.join(BASE, "next_batch", "queue_novelty.csv")
# Two more files the same ranker writes on request: whether this order finds
# rare species faster than random on the labelled frames, and whether "looks
# new" survives holding the site or the export batch fixed. Read by the queue
# page's evidence panel; absent on a fresh clone, and the panel says so.
SELECTION_AUDIT_JSON = os.path.join(BASE, "next_batch", "selection_audit.json")
SELECTION_CONFOUND_JSON = os.path.join(BASE, "next_batch", "selection_confound.json")

# The two curves the queue page draws, both written by labelling/rank_queue.py
# and both optional: absent, the panel says the ordering has not been scored
# rather than drawing an empty pair of axes.
# How fast a directed order covers distinct species against a random one, scored
# on the labelled frames. Thinned to about 120 points, because the page is 620
# pixels wide and the curve never falls.
DISCOVERY_CURVE_CSV = os.path.join(BASE, "next_batch", "discovery_curve.csv")
# How unlike the labelled frames a photo looks, against its place in the queue,
# averaged over bins. Where it flattens, the ordering has stopped separating.
NOVELTY_CURVE_CSV = os.path.join(BASE, "next_batch", "novelty_curve.csv")

# The share of the ordered queue the page and labelling/rank_queue.py both call
# "the head". Written once, or the page could report a camera mix over a
# different slice than the run that produced the ordering.
QUEUE_HEAD_SHARE = 0.10

# Small centre crops of the frames at the head of each queue, from
# labelling/fetch_thumbs.py. They go into the page as data: URIs, so the page
# stays one file that fetches nothing. Optional in the same way.
THUMB_PX = 112
THUMB_DIR = os.path.join(BASE, "thumbs", str(THUMB_PX))
# How many frames from the head of each queue the page shows.
THUMBS_PER_QUEUE = 12

# global_key -> (data_row_id, project_id), from labelling/gt_from_export.py: the
# one offline source for a Labelbox deep link. Silent means the page says so.
DATA_ROW_IDS_CSV = os.path.join(BASE, "data_row_ids.csv")
LABELBOX_URL = "https://app.labelbox.com/projects/{project_id}/data-rows/{data_row_id}"
_LABELBOX_URL_RE = re.compile(
    r"https://app\.labelbox\.com/projects/([^/]+)/data-rows/([^/?#\s]+)")


def data_row_id(url: str) -> str:
    """The data row id inside a Labelbox deep link, or "" for no link.

    The one place a link is taken apart, beside the one that builds it, so the
    ``data_row_id`` column in the send CSVs cannot disagree with ``labelbox_url``.
    """
    m = _LABELBOX_URL_RE.fullmatch((url or "").strip())
    return m.group(2) if m else ""


# The read-only dataset inventory labelling/fetch_dataset.py pages. Every row
# migrated into the dispatch dataset kept the URL it had in the project it was
# labelled in, as ``metadata.original_labelbox_url``, so this file is a second,
# offline answer to "where does this frame open" and the only one that names the
# project the botanist's annotations actually live in.
DATASET_ROWS_JSONL = os.path.join(BASE, "dataset_rows.jsonl")

# The same page, run over the dispatch dataset rather than the 2024_bci one
# ``config.yaml`` points ``fetch_dataset.py`` at by default. It matters because
# it names its frames the way the pages do, so a frame no export has ever
# covered is still linkable from it:
#
#     python labelling/fetch_dataset.py --dataset-id cmn5chixy005u07846jctibv1 \
#         --out data/dataset_rows_combined.jsonl
#
# Both files are generated and gitignored. Whichever ones exist are read; an
# absent one costs coverage and nothing else.
DATASET_ROWS_COMBINED_JSONL = os.path.join(BASE, "dataset_rows_combined.jsonl")
LEGACY_INVENTORIES = (DATASET_ROWS_JSONL, DATASET_ROWS_COMBINED_JSONL)

# Which project a frame's link opens in. Two projects hold the same frame: the
# dispatch project ``config.yaml`` sends new work to, and the legacy project it
# was originally labelled in. A data row exists in both, so both URLs resolve;
# only one of them shows the botanist's boxes, and that is a question about
# Labelbox's state rather than about this code. So it is a setting, not a
# constant: ``labelbox.link_project`` in config.yaml, ``legacy`` by default
# because that is the required destination.
#
# ``dashboard/`` is stdlib only and cannot import yaml, so the one key is read
# back with a regex rather than by parsing the document. That keeps the flip a
# one-line edit in the file every other Labelbox id already lives in, instead of
# a second copy here that config.yaml could silently disagree with.
CONFIG_YAML = os.path.join(REPO, "config.yaml")
LINK_PROJECT_LEGACY = "legacy"
LINK_PROJECT_CURRENT = "current"
LINK_PROJECT_DEFAULT = LINK_PROJECT_LEGACY
_LINK_PROJECT_RE = re.compile(r"^\s+link_project:\s*([A-Za-z_-]+)", re.MULTILINE)
# ``labelbox.link_project_moved``: a one-line flow mapping, old project -> new.
_LINK_PROJECT_MOVED_RE = re.compile(r"^\s+link_project_moved:\s*\{([^}]*)\}", re.MULTILINE)
_LINK_PROJECT_MOVED_KEY = re.compile(r"^\s+link_project_moved:", re.MULTILINE)

# Botanist verdicts on frames the review queue raised. Without a recorded ruling
# the queue raises the same frame forever. Tracked in git, or lost on a re-clone.
ADJUDICATIONS_CSV = os.path.join(BASE, "adjudications.csv")
# The one verdict that suppresses a frame. A label ruled wrong is fixed in
# Labelbox, where the next export carries the correction.
LABEL_CONFIRMED = "label_confirmed_prediction_wrong"

# Dated model-health-<date>/ folders: the trend history. Gitignored.
SNAPSHOT_DIR = os.environ.get("BCI_DASHBOARD_SNAPSHOTS") or os.path.join(REPO, "snapshots")

# One JSON line per Labelbox export the weekly refresh saw (manifest.py). Gitignored;
# CI carries it between runs as a workflow artifact.
MANIFEST = os.environ.get("BCI_DASHBOARD_MANIFEST") or os.path.join(
    REPO, "history", "manifest.jsonl")

# Where measure.py writes the tables, and what a page cross-checks against. A
# snapshot is dated by the botanist's labels, so it goes stale the moment the
# code that writes a table changes; cross-checking it compares today's page
# with whatever the code did then. This directory always holds current output.
TABLES_DIR = os.environ.get("BCI_DASHBOARD_TABLES") or os.path.join(REPO, "build", "tables")

# Warm WCVP cache from GBIF dataset f382f0ce-323a-4091-bb9f-add557f3a9a2.
# Covers the ~249 BCI labels only. None disables match tier (d).
_WCVP_CACHE = os.environ.get("BCI_WCVP_CACHE") or os.path.join(
    REPO, "data", "wcvp_cache.json")
WCVP_CACHE_JSON: str | None = _WCVP_CACHE if os.path.exists(_WCVP_CACHE) else None

# global_key in the CSVs is "comb_<stem>.JPG"; cache file is "<stem>.JPG.json"
GT_KEY_PREFIX = "comb_"


def gt_export_date_words(gt_csv: str = GT_CSV) -> str:
    """The date of the Labelbox export the labels were merged from, in words.

    The export names itself ``8_6_2026`` inside a filename that carries a
    double space, which is Labelbox's doing and not something a reader outside
    the lab should have to parse. Only the date travels. Labelbox writes the
    month first, so ``8_6_2026`` is 6 August 2026. An export whose name has no
    date in it says so rather than inventing one.
    """
    provenance = gt_provenance(gt_csv)
    exported = re.search(r"\bexports? of (\d{4}-\d{2}-\d{2})\b", provenance)
    if exported:
        return date_words(exported.group(1))
    found = _EXPORT_DATE.search(provenance)
    if not found:
        return "an undated export"
    month, day, year = (int(g) for g in found.groups())
    return date_words(f"{year:04d}-{month:02d}-{day:02d}")


def gt_provenance(gt_csv: str = GT_CSV) -> str:
    """One line naming the export the ground truth was merged from.
    Reads the sidecar ``labelling/gt_from_export.py`` writes at merge, falling
    back to the file's mtime, so every page agrees."""
    sidecar = os.path.splitext(gt_csv)[0] + ".provenance.txt"
    if os.path.exists(sidecar):
        with open(sidecar, encoding="utf-8") as f:
            return f.read().strip()
    mtime = _dt.date.fromtimestamp(os.path.getmtime(gt_csv)).isoformat()
    return f"Ground truth: {os.path.basename(gt_csv)}, dated {mtime}."

# How many names we ask Pl@ntNet for per photo (config.yaml identify_nb_results).
# A request setting, not a property of the model, and the number the species
# table's top-N accuracy column is measured at.
N_CANDIDATES = 5

# The model version Pl@ntNet's identify endpoint reports, and the day we last
# asked it. Typed here rather than measured, because `dashboard/` makes no
# network call and the cached answers behind every published number carry
# no version field at all: `predict/ingest_photos.py` only started lifting one in
# 2026-08. Every cached answer that does name a version names this one.
#
# It is here because a claim about what the model has seen is only as good as its
# date. BCI labels reached Pl@ntNet in 2026-07, after 2026-03-20, so they are not
# in the model that answered. Re-check by re-querying a frame and reading
# `.model_version`; if the date has moved, change it here and re-read the claim
# in `explain.py` rather than leaving both.
PLANTNET_MODEL_VERSION = "2026-03-20 (7.5)"
PLANTNET_VERSION_CHECKED = "2026-09-07"

_MONTHS = ("January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December")

_NUMBER_WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
                 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}

_EXPORT_DATE = re.compile(r"(\d{1,2})_(\d{1,2})_(\d{4})")


def in_words(n: int) -> str:
    """A small count as a word, so a sentence can open on it."""
    return _NUMBER_WORDS.get(n, f"{n:,}")


def date_words(stamp: str) -> str:
    """``2026-08-27`` as ``27 August 2026``.

    A page read outside the lab is read by people who write dates three ways,
    and the written-out month is the one form none of them can misread.
    Anything that is not a plain date comes back unchanged rather than half
    translated: the caller is printing a value it did not invent, and a wrong
    date is worse than an unformatted one.
    """
    parts = stamp.strip()[:10].split("-")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        return stamp
    year, month, day = (int(p) for p in parts)
    if not 1 <= month <= 12:
        return stamp
    return f"{day} {_MONTHS[month - 1]} {year}"


def plantnet_version_words() -> str:
    """The model version as a sentence can carry it, off the one constant.

    ``PLANTNET_MODEL_VERSION`` is what Pl@ntNet itself reports, its date first
    and its own release number after it. Both are read off that value, so the
    page and the constant cannot drift apart.
    """
    date, _, rest = PLANTNET_MODEL_VERSION.partition(" ")
    number = rest.strip("() ")
    return f"{date_words(date)} (release {number})" if number else date_words(date)

# The Pl@ntNet project our predictions came from (config.yaml plantnet.identify_url,
# the segment after /identify/). predict/fetch_checklist.py downloads its species
# list to data/checklist_<EVAL_PROJECT>.json; dashboard/checklist.py reads that back
# and is the one source that can prove a species absent rather than merely never
# ranked in an N_CANDIDATES-name sample.
#
# Read from config.yaml rather than typed: run_log.py prints the endpoint and
# history.model_tag_of regexes the flora back out of that line, so every
# downstream use derives from this one value and the flora on the page cannot
# disagree with the flora that was called.
_IDENTIFY_URL_RE = re.compile(r"^\s+identify_url:\s*(\S+)", re.MULTILINE)
IDENTIFY_URL_FALLBACK = "https://my-api.plantnet.org/v2/identify/k-central-america"


def identify_url(config_path: str = CONFIG_YAML) -> str:
    """The Pl@ntNet endpoint the cached predictions came from.

    Falls back to the endpoint in use when this was written if config.yaml
    cannot be read at all. The fallback is a last resort and not a default: the
    file is tracked, so its absence means something is wrong with the checkout
    rather than that a choice was left unmade.
    """
    try:
        with open(config_path, encoding="utf-8") as fh:
            m = _IDENTIFY_URL_RE.search(fh.read())
    except OSError:
        return IDENTIFY_URL_FALLBACK
    return m.group(1) if m else IDENTIFY_URL_FALLBACK


def project_of(url: str) -> str:
    """The project slug in a Pl@ntNet identify endpoint, the last path segment.

    predict/photo.py derives the same slug from the same setting, in
    ``api_and_project``, when it stamps a cached answer. The two copies exist
    because dashboard/ imports nothing from predict/ and predict/ imports this
    file only by path; tests/test_cache_provenance.py holds them to the same
    answer. A cached answer and the page reporting on it have to name the project
    the same way, or the mismatch the stamp exists to catch is invisible.
    """
    return (url or "").rstrip("/").rsplit("/", 1)[-1]


IDENTIFY_URL = identify_url()
EVAL_PROJECT = project_of(IDENTIFY_URL)

# The key a cached Pl@ntNet answer records its project under. Written by
# predict/photo.py at fetch time, backfilled by predict/stamp_cache_project.py,
# and read by entry_project below.
PROJECT_KEY = "project"

# The key beside it saying how the project was established: "recorded" when the
# fetch wrote it, "assumed" when it was backfilled from the endpoint in force at
# the time. The two are not the same evidence and a page may not merge them.
PROJECT_SOURCE_KEY = "project_source"
PROJECT_ASSUMED = "assumed"

# What to call a flora in prose. A slug nobody has named reads as itself, which
# is worse English and better than a wrong name: the page would otherwise still
# say "Central America" after a switch to BCNM.
FLORA_NAMES = {
    "k-central-america": "Central America regional",
    "k-world-flora": "worldwide",
    "bcnm": "Barro Colorado Nature Monument",
}


def flora_name(project: str = "") -> str:
    """A readable name for a flora slug, or the slug itself."""
    project = project or EVAL_PROJECT
    return FLORA_NAMES.get(project, project)

CONF_BINS = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01)]
CONF_THRESHOLDS = [0.7, 0.8, 0.9]
# The top band has no upper bound. Written as a number so the bands tile the
# integers with plain comparisons; readers test this name, not the literal.
NO_UPPER_BOUND = 10 ** 9
SUPPORT_BUCKETS = [(1, 1, "1"), (2, 4, "2-4"), (5, 9, "5-9"),
                   (10, 24, "10-24"), (25, NO_UPPER_BOUND, "25+")]
BUCKET_ORDER = [lab for _, _, lab in SUPPORT_BUCKETS]
WELL_SAMPLED_MIN_N = 10

# Send-first queue thresholds, applied in ``queues.py``. Below LOW_CONF the
# calibration table puts the top prediction right only ~38% of the time.
LOW_CONF = 0.5
WAIT_CONF = 0.8
# A species with at least this many labelled crowns and this measured top-1 is
# "usually right"; below HARD_MAX_TOP1 with enough crowns it is "hard".
RELIABLE_MIN_TOP1 = 0.90
HARD_MAX_TOP1 = 0.70
# "Right name in the list, not first": the right-name-in-the-list rate has to
# beat the top-prediction rate by RANKING_MIN_GAP, on a rate of RANKING_MIN_TOP5 or
# better.
RANKING_MIN_GAP = 0.20
RANKING_MIN_TOP5 = 0.60
# Every rate diagnose compares is a ratio of two small integers, so one that equals a
# threshold in arithmetic can land a float step below it: 63/85 and 80/85 differ
# by exactly 0.20, and by 0.19999999999999996 in binary. Compare rates through
# this tolerance so a species is not sorted by a rounding step.
RATE_EPS = 1e-9
# A confident top prediction that still disagrees with the botanist label is worth
# a second look: either the label or the model is wrong.
REVIEW_CONF = 0.8

# Labels come from boxes drawn anywhere in the frame and predictions from a fixed
# centre crop, so a label can lie outside what the model was sent. Admitted only
# when the dominant species fills this much of the crop.
MIN_CROP_COVERAGE = 0.50
# Reported as a sweep, so the gate's effect on the headline is visible.
CROP_COVERAGE_SWEEP = (0.0, 0.3, 0.5, 0.8)


# --- Name handling ---
_BCI_CODE = re.compile(r"-[A-Z0-9]{5,7}$")
# Same idea before case folding, down to 4 characters ('-ANAE', '-HURC'). Upper
# case separates a code from a hyphenated epithet, so this needs the raw string.
_BCI_CODE_RAW = re.compile(r"-[A-Z0-9]{4,7}$")
_INFRA = re.compile(r"\b(var|subsp|ssp|f|cf|aff)\.?\s+\S+.*$", re.IGNORECASE)
_WS = re.compile(r"\s+")
# Infraspecific taxa that are separate species on BCI (swars2 simple leaves, swars1 trifoliate): normalize() keeps them whole.
KEEP_INFRA = ("swartzia simplex var. continentalis", "swartzia simplex var. grandiflora")
# Botanist rulings: a misspelling or older name, normalized, and the name it is the same species as.
SAME_SPECIES = {
    "terminalia amazonica": "terminalia amazonia",
    "tetragastris panamensis": "protium stevensonii",
    "quararibea asterolepis": "quararibea stenophylla",
}


def normalize(name: str) -> str:
    """Tier (b): normalized name, with no synonymy resolution.
    Strips accents, '_' to spaces, a trailing BCI collection code and
    infraspecific ranks ('var. grandiflora'), collapses whitespace, lowercases."""
    s = unicodedata.normalize("NFKD", name)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("_", " ").strip()
    s = _BCI_CODE.sub("", s)
    kept = _WS.sub(" ", s).strip().lower()
    if kept in KEEP_INFRA:
        return kept
    return _WS.sub(" ", _INFRA.sub("", s)).strip().lower()


def canonical_binomial(name):
    """Bare 'Genus species' from an authored accepted name.
    'Ocotea leptobotra (Ruiz & Pav.) Mez' -> 'Ocotea leptobotra'. None if the
    first two tokens are not a plain binomial. Looser than
    crownfirst.wcvp_export.canonical_binomial: hybrid epithets ('×hybrid') and
    stray hyphens ('-bad') pass here but crownfirst rejects them."""
    if not name:
        return None
    tok = name.split()
    if len(tok) < 2:
        return None
    genus, epithet = tok[0], tok[1]
    core = epithet.replace("-", "").replace("×", "")
    if not genus[:1].isupper() or not core.isalpha() or not core.islower():
        return None
    return f"{genus} {epithet}"


def genus_of(n: str) -> str:
    return n.split(" ")[0] if n else ""


def is_species_level(n: str) -> bool:
    return len(n.split(" ")) >= 2


# --- Loaders ---
def summarise(doc: str) -> str:
    """The first paragraph of a module docstring, as a terminal should read it.
    The rest is for someone with the file open: ``double backticks`` argparse
    prints literally, and a usage line it prints for itself."""
    return " ".join(doc.strip().split("\n\n")[0].replace("``", "").split())


# The four flags naming where the measurement inputs live. Names, defaults and
# help live here, so every command that reads them words them the same way.
INPUT_FLAGS = {
    "--gt": (PUBLICATION_GT_CSV, ("botanist labels, one row per frame, with the "
                                  "label_source labelling/gt_from_publication.py writes")),
    "--splits": (SPLITS_CSV, "which frames are held back for grading"),
    "--cache-dir": (CACHE_DIR, "folder of cached Pl@ntNet answers, one file per photo"),
    "--wcvp-cache": (WCVP_CACHE_JSON, "cached name crosswalk, used to match synonyms"),
}


def add_input_flags(p, *names: str, **help_overrides: str) -> None:
    """Add the shared input-path flags to a parser, worded the same every time."""
    for name in names or INPUT_FLAGS:
        default, help_ = INPUT_FLAGS[name]
        p.add_argument(name, default=default,
                       help=help_overrides.get(name.lstrip("-").replace("-", "_"), help_)
                            + f" (default: {os.path.relpath(default, REPO) if default else 'none'})")


def add_label_source_flag(p) -> None:
    """``--label-source``, the population a command scores, worded once for the
    commands that publish the headline."""
    p.add_argument("--label-source", default=HEADLINE_LABEL_SOURCE,
                   choices=(LABEL_SOURCE_REVIEWED, LABEL_SOURCE_UNREVIEWED, LABEL_SOURCE_ALL),
                   help=f"score only the --gt rows of this {LABEL_SOURCE_COLUMN}; the "
                        f"other population is reported beside it. {LABEL_SOURCE_ALL} "
                        f"scores every row, the only choice for a GT without the column "
                        f"(default: {HEADLINE_LABEL_SOURCE})")


def ledger_keys(ledger_dir: str = LEDGER_DIR) -> set[str]:
    """Every global_key in any round_*.csv ledger; no ledger is an empty set."""
    keys = set()
    for path in sorted(glob.glob(os.path.join(ledger_dir, "round_*.csv"))):
        keys |= {(r.get("global_key") or "").strip() for r in read_csv_rows(path)}
    return keys - {""}


def sent_rounds(ledger_dir: str = LEDGER_DIR) -> set[int]:
    """The round numbers that have a ledger file; none is an empty set."""
    return {int(m.group(1)) for p in glob.glob(os.path.join(ledger_dir, "round_*.csv"))
            if (m := re.fullmatch(r"round_(\d+)\.csv", os.path.basename(p)))}


def next_round(ledger_dir: str = LEDGER_DIR) -> int:
    """The highest ledger round plus one; 1 when nothing has been sent."""
    return max(sent_rounds(ledger_dir), default=0) + 1


def read_csv_rows(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def link_project_mode(config_path: str = CONFIG_YAML) -> str:
    """``legacy`` or ``current``: which project a deep link should open in.

    Read from ``labelbox.link_project`` in config.yaml, so flipping the
    destination is a one-line edit in the file that already names every other
    Labelbox id. An absent file or an absent key is ``LINK_PROJECT_DEFAULT``,
    and so is a value nobody recognises: a typo in a setting must not turn the
    links off, and the fallback is the destination that was asked for, not the
    one that happened to be there first.
    """
    try:
        with open(config_path, encoding="utf-8") as fh:
            m = _LINK_PROJECT_RE.search(fh.read())
    except OSError:
        return LINK_PROJECT_DEFAULT
    if not m or m.group(1) not in (LINK_PROJECT_LEGACY, LINK_PROJECT_CURRENT):
        return LINK_PROJECT_DEFAULT
    return m.group(1)


def link_project_moves(config_path: str = CONFIG_YAML) -> dict[str, str]:
    """Old project id -> the project its rows were moved into, from config.yaml.

    A legacy URL names the project a frame was first labelled in. Where that
    project was emptied of botanists after its rows moved on, the link still
    resolves for an admin and for nobody else, so it is rewritten to the same
    data row in the project that holds it now. An absent file or key, or an explicit
    ``{}``, is no moves. Ids may be quoted. A key that is present but gives no
    ``old: new`` pair (a typo, or a block mapping this reader cannot parse) raises,
    because dropping it would send botanists to links they cannot open.
    """
    try:
        with open(config_path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return {}
    m = _LINK_PROJECT_MOVED_RE.search(text)
    if not m:
        if _LINK_PROJECT_MOVED_KEY.search(text):
            raise ValueError(f"{config_path}: labelbox.link_project_moved must be one line, "
                             f"{{old_id: new_id}}")
        return {}
    pairs = (item.split(":", 1) for item in m.group(1).split(",") if ":" in item)
    moves = {old.strip().strip("\"'"): new.strip().strip("\"'") for old, new in pairs}
    moves = {old: new for old, new in moves.items() if old and new}
    if not moves and m.group(1).strip():
        raise ValueError(f"{config_path}: labelbox.link_project_moved holds no "
                         f"old_id: new_id pair, got {{{m.group(1).strip()}}}")
    return moves


def thumb_name(key: str) -> str:
    """The file name of a frame's 480px thumbnail, as ``encodeURIComponent(key) + '.webp'``
    names it in the page JS. The one rule for labelling/fetch_photo_thumbs.py, which
    writes the file, and the review table, which links to it."""
    return quote(key, safe="!'()*") + ".webp"  # what encodeURIComponent leaves unescaped


def frame_key(global_key: str) -> str:
    """The one name for a frame that both id sources agree on.

    ``data_row_ids.csv`` calls a frame ``comb_DJI_1234.JPG``; the dataset
    inventory calls the same frame ``migrated/DJI_1234.JPG``. Same photo, two
    naming eras. Dropping the directory, the ``comb_`` prefix and the extension
    leaves the stem, which is what a join can key on. Measured on the files as
    they stand: the two maps then cover exactly the same 1,719 frames, neither
    adding one the other lacks.

    ``labelling/next_batch.basename`` strips the same two things for the same
    reason and stops there. This one drops the extension as well, so a frame
    written ``.jpg`` on one side and ``.JPG`` on the other still joins.
    """
    stem = (global_key or "").rsplit("/", 1)[-1].removeprefix(GT_KEY_PREFIX)
    return os.path.splitext(stem)[0]


def _inventory_pairs(paths):
    """(global_key, URL) for every inventory row that states a whole link.

    Straight off ``metadata.original_labelbox_url``. Offline, no network, no
    guessing: a row without that field yields nothing, and a value that is not a
    Labelbox data-row URL is dropped rather than passed through, because a link
    on the page has to be one this code can name a project and a data row for.

    A single path is accepted as well as several, because a caller with one
    inventory to test against should not have to wrap it in a tuple. Later paths
    win, so the argument order is the precedence order.
    """
    for path in ((paths,) if isinstance(paths, str) else paths):
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                url = (row.get("metadata") or {}).get("original_labelbox_url")
                key = row.get("global_key")
                if key and url and _LABELBOX_URL_RE.fullmatch(str(url).strip()):
                    yield key, str(url).strip()


_MISSION_FOLDER_RE = re.compile(r"(?:^|/)(\d{8}_([a-z0-9]+)_[^/]*)")


def mission_of_url(url: str) -> str:
    """The mission folder a frame URL sits in, or "" for a URL that names none.

    The same folder pattern ``inventory_origins`` reads off ``row_data``, for a
    frame that has a URL and no inventory row (the catalog pool).
    """
    found = _MISSION_FOLDER_RE.search(str(url or ""))
    return found.group(1) if found else ""


def inventory_origins(path=LEGACY_INVENTORIES) -> dict[str, tuple[str, str]]:
    """global_key -> (mission, site), off the inventory.

    The mission is ``metadata.mission``, else the mission folder in ``row_data``
    (``<yyyymmdd>_<site>_<waypoint>_<aircraft>``); the site is that folder's
    second part, as labelling/draw_field_sample.py reads it. A frame with
    neither gets no entry, so the cell is blank rather than guessed.
    """
    out: dict = {}
    for path_ in ((path,) if isinstance(path, str) else path):
        if not os.path.exists(path_):
            continue
        with open(path_, encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                key = row.get("global_key")
                mission = str((row.get("metadata") or {}).get("mission") or "")
                m = _MISSION_FOLDER_RE.search(mission) or _MISSION_FOLDER_RE.search(
                    str(row.get("row_data") or ""))
                if key and m:
                    out.setdefault(key, (mission or m.group(1), m.group(2)))
    return out


def inventory_image_urls(path=LEGACY_INVENTORIES) -> dict[str, str]:
    """global_key -> the whole frame, straight off the inventory's ``row_data``.

    The queue file goes to a botanist who has no Labelbox seat and no checkout,
    so a row without a link is a row nobody can act on. This link is the one the
    inventory states for every frame it lists, where the Labelbox link is stated
    for 88.5% of the queue, so it is the column that can be shipped whole.

    Offline, like every other link this module builds: a row without a
    ``row_data`` field, or with one that is not an http URL, yields nothing
    rather than a guessed path.
    """
    out = {}
    for path_ in ((path,) if isinstance(path, str) else path):
        if not os.path.exists(path_):
            continue
        with open(path_, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                key, url = row.get("global_key"), str(row.get("row_data") or "").strip()
                if key and url.startswith(("http://", "https://")):
                    out[key] = url
    return out


def legacy_labelbox_urls(path=LEGACY_INVENTORIES) -> dict[str, str]:
    """frame_key -> the URL the frame had in the project it was labelled in.

    Keyed on the stem, because this map exists to be joined against
    ``data_row_ids.csv``, whose frames are named in a different era.
    """
    return {frame_key(key): url for key, url in _inventory_pairs(path)}


def inventory_labelbox_urls(path=LEGACY_INVENTORIES) -> dict[str, str]:
    """global_key -> the same URL, under the name the inventory itself uses.

    The join above needs the stem; the pages need the key they hold, and for a
    frame no export has ever covered the inventory is the only source of both.
    That is not a small residue: one export on disk links 1,719 of the 3,781
    labelled frames, and the dispatch dataset's inventory carries a whole legacy
    URL, project half included, for all of them.
    """
    return dict(_inventory_pairs(path))


def inventory_row_ids(path: str = DATASET_ROWS_COMBINED_JSONL) -> dict[str, str]:
    """global_key -> the data row id in the dispatch dataset, off its inventory.

    The dispatch dataset's own ``uid`` for every frame it holds, labelled or not.
    ``labelbox_urls`` only names a frame an export or a legacy URL has touched,
    so an unlabelled queued frame has a data row and no link; this is the id it
    still has. Only the combined (dispatch) inventory: the legacy one is a
    different dataset and its ids do not open here.
    """
    out = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if row.get("global_key") and row.get("uid"):
                    out[row["global_key"]] = row["uid"]
    return out


def send_row_id(key: str, urls: dict[str, str], row_ids: dict[str, str]) -> str:
    """The ``data_row_id`` a send CSV row carries: the link's id, else the dispatch row's."""
    return data_row_id(urls.get(key, "")) or row_ids.get(key, "")


def labelbox_urls(path: str = DATA_ROW_IDS_CSV,
                  legacy_path=LEGACY_INVENTORIES,
                  mode: str | None = None,
                  moves: dict[str, str] | None = None) -> dict[str, str]:
    """global_key -> Labelbox URL, where known.

    Two offline sources state a whole link, and a frame is linked when either
    one does. ``data_row_ids.csv`` pairs a data row with the dispatch project,
    which is what a project export records. The dataset inventory carries the
    URL the frame had in the project it was labelled in, project half included,
    which is what a paged read records. Neither is guessed and neither is
    fetched here.

    ``mode`` decides only the destination where both sources answer: ``legacy``
    opens the project the botanist's boxes were drawn in, ``current`` the
    dispatch project. Where one source answers alone, its answer is the link
    under either mode, so switching the setting never changes how many frames
    are linked. Coverage is the union of the id table and the inventory, so a
    frame whose legacy URL is in the inventory is linked without a project
    export.

    Per-row, not per-run: the legacy URLs point into four projects, and a frame
    has to open in the project it belongs to. Mixed-project output from a single
    build is the normal case, not an edge one.

    ``moves`` (default: ``link_project_moves()``) rewrites the project half of
    any link into a project whose rows moved on, keeping the data row id.
    """
    prefer_legacy = (mode or link_project_mode()) == LINK_PROJECT_LEGACY
    by_frame = legacy_labelbox_urls(legacy_path)
    out, seen = {}, set()
    for r in read_csv_rows(path) if os.path.exists(path) else ():
        key = r["global_key"]
        current = LABELBOX_URL.format(
            project_id=r["project_id"], data_row_id=r["data_row_id"]) if (
            r.get("data_row_id") and r.get("project_id")) else None
        was = by_frame.get(frame_key(key))
        chosen = (was or current) if prefer_legacy else (current or was)
        if chosen:
            out[key] = chosen
            seen.add(frame_key(key))
    # Then the frames only the inventory knows, under the name it knows them by.
    # One entry per photo: a frame the id table already named is not named a
    # second time, and where two inventories name the same photo the dispatch
    # name wins over the ``migrated/`` one, because that is the name a page
    # looks up. Sorted, so which one that is never depends on read order.
    for key, url in sorted(inventory_labelbox_urls(legacy_path).items(),
                           key=lambda kv: ("/" in kv[0], kv[0])):
        if frame_key(key) not in seen:
            out[key] = url
            seen.add(frame_key(key))
    moves = link_project_moves() if moves is None else moves
    for key, url in out.items():
        m = _LABELBOX_URL_RE.fullmatch(url)
        if m and m.group(1) in moves:
            out[key] = LABELBOX_URL.format(project_id=moves[m.group(1)], data_row_id=m.group(2))
    return out


def labelbox_link_coverage(keys, urls: dict[str, str] | None = None) -> dict:
    """How many of ``keys`` carry a link, and which projects those links open.

    The standing rule is that a link column is never shipped silently half
    empty, so the page has to be able to state the shortfall in the same breath
    as the links. ``by_project`` is part of that: a reader who is told the links
    go to two projects can check one of each, which is the only way to find out
    that one of them is empty.
    """
    urls = labelbox_urls() if urls is None else urls
    keys = list(keys)
    projects: dict[str, int] = defaultdict(int)
    for k in keys:
        m = _LABELBOX_URL_RE.fullmatch(urls.get(k, ""))
        if m:
            projects[m.group(1)] += 1
    n_linked = sum(projects.values())
    return {
        "n_frames": len(keys),
        "n_linked": n_linked,
        "n_unlinked": len(keys) - n_linked,
        "share": ratio(n_linked, len(keys)),
        "by_project": dict(sorted(projects.items())),
    }


def adjudicated_keys(path: str = ADJUDICATIONS_CSV) -> set[str]:
    """global_keys a botanist ruled label-confirmed; the review queue drops them.
    A missing file is an empty set. Other verdicts are ignored, not rejected, so
    the file can record rulings this queue skips."""
    if not os.path.exists(path):
        return set()
    return {r["global_key"] for r in read_csv_rows(path)
            if r.get("global_key") and r.get("verdict") == LABEL_CONFIRMED}


def salvage_species_array(text: str):
    """Extract results.species from a payload truncated inside
    per_tiles_embeddings. Bracket-matches the array after the "species" key."""
    i = text.find('"species"')
    if i < 0:
        return None
    i = text.find("[", i)
    if i < 0:
        return None
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "[":
            depth += 1
        elif text[j] == "]":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[i:j + 1])
                except json.JSONDecodeError:
                    return None
    return None


def read_cache_json(path: str):
    """-> (entry, status). status in {ok, salvaged, unreadable}.

    The whole cached answer, so a caller can read both the ranked names and the
    provenance beside them without opening the file twice. A salvaged payload
    yields only what could be recovered, which is the species array alone: a
    truncated file has no trustworthy provenance and must not be given one.
    """
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    try:
        return json.loads(text), "ok"
    except json.JSONDecodeError:
        pass
    try:  # valid JSON followed by trailing garbage
        obj, _ = json.JSONDecoder().raw_decode(text)
        return obj, "salvaged"
    except json.JSONDecodeError:
        pass
    sp = salvage_species_array(text)
    if sp is None:
        return {}, "unreadable"
    return {"results": {"species": sp}}, "salvaged"


def entry_species(entry) -> list:
    """The ranked names in a cached answer, or [] for any shape without them.

    Two fetchers write this cache. `predict/ingest_photos.py` writes the survey
    shape, `results.species` with `binomial` and `max_score`. `predict/photo.py`
    and `predict/crown.py` write the identify shape, a flat `results` list with
    `scientific_name` and `score`. Both are read here so that a page never has
    to know which one fetched an answer.
    """
    if not isinstance(entry, dict):
        return []
    results = entry.get("results")
    if isinstance(results, dict):
        return results.get("species") or []
    if isinstance(results, list):
        return [{"binomial": r.get("scientific_name") or "",
                 "max_score": r.get("score"),
                 "coverage": r.get("score"),
                 "gbif_id": str(r.get("gbif_id") or "")}
                for r in results if isinstance(r, dict)]
    return []


def entry_project_source(entry) -> str:
    """How a cached answer's project was established, or "" if it says nothing.

    "recorded" means the fetch wrote it. "assumed" means it was backfilled from
    the endpoint in force at the time, which is weaker evidence and is reported
    separately for that reason.
    """
    if not isinstance(entry, dict):
        return ""
    return str(entry.get(PROJECT_SOURCE_KEY) or "").strip()


def entry_project(entry) -> str:
    """The Pl@ntNet project a cached answer records, or "" if it records none.

    An answer written before predict/photo.py stamped the project carries no
    such key, and "" is the honest reading: the project is unknown, not the one
    config.yaml happens to name today. Everything that reports on the cache
    keeps those two apart, because after a flora switch an unstamped answer and
    a current one are otherwise the same file.
    """
    if not isinstance(entry, dict):
        return ""
    return str(entry.get(PROJECT_KEY) or "").strip()


def load_cache_entry(path: str):
    """-> (species_list, status). status in {ok, salvaged, unreadable}.
    per_tiles_embeddings is dropped immediately and never retained."""
    entry, status = read_cache_json(path)
    return entry_species(entry), status


def load_wcvp_crosswalk(path):
    """The WCVP name crosswalk, as ``(renames, every_entry)``.

    ``renames`` maps a normalized input name to its normalized accepted binomial,
    and holds only the names WCVP moves. ``every_entry`` is the cache unfiltered,
    so the page can report how many were looked up."""
    if not path or not os.path.exists(path):
        return {}, {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    mapping = {}
    for k, v in raw.items():
        acc = canonical_binomial(v.get("accepted_name"))
        if not acc:
            continue
        src, dst = normalize(k), normalize(acc)
        if src and dst and src != dst and src not in KEEP_INFRA:
            mapping[src] = dst
    return mapping, raw


# --- Small helpers ---
def pct(num, den):
    return "n/a" if not den else f"{100.0 * num / den:.2f}%"


def ratio(num, den):
    return None if not den else num / den


def fmt(x, nd=4):
    return "" if x is None else f"{x:.{nd}f}"


def bucket_label(n: int) -> str:
    for lo, hi, lab in SUPPORT_BUCKETS:
        if lo <= n <= hi:
            return lab
    return "?"


def canonicaliser(crosswalk: dict):
    """Normalize a name and apply the WCVP crosswalk, as one callable.
    The page builders and `score_confirmatory.py` both compare names from here:
    two definitions of the same species would split the frozen experiment from
    the pages without either being wrong."""
    def canon(name: str) -> str:
        nn = normalize(name or "")
        nn = SAME_SPECIES.get(nn, nn)
        return crosswalk.get(nn, nn)

    return canon


def diagnose(row: dict) -> str:
    """Per-species status. First matching rule wins; order is the point.
    ``out_of_scope`` outranks all: ``EVAL_PROJECT``'s own species list
    (``predict/fetch_checklist.py``, read back by ``dashboard/checklist.py``)
    proves the name absent, which is stronger than anything the sample can
    say. It only fires when a checklist is on disk; offline, this rule never
    matches.
    ``reliable`` outranks ``ranking``: >=90% needs no re-rank.
    ``unreachable`` sits below both: a name we have never seen come back in
    an ``N_CANDIDATES``-name sample looks exactly like one the model does not
    carry, but a checklist has not shown that, and most of the time none is
    on disk to ask. It does not mean labelling is wasted. ``unmeasured``
    sits below ``unreachable``, so a thin species that has at least come back
    once counts as cheap."""
    n, a1, a5 = row["n_labelled_frames"], row["top1_accuracy"], row["top5_accuracy"]
    if row["in_project_checklist"] is False:
        return "out_of_scope"
    if n >= WELL_SAMPLED_MIN_N and a1 >= RELIABLE_MIN_TOP1 - RATE_EPS:
        return "reliable"
    if a5 - a1 >= RANKING_MIN_GAP - RATE_EPS and a5 >= RANKING_MIN_TOP5 - RATE_EPS:
        return "ranking"
    if not row["in_corpus_vocabulary"]:
        return "unreachable"
    if n < WELL_SAMPLED_MIN_N:
        return "unmeasured"
    return "hard" if a1 < HARD_MAX_TOP1 - RATE_EPS else "adequate"


# The order above, as data, because the pages have to say it. The last two go by
# accuracy alone, so the tuple stops where the ordering stops mattering.
STATUS_PRECEDENCE = ("out_of_scope", "reliable", "ranking", "unreachable", "unmeasured")


# --- Crop coverage gate ---
def strip_collection_codes(name: str) -> str:
    """Drop every trailing BCI collection code, then normalize.
    Box labels carry two, the second shorter than normalize() recognizes
    ('-ANAE'). Strip before lowering: a lowered code reads as an epithet."""
    s, prev = (name or "").strip(), None
    while s != prev:
        prev = s
        s = _BCI_CODE_RAW.sub("", s).strip()
    return normalize(s)


def coverage_split(recs, min_coverage=MIN_CROP_COVERAGE):
    """(admitted, rejected) over records carrying a ``crop_coverage`` field.
    None means no measured geometry, and is rejected: the gate admits measured
    coverage only, never assumed. A crop dominated by a species other than the
    label is rejected too: the coverage measured there is that other tree's, so
    it says nothing about whether the label was inside the crop. Both tests
    together are the question ``next_batch.crop_verdict`` sends on, so the gate
    that is reported and the gate that picks work ask the same thing."""
    admitted, rejected = [], []
    for r in recs:
        c, dom = r.get("crop_coverage"), r.get("crop_dominant")
        ok = (c is not None and c >= min_coverage
              and (dom is None or dom == r["gt"]))
        (admitted if ok else rejected).append(r)
    return admitted, rejected


def coverage_gate_stats(recs, min_coverage=MIN_CROP_COVERAGE):
    """Headline numbers over the admitted subset of ``recs``.
    ``macro_top1`` averages per-species top-1 over admitted rows only, so its
    species set shrinks with the threshold. Report it beside the ungated macro
    average and ``n_admitted``.

    ``n_by_name`` counts the admitted frames the reviewed-name rule let in
    (``health.frame_records``), and ``n_by_name_several_crowns`` those of them
    whose crop holds more than one crown of the filling species, so the crown
    the model saw may not be the one reviewed. ``n_several_crowns`` is the same
    over every admitted frame: a box names a species, never a crown."""
    admitted, rejected = coverage_split(recs, min_coverage)
    by_sp = defaultdict(list)
    for r in admitted:
        by_sp[r["gt"]].append(r)
    hits = sum(1 for r in admitted if r["ranked"][0][0] == r["gt"])
    per = [sum(1 for r in rs if r["ranked"][0][0] == sp) / len(rs)
           for sp, rs in by_sp.items()]
    return {
        "min_coverage": min_coverage,
        "n_admitted": len(admitted),
        "n_rejected": len(rejected),
        "n_correct_top1": hits,
        "micro_top1": ratio(hits, len(admitted)),
        "macro_top1": (sum(per) / len(per)) if per else None,
        "n_species": len(by_sp),
        "n_by_name": sum(1 for r in admitted if r.get("crop_by_name")),
        "n_by_name_several_crowns": sum(1 for r in admitted if r.get("crop_by_name")
                                        and (r.get("crop_crowns") or 0) > 1),
        "n_several_crowns": sum(1 for r in admitted if (r.get("crop_crowns") or 0) > 1),
    }
