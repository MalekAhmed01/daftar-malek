/* n invented tasks (every fourth a parent), 2000 focus sessions and 30 clients */
n=>{const A=['work','study','home'].filter(a=>AREA[a]);if(!A.length)A.push(AREAS[0][0]);const a=[];
for(let i=0;i<n;i++){const top=i%4===0||i<4,p=i-i%4,done=i%3===0;a.push({id:'z'+i,title:'مهمة رقم '+i,area:A[(i>>2)%A.length],kind:'',pri:['red','blue','black'][i%3],client:(i>>2)%A.length===0?'عميل '+((i>>2)%30):'',stage:'',due:i%11===0?plusDays(i%40-5):'',notes:'',status:done&&!top?'done':(i%8===0?'done':'open'),planDate:i%5===0?plusDays(i%30-3):'',createdAt:Date.now()-i*36e5,doneAt:done?Date.now()-(i%200)*864e5:null,doneDate:(done&&!top||i%8===0)?plusDays(-(i%200)):null,parentId:top?'':'z'+p,repeat:null})}
tasks=a;sessions=Array.from({length:2000},(_,i)=>({id:'s'+i,taskId:'z'+(i%n),min:25,d:plusDays(-(i%90)),at:Date.now()-i*36e5}));
if(Object.keys(clients).length<30)for(let i=0;i<30;i++)clients['عميل '+i]=clients['عميل '+i]||{mode:'single'}}
