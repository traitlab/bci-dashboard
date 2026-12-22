"""Build the page that shows how the tree map is built. Its text is in tree_map_workflow_assets.py and makes no call.

The counts in that text are those of the map build in input/tree_map_build.json. Given the stats.json and inputs.json of a later
build (--stats, --inputs, --date), every count listed in COUNTS and the line that names the build follow that build."""

import argparse
import gzip
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import site_navigation as site
import tree_map_workflow_assets as assets

PAGE = "tree-map-workflow.html"
BUILD_FILE = Path(__file__).resolve().parent.parent / "input" / "tree_map_build.json"
# Count -> where the stats.json of the map holds it. A list counts as its length; a run is read by its name. A sum or difference of paths is written "a.b + c.d - e.f".
# read_build adds kinds (runs of one kind), dated (trees with a date), source_trees (trees with a source) and species (rows of the species table) to what the map publishes.
COUNTS = {
    "trees": "trees", "observations": "observations", "trees a person named": "labelled", "close-up crowns": "labelbox",
    "island outlines": "outlines.layers.island-20250616", "plot outlines": "outlines.layers.plots", "labelled crowns": "outlines.layers.labels",
    "trail crowns 2025": "outlines.sources.labels/trail_rtk_2025", "trail crowns 2026": "outlines.sources.labels/trail_no_rtk_2026",
    "plot census crowns": "outlines.sources.labels/avuelo", "close-up benchmark crowns": "outlines.sources.labels/closeup_benchmark",
    "close-up other crowns": "outlines.sources.labels/closeup",
    "island outline only": "layers.island-20250616", "plot outline only": "layers.plots", "island and plot": "layers.island-20250616,plots",
    "island and label": "layers.island-20250616,labels", "island, plot and label": "layers.island-20250616,plots,labels",
    "trees with an island outline": "sets.guess:june-model-mosaic", "trees of the photo model": "sets.guess:june-model-photos",
    "close-up crowns with a species": "sets.label:closeup", "trees with a placed photo": "sets.waypoint:closeup-waypoint",
    "placed photos": "runs.closeup-waypoint", "plot census labels": "runs.avuelo", "trail labels 2025": "runs.trail_rtk_2025", "trail labels 2026": "runs.trail_no_rtk_2026",
    "trees with no date": "month_sets.", "trees of the one-date view": "views.trees", "trees held out": "views.held",
    "trees that disagree": "right.relabelled.1", "genus beside species": "right.relabelled.3",
    "trail crowns 2025 without a species": "outlines.sources.labels/trail_rtk_2025 - runs.trail_rtk_2025",
    "trail crowns 2026 without a species": "outlines.sources.labels/trail_no_rtk_2026 - runs.trail_no_rtk_2026",
    "close-up crowns without a species": "labelbox - sets.label:closeup", "predictions": "kinds.guess", "crowns with a species": "kinds.label",
    "named trail crowns": "runs.trail_rtk_2025 + runs.trail_no_rtk_2026", "trees counted over all months": "dated", "trees counted with no island outline": "dated - sets.guess:june-model-mosaic",
    "trees with a prediction": "trees - layers.labels", "held trees with an island outline": "sets.guess:june-model-mosaic - views.trees",
    "trees of the plot census": "source_trees.labels/avuelo", "trees of the 2025 trail layer": "source_trees.labels/trail_rtk_2025", "trees of the 2026 trail layer": "source_trees.labels/trail_no_rtk_2026",
    "species on the map table": "species.named", "species with a score": "species.scored", "species with 10 test crowns": "species.tested",
    "trees in the database": "database.trees", "outlines in the database": "database.outlines", "cases to review": "database.review", "trees that are alive": "database.status.alive",
    "labelled crown only": "database.layers.labels", "plot and labelled crown": "database.layers.plots,labels", "named trees with no island outline": "database.named_off_island",
}
MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"


def _json(path):
    """A JSON file as the bucket stores it, gzipped or not."""
    raw = Path(path).read_bytes()
    return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def _walk(stats, path):
    """What stats.json holds at one dotted path. A list is its length."""
    value = stats
    try:
        for key in path.split("."):
            value = value[int(key)] if isinstance(value, list) else value[key]
    except (KeyError, IndexError, TypeError, ValueError):
        raise LookupError(path) from None
    return len(value) if isinstance(value, list) else value


def _count(stats, expression):
    """One path, or paths joined by " + " and " - ": a whole number, never below 0."""
    terms = re.split(r" ([+-]) ", expression)
    values = [_walk(stats, path) for path in terms[::2]]
    if any(type(value) is not int for value in values):
        raise SystemExit(f"{expression} in stats.json of the map is not a whole number")
    total = values[0] + sum(value if sign == "+" else -value for sign, value in zip(terms[1::2], values[1:]))
    if total < 0:
        raise SystemExit(f"{expression} in stats.json of the map is below 0")
    return total


