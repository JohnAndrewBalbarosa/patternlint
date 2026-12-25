// Sections 1 to 4: what it is, both patterns, the mediator.
function showWhat(){const s=fresh("what"),slim=innerWidth<=760;s.setAttribute("viewBox",slim?"0 0 340 330":"0 0 900 220");
 const at=slim?[[170,45],[170,160],[85,285],[255,285]]:[[130,110],[440,110],[760,55],[760,165]],w=slim?[190,190,150,150]:[190,190,220,220];
 const n=[["code","yung code mo","folders at files",64,"rect","data"],["pl","patternlint","binabasa lang",72,"hex","act"],["ok","OK","sumusunod sa pattern",58,"round","lib"],["err","list ng errors","file, line, at fix",58,"round","atom"]].map(([i,t,d,h,sh,k],j)=>[i,t,d,...at[j],w[j],h,sh,k]),M=Object.fromEntries(n.map(x=>[x[0],x]));
 [["code","pl"],["pl","ok"],["pl","err"]].forEach(([a,b])=>{const p=M[a],q=M[b],x1=p[3]+p[5]/2,x2=q[3]-q[5]/2-2,m=(x1+x2)/2;arrow(s,slim?path(p,q):`M${x1} ${p[4]}C${m} ${p[4]} ${m} ${q[4]} ${x2} ${q[4]}`,{a,b})});n.forEach(x=>node(s,x))}
showWhat();matchMedia("(max-width:760px)").addEventListener("change",showWhat);

// Pattern A
const grp=(g,y,c,p,sv,sd)=>({folders:[["c-"+g,g+"/",35,y,330,205,1],["g-"+g,g+"/",875,y,330,205,1]],
 nodes:[[g+"C","main",null,200,y+55,130,44,"round","data"],[g+"C1",c,"core code",118,y+155,136,46,"rect","data"],[g+"C2",p,"core code",282,y+155,136,46,"rect","data"],
 [g+"G","main",null,1040,y+55,130,44,"round","act"],[g+"G1",sv,"core code",958,y+155,136,46,"rect","act"],[g+"G2",sd,"core code",1122,y+155,136,46,"rect","act"]]});
const gc=grp("content",60,"cut_text","pack_text","save_text","send_text"),gf=grp("forms",280,"cut_fields","pack_fields","save_form","send_form");
const A={folders:[["sub_controllers","sub_controllers/",20,20,360,480],["main_controller","main_controller/",410,205,180,95,0,1],["main_gateway","main_gateway/",650,205,180,95,0,1],["sub_gateways","sub_gateways/",860,20,360,480],
 ...gc.folders,...gf.folders,["shared","shared/",20,545,360,90],["layout_lib","layout_lib/",860,545,170,90],["text_lib","text_lib/",1050,545,170,90]],
 nodes:[["start","main.py","dito nagsisimula",500,120,150,50,"round","lib"],["MC","main",null,500,245,130,44,"round","data"],["MG","main",null,740,245,120,44,"round","act"],["out","labas","file, DB, web",1318,275,130,60,"hex","atom"],
 ...gc.nodes,...gf.nodes,["sh","clean_text","pwedeng gamitin ng lahat",200,598,210,46,"rect","lib"],["l1","place_boxes",null,945,598,130,40,"rect","lib"],["l2","wrap_lines",null,1135,598,130,40,"rect","lib"]],
 edges:{start:["start","MC","M500 145C500 165 500 195 500 221"],mc:["MC","contentC","M435 235C350 235 360 115 267 115"],mf:["MC","formsC","M435 255C350 255 360 335 267 335"],
 cc1:["contentC","contentC1"],cc2:["contentC","contentC2"],fc1:["formsC","formsC1"],fc2:["formsC","formsC2"],x:["MC","MG","M565 245C600 245 640 245 678 245"],
 cg1:["contentG","contentG1"],cg2:["contentG","contentG2"],fg1:["formsG","formsG1"],fg2:["formsG","formsG2"],mgc:["MG","contentG","M800 235C880 235 870 115 973 115"],mgf:["MG","formsG","M800 255C880 255 870 335 973 335"],
 co:["contentG2","out","M1190 215C1236 215 1206 268 1251 268"],fo:["formsG2","out","M1190 435C1236 435 1206 284 1251 284"]}};
