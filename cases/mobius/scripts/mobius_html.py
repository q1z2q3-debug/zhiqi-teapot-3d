# -*- coding: utf-8 -*-
"""莫比乌斯三态 · 四档单文件 3D 页面（零外链、断网可开）

四档：① 三维实体 ② 线稿三视 ③ 完整拓扑四视 ④ 线稿三维可旋转
T 键循环 twist 三态（单变量），HUD 显示线相位读数；页脚常显 NOT_COMPARABLE。
输出 assets/莫比乌斯三态.html
"""
import json,os,base64,io
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
G=json.load(open(os.path.join(A,"mobius_geom.json")));TV=json.load(open(os.path.join(A,"mobius_topo_views.json")))
def b64(path,size):
    im=Image.open(path).convert("RGB");im.thumbnail(size);b=io.BytesIO();im.save(b,"PNG",optimize=True)
    return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()
IMG={"board":b64(os.path.join(A,"莫比乌斯三态_矢量拓扑十二格.png"),(1000,900))}
ST=[dict(name=s["name"],tau=s["tau"],label=s["label"],loops=s["loops"],loop_sizes=s["loop_sizes"],
         orient=s["orient"],cos_tau=s["cos_tau"],seam_orient=s["seam_orient"],seam_res=s["seam_res"],
         k=s["k"],V=s["V"],F=s["F"],E=s["E"],chi=s["chi"],BND=s["BND"],ZERO=s["ZERO"],
         verts=s["verts"],faces=s["faces"],edges=s["edges"],topo=s["topo"],paradata=s["paradata"])
    for s in G["states"]]
S=lambda o:json.dumps(o,ensure_ascii=False,separators=(",",":"))
INFO=dict(M=G["M"],N=G["N"],selfcheck=[G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]],
  topo=dict(n_edges=TV["n_edges"],n_segments=TV["n_segments"]),
  not_comparable="345/345 元数据 · 9999 33/44 · ladder/v3.6 线源账 · 曲面拟合类 · 边界=0 旧尺子")

