import base64
import importlib.util
import json
import shutil
import subprocess
import sys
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
    assert "Fabaceae" in page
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
    scored = build_crown_map.score_set(sources(tmp_path), "from this mosaic", "mosaic")
    # per guessed name: right, guessed, range, the true name it most often was when wrong, its test crowns, the range of the share found and its status
    assert scored["scores"]["Rare one"] == [3, 5, 23, 88, "Common one", 3, 44, 100, 4] and scored["scores"]["Common one"] == [10, 10, 72, 100, "", 20, 30, 70, 2]
    # per family: a wrong species in the right family counts, so Fabaceae is 13 + 2 of 15 guessed and of 23 test crowns; a wrong family does not
    assert scored["groups"]["Fabaceae"] == [15, 15, 80, 100, 23, 45, 81, 3] and scored["groups"]["Moraceae"] == [0, 8, 0, 32, 0, 0, 0, 4] and scored["missed"] == 0
    # the slider: all test crowns at step 0, only the most confident ones at step 9
    assert scored["conf"][0] == [13, 23, 37, 74] and scored["conf"][9] == [9, 10, 60, 98]
    head, rows = fill(scored)
    assert "Checked on 23 labelled crowns from this mosaic that" in head and ", 2 names." in head and "<b>57% (13 of 23)</b>" in head
    # macro F1 over the two names with test crowns: 20/30 and 6/8
    assert "Macro F1: <b>0.71</b>" in head and "<td>0.67</td>" in rows and "<td>0.75</td>" in rows
    assert "30-70% <small>10/20</small>" in rows and "44-100% <small>3/3</small>" in rows and "<td>none</td>" in rows
    assert fill({**scored, "where": ""})[0].startswith("Checked on 23 labelled crowns that") and "  " not in fill({**scored, "where": ""})[0]


def test_the_page_embeds_the_default_set_only(tmp_path):
    out = tmp_path / "crown-map.html"
    build_crown_map.build(out, sources(tmp_path))
    page = out.read_text()
    assert "DEFAULT={" in page and '"Rare one":[3,5,23,88,"Common one",3,44,100,4]' in page and '"where":"from this mosaic","src":"mosaic"' in page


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


# the versions and score rendering logic are plain JS between markers of the template, run here with node
NODE = shutil.which("node")
TEMPLATE = (Path(__file__).parents[1] / "dashboard" / "crown_map_assets.py").read_text().replace("__SIGNIN__", build_crown_map.signin_assets.script("crown-map"))
# the sign-in script is shared with the tree map; the crown map adds its own reader of the document
SIGNIN_JS = TEMPLATE.split("// signin:begin\n")[1].split("// signin:end")[0] + TEMPLATE[TEMPLATE.index("const links="):TEMPLATE.index("\n", TEMPLATE.index("const links="))]
MEMBER_JS = TEMPLATE[TEMPLATE.index("async function member()"):TEMPLATE.index("function ask(")]
VERSIONS_JS = TEMPLATE.split("// versions:begin\n")[1].split("// versions:end")[0]
SCORES_JS = TEMPLATE.split("// scores:begin\n")[1].split("// scores:end")[0].replace("__VERDICTS__", json.dumps(build_crown_map.VERDICTS))
NV = len(build_crown_map.VERDICTS)


def versions(expression, file="{}"):
    # fetch is a stub: a link with "bad" in it fails, any other returns the file
    script = (VERSIONS_JS + f"\nconst H='https://site.test/crown-map.html',vs=[{{id:'v2',url:'v2.pmtiles',scores:true}},{{id:'v1',url:'https://cdn.test/v1.pmtiles?sig=a&b=1'}}];"
              f"const calls=[],fetch=async u=>{{calls.push(String(u));return{{ok:!/bad/.test(u),text:async()=>{json.dumps(file)}}}}};"
              "const ok=s=>{try{okSet(s,5);return true;}catch{return false;}};"
              f"(async()=>console.log(JSON.stringify(await {expression})))();")
    return json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)