const AV=[["sub-crosses","cg/sub-crosses","contentC","contentG","M265 106C330 106 330 50 400 50H970C1020 50 1040 62 1040 91",[620,50],["mc","x","mgc"],"Yung sub-controller, siya na mismo ang tumawid papunta sa sub-gateway.","Dalawang main lang dapat ang magkakonekta. Kapag tumatawid din ang subs, kailangan mo nang basahin lahat ng group para malaman ang workflow.","I-return yung data paakyat sa main_controller. Siya ang tatawag sa main_gateway, at yun ang tatawag sa sub-gateway niya."],
["core-to-core","cg/core-to-core","formsC2","formsG1","M350 435C500 435 740 435 888 435",[620,435],["mf","x","mgf","fg1"],"Yung core code sa data side, diretsong tinatawag yung core code sa job side.","May daan na hindi mo makikita sa mains. Kapag may bug, hindi mo alam kung saan dumaan yung data.","I-return yung result paakyat hanggang main_controller. Doon lang ang tawid papunta sa main_gateway."],
["skip-level","cg/skip-level","MC","contentC2","M435 245C400 245 390 215 352 215",[500,335],["mc","cc2"],"Nilaktawan ng main_controller yung main ng content.","Kung pwedeng lumaktaw, hindi mo na mababasa yung workflow mula sa taas.","Tawagin yung main ng content. Siya ang bahala sa core code niya."],
["cross-group","cg/cross-group","contentC","formsC","M200 137C200 190 200 250 200 311",[200,272],["mc","mf"],"Tinawag ng content yung forms.","Yung bug ng isang group, pwede nang manggaling sa ibang group.","Hayaan yung main_controller na tumawag sa dalawa. Kung pareho silang may kailangan, ilagay sa shared/."],
["upward-import","cg/upward-import","contentC2","MC","M350 215C390 215 400 245 433 245",[500,335],["cc2","mc"],"Yung nasa baba, tumawag pataas sa main_controller.","Paikot na yung daan. Hindi mo na alam kung sino ang nauna.","I-return lang yung result. Return value ang drill up, hindi call."],
["library-cross","cg/library-cross","l1","l2","M1010 598C1030 598 1050 598 1068 598",[1040,658],[],"Nagtawagan yung dalawang library.","Nagkakaroon ng tagong workflow sa pagitan ng libraries.","Controller ang magpapasa ng result mula sa isa papunta sa isa. O ilagay sa shared/ yung common na part."],
["controller-acts","cg/controller-acts","formsC2","out","M282 458V508Q282 522 296 522H1304Q1318 522 1318 508V307",[620,522],["mf","x","mgf","fg2","fo"],"Yung nasa controller side, siya na mismo ang nag-save sa file.","Ang controller, kumukuha, naghihimay at nagpa-pack lang ng data. Hindi siya kumikilos sa labas.","I-return yung data sa main_controller. Ipapasa niya sa main_gateway, at sub-gateway ang magse-save."]];
function showA(i){press("aBtns",i);const v=AV[i-2];
 const o=i===0?{}:i===1?{turn:true}:{fade:true,color:Object.fromEntries(v[6].map(k=>[k,"v"]))};
 const src=i===1?{...A,edges:Object.fromEntries(Object.entries(A.edges).filter(([k])=>k!=="start"))}:A,{s,N}=board("a",src,o);
 label(s,300,41,"DATA SIDE","side",INK.y);label(s,1140,41,"JOB SIDE","side",INK.b);
 if(v){arrow(s,v[4],{c:"r",a:v[2],b:v[3],w:3.5});N[v[2]].classList.add("bad");N[v[3]].classList.add("bad");pill(s,...v[5],v[0]);say("aSay",v[7],v[8],v[9]);center(s)}
 else $("aSay").innerHTML=i===0?"<div><b>Drill down</b><p>Tinatawag ng bawat main ang sarili niyang subs, isang level lang pababa bawat call.</p></div><div><b>Tawid</b><p>Isa lang: main_controller papunta sa main_gateway. Hindi magkakilala ang subs ng dalawang side.</p></div><div><b>Labasan</b><p>Sub-gateways lang ang humahawak sa file, DB at web. Sa main_gateway sila lahat naiipon.</p></div>"
  :"<div><b>Drill up</b><p>Green ang mga result na paakyat: sub papunta sa sarili niyang main. Return value lang sila, walang bagong call.</p></div><div><b>Bakit mahalaga</b><p>Walang import na pataas, kaya walang paikot na dependency.</p></div><div><b>Basahin sa code</b><p><code>return result</code> lang yan. Hindi kilala ng nasa baba kung sino ang tumawag.</p></div>"}
["Tamang flow: drill down","Drill up: results",...AV.map(v=>v[0])].forEach((t,i)=>btn("aBtns",t,()=>showA(i)));showA(0);

