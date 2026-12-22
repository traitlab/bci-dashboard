"""The page that shows how the tree map is built: one box and one text per file, layer, rule and output, and no link out of the site."""

import json
import re

import pytest
from conftest import DASHBOARD, load


@pytest.fixture(scope="module")
def builder():
    return load("_build_tree_map_workflow_under_test", DASHBOARD / "build_tree_map_workflow.py")


@pytest.fixture(scope="module")
def workflow_page(builder, tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / builder.PAGE
    builder.build(out)
    return out.read_text(encoding="utf-8")


def test_the_page_has_the_nav_and_every_placeholder_is_filled(workflow_page):
    page = workflow_page
    assert "__" not in page and "\u2014" not in page
    assert 'aria-current="page">How the map is built</a>' in page and 'class="site-stamp"' not in page
    assert '<main id="main-content" tabindex="-1">' in page and "the build of 22 Dec 2026" in page


def test_every_box_has_a_link_in_the_diagram_and_its_text_below(builder, workflow_page):
    page = workflow_page
    nodes = [node[0] for node in builder.assets.NODES]
    assert len(nodes) == len(set(nodes)) == 19
    for key in nodes:
        assert f'id="n-{key}" href="#{key}"' in page and '<article class="ref' in page and f'id="{key}"><header>' in page, key
    # every link inside the page lands on something: a box, its text, or a heading in the list beside the text
    assert set(re.findall(r'href="#([a-z0-9-]+)"', page)) <= set(re.findall(r' id="([a-z0-9-]+)"', page))
    assert all(f'<a href="#{key}">' in page.split('<nav class="rail"')[1].split("</nav>")[0] for key in (*nodes, "joins", "gaps"))


def test_every_arrow_joins_two_boxes_and_every_input_file_reaches_the_map(builder):
    assets = builder.assets
    stage = {node[0]: node[1] for node in builder.assets.NODES}
    assert all(a in stage and b in stage for a, b, _ in assets.EDGES)

    def reaches(key):
        return key == "map-files" or any(reaches(b) for a, b, _ in assets.EDGES if a == key)

    inputs = [key for key, number in stage.items() if number == 1]
    assert len(inputs) == 9 and all(reaches(key) for key in inputs)


def test_every_join_names_boxes_of_the_diagram_that_flow_into_the_box_where_they_meet(builder, workflow_page):
    page = workflow_page
    assets = builder.assets

    def reaches(key, end):
        return key == end or any(reaches(b, end) for a, b, _ in assets.EDGES if a == key)

    for a, _, b, _, where, _ in assets.JOINS:
        assert reaches(a, where) and reaches(b, where), (a, b, where)
    assert page.count("<tr>") >= len(assets.JOINS) + 1 and "Which column joins which file" in page


def test_every_input_file_states_its_version(builder):
    for key, stage, *_, facts, _ in builder.assets.NODES:
        version = dict(facts).get("Version", "")
        assert (stage == 1) == bool(version), key
        assert not version or "<code>" in version or "not recorded" in version or "does not record" in version, key


def test_the_counts_live_in_the_assets_file_only(builder):
    assert not re.search(r"\d,\d{3}", (DASHBOARD / "build_tree_map_workflow.py").read_text(encoding="utf-8"))
    assert ">Counts from <b>the build of 22 Dec 2026</b> · code 1c868e4</p>" in (DASHBOARD.parent / "docs" / builder.PAGE).read_text(encoding="utf-8")


def test_every_count_that_the_map_publishes_is_on_the_page(builder, workflow_page):
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    assert set(base["counts"]) == set(builder.COUNTS)
    for name, count in base["counts"].items():
        assert re.search(rf"(?<![\w,]){count:,}(?![\w,])", workflow_page), name


def test_a_later_map_build_changes_the_counts_and_the_build_line_with_no_edit(builder, tmp_path):
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    later = {"date": "2027-01-05", "code": "abcdef0", "counts": base["counts"] | {"trees that disagree": 301, "trees": 270001}}
    builder.build(tmp_path / "page.html", later)
    page, views = (tmp_path / "page.html").read_text(encoding="utf-8"), (tmp_path / "tree-map-views.json").read_text(encoding="utf-8")
    assert "<span>301 trees</span>" in page and "<dd>301</dd>" in page and "Of the 301 trees whose labels disagree now" in page
    assert "288" not in re.sub(r"<style.*?</style>|<script.*?</script>", "", page, flags=re.S) and '"301 trees"' in views
    assert "vector tiles of 270,001 trees" in page and "266,064" not in page + views
    assert "from <b>the build of 5 Jan 2027</b> · code abcdef0. The other counts are from <b>the build of 22 Dec 2026</b> · code 1c868e4." in page
    # numbers in styles, and counts the map does not publish, stay
    assert "font-size:26px" in page and "10,448" in page


def _stats():
    """A map's stats.json with every path of COUNTS, each count a different small number where it can be."""
    runs = [{"run": run, "kind": kind, "n": n} for run, kind, n in (("closeup-waypoint", "waypoint", 5), ("avuelo", "label", 6), ("trail_rtk_2025", "label", 7), ("trail_no_rtk_2026", "label", 8),
                                                                    ("r2", "guess", 100), ("v1.0-kd", "guess", 20))]
    return {"runs": runs, "views": {"trees": 9, "held": ["a", "b"]}, "right": {"relabelled": [4, 3, 2, 1]}, "trees": 700, "observations": 8, "labelled": 6, "labelbox": 50,
            "outlines": {"layers": {"island-20250616": 1, "plots": 2, "labels": 3}, "sources": {"labels/" + key: 40 for key in ("trail_rtk_2025", "trail_no_rtk_2026", "avuelo", "closeup_benchmark", "closeup")}},
            "layers": {key: 1 for key in ("island-20250616", "plots", "island-20250616,plots", "island-20250616,labels", "island-20250616,plots,labels", "labels")},
            "sets": {key: 30 for key in ("guess:june-model-photos", "label:closeup", "waypoint:closeup-waypoint")} | {"guess:june-model-mosaic": 12}, "month_sets": {"": 1, "2025-06": 10, "2025-06,2026-01": 5},
            "sources": {"labels/avuelo": 3, "labels/avuelo,labels/closeup": 2, "labels/trail_rtk_2025": 4, "labels/trail_no_rtk_2026": 1},
            "species_table": [{"name": "a", "test": 12}, {"name": "b", "test": 1}, {"name": "c", "test": 0}, {"name": "d", "test": 50, "rank": "genus"}]}


def test_the_build_is_read_from_the_two_files_of_the_map_and_holds_whole_numbers_only(builder, tmp_path):
    import gzip
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    stats = _stats()
    (tmp_path / "stats.json").write_bytes(gzip.compress(json.dumps(stats).encode()))
    build = builder.read_build(builder._json(tmp_path / "stats.json"), {"code": "abcdef0123", "config": "/a/path"}, "2027-01-05", base["counts"])
    counts = build["counts"]
    assert build["code"] == "abcdef0" and counts["trees held out"] == 2 and counts["trees that disagree"] == 3 and counts["placed photos"] == 5
    assert set(build) == set(base) and set(counts) == set(base["counts"]) and all(type(count) is int for count in counts.values())
    # sums and differences of what the map publishes
    assert counts["predictions"] == 120 and counts["crowns with a species"] == 21 and counts["named trail crowns"] == 15 and counts["trail crowns 2025 without a species"] == 33
    assert counts["close-up crowns without a species"] == 20 and counts["trees counted over all months"] == 15 and counts["trees with a prediction"] == 699 and counts["held trees with an island outline"] == 3 and counts["trees counted with no island outline"] == 3
    assert (counts["trees of the plot census"], counts["trees of the 2025 trail layer"], counts["trees of the 2026 trail layer"]) == (5, 4, 1)
    assert (counts["species on the map table"], counts["species with a score"], counts["species with 10 test crowns"]) == (3, 2, 1)
    with pytest.raises(SystemExit, match="has no labelled"):
        builder.read_build({key: value for key, value in stats.items() if key != "labelled"}, {"code": "abcdef0"}, "2027-01-05")
    with pytest.raises(SystemExit, match="has no species.named"):  # a derived count of a table the map does not publish
        builder.read_build({key: value for key, value in stats.items() if key != "species_table"}, {"code": "abcdef0"}, "2027-01-05")
    with pytest.raises(SystemExit, match="no code version"):
        builder.read_build(stats, {}, "2027-01-05")


def test_a_count_is_a_path_or_a_sum_or_difference_of_paths_and_is_a_whole_number(builder):
    stats = {"a": {"b": 10, "c,d": 4, "e/f-g": 3}, "h": [1, 2], "x": 2.5}
    assert builder._count(stats, "a.b") == 10 and builder._count(stats, "h") == 2
    assert builder._count(stats, "a.b + a.c,d - a.e/f-g + h") == 13
    for bad in ("a.b + ", "a.b + a.zz", "a.b +a.c,d", "a.b  - a.c,d"):
        with pytest.raises(LookupError):
            builder._count(stats, bad)
    with pytest.raises(SystemExit, match="x in stats.json of the map is not a whole number"):
        builder._count(stats, "x")
    with pytest.raises(SystemExit, match="a.b - x in stats.json of the map is not a whole number"):
        builder._count(stats, "a.b - x")
    with pytest.raises(SystemExit, match="below 0"):
        builder._count(stats, "a.c,d - a.b")


def test_a_count_under_database_keeps_its_typed_value_until_the_map_publishes_it(builder):
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))["counts"]
    stats = _stats()
    kept = builder.read_build(stats, {"code": "abcdef0"}, "2027-01-05", base)["counts"]
    assert kept["trees in the database"] == 266066 and kept["trees that are alive"] == 265564 and kept["labelled crown only"] == base["labelled crown only"]
    live = stats | {"database": {"trees": 1, "outlines": 2, "review": 3, "status": {"alive": 4}, "layers": {"labels": 5, "plots,labels": 6}, "named_off_island": 7}}
    followed = builder.read_build(live, {"code": "abcdef0"}, "2027-01-05", base)["counts"]
    assert [followed[name] for name in ("trees in the database", "outlines in the database", "cases to review", "trees that are alive", "labelled crown only", "plot and labelled crown",
                                         "named trees with no island outline")] == [1, 2, 3, 4, 5, 6, 7]
    # a path outside database stops the build, and so does a database path with no typed value to keep
    with pytest.raises(SystemExit, match="has no trees"):
        builder.read_build({key: value for key, value in stats.items() if key != "trees"}, {"code": "abcdef0"}, "2027-01-05", base)
    with pytest.raises(SystemExit, match="has no database.trees"):
        builder.read_build(stats, {"code": "abcdef0"}, "2027-01-05")