def read_build(stats, inputs, day, baseline=None):
    """The day, code version and COUNTS of one map build: whole numbers only, and nothing else of its two files."""
    code = str(inputs.get("code", ""))[:7]
    if not re.fullmatch(r"[0-9a-f]{7}", code):
        raise SystemExit("inputs.json of the map names no code version")
    runs, derived = stats.get("runs", []), {}
    derived["runs"] = {run["run"]: run["n"] for run in runs}
    derived["kinds"] = {kind: sum(run["n"] for run in runs if run["kind"] == kind) for kind in {run["kind"] for run in runs}}
    if "month_sets" in stats:
        derived["dated"] = sum(n for months, n in stats["month_sets"].items() if months)
    if "sources" in stats:
        derived["source_trees"] = {key: sum(n for combo, n in stats["sources"].items() if key in combo.split(",")) for key in {key for combo in stats["sources"] for key in combo.split(",")}}
    if "species_table" in stats:
        rows = [row for row in stats["species_table"] if "rank" not in row]
        derived["species"] = {"named": len(rows), "scored": sum(row["test"] >= 1 for row in rows), "tested": sum(row["test"] >= 10 for row in rows)}
    counts, stats = {}, stats | derived
    for name, path in COUNTS.items():
        try:
            counts[name] = _count(stats, path)
        except LookupError as gone:
            # shortcut: the map's database key is not published yet, so its counts keep the typed value; drop this once a map build publishes it
            if not path.startswith("database.") or name not in (baseline or {}):
                raise SystemExit(f"stats.json of the map has no {gone}") from None
            counts[name] = baseline[name]
    return {"date": date.fromisoformat(day).isoformat(), "code": code, "counts": counts}


def _follow(text, base, live):
    """The text with every count of COUNTS as the live build has it. A count the map does not publish stays as typed."""
    new = {f"{base['counts'][name]:,}": f"{live['counts'][name]:,}" for name in COUNTS}
    if len(new) < len(COUNTS):
        raise SystemExit("two counts in tree_map_build.json are the same number, so the text cannot tell them apart")
    # shortcut: a count is found by its digits, so the same number typed for another thing would follow it too; name such a number apart in the text when a build makes the two differ
    return re.sub(r"(?<![\w,.#+/=-])(?:" + "|".join(sorted(new, key=len, reverse=True)) + rf")(?![\w+/=%]|[,.]\d| (?:{MONTHS}))", lambda found: new[found.group()], text)


def _stamp(base, live):
    """The line that names the build of the counts, and both builds when the map was built again since the text was read."""
    def name(build):
        day = date.fromisoformat(build["date"])
        return f"the build of {day.day} {day:%b %Y}</b> · code {build['code']}"

    if (live["code"], live["counts"]) == (base["code"], base["counts"]):
        return f"Counts from <b>{name(base)}"
    return f"Counts that the map publishes are from <b>{name(live)}. The other counts are from <b>{name(base)}."
TITLES = {node[0]: node[4] for node in assets.NODES}
# Box -> (page of the map in that view, name of the view, note): the views of a step, and one view per input, named as its box.
NAMES = {key: assets.VIEW_NAMES.get(key, TITLES.get(key)) for key in assets.INPUT_VIEWS}
VIEWS = assets.VIEWS | {key: (f"tree-map.html#view={key}", NAMES[key], f"{trees} trees. {note}") for key, (_, _, trees, note) in assets.INPUT_VIEWS.items()}


def views():
    """What the map reads: a view per input, and the boxes every view passes through."""
    return {"views": [{"id": key, "name": NAMES[key], "step": assets.STEPS.get(key, key), "key": field, "ids": ids, "note": note} | ({"per": "tree"} if key == "predictions" else {}) for key, (field, ids, _, note) in assets.INPUT_VIEWS.items()],
            "paths": {view: [[key, TITLES[key], count] for key, count in path] for view, path in assets.PATHS.items()}}


def _flow(label, ends):
    """The boxes one arrow away, as links, each with the note of its arrow."""
    links = "".join(f'<span><a href="#{key}">{escape(TITLES[key])}</a>' + (f" <small>({note})</small>" if note else "") + "</span>" for key, note in ends)
    return f'<p class="flow"><span>{label}</span>{links}</p>' if ends else ""


def _diagram():
    boxes = []
    for number, (stage, _) in enumerate(assets.STAGES, 1):
        boxes.append(f'<h2 style="--c:{number}">{stage}</h2>')
        for key, column, row, span, title, line, people, *_ in assets.NODES:
            if column != number:
                continue
            to = "".join(f'<span class="to">to {escape(TITLES[b])}{f" ({note})" if note else ""}</span>' for a, b, note in assets.EDGES if a == key)
            boxes.append(f'<a class="node{" people" if people else ""}" id="n-{key}" href="#{key}" style="--c:{column};--r:{row};--s:{span}">'
                         f'<b>{escape(title)}</b>' + "".join(f"<span>{escape(part)}</span>" for part in line.split("\n")).replace("date not recorded", '<i class="tag unknown">date not recorded</i>') + to + "</a>")
    return "".join(boxes)