// Pattern B
const B={folders:[["machine","main.rs + machine/gate.rs : DFA, pwede ang loop",20,20,1200,255],["drafting","pipelines/drafting/ : DAG, bawal ang loop",20,335,850,290],["sending","pipelines/sending/",915,535,305,90]],
 nodes:[["Receiving","Receiving",null,130,150,150,50,"round","data"],["Drafting","Drafting","nakabukas sa baba",390,150,170,54,"round","data"],["Sending","Sending",null,670,150,150,50,"round","data"],["Done","Done",null,1110,150,110,46,"rect","lib"],
 ["pre","pre","papasok ang data",115,475,140,54,"round","lib"],["read","read_style",null,325,410,140,46,"rect","data"],["pick","pick_tone",null,325,550,140,46,"rect","data"],["build","build_draft",null,545,475,140,46,"rect","data"],["post","post","dito lang palabas",765,475,150,54,"round","atom"],["out","labas","Discord, DB",1110,475,140,60,"hex","atom"],["sf","flow",null,1000,588,110,40,"rect","data"],["sp","post",null,1145,588,110,40,"round","atom"]],
 edges:{r:["Receiving","Drafting","M205 150C240 150 260 150 303 150"],d:["Drafting","Sending","M475 150C510 150 550 150 593 150"],s:["Sending","Done","M745 150C850 150 950 150 1053 150"],back:["Sending","Drafting","M660 125C650 55 410 55 395 121"],
 p1:["pre","read","M185 465C220 465 215 410 253 410"],p2:["pre","pick","M185 485C220 485 215 550 253 550"],p3:["read","build","M395 410C440 410 430 465 473 465"],p4:["pick","build","M395 550C440 550 430 485 473 485"],p5:["build","post","M615 475C640 475 660 475 688 475"],o:["post","out","M840 475C900 475 970 475 1038 475"],sx:["sf","sp","M1055 588C1065 588 1075 588 1088 588"]}};
const BV=[["effect-outside-post","dag/effect-outside-post","read","out","M325 387V382Q325 368 339 368H1096Q1110 368 1110 382V443",[700,368],["p3","p5","o"],"Yung node na <code>read_style</code>, siya na mismo ang nag-save o nag-send.","Kapag nag-retry ka, pwedeng ma-send ulit. Dapat ligtas ulitin ang pre at nodes.","I-return yung data. Si post ang magse-send, magse-save at magla-log."],
["flow-cycle","dag/flow-cycle","build","pick","M545 498C545 560 470 562 397 562",[590,560],["back"],"Bumalik yung <code>build_draft</code> sa <code>pick_tone</code>. May loop na sa loob ng state.","DAG lang ang pwede sa loob. Kung may loop, hindi mo na alam kung kailan matatapos.","Mag-return ng Outcome, tulad ng Retry. Yung gate ang magbabalik ng job sa state."],
["node-calls-node","dag/node-calls-node","read","pick","M325 433C325 460 325 490 325 525",[325,480],["p1","p2"],"Yung <code>read_style</code>, tinawag yung kapwa node niya.","Hindi na makikita sa flow file yung totoong order.","Flow file ang tatawag sa dalawa at magpapasa ng result."],
["wrong-import","dag/wrong-import","build","sf","M545 498V574Q545 588 559 588H943",[745,588],["d"],"Yung pipeline ng drafting, tumawag sa pipeline ng sending.","Machine lang ang pumipili ng next. Kung may tawag dito, may tagong transition.","Tapusin yung drafting at mag-return ng Outcome. Kung shared code ang kailangan, ilagay sa shared/."],
["transition-outside-gate","dag/transition-outside-gate","build","Sending","M545 452C545 330 670 300 670 178",[640,300],["p5","d"],"Yung node, siya na ang pumili ng next state.","Dapat isang file lang ang babasahin para makita lahat ng transition.","Mag-return ng Outcome. Yung <code>machine/gate</code> ang pipili ng next state."],
["state-dead-end","dag/state-dead-end","Polling","Polling","M960 222C1040 195 1040 255 962 240",[1100,232],["s"],"Nakakapasok sa Polling, pero sa sarili lang siya bumabalik. Hindi na aabot sa Done.","Tatakbo yung program nang walang katapusan.","Magdagdag ng daan palabas, tulad ng retry limit na nauuwi sa Done."]];
function showB(i){press("bBtns",i);const v=BV[i-1],dead=v&&v[2]==="Polling",src=dead?{...B,nodes:[...B.nodes,["Polling","Polling",null,885,230,150,46,"round","data"]],edges:{...B.edges,x:["Sending","Polling","M700 175C710 230 750 230 808 230"]}}:B;
 const {s,N}=board("b",src,v?{fade:true,color:{...Object.fromEntries(v[6].map(k=>[k,"v"])),...(dead?{x:"r"}:{})}}:{});
 const cone=el("path",{d:"M305 172L20 335H870L475 172Z",fill:INK.y,"fill-opacity":.06});s.insertBefore(cone,s.querySelector(".fo").nextSibling);
 label(s,254,140,"Asked");label(s,534,140,"Ready");label(s,900,140,"Sent");label(s,528,66,"Retry");
 if(v){arrow(s,v[4],{c:"r",a:v[2],b:v[3],w:3.5});N[v[2]].classList.add("bad");N[v[3]].classList.add("bad");pill(s,...v[5],v[0]);say("bSay",v[7],v[8],v[9]);center(s)}
 else $("bSay").innerHTML="<div><b>Sa labas: machine</b><p>Nasa <code>machine/pipelines</code> kung aling pipeline ang para sa bawat state, at pareho ang pangalan nila. Hindi kilala ng main ang mga pipeline. Sa main lang pwede ang loop, tulad ng Retry.</p></div><div><b>Sa loob: DAG</b><p>pre, tapos nodes, tapos post. Laging pa-kanan, walang balikan.</p></div><div><b>Isang labasan</b><p>Si post lang ang pwedeng mag-send, mag-save o mag-log.</p></div>"}
