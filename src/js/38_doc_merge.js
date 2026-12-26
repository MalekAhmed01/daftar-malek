/* ===== patching a document that holds many entries =====
   24 Dec: a routine day, a money month and a journal day are one document each, and were written whole, so a device with an old copy
   dropped what another device had added. doc(id).patch(d, how, empty) says only what changed, and every store (GitHub, Supabase,
   demo) applies it here; a document that is missing starts as «empty». how, per key of d (a key not named is set as it is):
     "map"    d[key] holds only the changed entries
     "rows"   d[key] is a list of row changes: {id, fields…} edits a row (dropped if the row is gone), _add:i puts it at i if absent, _move:i moves it (and edits it) if it is there, _del:true removes it.
              _after:id (with _add, _move, _back) puts it right after that row, "" at the top; i counts only when that row is gone. _back:{fields} on an edit: when the row is gone, it is put back with these fields
     {was}    d[key] is the new text and was is the text it was made from: merged line by line, nothing written elsewhere is lost
   Patches wait under a queue key of their own: a tab still running an older version sends the shared queue, and would drop an edit
   it does not know (the beta one would delete the document). A patch carries its page and number, kept in the document: one that is already there is skipped, so a save whose answer was lost and is
   sent again is not applied twice. */
const DOC_WRITER=Math.random().toString(36).slice(2,8);let docPatches=0;
const docPatchOp=(d,how,empty)=>({d:JSON.parse(JSON.stringify(d)),how,empty,n:[DOC_WRITER,++docPatches]});
function docPatch(o,p){
  const [w,n]=p.n;if(o&&(o.edits||{})[w]>=n)return o;
  if(!o&&p.empty===null)return o;   // «empty» null: only a document that exists is changed
  const out=docMerge(o||p.empty,p.d,p.how);out.edits={...((o||{}).edits),[w]:n};return out}
/* the queue as it is stored, in two parts: the patches, and everything an older version also understands.
   Functions, not consts: the store is made while 35_github_store.js is still running, before this file */
function queueJoin(a,b){if(!b)return a;const q={...a};
  /* back in the order the edits were made (a key starts with its time): a patch put after a newer edit of the same field would bring the old value back */
  const at=o=>(o.k||"").slice(0,8);
  for(const n in b){const x=q[n]||[],y=b[n],l=[];let i=0;for(const o of y){while(i<x.length&&at(x[i])<=at(o))l.push(x[i++]);l.push(o)}q[n]=l.concat(x.slice(i))}
  return q}
function queueRest(q){return Object.fromEntries(Object.entries(q).map(([n,l])=>[n,(l||[]).filter(o=>!o.patch)]))}
function queuePatches(q){const x=Object.entries(q).map(([n,l])=>[n,(l||[]).filter(o=>o.patch)]).filter(y=>y[1].length);return x.length?Object.fromEntries(x):null}
function docMerge(o,d,how){
  const n=JSON.parse(JSON.stringify(d)),out={...(o||{}),...n};
  for(const k in how){const h=how[k],old=(o||{})[k];if(n[k]===undefined)continue;
    if(h==="map")out[k]={...(old||{}),...n[k]};
    else if(h==="rows")out[k]=rowsMerge(old,n[k]);
    else{out[k]=textMerge(h.was,n[k],old||"");
      if(out[k]!==n[k]&&n.at)out.at=Date.now()}}/* newer than an Obsidian file written just before, which would otherwise replace the merged text */
  return out}
function rowsMerge(list,changes){
  const out=Array.isArray(list)?list.slice():[],moved={};
  /* rows that move are taken out first, so each goes back in at its final place */
  for(const c of changes)if(c._move!==undefined){const i=out.findIndex(r=>r.id===c.id);if(i>=0)moved[c.id]=out.splice(i,1)[0]}
  for(const c of changes){const {_add,_del,_move,_after,_back,...f}=c,i=out.findIndex(r=>r.id===f.id);
    const put=(row,n)=>{const j=_after?out.findIndex(r=>r.id===_after):-1;out.splice(j>=0?j+1:_after===""?0:n,0,row)};
    if(_move!==undefined&&moved[f.id])put({...moved[f.id],...f},_move);
    else if(_del){if(i>=0)out.splice(i,1)}
    else if(_add!==undefined){if(i<0)put(f,_add)}
    else if(i>=0)out[i]={...out[i],...f};
    else if(_back)put({..._back,...f},out.length)}
  return out}
