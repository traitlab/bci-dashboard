"""The three bci-crown-ops panels: a waiting state without their file, and what they say with it."""

from __future__ import annotations

import re

import pytest
from conftest import REPO, _on_path


@pytest.fixture()
def cp(tmp_path, monkeypatch):
    with _on_path(REPO / "dashboard"):
        import crown_ops_panels
        import page
        monkeypatch.setattr(crown_ops_panels, "DIR", str(tmp_path))
        crown_ops_panels.page = page
        yield crown_ops_panels


def write(cp, name, text):
    with open(f"{cp.DIR}/{name}", "w", encoding="utf-8") as f:
        f.write(text)


QUEUE = ("rank,pred_id,tree_id,pred_sp6,confidence,disagreement,n_runs,expected_error,reason,control,x\n"
         "2,b,T2,CECOBI,0.5,0.5,4,0.256,r,0,z\n"
         "1,a,T1,TRI2TU,0.91,0.5,2,0.4,r,0,z\n"
         "3,c,T3,HYBAAA,0.3,0.0,3,0.05,r,0,z\n")
HEAD = "group,crowns,queued,n,errors,rate,lo,hi\n"


def test_panels_are_registered_and_wait_without_their_file(cp):
    # the published queue page is the catalog one, so it has to carry them too
    for panels in (cp.page.INTERNAL_PANELS, cp.page.CATALOG_PANELS):
        assert "crown-queue" in panels and "crown-changes" in panels
    assert "crown-audit" in cp.page.EXTERNAL_PANELS
    for build, title, waits in ((cp.p_crown_queue, "Crowns to label next", "the queue file from bci-crown-ops"),
                                (cp.p_crown_audit, "predicted wrong", "the lab to label a randomly drawn batch"),
                                (cp.p_crown_changes, "What labelling changed for crowns", "labelbox_labels.csv")):
        html = build(None)
        assert title in html and waits in html and "<table" not in html and "<td" not in html
    write(cp, "label_queue.csv", "rank,tree_id\n1,T1\n")  # an older queue, no expected_error
    assert "the queue file from bci-crown-ops" in cp.p_crown_queue(None)
    assert cp.page.render(None, ("crown-queue",)).count("<details") == 1


def test_queue_rows_come_in_rank_order_with_k_of_n(cp):
    write(cp, "label_queue.csv", QUEUE)
    html = cp.p_crown_queue(None)
    assert "The queue holds 3 crowns" in html
    assert html.index("T1") < html.index("T2") < html.index("T3")
    assert ">1 of 2</td>" in html and ">2 of 4</td>" in html and ">0 of 3</td>" in html
    assert ">26%</td>" in html and ">91%</td>" in html


def test_queue_shows_the_first_fifty_only(cp):
    write(cp, "label_queue.csv", QUEUE.splitlines()[0] + "\n"
          + "".join(f"{i},p,T{i},S,0.5,0.5,2,0.1,r,0,z\n" for i in range(1, 61)))
    html = cp.p_crown_queue(None)
    assert "The queue holds 60 crowns; the first 50 are shown" in html and "<td>T50</td>" in html
    assert "<td>T51</td>" not in html


def test_queue_names_the_species_in_words_and_says_a_shared_value_once(cp):
    head = "rank,tree_id,top1_name,pred_sp6,confidence,disagreement,n_runs,expected_error\n"
    write(cp, "label_queue.csv", head
          + "1,570dea26-6ef7-5061,Cecropia insignis,CECRIN,0.05,0.8,5,0.94\n"
          + "2,565b1fe8-dbd6-5fb2,Rubiaceae,,0.06,0.8,5,0.94\n")
    html = cp.p_crown_queue(None)
    assert '<span class="sp">Cecropia insignis</span>' in html and "<td>Rubiaceae</td>" in html
    assert "CECRIN" not in html and "<td>570dea26</td>" in html and "6ef7" not in html
    assert ("For every crown shown, 4 of 5 model runs disagree on the name and "
            "the chance the prediction is wrong is 94%.") in html
    assert "Runs that disagree</th>" not in html and ">5%</td>" in html


def test_audit_bands_read_in_words_from_agree_to_disagree(cp):
    write(cp, "audit_estimate.csv", HEAD + '"audit, over 0.6 disagree",10,5,0,0,,,\n'
          '"audit, under 0.4 of runs disagree",100,50,0,0,,,\nall eligible crowns,110,55,0,0,,,\n')
    html = cp.p_crown_audit(None)
    assert html.index("Runs mostly agree") < html.index("Runs mostly disagree") < html.index("All bands together")
    # nothing labelled: the wrong count is a dash beside the share, not a zero
    assert "audit," not in html and html.count(">-</td>") == 6


def test_audit_lead_gives_the_estimate_and_its_interval(cp):
    write(cp, "audit_estimate.csv", HEAD + "low,100,50,40,4,0.1,0.03,0.2\n"
          "all eligible crowns,1000,200,200,82,0.41,0.35,0.47\n")
    html = cp.p_crown_audit(None)
    assert ("About 41% of the island's unlabelled crowns are named wrong "
            "(95% interval 35% to 47%), from 200 randomly drawn crowns") in html
    assert "10% (3% to 20%)" in html and "whole-island map" in html and "cannot name" in html


def test_audit_without_rates_says_when_the_estimate_appears(cp):
    write(cp, "audit_estimate.csv", HEAD + "low,100,50,0,0,,,\nhigh,100,50,3,1,0.3,0.1,0.6\n"
          "all eligible crowns,1000,200,3,1,,,\n")
    html = cp.p_crown_audit(None)
    assert "The batch of 200 crowns is drawn and 3 are labelled so far" in html
    assert "appears when every band has a labelled crown" in html
    assert not re.search(r"\bnan\b", html.lower()) and ">-</td>" in html


