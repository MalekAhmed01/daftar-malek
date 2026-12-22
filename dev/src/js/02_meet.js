/* reads «ميتنج مع محمد بكره الساعة 5» → {title:"ميتنج مع محمد", date:"2026-10-21", time:"17:00"}.
   only for text that says it's a meeting/call; needs a time. day defaults to today, or tomorrow if that time has passed. */
const MEET_RE=/(ميتنج|ميتينج|مييتنج|اجتماع|مقابلة|مقابله|انترفيو|إنترفيو|مكالمة|مكالمه|كول|call|meeting|zoom|زوم)/i;
const AR_DAYS=[["الأحد","الاحد","الحد","حد"],["الاثنين","الإثنين","الاتنين","اتنين","اثنين"],["الثلاثاء","التلات","الثلاث","التلاتاء","تلات"],["الأربعاء","الاربعاء","الأربع","الاربع","اربع"],["الخميس","خميس"],["الجمعة","الجمعه","جمعة","جمعه"],["السبت","سبت"]];
const AR_MONTHS={"يناير":1,"فبراير":2,"مارس":3,"ابريل":4,"أبريل":4,"مايو":5,"يونيو":6,"يوليو":7,"اغسطس":8,"أغسطس":8,"سبتمبر":9,"اكتوبر":10,"أكتوبر":10,"نوفمبر":11,"ديسمبر":12};
/* simple Arabic day words (#101), shared with the quick box (qaParseDay). They are matched as whole words: «الغداء» is lunch, not tomorrow. */
const DAY_AFTER="بعد (?:غد|الغد)",DAY_TOM="(?:يوم )?(?:غداً|غدًا|غد)";
/* «اليوم» also means "the day", so it is left alone in names («اليوم الوطني») and in phrases («آخر اليوم»، «في اليوم»).
   Returns the text without it, or null. edges: only as the first or last word (a task's title is free text). */
function cutTodayWord(s,edges){const m=s.match(/(^|\s)اليوم(?=\s|$)/);if(!m)return null;
  const before=s.slice(0,m.index).trim(),after=s.slice(m.index+m[0].length).trim(),hour=/^الساع[ةه]/.test(after);
  if(/(^|\s)(نهاية|آخر|اخر|طوال|خلال|في|هذا)$/.test(before)||(/^ال/.test(after)&&!hour))return null;
  if(edges&&before&&after.replace(/[!！\s]/g,"")&&!hour)return null;
  return (before+" "+after).trim()}
function parseMeet(raw,now){
  now=now||new Date();
  let s=String(raw).replace(/[٠-٩]/g,d=>"٠١٢٣٤٥٦٧٨٩".indexOf(d)).replace(/\s+/g," ").trim();
  if(!MEET_RE.test(s))return null;
  const cut=re=>{const m=s.match(re);if(m)s=(s.slice(0,m.index)+" "+s.slice(m.index+m[0].length)).replace(/\s+/g," ").trim();return m};
  const base=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  const addD=n=>new Date(base.getFullYear(),base.getMonth(),base.getDate()+n);
  let day=null,h=null,mi=0,ampm="",m;
  // dates with numbers first, so their numbers aren't read as the time
  {m=cut(/(\d{1,2})\s*[\/\-]\s*(\d{1,2})/);if(m){day=new Date(base.getFullYear(),+m[2]-1,+m[1]);if(day<base)day.setFullYear(day.getFullYear()+1)}}
  if(!day){m=cut(new RegExp("(\\d{1,2})\\s*("+Object.keys(AR_MONTHS).join("|")+")"));if(m){day=new Date(base.getFullYear(),AR_MONTHS[m[2]]-1,+m[1]);if(day<base)day.setFullYear(day.getFullYear()+1)}}
  const T="(\\d{1,2})(?:[:.](\\d{2}))?\\s*(?:و\\s*(نص|ربع|تلت|ثلث))?\\s*(?:(إلا|الا)\\s*(ربع|تلت|ثلث))?";
  const AP="(صباحاً|صباحا|الصبح|الصبحية|صباح|ص|الضهر|الظهر|ضهر|ظهر|العصر|عصر|المغرب|مغرب|بالليل|بليل|الليل|مساءً|مساء|م|pm|am)";
  m=cut(new RegExp("(?:ال)?(?:الساعه|الساعة|ساعة|ساعه)\\s*"+T+"\\s*"+AP+"?(?=\\s|$)","i"))||cut(new RegExp("(?:^|\\s)"+T+"\\s*"+AP+"(?=\\s|$)","i"))||cut(new RegExp("(?:^|\\s)"+T+"(?=\\s|$)"));
  if(m){h=+m[1];mi=m[2]?+m[2]:0;
    if(m[3])mi={"نص":30,"ربع":15,"تلت":20,"ثلث":20}[m[3]];
    if(m[4]){mi=60-{"ربع":15,"تلت":20,"ثلث":20}[m[5]];h=h-1}
    ampm=(m[6]||"").toLowerCase();}
  const noTime=h==null||h>23||mi>59;if(noTime){h=0;mi=0;ampm="ص"}
  const morning=/^(صباحاً|صباحا|الصبح|الصبحية|ص|صباح|am)$/.test(ampm);
  if(h>=1&&h<=11&&!morning)h+=12;           // 1–11 with no "ص" = afternoon/evening
  if(h===12&&morning)h=0;
  if(h===24)h=12;
  // day
  const word=w=>cut(new RegExp("(?:^|\\s)"+w+"(?=\\s|$)"));
  if(cut(/بعد\s*(بكره|بكرة|بكرا)/)||word(DAY_AFTER))day=addD(2);
  else if(cut(/(بكره|بكرة|بكرا)/)||word(DAY_TOM)||word("غدا"))day=addD(1);
  else if(cut(/(النهارده|النهاردة|انهارده|اليوم ده|النهار ده)/))day=addD(0);
  else if(!day){const rest=cutTodayWord(s);if(rest!==null){s=rest;day=addD(0)}}
  if(!day){for(let i=0;i<7&&!day;i++)for(const w of AR_DAYS[i]){const r=new RegExp("(?:يوم\\s*)?(?:^|\\s)"+w+"(?=\\s|$)");if(r.test(s)){cut(r);let n=(i-base.getDay()+7)%7;day=addD(n);break}}}
  cut(/(?:^|\s)يوم(?=\s|$)/);
  const dayGiven=!!day;
  if(!day){day=addD(0);if(!noTime&&h*60+mi<=now.getHours()*60+now.getMinutes())day=addD(1)}
  const title=s.replace(/\s+(في|على|الساعة|الساعه)$/,"").trim()||"ميتنج";
  const p2=n=>String(n).padStart(2,"0");
  const date=`${day.getFullYear()}-${p2(day.getMonth()+1)}-${p2(day.getDate())}`;
  if(noTime)return {title,date,time:"",partial:true};
  return {title,date,time:`${p2(h)}:${p2(mi)}`};
}
if(typeof module!=="undefined")module.exports={parseMeet};