HTML=r'''<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>线的相位能力测试 · 莫比乌斯三态</title>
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
 background:rgba(248,245,236,.85);padding:6px 9px;border-left:2px solid #a8482f;max-width:82vw;z-index:4}
#foot{position:fixed;bottom:0;left:0;right:0;font-size:11px;color:#78746b;padding:6px 10px;
 background:rgba(248,245,236,.92);border-top:1px solid #d9d2c0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;z-index:4}
@media(max-width:600px){#top{overflow-x:auto;flex-wrap:nowrap}button{font-size:11px;padding:5px 7px}}
</style></head><body>
<canvas id="cv"></canvas>
<div id="top">
 <button data-m="solid" class="on">① 三维实体</button><button data-m="wire">② 线稿三视</button>
 <button data-m="topo4">③ 完整拓扑四视</button><button data-m="wire3d">④ 线稿三维可旋转</button>
 <button id="bT">T 相位三态</button><button id="bP">P 矢量十二格</button>
 <button id="bFull">F 完整/抽稀</button><button id="bSpin">R 自转</button><button id="bCull">Q 剔背面</button>
</div>
<div id="hud"></div><div id="foot"></div>
<script>
var ST=__ST__,IMG=__IMG__,INFO=__INFO__,si=1;   // 默认落在莫比乌斯态
var IMGEL={};for(var k in IMG){var im=new Image();im.src=IMG[k];IMGEL[k]=im;}
var cv=document.getElementById('cv'),ctx=cv.getContext('2d');
var W=0,Hh=0,DPR=Math.min(devicePixelRatio||1,2);
function resize(){W=innerWidth;Hh=innerHeight;cv.width=W*DPR;cv.height=Hh*DPR;ctx.setTransform(DPR,0,0,DPR,0,0);}
addEventListener('resize',function(){resize();draw();});resize();
var mode='solid',yaw=0,pitch=.28,zoom=1,spin=false,showRef=false,wireFull=true,cull=false;
var INK='#33322f',INK2='#78746b',LINE='#d9d2c0',ACC='#a8482f';
var LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'];
function G(){return ST[si];}
function rot(p){var cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
 var X=p[0]*cy+p[2]*sy,Z=-p[0]*sy+p[2]*cy;return [X,p[1]*cp-Z*sp,p[1]*sp+Z*cp];}
var YC=0;
function proj(p){var s=Math.min(W,Hh)*.30*zoom;return [W/2+p[0]*s,Hh/2-(p[1]-YC)*s,p[2]];}
function normal(a,b,c){var n=[(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]),
 (b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2]),(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])];
 var L=Math.hypot(n[0],n[1],n[2])||1;return [n[0]/L,n[1]/L,n[2]/L];}
/* ① 实体：不可定向带无内外之分，双面着色（不剔背面），明暗属视觉相 */
function drawSolid(){
 var g=G(),rp=g.verts.map(rot),P=rp.map(proj),fs=g.faces,arr=[];
 for(var i=0;i<fs.length;i++){var f=fs[i],n=normal(rp[f[0]],rp[f[1]],rp[f[2]]);
  var lam=Math.max(0,Math.abs(n[0]*.42+n[1]*.66+n[2]*.55));
  arr.push([(rp[f[0]][2]+rp[f[1]][2]+rp[f[2]][2])/3,i,lam]);}
 arr.sort(function(x,y){return x[0]-y[0];});
 for(var j=0;j<arr.length;j++){var i=arr[j][1],lam=arr[j][2],f=fs[i];
  var base=g.orient?'#6c8490':'#a8482f',c=[parseInt(base.slice(1,3),16),parseInt(base.slice(3,5),16),parseInt(base.slice(5,7),16)],
   v=.60+lam*.52,rgb=[c[0]*v,c[1]*v,c[2]*v];
  ctx.fillStyle='rgb('+Math.min(255,Math.round(rgb[0]))+','+Math.min(255,Math.round(rgb[1]))+','+Math.min(255,Math.round(rgb[2]))+')';
  ctx.beginPath();ctx.moveTo(P[f[0]][0],P[f[0]][1]);
  for(var q=1;q<f.length;q++)ctx.lineTo(P[f[q]][0],P[f[q]][1]);
  ctx.closePath();ctx.fill();ctx.strokeStyle=ctx.fillStyle;ctx.lineWidth=.6;ctx.stroke();}
}
/* ② 线稿三视 */
function drawWire(){
 var g=G(),VIEWS=[{t:'① 正视',p:function(q){return[q[0],q[1]];}},
  {t:'② 侧视',p:function(q){return[q[2],q[1]];}},{t:'③ 俯视',p:function(q){return[q[0],-q[2]];}}];
 var cw=(W-40)/3,ch=Hh-140;
 for(var i=0;i<3;i++){var v=VIEWS[i],ox=10+i*cw,oy=72;
  ctx.fillStyle='#fbf9f2';ctx.fillRect(ox,oy,cw-10,ch);ctx.strokeStyle=LINE;ctx.strokeRect(ox,oy,cw-10,ch);
  var pts=g.verts.map(v.p),xa=Math.min.apply(null,pts.map(q=>q[0])),xb=Math.max.apply(null,pts.map(q=>q[0])),
      ya=Math.min.apply(null,pts.map(q=>q[1])),yb=Math.max.apply(null,pts.map(q=>q[1]));
  var sc=Math.min((cw-40)/(xb-xa),(ch-40)/(yb-ya)),cx=(xa+xb)/2,cy=(ya+yb)/2;
  var P=pts.map(q=>[ox+(cw-10)/2+(q[0]-cx)*sc,oy+ch/2-(q[1]-cy)*sc]);
  ctx.strokeStyle='#6c8490';ctx.lineWidth=.8;ctx.beginPath();
  for(var j=0;j<g.topo.length;j++){var a=g.topo[j][0],b=g.topo[j][1];
   ctx.moveTo(P[a][0],P[a][1]);ctx.lineTo(P[b][0],P[b][1]);}ctx.stroke();
  ctx.fillStyle=INK;ctx.textAlign='center';ctx.font='15px "WenQuanYi Micro Hei",serif';
  ctx.fillText(v.t,ox+(cw-10)/2,oy+22);ctx.textAlign='left';}
}
/* ③ 完整拓扑四视 */
var YAWT=35*Math.PI/180,PIT=22*Math.PI/180;
function rotT(q){var x=q[0],y=q[1],z=q[2],cy=Math.cos(YAWT),sy=Math.sin(YAWT),cp=Math.cos(PIT),sp=Math.sin(PIT);
 var X=x*cy+z*sy,Z=-x*sy+z*cy;return [X,y*cp-Z*sp,y*sp+Z*cp];}
var TV4=[{t:'① 正视',p:q=>[q[0],q[1]],d:q=>q[2]},{t:'② 侧视',p:q=>[q[2],q[1]],d:q=>q[0]},
 {t:'③ 俯视',p:q=>[q[0],-q[2]],d:q=>q[1]},{t:'④ 轴测',p:q=>[rotT(q)[0],rotT(q)[1]],d:q=>rotT(q)[2]}];
var CW=700,CHH=760,ORIG=[[40,96],[740,96],[40,856],[740,856]],SCL=200,tZ=1,tX=0,tY=0;
function cache4(){var g=G(),C=[];
 for(var i=0;i<4;i++){var v=TV4[i],P=[],D=[];
  for(var j=0;j<g.V;j++){P.push(v.p(g.verts[j]));D.push(v.d(g.verts[j]));}
  C.push({P:P,D:D,cx:(Math.min.apply(null,P.map(q=>q[0]))+Math.max.apply(null,P.map(q=>q[0])))/2,
   cy:(Math.min.apply(null,P.map(q=>q[1]))+Math.max.apply(null,P.map(q=>q[1])))/2,
   da:Math.min.apply(null,D),db:Math.max.apply(null,D)});}return C;}
function xy4(c,i,q){var o=ORIG[i],p=c.P[q];return [o[0]+CW/2+(p[0]-c.cx)*SCL,o[1]+CHH/2-(p[1]-c.cy)*SCL];}
function drawTopo4(){
 var g=G(),sc=Math.min(W/1480,(Hh-64)/1686)*tZ;
 ctx.save();ctx.setTransform(DPR*sc,0,0,DPR*sc,DPR*((W-1480*sc)/2+tX),DPR*(52+tY));
 ctx.fillStyle='#f8f5ec';ctx.fillRect(0,0,1480,1686);
 ctx.textAlign='center';ctx.fillStyle=INK;ctx.font='28px "WenQuanYi Micro Hei",serif';
 ctx.fillText('线的相位能力测试 · '+g.name+' · 矢量完整拓扑四视图',740,42);
 ctx.fillStyle=INK2;ctx.font='15px "WenQuanYi Micro Hei",serif';
 ctx.fillText('同一份线相位规则 ｜ '+INFO.M+' 段 × '+(INFO.N+1)+' 点 ｜ 全部 '+g.E+' 条唯一面边，不抽稀',740,70);
 var C=cache4(),E=g.edges;
 for(var i=0;i<4;i++){var o=ORIG[i],c=C[i];
  ctx.fillStyle='#fbf9f2';ctx.fillRect(o[0],o[1],CW,CHH);ctx.strokeStyle=LINE;ctx.strokeRect(o[0],o[1],CW,CHH);
  ctx.fillStyle=INK;ctx.font='17px "WenQuanYi Micro Hei",serif';ctx.fillText(TV4[i].t,o[0]+CW/2,o[1]+26);
  ctx.strokeStyle='#c9b9a4';ctx.setLineDash([7,5,2,5]);ctx.beginPath();
  ctx.moveTo(o[0]+CW/2,o[1]+40);ctx.lineTo(o[0]+CW/2,o[1]+CHH-30);
  ctx.moveTo(o[0]+30,o[1]+CHH/2);ctx.lineTo(o[0]+CW-30,o[1]+CHH/2);ctx.stroke();ctx.setLineDash([]);
  var bk=[[],[],[],[],[]];
  for(var j=0;j<E.length;j++){var a=E[j][0],b=E[j][1],d=(c.D[a]+c.D[b])/2,
   li=Math.min(4,Math.floor((d-c.da)/(c.db-c.da+1e-12)*5));bk[li].push([a,b]);}
  for(var l=0;l<5;l++){ctx.strokeStyle=LC[l];ctx.lineWidth=.34*(1+.12*l);ctx.beginPath();
   for(var q=0;q<bk[l].length;q++){var a=bk[l][q][0],b=bk[l][q][1],p1=xy4(c,i,a),p2=xy4(c,i,b);
    ctx.moveTo(p1[0],p1[1]);ctx.lineTo(p2[0],p2[1]);}ctx.stroke();}}
 var y0=96+760*2+16;ctx.textAlign='left';ctx.fillStyle=INK2;ctx.font='13px "WenQuanYi Micro Hei",serif';
 ctx.fillText('深度色阶（近→远）：',40,y0+12);
 for(var l=0;l<5;l++){ctx.fillStyle=LC[l];ctx.fillRect(210+l*66,y0+4,44,4);}
 ctx.fillStyle=INK2;ctx.textAlign='right';
 ctx.fillText('完整边 '+g.E+' ｜ '+g.V+' v / '+g.F+' f ｜ χ '+g.chi+' · 边界回路 '+g.loops+' · 自检 '+INFO.selfcheck[0]+'/'+INFO.selfcheck[1],1440,y0+12);
 ctx.textAlign='left';ctx.fillText('缝定向 '+(g.seam_orient>0?'+1':'−1')+' ｜ 可定向 '+(g.orient?'是':'否')+' ｜ cosτ '+g.cos_tau.toFixed(0)+' ｜ 圆为线等分视觉相，不进几何真源',40,y0+38);
 ctx.restore();ctx.textAlign='left';
}
/* ④ 线稿三维 */
function drawWire3D(){
 var g=G(),E=wireFull?g.edges:g.topo,rp=g.verts.map(rot),P=rp.map(proj),
  da=Math.min.apply(null,rp.map(q=>q[2])),db=Math.max.apply(null,rp.map(q=>q[2]));
 var bk=[[],[],[],[],[]],TA=null,faceN=null,drawn=0;
 if(cull){TA={};for(var fi=0;fi<g.F;fi++){var f=g.faces[fi];
  for(var q=0;q<f.length;q++){var a=f[q],b=f[(q+1)%f.length],k=Math.min(a,b)*20000+Math.max(a,b);(TA[k]||(TA[k]=[])).push(fi);}}
  faceN=[];for(var fi=0;fi<g.F;fi++){var f=g.faces[fi],n=normal(rp[f[0]],rp[f[1]],rp[f[2]]);faceN.push(n[2]);}}
 for(var j=0;j<E.length;j++){var a=E[j][0],b=E[j][1];
  if(cull){var k=Math.min(a,b)*20000+Math.max(a,b),fs=TA[k],front=false;
   if(fs)for(var q=0;q<fs.length;q++)if(faceN[fs[q]]>0.02){front=true;break;}
   if(!front)continue;}
  var d=(rp[a][2]+rp[b][2])/2,li=Math.min(4,Math.floor((d-da)/(db-da+1e-12)*5));bk[li].push([a,b]);drawn++;}
 for(var l=0;l<5;l++){ctx.strokeStyle=LC[l];ctx.lineWidth=.40*(1+.10*l);ctx.beginPath();
  for(var q=0;q<bk[l].length;q++){var a=bk[l][q][0],b=bk[l][q][1];ctx.moveTo(P[a][0],P[a][1]);ctx.lineTo(P[b][0],P[b][1]);}ctx.stroke();}
 ctx.fillStyle=INK;ctx.textAlign='left';ctx.font='14px "WenQuanYi Micro Hei",serif';
 ctx.fillText('线稿三维 · 拖拽自由旋转 ／ T 切相位三态 ／ F 完整·抽稀 ／ R 自转 ／ Q 剔背面',16,Hh-64);
 ctx.fillStyle=INK2;ctx.font='12px "WenQuanYi Micro Hei",serif';
 ctx.fillText('yaw '+(yaw*180/Math.PI).toFixed(1)+'° ｜ '+(wireFull?'完整 '+g.E+' 边':'抽稀 '+g.topo.length+' 边')
  +' ｜ '+(cull?'剔背面 画 '+drawn:'全画 '+E.length)+' ｜ 深度五档',16,Hh-44);ctx.textAlign='left';
}
function drawRef(){if(!showRef)return;var im=IMGEL.board;if(!im||!im.complete||!im.naturalWidth)return;
 var s=Math.min(W*.72,Hh*.68),sc=Math.min(s/im.naturalWidth,s/im.naturalHeight);
 ctx.globalAlpha=.9;ctx.drawImage(im,(W-im.naturalWidth*sc)/2,(Hh-im.naturalHeight*sc)/2,im.naturalWidth*sc,im.naturalHeight*sc);ctx.globalAlpha=1;}
function draw(){
 ctx.clearRect(0,0,W,Hh);drawRef();
 if(mode==='solid')drawSolid();else if(mode==='wire')drawWire();else if(mode==='topo4')drawTopo4();else drawWire3D();
 var g=G();
 document.getElementById('hud').style.display=showRef?'none':'block';
 document.getElementById('hud').innerHTML='线相位自检 '+INFO.selfcheck[0]+'/'+INFO.selfcheck[1]
  +' ｜ 当前 <b>'+g.name+'</b>（τ='+(g.tau/Math.PI).toFixed(0)+'π，k='+g.k.toFixed(2)+'）'
  +'<br>'+g.V+' v / '+g.F+' f / '+g.E+' e ｜ χ '+g.chi+' ｜ 边界边 '+g.BND+'（三态全同，分不出相位）'
  +'<br>真分态判据：边界回路 <b>'+g.loops+'</b> '+JSON.stringify(g.loop_sizes)
  +' ｜ 可定向 <b>'+(g.orient?'是':'否')+'</b> ｜ cosτ <b>'+g.cos_tau.toFixed(0)+'</b> ｜ 缝定向 <b>'+(g.seam_orient>0?'+1':'−1')+'</b>'
  +'<br>真源＝线：'+INFO.M+' 段闭合中心线 × '+(INFO.N+1)+' 等分法向线，相位 k·u 连续，扭转 CV≈0'
  +'<br>τ 为程序给定的精确相位参数，非图像反推 ｜ 无壁厚、无实物取样 ｜ '+INFO.not_comparable;
 document.getElementById('foot').textContent='莫比乌斯三态 · 四档 ｜ T 切相位 · 1–4 切档 · 拖拽旋转 · 0 复位 · F/R/Q/P ｜ 零外链断网可开'
  +' ｜ mobius-line-spec-v1 自检 '+INFO.selfcheck[0]+'/'+INFO.selfcheck[1]+' · 圆为线等分视觉相，不进几何真源 · 不得标复刻完成';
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
 else zoom=Math.max(.6,Math.min(2.4,zoom*(e.deltaY>0?.93:1.07)));draw();},{passive:false});
function setMode(m){mode=m;document.querySelectorAll('[data-m]').forEach(function(b){b.classList.toggle('on',b.dataset.m===m);});draw();}
document.querySelectorAll('[data-m]').forEach(function(b){b.onclick=function(){setMode(b.dataset.m);};});
function nextT(){si=(si+1)%ST.length;draw();}
document.getElementById('bT').onclick=nextT;
document.getElementById('bP').onclick=function(){showRef=!showRef;this.classList.toggle('on',showRef);draw();};
document.getElementById('bFull').onclick=function(){wireFull=!wireFull;this.classList.toggle('on',wireFull);draw();};
document.getElementById('bSpin').onclick=function(){spin=!spin;this.classList.toggle('on',spin);};
document.getElementById('bCull').onclick=function(){cull=!cull;this.classList.toggle('on',cull);draw();};
addEventListener('keydown',function(e){var k=e.key.toLowerCase();
 if(k==='1')setMode('solid');else if(k==='2')setMode('wire');else if(k==='3')setMode('topo4');
 else if(k==='4')setMode('wire3d');else if(k==='t')nextT();
 else if(k==='p')document.getElementById('bP').click();else if(k==='f')document.getElementById('bFull').click();
 else if(k==='r')document.getElementById('bSpin').click();else if(k==='q')document.getElementById('bCull').click();
 else if(k==='0'){yaw=0;pitch=.28;zoom=1;tZ=1;tX=tY=0;draw();}});
function loop(){if(spin&&(mode==='solid'||mode==='wire3d')){yaw+=.003;draw();}requestAnimationFrame(loop);}
draw();loop();
</script></body></html>'''
HTML=(HTML.replace("__ST__",S(ST)).replace("__IMG__",S(IMG)).replace("__INFO__",S(INFO)))
OUT=os.path.join(A,"莫比乌斯三态.html");open(OUT,"w",encoding="utf-8").write(HTML)
print("MOBIUS_HTML",OUT,os.path.getsize(OUT),"bytes · 四档 · 三态 · 零外链")