def test_a_sum_follows_the_map_and_nothing_historical_moves(builder, tmp_path):
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    later = {"date": "2027-01-05", "code": "abcdef0", "counts": base["counts"] | {"predictions": 623589, "trail crowns 2025 without a species": 6552, "species with 10 test crowns": 117}}
    builder.build(tmp_path / "page.html", later)
    page = (tmp_path / "page.html").read_text(encoding="utf-8")
    assert "5 runs · 623,589 predictions" in page and "623,588" not in page and "The 6,552 crowns without a species" in page and "117 of the 210 species" in page
    assert "235 are two different names" in page and "281 trees whose labels then disagreed" in page


def test_the_page_names_no_token_project_id_or_address_of_labelbox(workflow_page):
    page = workflow_page
    assert "labelbox.com" not in page and not re.search(r"\b[a-z0-9]{25}\b", page)
    assert "Hugging Face dataset" in page and "not verified" in page


def test_the_counts_of_the_build_are_on_the_page(workflow_page):
    page = workflow_page
    for count in ("220,744", "73,876", "27,858", "641,070", "623,588", "266,066", "322,478", "266,064", "2,623", "37,473"):
        assert count in page, count


def test_the_page_counts_test_crowns_and_canopy_per_species_as_of_the_build(workflow_page):
    for sentence in ("In the build of 22 Dec 2026, 116 of the 210 species on the map table have at least 10 test crowns", "and 209 have at least one, so a score of their own",
                     "80 species add up to 90% of the canopy. Of those 80, 53 are among the 65 species that Release 2 and v1.0-kd name", "The best of the 80 is 85%."):
        assert sentence in workflow_page, sentence