/* the changes that turn the lines a into the lines b: [start, end, new lines], from their longest common subsequence */
function lineHunks(a,b){
  let p=0;while(p<a.length&&p<b.length&&a[p]===b[p])p++;
  let z=0;while(z<a.length-p&&z<b.length-p&&a[a.length-1-z]===b[b.length-1-z])z++;
  const x=a.slice(p,a.length-z),y=b.slice(p,b.length-z),len=Array.from({length:x.length+1},()=>new Int32Array(y.length+1));
  for(let i=x.length-1;i>=0;i--)for(let j=y.length-1;j>=0;j--)len[i][j]=x[i]===y[j]?len[i+1][j+1]+1:Math.max(len[i+1][j],len[i][j+1]);
  const out=[];let i=0,j=0,h=null;
  while(i<x.length||j<y.length){
    if(i<x.length&&j<y.length&&x[i]===y[j]){h=null;i++;j++;continue}
    if(!h)out.push(h=[p+i,p+i,[]]);
    if(j>=y.length||(i<x.length&&len[i+1][j]>=len[i][j+1])){i++;h[1]++}else h[2].push(y[j++])}
  return out}
/* three-way merge of a text: «was» is what both sides started from, «ours» is this device's text, «theirs» what is stored now.
   changes to different lines are all applied; where both changed the same lines, both versions are kept (theirs first).
   Spaces at the end of a line are no change of it: a phone's keyboard puts one after every word, and the line would be kept twice. They stay where their line does */
function textMerge(was,ours,theirs){
  if(ours===theirs||theirs===was)return ours;
  if(ours===was)return theirs;
  const base=was.split("\n"),exact=new Set(base),near=new Map(base.map(l=>[l.trimEnd(),l]));
  const plain=L=>L.map(l=>exact.has(l)||!near.has(l.trimEnd())?l:near.get(l.trimEnd()));
  const T=theirs.split("\n"),O=ours.split("\n"),t0=plain(T),o0=plain(O);
  const all=[...lineHunks(base,t0).map(h=>[...h,0]),...lineHunks(base,o0).map(h=>[...h,1])]
    .sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[3]-b[3]);
  const clash=(s,e,h)=>(h[0]<e&&s<h[1])||(s===e&&h[0]===h[1]&&h[0]===s);
  const has=(a,b)=>!b.length||a.some((_,i)=>b.every((l,j)=>i+j<a.length&&a[i+j].trimEnd()===l.trimEnd()));
  const out=[];let at=0;
  for(let i=0;i<all.length;){
    const s=all[i][0];let e=all[i][1],j=i+1;
    while(j<all.length&&clash(s,e,all[j])){e=Math.max(e,all[j][1]);j++}
    const side=n=>{const r=[];let k=s;for(const h of all.slice(i,j))if(h[3]===n){r.push(...base.slice(k,h[0]),...h[2]);k=h[1]}r.push(...base.slice(k,e));return r};
    const mine=all.slice(i,j).some(h=>h[3]===1),other=all.slice(i,j).some(h=>h[3]===0);
    let lines;
    if(!other)lines=side(1);else if(!mine)lines=side(0);
    else{
      const t=side(0),o=side(1);
      /* the lines that one side only put between others: they go after what the other side made of those, instead of the old ones a second time */
      const put=n=>{const h=all.slice(i,j).filter(x=>x[3]===n);return h.every(x=>x[0]===x[1])?h.flatMap(x=>x[2]):null},pt=put(0),po=put(1);
      const and=(a,b)=>has(a,b)?a:[...a,...b];
      lines=pt&&!po?and(o,pt):po&&!pt?and(t,po):has(t,o)?t:has(o,t)?o:[...t,...o]}
    out.push(...base.slice(at,s),...lines);at=e;i=j}
  out.push(...base.slice(at));
  const res=out.slice();
  for(const [L,typed] of [[t0,T],[o0,O]]){
    if(L.every((l,i)=>l===typed[i]))continue;
    let i=0,j=0;const same=n=>{for(;i<n;i++,j++)if(L[i]!==typed[i])res[j]=typed[i]};
    for(const [s,e,add] of lineHunks(L,out)){same(s);i=e;j+=add.length}
    same(L.length)}
  return res.join("\n")}
