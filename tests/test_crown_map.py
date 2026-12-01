import importlib.util
import json
import shutil
import subprocess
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


def sources(folder, wrong="Common one,Rare one,2\nCommon one,Never tested,8\n", low="13,4", high="10,9", family="Never tested,Moraceae\n"):
    (folder / "crown_model_scores.csv").write_text(HEADER + "Common one,20,10,15,10\nRare one,3,3,3,5\nNever tested,0,0,0,8\n")
    (folder / "crown_model_confusions.csv").write_text("species,guessed_as,crowns\n" + wrong)
    (folder / "crown_name_family.csv").write_text("species,family\nCommon one,Fabaceae\nRare one,Fabaceae\n" + family)
    steps = [f"0.0,{low}"] + [f"0.{step},0,0" for step in range(1, 9)] + [f"0.9,{high}"]
    (folder / "crown_model_confidence.csv").write_text("confidence_from,test_crowns,first_guess_right\n" + "\n".join(steps) + "\n")
    return folder


def test_every_score_carries_its_counts_and_a_range_that_widens_with_few_crowns(tmp_path):
    out = tmp_path / "crown-map.html"
    build_crown_map.build(out, sources(tmp_path))
    page = out.read_text()
    assert "Checked on 23 labelled crowns" in page and ", 2 names." in page and "<b>57% (13 of 23)</b>" in page
    # macro F1 over the two names with test crowns: 20/30 and 6/8
    assert "Macro F1: <b>0.71</b>" in page and "<td>0.67</td>" in page and "<td>0.75</td>" in page
    assert "30-70% <small>10/20</small>" in page and "44-100% <small>3/3</small>" in page and "<td>none</td>" in page
    # per guessed name: right, guessed, range, the true name it most often was when wrong, its test crowns, the range of the share found and its status
    assert '"Rare one":[3,5,23,88,"Common one",3,44,100,4]' in page and '"Common one":[10,10,72,100,"",20,30,70,2]' in page
    # per family: a wrong species in the right family counts, so Fabaceae is 13 + 2 of 15 guessed and of 23 test crowns; a wrong family does not
    assert '"Fabaceae":[15,15,80,100,23,45,81,3]' in page and '"Moraceae":[0,8,0,32,0,0,0,4]' in page and "MISSED=0," in page
    # the slider: all test crowns at step 0, only the most confident ones at step 9
    assert "[[13,23,37,74]," in page and ",[9,10,60,98]]" in page


def test_a_status_follows_the_model_health_rule_on_test_crowns():
    # right, in the five, test crowns
    word = lambda *counts: build_crown_map.VERDICTS[build_crown_map.verdict(*counts)][0]
    assert word(77, 77, 81) == "Usually right" and word(54, 63, 69) == "Mixed" and word(19, 27, 31) == "Right name in the list, not first"
    assert word(13, 14, 23) == "Often wrong on labelled frames" and word(3, 3, 3) == "Too few labels to judge" and word(0, 0, 0) == "Too few labels to judge"


def test_impossible_or_missing_scores_stop_the_build(tmp_path):
    source = tmp_path / "scores.csv"
    for body in ("", "More right than tested,2,3,3,3\n"):
        source.write_text(HEADER + body)
        with pytest.raises(ValueError):
            build_crown_map.scores(source)
    for broken in ({"wrong": "Common one,Rare one,2\n"}, {"low": "12,4"}, {"high": "10,11", "low": "13,2"}, {"family": ""}):
        with pytest.raises(ValueError):
            build_crown_map.build(tmp_path / "crown-map.html", sources(tmp_path, **broken))


def test_the_published_scores_cover_the_661_mosaic_test_crowns_the_map_states():
    assert sum(row["test_crowns"] for row in build_crown_map.scores()) == 661


# the versions logic is plain JS between two markers of the template, run here with node
NODE = shutil.which("node")
TEMPLATE = (Path(__file__).parents[1] / "dashboard" / "crown_map_assets.py").read_text()
VERSIONS_JS = TEMPLATE.split("// versions:begin\n")[1].split("// versions:end")[0]


def versions(expression):
    script = VERSIONS_JS + f"\nconst H='https://site.test/crown-map.html',vs=[{{id:'v2',url:'v2.pmtiles',scores:true}},{{id:'v1',url:'https://cdn.test/v1.pmtiles?sig=a&b=1'}}];console.log(JSON.stringify({expression}));"
    return json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_a_source_is_an_index_by_its_pathname_not_its_query():
    assert versions("[isIndex('crowns/versions.json',H),isIndex('https://x.test/a/v.json?sig=1',H),isIndex('crowns/crowns.pmtiles',H),isIndex('https://x.test/a.pmtiles?f=v.json',H)]") == [True, True, False, False]


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_the_first_version_opens_unless_v_names_another():
    assert versions("[pick(vs).id,pick(vs,null).id,pick(vs,'v1').id,pick(vs,'v9').id]") == ["v2", "v2", "v1", "v2"]


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_an_entry_url_resolves_against_the_index_url():
    assert versions("[at(vs[0],'crowns/versions.json',H),at(vs[0],'https://cdn.test/m/versions.json?s=1',H),at(vs[1],'crowns/versions.json',H)]") == [
        "https://site.test/crowns/v2.pmtiles", "https://cdn.test/m/v2.pmtiles", "https://cdn.test/v1.pmtiles?sig=a&b=1"]


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_only_a_version_marked_scores_true_shows_the_embedded_scores_and_only_an_older_one_gets_the_notice():
    assert versions("[owns(vs[0]),owns(vs[1]),owns({scores:'yes'}),older(vs,vs[0]),older(vs,vs[1])]") == [True, False, False, False, True]


def test_embedded_scores_are_gated_on_the_model_flag_wherever_they_reach_the_page():
    out = TEMPLATE
    for gated in ("if(!own)return;const[r,n,lo,hi]=CONF", "const test=(name,group)=>{if(!own)return'';", "(own&&MISSED?", "p.src==='mosaic'&&own?", "own&&Q.has('scores')",
                  "by=own&&q.get('by')", "${own?'<span class=\"tv\">Status</span>'", "forEach(e=>e.hidden=true)"):
        assert gated in out
    assert out.count(' data-own>') == 3 and 'id="vold" role="status"' in out and '<label for="ver">Version</label>' in out