def fill(scored):
    script = SCORES_JS + f"\nconsole.log(JSON.stringify(fill({json.dumps(scored)})));"
    return json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)


pytestmark_node = pytest.mark.skipif(not NODE, reason="node is not installed")


@pytestmark_node
def test_a_source_is_an_index_by_its_pathname_not_its_query():
    assert versions("[isIndex('crowns/versions.json',H),isIndex('https://x.test/a/v.json?sig=1',H),isIndex('crowns/crowns.pmtiles',H),isIndex('https://x.test/a.pmtiles?f=v.json',H)]") == [True, True, False, False]


@pytestmark_node
def test_the_first_version_opens_unless_v_names_another():
    assert versions("[pick(vs).id,pick(vs,null).id,pick(vs,'v1').id,pick(vs,'v9').id]") == ["v2", "v2", "v1", "v2"]


@pytestmark_node
def test_an_entry_url_resolves_against_the_index_url():
    assert versions("[at(vs[0],'crowns/versions.json',H),at(vs[0],'https://cdn.test/m/versions.json?s=1',H),at(vs[1],'crowns/versions.json',H)]") == [
        "https://site.test/crowns/v2.pmtiles", "https://cdn.test/m/v2.pmtiles", "https://cdn.test/v1.pmtiles?sig=a&b=1"]


@pytestmark_node
def test_a_build_date_is_written_out_and_one_that_does_not_parse_is_kept():
    assert versions("[built('2026-12-01'),built('late 2026')]") == ["Map built 1 Dec 2026", "Map built late 2026"]


@pytestmark_node
def test_only_the_newest_version_is_not_older():
    assert versions("[older(vs,vs[0]),older(vs,vs[1])]") == [False, True]


@pytestmark_node
def test_a_version_gets_the_embedded_set_its_own_file_or_none(tmp_path):
    scored = build_crown_map.score_set(sources(tmp_path), "", "")
    file = json.dumps(scored)
    own = "{'embedded':1}"
    got = versions(f"Promise.all([scoresFor({{scores:true}},'v.json',{own},5,H),scoresFor({{}},'v.json',{own},5,H),scoresFor({{scores:false}},'v.json',{own},5,H),"
                   f"scoresFor({{scores:'s.json?sig=1&x=2'}},'crowns/v.json',{own},5,H),scoresFor({{scores:'https://cdn.test/s.json'}},'v.json',{own},5,H),"
                   f"scoresFor({{scores:'bad.json'}},'v.json',{own},5,H),calls])", file)
    assert got[0] == {"embedded": 1} and got[1] is None and got[2] is None and got[3] == scored and got[4] == scored and got[5] is None
    assert got[6] == ["https://site.test/crowns/s.json?sig=1&x=2", "https://cdn.test/s.json", "https://site.test/bad.json"]
    assert versions("scoresFor({scores:'s.json'},'v.json',1,5,H)", "not json") is None
    assert versions("scoresFor({scores:'s.json'},'v.json',1,5,H)", json.dumps({**scored, "conf": []})) is None


@pytestmark_node
def test_a_fetched_set_is_rejected_unless_every_leaf_is_safe_and_the_shape_is_right(tmp_path):
    good = build_crown_map.score_set(sources(tmp_path), "from a test", "mosaic")
    bad = lambda **change: json.dumps({**good, **change})
    renamed = json.loads(json.dumps(good).replace("Rare one", "<img src=x onerror=alert(1)>"))
    texts = [json.dumps(good), json.dumps(renamed), bad(where="a 'b'"), bad(src='a"b'), bad(missed="3"), bad(total=[23, 2, [13, 23], [20, 23], 0.71]),
             bad(conf=good["conf"][:9]), bad(scores={**good["scores"], "Rare one": good["scores"]["Rare one"][:8] + [9]}), bad(groups=[]), bad(rows=[["x"] + ["1"] * 11]),
             bad(rows=[["x", 1, 1, 1, 1, 7] + [0] * 6]), bad(missed=None), bad(missed=True), "{\"missed\":1e999}", json.dumps({**good, "x`": 1})]
    assert versions(f"{json.dumps(texts)}.map(ok)") == [True] + [False] * 14


