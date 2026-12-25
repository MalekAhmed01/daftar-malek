/* ===== signed in with an account (Supabase) =====
   The session the shared clients use (44_shared.js, #115), and in the friends' beta the whole notebook too (scripts/patch_beta.py fills in its project and
   its own SB_SESS). build.py fills the address and the key from DAFTAR_SB_URL and DAFTAR_SB_KEY; without them there is no shared section.
   The key is the publishable one: what an account may read or change is decided on the server (Row Level Security). */
const SB_URL="", SB_KEY="", SB_SESS="daftar-share-session";
/* the account's data was taken off this browser (signed out, or deleted): from here until the reload nothing is stored or sent any more. A save
   that waited, a poll on its way or the page being hidden would write the whole notebook back */
let sbGone=false;
const sbLS={get:k=>{try{return JSON.parse(localStorage.getItem(k)||"null")}catch(_){return null}},set:(k,v)=>{if(sbGone&&v!=null)return true;try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v));return true}catch(_){return false}}};
let sbSess=sbLS.get(SB_SESS);
/* 23 Dec (#45 step 3, as ghFetch in the notebook): every request gives up after 20 s without an answer (then 60 s for the body, or `body` ms), so one that never
   settles cannot stop saving for good. The 20 s include sending, so a big save gets 1 s more per 50 KB over the first 100 KB (in bytes: an Arabic letter is two).
   Not a call to ghFetch: an account needs no GitHub store. */
const sbFetch=async(url,opt,body)=>{const c=new AbortController(),stop=()=>c.abort(new Error("السيرفر مابيردش")),t=setTimeout(stop,20000+Math.max(0,(opt&&opt.body?new Blob([opt.body]).size:0)-100000)/50);
  try{return await fetch(url,{...opt,signal:c.signal})}finally{clearTimeout(t);setTimeout(stop,body||60000)}};
/* ms the server asks to wait before the next request (Retry-After), 0 = it does not ask.
   Supabase does not let the browser read that header (checked 23 Dec 2026), so a 429 is a minute and a 503 gets the normal back-off, unless that changes */
const sbWait=r=>{const ra=(+r.headers.get("retry-after")||0)*1000;return r.status===429||(ra&&r.status===503)?Math.min(ra>0?ra:60000,3600000):0};
async function sbAuthReq(path,body,method,token){
  const r=await sbFetch(SB_URL+"/auth/v1/"+path,{method:method||"POST",headers:{"apikey":SB_KEY,"Content-Type":"application/json",...(token?{"Authorization":"Bearer "+token}:{})},body:body?JSON.stringify(body):undefined});
  let j=null;try{j=await r.json()}catch(_){}
  return {ok:r.ok,status:r.status,j,wait:sbWait(r)}}
/* full browser storage: the session is only in this page, and the older one still stored (its refresh token is used up) must not be taken back */
let sbStale="";
const sbStored=()=>{const s=sbLS.get(SB_SESS);return s&&s.access_token!==sbStale?s:null};
function sbKeep(j){sbSess={access_token:j.access_token,refresh_token:j.refresh_token,expires_at:j.expires_at||Math.floor(Date.now()/1000)+(j.expires_in||3600),user:{id:j.user.id,email:j.user.email}};
  sbStale="";if(!sbLS.set(SB_SESS,sbSess)){const s=sbLS.get(SB_SESS);sbStale=s?s.access_token:""}return sbSess}
async function sbSignIn(email,pw){
  let r;try{r=await sbAuthReq("token?grant_type=password",{email,password:pw})}catch(_){throw new Error("net")}
  if(!r.ok)throw new Error(r.status===400||r.status===401||r.status===422?"bad":r.status===429?"rate":"other");
  return sbKeep(r.j)}
let sbRefreshing=null;
/* another tab may have refreshed already (refresh tokens are single-use): adopt its newer session instead of signing out */
/* 12 Dec (review 3.9): if the stored session belongs to ANOTHER account (someone signed in from another tab), this tab still shows
   the first account and writes with its id, so it starts again as the new account instead of taking the token (same rule as sbNeedLogin). */
