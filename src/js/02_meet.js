/* reads «ميتنج مع محمد بكره الساعة 5» → {title:"ميتنج مع محمد", date:"2026-10-21", time:"17:00"}.
   only for text that says it's a meeting/call; needs a time. day defaults to today, or tomorrow if that time has passed. */
const MEET_RE=/(ميتنج|ميتينج|مييتنج|اجتماع|مقابلة|مقابله|انترفيو|إنترفيو|مكالمة|مكالمه|كول|call|meeting|zoom|زوم)/i;
const AR_DAYS=[["الأحد","الاحد","الحد","حد"],["الاثنين","الإثنين","الاتنين","اتنين","اثنين"],["الثلاثاء","التلات","الثلاث","التلاتاء","تلات"],["الأربعاء","الاربعاء","الأربع","الاربع","اربع"],["الخميس","خميس"],["الجمعة","الجمعه","جمعة","جمعه"],["السبت","سبت"]];
/* «حد» is also "someone" and «اتنين» "two": as days they need «يوم» before them. «جمعة»، «خميس» are also names: not a day right after «مع» (#13) */
const BARE_DAY=/^(حد|اتنين|اثنين|تلات|اربع)$/,NAME_DAY=/^(خميس|جمعة|جمعه|سبت)$/;
const AR_MONTHS={"يناير":1,"فبراير":2,"مارس":3,"ابريل":4,"أبريل":4,"مايو":5,"يونيو":6,"يوليو":7,"اغسطس":8,"أغسطس":8,"سبتمبر":9,"اكتوبر":10,"أكتوبر":10,"نوفمبر":11,"ديسمبر":12};
/* The simple Arabic day words (#101): «غداً», «بعد غد», «اليوم»… shared by the meeting reader and the quick box (qaParseDay).
   Returns [days from today, the text without the word], or null. They are whole words, a comma or full stop after them goes too.
   Two of them also mean something else, so they are read with more care:
   «غدا» is also "lunch" («غدا مع سارة»، «عزومة على غدا») and «اليوم» is also "the day" («اليوم الوطني»، «طول اليوم»، «اليوم 5»).
   In a task they count only as the last word or before a part of the day; «اليوم» also as the first word. In a meeting they count anywhere. */
const dayRe=w=>new RegExp("(^|\\s)[ول]?(?:"+w+")(?=[\\s،,.؟?!！]|$)[،,.؟?]*");
const RE_AFTER_TOM=dayRe("بعد (?:الغد|غد(?:اً|ًا|ا|ٍ)?)"),RE_TOM=dayRe("(?:يوم )?غد(?:اً|ًا|ٍ)?|يوم الغد"),RE_GHADA=dayRe("غدا"),RE_TODAY=dayRe("اليوم");
const DAY_PART=/^(?:(?:بعد|قبل|في) )?(?:الساع[ةه]|الصبح|صباح[ًا]*|الفجر|الظهر|الضهر|العصر|المغرب|العشاء?|المساء?|مساء[ًا]*|الليل|بالليل|ليل[ًا]*|[إا]ن شاء)(?=[\s،,.؟?!！]|$)/;
const FOOD=/(^|\s)(على|[إا]?طلب|عزوم[ةه]|تجهيز|[إا]?جهز|تحضير|[إا]?حضر|طبخ|[إا]?طبخ|[إا]?عمل|شراء|[إا]?شتري)$/;
const NOT_TODAY=/(^|\s)[لوب]?(نهاية|باقي|بقي[ةه]|آخر|اخر|أول|اول|بداية|نص|نصف|منتصف|وسط|طول|طوال|مدار|خلال|أثناء|اثناء|معظم|نفس|كل|قبل|بعد|من|في|هذا|خطة|ملخص|جدول|قايمة|قائمة|مهام|تسكات|أهداف|اهداف|روتين|تقرير|مواعيد|أخبار|اخبار|المصري)$/;
function arDayWord(s){
  const parts=m=>[s.slice(0,m.index).trim(),s.slice(m.index+m[0].length).trim()],join=p=>p.join(" ").trim();
  let m=s.match(RE_AFTER_TOM);if(m)return [2,join(parts(m))];
  m=s.match(RE_TOM);if(m)return [1,join(parts(m))];
  const free=MEET_RE.test(s),ends=after=>!after.replace(/[!！\s]/g,"")||DAY_PART.test(after);
  m=s.match(RE_GHADA);if(m){const p=parts(m);if(!FOOD.test(p[0])&&(free||ends(p[1])))return [1,join(p)]}
  m=s.match(RE_TODAY);if(m){const p=parts(m),part=DAY_PART.test(p[1]);
    if(!NOT_TODAY.test(p[0])&&(part||!/^(ال|كله|كامل|[0-9٠-٩])/.test(p[1]))&&(free||!p[0]||ends(p[1])))return [0,join(p)]}
  return null}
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
  if(cut(/بعد\s*(بكره|بكرة|بكرا)/))day=addD(2);
  else if(cut(/(بكره|بكرة|بكرا)/))day=addD(1);
  else if(cut(/(النهارده|النهاردة|انهارده|اليوم ده|النهار ده)/))day=addD(0);
  else if(!day){const w=arDayWord(s);if(w){day=addD(w[0]);s=w[1]}}
  if(!day){for(let i=0;i<7&&!day;i++)for(const w of AR_DAYS[i]){const r=new RegExp("(?:(?:^|\\s)(?:ال)?يوم)"+(BARE_DAY.test(w)?"":"?")+"(?:^|\\s)"+w+"(?=\\s|$)","g");
    const x=[...s.matchAll(r)].find(x=>!(NAME_DAY.test(w)&&!/يوم/.test(x[0])&&/(^|\s)(مع|و|عند)$/.test(s.slice(0,x.index))));
    if(x){s=(s.slice(0,x.index)+" "+s.slice(x.index+x[0].length)).replace(/\s+/g," ").trim();day=addD((i-base.getDay()+7)%7);break}}}
  cut(/(?:^|\s)يوم(?=\s|$)/);
  if(!day){day=addD(0);if(!noTime&&h*60+mi<=now.getHours()*60+now.getMinutes())day=addD(1)}
  const title=s.replace(/\s+(في|على|الساعة|الساعه)$/,"").trim()||"ميتنج";
  const p2=n=>String(n).padStart(2,"0");
  const date=`${day.getFullYear()}-${p2(day.getMonth()+1)}-${p2(day.getDate())}`;
  if(noTime)return {title,date,time:"",partial:true};
  return {title,date,time:`${p2(h)}:${p2(mi)}`};
}
if(typeof module!=="undefined")module.exports={parseMeet};
