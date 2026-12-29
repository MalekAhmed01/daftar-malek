// the calendar script people paste into Google (calScript in 03_meetings.js), run against a small stand-in for Google
const fs=require("fs"),src=fs.readFileSync(__dirname+"/../src/js/03_meetings.js","utf8");
const text=eval("("+src.match(/function calScript\(key\)\{[\s\S]*?\n(?=let calDraftKey)/)[0]+")")("k");
const evs={},props={};let n=0;
const ev=id=>({getId:()=>id,setTitle(t){evs[id].t=t},setTime(a){evs[id].at=+a},setDescription(){},addPopupReminder(){},deleteEvent(){if(!evs[id])throw new Error("gone");delete evs[id]}});
const cal={getName:()=>"c",getEventById:i=>evs[i]?ev(i):null,createEvent(t,a){const i="g"+ ++n;evs[i]={t,at:+a};return ev(i)}};
const env={CalendarApp:{getDefaultCalendar:()=>cal},PropertiesService:{getScriptProperties:()=>({getProperty:k=>props[k]||null,setProperty(k,v){props[k]=v},deleteProperty(k){delete props[k]}})},
  LockService:{getScriptLock:()=>({waitLock(){},releaseLock(){}})},ContentService:{MimeType:{JSON:1},createTextOutput:t=>({setMimeType:()=>JSON.parse(t)})}};
const doPost=new Function(...Object.keys(env),text+";return doPost")(...Object.values(env));
const call=o=>doPost({postData:{contents:JSON.stringify({key:"k",start:"2026-12-30T10:00:00Z",end:"2026-12-30T11:00:00Z",...o})}});
let f=0;const ok=(c,m)=>{console.log((c?"PASS ":"FAIL ")+m);if(!c)f++};
const a=call({action:"save",id:"",mid:"m1",title:"one"}),b=call({action:"save",id:"",mid:"m1",title:"two"});
ok(a.ok&&b.id===a.id&&Object.keys(evs).length===1&&evs[a.id].t==="two","an answer that was lost: the next save changes the same event");
call({action:"delete",id:"",mid:"m1"});ok(!Object.keys(evs).length&&!Object.keys(props).length,"deleted by the meeting's id, without the event's");
ok(call({action:"delete",id:a.id,mid:"m1"}).ok,"deleted twice: no error");
const c=call({action:"save",id:"",title:"old page"});ok(c.ok&&evs[c.id],"a page that does not send the meeting's id still works");
ok(call({action:"save",id:c.id,mid:"m2",title:"x"}).id===c.id&&Object.keys(evs).length===1,"an event from before is found by its own id");
const d=call({action:"save",id:"deleted-by-hand",mid:"m3",title:"y"}),e=call({action:"save",id:"deleted-by-hand",mid:"m3",title:"z"});
ok(d.id===e.id&&Object.keys(evs).length===2,"an old event's id that is gone, and a lost answer: still one event");
ok(call({key:"no",action:"ping"}).err==="key","a wrong key is refused");
console.log(f,"failures");process.exit(f?1:0);
