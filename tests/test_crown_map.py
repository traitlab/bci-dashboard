import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("build_crown_map", Path(__file__).parents[1] / "dashboard" / "build_crown_map.py")
build_crown_map = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_crown_map)


def test_the_crown_map_holds_the_taxon_tree_but_no_crowns(tmp_path):
    out = tmp_path / "crown-map.html"
    build_crown_map.build(out)
    page = out.read_text()
    assert "__" not in page.replace("__proto__", "")
    assert "Fabaceae" in page and 'aria-current="page"' in page
    for private in ("object-arbutus", "Signature", "label_name", "top1_correct"):
        assert private not in page


def test_every_family_in_the_tree_has_a_colour():
    colours = build_crown_map.tree_colours()
    tree = build_crown_map.taxon_tree()
    assert tree and all(family in colours for _, orders in tree for _, families in orders for family in families)


HEADER = "species,test_crowns,first_guess_right,in_top5,guessed\n"


def test_a_name_with_few_test_crowns_gets_counts_but_no_rate(tmp_path):
    source = tmp_path / "scores.csv"
    source.write_text(HEADER + "Common one,20,10,15,12\nRare one,3,3,3,3\nNever tested,0,0,0,2\n")
    out = tmp_path / "crown-map.html"
    build_crown_map.build(out, source)
    page = out.read_text()
    assert "checked on 23 labelled crowns" in page and "cover 2 names" in page and "<b>57% (13 of 23)</b>" in page
    assert "50% <small>10/20</small>" in page and "83% <small>10/12</small>" in page
    assert "<td>3/3</td>" in page and "100% <small>" not in page and "<td>0/2</td>" in page


def test_impossible_or_missing_scores_stop_the_build(tmp_path):
    source = tmp_path / "scores.csv"
    for body in ("", "More right than tested,2,3,3,3\n"):
        source.write_text(HEADER + body)
        with pytest.raises(ValueError):
            build_crown_map.scores(source)


def test_the_published_scores_cover_the_661_mosaic_test_crowns_the_map_states():
    assert sum(row["test_crowns"] for row in build_crown_map.scores()) == 661
