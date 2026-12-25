// Only loaded with ?selftest=PORT (click everything, send a report) or ?at=s2&press=aBtns:2 (one state, for a screenshot).
{const Q=new URLSearchParams(location.search),errors=[];addEventListener("error",e=>errors.push("JS "+e.message));
const out=(g,o,t=2)=>g.x<o.x-t||g.y<o.y-t||g.x+g.width>o.x+o.width+t||g.y+g.height>o.y+o.height+t;
const meet=(p,q,t=1)=>p.x+t<q.x+q.width&&q.x+t<p.x+p.width&&p.y+t<q.y+q.height&&q.y+t<p.y+p.height;
const has=(b,p,t=2)=>p.x>b.x+t&&p.x<b.x+b.width-t&&p.y>b.y+t&&p.y<b.y+b.height-t;
const near=(p,q,d)=>Math.hypot(p.x-q.x,p.y-q.y)<d;
const cut=(a,b,c,d)=>{const z=(p,q,r)=>(q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x);return z(a,b,c)*z(a,b,d)<0&&z(c,d,a)*z(c,d,b)<0};
function look(s,at,bad){const v=s.viewBox.baseVal,view={x:v.x,y:v.y,width:v.width,height:v.height},say=t=>{const k=s.id+t;if(!look.seen.has(k)){look.seen.add(k);bad.add(`${s.id} [${at}] ${t}`)}};
 const nodes=[...s.querySelectorAll(".nd")].map(g=>({id:g.dataset.id,b:g.querySelector(".sh").getBBox(),g})),texts=[...s.querySelectorAll("text")].map(t=>({t,b:t.getBBox()})).filter(x=>x.b.width);
 nodes.forEach((n,i)=>{if(out(n.b,view))say("box outside: "+n.id);n.g.querySelectorAll("text").forEach(t=>{if(t.textContent&&out(t.getBBox(),n.b))say("text wider than box: "+n.id)});nodes.slice(i+1).forEach(m=>{if(meet(n.b,m.b))say(`boxes overlap: ${n.id} ${m.id}`)})});
 s.querySelectorAll(".fo rect").forEach(r=>{if(out(r.getBBox(),view))say("folder outside: "+r.parentNode.dataset.id)});
 const lines=[...s.querySelectorAll("path.e")].map(e=>{const l=e.getTotalLength(),k=Math.ceil(l/6);if(!s.querySelector(e.getAttribute("marker-end").slice(4,-1)))say("no arrow head");return{a:e.dataset.a,b:e.dataset.b,p:Array.from({length:k+1},(_,i)=>e.getPointAtLength(l*i/k))}});
 texts.forEach((x,i)=>{if(out(x.b,view))say("text outside: "+x.t.textContent);texts.slice(i+1).forEach(y=>{if(x.t.parentNode!==y.t.parentNode&&meet(x.b,y.b))say(`texts overlap: ${x.t.textContent} / ${y.t.textContent}`)});
  if(x.t.classList.contains("el")&&["flow","dag"].includes(s.id))lines.forEach(e=>{if(e.p.some(p=>has(x.b,p,0)))say(`line ${e.a}>${e.b} on label ${x.t.textContent}`)});
  if(!x.t.closest(".nd"))nodes.forEach(n=>{if(meet(x.b,n.b))say(`text on box: ${x.t.textContent} / ${n.id}`)})});
 if(s.id==="k"||s.id==="k22")return;
 let crossed=0;const list=[];
 const to=(p,f)=>Math.min(...f.p.map(q=>Math.hypot(p.x-q.x,p.y-q.y))),together=(e,f,u)=>e.a===f.a&&e.p.slice(0,Math.max(0,u-2)).every(p=>to(p,f)<6)||e.b===f.b&&e.p.slice(u+2).every(p=>to(p,f)<6);
 lines.forEach((e,i)=>{const name=e.a+">"+e.b,goal=nodes.find(n=>n.id===e.b);if(goal&&e.a!==e.b){const p=e.p.at(-1),q=e.p.at(-2),c={x:goal.b.x+goal.b.width/2,y:goal.b.y+goal.b.height/2};if((p.x-q.x)*(c.x-p.x)+(p.y-q.y)*(c.y-p.y)<=0||has(goal.b,p,0))say("arrow head hidden: "+name)}nodes.forEach(n=>{if(e.p.slice(1,-1).some(p=>has(n.b,p)))say(`line ${name} runs through ${n.id}`)});if(e.p.some(p=>out({...p,width:0,height:0},view)))say("line outside: "+name);
  texts.forEach(x=>{if(!x.t.closest(".pill,.nd")&&x.t.textContent&&!x.t.classList.contains("el")&&e.p.some(p=>has(x.b,p)))say(`line ${name} on text ${x.t.textContent}`)});
  s.querySelectorAll(".pill rect").forEach(r=>nodes.forEach(n=>{if(meet(r.getBBox(),n.b))say("pill on box: "+n.id)}));
  lines.slice(i+1).forEach(f=>{const ends=[e.p[0],e.p.at(-1),f.p[0],f.p.at(-1)];for(let u=1;u<e.p.length;u++)for(let w=1;w<f.p.length;w++)if(cut(e.p[u-1],e.p[u],f.p[w-1],f.p[w])&&!ends.some(z=>near(z,e.p[u],14))&&!together(e,f,u)){crossed++;list.push(`${name} x ${f.a}>${f.b}`);u=1e9;break}})});
 const known=+(s.dataset.crossings||0);if(known)look.known.add(`${s.id} [${opened}] ${known}`);if(crossed>known)say("lines cross: "+list.join("; "))}
look.seen=new Set();look.known=new Set();
async function all(){const bad=new Set(),ids=new Set(RULES.map(r=>r.id));let clicks=0,states=0;
 const check=at=>{states++;document.querySelectorAll("main svg").forEach(s=>look(s,at,bad));document.querySelectorAll("[data-rule]").forEach(a=>{if(!ids.has(a.dataset.rule)||!$("rule-"+a.dataset.rule.replace("/","-")))bad.add("unknown rule "+a.dataset.rule)})};
 const press1=(el,at)=>{clicks++;try{el.onclick?el.onclick():el.dispatchEvent(new MouseEvent("click",{bubbles:true}))}catch(e){errors.push(at+": "+e.message)}};
 check("start");
 for(const box of ["aBtns","bBtns","mBtns","tBtns","sBtns","gateBtns","insBtns","fBtns","rBtns"])for(let i=0;i<$(box).children.length;i++){const t=$(box).children[i].textContent;press1($(box).children[i],t);if($(box).children[i].getAttribute("aria-pressed")!=="true")bad.add("not pressed: "+t);if(box!=="sBtns"&&box!=="rBtns"||i<9)check(t);
  if(box==="aBtns"&&i>1||box==="bBtns"&&i){const s=$(box[0]);if(!s.querySelector(".nd.bad")||!s.querySelector(".pill"))bad.add("nothing marked: "+t);if(!["cg/","dag/","common/"].some(g=>ids.has(g+t)))bad.add("button is not a rule: "+t)}}
 MAPS.forEach(([p,src,G],k)=>{press1($("pBtns").children[k],p);const names=new Set(src.folders.map(f=>f[0]));G.forEach(([t,hits,rs],i)=>{press1($("gBtns").children[i],t);check(p+" "+t);hits.forEach(h=>{if(!names.has(h)||!document.querySelector(`#map .fo.hit[data-id="${h}"]`))bad.add(`no box ${h} for ${t}`)});rs.forEach(r=>{if(!ids.has(r))bad.add("unknown rule "+r)})});
  document.querySelectorAll("#map .fo[role=button]").forEach(f=>{press1(f,f.dataset.id);if(!f.classList.contains("hit"))bad.add("folder not marked "+f.dataset.id);if(!$("mapSay").querySelector("[data-rule]"))bad.add("folder without rules "+f.dataset.id)})});
 const used=new Set(MAPS.flatMap(m=>m[2].flatMap(g=>g[2])));ids.forEach(r=>{if(!used.has(r))bad.add("rule in no group of the file map: "+r)});
 for(const n of FLOW.states){const g=()=>document.querySelector(`#flow .nd[data-id="${n}"]`);if(!g()){bad.add("state not drawn "+n);continue}if(g().onclick){press1(g(),n);check(n);if(document.querySelectorAll("#dag .nd").length!==FLOW.pipelines[folderOf(n)].nodes.length)bad.add("DAG incomplete "+n)}}
 document.querySelectorAll("#dots .dot").forEach((d,i)=>{press1(d,"dot");if(!$("rule-"+RULES[i].id.replace("/","-")).open)bad.add("dot opens nothing "+i)});
 for(let m=1;m<7;m++)for(let n=1;n<7;n++){$("mR").value=m;$("nR").value=n;$("mR").oninput();if(m*n!==document.querySelectorAll('#k path[data-b^="b0"]').length)bad.add(`wrong arrows ${m}x${n}`)}check("sliders 6x6");
 press1($("gateBtns").children[1],"gate");for(const m of [0,MARGIN,MARGIN+1,15]){$("late").value=m;$("late").oninput();check("late "+m);if(!!document.querySelector("#gate .nd.bad")!==(m>MARGIN))bad.add("gate slider is wrong at "+m)}
 $("q").value="thread";filterRules();const hit=document.querySelectorAll("#rules details:not([hidden])").length;$("q").value="zzzz";filterRules();if(!hit||document.querySelectorAll("#rules details:not([hidden])").length)bad.add("search is wrong");
 for(const m of document.body.innerHTML.matchAll(/\b(?:cg|dag|common|uml)\/[a-z]+(?:-[a-z]+)*\b/g))if(!ids.has(m[0]))bad.add("text names unknown rule "+m[0]);
 const seen=new Set();document.querySelectorAll("[id]").forEach(e=>{if(seen.has(e.id))bad.add("same id twice "+e.id);seen.add(e.id)});
 if(document.documentElement.scrollWidth>innerWidth)bad.add("page scrolls sideways at "+innerWidth);
 return{clicks,states,width:innerWidth,rules:ids.size,"crossings no order can avoid":[...look.known],problems:[...errors,...bad]}}
if(Q.has("selftest"))all().catch(e=>({problems:["test stopped: "+e.stack]})).then(r=>fetch(`http://127.0.0.1:${+Q.get("selftest")}`,{method:"POST",mode:"no-cors",body:JSON.stringify(r)}));
else{(Q.get("press")||"").split(",").filter(Boolean).forEach(p=>{const[b,i]=p.split(":");$(b).children[+i].click()});
 if(Q.get("open")){opened=Q.get("open");showFlow();showDag()}
 if(Q.get("at"))document.querySelectorAll("main>*").forEach(x=>x.hidden=!Q.get("at").split(",").includes(x.id))}}
