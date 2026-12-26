/* ===== the writing box of the notes and the journal: Markdown that shows its look while it is typed, as in Obsidian =====
   The <textarea> stays in the page and is still the box: everything that reads, saves, merges or restores its words goes on using its value and its
   selection. CodeMirror 6 (a file next to the page, loaded when the notes or the journal open) is only drawn over it: what is typed goes into the textarea with
   an «input» event, and what the page writes into the textarea goes into the editor. When the file cannot load, the plain textarea is there and works.
   The text is not changed by the look: it stays Markdown, in the store and in the Obsidian file.
   Functions and vars, no const at the top: the first draw can come before this file has run. */
var MD_LIB="vendor/codemirror-6.44.3/codemirror.min.mjs";
var mdCm=null,mdSet=null,mdAsked=null,mdFailed=0,mdIme=null,mdWait=0,mdKept={};

/* the box that has the focus, when it is the editor drawn over it */
function mdOf(a){
  const b=a&&a.closest&&a.closest(".cm-content")&&a.closest(".mdx-box");
  return b&&b.mdBox?b.mdBox.ta:a}

function mdLoad(){
  /* the first draw can come before the line above has run; a later draw asks again */
  if(!MD_LIB||mdCm||mdAsked||Date.now()-mdFailed<60000)return;
  mdAsked=import(new URL(MD_LIB,location.href).href).then(m=>{
    mdSet=mdParts(m);mdCm=m;mdMount();
    /* a note that opened in the read view while the file was on its way */
    if(kmId&&kmRead){kmRead=false;kmPaint()}
  }).catch(e=>{mdFailed=Date.now();console.warn("the editor did not load",e)}).finally(()=>{mdAsked=null})}

/* called after the page or the note window is drawn: the new textareas get their editor */
function mdMount(){
  /* asked for with the page: a formatted note has no box until the editor is here */
  if(view==="notes"&&notesMode!=="files")mdLoad();
  const boxes=[...document.querySelectorAll("#j-text,#n-text,#km-text,#w-text")].filter(t=>!t.md&&!t.mdBad);
  if(!boxes.length)return;
  if(!mdCm){mdLoad();return}
  /* a word is being composed in the plain box: moving the focus now would cut it */
  if(mdIme&&mdIme.isConnected){clearTimeout(mdWait);mdWait=setTimeout(mdMount,300);return}
  mdIme=null;
  /* a box that cannot be drawn stays the plain one: the page around it must still open */
  boxes.forEach(t=>{try{mdPut(t)}catch(e){console.warn("the editor could not be drawn",e);mdOff(t)}})}
document.addEventListener("compositionstart",e=>{mdIme=e.target});
document.addEventListener("compositionend",()=>{mdIme=null});

/* back to the plain textarea, with its words */
function mdOff(ta){
  for(const k of ["value","selectionStart","selectionEnd","scrollTop","readOnly","setSelectionRange","focus","blur","md"])delete ta[k];
  ta.classList.remove("md-src");ta.removeAttribute("aria-hidden");ta.removeAttribute("tabindex");ta.mdBad=true;
  document.querySelectorAll(`.mdx-box[data-md="${esc(ta.id)}"]`).forEach(x=>x.remove());delete mdKept[ta.id]}

/* The same note or day drawn again keeps its editor, with its undo history. Another one never gets it: undo would bring the first one's words. */
function mdPut(ta){
  const key=ta.id==="j-text"?ta.dataset.day:ta.id==="n-text"?kc:ta.id==="w-text"?ta.dataset.v:kmD,old=mdKept[ta.id],same=!!old&&old.key===key;
  const had=document.activeElement===ta,a=ta.selectionStart,b=ta.selectionEnd;
  if(old&&!same)old.view.destroy();
  const box=same?old:mdNew(ta,key);
  /* a new view on the same state: one that is taken out of the page and put back loses the cursor's place in Safari */
  if(same)mdView(box,old.view.state);
  box.ta=ta;ta.md=box;mdKept[ta.id]=box;
  /* the notebook moved to an account: a box drawn after that is closed too (46_moved.js) */
  if(movedOn())movedShut(ta);
  ta.after(box.el);mdHook(ta,box);
  if(same)mdTake(box,ta.value);
  mdLock(box,ta.readOnly);
  if(!had)return;
  /* a new textarea starts at 0: then the place the editor had is the right one */
  if(!same||a||b)ta.setSelectionRange(a,b);
  box.view.focus()}