def _reference():
    stages = []
    for number, (stage, intro) in enumerate(assets.STAGES, 1):
        boxes = []
        for key, column, _, _, title, _, people, what, facts, body in assets.NODES:
            if column != number:
                continue
            kind = stage.removesuffix("s") + (", crowns labelled by a person" if people else "")
            boxes.append(
                f'<article class="ref{" people" if people else ""}" id="{key}"><header><h3>{escape(title)}</h3><p>{kind}</p></header><div><p>{what}</p>'
                + ('<dl class="facts">' + "".join(f"<dt>{name}</dt><dd>{value}</dd>" for name, value in facts) + "</dl>" if facts else "")
                + "".join('<p class="view"><a href="{}">Open the map view "{}"</a> {}</p>'.format(*VIEWS[view]) for view in (key, *(v for v, step in assets.STEPS.items() if step == key)) if view in VIEWS)
                + _flow("Comes from", [(a, note) for a, b, note in assets.EDGES if b == key])
                + _flow("Flows to", [(b, note) for a, b, note in assets.EDGES if a == key])
                # the long text is open further down the page and folded in the panel beside the diagram
                + (f'<details class="more" open><summary>Rules and detail</summary>{body}</details>' if body else "")
                + f'<a class="back" href="#n-{key}">Show in the diagram</a></div></article>')
        stages.append(f'<section class="stage" id="stage-{number}"><h2>{stage}</h2><p>{intro}</p>{"".join(boxes)}</section>')
    return "".join(stages)


def _rail():
    """Every heading below the diagram, in reading order: the list that stays beside the text on a wide screen."""
    stages = "".join(f'<li><a href="#stage-{number}">{stage}</a><ul>' + "".join(f'<li><a href="#{node[0]}">{escape(node[4])}</a></li>' for node in assets.NODES if node[1] == number) + "</ul></li>"
                     for number, (stage, _) in enumerate(assets.STAGES, 1))
    return f'<nav class="rail" aria-label="On this page"><ul>{stages}<li><a href="#joins">Which column joins which file</a></li><li><a href="#gaps">Not recorded, or not in the code</a></li></ul></nav>'


def _joins():
    """Which column joins which file. Every box is named by its key, so its title and link are those of the diagram."""
    def box(key):
        return f'<a href="#{key}">{escape(TITLES[key])}</a>'

    return assets._table(("First file or layer", "Column in the first", "Second file or layer", "Column in the second", "Joined in", "Rule"),
                         [(box(a), escape(column_a), box(b), escape(column_b), box(where), rule) for a, column_a, b, column_b, where, rule in assets.JOINS])


def _items(lines):
    return "<ul>" + "".join(f"<li>{line}</li>" for line in lines) + "</ul>"


def build(output, live=None):
    base = json.loads(BUILD_FILE.read_text(encoding="utf-8"))
    live = live or base
    page = (assets.HTML.replace("__FAVICON__", site.FAVICON).replace("__SITE_CSS__", site.CSS).replace("__SITE_NAV__", site.navigation(PAGE))
            .replace("__BUILD__", "__STAMP__").replace("__DIAGRAM__", _diagram()).replace("__RAIL__", _rail()).replace("__REFERENCE__", _reference())
            .replace("__JOINS__", _joins()).replace("__EDGES__", json.dumps(assets.EDGES)).replace("__NOT_RECORDED__", _items(assets.NOT_RECORDED)))
    # styles and scripts hold numbers that are not counts
    page = "".join(part if part.startswith(("<style", "<script")) else _follow(part, base, live) for part in re.split(r"(<style.*?</style>|<script.*?</script>)", page, flags=re.S))
    page = page.replace("__STAMP__", _stamp(base, live))
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    (destination.parent / "tree-map-views.json").write_text(_follow(json.dumps(views(), indent=1), base, live) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="docs/" + PAGE)
    parser.add_argument("--stats", help="stats.json of a later map build; with --inputs and --date the counts follow it")
    parser.add_argument("--inputs", help="inputs.json of that build")
    parser.add_argument("--date", help="day of that build, as 2026-12-22")
    parser.add_argument("--write-build", action="store_true", help="write that build to input/tree_map_build.json: only after the text was read against it")
    args = parser.parse_args()
    live = read_build(_json(args.stats), _json(args.inputs), args.date, json.loads(BUILD_FILE.read_text(encoding="utf-8"))["counts"]) if args.stats else None
    if args.write_build:
        BUILD_FILE.write_text(json.dumps(live, indent=1) + "\n", encoding="utf-8")
    build(args.output, live)
