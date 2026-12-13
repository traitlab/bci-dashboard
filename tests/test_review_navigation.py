"""A photo inspection round trip retains the catalogue review population."""

import copy
from urllib.parse import urlencode

from test_atlas_mission_view import photo, run_atlas


def test_atlas_links_keep_the_original_review_population():
    context = urlencode({"source": "recorded", "taxon": "s", "status": "compare",
                         "search": "a & forêt", "page": "2"})
    initial = "#" + urlencode({"frame": "query", "view": "locations", "browse": context})
    run_atlas([photo("query", "flight-a"), photo("next & ä.JPG", "flight-b")], r"""
showAtlasView('models');select(1);
const current=new URLSearchParams(location.hash.slice(1));assert.equal(current.get('view'),'models');
assert.equal(new URLSearchParams(current.get('browse')).get('search'),'a & forêt');
for(const link of [navLinks[0],navLinks[1],navLinks[3]])assert.equal(new URLSearchParams(new URL(link.getAttribute('href'),'https://example.org').hash.slice(1)).get('browse'),current.get('browse'));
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


