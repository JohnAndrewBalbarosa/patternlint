// The linter's own flow, the rules, the commands.
const width=t=>Math.max(108,Math.max(...t.split("|").map(x=>x.length))*8.9+30);
// Columns by longest path; arrows back to an earlier state are left out of the count.
function columns(names,pairs){const L={},go=(n,seen)=>{if(L[n]!=null)return L[n];const from=pairs.filter(([a,b])=>b===n&&a!==n&&!seen.includes(a)).map(([a])=>go(a,[...seen,n])+1);return L[n]=Math.max(0,...from)};names.forEach(n=>go(n,[]));const by=[];names.forEach(n=>(by[L[n]]??=[]).push(n));return{L,by}}
// Layered layout: a long arrow gets its own slot in every column it passes, then columns are ordered so arrows do not cross.
function layered(cols,edges){const L={};cols.forEach((c,i)=>c.forEach(n=>L[n]=i));let order=cols.map(c=>[...c]);const seg=[],chain={};
 edges.forEach(([a,b],k)=>{let from=a;const way=[a];for(let i=L[a]+1;i<L[b];i++){const d="#"+k+"."+i;order[i].push(d);L[d]=i;seg.push([from,d]);way.push(d);from=d}seg.push([from,b]);way.push(b);chain[k]=way});
 const cross=o=>{const at={};o.forEach(c=>c.forEach((n,i)=>at[n]=i));let n=0;for(let i=0;i<seg.length;i++)for(let j=i+1;j<seg.length;j++){const[a,b]=seg[i],[c,d]=seg[j];if(L[a]===L[c]&&(at[a]-at[c])*(at[b]-at[d])<0)n++}return n};
 const sweep=o=>{for(let r=0;r<8;r++){const down=r%2===0;for(let i=down?1:o.length-2;down?i<o.length:i>=0;i+=down?1:-1){const next=o[down?i-1:i+1],mean=n=>{const x=seg.filter(e=>down?e[1]===n:e[0]===n).map(e=>next.indexOf(e[down?0:1]));return x.length?x.reduce((p,q)=>p+q)/x.length:o[i].indexOf(n)};const m=new Map(o[i].map(n=>[n,mean(n)]));o[i]=[...o[i]].sort((x,y)=>m.get(x)-m.get(y))}}return o};
 const swap=o=>{let n=cross(o);for(let better=true;better&&n;){better=false;for(const c of o)for(let i=0;i+1<c.length;i++){[c[i],c[i+1]]=[c[i+1],c[i]];const m=cross(o);if(m<n){n=m;better=true}else[c[i],c[i+1]]=[c[i+1],c[i]]}}return n};
 let best=cross(order),seed=7;const rnd=()=>(seed=seed*16807%2147483647)/2147483647;
 for(let t=0;t<60&&best;t++){const o=order.map(c=>t?[...c].sort(()=>rnd()-.5):[...c]);sweep(o);const n=swap(o);if(n<best){best=n;order=o}}
 const slot=n=>n[0]==="#",Y={},gap=(p,q)=>slot(p)||slot(q)?42:62;
 order.forEach(c=>{let y=0;c.forEach((n,i)=>{y+=i?gap(c[i-1],n):0;Y[n]=y});c.forEach(n=>Y[n]-=y/2)});
 for(let r=0;r<30;r++)order.forEach(c=>{const want=c.map(n=>{const near=seg.filter(e=>e.includes(n)).map(e=>Y[e[0]===n?e[1]:e[0]]);return near.length?near.reduce((p,q)=>p+q)/near.length:Y[n]});const y=[];c.forEach((n,i)=>y[i]=i?Math.max(want[i],y[i-1]+gap(c[i-1],n)):want[i]);const off=want.reduce((p,q,i)=>p+q-y[i],0)/c.length;c.forEach((n,i)=>Y[n]=y[i]+off)});
 const all=Object.values(Y),low=Math.min(...all);for(const n in Y)Y[n]=Math.round(Y[n]-low);
 return{L,Y,order,chain,crossings:best,height:Math.max(...all)-low}}
