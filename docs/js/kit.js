// Shared by every drawing: colours, folders, arrows, pills.
const INK={y:"#f4d35e",b:"#58c4dd",g:"#8296a3",r:"#ff7b72",v:"#83c167"};
document.querySelectorAll(".canvas").forEach(c=>{if(c.firstElementChild.id==="what")return;const p=document.createElement("p");p.className="hint";p.textContent="I-swipe pa-kanan yung drawing para makita lahat.";c.after(p)});
// On a small screen, move the drawing so the red part is in view.
const center=s=>{const p=s.querySelector(".pill"),c=s.parentNode;if(p&&c.scrollWidth>c.clientWidth){const r=p.getBoundingClientRect(),b=c.getBoundingClientRect();c.scrollLeft+=r.left+r.width/2-b.left-b.width/2}};
const NAMES={error:["error","bad-t"],warning:["warning","warn-t"],hint:["hint","hint-t"]};
function fresh(id){const s=$(id);s.replaceChildren();defs(s,id);
 for(const k of ["r","v"]){const m=el("marker",{id:id+k,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:13,markerHeight:13,orient:"auto",markerUnits:"userSpaceOnUse"},s.firstChild);el("path",{d:"M0 0L10 5L0 10z",fill:INK[k]},m)}
 return s}
// folder: [id,label,x,y,w,h,inner,low]; low puts the label at the bottom
function folder(s,[id,t,x,y,w,h,inner,low]){const g=el("g",{class:"fo"+(inner?" in":""),"data-id":id},s);el("rect",{x,y,width:w,height:h,rx:12},g);el("text",{x:x+13,y:low?y+h-10:y+21},g,t);return g}
function arrow(s,d,{c="g",dash,a="",b="",w}={}){return el("path",{class:"e"+(dash?" dash":""),d,"data-a":a,"data-b":b,"marker-end":`url(#${s.id}${c})`,style:`stroke:${INK[c]};stroke-width:${w||(c==="g"?1.8:3)}`},s)}
function pill(s,x,y,t){const w=t.length*8+20,g=el("g",{class:"pill"},s);el("rect",{x:x-w/2,y:y-13,width:w,height:26,rx:13},g);el("text",{x,y:y+5},g,t);return g}
const label=(s,x,y,t,cls="el",fill)=>el("text",{class:cls,x,y,...(fill?{style:"fill:"+fill}:{})},s,t);
// "M a C b c d" the other way around
const turned=d=>{const n=d.match(/-?[\d.]+/g).map(Number),p=[];for(let i=0;i<n.length;i+=2)p.unshift(n[i]+" "+n[i+1]);return `M${p[0]}C${p.slice(1).join(" ")}`};
const tapOn=(g,f,l)=>{g.setAttribute("tabindex",0);g.setAttribute("role","button");g.setAttribute("aria-label",l);g.onclick=f;g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();f()}}};
const esc=t=>t.replace(/[&<>]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
// one folder + file board: folders, nodes, arrows by name
function board(id,{folders=[],nodes,edges={}},{color={},fade,hits=[],turn}={}){const s=fresh(id),F={},N={};
 folders.forEach(f=>F[f[0]]=folder(s,f));const M=Object.fromEntries(nodes.map(n=>[n[0],n]));
 for(const k in edges){const [a,b,d0]=edges[k],d=d0||path(M[a],M[b]),e=arrow(s,turn?turned(d):d,{c:color[k]||(turn?"v":"g"),dash:turn,a:turn?b:a,b:turn?a:b});if(fade&&!color[k])e.classList.add("fade")}
 nodes.forEach(n=>N[n[0]]=node(s,n));hits.forEach(h=>(N[h]||F[h]).classList.add("hit"));return{s,F,N,M}}
const chips=ids=>`<div class="chips">${ids.map(i=>`<a href="#rule-${i.replace("/","-")}" data-rule="${i}">${i}</a>`).join("")}</div>`;
function say(id,bawal,why,fix){$(id).innerHTML=`<div><b>Ano yung mali</b><p>${bawal}</p></div><div><b>Bakit bawal</b><p>${why}</p></div><div><b>Fix</b><p>${fix}</p></div>`}
