"""A photo inspection round trip retains the catalogue review population."""

import copy
from urllib.parse import urlencode

from test_atlas_mission_view import photo, run_atlas
from test_explorer_browser import catalogue, run_browser


def test_catalogue_links_carry_grouping_filters_search_and_page():
    data = catalogue()
    sample = data["photos"][0]
    data["photos"] = []
    for index in range(80):
        point = copy.deepcopy(sample)
        point["key"] = f"photo {index} & ä.JPG"
        point["mission"] = "flight-a & forêt"
        data["photos"].append(point)
    run_browser(r"""
setState({source:'recorded',taxon:'s',status:'compare',search:'a & forêt',page:2});
assert.equal(state.page,2);
for(const id of ['cameraLocations','plantnetResearch','crownResearch','similarPhotosTask','cameraMapTask','compareModelsTask']){
 const params=new URLSearchParams(new URL($(id).href,'https://example.org').hash.slice(1));
 const saved=new URLSearchParams(params.get('browse'));
 assert.equal(saved.get('source'),'recorded');assert.equal(saved.get('taxon'),'s');
 assert.equal(saved.get('status'),'compare');assert.equal(saved.get('search'),'a & forêt');
 assert.equal(saved.get('page'),'2');assert.equal(saved.has('frame'),false);
 assert.equal(params.get('frame'),state.frame);
}
""", payload=data)


def test_atlas_returns_current_photo_to_the_original_review_population():
    context = urlencode({"source": "recorded", "taxon": "s", "status": "compare",
                         "search": "a & forêt", "page": "2"})
    initial = "#" + urlencode({"frame": "query", "view": "locations", "browse": context})
    run_atlas([photo("query", "flight-a"), photo("next & ä.JPG", "flight-b")], r"""
function returned(){return new URLSearchParams(new URL(navLinks[2].getAttribute('href'),'https://example.org').hash.slice(1))}
let params=returned();assert.equal(params.get('source'),'recorded');assert.equal(params.get('taxon'),'s');
assert.equal(params.get('status'),'compare');assert.equal(params.get('search'),'a & forêt');
assert.equal(params.get('page'),'2');assert.equal(params.get('frame'),'query');
showAtlasView('models');select(1);
params=returned();assert.equal(params.get('frame'),'next & ä.JPG');assert.equal(params.get('status'),'compare');
const current=new URLSearchParams(location.hash.slice(1));assert.equal(current.get('view'),'models');
assert.equal(new URLSearchParams(current.get('browse')).get('search'),'a & forêt');
for(const link of [navLinks[0],navLinks[1],navLinks[3]])assert.equal(new URLSearchParams(new URL(link.getAttribute('href'),'https://example.org').hash.slice(1)).get('browse'),current.get('browse'));
location.hash='#frame=query';listeners.hashchange();assert.equal(returned().has('source'),false);
""", initial_hash=initial)


def test_return_context_never_changes_the_destination_or_reuses_a_stale_frame():
    context = urlencode({"source": "recorded", "status": "compare", "frame": "old",
                         "redirect": "https://example.org/elsewhere", "browse": "nested"})
    initial = "#" + urlencode({"frame": "absent", "view": "models", "browse": context})
    run_atlas([photo("query", "flight-a")], r"""
let link=navLinks[2].getAttribute('href');assert.equal(link.split('#')[0],'explorer.html');
let params=new URLSearchParams(link.split('#')[1]);assert.equal(params.get('frame'),'absent');
assert.equal(params.get('source'),'recorded');assert.equal(params.get('status'),'compare');
assert.equal(params.has('redirect'),false);assert.equal(params.has('browse'),false);
select(0);params=new URLSearchParams(navLinks[2].getAttribute('href').split('#')[1]);
assert.equal(params.get('frame'),'query');assert.equal(params.get('status'),'compare');
""", initial_hash=initial)


def test_top_level_atlas_tasks_keep_selection_filters_and_history_in_one_page():
    context = urlencode({"source": "recorded", "status": "compare", "page": "2"})
    initial = "#" + urlencode({"frame": "next & ä.JPG", "view": "locations", "browse": context})
    run_atlas([photo("query", "flight-a"), photo("next & ä.JPG", "flight-b")], r"""
const original=location.hash;
function activeTask(){return navLinks.filter(link=>link.getAttribute('data-site-task')&&link.getAttribute('aria-current')==='page').map(link=>link.getAttribute('data-site-task'))}
assert.deepEqual(activeTask(),['locations']);assert.equal($('workspaceTitle').textContent,'Photo locations');assert.match($('workspaceDescription').textContent,/drone photo location.*not tree locations/);
for(const [index,view] of [[3,'photos'],[4,'locations'],[5,'models']]){
 const params=new URLSearchParams(navLinks[index].getAttribute('href').split('#')[1]);
 assert.equal(params.get('frame'),'next & ä.JPG');assert.equal(params.get('view')||'locations',view);
 assert.equal(new URLSearchParams(params.get('browse')).get('status'),'compare');
}
let prevented=false;
navLinks[5].onclick({button:0,preventDefault(){prevented=true}});
assert.equal(prevented,true);assert.equal(historyEntries.length,1);
assert.equal(selected,1);assert.equal(atlasView,'models');assert.deepEqual(activeTask(),['models']);assert.equal($('workspaceTitle').textContent,'Experimental model comparison');
const modelHash=location.hash;
assert.equal(new URLSearchParams(location.hash.slice(1)).get('browse'),new URLSearchParams(original.slice(1)).get('browse'));
navLinks[5].onclick({button:0,preventDefault(){}});assert.equal(historyEntries.length,1);
location.hash=original;listeners.popstate();assert.deepEqual(activeTask(),['locations']);assert.equal(selected,1);
location.hash=modelHash;listeners.hashchange();assert.deepEqual(activeTask(),['models']);assert.equal(selected,1);
prevented=false;navLinks[4].onclick({button:0,ctrlKey:true,preventDefault(){prevented=true}});assert.equal(prevented,false);assert.equal(atlasView,'models');
prevented=false;navLinks[3].onclick({button:0,preventDefault(){prevented=true}});assert.equal(prevented,true);assert.equal(atlasView,'photos');assert.equal(selected,1);assert.equal(navLinks[3].getAttribute('href').split('#')[0],'embedding-atlas.html');
""", initial_hash=initial, page="embedding-atlas.html")


