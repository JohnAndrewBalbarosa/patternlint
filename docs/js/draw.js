// Drawing helpers: node, path, arrow heads, buttons.
const $=i=>document.getElementById(i),NS="http://www.w3.org/2000/svg";
const el=(t,a,p,x)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(x!=null)e.textContent=x;p&&p.append(e);return e};
function defs(s,id){const d=el("defs",{},s);[["y","#f4d35e"],["b","#58c4dd"],["g","#8296a3"]].forEach(([k,c])=>{const m=el("marker",{id:id+k,viewBox:"0 0 10 10",refX:9,refY:5,markerWidth:7,markerHeight:7,orient:"auto",markerUnits:"userSpaceOnUse"},d);m.setAttribute("markerWidth",13);m.setAttribute("markerHeight",13);el("path",{d:"M0 0L10 5L0 10z",fill:c},m)})}
// node: [id,label,sub,x,y,w,h,shape,kind]
function node(s,n){const [id,t,d,x,y,w,hh,sh,k]=n,g=el("g",{class:"nd k-"+k,"data-id":id},s),a=w/2,b=hh/2;
 if(sh==="hex")el("path",{class:"sh",d:`M${x-a+16} ${y-b}H${x+a-16}L${x+a} ${y}L${x+a-16} ${y+b}H${x-a+16}L${x-a} ${y}Z`},g);
 else if(sh==="oval")el("ellipse",{class:"sh",cx:x,cy:y,rx:a,ry:b},g);
 else el("rect",{class:"sh",x:x-a,y:y-b,width:w,height:hh,rx:sh==="round"?b:7},g);
 el("text",{class:"t",x,y:d?y-3:y+5},g,t);if(d)el("text",{class:"d",x,y:y+15},g,d);return g}
function path(p,q,arc){const [, , ,x1,y1,w1,h1]=p,[, , ,x2,y2,w2,h2]=q;
 if(arc){const a=y1-h1/2,b=y2-h2/2-2,l=Math.min(a,b)-85;return `M${x1} ${a}C${x1} ${l} ${x2} ${l} ${x2} ${b}`}
 if(Math.abs(y2-y1)>(h1+h2)/2+8&&!(Math.abs(x2-x1)>(w1+w2)/2+50&&arc===undefined&&q.h)){const v=y2>y1?1:-1,a=y1+v*h1/2,b=y2-v*(h2/2+2),m=(a+b)/2;return `M${x1} ${a}C${x1} ${m} ${x2} ${m} ${x2} ${b}`}
 const v=x2>x1?1:-1,a=x1+v*w1/2,b=x2-v*(w2/2+2),m=(a+b)/2;return `M${a} ${y1}C${m} ${y1} ${m} ${y2} ${b} ${y2}`}

function press(box,i){[...$(box).children].forEach((b,j)=>b.setAttribute("aria-pressed",i===j))}
function btn(box,t,fn){const b=document.createElement("button");b.textContent=t;b.onclick=fn;$(box).append(b)}
