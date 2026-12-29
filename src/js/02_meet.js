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
/* Written dates (#37), shared by the meeting reader and the quick boxes: «3 يناير», «15/1», «يوم 15», «بعد 3 أيام», «الأسبوع الجاي».
   Returns {day, rest}, or {bad:true} for words that are a date we cannot place («يوم 45», «آخر الشهر», «من 3 إلى 10 يناير»), or null,
   or {keep} for one that belongs to the title: the text with that number hidden (hideNum). rest can have hidden numbers too.
   free: a meeting with its time, where any «3/4» is a date. Elsewhere it can be a fraction, so it needs «يوم» or a first number over 12. */
const AR_NUM={"تلات":3,"تلاتة":3,"ثلاث":3,"ثلاثة":3,"اربع":4,"أربع":4,"اربعة":4,"أربعة":4,"خمس":5,"خمسة":5,"ست":6,"ستة":6,"سبع":7,"سبعة":7,
  "تمن":8,"تمانية":8,"ثمان":8,"ثماني":8,"ثمانية":8,"تسع":9,"تسعة":9,"عشر":10,"عشرة":10};
const AR_NEXT="(?:الجاي[ةه]?|الجي|اللي جاي[ةه]?|القادم[ةه]?|المقبل[ةه]?)",AR_MONTH=Object.keys(AR_MONTHS).join("|");
/* a day name is sure with «ال»; «خميس» and «حد» alone are also a name and "someone" (#13), so they need «يوم» */
const DAY_NAME="(?:(?:(?:ل|ال)?يوم )?("+AR_DAYS.flat().filter(w=>/^ال/.test(w)).join("|")+")|ل?يوم ("+AR_DAYS.flat().filter(w=>!/^ال/.test(w)).join("|")+"))";
/* words whose «next week» or «3 December» says what they are about, not when to do them */
const ABOUT="(?:^|\\s)[لوب]?(?:ال)?(?:خط[ةه]|جدول|تقرير|ملخص|محتوى|مهام|تسكات|أهداف|اهداف|ميزاني[ةه]|حساب|حسابات|"+
  "فاتور[ةه]|فواتير|مصاريف|أحداث|احداث|أخبار|اخبار|مواعيد|فيديوهات)";
const ABOUT_SPAN=/(^|\s)(ال)?(مراجع[ةه]|امتحان|امتحانات|حفل|حفل[ةه]|رحل[ةه]|تقييم|[إا]جاز[ةه]|عروض|تخفيضات|جرد|[إا]غلاق)$/;
const ABOUT_DAY=new RegExp(ABOUT+"$"),ABOUT_PAST=new RegExp(ABOUT+"(?:\\s\\S+)?$");
/* places and events named after a date: «شارع 26 يوليو», and 6 October is also a city */
const NAMED_DATE=/(^|\s)(ال)?(ثور[ةه]|حرب|شارع|كوبري|محور|مدين[ةه]|ميدان|جامع[ةه]|مستشفى|طريق)$/;
const NAMED_6OCT=/(^|\s)(ال)?(توصيل|[أا]وردر|معاين[ةه]|عن|مشوار|زيار[ةه]|معرض|فرع|مكتب|مصنع|سكن|شق[ةه]|عياد[ةه]|مول|سفر|جنب)(?=\s|$)/;
/* after «يوم 5»: it counts something, or is a day of a challenge, or a month we do not read */
const NOT_A_DAY=new RegExp("^(?:من(?! (?:فضلك|غير|الساع[ةه]|[0-9٠-٩]))|دقيق[ةه]|دقائق|دقايق|ساع[ةه]|ساعات|يوم|أيام|صفح[ةه]|صفحات|كيلو|كم|لتر|مر[ةه]|مرات|"+
  "في (?:ال)?(?:تحدي|كورس|برنامج|رحل[ةه]|سلسل[ةه])|رمضان|شوال|شعبان|رجب|محرم|صفر|ربيع|جمادى|ذو|اللي فات|الماضي|السابق)(?=\\s|$)");
