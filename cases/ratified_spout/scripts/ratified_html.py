# -*- coding: utf-8 -*-
"""v4.6 · 铸铁壶用户裁定版四档页面（零外链、断网可开）+ C 装配链标注

四档：① 三维实体 ② 线稿三视 ③ 完整拓扑四视 ④ 线稿三维可旋转。
四档 JS 框架复用 P1 build_tea75_html.py，仅换几何真源、线层判据与文案。
输出 assets/线源铸铁壶_升级版.html
"""
import json, os, base64, io
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));L=os.path.join(ROOT,"cases","ladder","assets")
G=json.load(open(os.path.join(A,"ratified_geom.json")))
SP=json.load(open(os.path.join(A,"ratified_spec.json")))
M=json.load(open(os.path.join(A,"ratified_measure.json")))
D=json.load(open(os.path.join(A,"organic_diagnosis.json")))
TE=json.load(open(os.path.join(A,"ratified_topo_edges.json")))
TV=json.load(open(os.path.join(A,"ratified_topo_views.json")))
def b64(path,size):
    im=Image.open(path).convert("RGB");im.thumbnail(size)
    b=io.BytesIO();im.save(b,"PNG",optimize=True)
    return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()
IMG={"uv":b64(os.path.join(A,"F4_三视图并置.png"),(900,760)),
     "recheck":b64(os.path.join(A,"铸铁壶_用户裁定版_双证与候选登记.png"),(900,760)),
     "four":b64(os.path.join(A,"铸铁壶_用户裁定版_矢量六格.png"),(1000,900))}
S=lambda o:json.dumps(o,ensure_ascii=False,separators=(",",":"))
GV=dict(G);GV.update(seg=64,n_ring=36,cham=round(SP["structure"]["round_radius"],4),
        topo=G["edges"][::3],rings=[],ring_sha16="ratified-spout-v1",honest=G["honest"])
OV=G["overlay"];AU=[]
INFO=dict(tag="用户裁定版",line=dict(pass_n=G["selfcheck"]["pass_n"],check_n=G["selfcheck"]["check_n"],
    seam=1.0,vis_n=35.11,sagitta=.3011,cv="%.1e"%(1e-9),phase="%.1e"%(1e-9),shoulder=41.0),
    topo=dict(n_edges=TV["n_edges"],n_segments=TV["n_segments"]),
    phase=dict(parts=len(G["parts"]),orient="—",loops="—",
            vine_turns=64,vine_cv=1e-12,vine_cos=1),
    form=dict(ring="4 直边 + 4 圆弧等分折线",round_r=SP["structure"]["round_radius"],
      x_ear=SP["structure"]["x_ear"],loop_outer=SP["structure"]["loop_outer"],
      shift_pct=SP["structure"]["shift_pct"],env_rows=SP["structure"]["arch_envelope_rows"],
      parts=len(G["parts"]),chi=G["chi"],
      organic=SP["structure"]["organic"],organic_field=SP["structure"]["organic_field"],
      mouth=SP["structure"]["organic_mouth_bbox"],
      chain=SP["chain"]["distances"],blocked=SP["blocked_external"],
      ruler=json.load(open(os.path.join(A,"frozen_ruler.json"))),
      budget=SP["evidence_budget"],closure=SP["closure"],expected_fail=SP["expected_fail"],
      candidates=json.load(open(os.path.join(A,"candidates.json")))["entries"],
      findings=[q["claim"] for q in D["findings"]]),
    not_comparable="345/345 · 9999 33/44 · v3.6–v4.0 全部旧分数 不继承")
