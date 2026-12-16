# -*- coding: utf-8 -*-
"""莫比乌斯三态 · 能力测试裁决板（判据矩阵 + 三态轴测并置）

核心结论：旧尺子（V/E/F/χ/边界边）三态全同，分不出相位；
真正分态的是边界回路数 / 可定向性 / 相位单值 / 缝定向。
输出 莫比乌斯三态_裁决板.png / mobius_matrix.json
"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
G=json.load(open(os.path.join(A,"mobius_geom.json")));ST=G["states"]
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
W,H=1400,1080;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
d.text((30,16),"线的相位能力测试 · 裁决板",font=f(30),fill=(25,25,25))
d.text((30,58),"单变量只动 twist τ；不规则器皿同为线的多样变化，不需要新曲面本体",font=f(17),fill=(90,88,82))
# ---- 三态轴测小图 ----
YAW,PIT=35*math.pi/180,22*math.pi/180
def rot(V):
    V=np.asarray(V,float);x,y,z=V[:,0],V[:,1],V[:,2];cy,sy=math.cos(YAW),math.sin(YAW);cp,sp=math.cos(PIT),math.sin(PIT)
    X=x*cy+z*sy;Z=-x*sy+z*cy;return np.column_stack([X,y*cp-Z*sp,y*sp+Z*cp])
for i,s in enumerate(ST):
    V=np.array(s["verts"]);R=rot(V);P=R[:,[0,1]];D=R[:,2]
    ox=30+i*460;oy=100;cw,ch=430,330
    d.rectangle([ox,oy,ox+cw,oy+ch],fill=(251,249,242),outline=(217,210,192))
    xa,xb=P[:,0].min(),P[:,0].max();ya,yb=P[:,1].min(),P[:,1].max();sc=min(380/(xb-xa),270/(yb-ya))
    cx,cy=(xa+xb)/2,(ya+yb)/2;da,db=D.min(),D.max()
    def xy(q):return (ox+cw/2+(P[q,0]-cx)*sc,oy+ch/2-(P[q,1]-cy)*sc)
    bk=[[] for _ in range(5)]
    for a,b in s["edges"]:
        li=min(4,int(((D[a]+D[b])/2-da)/(db-da+1e-12)*5));bk[li].append((a,b))
    for li,seg in enumerate(bk):
        col=tuple(int(['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'][li][j:j+2],16) for j in (1,3,5))
        for a,b in seg:d.line([xy(a),xy(b)],fill=col)
    d.text((ox+cw/2,oy+18),s["name"],font=f(18),fill=(168,72,47),anchor="mm")
    d.text((ox+cw/2,oy+ch-14),"边界回路 %d ｜ 可定向 %s"%(s["loops"],"是" if s["orient"] else "否"),font=f(15),fill=(55,55,55),anchor="mm")
# ---- 判据矩阵 ----
y=470;d.line([(30,y),(1370,y)],fill=(220,216,208),width=2)
d.text((30,y+14),"判据矩阵：哪些尺子分得出相位？",font=f(23),fill=(25,25,25))
rows=[("V（顶点）",[s["V"] for s in ST],False),("F（面）",[s["F"] for s in ST],False),
      ("E（边）",[s["E"] for s in ST],False),("χ（欧拉示性数）",[s["chi"] for s in ST],False),
      ("边界边数",[s["BND"] for s in ST],False),("缝闭合残差",[round(s["seam_res"],6) for s in ST],False),
      ("边界回路数",[s["loops"] for s in ST],True),("回路长度",[str(s["loop_sizes"]) for s in ST],True),
      ("可定向性",["是" if s["orient"] else "否" for s in ST],True),
      ("相位单值 cos τ",["%+.0f"%s["cos_tau"] for s in ST],True),
      ("缝定向",["%+d"%s["seam_orient"] for s in ST],True)]
x0,x1,x2=40,420,780
d.rectangle([x0,y+56,1370,y+56+len(rows)*38],fill=(251,249,242),outline=(217,210,192))
for j,name in enumerate(["判据","τ=0 环带","τ=π 莫比乌斯","τ=2π 双扭","分态？"]):
    pass
for ci,xx in enumerate([x0,430,760,1090,1300]):
    txt=["判据","τ=0 环带","τ=π 莫比乌斯","τ=2π 双扭","分态"][ci]
    d.text((xx,y+62),txt,font=f(16),fill=(80,78,72))
d.line([(x0,y+88),(1370,y+88)],fill=(217,210,192))
for i,(name,vals,key) in enumerate(rows):
    yy=y+96+i*38
    col=(168,72,47) if key else (90,88,82)
    d.text((x0,yy),name,font=f(16),fill=col)
    for j,v in enumerate(vals):d.text((430+j*330,yy),str(v),font=f(16),fill=col)
    d.text((1300,yy),"✔ 分态" if key else "✘ 全同",font=f(16),fill=col)
    if i==5:d.line([(x0,yy+26),(1370,yy+26)],fill=(217,210,192),width=1)
yy=y+96+len(rows)*38+16
d.text((30,yy),"裁决：V/E/F/χ/边界边/闭合残差 六项三态全同 → 旧尺子只证工程自洽，不证相位；",font=f(18),fill=(168,72,47))
d.text((30,yy+28),"回路数/可定向/相位单值/缝定向 才分态，全部是线层判据。故能力＝线的相位规则，不是形状堆料。",font=f(18),fill=(45,44,42))
d.text((30,yy+62),"对照：圆＝等分相位推到极致的视觉相；莫比乌斯＝相位走一圈不回原的线。二者同一本体，不同相位规则。",font=f(16),fill=(90,88,82))
OUT=os.path.join(A,"莫比乌斯三态_裁决板.png");im.save(OUT,"PNG",optimize=True)
json.dump(dict(matrix=[dict(name=n,values=v,discriminates=k) for n,v,k in rows],
  verdict="线的相位规则是能力本体；旧拓扑尺子三态全同",
  selfcheck=[G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]]),
  open(os.path.join(A,"mobius_matrix.json"),"w"),ensure_ascii=False,indent=1)
print("MOBIUS_BOARD",OUT,os.path.getsize(OUT),"bytes")