/* the editor itself, on a state that is new or was already here; the scroll of a long note stays */
function mdView(box,state){
  const old=box.view,top=box.top||0;if(old)old.destroy();
  const v=box.view=new mdCm.EditorView({state,parent:box.el}),say=t=>box.ta.dispatchEvent(new CompositionEvent(t,{bubbles:true}));
  let end=0;
  v.contentDOM.addEventListener("compositionstart",()=>{clearTimeout(end);say("compositionstart")});
  /* the editor reads the finished word a moment after the event; the next word may have started by then */
  v.contentDOM.addEventListener("compositionend",()=>{end=setTimeout(()=>say("compositionend"),60)});
  if(top)requestAnimationFrame(()=>{v.scrollDOM.scrollTop=top});
  v.scrollDOM.addEventListener("scroll",()=>{if(v.dom.isConnected)box.top=v.scrollDOM.scrollTop})}

function mdNew(ta,key){
  const {EditorState,EditorView,Compartment,placeholder}=mdCm,box={key,ta,lock:new Compartment(),top:ta.scrollTop},el=document.createElement("div");
  el.className="mdx-box "+(ta.id==="j-text"?"md-day":"md-note");el.dataset.md=ta.id;el.mdBox=box;box.el=el;
  el.innerHTML=mdBar();
  mdView(box,EditorState.create({doc:ta.value,selection:{anchor:ta.value.length},extensions:[
    mdSet.all,box.lock.of([]),placeholder(ta.placeholder),EditorView.scrollMargins.of(()=>mdMargins(box)),
    EditorView.contentAttributes.of({"aria-label":ta.getAttribute("aria-label")||"",spellcheck:"true",autocorrect:"on",autocapitalize:"sentences"}),
    EditorState.transactionFilter.of(tr=>mdLimit(box,tr)),
    EditorView.updateListener.of(u=>mdTyped(box,u))]}));
  /* before the editor sees it: it would put the cursor in the link, and the link would turn back into its signs under the finger */
  el.addEventListener("mousedown",e=>{if(e.target.closest(".md-tick,.md-a,[data-mdb]")){e.preventDefault();e.stopPropagation()}},true);
  el.addEventListener("click",e=>mdPress(box,e));
  /* one Tab for the whole row of buttons, the arrows inside it */
  el.addEventListener("keydown",e=>{
    const b=e.target.closest("[data-mdb]"),to=b&&{ArrowLeft:b.nextElementSibling,ArrowRight:b.previousElementSibling}[e.key];
    if(to){e.preventDefault();to.focus()}});
  return box}

/* what lies over the text of a day: the row of buttons, and the timer bar and the tabs at the bottom. The line with the cursor is kept clear of them */
function mdMargins(box){
  /* the full screen of the watch page: the video floats over the end of the notes */
  if(box.ta.id==="w-text"&&document.body.matches(".wv-afloat.has-wvmini")){
    const low=box.el.closest(".wv-box").getBoundingClientRect().bottom-$("#wv-player").getBoundingClientRect().top;return low>0?{top:0,bottom:low}:null}
  if(!box.el.classList.contains("md-day"))return null;
  const bar=box.el.querySelector(".md-bar"),low=["#pomo","#tabs"].map($).filter(e=>e&&!e.hidden&&getComputedStyle(e).position==="fixed").map(e=>e.getBoundingClientRect()).filter(r=>r.height&&r.top>innerHeight/2);
  return {top:bar?bar.offsetHeight:0,bottom:low.length?innerHeight-Math.min(...low.map(r=>r.top)):0}}

