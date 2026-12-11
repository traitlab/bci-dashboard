"""Growth form: the coverage guard, the per-form accuracy rows and the panel."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from conftest import REPO, _on_path


@pytest.fixture(scope="session")
def gf():
    with _on_path(REPO / "dashboard"):
        import growth_form
        import page
        yield SimpleNamespace(mod=growth_form, page=page)


def rec(gt, guess):
    return {"gt": gt, "ranked": [(guess, 0.9)]}


RECS = [rec("a", "a"), rec("a", "b"), rec("b", "b"), rec("c", "a"), rec("z", "z")]
FORMS = {"a": "tree", "b": "tree", "c": "liana"}  # z is not in the file


def test_rows_count_frames_hits_and_species_per_form(gf):
    assert gf.mod.rows(RECS, FORMS) == [
        {"growth_form": "tree", "n_scored": 3, "n_correct_top1": 2, "n_species": 2},
        {"growth_form": "liana", "n_scored": 1, "n_correct_top1": 0, "n_species": 1},
        {"growth_form": "unknown", "n_scored": 1, "n_correct_top1": 1, "n_species": 1}]
    assert gf.mod.rows([], FORMS) == []


def test_panel_gives_each_rate_its_count(gf):
    assert gf.page.PANELS["growth"] == ("model-health", gf.mod.p_growth_form)
    assert "growth" in gf.page.EXTERNAL_PANELS
    html = gf.mod.p_growth_form(SimpleNamespace(growth_forms=gf.mod.rows(RECS, FORMS),
                                                growth_split=gf.mod.split(RECS, FORMS),
                                                boxes_split=gf.mod.boxes_split(RECS, FORMS, None)))
    assert "66.7% of 3" in html and "0.0% of 1" in html and "100.0% of 1" in html
    assert "Crop shows the labelled plant" in html and "World Checklist of Vascular Plants (WCVP)" in html
    assert "input/growth_form.csv" not in html
    assert "No frame" in gf.mod.p_growth_form(SimpleNamespace(growth_forms=[]))


def gated(gt, guess, coverage):
    return {**rec(gt, guess), "crop_coverage": coverage, "crop_dominant": None}


# t1, t2 trees; l1 liana; p palm. Two tree-vs-liana errors (one each way round),
# one tree-for-tree, one palm-for-tree mix, one guess missing from the file.
SPLIT_RECS = [gated("t1", "t1", 0.9), gated("t1", "l1", 0.9), gated("l1", "t2", 0.1),
              gated("t1", "t2", 0.9), gated("t2", "p", 0.9), gated("t2", "zz", 0.9),
              gated("l1", "l1", 0.9)]
SPLIT_FORMS = {"t1": "tree", "t2": "tree", "l1": "liana", "p": "palm"}


def test_split_separates_tree_vs_liana_from_same_form_errors_gated_and_not(gf):
    s = gf.mod.split(SPLIT_RECS, SPLIT_FORMS)
    a, g = s["all"], s["gated"]
    assert (a["n"], a["n_wrong"], a["n_tree_liana"], a["n_same_form"], a["n_other_form"]) == (7, 5, 2, 1, 2)
    assert (a["n_kept"], a["n_correct"]) == (5, 2)
    # Per species: t1 1/3, l1 1/2, t2 0/2 counted; t1 1/2, l1 1/1, t2 0/2 left out.
    assert a["macro_top1"] == pytest.approx((1 / 3 + 1 / 2 + 0) / 3)
    assert a["macro_top1_kept"] == pytest.approx((1 / 2 + 1 + 0) / 3)
    # The gate drops the 0.1-coverage frame, the liana-labelled tree guess.
    assert (g["n"], g["n_wrong"], g["n_tree_liana"]) == (6, 4, 1)
    assert gf.mod.tree_liana(rec("t1", "t1"), SPLIT_FORMS) is False


def test_direction_names_which_of_the_two_was_labelled(gf):
    assert gf.mod.direction(rec("t1", "l1"), SPLIT_FORMS) == "label is the tree, prediction the liana"
    assert gf.mod.direction(rec("l1", "t2"), SPLIT_FORMS) == "label is the liana, prediction the tree"
    assert gf.mod.direction(rec("t1", "t2"), SPLIT_FORMS) == ""
    assert gf.mod.direction(rec("t1", "zz"), SPLIT_FORMS) == ""


def test_split_of_nothing_has_no_rate(gf):
    d = gf.mod.split([], SPLIT_FORMS)["all"]
    assert (d["n"], d["n_wrong"], d["macro_top1"], d["macro_top1_kept"]) == (0, 0, None, None)


def test_headline_note_names_the_counts_and_both_rates_or_stays_silent(gf):
    html = gf.mod.headline_note(SimpleNamespace(growth_split=gf.mod.split(SPLIT_RECS, SPLIT_FORMS)))
    assert "2 of the 5 wrong top predictions are a tree and a liana" in html
    assert "over 7 frames" in html and "(5 frames)" in html
    assert "1 of 4 wrong top predictions are a tree and a liana, over 6 frames" in html
    assert "a lower bound: 1 wrong top predictions have an unknown form" in html
    assert "two plants in the frame" in html and "most often" not in html
    assert gf.mod.headline_note(SimpleNamespace(growth_split=gf.mod.split(RECS[:3], FORMS))) == ""


def test_attach_adds_the_column_and_unknown_rows_count_as_covered(gf):
    rows = [{"species": "a"}, {"species": "q"}]
    gf.mod.attach(rows, {"a": "tree", "q": "unknown"})
    assert [r["growth_form"] for r in rows] == ["tree", "unknown"]


def test_attach_shows_a_species_the_file_lacks_as_unknown_and_names_it(gf, capsys):
    rows = [{"species": "a"}, {"species": "m"}, {"species": "n"}]
    assert gf.mod.attach(rows, {"a": "tree"}) == ["m", "n"]
    assert [r["growth_form"] for r in rows] == ["tree", "unknown", "unknown"]
    assert "2 species, shown as unknown: m, n." in capsys.readouterr().err


def test_species_table_filters_on_growth_form(gf):
    import assets
    out = assets.filterable_table([("Species", False)], [["a"], ["b"]], options=[],
                                  row_attrs=[' data-form="tree"', ' data-form="liana"'],
                                  forms=["liana", "tree"])
    assert 'id="form-filter"' in out and '<option value="liana">liana</option>' in out
    assert 'data-form="tree"' in out
    assert 'id="form-filter"' not in assets.filterable_table([("Species", False)], [["a"]], options=[])


# s1 s2 s3 single-taxon (s3's box is the prediction, not the label), m1 m2 m3 mixed
# (m1 a hit, m2 predicts the second boxed taxon, a liana for a tree, m3 neither),
# n1 has no boxes.
BOX_RECS = [{**gated(gt, guess, 0.9), "global_key": gk} for gk, gt, guess in (
    ("comb_s1", "t1", "t1"), ("comb_s2", "t2", "t2"), ("comb_s3", "t1", "t2"),
    ("comb_m1", "t1", "t1"), ("comb_m2", "t1", "l1"), ("comb_m3", "t1", "zz"),
    ("comb_n1", "t1", "t1"))]
BOX_CSV = ("base_image,x_min,y_min,x_max,y_max,width,height,lb_label\n"
           + "".join(f"{b},0,0,9,9,4000,3000,{n}\n" for b, n in (
               ("s1", "t1"), ("s2", "t2"), ("s3", "t2"), ("s3", "t2"), ("m1", "t1"), ("m1", "l1"),
               ("m2", "t1"), ("m2", "l1"), ("m3", "t1"), ("m3", "l1"))))


def test_boxes_score_any_boxed_taxon_on_mixed_photos_only(gf, tmp_path):
    p = tmp_path / "export_boxes.csv"
    assert gf.mod.boxed_taxa(str, p) is None
    p.write_text(BOX_CSV)
    boxed = gf.mod.boxed_taxa(str, p)
    assert boxed["comb_m1"] == {"t1", "l1"} and boxed["comb_s3"] == {"t2"}
    a = gf.mod.boxes_split(BOX_RECS, SPLIT_FORMS, boxed)["all"]
    assert (a["n"], a["n_boxed"], a["n_single"], a["single_hit"]) == (7, 6, 3, 2)
    assert a["single_box_only"] == 1
    assert (a["n_mixed"], a["mixed_hit"], a["mixed_any"], a["gained_tl"]) == (3, 1, 2, 1)
    assert gf.mod.boxes_split(BOX_RECS, SPLIT_FORMS, None)["all"]["n_boxed"] == 0


def test_panel_states_the_boxes_table_or_says_there_is_none(gf, tmp_path):
    p = tmp_path / "export_boxes.csv"
    p.write_text(BOX_CSV)
    c = {"growth_forms": gf.mod.rows(BOX_RECS, SPLIT_FORMS),
         "growth_split": gf.mod.split(BOX_RECS, SPLIT_FORMS)}
    html = gf.mod.p_growth_form(SimpleNamespace(
        **c, boxes_split=gf.mod.boxes_split(BOX_RECS, SPLIT_FORMS, gf.mod.boxed_taxa(str, p))))
    assert "Photos with boxes" in html and "6 of 7" in html
    assert "33.3% of 3" in html and "66.7% of 3" in html and "1 of 1" in html
    html = gf.mod.p_growth_form(SimpleNamespace(
        **c, boxes_split=gf.mod.boxes_split(BOX_RECS, SPLIT_FORMS, None)))
    assert "has boxes in the export" in html and "Photos with boxes" not in html