def test_global_map_and_comparison_links_remain_available_for_an_empty_catalogue():
    data = catalogue()
    data["photos"] = []
    run_browser(r"""
for(const [id,view] of [['cameraMapTask','locations'],['compareModelsTask','models']]){
 const url=new URL($(id).href,'https://example.org');
 assert.equal(url.pathname,'/embedding-atlas.html');
 const params=new URLSearchParams(url.hash.slice(1));assert.equal(params.get('view'),view);assert.equal(params.has('frame'),false);
}
""", payload=data)


def test_legacy_model_choice_never_changes_ordinary_catalogue_routes_or_context():
    data = catalogue()
    sample = data["photos"][0]
    data["photos"] = []
    for index in range(80):
        point = copy.deepcopy(sample)
        point.update(key=f"photo {index} & ä.JPG", representation=None)
        data["photos"].append(point)
    initial = "#" + urlencode({
        "source": "recorded", "taxon": "f", "status": "compare",
        "search": "flight-a", "page": "2", "frame": data["photos"][0]["key"],
        "order": "confidence-desc", "confidence": "scored", "minConfidence": ".8",
        "layout": "table", "missions": "other", "matchingModel": "plantclef",
        "atlasSearch": "atlas text", "atlasLabels": "with", "atlasShared": "1",
        "atlasPage": "3",
    })
    run_browser(r"""
const key=state.frame,legacyHash=location.hash;
function checkRoutes(){
 assert.equal(state.matchingModel,undefined);assert.equal(state.frame,key);assert.equal(state.page,2);
 assert.equal(new URLSearchParams(explorerHash(state).slice(1)).has('matchingModel'),false);
 for(const id of ['similarPhotosTask','cameraMapTask','cameraLocations','plantnetResearch','browsePlantnet','crownResearch']){
  const url=new URL($(id).href,'https://example.org'),params=new URLSearchParams(url.hash.slice(1));
  assert.equal(url.pathname,'/embedding-atlas.html');assert.equal(params.get('frame'),key);assert.equal(params.get('missions'),'other');
  assert.equal(params.get('atlasSearch'),'atlas text');assert.equal(params.get('atlasLabels'),'with');assert.equal(params.get('atlasShared'),'1');assert.equal(params.get('atlasPage'),'3');
  const browse=new URLSearchParams(params.get('browse'));
  for(const [name,value] of Object.entries({source:state.source,taxon:'f',status:'compare',search:'flight-a',page:'2',order:'confidence-desc',confidence:'scored',minConfidence:'.8',layout:'table'}))assert.equal(browse.get(name),value);
  assert.equal(browse.has('matchingModel'),false);assert.equal(browse.has('atlasSearch'),false);
 }
 assert.equal(new URLSearchParams(new URL($('crownResearch').href,'https://example.org').hash.slice(1)).get('view'),'models');
 assert.match($('similarPhotosTask').getAttribute('aria-label'),/Pl@ntNet/);
}
checkRoutes();
for(const source of ['prediction','recorded']){
 setState({source});checkRoutes();assert.equal(new URLSearchParams(location.hash.slice(1)).has('matchingModel'),false);
}
setState({search:'no matching photos',page:0});assert.equal($('empty').hidden,false);
location.hash=legacyHash;listeners.popstate();checkRoutes();
setState({frame:'unavailable'});location.hash=legacyHash;listeners.hashchange();checkRoutes();
const reloaded=readExplorerState(legacyHash,photos);assert.equal(reloaded.matchingModel,undefined);assert.equal(reloaded.frame,key);assert.equal(reloaded.page,2);assert.equal(reloaded.atlasSearch,'atlas text');
assert.equal(readExplorerState('#matchingModel=untrusted',photos).matchingModel,undefined);
""", payload=data, initial_hash=initial)


def test_catalogue_roundtrip_keeps_separate_atlas_filters_on_every_photo_tool():
    run_browser(r"""
setState({search:'catalogue text',layout:'table',atlasSearch:'atlas text',atlasLabels:'with',atlasShared:'1',atlasPage:'3'});
const restored=readExplorerState(location.hash,photos);assert.equal(restored.atlasSearch,'atlas text');assert.equal(restored.atlasPage,'3');
for(const id of ['similarPhotosTask','cameraMapTask','cameraLocations','plantnetResearch','crownResearch']){
 const params=new URLSearchParams(new URL($(id).href,'https://example.org').hash.slice(1));
 assert.equal(params.get('atlasSearch'),'atlas text');assert.equal(params.get('atlasLabels'),'with');assert.equal(params.get('atlasShared'),'1');assert.equal(params.get('atlasPage'),'3');
 const browse=new URLSearchParams(params.get('browse'));assert.equal(browse.get('search'),'catalogue text');assert.equal(browse.get('layout'),'table');assert.equal(browse.has('atlasSearch'),false);
}
""")