// Straight inside a column, curved between columns, so the order of the columns is enough to keep arrows apart.
function route(way,X,box,Y){let d="";way.forEach((n,i)=>{const[l,r]=X[n],y=Y[n],m=box[n];if(i){const[,pr]=X[way[i-1]],h=(pr+l)/2;d+=`C${h} ${Y[way[i-1]]} ${h} ${y} ${l} ${y}`}if(!i)d=`M${m[1]} ${y}H${r}`;else d+=`H${i===way.length-1?m[0]-2:r}`});return d}
function drawLayers(id,cols,edges,{gaps,kind,word}){const g=layered(cols,edges),s=fresh(id),M={},X={},box={},top=46;let x=24;const outs={},run=t=>Math.max(...t.split(", ").map(x=>x.length))*6.6+16;edges.forEach(([a])=>outs[a]=(outs[a]||0)+1);
 const side=(i,many)=>Math.max(0,...edges.filter(([a,,t])=>t&&g.L[a]===i&&outs[a]>1===many).map(e=>run(e[2])));
 g.order.forEach((c,i)=>{const w=Math.max(...c.map(n=>n[0]==="#"?0:width(word(n))));c.forEach(n=>{X[n]=[x-18-side(i-1,true),x+w+6+side(i,false)];g.Y[n]+=top;if(n[0]!=="#"){const k=width(word(n)),[sh,kd]=kind(n);const[t,d]=word(n).split("|");M[n]=[n,t,d||null,x+w/2,g.Y[n],k,d?50:42,sh,kd];box[n]=[x+w/2-k/2,x+w/2+k/2]}});x+=w+(i<g.order.length-1?side(i,false)+side(i,true)+24+(gaps[i]||0):0)});s.dataset.crossings=g.crossings;
 edges.forEach(([a,b,,c],k)=>arrow(s,route(g.chain[k],X,box,g.Y),{a,b,c:c||"g"}));
 edges.forEach(([a,b,t],k)=>{if(!t)return;const n=g.chain[k][1],half=run(t)/2;const at=outs[a]>1?[X[n][0]+half-2,g.Y[n]]:[X[a][1]-half,g.Y[a]];t.split(", ").forEach((w,i)=>label(s,at[0],at[1]+(i?16:-7),w))});
 const N={};for(const n in M){N[n]=node(s,M[n]);const d=N[n].querySelector(".d");if(d)d.setAttribute("class","t")}s.setAttribute("viewBox",`0 0 ${x+24} ${g.height+top*2}`);return N}
let extra=false,opened="Scanning";const mine="CheckingYourPattern";
const folderOf=n=>n.replace(/(?<!^)(?=[A-Z])/g,"_").toLowerCase();
function showFlow(){const T=[...FLOW.transitions],S=[...FLOW.states];if(extra){S.splice(S.indexOf("Reporting"),0,mine);T.push(["Scanning","IsYourPattern",mine],[mine,"Checked","Reporting"])}
 const joined={};T.forEach(([a,o,b])=>(joined[a+">"+b]??=[a,b,[]])[2].push(o));const E=Object.values(joined).map(([a,b,o])=>[a,b,o.join(", "),a===mine||b===mine?"y":"g"]),{by}=columns(S,E);
 const gaps=by.slice(1).map(()=>40);
 const N=drawLayers("flow",by,E,{gaps,word:n=>n.replace(/^Checking(?=.)/,"Checking|"),kind:n=>n==="Done"?["rect","lib"]:["round","data"]});
 for(const n in N){if(n===mine)N[n].classList.add("ghost");else if(FLOW.pipelines[folderOf(n)]){tapOn(N[n],()=>{opened=n;showFlow();showDag()},"Buksan ang "+n);if(n===opened)N[n].classList.add("on")}}press("fBtns",extra?1:0)}
function showDag(){const P=FLOW.pipelines[folderOf(opened)],short=p=>p.split("/").pop().split(".")[0],wide=P.layers.reduce((t,c)=>t+Math.max(...c.map(n=>width(short(n)))),0),room=Math.max(80,(1192-wide)/Math.max(1,P.layers.length-1));
 drawLayers("dag",P.layers,P.edges,{gaps:P.layers.slice(1).map(()=>room),word:short,kind:n=>{const t=short(n);return t==="pre"?["round","lib"]:t==="post"?["round","atom"]:["rect",n.startsWith("shared/")?"act":"data"]}});
 $("dagName").textContent=opened;$("dagFolder").textContent=`src/pipelines/${folderOf(opened)}/`}