const RANGE_BEFORE=/(^|\s)(من|بين|بعد|إلى|الى|حتى|لحد|لغاي[ةه])$/,RANGE_AFTER=new RegExp("^(?:(?:إلى|الى|حتى|لحد|لغاي[ةه]|ليوم)(?=\\s|$)|"+
  "[-–]\\s*(?:يوم )?[0-9٠-٩]+(?:\\s+(?:"+AR_MONTH+")|/|\\s*$))");
/* «بعد يوم طويل», «بعد يوم الخميس», «بعد شهر رمضان»: not one day or one month from now */
const AFTER_DAY=new RegExp("^(?:ال|(?:"+AR_DAYS.flat().join("|")+"|طويل|شاق|صعب|متعب|كامل|عمل|شغل|تصوير|سفر)(?=\\s|$)|[0-9٠-٩])");
const AFTER_MONTH=new RegExp("^(?:ال|(?:رمضان|شعبان|رجب|شوال|محرم|صفر|عسل|طويل|كامل|"+AR_MONTH+")(?=\\s|$)|[0-9٠-٩])");
/* a number that stays in the title is hidden while the rest is read, so it is not taken for the hour or for another date */
const hideNum=s=>s.replace(/[0-9٠-٩]/g,d=>String.fromCharCode(0xE000+d.charCodeAt(0)));
const showNum=s=>s.replace(/[\uE030-\uE039\uE660-\uE669]/g,d=>String.fromCharCode(d.charCodeAt(0)-0xE000));
/* the text says an hour: only then is «3/4» of a meeting a date and not a fraction */
const HOUR_SAID=/ساع[ةه]\s*[\d٠-٩]|[\d٠-٩][:.][\d٠-٩]{2}|[\d٠-٩]\s*(?:ص|م|صباح|الصبح|الضهر|الظهر|العصر|المغرب|بالليل|بليل|مساءً?|am|pm)(?=[\s،,.؟?!！]|$)|[\d٠-٩]\/[\d٠-٩]+(?:\s.*)?\s[\d٠-٩]{1,2}(?:\s|$)/i;
const meetDate=(s,now)=>arDate(s,now,MEET_RE.test(s)&&HOUR_SAID.test(s));
function arDate(s,now,free){
  const n=s.replace(/[٠-٩]/g,d=>"٠١٢٣٤٥٦٧٨٩".indexOf(d)),base=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  const at=re=>n.match(new RegExp("(^|[\\s(])"+re+"(?=[\\s،,.:؟?!！)]|$)[،,.:؟?]*"));
  const plus=k=>new Date(base.getFullYear(),base.getMonth(),base.getDate()+k);
  const real=(y,mo,d)=>{const x=new Date(y,mo-1,d);return x.getMonth()===mo-1&&x.getDate()===d?x:null};
  const before=m=>(s.slice(0,m.index)+(m[1]==="("?"(":"")).trim(),after=m=>s.slice(m.index+m[0].length).trim();
  const found=(m,day)=>({day,rest:(before(m)+" "+after(m).replace(/^[-–]\s+/,"")).replace(/\(\s*\)/g," ").replace(/\s+/g," ").trim()});
  const keep=m=>{const t=s.slice(0,m.index)+hideNum(s.slice(m.index,m.index+m[0].length))+s.slice(m.index+m[0].length);return arDate(t,now,free)||{keep:t}};
  const range=m=>RANGE_BEFORE.test(before(m))||RANGE_AFTER.test(after(m));
  let m=at("(?:(?:في|بتاريخ) )?(20\\d\\d)[/-](\\d{1,2})[/-](\\d{1,2})");
  if(m){const day=real(+m[2],+m[3],+m[4]);
    if(day&&day<base&&ABOUT_PAST.test(before(m)))return keep(m);
    return day&&day>=base&&!range(m)?found(m,day):{bad:true}}
  // «3 يناير», «يوم 3 يناير 2027», «15/1», «15/1/27», «يوم 15 شهر 1», with the day's name before it or not
  m=at("((?:في|بتاريخ) )?(?:"+DAY_NAME+" )?(ل?يوم )?(\\d{1,2})(?:\\s*(?:من )?("+AR_MONTH+")(?:\\s+(20\\d\\d))?| شهر (\\d{1,2})|"+
    "\\s*([/-])\\s*(\\d{1,2})(?:\\s*[/-]\\s*((?:20)?\\d\\d))?)");
  if(m){
    const d=+m[6],mo=m[7]?AR_MONTHS[m[7]]:+(m[9]||m[11]),y=+(m[8]||m[12]||0),year=y&&y<100?2000+y:y;
    const said=!!(m[2]||m[3]||m[4]||m[5]),pre=before(m),slash=!!m[10]&&!said&&!year;
    const other=m[7]&&((!said&&NAMED_DATE.test(pre))||(d===6&&!m[4]&&!m[5]&&mo===10&&NAMED_6OCT.test(pre)));
    // «الخميس 5-6» is five to six o'clock
    const hours=m[10]==="-"&&!year&&!m[2]&&!m[5]&&!(free&&/الساع[ةه]/.test(after(m)));
    const plain=hours||(slash&&!free&&(d<=12||mo>12||["24/7","16/9","21/9"].includes(d+"/"+mo)));
    if(other||plain)return keep(m);
    {
      let day=null;
      if(year)day=real(year,mo,d);
      else for(let i=0;i<9&&!day;i++){const x=real(base.getFullYear()+i,mo,d);if(x&&x>=base)day=x}
      if(!day)return {bad:true};
      // nothing is planned in the past, and a day that has just passed is not one a year from now
      const last=year?day:real(day.getFullYear()-1,mo,d);
      if(year?day<base:last&&last>plus(-90))return ABOUT_PAST.test(pre)?keep(m):{bad:true};
      return range(m)?{bad:true}:found(m,day)}}
  // «يوم 15»: the next 15th. «يوم 5 من التحدي» and «كل يوم 30 دقيقة» are not days
  m=at("(?:(?:في|بتاريخ) )?ل?يوم (\\d{1,3})( (?:(?:من|في) )?(?:هذا )?الشهر(?: "+AR_NEXT+"| ده| دا| الحالي| هذا)?)?");
  if(m){
    if(/(^|\s)كل$/.test(before(m))||NOT_A_DAY.test(after(m)))return keep(m);
    // «يوم 5 من 30» counts days; in a meeting «يوم 15 من 3 ل 5» is its hours
    if(!MEET_RE.test(s)&&/^من [0-9٠-٩]/.test(after(m)))return keep(m);
    const mon=m[3]||"",next=new RegExp(AR_NEXT).test(mon),only=next||/هذا|ده|دا$|الحالي/.test(mon);
    if(!range(m))for(let i=next?1:0;i<(next?2:only?1:12);i++){
      const f=new Date(base.getFullYear(),base.getMonth()+i,1),x=real(f.getFullYear(),f.getMonth()+1,+m[2]);
      if(x&&x>=base)return found(m,x)}
    return {bad:true}}
  // «بعد 3 أيام», «بعد يومين», «بعد أسبوع», «بعد شهرين»; not «بعد 3 أيام من التسليم», «بعد يوم الخميس», «بعد شهر رمضان»
  m=at("بعد (?:(\\d{1,3}|"+Object.keys(AR_NUM).join("|")+") )?(يومين|يوما|يوماً|يومًا|يوم|[أا]يام|تيام|[أا]سبوعين|[أا]سبوع(?:اً|ًا|ا)?|[أا]سابيع|شهرين|شهور|[أا]شهر|شهر(?:اً|ًا|ا)?)");
  if(m){
    const next=after(m),two=/ين$/.test(m[3]),one=!m[2]&&!two,week=/سبوع|سابيع/.test(m[3]),month=/شه/.test(m[3]);
    const ends=!next||/[،,.:]$/.test(m[0])||/^[!！)]/.test(next)||DAY_PART.test(next);
    const alone=one?/^(يوم|[أا]سبوع|شهر)$/.test(m[3])&&(ends||!(week?/^(ال|طويل|صعب|كامل)/:month?AFTER_MONTH:AFTER_DAY).test(next)&&(week||month||!before(m))):true;
    if(alone&&!/^(من|ما)(\s|$)/.test(next)){
      const k=(m[2]?+m[2]||AR_NUM[m[2]]||0:1)*(two?2:1);
      if(!k)return {bad:true};
      if(!month)return found(m,plus(week?7*k:k));
      const f=new Date(base.getFullYear(),base.getMonth()+k,1),len=new Date(f.getFullYear(),f.getMonth()+1,0).getDate();
      return found(m,new Date(f.getFullYear(),f.getMonth(),Math.min(base.getDate(),len)))}}
  // «الأسبوع الجاي»: the same day next week, or the day named beside it (a week starts on Saturday)
  const wk="(?:في )?(?:ال|لل)[أا]سبوع "+AR_NEXT,dow=()=>AR_DAYS.findIndex(a=>a.includes(m[2]||m[3]));
  m=at(DAY_NAME+" "+wk)||at(wk+" "+DAY_NAME);if(m)return found(m,plus(7-(base.getDay()+1)%7+(dow()+1)%7));
  m=at(wk);if(m)return ABOUT_DAY.test(before(m))?null:found(m,plus(7));
  // «الخميس الجاي»: never today
  m=at(DAY_NAME+" "+AR_NEXT);if(m)return found(m,plus((dow()-base.getDay()+7)%7||7));
  const span="(?:الشهر|ال[أا]سبوع|السن[ةه])";
  m=at("(?:في )?(?:(?:[آا]خر|نهاي[ةه]|[أا]ول|بداي[ةه]) "+span+"(?: "+AR_NEXT+")?|(?:ال|لل)(?:شهر|سن[ةه]) "+AR_NEXT+")");
  return m&&!ABOUT_DAY.test(before(m))&&!ABOUT_SPAN.test(before(m))?{bad:true}:null}