def test_the_page_calls_nothing_and_links_no_map_or_bucket(workflow_page):
    page = workflow_page
    assert set(re.findall(r"https?://([a-z0-9.]+)", page)) == {"www.w3.org"}
    assert "fetch(" not in page and "<iframe" not in page and "<img" not in page


def test_two_boxes_name_the_trees_held_out_and_five_cards_open_the_map_in_a_view(workflow_page):
    page = workflow_page
    for key in ("disagree", "held"):
        assert f'id="n-{key}" href="#{key}"' in page and f'<article class="ref" id="{key}">' in page
    # the names are those of the View list on the map
    links = {"map-files": ("tree-map.html", "Every known tree"), "island-seg": ("tree-map.html#view=one-date", "Island segmentation of 16 June 2025"),
             "crown-table": ("tree-map.html#view=labelled", "Trees a person named"), "disagree": ("tree-map.html#view=disagree", "Trees that label sources name differently"),
             "held": ("tree-map.html#view=held", "Held out of the 16 June 2025 view")}
    for key, (href, name) in links.items():
        card = page.split(f'<article class="ref" id="{key}">' if key in ("disagree", "held", "map-files", "island-seg") else f'<article class="ref people" id="{key}">')[1].split("</article>")[0]
        assert card.count(f'<a href="{href}">Open the map view "{name}"</a>') == 1, key
    assert page.count("Open the map view") == 11  # five views of a step, and every input but the name lists and the Labelbox export
    assert "No map view: these lists hold names, not trees." in page
    assert "220,420 trees. The 220,744 outlines make 220,742 trees, because two trees hold two island outlines each." in page


