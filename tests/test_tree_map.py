import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("build_tree_map", Path(__file__).parents[1] / "dashboard" / "build_tree_map.py")
build_tree_map = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_tree_map)
NODE = shutil.which("node")


@pytest.fixture(scope="module")
def tree_page(tmp_path_factory):
    out = tmp_path_factory.mktemp("site") / "tree-map.html"
    build_tree_map.build(out)
    return out.read_text()


def test_the_committed_page_is_the_one_the_source_builds(tree_page):
    """Pages publishes docs/ as committed, so a source edit without a rebuild never reaches the site."""
    committed = Path(__file__).parents[1] / "docs" / "tree-map.html"
    assert committed.read_text() == tree_page, "run dashboard/build_tree_map.py and commit docs/"


def test_the_tree_map_page_has_the_nav_the_signin_and_the_one_document_it_reads(tree_page):
    assert "__" not in tree_page.replace("__proto__", "")
    assert 'aria-current="page">Tree map</a>' in tree_page and 'href="crown-map.html"' not in tree_page
    assert "// signin:begin" in tree_page and "Continue with Google" in tree_page and "Ask for access" in tree_page and "Sign out" in tree_page
    assert "/documents/private/tree-map'" in tree_page and "private/crown-map" not in tree_page
    assert '<p id="notice" role="status">' in tree_page and "The tree map is not available right now. Ask the team." in tree_page
    assert 'href="input-data.html">How the map is built</a>' in tree_page


def test_the_frame_is_titled_follows_the_hash_and_hears_only_the_origin_of_the_map(tree_page):
    assert "f.title='Tree map'" in tree_page and "f.allow='geolocation; clipboard-write'" in tree_page and "f.src=R.url+location.hash" in tree_page
    assert "e.origin!==o.origin" in tree_page and "e.data.type!=='tree-map-hash'" in tree_page and "history.replaceState(null,''," in tree_page
    assert "protocol!=='https:'" in tree_page


def test_the_page_holds_no_link_to_the_map_only_the_sign_in_services(tree_page):
    for private in ("object-arbutus", "Signature", "X-Amz", ".s3."):
        assert private not in tree_page
    assert set(re.findall(r"https?://([a-z0-9.]+)", tree_page)) == {"www.w3.org", "bci.kanopia.org", "firestore.googleapis.com", "identitytoolkit.googleapis.com", "securetoken.googleapis.com"}


def test_the_nav_puts_the_tree_map_after_home_and_states_no_date():
    site = importlib.util.spec_from_file_location("nav", Path(__file__).parents[1] / "dashboard" / "site_navigation.py")
    nav = importlib.util.module_from_spec(site)
    site.loader.exec_module(nav)
    pages = [page for page, _ in nav.LINKS]
    assert pages[:4] == ["index.html", "tree-map.html", "tree-map.html#explore", "tree-map.html#quality"] and len(pages) == 9 and "tree-map.html" in nav.UNDATED
    assert "crown-map.html" not in pages and not any(label in ("Drone map", "Crown map") for _, label in nav.LINKS)
    assert "site-stamp" not in nav.navigation("tree-map.html")


@pytest.mark.skipif(NODE is None, reason="node is not installed")
def test_only_a_message_from_the_map_origin_with_a_hash_moves_the_address(tree_page):
    script = tree_page.split("<script>\n'use strict';")[1].split("</script>")[0]
    # run the script with the sign-in answered: the page shows the frame, then three messages arrive
    harness = (
        "const handlers=[],replaced=[],sent=[],frame={contentWindow:{postMessage:(m,o)=>sent.push([m.type,m.hash,o]),location:{replace:u=>sent.push(u)}}},"
        "nav=[1,2,3].map(()=>({setAttribute(){this.now=true},removeAttribute(){this.now=false}})),shown=()=>[nav.findIndex(a=>a.now),...nav.map(a=>a.href)],localStorage={signin:'k'},"
        "document={getElementById:()=>({hidden:false,querySelector:()=>({}),append:()=>{}}),querySelectorAll:()=>nav,createElement:()=>frame},"
        "location={search:'',pathname:'/tree-map.html',hash:'#a=1',href:'https://x.test/tree-map.html#a=1'},history={replaceState:(a,b,u)=>replaced.push(u)},"
        "addEventListener=(k,f)=>handlers.push(f),atob=s=>Buffer.from(s,'base64').toString(),crypto={randomUUID:()=>'u'},"
        "fetch=async(u,o={})=>({ok:true,json:async()=>({id_token:'h.'+Buffer.from('{\"email\":\"a@x.test\"}').toString('base64')+'.s',refresh_token:'k2',"
        "fields:{url:{stringValue:'https://maps.test/app/index.html'}}})});\n"
        + script
        + "\nsetTimeout(()=>{const m=handlers[0];"
        "m({origin:'https://evil.test',data:{type:'tree-map-hash',hash:'#x'}});m({origin:'https://maps.test',data:{type:'other',hash:'#x'}});"
        "m({origin:'https://maps.test',data:{type:'tree-map-hash',hash:'#view=1'}});m({origin:'https://maps.test',data:{type:'tree-map-hash',hash:''}});"
        "m({origin:'https://maps.test',data:{type:'tree-map-hash',hash:'javascript:1'}});"
        "const src=frame.src,menu=[],go=h=>{location.hash=h;handlers[1]()},at=h=>{location.hash=h;m({origin:'https://maps.test',data:{type:'tree-map-hash',hash:h}})};"
        "at('#map=1/2/3&crown=c');menu.push(shown());"
        "go('#quality&map=1/2/3');menu.push(shown());"  # from the input map: the full map has to load
        "at('#quality&map=1/2/3&run=r1&open=conf');menu.push(shown());"
        "go('#explore&map=1/2/3&run=r1');go('#explore&map=1/2/3');"  # another tab is a switch, another filter a load
        "console.log(JSON.stringify([src,frame.title,replaced.slice(0,3),menu,sent]));},50);"
    )
    src, title, replaced, menu, sent = json.loads(subprocess.run([NODE, "-e", harness], check=True, capture_output=True, text=True).stdout)
    assert src == "https://maps.test/app/index.html#a=1" and title == "Tree map"
    assert replaced == ["#view=1", "/tree-map.html", "/tree-map.html"]
    page, place = "tree-map.html", "map=1/2/3"
    assert menu[0] == [0, f"{page}#{place}", f"{page}#explore&{place}", f"{page}#quality&{place}"]
    assert menu[1] == [2, *menu[0][1:]]
    assert menu[2] == [2, f"{page}#{place}", f"{page}#explore&{place}&run=r1", f"{page}#quality&{place}&run=r1"]
    assert sent == [f"https://maps.test/app/index.html#quality&{place}", ["tree-map-go", f"#explore&{place}&run=r1", "https://maps.test"],
                    f"https://maps.test/app/index.html#explore&{place}"]


def test_the_header_is_compact_and_the_signin_text_rule_is_the_shared_one(tree_page):
    assert "position:absolute;z-index:2;top:4px" in tree_page
    assert tree_page.count("#empty{max-width:none;padding:") == 1 and "#empty p{text-wrap:pretty}" in tree_page


def test_the_access_request_list_is_in_the_wrapper_and_the_function_links_to_it(tree_page):
    assert "location.search.includes('review')" in tree_page and "review(R.t)" in tree_page
    assert "pending(t)" in tree_page and "decide(t,email,ok)" in tree_page and "#review{" in tree_page
    index = (Path(__file__).parents[1] / "functions" / "index.js").read_text()
    assert "bci.kanopia.org/tree-map.html'" in index and "crown-map" not in index
