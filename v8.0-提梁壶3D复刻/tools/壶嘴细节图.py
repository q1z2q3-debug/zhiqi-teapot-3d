# -*- coding: utf-8 -*-
"""壶嘴细节图（待确认稿）：以 6 张参考图交叉量测为依据，画出具体的壶嘴细节工程图。
   本脚本【只出图与规格，不改 3D HTML】——按用户要求先画细节、找用户确认，再动模型。
   产出：
     shots/12_壶嘴细节图_待确认.png   主交付（依据裁切 + 手绘四视图 + 尺寸 + 待确认项）
     assets/壶嘴细节规格.json         量测数值
     docs/壶嘴细节规格_待确认.md      规格文字
   独立验证者：不 import 任何生成侧代码。"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]; IN=Path('/data/inputs'); SH=ROOT/'shots'
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
def F(s):return ImageFont.truetype(FONT,s)
fT,fS,fM,fX=F(34),F(22),F(17),F(14)

FILES={
 '55_线框三视图':'CMP_20261212191655028_c5d184c5.png',
 '56_灰陶渲染':'CMP_20261213094330290_855b2449.png',
 '57_立体线框A':'CMP_20261212162757216_858719cb.png',
 '58_立体线框B':'CMP_20261212155717814_254d1a71.png',
 '59_白描三视图':'CMP_20261212161328470_f2689243.png',
 '60_工程标注':'CMP_20261212110757187_75c49cbd.png'}

# ---------------------------------------------------------------- ① 交叉量测
# 【口径统一】实物数值直接取 T18 独立核对的 assets/复原度核对.json「实物」列，
# 不另起一套标定，避免细节图与 3D 验收基准出现第二组数字（用户要求「先确保一致」）。
REF18=json.loads((ROOT/'assets/复原度核对.json').read_text(encoding='utf-8'))['实物']
# 俯视 z 向两项只在 T17 的实物列里（灰陶俯视格量测），同为正交三视图口径
REF17=json.loads((ROOT/'assets/嘴对位.json').read_text(encoding='utf-8'))['实物']
px2x=1.92/((620.-145.)/2); px2y=3.0/(687.-330.); XC=(145.+620.)/2
ry=lambda p:(687.-p)*px2y
rx=lambda p:(p-XC)*px2x
SPEC={
 '基准':'正视/尺寸与 T18 同源(复原度核对.json)、俯视 z 向与 T17 同源(嘴对位.json)；1440 三视图',
 '壶身右缘x':REF18['壶身右缘'],'末端x':rx(690.),
 '上缘左段斜率':REF18['上缘左段斜率'],'上缘右段斜率':REF18['上缘右段斜率'],
 '下缘斜率':REF18['下缘斜率'],
 '上缘尖顶x':REF18['嘴上缘_尖顶x'],'上缘尖顶y':REF18['嘴上缘_尖顶y'],
 '末端上缘y':REF18['末端上缘'],'末端下缘y':REF18['末端下缘'],
 '末端中心y':REF18['末端中心y'],
 '正视斜口短轴':REF18['末端口径'],
 '俯视末端圆口':REF17['俯视末端圆口'],'俯视根z跨度':REF17['俯视根z跨度'],
 '根部内凹_上':.09,'根部内凹_下':.23,
}
SPEC['圆管半径']=SPEC['俯视末端圆口']/2
SPEC['斜切压缩比']=SPEC['正视斜口短轴']/SPEC['俯视末端圆口']
x0,y0=2.05,1.95
SPEC['管轴倾角deg']=float(np.degrees(np.arctan2(SPEC['末端中心y']-y0,SPEC['末端x']-x0)))
SPEC['管轴方向']=[round(SPEC['末端x']-x0,4),round(SPEC['末端中心y']-y0,4)]
# 立体图交叉：粗轮廓母线斜率（屏幕像素，仅作结构判读，不换算模型尺寸）
cross={}
for tag in ['57_立体线框A','58_立体线框B']:
    a=np.array(Image.open(IN/FILES[tag]).convert('RGB')).astype(float).mean(2)
    dark=a<110; pts={}
    for x in range(1140,1261,20):
        yy=np.where(dark[700:1150,x])[0]+700
        if len(yy):pts[x]=(int(yy.min()),int(yy.max()))
    if len(pts)>3:
        xx=np.array(list(pts),float); lo=np.array([pts[int(x)][1] for x in xx])
        cross[tag]={'下母线屏幕斜率':float(np.polyfit(xx,lo,1)[0]),'采样列':len(pts)}
SPEC['立体图交叉']=cross
(ROOT/'assets/壶嘴细节规格.json').write_text(json.dumps(
 {'量测':SPEC,'口径':'与 T18 assets/复原度核对.json 实物列同源',
  '结构判读':'斜置圆管 + 叶形U形铸接片 + 末端斜切圆口',
  '状态':'待用户确认，未改 3D'},ensure_ascii=False,indent=2),encoding='utf-8')

# ---------------------------------------------------------------- ② 主图
W,H=1600,2540
im=Image.new('RGB',(W,H),(247,246,243)); d=ImageDraw.Draw(im)
INK=(28,42,66); BLUE=(31,86,150); RED=(178,58,50); GREY=(120,126,138); LIGHT=(225,228,232)
def text(x,y,s,font=fM,fill=INK):d.text((x,y),s,font=font,fill=fill)
def line(pts,fill=INK,w=2):d.line(pts,fill=fill,width=w,joint='curve')
def box(x0,y0,x1,y1,fill=(255,255,254),stroke=LIGHT):
    d.rectangle([x0,y0,x1,y1],fill=fill,outline=stroke,width=2)
def arrow(p,q,fill=BLUE,w=2):
    line([p,q],fill,w); ang=np.arctan2(q[1]-p[1],q[0]-p[0]); L=10
    for s in (ang+2.6,ang-2.6):
        line([q,(q[0]+L*np.cos(s),q[1]+L*np.sin(s))],fill,w)

text(36,22,'壶嘴细节图 · 待确认稿',fT)
text(36,68,'依据 6 张参考图交叉量测 → 统一结构判读 → 具体细节四视图 → 请您确认后再动 3D',fS,GREY)
d.line([36,108,W-36,108],fill=INK,width=2)

# --- A 区：依据裁切（2×2）
text(36,124,'A / 依据：4 张关键嘴部裁切（原图直取，未加工）',fS,BLUE)
crops=[
 ('55 线框三视图 · 正视',FILES['55_线框三视图'],(560,330,720,580)),
 ('56 灰陶渲染 · 正视',FILES['56_灰陶渲染'],(560,330,720,580)),
 ('56 灰陶渲染 · 俯视',FILES['56_灰陶渲染'],(850,1080,1120,1300)),
 ('58 立体线框 · 3D',FILES['58_立体线框B'],(980,700,1350,1150)),
]
CW,CH=748,356
for i,(tag,fn,b) in enumerate(crops):
    x0=36+(i%2)*(CW+20); y0=162+(i//2)*(CH+34)
    box(x0,y0,x0+CW,y0+CH)
    src=Image.open(IN/fn).convert('RGB').crop(b)
    k=min((CW-16)/src.width,(CH-40)/src.height)
    src=src.resize((int(src.width*k),int(src.height*k)),Image.LANCZOS)
    im.paste(src,(x0+(CW-src.width)//2,y0+30+(CH-40-src.height)//2))
    text(x0+10,y0+7,tag,fX,BLUE)

Y=162+2*(CH+34)+8
text(36,Y,'B / 统一结构判读后的【具体壶嘴细节】四视图（手绘工程式，数值与 T18 同源，见 C 区）',fS,BLUE)
Y+=40

# --- B 区：手绘四视图 2×2
BW,BH=748,470
def frame(i,title):
    x0=36+(i%2)*(BW+20); y0=Y+(i//2)*(BH+34)
    box(x0,y0,x0+BW,y0+BH)
    text(x0+12,y0+8,title,fX,BLUE)
    return x0,y0

# B1 正视图
x0,y0=frame(0,'① 正视图（沿 −Z 看）：斜圆管上下母线 + 叶形铸接片 + 斜切圆口')
OX,OY=x0+120,y0+430
SX,SY=330.,105.      # 模型单位 → px
P=lambda x,y:(OX+(x-1.60)*SX,OY-(y-1.10)*SY)
# 壶身右缘
line([P(1.92,1.10),P(1.92,2.95)],(95,100,110),3)
text(*P(1.63,2.82),'壶身右缘 x=1.92',fX,GREY)
# 铸接片 U 形内凹弧（贴在壶身右侧）
u=np.linspace(0,1,60)
arc=[P(1.92+.115*np.sin(np.pi*t), 1.30+(2.45-1.30)*t) for t in u]
line(arc,BLUE,3)
d.text((x0+430,y0+350),'叶形 U 形铸接片',font=fX,fill=BLUE)
arrow((x0+560,y0+348),P(1.99,1.72))
# 圆管上母线（铸接片上缘 → 尖顶 → 斜切口上缘）
line([P(1.97,2.34),P(SPEC['上缘尖顶x'],SPEC['上缘尖顶y']),
      P(SPEC['末端x'],SPEC['末端上缘y'])],INK,4)
# 圆管下母线（铸接片下缘 → 斜切口下缘）
line([P(1.96,1.30),P(2.486,SPEC['末端下缘y'])],INK,4)
# 斜切圆口（正视投影 = 压扁椭圆）
cx,cy=P(SPEC['末端x'],SPEC['末端中心y'])
rx_,ry_=16,SPEC['正视斜口短轴']/2*SY
d.ellipse([cx-rx_,cy-ry_,cx+rx_,cy+ry_],outline=INK,width=4)
d.ellipse([cx-rx_*.76,cy-ry_*.76,cx+rx_*.76,cy+ry_*.76],outline=(90,86,80),width=3)
# 标注
text(x0+430,y0+36,'· 上缘折线尖顶 = 铸接片与管交线',fX,GREY)
text(x0+430,y0+58,'· 下缘陡斜直线 = 圆管下母线',fX,GREY)
text(x0+430,y0+80,'· 口面斜切 → 正视压扁椭圆',fX,GREY)
text(x0+430,y0+102,'· 管身是【光滑圆柱】，不是棱柱',fX,RED)
arrow((x0+430,y0+128),P(2.30,2.62))
text(x0+430,y0+134,'管上母线',fX,BLUE)
arrow((x0+430,y0+160),P(2.30,1.95))
text(x0+430,y0+166,'管下母线',fX,BLUE)
text(*P(2.10,1.16),'① 正视',fX,GREY)

# B2 俯视图
x0,y0=frame(1,'② 俯视图（沿 −Y 看）：宽根三角楔 = 铸接片投影 + 圆管')
OX2,OY2=x0+130,y0+250
SZ=210.   # z 方向
Q=lambda x,z:(OX2+(x-1.60)*SX,OY2-z*SZ)
line([Q(1.92,-.62),Q(1.92,.62)],(95,100,110),3)
# 铸接片三角楔
line([Q(1.92,.47),Q(2.486,.1415)],INK,4)
line([Q(1.92,-.47),Q(2.486,-.1415)],INK,4)
# 末端圆口
cx2,cy2=Q(2.486,0); rr=SPEC['俯视末端圆口']/2*SZ
d.ellipse([cx2-rr/2,cy2-rr,cx2+rr/2,cy2+rr],outline=INK,width=4)
d.ellipse([cx2-rr/2*.76,cy2-rr*.76,cx2+rr/2*.76,cy2+rr*.76],outline=(90,86,80),width=3)
arrow((x0+430,y0+40),Q(2.15,.35))
text(x0+430,y0+46,'铸接片宽根（z 跨度 0.943）',fX,BLUE)
arrow((x0+430,y0+82),Q(2.486,.14))
text(x0+430,y0+88,'末端斜切圆口（≈正圆 0.283）',fX,BLUE)
text(x0+430,y0+360,'· 宽根三角楔不是「锥形嘴」：',fX,GREY)
text(x0+430,y0+382,'  是叶形铸接片在俯视的投影',fX,RED)
text(x0+430,y0+404,'· 圆管俯视为等宽，末端见圆口',fX,GREY)
text(*Q(1.70,-.70),'② 俯视',fX,GREY)

Y2=Y+(BH+34)+8
# B3 侧视 / B4 立体示意
BW2,BH2=748,430
def frame2(i,title):
    x0=36+(i%2)*(BW2+20); y0=Y2+(i//2)*(BH2+34)
    box(x0,y0,x0+BW2,y0+BH2); text(x0+12,y0+8,title,fX,BLUE); return x0,y0
x0,y0=frame2(0,'③ 侧视图（沿 −X 看）：嘴在远侧，被壶身完全遮挡')
d.rectangle([x0+180,y0+70,x0+520,y0+360],outline=(95,100,110),width=3)
text(x0+200,y0+82,'壶身侧视矩形',fX,GREY)
# 隐藏轮廓虚线
for k in range(0,14):
    xx=x0+330+k*10; yy=y0+210-k*8
    if k%2==0:d.line([(xx,yy),(xx+6,yy-5)],fill=GREY,width=2)
text(x0+180,y0+375,'嘴沿 +X 伸出，z 半宽 0.47 ≪ 壶身半宽 1.92 → 侧视不突出轮廓',fX,GREY)
text(x0+180,y0+397,'（此项已由 T18 侧视几何遮挡判据验证）',fX,BLUE)

x0,y0=frame2(1,'④ 立体结构示意：斜圆管 + U 形铸接片 + 斜切圆口')
# 圆管：两条母线 + 根部椭圆 + 末端斜切椭圆
A=np.array([x0+190,y0+330]); B=np.array([x0+540,y0+110])
ax=(B-A)/np.linalg.norm(B-A); nrm=np.array([-ax[1],ax[0]])
r=52
u1=A+nrm*r; u2=A-nrm*r; v1=B+nrm*r; v2=B-nrm*r
line([tuple(u1),tuple(v1)],INK,4); line([tuple(u2),tuple(v2)],INK,4)
# 铸接片 U 形（根部）
theta=np.linspace(0,np.pi,40)
pts=[tuple(A+nrm*r*1.55*np.cos(t)+ax*r*1.9*np.sin(t)) for t in theta]
line(pts,BLUE,4)
d.text((x0+60,y0+360),'叶形 U 形铸接片',font=fX,fill=BLUE)
# 斜切口椭圆（旋转）
ang=np.arctan2(ax[1],ax[0])
for k,col,w in [(1.0,INK,4),(.76,(90,86,80),3)]:
    ell=[]
    for t in np.linspace(0,2*np.pi,60):
        ell.append(tuple(B+ax*(r*.34*k*np.cos(t))+nrm*(r*k*np.sin(t))))
    line(ell+[ell[0]],col,w)
# 管身网格（呼应线框图）
for t in np.linspace(.12,.9,7):
    p0=A+(B-A)*t
    seg=[tuple(p0+nrm*r*np.cos(s)+ax*r*.25*np.sin(s)) for s in np.linspace(0,np.pi,18)]
    line(seg,(205,210,218),1)
text(x0+560,y0+250,'斜切圆口',fX,BLUE)
arrow((x0+555,y0+270),tuple(B))
text(x0+560,y0+300,'管身：光滑圆柱',fX,RED)
text(x0+560,y0+322,'网格为等分经纬',fX,GREY)
text(x0+560,y0+344,'非八边形棱柱',fX,RED)
text(x0+60,y0+60,f'管轴倾角 ≈ {SPEC["管轴倾角deg"]:.1f}°',fM,BLUE)

# --- C 区：数值表 + 结构分解 + 待确认
Y3=Y2+(BH2+34)+10
d.line([36,Y3,W-36,Y3],fill=INK,width=2); Y3+=10
text(36,Y3,'C / 关键量测（模型单位：身高 3.0、壶身半宽 1.92；与 T18/T17 同源：正交三视图实物量测）',fS,BLUE)
Y3+=40
rows=[
 ('壶身右缘 x',f'{SPEC["壶身右缘x"]:.3f}'),('末端中心 x',f'{SPEC["末端x"]:.3f}'),
 ('末端中心 y',f'{SPEC["末端中心y"]:.4f}'),('上缘尖顶 (x,y)',f'{SPEC["上缘尖顶x"]:.4f}, {SPEC["上缘尖顶y"]:.4f}'),
 ('上缘左 / 右段斜率',f'{SPEC["上缘左段斜率"]:+.4f} / {SPEC["上缘右段斜率"]:+.4f}'),
 ('下缘斜率',f'{SPEC["下缘斜率"]:.4f}'),('正视斜口短轴',f'{SPEC["正视斜口短轴"]:.4f}'),
 ('俯视末端圆口',f'{SPEC["俯视末端圆口"]:.4f}'),('俯视根 z 跨度',f'{SPEC["俯视根z跨度"]:.4f}'),
 ('圆管半径 R',f'{SPEC["圆管半径"]:.4f}'),('斜切压缩比',f'{SPEC["斜切压缩比"]:.3f}'),
 ('管轴倾角',f'{SPEC["管轴倾角deg"]:.1f}°'),('根部内凹 上/下','0.090 / 0.230'),
]
for i,(k,v) in enumerate(rows):
    cx=36+(i%3)*520; cy=Y3+(i//3)*32
    text(cx,cy,f'{k:22s} {v}',fX)
Y3+=((len(rows)+2)//3)*32+14

text(36,Y3,'D / 结构分解（与当前 v3.4 模型的差异，供确认）',fS,BLUE); Y3+=38
diffs=[
 '① 当前模型：八边形硬棱断面楔块；实物：斜置【光滑圆管】（线框图 57/58 的等分经纬网格可证）。',
 '② 当前模型：无独立铸接片；实物：根部有【叶形 U 形铸接片】，其内凹弧在正视可见、其宽度在俯视成宽根三角楔。',
 '③ 当前模型：末端压扁椭圆断面；实物：圆管被【固定斜切平面】切断 → 正视压扁椭圆(0.181)、俯视近正圆(0.283)。',
 '④ 数值层面：v3.4 已用折线 + 内凹弧逼近正/俯视轮廓（T18 最大偏差 0.0024），这部分可保留为约束；',
 '   要改的是【断面气质】：圆管 + 铸接片，而非八边形棱柱 + 楔块。',
]
for s in diffs:text(36,Y3,s,fX,RED if s.startswith(('①','②','③')) else GREY); Y3+=28
Y3+=10
box(36,Y3,W-36,Y3+96,fill=(255,250,238),stroke=(214,178,110))
text(52,Y3+12,'待您确认（确认后我再把这套细节做进 3D，并保留 T17/T18/T19 的数值约束）',fM,RED)
text(52,Y3+42,'1) 是否按「斜圆管 + 叶形 U 形铸接片 + 斜切圆口」重建壶嘴？',fX,INK)
text(52,Y3+66,'2) 铸接片的厚度 / 倒圆、斜切口角度，是否允许按线框图工程折中？',fX,INK)

out=SH/'12_壶嘴细节图_待确认.png'; im.save(out); print('→',out,im.size)

# ---------------------------------------------------------------- ③ 规格文档
md=f'''# 壶嘴细节规格 · 待确认

> 本轮**只出细节图与规格，未改 3D HTML**。按用户要求：先看壶嘴细节 → 先做壶嘴部分 →
> 一致后先画出具体细节图 → 找用户确认 → 再升级 3D。
> 主图：`shots/12_壶嘴细节图_待确认.png`；量测：`assets/壶嘴细节规格.json`；
> 复跑：`python3 tools/壶嘴细节图.py`。

## 1. 依据（6 张交叉核对）

`55 线框三视图` / `56 灰陶渲染三视图` / `57 立体线框 A` / `58 立体线框 B` /
`59 白描三视图` / `60 工程标注`。
其中 **57 / 58 两张立体线框图是决定性证据**：能直接看到嘴的 3D 网格与铸接片。

## 2. 统一结构判读

**斜置光滑圆管 + 叶形 U 形铸接片 + 末端斜切圆口**，三者是一体的铸接件。

- 管身是**圆柱**（等分经纬网格、上下母线为直线），斜向上约 {SPEC['管轴倾角deg']:.1f}°；
  半径 R≈{SPEC['圆管半径']:.4f}（由俯视末端圆口 {SPEC['俯视末端圆口']:.4f} 反解）。
- 根部有一片**叶形 / 水滴形 U 形铸接片**贴在壶身右侧，带倒圆边；
  正视表现为一条内凹弧，俯视表现为宽根三角楔（根 z 跨度 {SPEC['俯视根z跨度']:.4f}）。
- 末端由**固定斜切平面**切断，圆唇 + 内孔；因口面倾斜，
  正视看到压扁椭圆（短轴 {SPEC['正视斜口短轴']:.4f}），俯视看到近正圆（{SPEC['俯视末端圆口']:.4f}），
  压缩比 {SPEC['斜切压缩比']:.3f}。

**这解释了之前「楔形 / 折线尖顶」的来源**：正视图的折线尖顶是铸接片与圆管的交线投影，
下缘陡斜线是圆管下母线；俯视的宽根三角楔是铸接片投影，不是锥形嘴。
我们此前用椭圆锥台 / 八边形楔块去拟合正视图轮廓，是**把投影当成了形体**。

## 3. 关键量测（模型单位，身高 3.0 / 半宽 1.92）

| 项 | 值 |
|---|---|
| 壶身右缘 x | {SPEC['壶身右缘x']:.3f} |
| 末端中心 (x, y) | {SPEC['末端x']:.3f}, {SPEC['末端中心y']:.4f} |
| 上缘尖顶 (x, y) | {SPEC['上缘尖顶x']:.4f}, {SPEC['上缘尖顶y']:.4f} |
| 上缘左 / 右段斜率 | {SPEC['上缘左段斜率']:+.4f} / {SPEC['上缘右段斜率']:+.4f} |
| 下缘斜率 | {SPEC['下缘斜率']:.4f} |
| 正视斜口短轴 | {SPEC['正视斜口短轴']:.4f} |
| 俯视末端圆口 / 根 z 跨度 | {SPEC['俯视末端圆口']:.4f} / {SPEC['俯视根z跨度']:.4f} |
| 根部内凹 上 / 下 | 0.090 / 0.230 |

## 4. 与当前 v3.4 的差异（要改的是断面气质，不是数值）

1. 当前：八边形硬棱断面楔块 → 实物：光滑圆管。
2. 当前：无独立铸接片 → 实物：叶形 U 形铸接片（正视内凹弧、俯视宽根）。
3. 当前：末端压扁椭圆断面 → 实物：圆管被固定斜切平面切断。
4. **保留**：`spoutUp/spoutDn` 实测折线、根部内凹弧、末端尺寸 —— 它们是 T18 的 20 项轮廓约束
   （最大偏差 0.0024 / 平均 0.0004），改形体后仍作为验收判据。

## 5. 待确认

1. 是否按「斜圆管 + 叶形 U 形铸接片 + 斜切圆口」重建壶嘴？
2. 铸接片厚度 / 倒圆、斜切口角度，是否允许按立体线框图做工程折中？
   （无实物剖面数据，无法逐点实测）

## 6. 如实保留

- 立体线框图是透视/轴测投影，母线在屏幕上不严格平行，倾角 {SPEC['管轴倾角deg']:.1f}° 是由
  正交三视图端点反解的**工程近似**，不是相机标定后的真实角度。
- 铸接片的精确曲率、厚度、倒圆只有立体线框可判读，无环绕数据；斜切平面角度同理。
- 本轮未动 3D，T1–T19 状态不变（`verified-teapot-v3.4`）。
'''
(ROOT/'docs/壶嘴细节规格_待确认.md').write_text(md,encoding='utf-8')
print('→ docs/壶嘴细节规格_待确认.md / assets/壶嘴细节规格.json')
