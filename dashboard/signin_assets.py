"""Sign-in shared by the crown map and the tree map: its styles, and its script for one Firestore document under private/."""

CSS = r'''/* the sign-in text sits in the column of the home page */
#empty{max-width:none;padding:36px max(24px,calc((100% - 1168px)/2 + 24px))}#empty>*{max-width:560px}#empty p{text-wrap:pretty}
#signin{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0}#signin label{flex-basis:100%;font-weight:600}#idp:not([hidden])+label{margin-top:8px;padding-top:16px;border-top:1px solid var(--line)}#signin input{flex:1 1 100%;min-width:200px;padding:6px 8px;border:1px solid var(--slate);font-size:16px;color:var(--ink);background:var(--paper)}#signin button,#denied button{min-height:44px;padding:6px 14px;font-size:14px;cursor:pointer;border-radius:var(--radius);text-decoration:none;flex:none}
#ask{border:1px solid var(--green);background:var(--green);color:#fff;font-weight:600}
#idp{display:inline-flex;align-items:center;justify-content:center;gap:10px;border:1px solid #747775;background:#fff;color:#1f1f1f;font-weight:500}
#link{border:1px solid var(--green);background:var(--paper);color:var(--green)}
#ask:hover{filter:brightness(1.12)}#idp:hover{background:#f2f2f2}
#link:hover,#other:hover{background:var(--pale)}
#denied{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
#denied[hidden],#who[hidden],#idp[hidden],#signin[hidden]{display:none}
#other{border:0;background:none;color:var(--green);text-decoration:underline;text-underline-offset:3px}
#empty button:disabled{opacity:.6;cursor:default}
#said{margin-top:16px}#said:empty,#hint:empty{display:none}
@media(max-width:760px){#signin button{flex:1 1 100%}}
@media(max-width:640px){#empty{padding:24px 14px}}'''