/* typed here: into the textarea, and the page hears about it as it always did */
function mdTyped(box,u){
  if(!u.docChanged||u.transactions.some(t=>t.annotation(mdSet.fromPage)))return;
  box.write(u.state.doc.toString());
  box.ta.dispatchEvent(new Event("input",{bubbles:true}))}

/* written by the page: only the parts that differ change, each by itself, so the cursor and what undo knows of the lines between them stay in place.
   Undo does not take it back, it was not typed here */
function mdTake(box,t){
  const old=box.view.state.doc.toString();if(old===t)return;
  const A=old.split("\n"),at=[0];for(const l of A)at.push(at[at.length-1]+l.length+1);
  const changes=lineHunks(A,t.split("\n")).map(([s,e,put])=>{
    /* whole lines, with the line break before them, or after them at the top */
    let from=at[s],to=at[e],ins=put.map(l=>l+"\n").join("");
    if(e===A.length){to=old.length;ins=ins.slice(0,-1);if(s&&!put.length)from--;else if(s===e){from=to;ins="\n"+ins}}
    const was=old.slice(from,to),n=Math.min(was.length,ins.length);let a=0,b=0;
    while(a<n&&was[a]===ins[a])a++;
    while(b<n-a&&was[was.length-1-b]===ins[ins.length-1-b])b++;
    return {from:from+a,to:to-b,insert:ins.slice(a,ins.length-b)}});
  box.view.dispatch({changes,annotations:[mdSet.fromPage.of(true),mdCm.Transaction.addToHistory.of(false)]})}

/* as a textarea does at its maxlength: what fits goes in. Here it also says why */
function mdLimit(box,tr){
  const max=box.ta.maxLength;
  if(!(max>0)||!tr.docChanged||tr.annotation(mdSet.fromPage)||tr.newDoc.length<=max||tr.newDoc.length<=tr.startState.doc.length)return tr;
  setTimeout(()=>toast(`النص أطول من المسموح (${max} حرف)`));
  const parts=[];tr.changes.iterChanges((from,to,_a,_b,t)=>parts.push({from,to,t}));
  const p=parts[0],room=p.t.length-(tr.newDoc.length-max);
  if(parts.length>1||room<=0)return [];
  return {changes:{from:p.from,to:p.to,insert:p.t.slice(0,room)},selection:{anchor:p.from+room},userEvent:"input"}}

function mdLock(box,on){
  box.el.classList.toggle("md-ro",on);
  const {EditorState,EditorView}=mdCm;
  box.view.dispatch({effects:box.lock.reconfigure(on?[EditorState.readOnly.of(true),EditorView.editable.of(false)]:[])})}

/* words the page puts in for the user (a minute, a picture): one step for undo, as if typed. The cursor goes to «at», and the page to it when the box is in use */
function mdInsert(ta,from,to,words,at){
  if(ta.md){ta.md.view.dispatch({changes:{from,to,insert:words},selection:{anchor:at},scrollIntoView:ta.md.view.hasFocus,userEvent:"input.put"});return}
  ta.value=ta.value.slice(0,from)+words+ta.value.slice(to);ta.setSelectionRange(at,at);
  ta.dispatchEvent(new Event("input",{bubbles:true}))}

/* the textarea out of sight, and its value, selection, focus and lock joined to the editor */
function mdHook(ta,box){
  const own=n=>Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,n),V=own("value"),view=box.view;
  const at=n=>Math.max(0,Math.min(n,view.state.doc.length)),main=()=>view.state.selection.main;
  const def=(n,get,set)=>Object.defineProperty(ta,n,{configurable:true,get,set});
  box.write=t=>V.set.call(ta,t);
  ta.classList.add("md-src");ta.tabIndex=-1;ta.setAttribute("aria-hidden","true");
  def("value",()=>V.get.call(ta),t=>{V.set.call(ta,t);mdTake(box,V.get.call(ta))});
  /* as in a textarea, the page does not move: a redraw puts the selection back while somebody reads another part. mdShow() goes to the cursor */
  ta.setSelectionRange=(a,b)=>view.dispatch({selection:{anchor:at(a),head:at(b)}});
  def("selectionStart",()=>main().from,n=>ta.setSelectionRange(n,Math.max(n,main().to)));
  def("selectionEnd",()=>main().to,n=>ta.setSelectionRange(Math.min(n,main().from),n));
  def("scrollTop",()=>view.scrollDOM.scrollTop,n=>{view.scrollDOM.scrollTop=n});
  def("readOnly",()=>ta.hasAttribute("readonly"),on=>{ta.toggleAttribute("readonly",!!on);mdLock(box,!!on)});
  ta.focus=()=>view.focus();ta.blur=()=>view.contentDOM.blur();
  /* focused by the browser itself, not by the line above */
  ta.addEventListener("focus",()=>{if(!ta.md)return;ta.setSelectionRange(own("selectionStart").get.call(ta),own("selectionEnd").get.call(ta));view.focus()})}