/* sbOther = the stored session is another account's. Seen in the storage event: this tab starts again. If the user answers Stay to
   «leave page?» (unsent changes) nothing is sent or refreshed while it lasts: the queue is kept and the pill says why. */
let sbOther=false;
/* the notebook, when it is the account's own (the beta); null in the notebook on GitHub, where only the shared section is signed in */
const sbDb=()=>typeof db!=="undefined"&&db&&db.uid?db:null;
/* whose rows the page shows: the account's own notebook, or the shared section's (44_shared.js) */
const sbWho=()=>{const d=sbDb();return d?d.uid:shS&&shS.uid};
function sbAdopt(){const s=sbStored(),who=sbWho();
  sbOther=!!(s&&s.user&&who&&s.user.id!==who);if(sbOther)return false;
  /* compared by the token itself: after a 401 this tab sets expires_at=0, and the same token must not be taken back from storage */
  if(s&&s.user&&(!sbSess||s.access_token!==sbSess.access_token)){sbSess=s;return true}return false}
async function sbToken(){
  if(!sbSess)throw new Error("auth");
  sbAdopt();if(sbOther){const d=sbDb();if(d&&!d.busy())location.reload();throw new Error("net")}
  if(sbSess.expires_at-60>Date.now()/1000)return sbSess.access_token;
  if(!sbRefreshing)sbRefreshing=(async()=>{
    try{const used=sbSess.refresh_token,who=sbSess.user.id;
      /* signing out and in takes less time than a slow answer: it must not touch the session of whoever came in since, nor be used in their name */
      const same=()=>{sbAdopt();if(sbOther)throw new Error("net");if(!sbSess)throw new Error("auth");if(sbSess.user.id!==who)throw new Error("net")};
      const r=await sbAuthReq("token?grant_type=refresh_token",{refresh_token:used});
      same();
      if(r.ok){if(sbSess.refresh_token===used)sbKeep(r.j);return}
      /* the token was rejected: if another tab already rotated it, use that one; only a real rejection (400/401/403) signs out, never rate limits or server errors */
      /* it may have been sent a moment before this one, with its answer not stored yet: removing the session now would sign that tab out too */
      for(let i=0;;i++){
        if(sbSess.refresh_token!==used&&sbSess.expires_at-60>Date.now()/1000)return;
        if(i>=10||![400,401,403].includes(r.status))break;
        await new Promise(done=>setTimeout(done,100));same()}
      if(r.status===400||r.status===401||r.status===403){sbSess=null;sbLS.set(SB_SESS,null);throw new Error("auth")}
      throw Object.assign(new Error("net"),{wait:r.wait})}
    catch(e){throw e.message==="auth"||e.wait?e:new Error("net")}
    finally{sbRefreshing=null}})();
  await sbRefreshing;return sbSess.access_token}
/* the server refused token t before its time (a phone with a slow clock): this tab must not take the same dead token back from storage. It is not
   written there: another tab may have stored a newer session that this one does not see yet, and writing the old one over it would sign both out */
function sbRefused(t){sbAdopt();if(sbOther)throw new Error("net");if(!sbSess)throw new Error("auth");
  if(sbSess.access_token!==t)return;
  sbSess.expires_at=0;const s=sbLS.get(SB_SESS);if(s&&s.access_token===t)sbStale=t}
async function sbRest(path,opt,again){
  const t=await sbToken(),who=sbSess.user.id;
  const r=await sbFetch(SB_URL+"/rest/v1/"+path,{cache:"no-store",...(opt||{}),headers:{"apikey":SB_KEY,"Authorization":"Bearer "+t,...((opt&&opt.body)?{"Content-Type":"application/json"}:{}),...((opt&&opt.headers)||{})}});
  if(r.status===401){if(again===false)throw new Error(sbSess&&sbSess.user.id!==who?"net":"auth");
    sbRefused(t);if(sbSess.user.id!==who)throw new Error("net");   // not again in the name of whoever signed in meanwhile
    return sbRest(path,opt,false)}
  return r}