@pytestmark_node
def test_a_scores_file_from_the_command_passes_the_pages_validation(tmp_path):
    out = tmp_path / "scores.json"
    subprocess.run([sys.executable, str(Path(build_crown_map.__file__)), "--scores-from", str(sources(tmp_path)), "--scores-out", str(out), "--where", "from the test"], check=True, capture_output=True)
    assert json.loads(out.read_text())["where"] == "from the test" and not (tmp_path / "docs").exists()
    assert versions(f"ok({json.dumps(out.read_text())})") is True


def test_the_scores_flags_go_together(tmp_path):
    done = subprocess.run([sys.executable, str(Path(build_crown_map.__file__)), "--scores-from", str(tmp_path)], capture_output=True, text=True)
    assert done.returncode != 0 and "go together" in done.stderr


def test_the_built_page_holds_only_the_default_scores(tmp_path):
    build_crown_map.build(tmp_path / "crown-map.html")
    page = (tmp_path / "crown-map.html").read_text()
    assert "756 labelled" not in page and '"total":[661,' in page


def test_embedded_scores_are_gated_on_the_model_flag_wherever_they_reach_the_page():
    out = TEMPLATE
    for gated in ("if(!own)return;const[r,n,lo,hi]=CONF", "const test=(name,group)=>{if(!own)return'';", "(own&&MISSED?", "own&&(!SET.src||p.src===SET.src)?", "own&&Q.has('scores')",
                  "by=own&&q.get('by')", "${own?'<span class=\"tv\">Status</span>'", "e.hidden=!own||(SET!==DEFAULT&&"):
        assert gated in out
    assert out.count(' data-own>') == 3 and 'id="vold" role="status"' in out and '<label for="ver">Version</label>' in out
    # one map file gets a sentence, never a disabled menu
    assert "if(!R.vs)$('vone').hidden=false;" in out and "$('ver').disabled" not in out


def signin(expression):
    # fetch is a stub: it records the call, refuses a Firestore read without the member token, and answers the rest
    script = (SIGNIN_JS
              + "\nconst calls=[],fetch=async(u,o={})=>{calls.push([String(u).split('?')[0].split('/').pop(),String(o.body||'')]);"
              "const no=u===DOC&&o.headers.Authorization!=='Bearer in';"
              "return{ok:!no,status:403,json:async()=>({idToken:'in',refreshToken:'keep',id_token:'in',refresh_token:'keep2',fields:{data:{stringValue:'https://b.test/v.json?sig=1'}}})};};"
              f"(async()=>console.log(JSON.stringify(await {expression})))();")
    return json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)


@pytestmark_node
def test_a_reader_signs_in_by_provider_or_emailed_code_or_kept_token_and_reads_the_links_only_with_a_token():
    by_idp, by_code, by_kept, opened, refused, calls = signin(
        "Promise.all([session(null,null,'keep','https://x.test/m.html?state=s&code=g','sid'),session('c','a@mila.quebec',null),session(null,null,'keep'),links('in'),links('out').catch(e=>e)]).then(r=>[...r,calls])")
    assert calls == [["accounts:signInWithIdp", '{"requestUri":"https://x.test/m.html?state=s&code=g","sessionId":"sid","returnSecureToken":true}'],
                     ["accounts:signInWithEmailLink", '{"oobCode":"c","email":"a@mila.quebec"}'], ["token", "grant_type=refresh_token&refresh_token=keep"], ["crown-map", ""], ["crown-map", ""]]
    assert by_idp == by_code == ["in", "keep"] and by_kept == ["in", "keep2"]
    assert opened == {"data": "https://b.test/v.json?sig=1", "img": None, "t": "in"} and refused == 403