def test_the_map_reads_a_view_per_input_and_a_path_per_view(builder, tmp_path):
    builder.build(tmp_path / "page.html")
    page, flow = (tmp_path / "page.html").read_text(), json.loads((tmp_path / "tree-map-views.json").read_text())
    boxes = {node[0]: node[4] for node in builder.assets.NODES}
    inputs = {node[0] for node in builder.assets.NODES if node[1] == 1}
    assert {view["id"] for view in flow["views"]} == (inputs | set(builder.assets.STEPS)) - {"island-seg", "name-lists", "labelbox"}  # the island file is the one-date view, and the Labelbox export links the same trees as the close-up crowns
    for view in flow["views"]:
        assert view["step"] == builder.assets.STEPS.get(view["id"], view["id"]) and view["name"] == builder.assets.VIEW_NAMES.get(view["id"], boxes.get(view["id"])) and view["key"] in ("layers", "sources", "lb", "lba")
        assert (f'<a href="tree-map.html#view={view["id"]}">Open the map view "{view["name"]}"</a>' in page)  # a view without a box is linked from the card of the box it starts at
    assert set(flow["paths"]) == {"", "one-date", "labelled", "disagree", "held"} | {view["id"] for view in flow["views"]}
    for path in flow["paths"].values():
        assert all(boxes[key] == title for key, title, _ in path)


def test_the_page_answers_the_meeting_questions(workflow_page):
    page = workflow_page
    for text in ("222,797", "2,055 trees", "235 are two different names", "33 are a genus", "Release 2 and v1.0-kd name 65", "cannot be predicted right by that run",
                 "export the trees in view as CSV or GeoPackage", "no licence for reuse yet", "How to read the map", "Show the predictions of", "Filter by image or label date"):
        assert text in page, text


def test_the_committed_page_is_the_one_the_source_builds(builder, workflow_page):
    """Pages publishes docs/ as committed, so a source edit without a rebuild never reaches the site."""
    committed = DASHBOARD.parent / "docs" / builder.PAGE
    assert committed.read_text(encoding="utf-8") == workflow_page, "run dashboard/build_tree_map_workflow.py and commit docs/"
