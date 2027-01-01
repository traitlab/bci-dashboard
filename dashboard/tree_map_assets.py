"""Tree map template. The page holds no tree data: the link to the map is read after sign-in, and the map runs in a frame."""

HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tree map</title>__FAVICON__
<style>__SITE_CSS__
__SIGNIN_CSS__
body{display:flex;flex-direction:column;position:relative;height:100vh;height:100dvh}
#main-content{position:relative;flex:1;min-height:0;display:flex;flex-direction:column}
#frame{flex:1;min-height:0;width:100%;border:0;display:block}#frame:focus-visible{outline:3px solid var(--focus);outline-offset:-3px}
#notice{position:absolute;top:16px;left:16px;z-index:1;margin:0;padding:8px 14px;max-width:calc(100% - 32px);background:var(--paper);color:var(--ink);border:1px solid var(--line);border-radius:var(--radius)}#notice[hidden]{display:none}
/* the header is compact only over the map: the sign-in page keeps the header of the other pages */
body:not(:has(#empty)) .site-shell{padding-top:0}body:not(:has(#empty)) .site-nav{margin:0}body:not(:has(#empty)) .site-nav a{padding-top:0;padding-bottom:0}body:has(#empty) .site-nav a{box-sizing:border-box}
#acct{display:flex;align-items:center;justify-content:flex-end;gap:8px;margin:0;padding:0 12px;min-height:36px;background:var(--paper);border-bottom:1px solid var(--line);color:var(--slate);font-size:13px}#acct[hidden]{display:none}
#acct span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#acct button{flex:none;min-height:32px;padding:2px 10px;border:0;border-radius:var(--radius);background:none;color:var(--green);font-size:13px;text-decoration:underline;text-underline-offset:3px;cursor:pointer}#acct button:hover{background:var(--pale)}
@media(pointer:coarse){#acct button{min-height:44px}}
/* with room, the account sits at the right end of the navigation row instead of a strip of its own */
/* 1100px is the width the menu needs, so a long address is cut short and never covers a link */
@media(min-width:1360px){#acct{position:absolute;z-index:2;top:4px;right:max(24px,calc((100% - 1552px)/2));max-width:min(340px,calc(100% - 2*max(24px,(100% - 1552px)/2) - 1100px));min-height:51px;padding:0;border:0}}
#review{position:absolute;left:10px;top:56px;z-index:1;max-width:min(420px,calc(100% - 70px));max-height:calc(100% - 110px);overflow:auto;background:var(--paper);color:var(--ink);border:1px solid var(--slate);border-radius:var(--radius);padding:12px 16px;box-shadow:0 4px 16px rgba(33,62,51,.22);font-size:14px}
#review h2{font-size:15px;margin:0 0 8px}#review p{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:0 0 8px;color:var(--ink);overflow-wrap:anywhere}#review button{min-height:44px;padding:4px 14px;border:1px solid var(--green);border-radius:var(--radius);background:var(--paper);color:var(--green);cursor:pointer}#review button:hover{background:var(--pale)}#review button:focus-visible,#acct button:focus-visible{outline:2px solid var(--focus);outline-offset:1px}#review button:disabled{opacity:.6;cursor:default}
@media(max-width:640px){body:not(:has(#empty)) .site-shell{padding:0 12px}}
</style></head>
<body>__SITE_NAV__
<p id="acct" hidden><span></span><button type="button">Sign out</button></p>
<main id="main-content" tabindex="-1"><p id="notice" role="status">Loading the tree map</p></main>
<script>
'use strict';
__SIGNIN__
const $=id=>document.getElementById(id),say=t=>{$('notice').textContent=t;$('notice').hidden=!t;},GONE='The tree map is not available right now. Ask the team.';
// the link is the one field of the document; without it the page says so, as it does for a link that is not https
const links=async t=>{const f=(await call(DOC,{headers:{Authorization:'Bearer '+t}})).fields;seen(t);return{url:f.url?f.url.stringValue:'',t};};
// ?review: the admin's list of pending requests; anyone else gets a 403 on the list and sees nothing
async function review(t){let list;try{list=await pending(t);}catch{return;}
 const box=document.createElement('aside');box.id='review';box.innerHTML='<h2>Access requests</h2>';$('main-content').append(box);
 if(!list.length){box.append('None pending.');return;}
 for(const email of list){const row=document.createElement('p'),yes=document.createElement('button'),no=document.createElement('button');
  row.textContent=email+' ';yes.textContent='Approve';no.textContent='Decline';row.append(yes,no);box.append(row);
  const act=ok=>{yes.disabled=no.disabled=true;decide(t,email,ok).then(r=>{row.textContent=r.ok?email+(ok?': approved, emailed.':': declined.'):email+': failed ('+r.status+').';});};
  yes.onclick=()=>act(true);no.onclick=()=>act(false);}}
// the menu's three links to this page keep the place on the map, and the one that is shown is marked
const TABS=['explore','tree','quality'],parts=h=>h.slice(1).split('&').filter(Boolean),tab=h=>parts(h).find(t=>TABS.includes(t)),
 // what the map shows apart from its tab, place, tree and open section: when only those differ it can switch without loading again
 state=h=>parts(h).filter(t=>!TABS.includes(t)&&!/^(map|open|tree)=/.test(t)).sort().join('&'),menu=[...document.querySelectorAll('.site-nav a[href^="tree-map.html"]')];
function mark(h){const t=tab(h),place=parts(h).filter(p=>p.startsWith('map=')),rest=t?parts(h).filter(p=>p!==t&&!p.startsWith('open=')):place;
 menu.forEach((a,i)=>{const to=[place,['explore',...rest],['quality',...rest]][i];a.href='tree-map.html'+(to.length?'#'+to.join('&'):'');
  if(i===(t==='quality'?2:t?1:0))a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});}
mark(location.hash);
function show(R){let o,at='';try{o=new URL(R.url);if(o.protocol!=='https:')throw 0;}catch{return say(GONE);}
 const a=$('acct');a.querySelector('span').textContent=who(R.t);a.hidden=false;a.querySelector('button').onclick=()=>{leave();location.reload();};
 // the map reports its view as a hash, so the address of this page is always a link to the same view; only its own origin is heard
 addEventListener('message',e=>{if(e.origin!==o.origin||!e.data||e.data.type!=='tree-map-hash')return;const h=e.data.hash;history.replaceState(null,'',typeof h==='string'&&h[0]==='#'?h:location.pathname);mark(at=location.hash);});
 // replaceState fires no hashchange, so this is a link to this page, from the menu or pasted, or the Back button: the map follows it, and loads again only when more changes than its tab and place
 addEventListener('hashchange',()=>{const h=location.hash,w=f.contentWindow;mark(h);
  if(tab(h)&&tab(at)&&state(h)===state(at))w.postMessage({type:'tree-map-go',hash:h},o.origin);else{at='';w.location.replace(R.url+h);}});
 const f=document.createElement('iframe');f.id='frame';f.title='Tree map';f.allow='geolocation; clipboard-write';f.onload=()=>say('');f.onerror=()=>say(GONE);f.src=R.url+location.hash;$('main-content').append(f);if(location.search.includes('review'))review(R.t);}
member().then(R=>{if(R&&typeof R==='object'&&'url' in R)return R.url?show(R):say(GONE);
 ask(typeof R==='string'?{say:R}:R||{},'Tree map','Every tree crown outlined on Barro Colorado Island, with the species people gave it in the field and from close-up photos. The tree data is not public, so sign in to see the map, or read <a href="input-data.html">How the map is built</a>.','The tree data is not public.','');},()=>say(GONE));
</script></body></html>
'''
