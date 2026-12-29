/* ===== what the watch page (50_watch.js) its player (52_player.js) and its pages (53_watch_pages.js) remember =====
   Read before every other script file, the stores (35) included: a store that already has the rows delivers them while the script is still running, and a var
   set further down would then be read as undefined, or write an empty list over the rows. */
var watchList=[],wvLists=[],wvAdd="",wvAddList="",wvErr="",wvText="",wvBase="",wvT=0;
/* the page that is open (53_watch_pages.js): an item, a list ("none": what is in no list), its tab and its search */
var wvId="",wvList="",wvTab="",wvTabAt="",wvQ="",wvFull=false,wvBig=false,wvInApp=false,wvLeaving=false,wvKept={},wvLost={},wvComposing=false,wvEsc=false,wvWin=null,wvMoving="",wvSeen={},wvLookT=0;
/* what a list or a search shows: its order, one channel, and how many so far */
var wvSort="new",wvChan="",wvShown=20,wvViewNow="",wvShownIds=[];   // wvShownIds: the ids of the open list, in the order they were drawn
var wvTyping=false;
var WV_HOST="https://www.youtube.com",WV_YT=/^[\w-]{11}$/;
/* a playlist that can be embedded: a mix (RD…) and «watch later» or «liked» (WL, LL) cannot */
var WV_LIST=/^(PL|UU|FL|OLAK5uy_)[\w-]{10,60}$/,WV_SP=/^(track|album|playlist|episode|show)\/[A-Za-z0-9]{22}$/;
/* Spotify's picture: an address from a stored row is used only when it is one of theirs (scripts/csp.py allows the same) */
var WV_THUMB=/^https:\/\/((i\.scdn\.co|[a-z0-9-]+\.spotifycdn\.com)\/image|mosaic\.scdn\.co\/\d+)\/[A-Za-z0-9]+$/;
function wvKind(v){return v.kind||"video"}
/* where the small player is: fx and up are how far it is from the left and from the bottom, of the room there is (0 to 1), so another window size keeps it in sight; w its width */
function wvSeatRead(){
  let b=null;try{b=JSON.parse(localStorage.getItem("wvSeat"))}catch(_){}
  const part=x=>Number.isFinite(x)&&x>=0&&x<=1?x:0;
  return {fx:part(b&&b.fx),up:part(b&&b.up),w:b&&Number.isFinite(b.w)&&b.w>=280&&b.w<=4000?Math.max(402,b.w):0,moved:!!(b&&(b.moved||b.fx||b.up))}}
var wvSeat=wvSeatRead(),wvHold=null;
/* the sound a person set: every player starts with it, after a reload too. null: nothing was set, the player keeps its own */
function wvSoundRead(){
  let b=null;try{b=JSON.parse(localStorage.getItem("wvSound"))}catch(_){}
  return b&&Number.isFinite(b.v)&&b.v>=0&&b.v<=100&&typeof b.m==="boolean"?{v:b.v,m:b.m}:null}
/* wvSaidVol, wvSaidMute: what this player last said of itself. null: nothing yet */
var wvSound=wvSoundRead(),wvSaidVol=null,wvSaidMute=null;
var wvPid="",wvTime=0,wvDur=0,wvPosAt=0,wvPosSaved=0,wvIdxSaved=0,wvStarted=false,wvUsed=false,wvHi=0,wvVid="",wvIdx=0,wvIds=[],wvCue=null,wvWant=null,wvTo=null,wvState=-1,wvLive=false,wvReturn="",wvAuto=false,wvDeaf=0,wvDead=false,wvWait=12000,wvOn=false,wvMute=false,wvVol=100,wvRate=1;
/* what the player held when the page was left, for a reload: this browser tab only, so a tab that was closed starts clean */
function wvOpenRead(){
  let b=null;try{b=JSON.parse(sessionStorage.getItem("wvOpen"))}catch(_){}
  if(!b||typeof b.id!=="string")return null;
  const n=x=>Number.isFinite(x)&&x>0?Math.floor(x):0;
  return {id:b.id,pos:n(b.pos),idx:n(b.idx),vid:typeof b.vid==="string"&&WV_YT.test(b.vid)?b.vid:"",of:String(b.of||""),was:Array.isArray(b.was)?b.was.map(String):[]}}
/* wvKnown: the places («second:number») this player found or wrote in the store. Another one there later is another device's */
var wvKeptOpen=wvOpenRead(),wvKnown=[];
if(wvKeptOpen)setTimeout(()=>{wvKeptOpen=null},60000);   // a row that did not come by then: the player must not appear out of nowhere later
