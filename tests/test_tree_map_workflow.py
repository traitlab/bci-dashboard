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
    assert "font-size:26px" in page and "266,066" in page


def test_the_build_is_read_from_the_two_files_of_the_map_and_holds_whole_numbers_only(builder, tmp_path):
    import gzip
    base = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    stats = {"runs": [{"run": run, "n": 5} for run in ("closeup-waypoint", "avuelo", "trail_rtk_2025", "trail_no_rtk_2026")], "views": {"trees": 9, "held": ["a", "b"]},
             "right": {"relabelled": [4, 3, 2, 1]}, "trees": 7, "observations": 8, "labelled": 6, "labelbox": 5,
             "outlines": {"layers": {"island-20250616": 1, "plots": 2, "labels": 3}, "sources": {"labels/" + key: 4 for key in ("trail_rtk_2025", "trail_no_rtk_2026", "avuelo", "closeup_benchmark", "closeup")}},
             "layers": {key: 1 for key in ("island-20250616", "plots", "island-20250616,plots", "island-20250616,labels", "island-20250616,plots,labels")},
             "sets": {key: 2 for key in ("guess:june-model-mosaic", "guess:june-model-photos", "label:closeup", "waypoint:closeup-waypoint")}, "origins": {"Manual,Predicted": 3}, "month_sets": {"": 1}}
    (tmp_path / "stats.json").write_bytes(gzip.compress(json.dumps(stats).encode()))
    build = builder.read_build(builder._json(tmp_path / "stats.json"), {"code": "abcdef0123", "config": "/a/path"}, "2027-01-05")
    assert build["code"] == "abcdef0" and build["counts"]["trees held out"] == 2 and build["counts"]["trees that disagree"] == 3 and build["counts"]["placed photos"] == 5
    assert set(build) == set(base) and all(type(count) is int for count in build["counts"].values())
    with pytest.raises(SystemExit, match="has no labelled"):
        builder.read_build({key: value for key, value in stats.items() if key != "labelled"}, {"code": "abcdef0"}, "2027-01-05")
    with pytest.raises(SystemExit, match="no code version"):
        builder.read_build(stats, {}, "2027-01-05")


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