function parseMeet(raw,now){
  now=now||new Date();
  let s=String(raw).replace(/[٠-٩]/g,d=>"٠١٢٣٤٥٦٧٨٩".indexOf(d)).replace(/\s+/g," ").trim();
  if(!MEET_RE.test(s))return null;
  const cut=re=>{const m=s.match(re);if(m)s=(s.slice(0,m.index)+" "+s.slice(m.index+m[0].length)).replace(/\s+/g," ").trim();return m};
  const base=new Date(now.getFullYear(),now.getMonth(),now.getDate());
  const addD=n=>new Date(base.getFullYear(),base.getMonth(),base.getDate()+n);
  let day=null,h=null,mi=0,ampm="",m;
  // dates with numbers first, so their numbers aren't read as the time
  const w=meetDate(s,now);if(w&&w.day){day=w.day;s=w.rest}else if(w&&w.keep)s=w.keep;
  // «3 - 4» is from three to four: not one hour, so it stays in the title
  s=s.replace(/(ساع[ةه]\s*)?\d{1,2}\s+[-–]\s+\d{1,2}(?=\s|$)/g,(x,at)=>at?x:hideNum(x));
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
  else if(!day){const d=arDayWord(s);if(d){day=addD(d[0]);s=d[1]}}
  if(!day){for(let i=0;i<7&&!day;i++)for(const w of AR_DAYS[i]){const r=new RegExp("(?:(?:^|\\s)(?:ال)?يوم)"+(BARE_DAY.test(w)?"":"?")+"(?:^|\\s)"+w+"(?=\\s|$)","g");
    const x=[...s.matchAll(r)].find(x=>!(NAME_DAY.test(w)&&!/يوم/.test(x[0])&&/(^|\s)(مع|و|عند)$/.test(s.slice(0,x.index))));
    if(x){s=(s.slice(0,x.index)+" "+s.slice(x.index+x[0].length)).replace(/\s+/g," ").trim();day=addD((i-base.getDay()+7)%7);break}}}
  cut(/(?:^|\s)يوم(?=\s|$)(?! [\uE030-\uE039])/);
  // a date that was not understood: no meeting on a guessed day, the text stays a task (#37)
  if(!day&&w&&w.bad)return null;
  if(!day){day=addD(0);if(!noTime&&h*60+mi<=now.getHours()*60+now.getMinutes())day=addD(1)}
  const title=showNum(s).replace(/\s+(في|على|الساعة|الساعه)$/,"").trim()||"ميتنج";
  const p2=n=>String(n).padStart(2,"0");
  const date=`${day.getFullYear()}-${p2(day.getMonth()+1)}-${p2(day.getDate())}`;
  if(noTime)return {title,date,time:"",partial:true};
  return {title,date,time:`${p2(h)}:${p2(mi)}`};
}
if(typeof module!=="undefined")module.exports={parseMeet};
