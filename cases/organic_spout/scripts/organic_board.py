# -*- coding: utf-8 -*-
"""v4.4 · 原生壶嘴前后对照板：独立 Part 9 ↔ 器身线网形变 + F2 参考放大 + 位移场读数"""
import json,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(p):return json.load(open(p,encoding="utf-8"))
G3=J(A+"/spout_geom.json");G4=J(A+"/organic_geom.json")
S4=J(A+"/organic_spec.json");M=J(A+"/organic_measure.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
W,H=1540,1120;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(115,112,104);ACC=(168,72,47);GRN=(58,96,122)
d.text((W/2,26),"壶体原生壶嘴 · 前后对照",font=f(30),fill=INK,anchor="mm")
d.text((W/2,62),"F2 轴测放大：器身经纬网格线连续弯入壶嘴，根部叶形轮廓是器身线网自身的边界，没有接缝",font=f(16),fill=SUB,anchor="mm")
CW,CH=470,420;Y0=100
def draw(ox,tag,col,g,ids,scale,frame=None):
    d.rectangle([ox,Y0,ox+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+22),tag,font=f(17),fill=col,anchor="mm")
    V=np.array(g["verts"],float);E=g["edges"];dep=V[:,2];da,db=dep.min(),dep.max()
    # 取关注分件的边集
    keep=set()
    for q in g["parts"]:
        if q["id"] in ids:keep.update(range(q["v_off"],q["v_off"]+q["V"]))
    E=[[a,b] for a,b in E if a in keep or b in keep]
    # 取景中心由关注顶点包围盒（原生壶嘴只画器身右上区）
    pts=V[sorted(keep)]
    if frame is not None:ccx,ccy=frame
    else:ccx=float(pts[:,0].mean());ccy=float(pts[:,1].mean())
    cx=ox+CW/2-ccx*scale;cy=Y0+CH/2+ccy*scale
    for li in range(5):
        c=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in E:
            dd=(dep[a]+dep[b])/2
            if min(4,int((dd-da)/(db-da+1e-12)*5))!=li:continue
            p1=(cx+V[a,0]*scale,cy-V[a,1]*scale);p2=(cx+V[b,0]*scale,cy-V[b,1]*scale)
            if ox<=p1[0]<=ox+CW and ox<=p2[0]<=ox+CW and Y0<=p1[1]<=Y0+CH and Y0<=p2[1]<=Y0+CH:
                d.line([p1,p2],fill=c)
draw(30,"v4.3 独立 Part 9（有接缝、装配界面）",ACC,G3,{1,9},700,frame=(1.09,1.10))
draw(530,"v4.4 器身线网局部形变（原生）",GRN,G4,{1},700,frame=(1.05,1.12))
ref=Image.open(A+"/参考_F2轴测壶嘴放大.png").convert("RGB");ref.thumbnail((CW-20,CH-50))
d.rectangle([1030,Y0,1030+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
d.text((1030+CW/2,Y0+22),"参考 · F2 轴测壶嘴放大",font=f(17),fill=INK,anchor="mm")
im.paste(ref,(1030+(CW-ref.width)//2,Y0+36))
# 位移场读数区
y=Y0+CH+30
d.text((30,y),"原生位移场读数（由成品网格重算）",font=f(21),fill=INK)
OF=S4["structure"]["organic_field"];ORG=S4["structure"]["organic"]
items=[("分件数","9 → 8（无 id=9）"),("Σχ","14 → 12"),
       ("位移顶点 / 窗外顶点","%d / %d"%(OF["moved_vertices"],OF["outside_vertices"])),
       ("口沿与器身共边",str(OF["shared_edges"])),
       ("窗外与 v4.3 逐值差","%.2e"%OF["window_v43_diff"]),
       ("位移场相邻差 max / p95","%.4f / %.4f"%(OF["step_max"],OF["step_p95"])),
       ("口径收细 ρ0 / F2 佐证","%.3f / %.3f"%(ORG["rho0"],ORG["f2_ratio"])),
       ("抬升方向 / A / δ / 唇","%.2f° / %.2f / %.3f / +%.0f%%"%(
         58.65,ORG["amp"],ORG["depth"],ORG["lip"]*100))]
for i,(n,v) in enumerate(items):
    col=(i//4)*470;row=i%4
    d.text((30+col,y+38+row*36),n,font=f(15),fill=SUB)
    d.text((30+col+240,y+38+row*36),v,font=f(15),fill=GRN if i!=4 else ACC)
# 口径折线（F2 形态级）
py=y+210;PX,PW,PH=30,880,180
d.rectangle([PX,py,PX+PW,py+PH],fill=(251,249,242),outline=(217,210,192))
rows=M["f2_axis_caliber"]["rows"];ws=[q[1] for q in rows if q[1]];mx=max(ws)
def xy(t,w):return (PX+40+t*(PW-70),py+PH-20-w/mx*(PH-44))
for i in range(len(rows)-1):
    a,b=rows[i],rows[i+1]
    if a[1] and b[1]:d.line([xy(*a),xy(*b)],fill=GRN,width=3)
d.text((PX+50,py+8),"F2 管身口径沿轴单调收细（斜率 %.2f px/t，下降步 %d/%d；%s）"%(
  M["f2_axis_caliber"]["slope_px_per_t"],M["f2_axis_caliber"]["down_steps"],
  M["f2_axis_caliber"]["step_n"],M["f2_axis_caliber"]["caliber"]),font=f(13),fill=SUB)
d.text((30,H-34),"PROVISIONAL：线网形变不含独立管壳截面闭合 ｜ 口内为折返面非通水开口 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成",font=f(15),fill=ACC)
OUT=A+"/铸铁壶_原生壶嘴_前后对照板.png";im.save(OUT,"PNG",optimize=True)
print("ORGANIC_BOARD",OUT,os.path.getsize(OUT),"bytes")