LABELS = "pred_id,name,sp6,date\n"
CHANGES_QUEUE = ("rank,pred_id,tree_id,top1_name,pred_sp6\n"
                 "1,a,TREE0001-xxxx,Cecropia insignis,CECRIN\n"
                 "2,b,TREE0002-xxxx,Rubiaceae,\n"
                 "3,c,TREE0003-xxxx,Hybanthus prunifolius,HYBAPR\n"
                 "4,d,TREE0004-xxxx,Ficus insipida,FICUIN\n")


def test_changes_counts_agreeing_and_differing_labels(cp):
    write(cp, "label_queue.csv", CHANGES_QUEUE)
    write(cp, "labelbox_labels.csv", LABELS + "a,Cecropia insignis,CECRIN,2025-01-01\n"
          "b,Rubiaceae,,2025-01-01\nc,Ficus insipida,FICUIN,2025-01-02\n"
          "d,Cecropia insignis,CECRIN,2025-01-02\nz,Inga sp,INGASP,2025-01-02\n")
    html = cp.p_crown_changes(None)
    assert "2 of the 4 queue crowns the lab has labelled got a different species" in html
    assert "2 agree" in html and "Counted over the 4 crowns of the label queue" in html
    assert "<td>TREE0003</td>" in html and "<td>TREE0004</td>" in html and "TREE0001" not in html
    assert html.index("TREE0003") < html.index("TREE0004") and "xxxx" not in html
    assert '<span class="sp">Hybanthus prunifolius</span>' in html


def test_changes_with_no_difference_lists_nothing(cp):
    write(cp, "label_queue.csv", CHANGES_QUEUE)
    write(cp, "labelbox_labels.csv", LABELS + "a,Cecropia insignis,CECRIN,2025-01-01\n")
    html = cp.p_crown_changes(None)
    assert "0 of the 1 queue crowns" in html and "No label differs" in html and "<table" not in html


def test_changes_caps_the_list_and_states_the_total(cp):
    head = "rank,pred_id,tree_id,top1_name,pred_sp6\n"
    write(cp, "label_queue.csv", head + "".join(f"{i},p{i},T{i:04d}xxxx,A a,AAAAAA\n" for i in range(1, 61)))
    write(cp, "labelbox_labels.csv", LABELS + "".join(f"p{i},B b,BBBBBB,2025-01-01\n" for i in range(1, 61)))
    html = cp.p_crown_changes(None)
    assert "The 60 that differ are listed, the first 50 shown" in html and html.count("<td>T00") == 50


def test_changes_wait_on_an_empty_file_a_missing_species_or_no_queue(cp):
    write(cp, "labelbox_labels.csv", LABELS)
    assert "waiting for labels for queue crowns" in cp.p_crown_changes(None)
    write(cp, "label_queue.csv", CHANGES_QUEUE)
    write(cp, "labelbox_labels.csv", LABELS + "a,,,2025-01-01\nq,Inga sp,,2025-01-01\n")
    html = cp.p_crown_changes(None)
    assert "waiting for labels for queue crowns" in html and "<table" not in html


def test_the_three_files_ride_the_bundle_but_are_never_public_files():
    import fnmatch

    from test_refresh_snapshot import refresh
    for name in ("label_queue.csv", "audit_estimate.csv", "labelbox_labels.csv"):
        assert any(fnmatch.fnmatch(f"crown_ops/{name}", g) for g in refresh.BUNDLE_EXTRA_GLOBS)
        assert name not in refresh.PUBLIC_FILES


def test_canopy_concordance_separates_model_gaps_from_hard_canopy_views(cp, tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace

    assert "crown-concordance" in cp.page.EXTERNAL_PANELS
    build_file = tmp_path / "input_map_build.json"
    monkeypatch.setattr(cp, "INPUT_MAP_BUILD", str(build_file))
    # missing file -> waiting state
    assert "input/input_map_build.json" in cp.p_canopy_concordance(None)

    build_file.write_text(json.dumps({
        "species_concordance": [
            ["Virola surinamensis", 63, 59],
            ["Poulsenia armata", 14, 10],
            ["Spondias radlkoferi", 30, 5],
            ["Dipteryx oleifera", 91, 91],
            ["Rare tree", 5, 1],
        ]
    }), encoding="utf-8")
    ctx = SimpleNamespace(
        available_pages=frozenset({"tree-map.html"}),
        per_species=[
            {"species": "virola surinamensis", "n_labelled_frames": 59, "top1_accuracy": 0.0},
            {"species": "poulsenia armata", "n_labelled_frames": 13, "top1_accuracy": 1.0},
            {"species": "spondias radlkoferi", "n_labelled_frames": 12, "top1_accuracy": 0.667},
            {"species": "dipteryx oleifera", "n_labelled_frames": 256, "top1_accuracy": 0.953},
            {"species": "rare tree", "n_labelled_frames": 12, "top1_accuracy": 0.1},
        ],
    )
    html = cp.p_canopy_concordance(ctx)
    assert "4 species have 10+ paired crowns and 10+ scored frames." in html
    assert "1 are model gaps, 1 are hard from above, 1 are low for both, and 1 are high for both." in html
    assert "Model gap: people agree from above" in html
    assert "Hard from above: field and close-up differ" in html
    assert "Both low: hard from above and for model" in html
    assert "Dipteryx oleifera" not in html  # high for both omitted from table
    assert "Rare tree" not in html  # under 10 paired crowns omitted
    assert "tree-map.html#species=Virola%20surinamensis" in html
    assert html.index("Virola surinamensis") < html.index("Poulsenia armata") < html.index("Spondias radlkoferi")
