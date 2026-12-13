"""Card, strip and pane images load the small WebP; a miss is Photo unavailable, with no fall back to a full-resolution URL."""

import re
import runpy
import shutil
import subprocess
from pathlib import Path

import pytest
from test_atlas_mission_view import photo, run_atlas

ROOT = Path(__file__).resolve().parents[1]
KEY = "comb_a/b c#1 !'()*é.JPG"


def thumb_fn(page):
    html = runpy.run_path(ROOT / "dashboard" / page)["HTML"]
    return re.search(r"function thumbSrc\(p\)\{[^\n]*\}", html).group()


def test_atlas_cards_strip_and_shared_use_thumbnail_and_report_a_miss():
    run_atlas([photo("query", "flight-a", [[1, .9]]), photo("one", "flight-b")], r"""
const p=P[1];
const card=browsePhotoButton(p,false,false,()=>{}).children[0].children[0];
assert.equal(card.src,'thumbs/480/one.webp');assert.equal(card.loading,'lazy');assert.equal(card.decoding,'async');assert.equal(card.width,400);
card.onerror();assert.equal(card.hidden,true);
const strip=similarPhotoButton(p,.9,()=>{}).children[0];
assert.equal(strip.getAttribute('data-src'),'thumbs/480/one.webp');assert.equal(strip.loading,'lazy');assert.equal(strip.width,64);
strip.onerror();assert.equal(strip.hidden,true);
""")


def test_atlas_panes_use_thumbnail_and_report_a_miss():
    html = runpy.run_path(ROOT / "dashboard/embedding_atlas_assets.py")["HTML"]
    assert html.count("src=thumbSrc(") == 5 and html.count("thumbSrc(photo));") == 1
    # nothing falls back to, or links, the full-resolution photo.
    assert ".fb=1" not in html and "Open full" not in html and "pendingMainImages.add(prefix);image.src=thumbSrc(p);" in html
    run_atlas([photo("query", "flight-a", [[1, .9]]), photo("one", "flight-b")], r"""
const main=$('photo');assert.equal(main.src,'thumbs/480/query.webp');main.onerror();assert.equal(main.hidden,true);
assert.deepEqual(cropImageFootprint({width:4000,height:3000,side:600,x:1,y:1},480,360).show,true);
assert.deepEqual(cropImageFootprint({width:4000,height:3000,side:600,x:1,y:1},480,300).show,false);
""")


@pytest.mark.parametrize("page", ["embedding_atlas_assets.py"])
def test_page_templates_name_no_legacy_photo_host(page):
    assert "computecanada" not in runpy.run_path(ROOT / "dashboard" / page)["HTML"]


@pytest.mark.parametrize("page", ["embedding_atlas_assets.py"])
def test_thumb_src_matches_the_script_file_name(page):
    if not shutil.which("node"):
        pytest.skip("Node is needed to run thumbSrc")
    import importlib.util
    spec = importlib.util.spec_from_file_location("fpt", ROOT / "labelling/fetch_photo_thumbs.py")
    fpt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fpt)
    out = subprocess.run(["node", "-e", thumb_fn(page) + "\nprocess.stdout.write(thumbSrc({key:process.argv[1]}))", KEY],
                         capture_output=True, text=True, check=True).stdout
    assert out == "thumbs/480/" + fpt.thumb_name(KEY)
