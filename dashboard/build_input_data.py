"""Build docs/input-data.html: the four inputs of the tree map and how they become one layer of crowns.

The counts are those of the map build in input/input_map_build.json. ``--stats stats.json``, the file bci-input-map writes,
records that build there first. The refresh does so with the live map on every run and does not commit it."""

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import site_navigation as site

PAGE = "input-data.html"
BUILD_FILE = Path(__file__).resolve().parent.parent / "input" / "input_map_build.json"
FULL_BUILD_FILE = BUILD_FILE.parent / "tree_map_build.json"
RECORDED = ("counts", "island_date", "labels_date", "differ_regimes", "differ_neighbour_expected", "asymmetric_pairs", "photos_split", "edge_disagreement", "species_concordance")

# title, count, by a person, one line, details
INPUTS = (
    ("Island segmentation", "canopyrs", False, "Crowns that CanopyRS outlined on the drone mosaic of the whole island, {island_date}.",
     "One mosaic, one date. {replaced} of these crowns gave way to a census crown. The outlines will be replaced once the island is segmented again."),
    ("Plot census crowns", "plot", True, "Crowns in the census plots, checked in the field, with their species.",
     "A model drew the first outlines on the island mosaic of 16 July 2024. Field crews checked each crown and redrew the wrong ones."),
    ("Trail census crowns", "trail", True, "Crowns along the trails that the census has visited, with their species.",
     "From the 2025 and the 2026 trail layer. {trail_unvisited} more trail crowns wait for a visit. Their outlines are not checked, so they stay out."),
    ("Close-up photos", "photos", True, "Drone photos of single crowns, with the species botanists gave them in Labelbox.",
     "From three Labelbox projects only: 2024_bci, 2024_BCI_old and 2024_BCI_plots, export of {labels_date}. {photo_crowns} crowns have a photo, and {closeup_named} of them got a species from it. Each links to its photo in Labelbox."),
)
RULES = (
    ("The census outline wins.", "A plot or trail crown takes the place of every CanopyRS crown it covers by half or more. All other crowns keep the CanopyRS outline. A tree in two censuses keeps its newest outline. The sum: {canopyrs} CanopyRS crowns, less {replaced} replaced, plus {plot} plot and {trail} trail crowns, less {older} older outlines of the same trees, is {crowns}."),
    ("A photo belongs to the crown below the drone.", "Its species goes to that crown. {unplaced} photos are over no crown."),
    ("No species overrules another.", "The field species and the close-up species stay side by side, so you can see where they disagree."),
    ("Existing splits stay.", "A crown that already was in training, validation or test stays there. Another {check} crowns, in the check plots, are marked as check. One of those plots, p25, also holds training crowns. {splits_not_placed} crowns with a split could not be found on this map. All other crowns have no split yet."),
)
# key, label, map swatch colour (Okabe-Ito, same as input_map.html), one-line explanation
SPECIES = (
    ("field", "Field census only", "#f0e442", "Named in a plot or trail census; no close-up species."),
    ("closeup", "Close-up photo only", "#56b4e9", "Named from a drone close-up in Labelbox; no field name."),
    ("agree", "Both, and they agree", "#009e73", "Field and close-up match, or one stops at the other's genus or family."),
    ("differ", "Both, and they disagree", "#d55e00", "Field census and close-up photo give different species. Needs review."),
    ("photos", "Photos disagree with each other", "#cc79a7", "Close-up labels give more than one species, on one photo or across photos."),
    ("none", "No species yet", "#ffffff", "Outlined on the island mosaic, with no species from either source."),
)

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>How the map is built</title><meta name="description" content="The four inputs of the tree map of Barro Colorado Island, and how they become one layer of crowns.">__FAVICON__<style>__SITE_CSS__
*{box-sizing:border-box}:root{--label:#5f4a2c;--label-soft:#f6ecdc;--label-line:#9a6c2f;--edge:#6d7d73}
main h1{margin:0 0 6px}main h2{font-size:18px;line-height:1.3;margin:40px 0 12px}main p{margin:0;max-width:68ch}.lede{color:var(--slate);font-size:16px}.stamp{margin-top:6px;font-size:13px;color:var(--slate)}
.build{margin:28px 0 0;display:grid;grid-template-columns:minmax(0,1fr) 56px minmax(0,.82fr);align-items:center}
.inputs{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.inputs details,.layer{background:var(--paper);border:1px solid var(--edge);border-radius:var(--radius)}
.inputs .people{background:var(--label-soft);border-color:var(--label-line)}
.inputs summary{list-style:none;cursor:pointer;padding:12px 16px;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 16px;color:var(--ink)!important;border-radius:var(--radius)}
.inputs summary::-webkit-details-marker{display:none}.inputs summary:hover{background:var(--pale)}.inputs .people summary:hover{background:#f1e2c8}
.inputs b,.layer b{font-weight:650}.inputs summary span{grid-column:1;color:var(--slate);font-size:14px}.inputs .people span,.inputs .people p{color:var(--label)}
.inputs summary i{grid-column:2;grid-row:2;place-self:end;font-style:normal;font-size:14px;color:var(--green);text-decoration:underline;text-underline-offset:3px}.inputs summary i:before{content:"More"}.inputs [open] summary i:before{content:"Less"}
.inputs p{padding:0 16px 14px;font-size:14px;color:var(--slate)}.inputs b,.layer dd,.layer strong{font-variant-numeric:tabular-nums}
.arrow{height:100%;position:relative}.arrow:before{content:"";position:absolute;inset:32px 28px 32px 8px;border:solid var(--edge);border-width:1.5px 1.5px 1.5px 0;border-radius:0 8px 8px 0}
.arrow:after{content:"";position:absolute;left:28px;right:9px;top:50%;border-top:1.5px solid var(--edge)}.arrow i{position:absolute;right:6px;top:calc(50% - 4px);border:solid transparent;border-width:5px 0 5px 9px;border-left-color:var(--edge)}
.layer{padding:20px}.layer strong{display:block;font-size:30px;line-height:1.15;font-weight:650;letter-spacing:-.6px;margin:2px 0 14px}
.layer p{padding-bottom:7px;font-size:14px;font-weight:600}.layer dl{margin:0;font-size:14px}.layer dl div{position:relative;display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:8px 4px;border-top:1px solid var(--line)}.layer dt{min-width:0}.layer dt a{color:var(--green);font-weight:600;text-underline-offset:3px}.layer dt a:after{content:"";position:absolute;inset:0}.layer dt span{display:block;margin-top:2px;padding-left:20px;font-size:12px;color:var(--slate);line-height:1.35}.sw{display:inline-block;width:12px;height:12px;margin-right:8px;vertical-align:-1px;border-radius:2px;border:1px solid var(--edge)}.layer dl div:hover{background:var(--pale)}.layer dd{margin:0;font-weight:600;flex:none}
.open{display:inline-flex;align-items:center;min-height:44px;margin-top:14px;padding:0 16px;border-radius:var(--radius);background:var(--green);color:#fff;text-decoration:none;font-weight:600}.open:hover{background:#1b4333}
.key{margin-top:12px!important;font-size:14px;color:var(--slate)}.key i{display:inline-block;width:14px;height:14px;margin-right:6px;vertical-align:-2px;border-radius:3px;background:var(--label-soft);border:1px solid var(--label-line)}
.rules{margin:0;padding-left:22px;display:grid;gap:10px;max-width:72ch}.rules b{font-weight:650}
.pairs{margin:12px 0 0;max-width:72ch;background:var(--paper);border:1px solid var(--line);border-radius:var(--radius);padding:8px 14px}.pairs summary{cursor:pointer;font-weight:600;color:var(--green);padding:4px 0}.pairs p{margin:8px 0 4px;font-size:14px;color:var(--slate)}.pairs ul{margin:8px 0 4px;padding-left:20px;display:grid;gap:6px;font-size:14px}.pairs em{font-style:italic}
.fullmap{margin:14px 0 0;max-width:72ch;background:var(--paper);border:1px solid var(--edge);border-radius:var(--radius);padding:12px 18px}.fullmap summary{cursor:pointer;font-weight:650;color:var(--green);padding:6px 0;font-size:15px}.fullmap[open] summary{border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:14px}
.fullstats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:0 0 16px;padding:0 0 14px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}.fullstats dt{font-size:12px;font-weight:650;color:var(--slate)}.fullstats dd{margin:2px 0 0;font-size:13px;color:var(--slate);line-height:1.4}.fullstats strong{display:block;font-size:22px;line-height:1.2;font-weight:650;color:var(--ink);margin-bottom:2px}
.fulladds{margin:0 0 16px;padding-left:20px;display:grid;gap:8px;font-size:14px}.fulladds b{font-weight:650}
.fullactions{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px;padding-top:4px}.fullactions .open{margin-top:0}.fullactions a:not(.open){display:inline-flex;align-items:center;min-height:44px;font-size:14px;font-weight:600}
.fulljumps{margin:8px 0 0;font-size:13px;color:var(--slate);display:flex;flex-wrap:wrap;align-items:center;gap:0 12px}.fulljumps a{display:inline-flex;align-items:center;min-height:36px}
@media(max-width:800px){.build{grid-template-columns:minmax(0,1fr)}.arrow{height:36px}.arrow:before{display:none}.arrow:after{left:50%;right:auto;top:4px;bottom:8px;border-top:0;border-left:1.5px solid var(--edge)}.arrow i{right:auto;left:calc(50% - 4px);top:auto;bottom:3px;border-width:9px 5px 0;border-color:var(--edge) transparent transparent}}
@media(max-width:640px){.fullstats{grid-template-columns:minmax(0,1fr);gap:10px}}
@media print{.open{display:none}}
</style></head><body data-workspace="reports">__SITE_NAV__<main id="main-content" tabindex="-1">
<h1>How the map is built</h1><p class="lede">Four inputs become one layer of tree crowns. No model predicts a species here.</p><p class="stamp">Island mosaic __ISLAND_DATE__ &middot; Labelbox export __LABELS_DATE__</p>
<div class="build"><ul class="inputs">__INPUTS__</ul><div class="arrow" aria-hidden="true"><i></i></div>
<section class="layer" aria-labelledby="layer"><b id="layer">One layer of crowns</b><strong>__CROWNS__</strong><p>Where the species comes from</p><dl>__SPECIES__</dl><a class="open" href="tree-map.html">Open the tree map</a></section></div>
<p class="key"><i></i>A person checked or named these.</p>
<h2>How four become one</h2><ol class="rules">__RULES__</ol>
__CONFLICTS__
<h2>Full map with model predictions</h2><p class="lede">The default tree map above holds only the four verified inputs. A separate full map layers crown-classifier predictions, plot-mosaic outlines and multi-date tree histories on top.</p>
__FULL_MAP__
</main></body></html>
"""


def _conflicts_section(stats):
    regimes = stats.get("differ_regimes")
    photos = stats.get("photos_split")
    if not regimes and not photos:
        return ""
    items = []
    if regimes:
        expected = stats.get("differ_neighbour_expected")
        near_note = f" (against {expected} expected by chance in the 15 to 40 m ring)" if expected is not None else ""
        items.append(
            f'<li><b><a href="tree-map.html#only=differ">Both, and they disagree ({sum(regimes.values()):,})</a>:</b> '
            f'{regimes["genus"]:,} are two species in the same genus, '
            f'{regimes["rank"]:,} have one name stopping at genus or family, '
            f'{regimes["neighbour"]:,} match an adjacent field crown within 2 m{near_note}, '
            f'and {regimes["other"]:,} are other cross-genus pairs.</li>'
        )
    if photos:
        total = photos["single_photo"] + photos["multi_photo"]
        corrob = photos.get("field_corroborated")
        corrob_note = f", and on {corrob:,} of those one close-up matches the field species" if corrob else ""
        items.append(
            f'<li><b><a href="tree-map.html#only=photos">Photos disagree with each other ({total:,})</a>:</b> '
            f'{photos["single_photo"]:,} carry conflicting labels on a single photo in Labelbox and '
            f'{photos["multi_photo"]:,} disagree across two or more photos; '
            f'{photos["with_field"]:,} of the {total:,} also carry a field census species{corrob_note}.</li>'
        )
    edge = stats.get("edge_disagreement")
    if edge and edge.get("near_paired") and edge.get("interior_paired"):
        near_pct = round(100 * edge["near_differ"] / edge["near_paired"])
        int_pct = round(100 * edge["interior_differ"] / edge["interior_paired"])
        co_near = edge.get("closeup_only_near")
        co_total = stats.get("counts", {}).get("known_by", {}).get("closeup")
        co_note = (f" {co_near:,} of the {co_total:,} close-up-only crowns also sit within "
                   f"{edge['near_m']:g} m of the crown edge.") if co_near and co_total else ""
        items.append(
            f'<li><b>Photo position within {edge["near_m"]:g} m of the crown edge:</b> '
            f'sources disagree on {near_pct}% of paired crowns ({edge["near_differ"]:,} of {edge["near_paired"]:,}), '
            f'against {int_pct}% deeper inside ({edge["interior_differ"]:,} of {edge["interior_paired"]:,}).{co_note}</li>'
        )
    pairs = stats.get("asymmetric_pairs") or []
    pair_block = ""
    if pairs:
        forward = sum(fwd for _, _, fwd, _ in pairs)
        rows = "".join(
            f'<li><a href="tree-map.html#species={quote(f_sp)}"><em>{f_sp}</em></a> in the field, '
            f'<a href="tree-map.html#species={quote(c_sp)}"><em>{c_sp}</em></a> from close-up: '
            f'{fwd:,} crowns ({rev:,} in the reverse direction)</li>'
            for f_sp, c_sp, fwd, rev in pairs
        )
        genus_note = f" of the {regimes['genus']:,} same-genus disagreements" if regimes else ""
        pair_block = (
            f'<details class="pairs"><summary>Top one-way sister-species pairs ({forward:,}{genus_note})</summary>'
            f'<ul>{rows}</ul></details>'
        )
    return '<h2>Where sources disagree</h2><ul class="rules">' + "".join(items) + "</ul>" + pair_block


def _full_map_section(full_build=None):
    if full_build is None and FULL_BUILD_FILE.is_file():
        full_build = json.loads(FULL_BUILD_FILE.read_text(encoding="utf-8"))
    counts = (full_build or {}).get("counts") or {}
    trees = counts.get("trees", 0)
    preds = counts.get("predictions", 0)
    named = counts.get("trees a person named", 0)
    with_pred = counts.get("trees with a prediction", 0)
    species = counts.get("species on the map table", 0)
    test10 = counts.get("species with 10 test crowns", 0)
    island = counts.get("island outlines", 0)
    plot = counts.get("plot outlines", 0)
    labelled = counts.get("labelled crowns", 0)
    summary_counts = f" ({trees:,} trees, {preds:,} predictions)" if trees and preds else ""
    stats_dl = (
        '<dl class="fullstats">'
        f'<div><dt>Linked trees</dt><dd><strong>{trees:,}</strong>{named:,} named by people; {with_pred:,} with a model prediction</dd></div>'
        f'<div><dt>Model predictions</dt><dd><strong>{preds:,}</strong>5 crown-classifier runs across {species:,} species ({test10:,} with 10+ test crowns)</dd></div>'
        f'<div><dt>Combined layers</dt><dd><strong>3</strong>{island:,} island outlines, {plot:,} plot-mosaic outlines, {labelled:,} labelled crowns</dd></div>'
        '</dl>'
    ) if trees else ""
    return (
        f'<details class="fullmap" id="full-map">'
        f'<summary>Explore the full map and how it is built{summary_counts}</summary>'
        + stats_dl
        + '<ul class="fulladds">'
          '<li><b>Crown-classifier predictions:</b> five model runs on whole-island and plot mosaics beside human labels and per-species accuracy scores.</li>'
          '<li><b>Multi-date tree history:</b> overlapping outlines across censuses and mosaics linked into persistent tree IDs with dated records.</li>'
          '<li><b>Direct data export:</b> download any filtered view as CSV or GeoPackage for QGIS and ArcGIS Pro.</li>'
          '</ul>'
        + '<div class="fullactions">'
          '<a class="open" href="tree-map.html#view=all">Open the full map</a>'
          '<a href="tree-map-workflow.html">How the full map is built</a>'
          '</div>'
        + '<p class="fulljumps"><span>Jump to diagram section:</span>'
          '<a href="tree-map-workflow.html#link">How outlines link</a>'
          '<a href="tree-map-workflow.html#predictions">Model runs</a>'
          '<a href="tree-map-workflow.html#gaps">Recorded gaps</a>'
          '</p>'
        + '</details>'
    )


def build(output, stats=None, full_build=None):
    stats = stats or json.loads(BUILD_FILE.read_text(encoding="utf-8"))
    counts = stats["counts"]
    text = {name: f"{n:,}" for name, n in counts.items() if isinstance(n, int)}
    text["unplaced"] = f"{counts['photos'] - counts['photos_placed']:,}"
    text["older"] = f"{counts['canopyrs'] - counts['replaced'] + counts['plot'] + counts['trail'] - counts['crowns']:,}"
    text["check"] = f"{counts['split']['check']:,}"
    for name in ("island_date", "labels_date"):
        day = date.fromisoformat(stats[name])
        text[name] = f"{day.day} {day:%B %Y}"
    inputs = "".join(
        f'<li><details{" class=people" if people else ""}><summary><b>{title}</b><b>{text[count]}</b><span>{line.format(**text)}</span><i></i></summary><p>{more.format(**text)}</p></details></li>'
        for title, count, people, line, more in INPUTS)
    parts = {
        "__FAVICON__": site.FAVICON, "__SITE_CSS__": site.CSS, "__SITE_NAV__": site.navigation(PAGE), "__INPUTS__": inputs, "__CROWNS__": text["crowns"],
        "__ISLAND_DATE__": text["island_date"], "__LABELS_DATE__": text["labels_date"],
        "__SPECIES__": "".join(
            f'<div><dt><i class="sw" style="background:{colour}" aria-hidden="true"></i><a href="tree-map.html#only={key}">{name}</a><span>{why}</span></dt><dd>{counts["known_by"].get(key, 0):,}</dd></div>'
            for key, name, colour, why in SPECIES),
        "__RULES__": "".join(f"<li><b>{rule}</b> {why.format(**text)}</li>" for rule, why in RULES),
        "__CONFLICTS__": _conflicts_section(stats),
        "__FULL_MAP__": _full_map_section(full_build),
    }
    Path(output).write_text(re.sub("|".join(parts), lambda found: parts[found.group()], HTML), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the page on the inputs of the tree map.")
    parser.add_argument("output", nargs="?", default="docs/" + PAGE)
    parser.add_argument("--stats", help="stats.json of a later map build, recorded in input/input_map_build.json")
    args = parser.parse_args(argv)
    stats = None
    if args.stats:
        given = json.loads(Path(args.stats).read_text(encoding="utf-8"))
        if missing := [name for name in RECORDED if name not in given]:
            raise SystemExit("the map's stats.json lacks " + ", ".join(missing))
        stats = {name: given[name] for name in RECORDED}
        # the health page reads these rows from the recorded file, in the build of the whole site
        if any([type(value) for value in row] != [str, int, int] for row in stats["species_concordance"]):
            raise SystemExit("the map's species_concordance rows are not species, crowns named twice, crowns that agree")
    build(args.output, stats)
    if stats:
        BUILD_FILE.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