@pytestmark_node
def test_a_refused_reader_asks_for_access_with_a_new_document_named_by_the_signed_in_address():
    token = "h." + base64.urlsafe_b64encode(b'{"email":"a@x.test"}').decode().rstrip("=") + ".s"
    ok, calls = signin(f"add('{token}','requests/'+who('{token}')).then(r=>[r.ok,calls])")
    write = json.loads(calls[0][1])["writes"][0]
    assert ok and calls[0][0] == "documents:commit" and write["currentDocument"] == {"exists": False}
    assert write["update"]["name"].endswith("/requests/a@x.test") and write["update"]["fields"] == {"email": {"stringValue": "a@x.test"}}


@pytestmark_node
def test_google_answers_after_the_hash_and_the_page_signs_in_with_it_then_drops_it_from_the_address():
    script = (SIGNIN_JS + MEMBER_JS
              + "\nlet replaced;const localStorage={signinIdp:'sid'},history={replaceState:(a,b,u)=>{replaced=u;}},"
              "location={search:'',pathname:'/m.html',hash:'#id_token=x&state=s',href:'https://x.test/m.html#id_token=x&state=s'},calls=[];"
              "const fetch=async(u,o={})=>{calls.push(String(o.body||''));return{ok:true,json:async()=>({idToken:'in',refreshToken:'keep',fields:{data:{stringValue:'d'}}})};};"
              "member().then(m=>console.log(JSON.stringify([m.data,replaced,calls[0]])));")
    data, replaced, first = json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)
    assert data == "d" and replaced == "/m.html"
    assert json.loads(first) == {"requestUri": "https://x.test/m.html#id_token=x&state=s", "sessionId": "sid", "returnSecureToken": True}


@pytestmark_node
def test_a_typed_address_goes_to_google_as_the_hint_and_without_one_google_lists_the_accounts():
    script = (SIGNIN_JS
              + "\nconst localStorage={},location={origin:'https://x.test',pathname:'/m.html',assign:()=>{}},sent=[];"
              "const fetch=async(u,o)=>{sent.push(JSON.parse(o.body).customParameter);return{ok:true,json:async()=>({sessionId:'sid',authUri:'https://g.test'})};};"
              "(async()=>{await away('google.com','a@mila.quebec');await away('google.com','');console.log(JSON.stringify([sent,localStorage.signinIdp]));})();")
    sent, sid = json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout)
    assert sent == [{"login_hint": "a@mila.quebec"}, {"prompt": "select_account"}] and sid == "sid"


@pytestmark_node
def test_the_link_the_reader_came_in_on_survives_signing_in_by_google_or_by_email():
    google = (SIGNIN_JS + MEMBER_JS
              + "\nlet replaced;const localStorage={signinIdp:'sid',signinHash:'#species=Ceiba'},history={replaceState:(a,b,u)=>{replaced=u;}},"
              "location={search:'',pathname:'/m.html',hash:'#id_token=x&state=s',href:'https://x.test/m.html#id_token=x&state=s'};"
              "const fetch=async()=>({ok:true,json:async()=>({idToken:'in',refreshToken:'keep',fields:{data:{stringValue:'d'}}})});"
              "member().then(()=>console.log(JSON.stringify([replaced,'signinHash' in localStorage])));")
    assert json.loads(subprocess.run([NODE, "-e", google], check=True, capture_output=True, text=True).stdout) == ["/m.html#species=Ceiba", False]
    email = (SIGNIN_JS + MEMBER_JS
             + "\nlet replaced;const localStorage={signinHash:'#tree=t1'},history={replaceState:(a,b,u)=>{replaced=u;}},"
             "location={search:'?oobCode=c',pathname:'/m.html',hash:'',href:'https://x.test/m.html?oobCode=c'};"
             "const fetch=async()=>{};member().then(()=>console.log(JSON.stringify(replaced)));")
    assert json.loads(subprocess.run([NODE, "-e", email], check=True, capture_output=True, text=True).stdout) == "/m.html#tree=t1"


