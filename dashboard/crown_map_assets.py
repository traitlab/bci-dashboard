"""Crown map template. The page holds no crowns: they load from the link after # at view time."""

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Crown map</title>__FAVICON__
<link rel="stylesheet" href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" integrity="sha384-MinO0mNliZ3vwppuPOUnGa+iq619pfMhLVUXfC4LHwSCvF9H+6P/KO4Q7qBOYV5V" crossorigin="anonymous">
<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js" integrity="sha384-SYKAG6cglRMN0RVvhNeBY0r3FYKNOJtznwA0v7B5Vp9tr31xAHsZC0DqkQ/pZDmj" crossorigin="anonymous"></script>
<script src="https://unpkg.com/pmtiles@3.2.1/dist/pmtiles.js" integrity="sha384-QfbOCebHNw8pQiPAOd2IFee2v2A5VYZxBk0+JGZ5H+3mfzVIp6zsQNkTsfGJot93" crossorigin="anonymous"></script>
<style>__SITE_CSS__
body{display:flex;flex-direction:column;height:100vh}
#main-content{flex:1;display:grid;grid-template-columns:minmax(0,1fr) var(--panel,396px);min-height:0}
#mapwrap{position:relative;min-height:360px}#grip{position:absolute;top:0;right:0;bottom:0;width:8px;z-index:2;cursor:col-resize;touch-action:none}#grip:hover,#grip:focus-visible{background:var(--green);opacity:.5;outline:0}#map{position:absolute;inset:0}
#mapwrap:has(canvas:focus-visible)::after{content:'';position:absolute;left:50%;top:50%;width:22px;height:22px;margin:-11px;pointer-events:none;background:linear-gradient(#fff,#fff) 50%/2px 100% no-repeat,linear-gradient(#fff,#fff) 50%/100% 2px no-repeat;filter:drop-shadow(0 0 2px #000)}
#say{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);margin:0}
#notice{position:absolute;left:50%;top:16px;transform:translateX(-50%);margin:0;padding:8px 14px;max-width:min(420px,calc(100% - 32px));background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:var(--radius);box-shadow:0 2px 10px rgba(33,62,51,.18);font-size:14px}
::selection{background:var(--pale);color:var(--ink)}
aside{overflow:auto;padding:20px 16px;border-left:1px solid var(--line);background:var(--paper);font-size:14px}
aside h1{font-size:20px;margin:0 0 6px}aside p{color:var(--slate);margin:0 0 12px;line-height:1.45}
.control{margin:16px 0 20px}.control label{display:flex;justify-content:space-between;font-weight:600;color:var(--ink);margin-bottom:6px}.control output{font-variant-numeric:tabular-nums;font-weight:600}.control input[type=range]{display:block;width:calc(100% + 16px);margin:0 0 0 -8px;accent-color:var(--green)}.control input::-webkit-slider-thumb{width:16px;height:16px}.control input::-moz-range-thumb{width:16px;height:16px}.control small{display:block;color:var(--slate);font-size:12px;margin-top:2px}.control small[hidden]{display:none}
.legend-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:0 8px;padding-top:16px;border-top:1px solid var(--line)}.legend-head h2{font-size:15px;margin:0}.legend-head h2,.legend-head span{white-space:nowrap}.legend-head button{border:0;background:none;padding:4px 2px;color:var(--green);font-size:13px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}.legend-note{font-size:12px;margin:4px 0 8px!important}
#legend{margin-bottom:20px}#legend ul{list-style:none;margin:0;padding:0}#legend ul ul{padding-left:10px}
.tn{display:flex;align-items:center;gap:2px;min-height:30px}
.tw{flex:0 0 24px;height:28px;display:grid;place-items:center;padding:0;border:0;border-radius:var(--radius);background:none;color:var(--slate)}button.tw{cursor:pointer}.tw svg{width:12px;height:12px;transition:transform .18s cubic-bezier(.16,1,.3,1)}.tw[aria-expanded=true] svg{transform:rotate(90deg)}button.tw:hover{background:var(--pale)}
.tl{flex:1;min-width:0;display:flex;align-items:center;gap:8px;padding:2px 6px;border:0;border-radius:6px;background:none;text-align:left;cursor:pointer;font-size:14px;color:var(--ink);overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.tl:hover{background:var(--pale)}.tw:focus-visible,.tl:focus-visible,.legend-head button:focus-visible{outline:2px solid var(--focus);outline-offset:1px}.tl[aria-pressed=false]{color:var(--slate);text-decoration:line-through}.tl[aria-pressed=false] .swatch{opacity:.4}
.rank-clade>.tl{font-weight:650}
.swatch{width:14px;height:14px;border:3px solid;border-radius:3px;flex:none}
.ts{flex:1;min-width:0;min-height:30px;padding:3px 6px;border:0;border-radius:6px;background:none;text-align:left;cursor:pointer;font-size:13px;color:var(--ink)}.ts:hover,.ts[aria-pressed=true]{background:var(--pale)}.ts:focus-visible{outline:2px solid var(--focus);outline-offset:1px}
.help{display:block;min-height:0;margin:0 0 12px;border:0;background:none;padding:4px 0;color:var(--green);font-size:13px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}.help:focus-visible{outline:2px solid var(--focus);outline-offset:1px}
.terse .why,.terse .legend-note,.terse #distnote,.terse #key small{display:none}
.th{justify-content:flex-end;min-height:0;font-size:11px;color:var(--slate)}.tv{flex:0 0 124px;display:flex;align-items:center;gap:5px;min-width:0;margin:0 4px;padding:2px 0;border:0;background:none;font:inherit;font-size:11.5px;color:var(--ink);text-align:left;line-height:1.2}.dim{color:var(--slate)}
.fold{min-height:0;border:0;background:none;padding:0;font:inherit;color:inherit;cursor:pointer}.fold::before{content:'▾ '}.fold[aria-expanded=false]::before{content:'▸ '}.legend-head .fold{font-size:inherit;font-weight:inherit;color:inherit;text-decoration:none}.fold:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.shut>:not(.legend-head),.shut .legend-head span{display:none}
button.tv{min-height:0;cursor:pointer}button.tv:hover{text-decoration:underline;text-underline-offset:3px}button.tv:focus-visible{outline:2px solid var(--focus);outline-offset:1px}.tv i,.scores small i{flex:none;display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--c,transparent);box-shadow:inset 0 0 0 1px rgba(0,0,0,.3);pointer-events:none}.scores small i{margin-right:5px}.scores small{font-style:normal}.scores tr.hit td{background:var(--pale)}.th .tv{font-size:11px;color:var(--slate)}@media(pointer:coarse){button.tv{min-height:44px}}.th .tc{font-size:11px}
.lab{display:block;font-weight:600;color:var(--ink);margin-bottom:6px}
.seg{display:flex;border:1px solid var(--line);border-radius:var(--radius);overflow:hidden}
.seg button{flex:1;min-height:32px;padding:4px 8px;border:0;background:none;font-size:13px;color:var(--ink);cursor:pointer}
.seg button:hover{background:var(--pale)}.seg button[aria-pressed=true]{background:var(--green);color:#fff}
.seg button:focus-visible{outline:2px solid var(--focus);outline-offset:-2px}
.key{list-style:none;margin:8px 0 0;padding:0;font-size:12px;color:var(--slate)}.key li{display:flex;align-items:center;gap:8px;line-height:1.8}.key i{flex:none;width:14px;height:14px;border-radius:3px;background:var(--c)}
.tc{flex:0 0 50px;text-align:right;color:var(--slate);font-size:12px;font-variant-numeric:tabular-nums;padding-bottom:2px;background:linear-gradient(var(--c),var(--c)) no-repeat 100% 100%/var(--s,0) 3px}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:10px 12px;margin:0 0 16px}.stats div{display:flex;flex-direction:column}.stats b{font-size:18px;color:var(--ink);font-variant-numeric:tabular-nums}.stats span{font-size:12px;color:var(--slate)}
.about{margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}.about h2{font-size:15px;margin:0 0 8px}.about details{border-bottom:1px solid var(--line)}.about summary{cursor:pointer;padding:10px 0;font-weight:600;color:var(--ink)}.about summary:focus-visible{outline:2px solid var(--focus);outline-offset:2px}.about details p{font-size:13px}
.lede{color:var(--ink)!important;font-size:15px}.scores table{border-collapse:collapse;width:100%;font-size:12px;font-variant-numeric:tabular-nums}.scores th,.scores td{padding:5px 0 5px 6px;border-bottom:1px solid var(--line);text-align:right;vertical-align:top;white-space:nowrap}.scores th:first-child,.scores td:first-child{text-align:left;font-style:italic;white-space:normal}.scores th:first-child{font-style:normal}.scores th{white-space:normal}.scores th:first-child,.scores td:first-child{padding-left:0}.scores small{display:block;color:var(--slate)}.method ol{margin:0;padding-left:20px;font-size:13px;color:var(--slate);line-height:1.45}.method li{margin:0 0 10px}.method li b{color:var(--ink)}
.dist{margin:0}.top h3{font-size:13px;margin:0 0 6px;color:var(--ink)}.bars{display:flex;align-items:flex-end;gap:2px;height:56px}.bars i{flex:1;background:var(--green);border-radius:2px 2px 0 0;min-height:1px}.bars i.off{background:none;border:1px dashed var(--slate);border-bottom:0}.axis{display:flex;justify-content:space-between;font-size:11px;color:var(--slate);font-variant-numeric:tabular-nums;margin-top:3px}
.top{margin:0 0 16px}.top ol{margin:0;padding-left:20px;font-size:13px;color:var(--slate)}.top button{display:flex;justify-content:space-between;gap:8px;width:100%;padding:3px 6px;border:0;border-radius:var(--radius);background:none;font-size:13px;color:var(--ink);cursor:pointer;text-align:left}.top button:hover{background:var(--pale)}.top button[aria-pressed=true]{background:var(--pale);font-weight:650}.top button span{color:var(--slate);font-variant-numeric:tabular-nums}.top em{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.top small{display:block;color:var(--slate);font-size:12px;margin:4px 0 0}
.sprow{display:flex;align-items:center;gap:8px}#sp{flex:1;min-width:0;padding:6px 8px;border:1px solid var(--slate);font-size:14px;color:var(--ink);background:var(--paper)}#sp::placeholder{color:var(--slate)}#ver{width:100%;padding:6px 8px;border:1px solid var(--slate);font-size:14px;color:var(--ink);background:var(--paper)}#sp.on{border-color:var(--green);background:var(--pale);font-style:italic}.sprow button,.pop button{border:0;background:none;padding:4px 6px;color:var(--green);font-size:13px;cursor:pointer;text-decoration:underline;text-underline-offset:3px;white-space:nowrap}
.control .check{display:flex;justify-content:flex-start;align-items:center;gap:8px;margin:8px 0 0;font-size:13px;font-weight:400;color:var(--ink);cursor:pointer}.control .check[hidden]{display:none}.check input{width:16px;height:16px;margin:0;accent-color:var(--green)}
#empty{padding:24px;max-width:560px}#signin{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}#signin label{flex-basis:100%;font-weight:600}#signin input{flex:1 1 100%;min-width:200px;padding:6px 8px;border:1px solid var(--slate);font-size:16px;color:var(--ink);background:var(--paper)}#signin button,#denied button{min-height:44px;padding:6px 14px;font-size:14px;cursor:pointer;border-radius:var(--radius);text-decoration:none;flex:none}
#ask{border:1px solid var(--green);background:var(--green);color:#fff;font-weight:600}
#idp{display:inline-flex;align-items:center;justify-content:center;gap:10px;border:1px solid #747775;background:#fff;color:#1f1f1f;font-weight:500}
#link{border:1px solid var(--green);background:var(--paper);color:var(--green)}
#ask:hover{filter:brightness(1.12)}#idp:hover{background:#f2f2f2}
#link:hover,#other:hover{background:var(--pale)}
#denied{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
#denied[hidden],#who[hidden],#idp[hidden],#signin[hidden]{display:none}
#review{position:absolute;left:10px;top:56px;z-index:1;max-width:min(420px,calc(100% - 70px));max-height:calc(100% - 110px);overflow:auto;background:var(--paper);color:var(--ink);border:1px solid var(--slate);border-radius:var(--radius);padding:12px 16px;box-shadow:0 4px 16px rgba(33,62,51,.22);font-size:14px}
#review h2{font-size:15px;margin:0 0 8px}#review p{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 8px;color:var(--ink);overflow-wrap:anywhere}#review button{min-height:44px;padding:4px 14px;border:1px solid var(--green);border-radius:var(--radius);background:var(--paper);color:var(--green);cursor:pointer}#review button:hover{background:var(--pale)}#review button:focus-visible,#acct button:focus-visible{outline:2px solid var(--focus);outline-offset:1px}#review button:disabled{opacity:.6;cursor:default}
#acct{position:absolute;left:10px;top:10px;z-index:1;display:flex;align-items:center;gap:8px;margin:0;padding:2px 2px 2px 10px;max-width:calc(100% - 70px);background:var(--paper);color:var(--slate);border:1px solid var(--line);border-radius:var(--radius);font-size:13px}#acct[hidden]{display:none}#acct span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#acct button{flex:none;min-height:32px;padding:2px 10px;border:0;border-radius:var(--radius);background:none;color:var(--green);font-size:13px;text-decoration:underline;text-underline-offset:3px;cursor:pointer}#acct button:hover{background:var(--pale)}
#other{border:0;background:none;color:var(--green);text-decoration:underline;text-underline-offset:3px}
#empty button:disabled{opacity:.6;cursor:default}
#said{margin-top:16px}#said:empty,#hint:empty{display:none}
.maplibregl-popup-content{font:14px/1.4 "Avenir Next",Avenir,system-ui,sans-serif;color:var(--ink);padding:12px 14px;border-radius:var(--radius);box-shadow:0 4px 16px rgba(33,62,51,.22)}.maplibregl-popup-close-button{width:28px;height:28px;font-size:18px;color:var(--slate)}
.tip{pointer-events:none}.tip .maplibregl-popup-content{padding:3px 8px;font-size:13px;font-style:italic;box-shadow:0 2px 8px rgba(33,62,51,.22)}
.pop h2{font-size:15px;margin:0 20px 2px 0;font-style:italic}.pop p{margin:0 0 8px;font-size:12px;color:var(--slate)}.pop table{width:100%;border-collapse:collapse;font-size:13px}.pop td{padding:2px 0}.pop td+td{width:64px;padding-left:8px}.pop td:last-child{width:36px;text-align:right;font-variant-numeric:tabular-nums}.pop td i{display:block;height:6px;border-radius:3px;background:var(--green);min-width:1px}.pop tr+tr td i{background:#9ebca8}.pop tr.me td{font-weight:650}.pop button{margin:8px 0 0 -6px}
@media(prefers-reduced-motion:reduce){.tw svg{transition:none}}
@media(pointer:coarse){#acct button{min-height:44px}.tw{flex-basis:44px;height:44px}.tl,.top button,.sprow button,.pop button,.legend-head button{min-height:44px}.maplibregl-popup-close-button{width:44px;height:44px}}
@media(max-width:760px){#grip{display:none}#signin button{flex:1 1 100%}body{height:auto}#main-content{grid-template-columns:1fr;grid-template-rows:minmax(360px,60vh) auto}aside{overflow:visible;border-left:0;border-top:1px solid var(--line)}}
</style></head>
<body>__SITE_NAV__
<main id="main-content" tabindex="-1"><div id="mapwrap"><div id="map"></div><div id="grip" role="separator" tabindex="0" aria-orientation="vertical" aria-label="Width of the side panel" aria-valuemin="260" aria-valuemax="640" aria-valuenow="396"></div><p id="notice" role="status">Loading crowns</p><p id="acct" hidden><span></span><button type="button">Sign out</button></p><p id="say" role="status"></p></div>
<aside><h1>Crown map</h1><p id="lede" class="lede" hidden></p><div class="control" id="vers" hidden><label for="ver">Version</label><select id="ver"></select><small id="vbuilt" hidden></small></div><p id="vone" hidden>This link opens one map only. There are no other versions to choose from.</p><p id="vold" role="status" hidden>You are viewing an older version. <button type="button" id="vlatest" class="help">Back to latest</button></p><p id="vabout" hidden></p><p class="why">Each shape is one tree crown, coloured by the family of the classifier's first species prediction. Fainter means less sure. Click a crown for its five predictions.</p><button type="button" id="help" class="help" aria-pressed="true">Show explanations</button>
<div class="control"><label for="minp">Hide predictions below <output id="minpv" for="minp">0%</output></label><div id="dist" class="dist" hidden></div><input type="range" id="minp" min="0" max="1" step="0.1" value="0"><small id="distnote">Confidence is the classifier's own score for its top prediction. Bars: crowns in each 10% step.</small><small id="minacc"></small></div>
<div class="control"><label for="sp">Show only one species</label><div class="sprow"><input id="sp" list="splist" aria-describedby="spnote" placeholder="Type a name" autocomplete="off" spellcheck="false"><button id="spclear" type="button" hidden>Show all</button></div><datalist id="splist"></datalist><label id="widerow" class="check" hidden><input type="checkbox" id="wide"> Also where it is a lower-ranked prediction</label><small id="spnote" role="status"></small></div>
<div class="control" data-own><b class="lab" id="byl">Colour the crowns by</b><div class="seg" role="group" aria-labelledby="byl"><button type="button" data-by="" aria-pressed="true">Family</button><button type="button" data-by="right" aria-pressed="false">Status</button></div><div id="key" hidden><ul class="key"></ul><small>The status of the name on the test crowns. The score table under About this map says what each status means. Faint grey: too few test crowns, or a prediction from the plot photos.</small></div></div>
<div id="legend"></div>
<section class="about"><h2>About this map</h2>
<details class="method scores" data-own><summary>Scores for every species in the test</summary>
<p id="shead"></p>
<p><b>Top-1 accuracy (recall)</b>: of the test crowns of a species, how many got its name. <b>Precision</b>: when the classifier gave the name, how often it was true. Each range is where the true rate most likely is.</p><p>The statuses are those of Model health. __STATUS_NOTE__</p>
<table><thead><tr><th scope="col">Name</th><th scope="col">Top-1 accuracy (recall)</th><th scope="col" title="How many crowns of the species had its name among the five predictions">Top-5 accuracy</th><th scope="col">Precision</th><th scope="col" title="Found and top prediction right in one number from 0 to 1, high only when both are high">F1</th></tr></thead><tbody id="srows"></tbody></table></details>
<details><summary>The whole map in numbers</summary><div id="stats" class="stats" hidden></div><div id="top" class="top" hidden></div></details>
<details class="method" data-own><summary>How this map was made</summary><ol>
<li><b>Outlines.</b> A crown detection model (CanopyRS) traced every crown it could see on the 2025-06-16 drone mosaic of the whole island, at 3.8 cm per pixel. Two touching crowns can be one tree and one large tree can be two outlines; trees under the canopy do not show.</li>
<li><b>Labels.</b> The classifier learned 77 names from crowns that botanists identified in the forest plots. Test crowns were set aside and never used in training. Three names are not the ones on the current species list of the island, read by species code: Quararibea asterolepis and Quararibea stenophylla are one species on the list, Quararibea stenophylla, Terminalia amazonica is Terminalia amazonia, and Tetragastris panamensis is Protium stevensonii.</li>
<li id="m-photo"><b>Predictions inside the plots.</b> Where an outline overlaps a crown in the earlier, sharper drone photos of the plots (about 2 cm per pixel) by at least half, it takes that crown's prediction.</li>
<li id="m-mosaic"><b>Predictions everywhere else.</b> Five copies of the classifier, retrained from different random starts on crowns cut from the 3.8 cm mosaic, each score the crown. The map shows their mean, rescaled so that the stated confidence better matches how often the top prediction is right.</li>
<li id="m-acc"><b>Accuracy.</b> Measured on the held-out test crowns.</li>
<li><b>Limits.</b> The mosaic test crowns are ones whose outline matched a labelled tree well, and on the plot crowns the mosaic and photo top predictions agree for only about 30%, less than their test accuracy implies. Accuracy on typical crowns outside the plots is likely lower than stated. These test crowns are the mosaic run's own, not the 756 test crowns the release classifiers are scored on: 326 are in both sets, and about 194 of the 756 were among the crowns this classifier trained on, so the scores here do not compare with scores on the 756. Treat each prediction as a hypothesis to check in the field.</li>
</ol><p style="font-size:12px">Classifier run <span id="runid">bci-crown-20260611</span>. Summary numbers count every crown in the file; the legend counts only crowns in and near the view.</p></details>

<details><summary>What does the colour show?</summary><p>The colour shows the family of the classifier's top prediction. Families in the same order or clade have similar colours. Grey means the family has no colour in the scheme.</p></details>
<details><summary>What is confidence?</summary><p>Confidence is the probability that the classifier gives to its top prediction, from 0% to 100%. A fainter outline has a lower confidence. Confidence is the classifier's own score, not a measured accuracy: a high score can still be wrong. The slider sits under the chart: drag it to hide predictions below a level, and the bars that it hides turn grey.</p></details>
<details><summary>What are the five predictions?</summary><p>Click a crown to see the classifier's five highest-ranked species and their confidence. The button under them shows only the crowns with the same top prediction. To find more candidates for a species, show only that species and then include the crowns where it is a lower-ranked prediction: the right species is among the five more often than it is first.</p></details>
<details><summary>What do the chart and list show?</summary><p>The chart counts crowns in each 10% step of top-prediction confidence. The list under the whole map numbers shows the species the classifier names first most often; a common top prediction is not proof that a species is common.</p></details>
<details><summary>How can I use this map?</summary><p>Find where a species is likely: click a crown and show only that species, click a species under its family in Crowns in view, or type its name in the species box. Zoom in for outlines and species names. Find areas where the classifier is unsure: the fainter areas. The address of the page keeps the view, the confidence level and the species, so a copied address opens the same map.</p></details>
</section></aside></main>
<script>
'use strict';
const COLOURS=__COLOURS__,TREE=__TREE__,DEFAULT=__SCORE_SET__,GREY='#8c8c8c';
let SCORES={},GROUPS={},MISSED=0,CONF=[];
// scores:begin
const esc=s=>String(s).replace(/[&<>"]/g,c=>'&#'+c.charCodeAt(0)+';');
const VERDICTS=__VERDICTS__;
// the headline sentence and the table rows of a score set; a row is [name,test crowns,right,top 5,guessed,status,then the ranges of found, top 5 and precision]
const fill=S=>{const[n,k,t1,t5,f]=S.total,pc=([p,w])=>`${Math.round(100*p/w)}% (${p} of ${w})`;
 return[`Checked on ${n} labelled crowns${S.where?' '+esc(S.where):''} that the classifier never trained on, ${k} names. Top-1 accuracy, per crown: <b>${pc(t1)}</b>. Top-5 accuracy, per crown: <b>${pc(t5)}</b>. Macro F1: <b>${f}</b>.`,
  S.rows.map(([s,c,r,t,g,v,...q])=>{const[word,col]=VERDICTS[v],sh=(p,w,i)=>w?`${q[i]}-${q[i+1]}% <small>${p}/${w}</small>`:'none';
   return'<tr>'+[`${esc(s)}<small><i style="--c:${col||'transparent'}"></i>${word}</small>`,sh(r,c,0),sh(t,c,2),sh(r,g,4),c?(2*r/(g+c)).toFixed(2):'none'].map(x=>`<td>${x}</td>`).join('')+'</tr>';}).join('')];};
// scores:end
// colour by the low end of the range, so a name with few test crowns does not look sure
let shut=false;try{shut=!!localStorage.shut;}catch{}
const STEPS=VERDICTS.slice(0,-1);
const tested=n=>{const s=SCORES[n];return s?`right ${s[0]} of ${s[1]} times (${s[2]} to ${s[3]}%)`:'';};
const Q=new URLSearchParams(location.hash.slice(1)),$=id=>document.getElementById(id);let img=Q.get('img');
const hidden=new Set();
let min=0,only=null,wide=false,pop=null,by='',own=true;
function read(){const q=new URLSearchParams(location.hash.slice(1));min=Math.min(.9,Math.max(0,Math.round(q.get('min')*10)/10))||0;only=q.get('only')||null;wide=q.get('any')==='1';by=own&&q.get('by')==='right'?'right':'';}
// versions:begin
const isIndex=(u,h=location.href)=>new URL(u,h).pathname.endsWith('.json');// the pathname, as signed links carry a query string
const pick=(vs,id)=>vs.find(v=>v.id===id)||vs[0];
const older=(vs,e)=>e!==vs[0];
// only a full ISO day is read as a date, as engines guess at loose text: anything else is shown as written
const built=s=>{const d=/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(s)?new Date(s):NaN;return'Map built '+(isNaN(d)?s:d.toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}));};
const at=(e,index,h=location.href)=>new URL(e.url,new URL(index,h)).href;
// a fetched score set is untrusted and reaches innerHTML: every leaf is a finite number or a string without markup characters, and the shape is the one fill() reads
const okSet=(text,nv)=>{const bad=/[&<>"'`]/,S=JSON.parse(text,(k,v)=>{if(bad.test(k)||(typeof v==='string'?bad.test(v):typeof v==='number'?!isFinite(v):typeof v!=='object'||v===null))throw 0;return v;}),
 arr=(a,n,s=-1)=>Array.isArray(a)&&a.length===n&&a.every((x,i)=>typeof x===(i===s?'string':'number')),verdict=a=>Number.isInteger(a)&&a>=0&&a<nv,
 map=(o,n,s,i)=>!!o&&typeof o==='object'&&!Array.isArray(o)&&Object.values(o).every(a=>arr(a,n,s)&&verdict(a[i])),t=S.total;
 if(!(typeof S.where==='string'&&typeof S.src==='string'&&typeof S.missed==='number'&&Array.isArray(t)&&t.length===5&&typeof t[0]==='number'&&typeof t[1]==='number'&&arr(t[2],2)&&arr(t[3],2)&&typeof t[4]==='string'
  &&map(S.scores,9,4,8)&&map(S.groups,8,-1,7)&&Array.isArray(S.conf)&&S.conf.length===10&&S.conf.every(c=>arr(c,4))&&Array.isArray(S.rows)&&S.rows.every(r=>arr(r,12,0)&&verdict(r[5]))))throw 0;
 return S;};
// true is the embedded set, a string is the link of the version's own scores file next to its map file, a failed fetch or check leaves the map without scores
const scoresFor=async(e,index,own,nv,h=location.href)=>{if(e.scores===true)return own;if(typeof e.scores!=='string')return null;
 try{const r=await fetch(at({url:e.scores},index,h));if(!r.ok)throw 0;return okSet(await r.text(),nv);}catch{return null;}};
// versions:end
// signin:begin
// without a data link in the address, a signed-in reader gets the links from a document that only the addresses on the access list may read: the list is kept in the database, not in this page. The key names the Firebase project and is public by design: the rule on the document is the lock
const KEY='AIzaSyCtXd3iQVKvbak1YggUMdb3rZ-IKIejGK8',DOC='https://firestore.googleapis.com/v1/projects/bci-dashboard-48345/databases/(default)/documents/private/crown-map',ID='https://identitytoolkit.googleapis.com/v1/accounts:';
const call=async(u,o)=>{const r=await fetch(u,o);if(!r.ok)throw r.status;return r.json();},post=(u,b)=>call(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const mail=(email,back)=>post(ID+'sendOobCode?key='+KEY,{requestType:'EMAIL_SIGNIN',email,continueUrl:back,canHandleCodeInApp:true});
// a typed address goes along, so Google does not ask for it again; without one Google lists the reader's accounts
// Google sends the reader back to this page with the answer in the address, after the # (an id token); the session id pairs that answer with this request
const away=async(p,email)=>{const r=await post(ID+'createAuthUri?key='+KEY,{providerId:p,continueUri:location.origin+location.pathname,customParameter:email?{login_hint:email}:{prompt:'select_account'}});try{localStorage.signinIdp=r.sessionId;}catch{}location.assign(r.authUri);};
// [token to read with, token to keep]: from the answer of Google, else from the code of an emailed link, else from the kept token
const session=async(code,email,kept,back,sid)=>{if(back){const r=await post(ID+'signInWithIdp?key='+KEY,{requestUri:back,sessionId:sid,returnSecureToken:true});return[r.idToken,r.refreshToken];}
 if(code){const r=await post(ID+'signInWithEmailLink?key='+KEY,{oobCode:code,email});return[r.idToken,r.refreshToken];}
 const r=await call('https://securetoken.googleapis.com/v1/token?key='+KEY,{method:'POST',body:new URLSearchParams({grant_type:'refresh_token',refresh_token:kept})});return[r.id_token,r.refresh_token];};
const who=t=>JSON.parse(atob(t.split('.')[1].replace(/-/g,'+').replace(/_/g,'/'))).email;
const DB='projects/bci-dashboard-48345/databases/(default)/documents';
const commit=(t,writes)=>fetch('https://firestore.googleapis.com/v1/'+DB+':commit',{method:'POST',headers:{Authorization:'Bearer '+t,'Content-Type':'application/json'},body:JSON.stringify({writes})});
// a new document stamped with the server's clock: visits/ gets one per opened map, requests/ one per address asking for access
const create=(id,fields)=>({update:{name:DB+'/'+id,fields},currentDocument:{exists:false},updateTransforms:[{fieldPath:'at',setToServerValue:'REQUEST_TIME'}]});
const add=(t,id)=>commit(t,[create(id,{email:{stringValue:who(t)}})]);
// only the admin may list requests/ and write members/ (Firestore rules): approving adds the member and closes the request in one commit, and the new member is emailed by the accessGranted function
const pending=async t=>((await call('https://firestore.googleapis.com/v1/'+DB+'/requests?pageSize=300',{headers:{Authorization:'Bearer '+t}})).documents||[]).map(d=>d.name.split('/').pop());
const decide=(t,email,yes)=>commit(t,[...(yes?[create('members/'+email,{source:{stringValue:'request'}})]:[]),{delete:DB+'/requests/'+email}]);
// signing out drops the kept session and leaves the typed address, so the form is filled in again
const leave=()=>{try{delete localStorage.signin;}catch{}};
// a failed visit write never blocks the map
const seen=t=>{try{add(t,'visits/'+crypto.randomUUID()).catch(()=>{});}catch{}};
const links=async t=>{const f=(await call(DOC,{headers:{Authorization:'Bearer '+t}})).fields;seen(t);return{data:f.data.stringValue,img:f.img?f.img.stringValue:null,t};};
// signin:end
// the links of a signed-in reader, null when nobody is signed in, or the words to show with the sign-in box
async function member(){const q=new URLSearchParams(location.search),code=q.get('oobCode'),h=new URLSearchParams(location.hash.slice(1)),back=q.has('state')||h.has('state')?location.href:null;let kept=null,email=null,sid=null;try{kept=localStorage.signin;email=localStorage.signinEmail;sid=localStorage.signinIdp;}catch{}
 if(!code&&!back&&!kept)return null;
 if(code||back)history.replaceState(null,'',location.pathname+(h.has('state')?'':location.hash));
 // a link opened in another browser: the page asks for the address in its own field, and the dialog is left for a browser that keeps nothing, where a reload would lose the sign-in
 if(code&&!email){let can=true;try{localStorage.signinEmail='';}catch{can=false;}if(can)return{code};email=prompt('Type your email address again to finish signing in');}
 let t;try{[t,kept]=await session(code,email,kept,back,sid);try{localStorage.signin=kept;}catch{}}
 catch(e){if(e!==400)return'The sign-in did not go through. Load the page again.';try{delete localStorage.signin;}catch{}return'That sign-in has expired, or its link was already used. Ask for a new link.';}
 try{return await links(t);}catch(e){if(e!==403)return'The map did not open. Load the page again.';let w='';try{w=who(t);}catch{}return{say:'Signed in as '+w+'. This address is not on the access list.',t};}}
let reader=null;
// the source is a map file or an index of versions, so it is only known after the index is fetched: nothing below reads src or archive before go()
async function resolve(){let u=Q.get('data'),vs;
 const load=async u=>{const r=await fetch(u);if(!r.ok)throw 0;const vs=(await r.json()).versions;if(!Array.isArray(vs)||!vs.length||!vs.every(v=>v&&v.id&&v.label&&v.url))throw 0;return vs;};
 if(!u){const m=await member();if(!m||!m.data)return typeof m==='string'?{say:m}:m||{};u=m.data;img=img||m.img;reader=m.t;}
 if(!isIndex(u))return{src:u,set:DEFAULT};vs=await load(u);
 const e=pick(vs,Q.get('v'));return{src:at(e,u),vs,e,set:await scoresFor(e,u,DEFAULT,VERDICTS.length)};}
// ?review: the admin's list of pending requests; anyone else gets a 403 on the list and sees nothing
async function review(t){let list;try{list=await pending(t);}catch{return;}
 const box=document.createElement('aside');box.id='review';box.innerHTML='<h2>Access requests</h2>';$('mapwrap').append(box);
 if(!list.length){box.append('None pending.');return;}
 for(const email of list){const row=document.createElement('p'),yes=document.createElement('button'),no=document.createElement('button');
  row.textContent=email+' ';yes.textContent='Approve';no.textContent='Decline';row.append(yes,no);box.append(row);
  const act=ok=>{yes.disabled=no.disabled=true;decide(t,email,ok).then(r=>{row.textContent=r.ok?email+(ok?': approved, emailed.':': declined.'):email+': failed ('+r.status+').';});};
  yes.onclick=()=>act(true);no.onclick=()=>act(false);}}
resolve().then(go,()=>{$('notice').textContent='The data link did not open. It may be out of date: ask the team for a new link.';});
function go(R){
if(!R.src){$('main-content').innerHTML='<div id="empty"><h1>Crown map</h1><p>The crowns are not published with the site. Sign in to see them, or open a data link from the team.</p><form id="signin"><label for="email">Your email</label><input id="email" type="email" required autocomplete="email" aria-describedby="hint"><button id="idp" formnovalidate><svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true"><path fill="#4285F4" d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.874 2.684-6.615z"/><path fill="#34A853" d="M9 18c2.43 0 4.467-.806 5.956-2.18l-2.908-2.259c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.964 10.71A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.71V4.958H.957A8.996 8.996 0 0 0 0 9c0 1.452.348 2.827.957 4.042l3.007-2.332z"/><path fill="#EA4335" d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.958L3.964 7.29C4.672 5.163 6.656 3.58 9 3.58z"/></svg>Continue with Google</button><button type="button" id="link">Email me a sign-in link</button></form><p id="hint"></p><p id="who">For members of partner institutions and collaborators the team has added. Anyone else can sign in and ask for access. If the Google page shows an error, come back here and use the email link.</p><p id="said" role="status"></p><p id="denied" hidden><button type="button" id="ask">Ask for access</button> <button type="button" id="other">Use another account</button></p></div>';
 const said=$('said'),f=$('signin'),m=$('email'),b=$('link'),addr=()=>m.value.trim().toLowerCase(),keep=a=>{try{localStorage.signinEmail=a;}catch{}};said.textContent=R.say||'';
 // the address typed last time is back in the field, so a reader whose Google page failed asks for the emailed link in one press
 try{m.value=localStorage.signinEmail||'';}catch{}
 const hint=()=>{$('hint').textContent=addr().endsWith('@umontreal.ca')?'@umontreal.ca addresses do not receive the sign-in email for now. Continue with Google using a @mila.quebec address if you have one, or a Gmail, then ask for access.':'';};m.oninput=hint;hint();
 if(R.t){const a=$('ask');$('denied').hidden=false;f.hidden=$('who').hidden=true;$('hint').textContent='';$('empty').querySelector('p').textContent='The crowns are not published with the site.';
  a.onclick=()=>{a.disabled=true;add(R.t,'requests/'+who(R.t)).then(r=>{said.textContent=r.ok||r.status===409?'Your request is in. You will get an email at '+who(R.t)+' once you are added.':'The request could not be sent. Ask the team directly.';},()=>{a.disabled=false;said.textContent='The request could not be sent. Try again.';});};
  $('other').onclick=()=>{try{['signin','signinEmail','signinIdp'].forEach(k=>delete localStorage[k]);}catch{}location.reload();};}
 // an emailed link opened where the address was not kept: the same field finishes the sign-in, then the page loads again signed in
 if(R.code){$('empty').querySelector('p').textContent='Type your email address again to finish signing in.';$('idp').hidden=$('who').hidden=true;b.textContent='Finish signing in';}
 f.onsubmit=e=>{e.preventDefault();if(R.code)return b.click();const a=m.validity.valid?addr():'';if(a)keep(a);
  away('google.com',a).catch(()=>{said.textContent='That sign-in is not available right now. Use the email link, or ask the team for a data link.';});};
 b.onclick=()=>{if(!f.reportValidity())return;const a=addr();keep(a);b.disabled=true;
  if(R.code)return session(R.code,a).then(([,k])=>{localStorage.signin=k;location.reload();}).catch(()=>{b.disabled=false;said.textContent='That sign-in has expired, or the address is not the one the link was sent to. Ask for a new link.';R.code=null;b.textContent='Email me a sign-in link';$('idp').hidden=false;});
  said.textContent='Sending';
  mail(a,location.origin+location.pathname).then(()=>{b.disabled=false;b.textContent='Send again';said.textContent='Check the inbox of '+a+', and its junk folder, for a sign-in message. Open its link in this browser.';},()=>{b.disabled=false;said.textContent='The email could not be sent. Try again later, or ask the team for a data link.';});};}
else{
if(reader){if(location.search.includes('review'))review(reader);const a=$('acct');a.querySelector('span').textContent=who(reader);a.hidden=false;a.querySelector('button').onclick=()=>{leave();location.reload();};}
const src=R.src,SET=R.set;own=!!SET;read();
// a version without scores gets its own text instead; the method text describes the embedded model only
document.querySelectorAll("[data-own]").forEach(e=>e.hidden=!own||(SET!==DEFAULT&&e.matches('.method:not(.scores)')));
if(own){({scores:SCORES,groups:GROUPS,missed:MISSED,conf:CONF}=SET);[$('shead').innerHTML,$('srows').innerHTML]=fill(SET);}
if(R.e?.about){$('vabout').textContent=R.e.about;$('vabout').hidden=false;}
// a link to one map file has no version list: say so in words, a disabled menu reads as broken
if(!R.vs)$('vone').hidden=false;
if(R.vs){$('ver').replaceChildren(...R.vs.map(v=>new Option(v.label,v.id,false,v===R.e)));$('vers').hidden=false;
 if(R.e.date){$('vbuilt').textContent=built(R.e.date);$('vbuilt').hidden=false;}
 const to=id=>{const parts=location.hash.slice(1).split('&').filter(p=>p&&!/^v=/.test(p));if(id!==R.vs[0].id)parts.push('v='+encodeURIComponent(id));history.replaceState(null,'','#'+parts.join('&'));location.reload();};
 $('ver').onchange=e=>to(e.target.value);$('vlatest').onclick=()=>to(R.vs[0].id);$('vold').hidden=!older(R.vs,R.e);}
const archive=new pmtiles.PMTiles(src),protocol=new pmtiles.Protocol();protocol.add(archive);if(img)protocol.add(new pmtiles.PMTiles(img));maplibregl.addProtocol('pmtiles',protocol.tile);
const P=['coalesce',['get','top1_p'],.3],NONE=['==',['id'],-1];
const lookup=['coalesce',...['top1_family','top1_order','top1_clade'].map(k=>['get',['to-string',['get',k]],['literal',COLOURS]]),GREY];
const map=new maplibregl.Map({container:'map',hash:'view',maxZoom:21,center:[-79.85,9.155],zoom:15,style:{version:8,glyphs:'https://protomaps.github.io/basemaps-assets/fonts/{fontstack}/{range}.pbf',
 sources:{imagery:{type:'raster',tileSize:256,maxzoom:18,attribution:'Imagery: Esri, Maxar, Earthstar Geographics',tiles:['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}']},
 ...(img&&{mosaic:{type:'raster',tileSize:256,url:'pmtiles://'+img,attribution:'Drone mosaic, 16 June 2025'}}),
 crowns:{type:'vector',url:'pmtiles://'+src}},
 layers:[{id:'imagery',type:'raster',source:'imagery'},...(img?[{id:'mosaic',type:'raster',source:'mosaic',minzoom:15}]:[]),
 {id:'hit',type:'fill',source:'crowns','source-layer':'crowns',paint:{'fill-color':lookup,'fill-opacity':['interpolate',['linear'],['zoom'],14.5,['interpolate',['linear'],P,0,.3,1,.85],17,0]}},
 {id:'sel',type:'line',source:'crowns','source-layer':'crowns',filter:NONE,paint:{'line-color':'#fff','line-width':6,'line-opacity':.9}},
 {id:'crowns',type:'line',source:'crowns','source-layer':'crowns',paint:{'line-color':lookup,'line-width':['interpolate',['linear'],['zoom'],14,1,19,2.5],'line-opacity':['interpolate',['linear'],P,0,.35,1,1]}},
 {id:'names',type:'symbol',source:'crowns','source-layer':'crowns',minzoom:18.5,layout:{'text-field':['get','top1_name'],'text-font':['Noto Sans Regular'],'text-size':12,'text-max-width':8},paint:{'text-color':'#fff','text-halo-color':'rgba(0,0,0,.75)','text-halo-width':1.5}}]}});
map.addControl(new maplibregl.NavigationControl(),'top-right');map.addControl(new maplibregl.ScaleControl(),'bottom-left');
function base(){const f=['all',['any',['!',['has','top1_p']],['>=',['get','top1_p'],min]]];if(only)f.push(wide?['in','|'+only+'|',['concat','|',['coalesce',['get','top5_names'],''],'|']]:['==',['get','top1_name'],only]);return f;}
const match=p=>!only||(wide?('|'+(p.top5_names||'')+'|').includes('|'+only+'|'):p.top1_name===only);
function filter(){pop?.remove();if(!only)wide=false;const f=[...base(),['!',['in',['get','top1_family'],['literal',[...hidden]]]]];for(const id of['hit','crowns','names'])map.setFilter(id,f);
 // rebuilt by hand: URLSearchParams would encode the slashes that MapLibre needs in view=
 const parts=location.hash.slice(1).split('&').filter(p=>p&&!/^(min|only|any|by)=/.test(p));if(by)parts.push('by='+by);if(min>0)parts.push('min='+min);if(only)parts.push('only='+encodeURIComponent(only));if(only&&wide)parts.push('any=1');history.replaceState(null,'','#'+parts.join('&'));
 $('sp').value=only||'';$('sp').removeAttribute('aria-invalid');$('sp').classList.toggle('on',!!only);$('spclear').hidden=$('widerow').hidden=!only;$('wide').checked=wide;$('spnote').textContent=only&&wide?'The confidence level and the colour still follow the top prediction.':'';document.querySelectorAll('.top button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.only===only));}
function show(name){only=only===name?null:name;filter();}
$('spclear').onclick=()=>show(only);$('wide').onchange=e=>{wide=e.target.checked;filter();};
const species=new Set();
function offer(names){const n=species.size;for(const x of names)if(x)species.add(x);if(species.size>n)$('splist').replaceChildren(...[...species].sort().map(x=>new Option(x)));}
$('sp').onchange=e=>{const v=e.target.value.trim().toLowerCase(),hit=[...species].find(x=>x.toLowerCase()===v);
 if(hit||!v){only=hit||null;filter();}else{if(only)e.target.value=only;else e.target.setAttribute('aria-invalid','true');$('spnote').textContent='No crown seen so far has that top prediction. Choose a name from the list.';}};
$('top').onclick=e=>{const b=e.target.closest('[data-only]');if(b)show(b.dataset.only);};
function slider(){$('minp').value=min;$('minpv').textContent=Math.round(min*100)+'%';if(!own)return;const[r,n,lo,hi]=CONF[Math.round(min*10)];$('minacc').textContent=`Test crowns at ${Math.round(min*100)}% or more: top prediction right for ${r} of ${n} (${lo} to ${hi}%).`;}
if(own&&Q.has('scores')){const d=document.querySelector('details.scores');d.open=true;d.scrollIntoView();}
slider();addEventListener('hashchange',()=>{read();slider();filter();shade();paint();});
$('minp').oninput=e=>{min=Math.min(+e.target.value,.9);slider();filter();shade();};
let failed=false;const notice=t=>{$('notice').textContent=t;$('notice').hidden=!t;};
// faint, not a fifth solid colour: to red-green colour-blind eyes a solid grey looks like the 20 to 40% step
const FAINT='rgba(140,140,140,.4)';
const sure=STEPS.map((_,i)=>Object.keys(SCORES).filter(n=>SCORES[n][8]===i)),M=['match',['get','top1_name'],...STEPS.flatMap((s,i)=>sure[i].length?[sure[i],s[1]]:[]),FAINT];
const right=SET?.src?['case',['==',['get','src'],SET.src],M,FAINT]:M;
$('key').firstChild.innerHTML=STEPS.map(s=>`<li><i style="--c:${s[1]}"></i>${s[0]}</li>`).join('')+`<li><i style="--c:${FAINT}"></i>Too few labels to judge or no score, faint</li>`;
function paint(){for(const b of document.querySelectorAll('.seg button'))b.setAttribute('aria-pressed',b.dataset.by===by);$('key').hidden=!by;map.setPaintProperty('hit','fill-color',by?right:lookup);map.setPaintProperty('crowns','line-color',by?right:lookup);}
document.querySelector('.seg').onclick=e=>{if(e.target.dataset.by==null)return;by=e.target.dataset.by;filter();paint();};
$('legend').classList.toggle('shut',shut);
$('legend').addEventListener('click',e=>{if(e.target.id!=='fold')return;shut=!shut;try{localStorage.shut=shut?1:'';}catch{}$('legend').classList.toggle('shut',shut);e.target.setAttribute('aria-expanded',!shut);});
$('legend').addEventListener('click',e=>{const t=e.target.dataset.t;if(e.target.id!=='missed'&&t==null)return;const d=document.querySelector('details.scores');d.open=true;
 const tr=t&&[...d.querySelectorAll('tbody tr')].find(r=>r.cells[0].firstChild.textContent===t);d.querySelector('tr.hit')?.classList.remove('hit');tr?.classList.add('hit');(tr||d).scrollIntoView({block:tr?'center':'start'});});
const help=$('help'),terse=on=>{document.querySelector('aside').classList.toggle('terse',on);help.setAttribute('aria-pressed',on);help.textContent=on?'Show explanations':'Hide explanations';try{localStorage.terse=on?1:0;}catch{}};
help.onclick=()=>terse(help.getAttribute('aria-pressed')!=='true');let wordy=false;try{wordy=localStorage.terse==='0';}catch{}terse(!wordy);
map.on('load',()=>{filter();paint();});map.on('error',e=>{if(e.sourceId==='crowns'&&!failed){failed=true;notice('Some crowns did not load. Load the page again. If that does not help, ask the team for a new data link.');}});map.once('idle',()=>failed||notice(''));
const hasView=Q.has('view');
const grip=$('grip'),widen=w=>{w=Math.min(640,Math.max(260,w));$('main-content').style.setProperty('--panel',w+'px');grip.setAttribute('aria-valuenow',w);try{localStorage.panel=w;}catch{}};try{if(localStorage.panel)widen(+localStorage.panel);}catch{}
grip.onpointerdown=e=>{grip.setPointerCapture(e.pointerId);grip.onpointermove=m=>widen(innerWidth-m.clientX);};grip.onpointerup=()=>{grip.onpointermove=null;};
grip.onkeydown=e=>{const d={ArrowLeft:20,ArrowRight:-20}[e.key];if(d)widen(+grip.getAttribute('aria-valuenow')+d);};
archive.getHeader().then(h=>{if(!hasView)map.fitBounds([[h.minLon,h.minLat],[h.maxLon,h.maxLat]],{padding:24,animate:false});}).catch(()=>{failed=true;notice('The data link did not open. It may be out of date: ask the team for a new link.');});
const open=new Set();
function famsOf(node){return typeof node==='string'?[node]:node[1].flatMap(famsOf);}
function legend(){const a=document.activeElement,was=a&&$('legend').contains(a)&&(a.id?'#'+a.id:a.dataset.h?`[data-h="${a.dataset.h}"]`:`[data-o="${a.dataset.o}"]`);const seen={},sp={},names=new Set(),ids=new Set();for(const{id,properties:p}of map.querySourceFeatures('crowns',{sourceLayer:'crowns'})){if(ids.has(id))continue;if(id!=null)ids.add(id);names.add(p.top1_name);if(p.top1_p<min||!match(p))continue;const k=p.top1_family||'Unknown';seen[k]=(seen[k]||0)+1;(sp[k]??={})[p.top1_name]=(sp[k][p.top1_name]||0)+1;}
 offer(names);
 const total=Object.values(seen).reduce((a,b)=>a+b,0)||1;
 const count=n=>famsOf(n).reduce((a,f)=>a+(seen[f]||0),0);
 const keep=n=>famsOf(n).some(f=>seen[f]||hidden.has(f));
 const test=(name,group)=>{if(!own)return'';const s=(group?GROUPS:SCORES)[name];
  if(!s)return'<span class="tv dim" title="Not predicted on the test crowns"><i></i>No score</span>';
  const[r,g,lo,hi,n,flo,fhi,v]=group?s:s.filter((_,i)=>i!==4),[word,colour]=VERDICTS[v],
   say=word+'. '+(group?(n?`Top-1 accuracy (recall): ${r} of the ${n} ${name} test crowns got a ${name} name (${flo} to ${fhi}%). `:'')+`Precision: ${r} of the ${g} ${name} names were on a ${name} crown (${lo} to ${hi}%).`
    :(n?`Top-1 accuracy (recall): ${r} of the ${n} test crowns of this species (${flo} to ${fhi}%). `:'No test crown is this species. ')+`Precision: right ${r} of the ${g} times it was predicted (${lo} to ${hi}%).`)+(n?` F1 ${(2*r/(g+n)).toFixed(2)}.`:''),
   in_=`class="tv${colour?'':' dim'}" title="${say}"><i style="--c:${colour||'transparent'}"></i>${word}`;
  return group?`<span ${in_}</span>`:`<button type="button" data-t="${esc(name)}" ${in_}</button>`;};
 function row(n,rank){const name=typeof n==='string'?n:n[0],kids=typeof n==='string'?[]:n[1].filter(keep).sort((a,b)=>count(b)-count(a)),
  spp=typeof n==='string'?Object.entries(sp[n]||{}).sort((a,b)=>b[1]-a[1]):[],more=kids.length||spp.length,
  fams=famsOf(n),on=!fams.every(f=>hidden.has(f)),isOpen=more&&open.has(name),c=count(n);
  let h=`<li><div class="tn rank-${rank}">`+(more?`<button class="tw" data-o="${name}" aria-expanded="${!!isOpen}" aria-label="${isOpen?'Close':'Open'} ${name}"><svg viewBox="0 0 12 12" aria-hidden="true"><path d="M4 2l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`:'<span class="tw"></span>')
   +`<button class="tl" data-h="${name}" aria-pressed="${on}"><span class="swatch" style="border-color:${COLOURS[name]||GREY}"></span>${name}</button>`
   +test(name,1)+`<span class="tc" title="${c.toLocaleString()} crowns in view" style="--s:${c/total*100}%;--c:${COLOURS[name]||GREY}">${c.toLocaleString()}</span></div>`;
  if(isOpen)h+='<ul>'+(kids.length?kids.map(k=>row(k,rank==='clade'?'order':'family')):spp.map(([s,c])=>`<li><div class="tn"><button class="ts" data-only="${esc(s)}" aria-pressed="${s===only}"><em>${esc(s)}</em></button>${test(s)}<span class="tc" title="${c.toLocaleString()} crowns in view">${c.toLocaleString()}</span></div></li>`)).join('')+'</ul>';return h+'</li>';}
 const tops=TREE.filter(keep).sort((a,b)=>count(b)-count(a));
 const html=tops.length?`<div class="legend-head"><h2><button type="button" id="fold" class="fold" aria-expanded="${!shut}">Crowns in view</button></h2><span><button id="showall">${hidden.size?'Show all families':'Hide all families'}</button> <button id="openall">${open.size?'Close all':'Open all'}</button></span></div><p class="legend-note">Click a name to hide it on the map.${own?' The status after a name is from the test crowns. Point at it for the counts, click it for the score table. For a family, order or clade, the group has to match, not the species.':''}</p><div class="tn th">${own?'<span class="tv">Status</span>':''}<span class="tc">In view</span></div><ul aria-label="Taxa in view">`+tops.map(t=>row(t,'clade')).join('')+'</ul>'+(own&&MISSED?`<p>${MISSED} species with test crowns were never predicted in the test, so their top-1 accuracy is 0. <button type="button" class="help" id="missed">See the full table</button></p>`:'')+'<p class="legend-note">Counts include crowns near the edge of the view. Far out, the map leaves out some crowns.</p>':'<div class="legend-head"><h2><button type="button" id="fold" class="fold" aria-expanded="${!shut}">Crowns in view</button></h2></div><p class="legend-note">'+(only||min?'No crown in view passes the confidence level and species that you set. Zoom out, lower the level or show all species.':'No species predictions here. Zoom out or pan to the coloured outlines.')+'</p>';if(html===legend.last)return;$('legend').innerHTML=legend.last=html;if(was)$('legend').querySelector(was)?.focus();}
document.getElementById('legend').onclick=e=>{if(e.target.id==='showall'){if(hidden.size)hidden.clear();else TREE.flatMap(famsOf).forEach(f=>hidden.add(f));filter();legend();document.getElementById('showall').focus();return;}
 if(e.target.id==='openall'){if(open.size)open.clear();else TREE.forEach(([c,os])=>{open.add(c);os.forEach(([o])=>open.add(o));});legend();document.getElementById('openall').focus();return;}
 const s=e.target.closest('[data-only]');if(s){show(s.dataset.only);return;}
 const o=e.target.closest('[data-o]'),h=e.target.closest('[data-h]');
 if(o){const k=o.dataset.o;open.has(k)?open.delete(k):open.add(k);legend();document.querySelector(`[data-o="${k}"]`)?.focus();return;}
 if(!h)return;const k=h.dataset.h,node=[...TREE,...TREE.flatMap(c=>c[1])].find(n=>n[0]===k),fams=node?famsOf(node):[k];
 const all=fams.every(f=>hidden.has(f));fams.forEach(f=>all?hidden.delete(f):hidden.add(f));filter();legend();document.querySelector(`[data-h="${k}"]`)?.focus();};
function shade(){document.querySelectorAll('.bars i').forEach((b,i)=>b.classList.toggle('off',(i+1)/10<=min+1e-9));const b=document.querySelector('.bars');if(b)b.setAttribute('aria-label',b.dataset.label+(min?`. Hidden below ${Math.round(min*100)}%`:''));}
map.on('idle',legend);
archive.getMetadata().then(m=>{const d=JSON.parse(m.description||'{}'),n=k=>Number(d[k]),fmt=k=>n(k).toLocaleString(),pct=k=>Math.round(n(k)*100)+'%';if(!(n('crowns')>0))return;
 const lede=document.getElementById('lede'),all=n('predicted')===n('crowns'),photo=n('from_photos')||0;
 // crown cover in the sentence: a version that maps part of the island has fewer crowns, and the count alone reads as lost data
 lede.textContent=`${fmt('crowns')} crowns${n('hectares')>0?`, ${fmt('hectares')} ha of crown cover,`:''} on Barro Colorado Island, Panama, ${all?'each':`${fmt('predicted')} of them`} with a species prediction.`;lede.hidden=false;
 const el=document.getElementById('stats');
 el.innerHTML=[...(photo>0?[[photo.toLocaleString(),'predicted from plot photos'],[(n('predicted')-photo).toLocaleString(),'predicted from the mosaic']]:[]),[fmt('hectares')+' ha','of crown cover'],[n('species')+' / '+n('families'),'species / families named'],[pct('median_p'),'median confidence'],[pct('share_p80'),'at 80% or more']].map(([v,k])=>`<div><b>${v}</b><span>${k}</span></div>`).join('');el.hidden=false;
 const h=Array.isArray(d.hist)?d.hist.map(Number):[];if(h.length===10){const mx=Math.max(...h)||1,tot=h.reduce((a,b)=>a+b,0),dl=document.getElementById('dist');
  dl.innerHTML=`<div class="bars" role="img" data-label="Crowns by confidence, in steps of 10%: ${h.map((v,i)=>`${i*10} to ${i*10+10}%: ${v.toLocaleString()}`).join('; ')}">${h.map((v,i)=>`<i style="height:${v/mx*100}%" title="${i*10} to ${i*10+10}%: ${v.toLocaleString()} crowns (${Math.round(v/tot*100)}%)"></i>`).join('')}</div><div class="axis"><span>0%</span><span>100%</span></div>`;dl.hidden=false;shade();}
 const t=Array.isArray(d.top_species)?d.top_species.slice(0,5):[];if(t.length){offer((d.top_species).map(r=>String(r[0])));const tl=document.getElementById('top');tl.innerHTML='<h3>Most common top predictions</h3><ol></ol><small>Click a name to show only its crowns.</small>';
  for(const[nm,c]of t){const li=document.createElement('li'),b=document.createElement('button'),em=document.createElement('em'),sp=document.createElement('span');em.textContent=b.dataset.only=String(nm);sp.textContent=Number(c).toLocaleString();b.type='button';b.setAttribute('aria-pressed',String(nm)===only);b.append(em,sp);li.append(b);tl.querySelector('ol').append(li);}tl.hidden=false;}
 if(photo>0)document.getElementById('m-photo').append(` That covers ${photo.toLocaleString()} crowns.`);
 const acc=[];if(n('heldout_n')>0)acc.push(`Plot photos: top prediction right for ${pct('heldout_top1')} of ${fmt('heldout_n')} test crowns, right species among the five for ${pct('heldout_top5')}.`);
 if(n('mosaic_heldout_n')>0)acc.push(`Mosaic: ${pct('mosaic_heldout_top1')} and ${pct('mosaic_heldout_top5')} on ${fmt('mosaic_heldout_n')} test crowns.`);
 if(acc.length)document.getElementById('m-acc').innerHTML='<b>Accuracy.</b> '+acc.join(' ')+' The map itself uses classifiers trained on all labelled crowns.';
 if(d.run)document.getElementById('runid').textContent=d.run;}).catch(()=>{});
function inspect(e){const f=map.queryRenderedFeatures(e.point,{layers:['hit']})[0];pop?.remove();tip.remove();if(!f)return;
 const p=f.properties,names=(p.top5_names||'').split('|'),ps=(p.top5_p||'').split(',').map(Number),first=p.top1_name||names[0];
 const about=[p.top1_family,p.area>0&&Math.round(p.area).toLocaleString()+' m²',p.src==='mosaic'?'prediction from the whole-island mosaic':p.src&&'prediction from the plot photos'].filter(Boolean).map(esc).join(', ');
 map.setFilter('sel',['==',['id'],f.id??-1]);
 const me=pop=new maplibregl.Popup({closeOnClick:false,focusAfterOpen:false,maxWidth:'300px'}).setLngLat(e.lngLat).setHTML(!p.top5_names?'<div class="pop"><p>No species prediction for this crown.</p></div>':`<div class="pop"><h2>${esc(first)}</h2><p>${about}</p>${own&&(!SET.src||p.src===SET.src)?`<p>${SCORES[first]?`On the test crowns, this prediction was ${tested(first)}.${SCORES[first][4]?` When it was wrong, the crown was most often <i>${esc(SCORES[first][4])}</i>.`:''}`:'The classifier did not make this prediction on the test crowns.'}</p>`:''}<table>${names.map((n,i)=>`<tr${n===only?' class="me"':''}><td>${esc(n)}</td><td><i style="width:${Math.round((ps[i]||0)*100)}%"></i></td><td>${Math.round((ps[i]||0)*100)}%</td></tr>`).join('')}</table><button type="button">${only===first?'Show all species':'Show only this species'}</button></div>`).addTo(map);
 me.on('close',()=>{if(pop===me){pop=null;$('say').textContent='';map.setFilter('sel',NONE);}});
 me.getElement().querySelector('button:not(.maplibregl-popup-close-button)')?.addEventListener('click',()=>show(first));}
map.on('click',inspect);
map.getCanvas().addEventListener('keydown',e=>{if(e.key==='Enter'){const c=map.getCenter();inspect({point:map.project(c),lngLat:c});const r=document.querySelector('.pop tr');$('say').textContent=(!pop?'No crown at the centre of the map.':r?[...document.querySelectorAll('.pop tr')].map(t=>t.cells[0].textContent+' '+t.cells[2].textContent).join(', '):'No species prediction for this crown.');}});map.getCanvas().setAttribute('aria-label','Map of tree crowns. Arrow keys move the map, plus and minus zoom, Enter reads the crown at the centre.');
document.addEventListener('keydown',e=>{if(e.key==='Escape')pop?.remove();});
const tip=new maplibregl.Popup({closeButton:false,closeOnClick:false,focusAfterOpen:false,offset:12,className:'tip'});
map.on('mousemove','hit',e=>{const p=e.features[0].properties;map.getCanvas().style.cursor='pointer';if(pop||!p.top1_name)return tip.remove();tip.setLngLat(e.lngLat).setText(p.top1_name+(p.top1_p>=0?', '+Math.round(p.top1_p*100)+'%':'')).addTo(map);});
map.on('mouseleave','hit',()=>{map.getCanvas().style.cursor='';tip.remove();});
}
}
</script></body></html>
'''
