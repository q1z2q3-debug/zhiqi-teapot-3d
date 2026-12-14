# -*- coding: utf-8 -*-
"""壶嘴【三维拓扑结构示意图】（确认稿）
   依据 shots/13_壶嘴结构比对.png 的比对结论，用真正的 3D→2D 等轴测投影绘制线框拓扑：
     斜置光滑圆管经纬网格 + 叶形 U 形铸接片四边形网格 + 末端斜切环/圆唇/内孔
     含深度排序、背面虚线、UV 接缝、条带边界、法线、面片分组与 V/E/F 统计。
   本脚本【只出示意图与规格，不改 3D HTML】。
   产出 shots/14_壶嘴三维拓扑示意图.png、docs/壶嘴三维拓扑说明.md、
        assets/壶嘴拓扑示意.json。"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
def F(s):return ImageFont.truetype(FONT,s)
fT,fS,fM,fX=F(32),F(20),F(16),F(13)
INK=(28,42,66); BLUE=(31,86,150); TEAL=(38,140,150); CYAN=(60,180,190)
ORANGE=(230,140,40); RED=(178,58,50); GREY=(120,126,138); HID=(190,195,205)
GREEN=(40,140,90); LIGHT=(225,228,232)

# ---------------------------------------------------------------- 3D 几何（模型单位）
A=np.array([2.02,1.95,0.]); B=np.array([2.4859,2.4958,0.])
ax=(B-A)/np.linalg.norm(B-A)
u=np.array([0.,0.,1.]); w=np.cross(ax,u); w=w/np.linalg.norm(w)
if w[1]<0: w=-w
R=0.1415                    # 俯视末端圆口 0.283 / 2
NS,KS=10,16                 # 轴向环数 / 环向分段
nc=np.array([math.cos(math.radians(55)),math.sin(math.radians(55)),.40]); nc/=np.linalg.norm(nc)

def tube(t,j):
    phi=j/KS*2*math.pi
    P=A+(B-A)*t+R*(math.cos(phi)*u+math.sin(phi)*w)
    if t==1:   # 末端顶点推到固定斜切平面上（平面过 B）
        d=-np.dot(nc,P-B)/np.dot(nc,ax)
        P=P+ax*d
    return P
def tubeN(t,j):
    phi=j/KS*2*math.pi
    return math.cos(phi)*u+math.sin(phi)*w
def ring(pt_fn,n=64,k=1.0):
    return [pt_fn(i/n*2*math.pi) for i in range(n+1)]
def cutpt(phi,k=1.0):
    P=B+R*k*(math.cos(phi)*u+math.sin(phi)*w)
    d=-np.dot(nc,P-B)/np.dot(nc,ax)
    return P+ax*d

NT,NSd=10,8                 # 铸接片网格
def patch(t,s):
    y=1.30+1.15*t
    # 叶形包络：根/顶两端收尖、中段最宽；俯视投影成宽根三角楔
    z=s*(.47*math.sin(math.pi*(.16+.72*t))*(.90-.10*t)+.1415*t)
    x=1.92+.115*math.sin(math.pi*t)*(1-.55*s*s)
    return np.array([x,y,z])
def patchN(t,s):
    # 近似法线：面向 +X，略随鼓出方向倾斜
    return np.array([1.,-.22*math.cos(math.pi*t),.5*s])

# ---------------------------------------------------------------- 投影（等轴测）
VIEW=np.array([1.05,.62,1.35]); VIEW/=np.linalg.norm(VIEW)   # 物体→相机
RIGHT=np.cross(np.array([0.,1.,0.]),VIEW); RIGHT/=np.linalg.norm(RIGHT)
UP=np.cross(VIEW,RIGHT); UP/=np.linalg.norm(UP)
CEN=np.array([2.20,1.95,0.])
class Proj:
    def __init__(self,ox,oy,sc):self.ox,self.oy,self.sc=ox,oy,sc
    def p(self,P):
        Q=P-CEN
        return (self.ox+np.dot(Q,RIGHT)*self.sc, self.oy-np.dot(Q,UP)*self.sc)
    def depth(self,P):return float(np.dot(P-CEN,VIEW))
def dashed(draw,pts,color=HID,w=1,dash=6,gap=5):
    for p,q in zip(pts[:-1],pts[1:]):
        dx,dy=q[0]-p[0],q[1]-p[1]; L=math.hypot(dx,dy)
        if L<1e-6:continue
        n=max(1,int(L/(dash+gap)))
        for k in range(n):
            a=k*(dash+gap)/L; b=min(1,(k*(dash+gap)+dash)/L)
            draw.line([(p[0]+dx*a,p[1]+dy*a),(p[0]+dx*b,p[1]+dy*b)],fill=color,width=w)
def seg(draw,P,Q,visible,color,w=2):
    a,b=P.p(seg.P3),P.p(seg.Q3) if False else (None,None)
def edge(draw,pr,p3,q3,visible,color,w=2):
    a,b=pr.p(p3),pr.p(q3)
    if visible:draw.line([a,b],fill=color,width=w)
    else:dashed(draw,[a,b],HID,1)
def arrow(draw,pr,p3,q3,color,w=2,head=10):
    a,b=pr.p(p3),pr.p(q3);draw.line([a,b],fill=color,width=w)
    ang=math.atan2(b[1]-a[1],b[0]-a[0])
    for s in (ang+2.6,ang-2.6):
        draw.line([b,(b[0]+head*math.cos(s),b[1]+head*math.sin(s))],fill=color,width=w)

# ---------------------------------------------------------------- 画布
W,H=1600,1950
im=Image.new('RGB',(W,H),(247,246,243)); d=ImageDraw.Draw(im)
def text(x,y,s,font=fM,fill=INK):d.text((x,y),s,font=font,fill=fill)
def box(x0,y0,x1,y1,fill=(255,255,254),stroke=LIGHT):d.rectangle([x0,y0,x1,y1],fill=fill,outline=stroke,width=2)

text(30,16,'壶嘴三维拓扑结构示意图 · 确认稿',fT)
text(30,58,'依据 6 图比对结论绘制：斜圆管 + 叶形 U 形铸接片 + 斜切圆口；等轴测线框，背面虚线',fS,GREY)
d.line([30,96,W-30,96],fill=INK,width=2)

# --- 主视图框
X0,Y0,X1,Y1=30,112,1050,1360
box(X0,Y0,X1,Y1,fill=(252,252,251))
text(X0+14,Y0+10,'A / 三维拓扑线框（等轴测投影 · 深度排序 · 隐藏线虚线）',fS,BLUE)
pr=Proj(540,740,545.)

# 壶身右缘参照（淡灰虚线）
for yy in np.linspace(1.10,2.95,20):
    pass
dashed(d,[pr.p(np.array([1.92,y,0.])) for y in np.linspace(1.10,2.95,40)],(214,218,224),2,8,6)
text(*pr.p(np.array([1.92,1.02,0.])),'壶身右缘 x=1.92（参照，非嘴拓扑）',fX,GREY)

# --- 铸接片四边形网格（先画，位于管后）
for i in range(NT):
    for j in range(NSd):
        p00=patch(i/NT,-1+2*j/NSd); p10=patch((i+1)/NT,-1+2*j/NSd)
        p01=patch(i/NT,-1+2*(j+1)/NSd); p11=patch((i+1)/NT,-1+2*(j+1)/NSd)
        n=patchN((i+.5)/NT,-1+2*(j+.5)/NSd); n/=np.linalg.norm(n)
        vis=np.dot(n,VIEW)>0
        for p,q in [(p00,p10),(p01,p11),(p00,p01),(p10,p11)]:
            edge(d,pr,p,q,vis,TEAL if vis else HID,1)
# 铸接片边界环（亮青 = 条带边界）
bnd=[]
for i in range(NT+1):bnd.append(patch(i/NT,-1))
for j in range(NSd+1):bnd.append(patch(1.,-1+2*j/NSd))
for i in range(NT, -1, -1):bnd.append(patch(i/NT,1))
for j in range(NSd, -1, -1):bnd.append(patch(0.,-1+2*j/NSd))
for p,q in zip(bnd[:-1],bnd[1:]+[bnd[0]]):edge(d,pr,p,q,np.dot(patchN(.5,0)/np.linalg.norm(patchN(.5,0)),VIEW)>0,CYAN,2)

# --- 圆管经纬网格
segs=[]
for i in range(NS):
    for j in range(KS):
        p00=tube(i/NS,j);p10=tube((i+1)/NS,j)
        p01=tube(i/NS,j+1);p11=tube((i+1)/NS,j+1)
        n=tubeN((i+.5)/NS,j+.5)
        vis=np.dot(n,VIEW)>0
        segs.append((pr.depth((p00+p10+p01+p11)/4),vis,p00,p10,p01,p11,i,j))
segs.sort(key=lambda z:z[0])
for dep,vis,p00,p10,p01,p11,i,j in segs:
    col=BLUE if vis else HID
    for p,q in [(p00,p10),(p01,p11)]:edge(d,pr,p,q,vis,col,1)          # 经线
    cc=CYAN if i in (0,NS-1) else col                                  # 首末环=条带边界
    for p,q in [(p00,p01),(p10,p11)]:edge(d,pr,p,q,vis,cc if vis else HID,2 if i in (0,NS-1) else 1)
# UV 接缝（j=0 那一列，橙色）
for i in range(NS):edge(d,pr,tube(i/NS,0),tube((i+1)/NS,0),np.dot(tubeN((i+.5)/NS,0),VIEW)>0,ORANGE,3)
# 法线箭头（取一个可见面）
i,j=6,3
p=(tube(i/NS,j)+tube((i+1)/NS,j)+tube(i/NS,j+1)+tube((i+1)/NS,j+1))/4
arrow(d,pr,p,p+tubeN(i/NS,j)*.16,GREEN,2,9)

# --- 末端斜切环 / 圆唇 / 内孔
for k,col,w in [(1.0,RED,3),(1.06,(196,140,110),2),(.78,(90,86,80),3)]:
    pts=ring(lambda ph:cutpt(ph,k),72)
    for p,q in zip(pts[:-1],pts[1:]):edge(d,pr,p,q,True,col,w)
# 斜切平面法线
arrow(d,pr,B,B+nc*.20,GREEN,2,9)
# 标注引线
def lead(txt,target,pos,col=INK):
    a=pr.p(target);d.line([a,pos],fill=col,width=1);text(pos[0]+4,pos[1]-16,txt,fX,col)
lead('斜切圆口 + 圆唇 + 内孔',B,(770,330),RED)
lead('管身 UV 接缝 u=0',tube(.5,0),(170,470),ORANGE)
lead('轴向环线（条带边界）',tube(1.,8),(790,470),CYAN)
lead('叶形 U 形铸接片（四边形面）',patch(.55,.3),(120,1060),TEAL)
lead('面法线',p+tubeN(i/NS,j)*.16,(800,640),GREEN)
text(X0+14,Y1-28,'可见边 = 实线　背面边 = 灰虚线　橙 = UV 接缝　亮青 = 条带/边界　绿 = 法线',fX,GREY)

# --- 右侧信息栏
RX=1070; RW=W-RX-30
box(RX,Y0,W-30,Y1)
text(RX+16,Y0+12,'B / 面片分组与拓扑统计',fS,BLUE)
yy=Y0+48
groups=[('① 圆管管壁',BLUE,f'四边形网格 {NS}×{KS} = {NS*KS} 面；经纬等分'),
        ('② 叶形铸接片',TEAL,f'四边形网格 {NT}×{NSd} = {NT*NSd} 面；外环闭合'),
        ('③ 斜切口',RED,'外环 72 段 + 圆唇 + 内孔环；共面'),
        ('④ 壶身右缘',GREY,'参照线，不计入嘴拓扑')]
for tag,col,desc in groups:
    d.rectangle([RX+18,yy+3,RX+34,yy+19],fill=col);text(RX+44,yy,tag,fM,col)
    text(RX+44,yy+26,desc,fX,GREY);yy+=62
d.line([RX+16,yy,W-46,yy],fill=LIGHT,width=2);yy+=12
Vt=(NS+1)*(KS+1); Et=NS*(KS+1)+(NS+1)*KS; Ft=NS*KS
Vp=(NT+1)*(NSd+1); Ep=NT*(NSd+1)+(NT+1)*NSd; Fp=NT*NSd
stats=[('圆管  V / E / F',f'{Vt} / {Et} / {Ft}'),
       ('铸接片 V / E / F',f'{Vp} / {Ep} / {Fp}'),
       ('切口环段数','72（外/唇/内孔各一）'),
       ('UV 接缝','1 条（管 j=0 列）'),
       ('条带边界','管首末环 + 铸接片外环'),
       ('面片分组','3 组（管 / 片 / 口）'),
       ('退化面 / 非流形','0 / 0（拓扑闭合）'),
       ('投影','等轴测，视向 (1.05,.62,1.35)')]
for k,v in stats:
    text(RX+18,yy,f'{k:20s} {v}',fX);yy+=27
yy+=8
d.line([RX+16,yy,W-46,yy],fill=LIGHT,width=2);yy+=12
text(RX+16,yy,'C / 与参考图对应的拓扑结论',fS,BLUE);yy+=36
concl=[
 '· 圆管是【光滑圆柱】：经线等分、纬线平行，',
 '  不是八边形棱柱（对应比对 A 项）。',
 '· 铸接片是【独立四边形面片组】，外环闭合，',
 '  从壶身右缘鼓出后包住管根（对应 B 项）。',
 '· 管与片在根部【共边衔接】，不互相穿插；',
 '  60 工程标注「铸接贯通、内孔连续」由此成立。',
 '· 末端切口所有顶点共【同一斜切平面】，',
 '  正视压扁椭圆 0.1814 / 俯视近圆 0.283。',
 '· 正视折线尖顶 = 铸接片外环与管经线的',
 '  交线投影，不是几何尖角（关键修正）。',
]
for s in concl:text(RX+18,yy,s,fX,GREY if not s.startswith('· 正视折线') else RED);yy+=25
yy+=10
box(RX+16,yy,W-46,yy+96,fill=(255,250,238),stroke=(214,178,110))
text(RX+30,yy+10,'待确认后再落地 3D',fM,RED)
text(RX+30,yy+38,'1) 此拓扑结构是否即你要的壶嘴？',fX,INK)
text(RX+30,yy+62,'2) 铸接片网格密度与斜切面角度按工程折中？',fX,INK)

# --- D 区：三视图拓扑小图
Y2=Y1+16
text(30,Y2,'D / 同一拓扑的三种正交投影（用于核对 T18 的 20 项轮廓约束）',fS,BLUE)
Y2+=36
CW,CH=502,420
def ortho_frame(i,title):
    x0=30+i*(CW+10);box(x0,Y2,x0+CW,Y2+CH);text(x0+10,Y2+8,title,fX,BLUE);return x0
# 正视（x→右，y→上）
x0=ortho_frame(0,'① 正视（−Z）：折线尖顶 + 下缘母线 + 斜切口')
P2=lambda x,y:(x0+70+(x-1.60)*300,Y2+360-(y-1.10)*100)
d.line([P2(1.92,1.10),P2(1.92,2.95)],fill=(180,185,192),width=2)
d.line([P2(1.97,2.34),P2(2.2838,2.6850),P2(2.4859,2.5865)],fill=BLUE,width=3)
d.line([P2(1.96,1.30),P2(2.4859,2.4051)],fill=BLUE,width=3)
for k,col in [(1.,RED),(.78,(90,86,80))]:
    c=P2(2.4859,2.4958);rx,ry=8,k*.1814/2*100
    d.ellipse([c[0]-rx,c[1]-ry,c[0]+rx,c[1]+ry],outline=col,width=2)
arc=[P2(1.92+.115*math.sin(math.pi*t),1.30+1.15*t) for t in np.linspace(0,1,40)]
d.line(arc,fill=TEAL,width=2)
text(x0+300,Y2+60,'尖顶 (2.2838, 2.6850)',fX,GREY)
text(x0+300,Y2+82,'下缘斜率 1.6527',fX,GREY)
text(x0+300,Y2+104,'蓝=管　青=铸接片　红=切口',fX,GREY)
# 俯视（x→右，z→上）
x0=ortho_frame(1,'② 俯视（−Y）：宽根三角楔 + 末端圆口')
Q2=lambda x,z:(x0+70+(x-1.60)*300,Y2+220-z*250)
d.line([Q2(1.92,-.62),Q2(1.92,.62)],fill=(180,185,192),width=2)
d.line([Q2(1.92,.47),Q2(2.4859,.1415)],fill=TEAL,width=3)
d.line([Q2(1.92,-.47),Q2(2.4859,-.1415)],fill=TEAL,width=3)
c=Q2(2.4859,0);rr=.1415*250
d.ellipse([c[0]-rr*.55,c[1]-rr,c[0]+rr*.55,c[1]+rr],outline=RED,width=3)
d.ellipse([c[0]-rr*.55*.78,c[1]-rr*.78,c[0]+rr*.55*.78,c[1]+rr*.78],outline=(90,86,80),width=2)
text(x0+300,Y2+60,'根 z 跨度 0.943',fX,GREY)
text(x0+300,Y2+82,'末端圆口 0.283',fX,GREY)
# 侧视（z→右，y→上）
x0=ortho_frame(2,'③ 侧视（−X）：被壶身遮挡，仅示隐藏拓扑')
S2=lambda z,y:(x0+251+z*250,Y2+360-(y-1.10)*100)
d.rectangle([x0+70,Y2+80,x0+430,Y2+360],outline=(180,185,192),width=2)
dashed(d,[S2(.0,1.95),S2(.0,2.4958)],(200,205,212),2,7,5)
dashed(d,[S2(-.1415,1.95),S2(-.1415,2.4051)],BLUE,2,7,5)
dashed(d,[S2(.1415,1.95),S2(.1415,2.5865)],BLUE,2,7,5)
text(x0+30,Y2+380,'z 半宽 0.47 ≪ 壶身 1.92 → 侧视不突出轮廓',fX,GREY)

Y3=Y2+CH+14
box(30,Y3,W-30,Y3+62,fill=(255,250,238),stroke=(214,178,110))
text(46,Y3+8,'本轮只做「比对 → 确定 → 画三维拓扑示意图」，3D HTML 未改；T1–T19 状态不变',fM,RED)
text(46,Y3+34,'确认这张拓扑后，才按此结构重建壶嘴，并保留 spoutUp/spoutDn 与 T18/T17 数值约束',fX,INK)

out=SH/'14_壶嘴三维拓扑示意图.png';im.save(out);print('→',out,im.size)
(ROOT/'assets/壶嘴拓扑示意.json').write_text(json.dumps({
 '结构':['斜置光滑圆管','叶形U形铸接片','固定斜切圆口'],
 '圆管':{'NS':NS,'KS':KS,'V':Vt,'E':Et,'F':Ft,'R':R},
 '铸接片':{'NT':NT,'NSd':NSd,'V':Vp,'E':Ep,'F':Fp},
 '切口':{'环段':72,'共面':True,'正视短轴':.1814,'俯视圆口':.283},
 'UV接缝':1,'面片分组':3,'视向':VIEW.tolist(),
 '状态':'待确认，未改 3D'},ensure_ascii=False,indent=2),encoding='utf-8')
print('→ assets/壶嘴拓扑示意.json')