@pytestmark_node
def test_an_emailed_link_opened_without_a_kept_address_waits_for_the_address_and_spends_nothing():
    script = (SIGNIN_JS + MEMBER_JS
              + "\nlet calls=0;const localStorage={},history={replaceState:()=>{}},location={search:'?oobCode=c',pathname:'/m.html',hash:'',href:'https://x.test/m.html?oobCode=c'};"
              "const fetch=async()=>{calls++;};member().then(m=>console.log(JSON.stringify([m,calls])));")
    assert json.loads(subprocess.run([NODE, "-e", script], check=True, capture_output=True, text=True).stdout) == [{"code": "c"}, 0]


@pytestmark_node
def test_approving_a_request_adds_the_member_and_closes_the_request_in_one_commit_and_declining_only_closes_it():
    approve = json.loads(signin("decide('in','a@x.test',true).then(()=>calls)")[0][1])["writes"]
    decline = json.loads(signin("decide('in','a@x.test',false).then(()=>calls)")[0][1])["writes"]
    assert approve[0]["update"]["name"].endswith("/members/a@x.test") and approve[0]["update"]["fields"] == {"source": {"stringValue": "request"}}
    assert approve[0]["currentDocument"] == {"exists": False} and approve[1]["delete"].endswith("/requests/a@x.test") and len(approve) == 2
    assert decline == [{"delete": approve[1]["delete"]}]


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_a_refused_sign_in_says_whether_the_page_is_a_copy_or_the_service_was_not_reached():
    def said(origin, status):
        return signin("(globalThis.document={createElement:()=>({})},"
                      f"globalThis.location={{origin:'{origin}',pathname:'/tree-map.html',hash:'#quality'}},globalThis.box={{replaceChildren(...c){{this.parts=c}}}},"
                      f"refused(box,{status},'Try later.'),box)")
    words, link = said("http://127.0.0.1:8799", 403)["parts"]
    assert "only on the live site" in words and link["href"] == "https://bci.kanopia.org/tree-map.html#quality"
    assert said("https://bci.kanopia.org", 403) == {"textContent": "Try later."}
    assert said("http://127.0.0.1:8799", 500) == {"textContent": "Try later."}
    assert "could not reach the Google sign-in service" in said("https://bci.kanopia.org", "new TypeError('Failed to fetch')")["textContent"]


@pytestmark_node
def test_signing_out_drops_the_kept_session_and_keeps_the_typed_address():
    assert signin("(globalThis.localStorage={signin:'k',signinEmail:'a@x.test'},leave(),localStorage)") == {"signinEmail": "a@x.test"}


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("old, new", [
    ("#view=17.5/9.15/-79.85&v=2&min=0.4&only=Inga%20alba&by=right&any=1&img=https://x.test/i", "tree-map.html#map=17.5/9.15/-79.85&run=2&score=0.4&species=Inga%20alba&by=right"),
    ("#v=20260611&min=0.5", "tree-map.html#run=june-model-mosaic-5&score=0.5"),
    ("#v=v1.0-kd", "tree-map.html#run=v1.0-kd"),
    ("#data=https://x.test/m.pmtiles&any=1", "tree-map.html"),
    ("", "tree-map.html"),
])
def test_the_crown_map_stub_sends_old_links_to_the_tree_map_keys(tmp_path, old, new):
    out = tmp_path / "crown-map.html"
    build_crown_map.build_redirect(out)
    script = out.read_text().split("<script>")[1].split("</script>")[0]
    harness = f"let to;const location={{hash:{json.dumps(old)},search:'',replace:u=>to=u}};{script}\nconsole.log(to)"
    assert subprocess.run([shutil.which("node"), "-e", harness], check=True, capture_output=True, text=True).stdout.strip() == new