/* the page goes to the cursor, after words were put in for the user */
function mdShow(ta){if(ta&&ta.md)ta.md.view.dispatch({scrollIntoView:true})}

/* ---------- the row of buttons: a phone's keyboard has no # or [ ] near */
function mdBar(){
  const ic=p=>`<svg viewBox="0 0 24 24" aria-hidden="true">${p}</svg>`;
  return `<div class="md-bar" role="toolbar" aria-label="التنسيق">${[["head","عنوان",ic('<path d="M7 5v14M17 5v14M7 12h10"/>')],
    ["bold","خط عريض",ic('<path d="M8 5h5a3.5 3.5 0 0 1 0 7H8zM8 12h6a3.5 3.5 0 0 1 0 7H8z"/>')],
    ["mark","تظليل",ic('<path d="M5 20h14M9 15l-1-3 7-8 4 3.500-7 8z"/>')],
    ["list","قائمة",ic('<path d="M4 7h11M4 12h11M4 17h11M20 7h.01M20 12h.01M20 17h.01"/>')],
    ["task","مربع إنجاز",ic('<rect x="4" y="4" width="16" height="16" rx="3"/><path d="m8.500 12.200 2.400 2.400 4.600-5"/>')],
    ["undo","تراجع",ic('<path d="M15 5l5 5-5 5M20 10H9a5 5 0 0 0 0 10h2"/>')],
    ["redo","إعادة",ic('<path d="M9 5l-5 5 5 5M4 10h11a5 5 0 0 1 0 10h-2"/>')]]
    .map(([k,n,i],x)=>`<button type="button" tabindex="${x?-1:0}" data-mdb="${esc(k)}" aria-label="${n}" title="${n}">${i}</button>`).join("")}</div>`}

function mdPress(box,e){
  const v=box.view,b=e.target.closest("[data-mdb]"),tick=e.target.closest(".md-tick"),a=e.target.closest(".md-a");
  if(a){window.open(a.dataset.href,"_blank","noopener");return}
  if(v.state.readOnly)return;
  if(tick){mdTick(v,v.posAtDOM(tick));return}
  if(!b)return;
  const k=b.dataset.mdb;
  if(k==="undo")mdCm.undo(v);else if(k==="redo")mdCm.redo(v);
  else if(k==="bold")mdWrap(v,"**");else if(k==="mark")mdWrap(v,"==");
  else mdStart(v,{head:"## ",list:"- ",task:"- [ ] "}[k]);
  v.focus()}

function mdTick(v,at){
  const l=v.state.doc.lineAt(at),m=/^(\s*(?:>\s?)*(?:[-*+]|\d+[.)])\s+\[)([ xX])\]/.exec(l.text);
  if(!m)return false;
  v.dispatch({changes:{from:l.from+m[1].length,to:l.from+m[1].length+1,insert:m[2]===" "?"x":" "},userEvent:"input"});
  return true}