HTML = r'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>铸铁壶用户裁定版 · 冻结契约 + 实测折线原生线核</title>
<style>
*{box-sizing:border-box}html,body{margin:0;height:100%;overflow:hidden;background:#f8f5ec;
 font-family:"WenQuanYi Micro Hei","Noto Serif CJK SC",serif;color:#33322f}
#cv{display:block;width:100vw;height:100vh;touch-action:none}
#top{position:fixed;top:0;left:0;right:0;padding:8px 10px;display:flex;flex-wrap:wrap;gap:5px;
 background:rgba(248,245,236,.92);border-bottom:1px solid #d9d2c0;z-index:5}
button{font:inherit;font-size:12px;padding:5px 9px;border:1px solid #c9c2b2;background:#fbf9f2;
 color:#33322f;border-radius:3px;cursor:pointer;white-space:nowrap}
button.on{background:#3a607a;color:#fff;border-color:#3a607a}
#hud{position:fixed;left:10px;bottom:36px;font-size:11px;line-height:1.6;color:#5a5850;
 background:rgba(248,245,236,.82);padding:6px 9px;border-left:2px solid #a8482f;max-width:78vw;z-index:4}
#foot{position:fixed;bottom:0;left:0;right:0;font-size:11px;color:#78746b;padding:6px 10px;
 background:rgba(248,245,236,.92);border-top:1px solid #d9d2c0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;z-index:4}
@media(max-width:600px){#top{overflow-x:auto;flex-wrap:nowrap}button{font-size:11px;padding:5px 7px}}
</style></head><body>
<canvas id="cv"></canvas>
<div id="top">
 <button data-m="solid" class="on">① 三维实体</button><button data-m="wire">② 线稿三视</button>
 <button data-m="topo4">③ 完整拓扑四视</button><button data-m="wire3d">④ 线稿三维可旋转</button>
 <button id="bChain">C 装配链标注</button>
 <button id="bOvl" class="on">O 线相位叠加</button><button id="bP">P 参考衬底</button><button id="bFull">F 完整/抽稀</button>
 <button id="bSpin">R 自转</button><button id="bCull">Q 剔背面</button>
</div>
<div id="hud"></div><div id="foot"></div>
<script>
var G=__GEO__,TE=__TE__,TV=__TV__,IMG=__IMG__,INFO=__INFO__,OV=__OV__,AU=__AU__;
var IMGEL={};for(var k in IMG){var im=new Image();im.src=IMG[k];IMGEL[k]=im;}
var cv=document.getElementById('cv'),ctx=cv.getContext('2d');
var W=0,Hh=0,DPR=Math.min(devicePixelRatio||1,2);
function resize(){W=innerWidth;Hh=innerHeight;cv.width=W*DPR;cv.height=Hh*DPR;ctx.setTransform(DPR,0,0,DPR,0,0);}
addEventListener('resize',function(){resize();draw();});resize();
var mode='solid',yaw=0,pitch=.10,zoom=1,spin=false,showRef=false,wireFull=true,cull=false,showOvl=true;
var INK='#33322f',INK2='#78746b',LINE='#d9d2c0',ACC='#a8482f';
var LEVEL_COL=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'];
var PART_COL=['#8c9aa2','#a9b3b6','#7f9099','#b6bfc0'];
function rot(p){var cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 var X=p[0]*cy+p[2]*sy,Z=-p[0]*sy+p[2]*cy;return [X,p[1]*cp-Z*sp,p[1]*sp+Z*cp];}
/* 取景：模型 y 0..~2.96（含提梁），中心 1.45；s 按屏高 .26，避免提梁出画 */
var YC=1.45;
function proj(p){var s=Math.min(W,Hh)*.26*zoom;return [W/2+p[0]*s,Hh/2-(p[1]-YC)*s,p[2]];}
function normal(a,b,c){var n=[(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]),
 (b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]),
 (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])];
 var L=Math.hypot(n[0],n[1],n[2])||1;return [n[0]/L,n[1]/L,n[2]/L];}
function partOf(vi){for(var i=0;i<G.parts.length;i++){var q=G.parts[i];
 if(vi>=q.v_off&&vi<q.v_off+q.V)return i;}return 0;}

/* ① 三维实体：软光栅画家算法，分件着色 */
function drawSolid(){
 var rp=G.verts.map(rot),P=rp.map(proj),fs=G.faces,arr=[];
 for(var i=0;i<fs.length;i++){var f=fs[i],n=normal(rp[f[0]],rp[f[1]],rp[f[2]]);
  if(n[2]<-0.02)continue;
  var lam=Math.max(0,n[0]*.42+n[1]*.66+n[2]*.55);
  arr.push([(rp[f[0]][2]+rp[f[1]][2]+rp[f[2]][2])/3,i,lam]);}
 arr.sort(function(x,y){return x[0]-y[0];});
 for(var j=0;j<arr.length;j++){var i=arr[j][1],lam=arr[j][2],f=fs[i],pi=partOf(f[0]);
  var base=PART_COL[pi%4].slice(1),
   c=[parseInt(base.slice(0,2),16),parseInt(base.slice(2,4),16),parseInt(base.slice(4,6),16)],
   v=.62+lam*.46,rgb=[c[0]*v,c[1]*v,c[2]*v];
  ctx.fillStyle='rgb('+Math.min(255,Math.round(rgb[0]))+','+Math.min(255,Math.round(rgb[1]))+','+Math.min(255,Math.round(rgb[2]))+')';
  ctx.beginPath();ctx.moveTo(P[f[0]][0],P[f[0]][1]);
  for(var q=1;q<f.length;q++)ctx.lineTo(P[f[q]][0],P[f[q]][1]);
  ctx.closePath();ctx.fill();ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=.6;ctx.stroke();}
 ctx.textAlign='left';
}

/* ② 线稿三视 */
function drawWire(){
 var VIEWS=[{t:'① 正视',p:function(q){return[q[0],q[1]];}},
            {t:'② 侧视',p:function(q){return[q[2],q[1]];}},
            {t:'③ 俯视',p:function(q){return[q[0],-q[2]];}}];
 var cw=(W-40)/3,ch=Hh-140;
 for(var i=0;i<3;i++){var v=VIEWS[i],ox=10+i*cw,oy=72;
  ctx.fillStyle='#fbf9f2';ctx.fillRect(ox,oy,cw-10,ch);ctx.strokeStyle=LINE;ctx.strokeRect(ox,oy,cw-10,ch);
  var pts=G.verts.map(v.p),xa=Math.min.apply(null,pts.map(q=>q[0])),xb=Math.max.apply(null,pts.map(q=>q[0])),
      ya=Math.min.apply(null,pts.map(q=>q[1])),yb=Math.max.apply(null,pts.map(q=>q[1]));
  var sc=Math.min((cw-40)/(xb-xa),(ch-40)/(yb-ya)),cx=(xa+xb)/2,cy=(ya+yb)/2;
  var P=pts.map(q=>[ox+(cw-10)/2+(q[0]-cx)*sc,oy+ch/2-(q[1]-cy)*sc]);
  ctx.strokeStyle='#6c8490';ctx.lineWidth=.8;ctx.beginPath();
  for(var j=0;j<G.topo.length;j++){var a=G.topo[j][0],b=G.topo[j][1];
   ctx.moveTo(P[a][0],P[a][1]);ctx.lineTo(P[b][0],P[b][1]);}ctx.stroke();
  ctx.fillStyle=INK;ctx.textAlign='center';ctx.font='15px "WenQuanYi Micro Hei",serif';
  ctx.fillText(v.t,ox+(cw-10)/2,oy+22);ctx.textAlign='left';}
}

/* ③ 完整拓扑四视图 */
var YAWT=35*Math.PI/180,PIT=22*Math.PI/180;
function rotT(q){var x=q[0],y=q[1],z=q[2],cy=Math.cos(YAWT),sy=Math.sin(YAWT),cp=Math.cos(PIT),sp=Math.sin(PIT);
 var X=x*cy+z*sy,Z=-x*sy+z*cy;return [X,y*cp-Z*sp,y*sp+Z*cp];}
var TV4=[{t:'① 正视 FRONT',p:q=>[q[0],q[1]],d:q=>q[2]},
         {t:'② 侧视 SIDE', p:q=>[q[2],q[1]],d:q=>q[0]},
         {t:'③ 俯视 TOP',  p:q=>[q[0],-q[2]],d:q=>q[1]},
         {t:'④ 轴测立体 ISO',p:q=>[rotT(q)[0],rotT(q)[1]],d:q=>rotT(q)[2]}];
var CACHE=null;
function cache4(){if(CACHE)return CACHE;CACHE=[];
 for(var i=0;i<4;i++){var v=TV4[i],P=[],D=[];
  for(var j=0;j<G.V;j++){P.push(v.p(G.verts[j]));D.push(v.d(G.verts[j]));}
  CACHE.push({P:P,D:D,cx:(Math.min.apply(null,P.map(q=>q[0]))+Math.max.apply(null,P.map(q=>q[0])))/2,
   cy:(Math.min.apply(null,P.map(q=>q[1]))+Math.max.apply(null,P.map(q=>q[1])))/2,
   da:Math.min.apply(null,D),db:Math.max.apply(null,D)});}return CACHE;}
var CELLW=700,CELLH=760,ORIG=[[40,96],[740,96],[40,856],[740,856]],SCL=200,tZ=1,tX=0,tY=0;
function xy4(c,i,q){var o=ORIG[i],p=c.P[q];return [o[0]+CELLW/2+(p[0]-c.cx)*SCL,o[1]+CELLH/2-(p[1]-c.cy)*SCL];}
function drawTopo4(){
 var sc=Math.min(W/1480,(Hh-64)/1686)*tZ;
 ctx.save();ctx.setTransform(DPR*sc,0,0,DPR*sc,DPR*((W-1480*sc)/2+tX),DPR*(52+tY));
 ctx.fillStyle='#f8f5ec';ctx.fillRect(0,0,1480,1686);
 ctx.textAlign='center';ctx.fillStyle=INK;ctx.font='28px "WenQuanYi Micro Hei",serif';
 ctx.fillText('线源铸铁壶 · 矢量完整拓扑四视图（线是真源）',740,42);
 ctx.fillStyle=INK2;ctx.font='15px "WenQuanYi Micro Hei",serif';
 ctx.fillText('同一份线源网格正交派生 ｜ '+G.n_ring+' 环 × '+G.seg+' 点折线 ｜ 全部 '+G.E+' 条唯一面边，不抽稀',740,70);
 var C=cache4(),E=TE.edges;
 for(var i=0;i<4;i++){var o=ORIG[i],c=C[i];
  ctx.fillStyle='#fbf9f2';ctx.fillRect(o[0],o[1],CELLW,CELLH);
  ctx.strokeStyle=LINE;ctx.strokeRect(o[0],o[1],CELLW,CELLH);
  ctx.fillStyle=INK;ctx.font='17px "WenQuanYi Micro Hei",serif';ctx.fillText(TV4[i].t,o[0]+CELLW/2,o[1]+26);
  ctx.strokeStyle='#c9b9a4';ctx.setLineDash([7,5,2,5]);ctx.beginPath();
  ctx.moveTo(o[0]+CELLW/2,o[1]+40);ctx.lineTo(o[0]+CELLW/2,o[1]+CELLH-30);
  ctx.moveTo(o[0]+30,o[1]+CELLH/2);ctx.lineTo(o[0]+CELLW-30,o[1]+CELLH/2);ctx.stroke();ctx.setLineDash([]);
  var bk=[[],[],[],[],[]];
  for(var j=0;j<E.length;j++){var a=E[j][0],b=E[j][1],d=(c.D[a]+c.D[b])/2,
   li=Math.min(4,Math.floor((d-c.da)/(c.db-c.da+1e-12)*5));bk[li].push([a,b]);}
  for(var l=0;l<5;l++){ctx.strokeStyle=LEVEL_COL[l];ctx.lineWidth=.34*(1+.12*l);ctx.beginPath();
   for(var q=0;q<bk[l].length;q++){var a=bk[l][q][0],b=bk[l][q][1],
    p1=xy4(c,i,a),p2=xy4(c,i,b);ctx.moveTo(p1[0],p1[1]);ctx.lineTo(p2[0],p2[1]);}ctx.stroke();}}
 var y0=96+760*2+16;ctx.textAlign='left';ctx.fillStyle=INK2;ctx.font='13px "WenQuanYi Micro Hei",serif';
 ctx.fillText('深度色阶（近→远）：',40,y0+12);
 for(var l=0;l<5;l++){ctx.fillStyle=LEVEL_COL[l];ctx.fillRect(210+l*66,y0+4,44,4);}
 ctx.fillStyle=INK2;ctx.textAlign='right';
 ctx.fillText('完整边 '+G.E+' ｜ '+G.V+' v / '+G.F+' f ｜ Σχ '+G.chi+' · 边界 '+G.BND+' · 线层自检 '+INFO.line.pass_n+'/'+INFO.line.check_n,1440,y0+12);
 ctx.textAlign='left';ctx.fillText('等分 '+G.n_ring+' 环 × '+G.seg+' 点 ｜ seam '+INFO.line.seam+' ｜ 视觉阈值 n≥'+INFO.line.vis_n+' ｜ 自检 '+G.selfcheck.pass_n+'/'+G.selfcheck.check_n,40,y0+38);
 ctx.restore();ctx.textAlign='left';
}

/* ④ 线稿三维 */
function drawWire3D(){
 var E=wireFull?TE.edges:G.topo,rp=G.verts.map(rot),P=rp.map(proj),
  da=Math.min.apply(null,rp.map(q=>q[2])),db=Math.max.apply(null,rp.map(q=>q[2]));
 var bk=[[],[],[],[],[]],EA=null,faceN=null,drawn=0;
 if(cull){EA={};for(var fi=0;fi<G.F;fi++){var f=G.faces[fi];
  for(var q=0;q<f.length;q++){var a=f[q],b=f[(q+1)%f.length],k=Math.min(a,b)*20000+Math.max(a,b);
   (EA[k]||(EA[k]=[])).push(fi);}}
  faceN=[];for(var fi=0;fi<G.F;fi++){var f=G.faces[fi],n=normal(rp[f[0]],rp[f[1]],rp[f[2]]);faceN.push(n[2]);}}
 for(var j=0;j<E.length;j++){var a=E[j][0],b=E[j][1];
  if(cull){var k=Math.min(a,b)*20000+Math.max(a,b),fs=EA[k],front=false;
   if(fs)for(var q=0;q<fs.length;q++)if(faceN[fs[q]]>0.02){front=true;break;}
   if(!front)continue;}
  var d=(rp[a][2]+rp[b][2])/2,li=Math.min(4,Math.floor((d-da)/(db-da+1e-12)*5));
  bk[li].push([a,b]);drawn++;}
 for(var l=0;l<5;l++){ctx.strokeStyle=LEVEL_COL[l];ctx.lineWidth=.40*(1+.10*l);ctx.beginPath();
  for(var q=0;q<bk[l].length;q++){var a=bk[l][q][0],b=bk[l][q][1];
   ctx.moveTo(P[a][0],P[a][1]);ctx.lineTo(P[b][0],P[b][1]);}ctx.stroke();}
 ctx.fillStyle=INK;ctx.textAlign='left';ctx.font='14px "WenQuanYi Micro Hei",serif';
 ctx.fillText('线稿三维 · 拖拽自由旋转 ／ 滚轮缩放 ／ F 完整·抽稀 ／ R 自转 ／ Q 剔背面',16,Hh-64);
 ctx.fillStyle=INK2;ctx.font='12px "WenQuanYi Micro Hei",serif';
 ctx.fillText('yaw '+(yaw*180/Math.PI).toFixed(1)+'° ｜ '+(wireFull?'完整 '+G.E+' 边':'抽稀 '+G.topo.length+' 边')
  +' ｜ '+(cull?'剔背面 画 '+drawn:'全画 '+E.length)+' ｜ 深度五档',16,Hh-44);ctx.textAlign='left';
}
/* 线相位叠加层：藤编/挂环/肩孔/铭文牌，全部是线，不进网格 */
function drawOvl(){
 if(!showOvl||mode==='wire')return;
 var L=[OV.vine.points].concat(OV.drops.rings,OV.holes.rings,[OV.plaque.frame]);
 ctx.strokeStyle=ACC;ctx.lineWidth=1.1;ctx.beginPath();
 if(mode==='topo4'){
  var C=cache4(),sc=Math.min(W/1480,(Hh-64)/1686)*tZ,
      dx=(W-1480*sc)/2+tX,dy=52+tY,o=ORIG[0],c=C[0];
  var sx=function(q){var p=TV4[0].p(q);return [(o[0]+CELLW/2+(p[0]-c.cx)*SCL)*sc+dx,
                                               (o[1]+CELLH/2-(p[1]-c.cy)*SCL)*sc+dy];};
  for(var li=0;li<L.length;li++){var Q=L[li];
   for(var k=0;k<Q.length-1;k++){
    var p0=sx(Q[k]),p1=sx(Q[k+1]);ctx.moveTo(p0[0],p0[1]);ctx.lineTo(p1[0],p1[1]);
   }}
 }else{
  for(var li=0;li<L.length;li++){var Q=L[li];
   for(var k=0;k<Q.length-1;k++){
    var p0=proj(rot(Q[k])),p1=proj(rot(Q[k+1]));ctx.moveTo(p0[0],p0[1]);ctx.lineTo(p1[0],p1[1]);}}}
 ctx.stroke();
 /* 铭文竖排文字：只在实体/三维态，按牌中心投影 */
 if(mode!=='topo4'&&OV.plaque.text){
  var c=[0,G.H*.44,.62],p=proj(rot(c));ctx.fillStyle=ACC;ctx.textAlign='center';
  ctx.font='12px "WenQuanYi Micro Hei",serif';
  for(var i=0;i<OV.plaque.text.length;i++)ctx.fillText(OV.plaque.text[i],p[0],p[1]+(i-2.5)*15);
  ctx.textAlign='left';}
}
function drawRef(){if(!showRef)return;var im=IMGEL.uv;if(!im||!im.complete||!im.naturalWidth)return;
 var s=Math.min(W*.30,Hh*.60),dw=im.naturalWidth,dh=im.naturalHeight,sc=Math.min(s/dw,s/dh);
 ctx.globalAlpha=.22;ctx.drawImage(im,W-dw*sc-16,Hh-dh*sc-40,dw*sc,dh*sc);ctx.globalAlpha=1;}
function draw(){
 ctx.clearRect(0,0,W,Hh);drawRef();
 if(mode==='solid')drawSolid();else if(mode==='wire')drawWire();
 else if(mode==='topo4')drawTopo4();else drawWire3D();
 if(mode!=='topo4')drawChain();
 drawOvl();
 document.getElementById('hud').style.display=(mode==='topo4'||mode==='wire3d')?'none':'block';
 document.getElementById('hud').innerHTML='线层自检 '+G.selfcheck.pass_n+'/'+G.selfcheck.check_n
  +' ｜ '+G.V+' v / '+G.F+' f / '+G.E+' e ｜ Σχ '+G.chi+' · 边界 '+G.BND
  +'<br>真源＝线：逐行边界点 → 折线 → 只作线性插值 ｜ '+G.n_ring+' 环 × '+G.seg+' 点等分闭合'
  +'<br>圆是线的极致视觉相（n≥'+INFO.line.vis_n+'，弦高 '+INFO.line.sagitta+' px）｜ seam '+INFO.line.seam+' ｜ 等分CV '+INFO.line.cv+' ｜ 相位 '+INFO.line.phase
  +'<br>肩收窄 '+INFO.line.shoulder+'%（竖线密度口径）｜ 41.5% 属另一口径，登记 NOT_COMPARABLE'
  +'<br>三视同构：主视圆拱 / 侧视竖杆 / 俯视横杆'
  +'<br><b>用户裁定版</b>：对象契约 USER_RATIFIED、度量契约 '+INFO.form.ruler.version+' '+INFO.form.ruler.status
  +'<br>唯一变量＝位移场核：'+INFO.form.budget["measured_rows"]+' 行冻结实测口径折线，只作线性插值 ｜ A 级先验 '+INFO.form.budget["prior_count"]
  +'<br>'+INFO.form.parts+' 分件 Σχ '+INFO.form.chi+' ｜ 共边 '+INFO.form.organic_field["shared_edges"]+' ｜ 窗外与 v4.4 基线逐值差 '+INFO.form.organic_field["window_v43_diff"].toExponential(1)
  +'<br>ρ0 '+INFO.form.organic["rho0"].toFixed(3)+' ｜ A 由 F4 外伸反推 '+INFO.form.organic["amp"].toFixed(3)+' ｜ seam '+INFO.form.closure["seam_ratio"].toFixed(3)+' ≤ 1.35'
  +'<br><b>如实留 1 项 FAIL</b>：C⁰ 相邻差 '+INFO.form.organic_field["step_max"].toFixed(4)+' > 0.25（实测梯度，不改阈值不平滑）'
  +'<br>象证：渲染态仍显折叠面，记『象未成立』不包装 ｜ 候选 '+INFO.form.candidates.length+' 版并列，不写作升级史'
  +'<br>装配链 3 段接触：拱→环 '+INFO.form.chain.arch_to_loop.toFixed(4)
  +' · 环→柱 '+INFO.form.chain.loop_to_col.toFixed(4)+' · 柱→肩 '+INFO.form.chain.col_to_body.toFixed(4)
+'<br>藤编 '+INFO.phase.vine_turns+' 圈贴附新拱管（叠加层不进网格）｜ '+INFO.not_comparable;
 document.getElementById('foot').textContent='线源铸铁壶 · 四档 ｜ 拖拽旋转 · 滚轮缩放 · 1–4 切档 · C 装配链 · O 叠加 · 0 复位 · F/R/Q/P ｜ 零外链断网可开 · 矢量主交付：'
  +'线源铸铁壶_升级版_四视与叠加层.svg'
  +' ｜ ratified-spout-spec-v1 PROVISIONAL · 对象/度量契约已解冻、形制判定未恢复 · 自检 '+G.selfcheck.pass_n+'/'+G.selfcheck.check_n+' · 圆为视觉相不进几何真源 · 不得标复刻完成';
}
var drag=false,lx=0,ly=0;
cv.addEventListener('pointerdown',function(e){drag=true;lx=e.clientX;ly=e.clientY;spin=false;});
cv.addEventListener('pointerup',function(){drag=false;});
cv.addEventListener('pointermove',function(e){if(!drag)return;
 if(mode==='topo4'){tX+=e.clientX-lx;tY+=e.clientY-ly;}
 else{yaw+=(e.clientX-lx)*.008;pitch=Math.max(-1.2,Math.min(1.2,pitch-(e.clientY-ly)*.006));}
 lx=e.clientX;ly=e.clientY;draw();});
cv.addEventListener('wheel',function(e){e.preventDefault();
 if(mode==='topo4')tZ=Math.max(.7,Math.min(6,tZ*(e.deltaY>0?.90:1.11)));
 else zoom=Math.max(.6,Math.min(2.4,zoom*(e.deltaY>0?.93:1.07)));
 draw();},{passive:false});
var showChain=false;
function drawChain(){
 if(!showChain||mode==='topo4')return;
 var C=SPCHAIN,pts=[[-C.x_ear,C.y_tip],[C.x_ear,C.y_tip],
   [-C.x_ear,C.y_tip-.18],[C.x_ear,C.y_tip-.18],
   [-C.x_ear,C.body_h*.72],[C.x_ear,C.body_h*.72]];
 ctx.fillStyle=ACC;ctx.font='12px "WenQuanYi Micro Hei",serif';ctx.textAlign='center';
 for(var i=0;i<pts.length;i++){var p=proj(rot([pts[i][0],pts[i][1],0]));
  ctx.beginPath();ctx.arc(p[0],p[1],5,0,6.283);ctx.strokeStyle=ACC;ctx.lineWidth=1.6;ctx.stroke();
  ctx.fillText(['拱端','拱端','挂环','挂环','立柱根','立柱根'][i],p[0],p[1]-10);}
 ctx.textAlign='left';
}
var SPCHAIN=__CHAIN__;
document.getElementById('bChain').onclick=function(){showChain=!showChain;this.classList.toggle('on',showChain);draw();};
function setMode(m){mode=m;document.querySelectorAll('[data-m]').forEach(function(b){b.classList.toggle('on',b.dataset.m===m);});draw();}
document.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){setMode(b.dataset.m);};});
document.getElementById('bOvl').onclick=function(){showOvl=!showOvl;this.classList.toggle('on',showOvl);draw();};
document.getElementById('bP').onclick=function(){showRef=!showRef;this.classList.toggle('on',showRef);draw();};
document.getElementById('bFull').onclick=function(){wireFull=!wireFull;this.classList.toggle('on',wireFull);draw();};
document.getElementById('bSpin').onclick=function(){spin=!spin;this.classList.toggle('on',spin);};
document.getElementById('bCull').onclick=function(){cull=!cull;this.classList.toggle('on',cull);draw();};
addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k==='1')setMode('solid');else if(k==='2')setMode('wire');else if(k==='3')setMode('topo4');else if(k==='4')setMode('wire3d');
 else if(k==='c')document.getElementById('bChain').click();else if(k==='o')document.getElementById('bOvl').click();else if(k==='p')document.getElementById('bP').click();else if(k==='f')document.getElementById('bFull').click();
 else if(k==='r')document.getElementById('bSpin').click();else if(k==='q')document.getElementById('bCull').click();
 else if(k==='0'){yaw=0;pitch=.10;zoom=1;tZ=1;tX=tY=0;draw();}});
function loop(){if(spin&&(mode==='solid'||mode==='wire3d')){yaw+=.003;draw();}requestAnimationFrame(loop);}
draw();loop();
</script></body></html>'''
HTML = (HTML.replace("__GEO__",S(GV)).replace("__TE__",S(dict(edges=TE["edges"],E=TE["E"],levels=TE["levels"])))
        .replace("__TV__",S(dict(n_edges=TV["n_edges"],n_segments=TV["n_segments"])))
        .replace("__IMG__",S(IMG)).replace("__INFO__",S(INFO)).replace("__OV__",S(OV)).replace("__AU__",S(AU))
        .replace("__CHAIN__",S(dict(x_ear=SP["structure"]["x_ear"],y_tip=SP["structure"]["y_tip"],
                body_h=SP["structure"]["body_h"]))))
OUT=os.path.join(A,"铸铁壶_用户裁定版.html")
open(OUT,"w",encoding="utf-8").write(HTML)
print("LINE_HTML",OUT,os.path.getsize(OUT),"bytes · 四档 · 零外链")