["Tamang flow",...BV.map(v=>v[0])].forEach((t,i)=>btn("bBtns",t,()=>showB(i)));showB(0);

// Mediator
const REASON="// direct: fit_text <-> resize_image: shrink until the text fits";
function showM(i){press("mBtns",i);const bad=i===1,s=fresh("m");
 label(s,215,34,"Dati: kilala nila ang isa't isa","side",INK.r);if(!bad)label(s,860,34,"Ngayon: mediator lang ang may kilala","side",INK.v);
 [["f1","fit_text.rs","kasya ba?",110,190,150,60,"rect","data"],["r1","resize_image.rs","paliitin",335,190,160,60,"rect","data"]].forEach(n=>node(s,n).classList.add("bad"));
 arrow(s,"M150 160C165 100 285 100 305 158",{c:"r",a:"f1",b:"r1"});arrow(s,"M305 220C285 280 165 280 150 222",{c:"r",a:"r1",b:"f1"});pill(s,222,300,"common/import-cycle");
 folder(s,["mediators","mediators/",660,55,400,85]);folder(s,["nodes","shared/nodes/",580,215,560,95]);
 const med=node(s,["med","page_fit_mediator.threaded.rs",null,860,106,290,42,"round","act"]);if(bad)med.classList.add("bad");else med.classList.add("ok");
 arrow(s,"M800 127C800 180 760 190 760 236",{c:"b",a:"med",b:"f2"});arrow(s,"M920 127C920 180 1000 190 1000 236",{c:"b",a:"med",b:"r2"});
 label(s,720,180,"1. kasya ba?");label(s,1030,180,"2. paliitin mo");
 node(s,["f2","fit_text.rs",null,760,264,160,50,"rect","data"]);node(s,["r2","resize_image.rs",null,1000,264,160,50,"rect","data"]);
 if(bad)pill(s,860,34,"dag/mediator-no-reason");
 $("mCode").textContent=(bad?"":REASON+"\n")+`pub fn page_fit_mediator(mut page: Page) -> Page {\n    while !fit_text(&page) {          // 1. does it fit?\n        page = resize_image(page);    // 2. no, make it smaller\n    }\n    page\n}\n\npub fn fit_all(pages: Vec<Page>) -> Vec<Page> {\n    pages.into_par_iter().map(page_fit_mediator).collect()\n}`;
 $("mSay").innerHTML=bad?'<p><b class="bad-t">Error: dag/mediator-no-reason.</b> Exception ang direct na connection, kaya dapat nasa taas ng file (first 10 lines) kung bakit kailangan. Format: <code>direct: a &lt;-&gt; b: reason</code>.</p>':'<p><b class="ok-t">OK.</b> May comment sa taas na nagsasabi kung bakit kailangan. Hindi magkakilala yung dalawa, at hindi rin nila kilala yung mediator.</p>'}
["May comment kung bakit","Walang comment"].forEach((t,i)=>btn("mBtns",t,()=>showM(i)));showM(0);
{const s=fresh("lanes");[0,1,2].forEach(i=>{const x=20+i*405;folder(s,["t"+i,`thread ${i+1} : page ${i+1}`,x,20,390,190]);const n=[["m"+i,"mediator",null,x+195,75,130,42,"round","act"],["f"+i,"fit_text","sariling data",x+95,170,140,50,"rect","data"],["r"+i,"resize_image","sariling data",x+295,170,140,50,"rect","data"]];
 arrow(s,path(n[0],n[1]),{c:"b",a:"m"+i,b:"f"+i});arrow(s,path(n[0],n[2]),{c:"b",a:"m"+i,b:"r"+i});n.forEach(k=>node(s,k))})}