btn("fBtns","Ngayon",()=>{extra=false;showFlow()});btn("fBtns","Magdagdag ng pattern",()=>{extra=true;showFlow()});showFlow();showDag();

// Rules
const GR=[["common","common/ : pareho sa dalawa"],["uml","uml/ : drawings"],["cg","cg/ : controller-gateway"],["dag","dag/ : dfa-dag"]],SEV={error:"#ff7b72",warning:"#f4d35e",hint:"#58c4dd"};let gr="all";
{const s=fresh("dots");let x=20;const cols=[5,4,5,10],h=GR.map(([g],i)=>Math.ceil(RULES.filter(r=>r.group===g).length/cols[i])),H=70+Math.max(...h)*48; GR.forEach(([g,t],i)=>{const w=cols[i]*46+24;folder(s,["r-"+g,t,x,10,w,H]);RULES.filter(r=>r.group===g).forEach((r,j)=>{const d=el("rect",{class:"dot",x:x+18+(j%cols[i])*46,y:48+Math.floor(j/cols[i])*48,width:34,height:34,rx:7,fill:SEV[r.severity],"fill-opacity":.75},s);el("title",{},d,r.id+": "+r.title);tapOn(d,()=>openRule(r.id),r.id)});x+=w+20});s.setAttribute("viewBox",`0 0 ${x} ${H+20}`)}
$("rules").innerHTML=GR.map(([g,t])=>`<section data-g="${g}"><h3>${t}</h3>${RULES.filter(r=>r.group===g).map(r=>`<details class="r" id="rule-${r.id.replace("/","-")}"><summary><code>${r.id}</code> <span class="${NAMES[r.severity][1]}">${r.severity}</span> <span lang="en">${esc(r.title)}</span></summary><div lang="en"><p><b>Why:</b> ${esc(r.why)}</p><p><b>Fix:</b> ${esc(r.fix)}</p></div></details>`).join("")}</section>`).join("");
function filterRules(){const q=$("q").value.trim().toLowerCase();let n=0;document.querySelectorAll("#rules section").forEach(sec=>{let any=0;sec.querySelectorAll("details").forEach(d=>{const on=(gr==="all"||gr===sec.dataset.g)&&d.textContent.toLowerCase().includes(q);d.hidden=!on;any+=on});sec.hidden=!any;n+=any});$("count").textContent=n?`${n} rules`:"Walang tumugma. Subukan ang ibang word."}
function openRule(id){gr="all";$("q").value="";press("rBtns",0);filterRules();const d=$("rule-"+id.replace("/","-"));d.open=true;d.scrollIntoView({block:"center"});d.querySelector("summary").focus({preventScroll:true})}
["all",...GR.map(g=>g[0])].forEach((g,i)=>btn("rBtns",g==="all"?"Lahat":g,()=>{gr=g;press("rBtns",i);filterRules()}));press("rBtns",0);$("q").oninput=filterRules;filterRules();
document.addEventListener("click",e=>{const a=e.target.closest("[data-rule]");if(a){e.preventDefault();openRule(a.dataset.rule)}});

// Commands
{const s=fresh("cmd");[["check","errors, at kung paano i-fix"],["threads","aling files ang pwede sa threads"],["flow","yung workflow, as text"],["graph","workflow at file map, as SVG"],["uml plan.puml","lint ng drawing mismo"],["gate","go o stop bago mag-commit"],["rules","lahat ng rules"],["explain dag/flow-cycle","bakit may ganitong rule"]].forEach(([c,o],i)=>{const y=35+i*56;node(s,["c"+i,"patternlint "+c,null,200,y,330,42,"rect","data"]);arrow(s,`M365 ${y}C400 ${y} 440 ${y} 483 ${y}`,{a:"c"+i,b:"o"+i});node(s,["o"+i,o,null,650,y,330,42,"round","lib"])})}
if(location.search){const t=document.createElement("script");t.src="js/selftest.js";document.body.append(t)}
