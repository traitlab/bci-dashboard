"""The page on the four inputs of the tree map."""

import json
import re

import pytest

from conftest import DASHBOARD, load


def test_the_page_is_built_from_the_recorded_map_build(tmp_path):
    builder = load("_build_input_data_under_test", DASHBOARD / "build_input_data.py")
    builder.build(tmp_path / builder.PAGE)
    page = (tmp_path / builder.PAGE).read_text(encoding="utf-8")
    assert (DASHBOARD.parent / "docs" / builder.PAGE).read_text(encoding="utf-8") == page, "run dashboard/build_input_data.py and commit docs/"
    body = page.split("</style>")[1]
    assert not re.search(r"__[A-Z_]+__|\{\w+\}", body)
    counts = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))["counts"]
    # every crown is in one row of the species list, so the list adds up to the layer
    listed = [int(n.replace(",", "")) for n in re.findall(r"<dd>([\d,]+)</dd>", body)]
    links = re.findall(r'href="tree-map\.html#only=(\w+)"', body)
    assert links[: len(builder.SPECIES)] == [row[0] for row in builder.SPECIES]
    assert set(counts["known_by"]) <= {row[0] for row in builder.SPECIES}
    assert sum(listed) == counts["crowns"] and f"<strong>{counts['crowns']:,}</strong>" in body
    assert 'class="sw"' in body and "Island mosaic" in body and "Labelbox export" in body
    assert "Where sources disagree" in body and "adjacent field crown within 2 m" in body
    assert "one close-up matches the field species" in body
    assert "Photo position within 2 m of the crown edge" in body and "30% of paired crowns" in body
    assert "Top one-way sister-species pairs" in body and "Spondias%20radlkoferi" in body
    assert '<details class="fullmap" id="full-map"><summary>Explore the full map and how it is built' in body
    assert 'href="tree-map-workflow.html">How the full map is built</a>' in body
    assert 'href="tree-map.html#view=all">Open the full map</a>' in body
    assert "Left out for now" not in body and "until the inputs above are agreed" not in body
    # the 4 regimes sum to the differ total, and the photo split sums to the photos total
    build_data = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    assert sum(build_data["differ_regimes"].values()) == counts["known_by"]["differ"]
    assert build_data["photos_split"]["single_photo"] + build_data["photos_split"]["multi_photo"] == counts["known_by"]["photos"]
    ed = build_data["edge_disagreement"]
    assert ed["near_paired"] + ed["interior_paired"] == counts["known_by"]["agree"] + counts["known_by"]["differ"]
    assert ed["near_differ"] + ed["interior_differ"] == counts["known_by"]["differ"]


def test_a_later_map_build_is_recorded_and_shown(tmp_path, monkeypatch):
    builder = load("_build_input_data_later", DASHBOARD / "build_input_data.py")
    stats = json.loads(builder.BUILD_FILE.read_text(encoding="utf-8"))
    monkeypatch.setattr(builder, "BUILD_FILE", tmp_path / "build.json")
    given = tmp_path / "stats.json"
    given.write_text(json.dumps(stats | {"labels_date": "2027-01-02", "differ": [["a crown"]]}), encoding="utf-8")
    builder.main([str(tmp_path / builder.PAGE), "--stats", str(given)])
    assert "2 January 2027" in (tmp_path / builder.PAGE).read_text(encoding="utf-8")
    assert json.loads(builder.BUILD_FILE.read_text(encoding="utf-8")) == stats | {"labels_date": "2027-01-02"}
    recorded = builder.BUILD_FILE.read_text(encoding="utf-8")
    given.write_text(json.dumps(stats | {"species_concordance": [["Ficus insipida", 9, 8, 1]]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="species_concordance"):
        builder.main([str(tmp_path / builder.PAGE), "--stats", str(given)])
    assert builder.BUILD_FILE.read_text(encoding="utf-8") == recorded
    given.write_text(json.dumps({"counts": stats["counts"]}), encoding="utf-8")
    with pytest.raises(SystemExit, match="lacks island_date"):
        builder.main([str(tmp_path / builder.PAGE), "--stats", str(given)])