/* the signs around the chosen words, or off when they are there already */
function mdWrap(v,s){
  const {from,to}=v.state.selection.main,n=s.length,text=v.state.sliceDoc(from,to);
  /* one star is a slant only when the stars are 1 or 3: two are bold */
  const odd=(a,b)=>s!=="*"||(/\**$/.exec(a)[0].length%2===1&&/^\**/.exec(b)[0].length%2===1);
  const before=v.state.sliceDoc(Math.max(0,from-4),from),after=v.state.sliceDoc(to,to+4);
  const out=before.endsWith(s)&&after.startsWith(s)&&odd(before,after);
  const inn=text.length>=2*n&&text.startsWith(s)&&text.endsWith(s)&&odd(/\**$/.test(text)?text:"",text);
  const put=out?{changes:[{from:from-n,to:from},{from:to,to:to+n}],selection:{anchor:from-n,head:to-n}}
    :inn?{changes:{from,to,insert:text.slice(n,-n)},selection:{anchor:from,head:to-2*n}}
    :{changes:[{from,insert:s},{from:to,insert:s}],selection:{anchor:from+n,head:to+n}};
  v.dispatch({...put,userEvent:"input"})}

/* what a line starts with, for every chosen line; off when they all have it */
function mdStart(v,s){
  const st=v.state,{from,to}=st.selection.main,rows=[];
  for(let i=st.doc.lineAt(from).number;i<=st.doc.lineAt(to).number;i++)rows.push(st.doc.line(i));
  const kind=t=>/^#/.test(t)?"## ":/^[-*+] \[/.test(t)?"- [ ] ":/^[-*+]/.test(t)?"- ":t;
  const cut=rows.map(l=>/^(\s*)(#{1,6} +|[-*+] \[[ xX]\] +|[-*+] +|\d+[.)] +|> ?)?/.exec(l.text)),off=cut.every(m=>m[2]&&kind(m[2])===s);
  const changes=rows.map((l,i)=>({from:l.from+cut[i][1].length,to:l.from+cut[i][0].length,insert:off?"":s})),set=st.changes(changes);
  v.dispatch({changes:set,selection:{anchor:set.mapPos(from,1),head:set.mapPos(to,1)},userEvent:"input"})}

/* ---------- the look, from the parts CodeMirror gives. Made once, when its file has arrived */
function mdParts(cm){
  const {EditorState,EditorView,Decoration,ViewPlugin,WidgetType,Annotation,keymap,syntaxTree}=cm;
  const fromPage=Annotation.define();
  class Mark extends WidgetType{
    constructor(k,words=""){super();this.k=k;this.words=words}
    eq(o){return o.k===this.k&&o.words===this.words}
    /* the same element while its line is typed in: a new one beside a word that is being composed would cut it */
    updateDOM(s){if(this.k==="point"||s.dataset.k!==this.k)return false;s.setAttribute("aria-label",this.words);return true}
    toDOM(){
      if(this.k==="pic"){const i=document.createElement("img");i.className="md-pic";i.alt="صورة";i.dataset.pic=this.words;picFill(i);i.src="data:,";return i}
      const s=document.createElement("span");
      if(this.k==="point"){s.className="md-point";s.setAttribute("aria-hidden","true");return s}
      s.className="md-tick";s.setAttribute("role","checkbox");s.setAttribute("aria-checked",String(this.k==="on"));s.setAttribute("aria-label",this.words);s.dataset.k=this.k;
      if(this.k==="on")s.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 12.5 4 4 8-9"/></svg>';
      return s}}
  const hide=Decoration.replace({}),sign=Decoration.mark({class:"md-sign"}),cls=c=>Decoration.mark({class:c}),row=c=>Decoration.line({class:c});
  const point=Decoration.replace({widget:new Mark("point")}),box=(k,words)=>Decoration.replace({widget:new Mark(k,words)});
  const INK={StrongEmphasis:cls("md-b"),Emphasis:cls("md-i"),Strikethrough:cls("md-s"),InlineCode:cls("md-c")},high=cls("md-m");
  const web=u=>/^https?:\/\/[^\s]+$/i.test(u),link=href=>Decoration.mark({class:"md-a",attributes:{"data-href":href,role:"link"}});
  /* list signs, with the spaces before them */
  const PRE=/^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?/;
  /* by the words, not by the signs: the x of a ticked box is a Latin letter too */
  /* a link's address is not the line's words: a minute or a picture would turn an Arabic line around */
  const ltr=t=>{const m=/\p{L}/u.exec(t.replace(PRE,"").replace(/!?\[([^\]]*)\]\([^)]*\)/g,"$1"));return !!m&&!/[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufefc]/.test(m[0])};

  function look(view){
    const st=view.state,doc=st.doc,out=[],atoms=[],code=[],focus=view.hasFocus;
    const near=(a,b)=>focus&&st.selection.ranges.some(r=>r.from<=b&&r.to>=a),add=(d,a,b=a)=>out.push(d.range(a,b));
    const nearLine=p=>{const l=doc.lineAt(p);return near(l.from,l.to)},gap=p=>doc.sliceString(p,p+1)===" "?p+1:p;
    for(const {from,to} of view.visibleRanges){
      syntaxTree(st).iterate({from,to,enter(n){
        const name=n.name,h=/^ATXHeading(\d)$/.exec(name);
        if(h){
          const l=doc.lineAt(n.from),m=n.node.firstChild;add(row("md-h"+Math.min(3,+h[1])),l.from);
          if(m&&m.name==="HeaderMark")add(near(l.from,l.to)?sign:hide,m.from,gap(m.to))}
        else if(INK[name]){
          if(name==="InlineCode")code.push([n.from,n.to]);
          const show=near(n.from,n.to);add(INK[name],n.from,n.to);
          for(let c=n.node.firstChild;c;c=c.nextSibling)if(/^(Emphasis|Strikethrough|Code)Mark$/.test(c.name))add(show?sign:hide,c.from,c.to)}
        else if(name==="Link"||name==="Image"){
          const u=n.node.getChild("URL"),m=n.node.getChildren("LinkMark"),href=u?doc.sliceString(u.from,u.to):"";
          /* one line only: a sign that is hidden together with a line break stops the whole editor */
          if(name==="Link"&&m.length>2&&m[1].from>m[0].to&&web(href)&&doc.lineAt(n.from).to>=n.to&&!near(n.from,n.to)){
            add(hide,n.from,m[0].to);add(hide,m[1].from,n.to);
            add(link(href),m[0].to,m[1].from)}
          if(name==="Image"){const pic=PIC_RE.exec(href);if(pic&&!near(n.from,n.to)&&doc.lineAt(n.from).to>=n.to)add(Decoration.replace({widget:new Mark("pic",pic[1])}),n.from,n.to)}
          if(name==="Image"||!u)return false;
          code.push([m[1]?m[1].from:n.from,n.to])}
        else if(name==="URL"){
          /* Arabic punctuation after an address is not part of it, as in kLinks */
          const href=doc.sliceString(n.from,n.to).split(/[،؛؟»…]/)[0],up=n.node.parent.name;
          if(up!=="Link"&&up!=="Image"&&web(href)&&!near(n.from,n.to))add(link(href),n.from,n.from+href.length);
          code.push([n.from,n.to])}
        else if(name==="QuoteMark"){
          const l=doc.lineAt(n.from);add(row("md-q"),l.from);add(nearLine(n.from)?sign:hide,n.from,Math.min(l.to,gap(n.to)))}
        else if(name==="FencedCode"){
          code.push([n.from,n.to]);
          for(let p=n.from;p<=n.to;){const l=doc.lineAt(p);add(row("md-code"),l.from);p=l.to+1}}
        else if(name==="HorizontalRule"){if(!nearLine(n.from)){add(row("md-hr"),doc.lineAt(n.from).from);add(hide,n.from,n.to)}}
        else if(name==="ListMark"){
          const l=doc.lineAt(n.from),list=n.node.parent.parent,sq=/^ \[([ xX])\] /.exec(doc.sliceString(n.to,Math.min(l.to,n.to+5)));
          if(doc.sliceString(n.to,n.to+1)!==" ")return;
          let deep=0;for(let p=list.parent;p;p=p.parent)if(p.name==="ListItem")deep++;
          const start=/^\s*$/.test(doc.sliceString(l.from,n.from))?l.from:n.from,end=n.to+(sq?sq[0].length:1);
          add(Decoration.line({class:"md-li"+(sq&&sq[1]!==" "?" md-done":""),attributes:{style:"--d:"+Math.min(deep,6)}}),l.from);
          if(sq||list.name==="BulletList"){const d=(sq?box(sq[1]===" "?"off":"on",doc.sliceString(end,l.to)):point).range(start,end);out.push(d);atoms.push(d)}
          else{if(start<n.from)add(hide,start,n.from);add(cls("md-n"),n.from,n.to)}}
      }});
      for(let p=from;p<=to;){
        const l=doc.lineAt(p);p=l.to+1;
        if(ltr(l.text))add(Decoration.line({attributes:{dir:"ltr"}}),l.from);
        for(const m of l.text.matchAll(/==(?=\S)([^=]+)==/g)){
          const a=l.from+m.index,b=a+m[0].length;if(code.some(([x,y])=>a<y&&b>x))continue;
          const d=near(a,b)?sign:hide;add(high,a,b);add(d,a,a+2);add(d,b-2,b)}}
    }
    return {deco:Decoration.set(out,true),atoms:Decoration.set(atoms,true)}}

  const plugin=ViewPlugin.fromClass(class{
    constructor(v){Object.assign(this,look(v))}
    update(u){if(u.docChanged||u.viewportChanged||u.selectionSet||u.focusChanged||syntaxTree(u.startState)!==syntaxTree(u.state))Object.assign(this,look(u.view))}
  },{decorations:p=>p.deco,provide:p=>EditorView.atomicRanges.of(v=>(v.plugin(p)||{}).atoms||Decoration.none)});

  /* the cursor does not stop before a point or a box: a letter typed there would break the list. Going back from the first word goes to the line above */
  /* a number stays as it is typed, so the cursor may stop in it */
  const DRAWN=/^\s*(?:[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+\[[ xX]\]\s+)/;
  let edge=false;   // the last key asks for the start of the line, not for one step back
  const keyed=EditorView.domEventObservers({keydown:e=>{edge=e.key==="Home"||e.metaKey||(e.ctrlKey&&e.key==="a")}});
  const stay=EditorState.transactionFilter.of(tr=>{
    if(tr.docChanged||!tr.selection||!tr.selection.main.empty||tr.annotation(fromPage))return tr;
    const h=tr.selection.main.head,l=tr.startState.doc.lineAt(h),m=DRAWN.exec(l.text),first=m?l.from+m[0].length:0;
    if(!m||h>=first||syntaxTree(tr.startState).resolveInner(l.from+l.text.search(/\S/),1).name!=="ListMark")return tr;
    const was=tr.startState.selection.main,up=was.empty&&was.head===first&&l.number>1&&!edge&&!tr.isUserEvent("select.pointer");
    return [tr,{selection:{anchor:up?l.from-1:first},sequential:true}]});

  const line=v=>v.state.doc.lineAt(v.state.selection.main.head).text,inList=v=>PRE.test(line(v));
  /* a numbered line that moved in or out counts on from its new neighbour: only «1.» can open a list under another line */
  const shift=(v,move)=>{
    if(!inList(v))return false;
    if(move===cm.indentMore){
      /* one step under the line above, no more: deeper it is no item any more. The first item has nothing to go under, so Tab leaves the text there */
      const doc=v.state.doc,l=doc.lineAt(v.state.selection.main.from),deep=t=>/^\s*/.exec(t)[0].length;let up="";
      /* past empty lines and the other lines of an item. A paragraph after an empty line ends the list */
      for(let i=l.number-1;i>0;i--){
        const t=doc.line(i).text;if(PRE.test(t)){up=t;break}
        if(t.trim()&&!deep(t)&&(i===1||!doc.line(i-1).text.trim()))break}
      if(!up)return false;
      if(deep(l.text)>deep(up))return true}
    if(!move(v))return false;
    const doc=v.state.doc,l=doc.lineAt(v.state.selection.main.head),m=/^(\s*)(\d+)[.)]/.exec(l.text);
    if(!m)return true;
    let n=1;
    for(let i=l.number-1;i>0;i--){
      const p=/^(\s*)(?:(\d+)[.)])?/.exec(doc.line(i).text);
      if(p[1].length>m[1].length)continue;
      if(p[1].length===m[1].length&&p[2])n=+p[2]+1;
      break}
    if(String(n)!==m[2])v.dispatch({changes:{from:l.from+m[1].length,to:l.from+m[1].length+m[2].length,insert:String(n)},userEvent:"input"});
    return true};
  /* Enter at the very start of an item: a whole new item above it, and the cursor stays with its words. The library cuts the space after the sign, and then it is none */
  const above=v=>{
    const s=v.state.selection.main,doc=v.state.doc,l=doc.lineAt(s.head),m=/^(\s*(?:>\s?)*\s*)([-*+]|\d+[.)])(\s+)(\[[ xX]\]\s+)?/.exec(l.text);
    if(!s.empty||!m||s.head!==l.from+m[0].length||!l.text.slice(m[0].length).trim())return false;
    const changes=[{from:l.from,insert:m[1]+m[2]+m[3]+(m[4]?"[ ] ":"")+"\n"}],num=/^\d+/.exec(m[2]);
    /* the numbers after it count on */
    if(num)for(let i=l.number,n=+num[0]+1,gap=false;i<=doc.lines;i++){
      const x=doc.line(i),rest=x.text.startsWith(m[1])?x.text.slice(m[1].length):null,k=rest&&/^(\d+)[.)]\s/.exec(rest);
      /* over empty lines, what stands deeper and the second line of an item; a paragraph after an empty line ends the list */
      if(!x.text.trim()){gap=true;continue}
      if(rest===null)break;
      if(k)changes.push({from:x.from+m[1].length,to:x.from+m[1].length+k[1].length,insert:String(n++)});
      else if(!/^\s/.test(rest)&&(gap||/^([-*+]\s|#{1,6}\s|>)/.test(rest)))break;
      gap=false}
    const set=v.state.changes(changes);
    v.dispatch({changes:set,selection:{anchor:set.mapPos(s.head,1)},scrollIntoView:true,userEvent:"input"});
    return true};
  /* the keyboard's way to what a finger presses: the link at the cursor, or the box of its line */
  const press=v=>{
    const at=v.state.selection.main.head;let n=syntaxTree(v.state).resolveInner(at,-1);
    while(n&&!/^(Link|URL)$/.test(n.name))n=n.parent;
    const u=n&&(n.name==="URL"?n:n.getChild("URL")),href=u?v.state.sliceDoc(u.from,u.to).split(/[،؛؟»…]/)[0]:"";
    if(web(href)){if(!wvHref(v.dom,href))window.open(href,"_blank","noopener");return true}
    return !v.state.readOnly&&mdTick(v,at)};
  const all=[cm.history(),keyed,EditorView.lineWrapping,
    /* what a point under «1.» needs; two spaces would be saved and move nothing */
    cm.indentUnit.of("    "),EditorView.perLineTextDirection.of(true),
    /* without what the app's own read view does not know: «---» under a line is a rule there, not a heading */
    new cm.Language(cm.markdownLanguage.data,cm.markdownLanguage.parser.configure({
      remove:["SetextHeading","IndentedCode","HTMLBlock","HTMLTag","Subscript","Superscript","Emoji","LinkReference"]}),[],"markdown"),
    keymap.of([{key:"Enter",run:above},{key:"Enter",run:cm.insertNewlineContinueMarkupCommand({nonTightLists:false})},
      /* Tab moves on to the next control, except in a list */
      {key:"Tab",run:v=>shift(v,cm.indentMore),shift:v=>/^\s/.test(line(v))&&shift(v,cm.indentLess)},{key:"Alt-Enter",run:press},
      {key:"Mod-b",run:v=>{mdWrap(v,"**");return true}},{key:"Mod-i",run:v=>{mdWrap(v,"*");return true}},
      ...cm.historyKeymap,
      /* Ctrl+K is the app's search on a Mac too; here it would also delete the line's end */
      ...cm.standardKeymap.filter(k=>k.mac!=="Ctrl-k")]),stay,plugin];
  return {fromPage,all}}

mdMount();