# script(doc) names the document. A page defines links(token) itself, to read the fields of its document, and calls ask(R, ...) when member() gave no reader
JS = r'''// signin:begin
// without a data link in the address, a signed-in reader gets the links from a document that only the addresses on the access list may read: the list is kept in the database, not in this page. The key names the Firebase project and is public by design: the rule on the document is the lock
const KEY='AIzaSyCtXd3iQVKvbak1YggUMdb3rZ-IKIejGK8',DOC='https://firestore.googleapis.com/v1/projects/bci-dashboard-48345/databases/(default)/documents/private/__DOC__',ID='https://identitytoolkit.googleapis.com/v1/accounts:';
const call=async(u,o)=>{const r=await fetch(u,o);if(!r.ok)throw r.status;return r.json();},post=(u,b)=>call(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
const mail=(email,back)=>post(ID+'sendOobCode?key='+KEY,{requestType:'EMAIL_SIGNIN',email,continueUrl:back,canHandleCodeInApp:true});
// a typed address goes along, so Google does not ask for it again; without one Google lists the reader's accounts
// Google sends the reader back to this page with the answer in the address, after the # (an id token); the session id pairs that answer with this request
const away=async(p,email)=>{const r=await post(ID+'createAuthUri?key='+KEY,{providerId:p,continueUri:location.origin+location.pathname,customParameter:email?{login_hint:email}:{prompt:'select_account'}});try{localStorage.signinIdp=r.sessionId;}catch{}location.assign(r.authUri);};
// [token to read with, token to keep]: from the answer of Google, else from the code of an emailed link, else from the kept token
const session=async(code,email,kept,back,sid)=>{if(back){const r=await post(ID+'signInWithIdp?key='+KEY,{requestUri:back,sessionId:sid,returnSecureToken:true});return[r.idToken,r.refreshToken];}
 if(code){const r=await post(ID+'signInWithEmailLink?key='+KEY,{oobCode:code,email});return[r.idToken,r.refreshToken];}
 const r=await call('https://securetoken.googleapis.com/v1/token?key='+KEY,{method:'POST',body:new URLSearchParams({grant_type:'refresh_token',refresh_token:kept})});return[r.id_token,r.refresh_token];};
// the key answers only on the live site: a copy of this page elsewhere says so and links there, where the words for a service that is down would mislead
const SITE='https://bci.kanopia.org',refused=(said,e,words)=>{
 // fetch throws a TypeError when no answer came at all: both buttons need the same service, so neither may send the reader to the other
 if(e instanceof TypeError){said.textContent='This browser could not reach the Google sign-in service, which both buttons need. Check the connection. If other sites open, an ad blocker or your network may be stopping it.';return;}
 if(e!==403||location.origin===SITE){said.textContent=words;return;}
 const a=document.createElement('a');a.href=SITE+location.pathname+location.hash;a.textContent='Open the live page';said.replaceChildren('This is a copy of the page, and sign-in works only on the live site. ',a);};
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
// signin:end
// the links of a signed-in reader, null when nobody is signed in, or the words to show with the sign-in box
async function member(){const q=new URLSearchParams(location.search),code=q.get('oobCode'),h=new URLSearchParams(location.hash.slice(1)),back=q.has('state')||h.has('state')?location.href:null;let kept=null,email=null,sid=null;try{kept=localStorage.signin;email=localStorage.signinEmail;sid=localStorage.signinIdp;}catch{}
 if(!code&&!back&&!kept)return null;
 if(code||back){let kh='';try{kh=localStorage.signinHash||'';delete localStorage.signinHash}catch{}history.replaceState(null,'',location.pathname+((h.has('state')?'':location.hash)||kh))};
 // a link opened in another browser: the page asks for the address in its own field, and the dialog is left for a browser that keeps nothing, where a reload would lose the sign-in
 if(code&&!email){let can=true;try{localStorage.signinEmail='';}catch{can=false;}if(can)return{code};email=prompt('Type your email address again to finish signing in');}
 let t;try{[t,kept]=await session(code,email,kept,back,sid);try{localStorage.signin=kept;}catch{}}
 catch(e){if(e!==400)return'The sign-in did not go through. Load the page again.';try{delete localStorage.signin;}catch{}return'That sign-in has expired, or its link was already used. Ask for a new link.';}
 try{return await links(t);}catch(e){if(e!==403)return'The map did not open. Load the page again.';let w='';try{w=who(t);}catch{}return{say:'Signed in as '+w+'. This address is not on the access list.',t};}}
function ask(R,h,intro,denied,alt){try{if(location.hash&&!/(^|[#&])state=/.test(location.hash))localStorage.signinHash=location.hash}catch{}$('main-content').innerHTML='<div id="empty"><h1>'+h+'</h1><p>'+intro+'</p><form id="signin"><button id="idp" formnovalidate><svg viewBox="0 0 18 18" width="18" height="18" aria-hidden="true"><path fill="#4285F4" d="M17.64 9.2c0-.637-.057-1.251-.164-1.84H9v3.481h4.844c-.209 1.125-.843 2.078-1.796 2.717v2.258h2.908c1.702-1.567 2.684-3.874 2.684-6.615z"/><path fill="#34A853" d="M9 18c2.43 0 4.467-.806 5.956-2.18l-2.908-2.259c-.806.54-1.837.86-3.048.86-2.344 0-4.328-1.584-5.036-3.711H.957v2.332A8.997 8.997 0 0 0 9 18z"/><path fill="#FBBC05" d="M3.964 10.71A5.41 5.41 0 0 1 3.682 9c0-.593.102-1.17.282-1.71V4.958H.957A8.996 8.996 0 0 0 0 9c0 1.452.348 2.827.957 4.042l3.007-2.332z"/><path fill="#EA4335" d="M9 3.58c1.321 0 2.508.454 3.44 1.345l2.582-2.58C13.463.891 11.426 0 9 0A8.997 8.997 0 0 0 .957 4.958L3.964 7.29C4.672 5.163 6.656 3.58 9 3.58z"/></svg>Continue with Google</button><label for="email">Your email</label><input id="email" type="email" required autocomplete="email" aria-describedby="hint"><button type="button" id="link">Email me a sign-in link</button></form><p id="hint"></p><p id="who">For members of partner institutions and collaborators the team has added. Anyone else can sign in and ask for access. If the Google page shows an error, come back here and use the email link.</p><p id="said" role="status"></p><p id="denied" hidden><button type="button" id="ask">Ask for access</button> <button type="button" id="other">Use another account</button></p></div>';
 const said=$('said'),f=$('signin'),m=$('email'),b=$('link'),addr=()=>m.value.trim().toLowerCase(),keep=a=>{try{localStorage.signinEmail=a;}catch{}};said.textContent=R.say||'';
 // the address typed last time is back in the field, so a reader whose Google page failed asks for the emailed link in one press
 try{m.value=localStorage.signinEmail||'';}catch{}
 const hint=()=>{$('hint').textContent=addr().endsWith('@umontreal.ca')?'@umontreal.ca addresses do not receive the sign-in email for now. Continue with Google using a @mila.quebec address if you have one, or a Gmail, then ask for access.':'';};m.oninput=hint;hint();
 if(R.t){const a=$('ask');$('denied').hidden=false;f.hidden=$('who').hidden=true;$('hint').textContent='';$('empty').querySelector('p').textContent=denied;
  a.onclick=()=>{a.disabled=true;add(R.t,'requests/'+who(R.t)).then(r=>{said.textContent=r.ok||r.status===409?'Your request is in. You will get an email at '+who(R.t)+' once you are added.':'The request could not be sent. Ask the team directly.';},()=>{a.disabled=false;said.textContent='The request could not be sent. Try again.';});};
  $('other').onclick=()=>{try{['signin','signinEmail','signinIdp'].forEach(k=>delete localStorage[k]);}catch{}location.reload();};}
 // an emailed link opened where the address was not kept: the same field finishes the sign-in, then the page loads again signed in
 if(R.code){$('empty').querySelector('p').textContent='Type your email address again to finish signing in.';$('idp').hidden=$('who').hidden=true;b.textContent='Finish signing in';}
 f.onsubmit=e=>{e.preventDefault();if(R.code)return b.click();const a=m.validity.valid?addr():'';if(a)keep(a);
  away('google.com',a).catch(e=>refused(said,e,'That sign-in is not available right now. Use the email link'+alt+'.'));};
 b.onclick=()=>{if(!f.reportValidity())return;const a=addr();keep(a);b.disabled=true;
  if(R.code)return session(R.code,a).then(([,k])=>{localStorage.signin=k;location.reload();}).catch(()=>{b.disabled=false;said.textContent='That sign-in has expired, or the address is not the one the link was sent to. Ask for a new link.';R.code=null;b.textContent='Email me a sign-in link';$('idp').hidden=false;});
  said.textContent='Sending';
  mail(a,location.origin+location.pathname).then(()=>{b.disabled=false;b.textContent='Send again';said.textContent='Check the inbox of '+a+', and its junk folder, for a sign-in message. Open its link in this browser.';},e=>{b.disabled=false;refused(said,e,'The email could not be sent. Try again later'+alt+'.');});};}'''


def script(doc):
    return JS.replace("__DOC__", doc)
