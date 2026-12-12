import sys
src = open(sys.argv[1], encoding="utf8").read()

def rep(old, new, count=1):
    global src
    n = src.count(old)
    assert n == count, (n, old[:80])
    src = src.replace(old, new)

# daily progress chart at the top of الأسبوع: one bar per day for the last 14 days, time runs right-to-left like the page
rep('''.week{padding:8px 16px 16px;display:flex;flex-direction:column;gap:8px}''',
'''.week{padding:8px 16px 16px;display:flex;flex-direction:column;gap:8px}
.trend{padding:4px 16px 14px;display:flex;flex-direction:column;gap:6px}
.trend-sum{font-size:13.5px;color:var(--muted)}
.trend-sum b{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums}
.tb-bars{display:flex;gap:4px;border-bottom:1px solid var(--line);padding-top:20px}
.tb{flex:1;height:96px;position:relative;display:flex;justify-content:center;align-items:flex-end;outline:none;border-radius:4px}
.tb i{display:block;width:100%;max-width:22px;background:var(--accent);border-radius:4px 4px 0 0;opacity:.45}
.tb.now i{opacity:1}
.tb b{position:absolute;left:0;right:0;text-align:center;font-size:11.5px;font-weight:600;color:var(--ink);font-variant-numeric:tabular-nums;visibility:hidden;line-height:1}
.tb.show b,.tb:hover b,.tb:focus-visible b{visibility:visible}
.tb:hover i,.tb:focus-visible i{opacity:1}
.tb:focus-visible{box-shadow:0 0 0 2px var(--accent)}
.tb-days{display:flex;gap:4px}
.tb-days span{flex:1;text-align:center;font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}
.tb-days span.now{color:var(--ink);font-weight:600}''')

rep('''    v.innerHTML=`<section class="section"><h2>اللي خلص آخر 7 أيام''',
'''    v.innerHTML=trendChart()+`<section class="section"><h2>اللي خلص آخر 7 أيام''')

rep('''const fmtShort=s=>''', '''function trendChart(){
  // a parent that closed because its subtasks closed is not counted twice
  const counted=tasks.filter(t=>t.status==="done"&&t.doneDate&&!subsOf(t.id).length);
  const days=[...Array(14)].map((_,i)=>ymd(new Date(Date.now()-(13-i)*864e5)));
  const per=days.map(d=>counted.filter(t=>t.doneDate===d).length);
  const max=Math.max(1,...per), top=per.lastIndexOf(Math.max(...per));
  const thisWeek=per.slice(7).reduce((a,b)=>a+b,0), lastWeek=per.slice(0,7).reduce((a,b)=>a+b,0);
  const diff=thisWeek-lastWeek;
  const verdict=!thisWeek&&!lastWeek?"لسه مفيش حاجة خلصت في الأسبوعين دول.":
    diff>0?`أكتر من الأسبوع اللي قبله بـ <b>${diff}</b>.`:diff<0?`أقل من الأسبوع اللي قبله بـ <b>${-diff}</b>.`:"نفس الأسبوع اللي قبله.";
  const wd=d=>new Date(d+"T12:00").toLocaleDateString("ar-u-nu-latn",{weekday:"long",day:"numeric",month:"long"});
  return `<section class="section"><h2>التطور<small>آخر 14 يوم</small></h2>
    <div class="trend">
      <div class="trend-sum">آخر 7 أيام <b>${thisWeek}</b> تاسك، ${verdict}</div>
      <div class="tb-bars" role="group" aria-label="عدد التسكات اللي خلصت كل يوم آخر 14 يوم">${per.map((c,i)=>{const h=c?Math.max(4,Math.round(c/max*90)):2;return `<div class="tb ${i===13?"now":""} ${(i===13||(i===top&&c))?"show":""}" role="img" tabindex="0" title="${esc(wd(days[i]))}: ${c}" aria-label="${esc(wd(days[i]))}: ${c}"><b style="bottom:${h+4}px">${c}</b><i style="height:${h}px;${c?"":"opacity:.3"}"></i></div>`}).join("")}</div>
      <div class="tb-days" aria-hidden="true">${days.map((d,i)=>`<span class="${i===13?"now":""}">${+d.slice(8)}</span>`).join("")}</div>
    </div></section>`;
}
const fmtShort=s=>''')

open(sys.argv[2], "w", encoding="utf8").write(src)
print("ok")
