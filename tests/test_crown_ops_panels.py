"""The two bci-crown-ops panels: absent without their file, and what they say with it."""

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


def test_panels_are_registered_and_absent_without_their_file(cp):
    assert "crown-queue" in cp.page.INTERNAL_PANELS and "crown-audit" in cp.page.EXTERNAL_PANELS
    assert cp.p_crown_queue(None) == "" and cp.p_crown_audit(None) == ""
    write(cp, "label_queue.csv", "rank,tree_id\n1,T1\n")  # an older queue, no expected_error
    assert cp.p_crown_queue(None) == ""
    assert cp.page.render(None, ("crown-queue",)).count("<details") == 0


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
    assert "Model runs that disagree</th>" not in html and ">5%</td>" in html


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
