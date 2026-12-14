# -*- coding: utf-8 -*-
"""连接处模拟 → 直接连到末端壶口（v3.7 渐缩环管的建模依据）。
   实物量测与 T17/T18 同源；只出图与参数，不改 3D。
   产出 shots/18_连接处模拟与环管收拢.png、assets/环管连接参数.json。"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[1]
try:
    F=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',22)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError: F=f=ImageFont.load_default()
INK=(28,42,66);BLUE=(31,86,150);RED=(178,58,50);GREY=(120,126,138);GREEN=(40,140,90);TEAL=(38,140,150)
W,H=1500,950
im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=INK):d.text((x,y),s,font=font,fill=fill)
def box(x0,y0,x1,y1):d.rectangle([x0,y0,x1,y1],fill=(255,255,254),outline=(225,228,232),width=2)
text(30,16,'连接处模拟 → 直接连到末端壶口（建模依据）',F)
text(30,56,'俯视实测：靠壶身处圈大 (z 跨度 0.943) → 末端小圆口 (0.283)，线性收拢；单调、无中途膨胀',f,GREY)
d.line([30,92,W-30,92],fill=INK,width=2)
AW,CORNER=1.92,.40
xr,xe=1.92,2.4859; ur,dr,ue,de=2.3292,1.2398,2.5865,2.4051
zr,ze=.943/2,.283/2
y0,y1=(ur+dr)/2,(ue+de)/2; h0,h1=(ur-dr)/2,(ue-de)/2
D=xe-xr
def para(t):return (xr+D*t, y0+(y1-y0)*t, h0+(h1-h0)*t, zr+(ze-zr)*t)
box(30,108,500,560);text(46,120,'① 连接处模拟（沿 −X 看壶身右缘面）',f,BLUE)
cx,cy=265,340; S=290
Lb=(1-CORNER)*AW; bz=Lb
d.rectangle([cx-bz*S/2,cy-1.4*S/2,cx+bz*S/2,cy+1.4*S/2],fill=(238,236,232),outline=(190,186,180),width=2)
text(120,150,'壶身右缘面 (x=1.92)',f,GREY)
pts=[(cx+np.cos(a)*zr*S,cy-np.sin(a)*h0*S) for a in np.linspace(0,2*np.pi,120)]
d.line(pts+[pts[0]],fill=RED,width=4);d.ellipse([cx-3,cy-3,cx+3,cy+3],fill=RED)
text(cx+90,cy-8,'根圈（连接处）',f,RED)
text(cx+90,cy+14,f'y 半高 {h0:.4f} / z 半宽 {zr:.4f}',f,GREY)
text(60,480,'根圈完全落在壶身右缘面内 → 铸接线 = 椭圆与平面交线',f,BLUE)
text(60,505,'不需实体铸接片（v3.6 已验证：实体片必鼓出或拖尾）',f,BLUE)
box(520,108,1000,560);text(536,120,'② 俯视：大圈 → 小口，线性收拢（实测 18 列拟合）',f,BLUE)
OX,OY=580,340; SX,SZ=560,260
Q=lambda x,z:(OX+(x-1.80)*SX/0.75,OY-z*SZ)
top=[];bot=[]
for t in np.linspace(0,1,60):
    x,yc,h,rz=para(t);top.append(Q(x,rz));bot.append(Q(x,-rz))
d.line(top,fill=TEAL,width=4);d.line(bot,fill=TEAL,width=4)
xr_p,ey_p=Q(xr,0)[0],Q(xe,0)[0]
d.line([(xr_p,OY-zr*SZ),(xr_p,OY+zr*SZ)],fill=RED,width=4)
d.ellipse([ey_p-ze*SZ*.55,OY-ze*SZ,ey_p+ze*SZ*.55,OY+ze*SZ],outline=RED,width=4)
for t in [.15,.3,.45,.6,.75,.9]:
    x,yc,h,rz=para(t);xp=Q(x,0)[0]
    d.line([(xp,OY-rz*SZ),(xp,OY+rz*SZ)],fill=(200,214,216),width=1)
text(600,470,f'根 z 半宽 {zr:.4f} → 末端 {ze:.4f}　斜率 {(ze-zr)/D:+.4f}',f,GREY)
text(600,495,'轴向环线等分、环向均匀 = 渐缩环管（不是等径圆管）',f,BLUE)
box(1010,108,1470,560);text(1026,120,'③ 正视：连接处 → 直接切出的壶口',f,BLUE)
PX,PY=1080,470; SS=280
R=lambda x,y:(PX+(x-1.80)*SS,PY-(y-1.0)*SS/2)
upl=[];dnl=[]
for t in np.linspace(0,1,60):
    x,yc,h,rz=para(t);upl.append(R(x,yc+h));dnl.append(R(x,yc-h))
d.line(upl,fill=TEAL,width=4);d.line(dnl,fill=TEAL,width=4)
d.line([R(xr,y0+h0),R(xr,y0-h0)],fill=RED,width=4)
c=R(xe,y1);rx,ry_=10,(ue-de)/2*SS/2
d.ellipse([c[0]-rx,c[1]-ry_,c[0]+rx,c[1]+ry_],outline=RED,width=4)
text(1060,500,f'中心 y 斜率 {(y1-y0)/D:+.4f} → 倾角 {np.degrees(np.arctan2(y1-y0,D)):.1f}°',f,GREY)
text(1060,525,'上下缘都是直线、单调收敛 → 无蛋形鼓包',f,BLUE)
box(30,580,1470,900);text(46,592,'④ 建模参数（实测量测反解，单调线性；v3.5 鼓包源于 h 先增后减）',f,BLUE)
for i,t in enumerate([0,.25,.5,.75,1]):
    x,yc,h,rz=para(t)
    row=[f't={t:.2f}',f'x={x:.4f}',f'yc={yc:.4f}',f'h={h:.4f}',f'rz={rz:.4f}',f'h/rz={h/rz:.3f}',f'断面∝{h*rz:.4f}']
    for j,v in enumerate(row):text(50+j*205,626+i*36,v,f,GREY if j else INK)
text(46,830,'对照 v3.5 鼓包：h(x) 取 spoutUp/spoutDn 折线 → 先增后急减 + 折线尖顶 → 18.6 倍蛋形收缩',f,RED)
text(46,858,f'本版：h 从 {h0:.4f} 单调线性收到 {h1:.4f}（斜率 {(h1-h0)/D:+.4f}），rz 同步收拢 → 规整渐缩环管',f,GREEN)
text(46,886,'末端沿用 v3.6：固定斜切平面直接切断管壁，无圆唇无端面片；根部埋入壶身，铸接线自然形成',f,BLUE)
out=ROOT/'shots/18_连接处模拟与环管收拢.png';im.save(out);print('→',out)
(ROOT/'assets/环管连接参数.json').write_text(json.dumps({
 '连接处':{'x':xr,'yc':y0,'半高':h0,'跨度':ur-dr,'z半宽':zr,'z跨度':2*zr},
 '末端口':{'x':xe,'yc':y1,'口径':ue-de,'z半宽':ze},
 '收拢':{'中心斜率':(y1-y0)/D,'倾角deg':float(np.degrees(np.arctan2(y1-y0,D))),
        '半高斜率':(h1-h0)/D,'z半宽斜率':(ze-zr)/D,'Δx':D},
 '剖面':[{'t':t,'x':para(t)[0],'yc':para(t)[1],'h':para(t)[2],'rz':para(t)[3]} for t in [0,.25,.5,.75,1]],
 '状态':'连接处模拟完成，v3.7 已按此建模'},ensure_ascii=False,indent=2),encoding='utf-8')
