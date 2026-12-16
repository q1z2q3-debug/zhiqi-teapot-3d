# -*- coding: utf-8 -*-
"""v4.3 · 壶嘴口径尺子纠错对照板：v4.2 伪渐扩 ↔ v4.3 梭形 + 参考放大 + 口径折线"""
import json,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));P=os.path.join(ROOT,"cases","position_form","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
G2=J(P+"/position_geom.json");S2=J(P+"/position_spec.json")["structure"]["spout"]
G3=J(A+"/spout_geom.json");S3=J(A+"/spout_spec.json")["structure"]["spout"]
M=J(A+"/spout_measure.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
W,H=1540,1120;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(115,112,104);ACC=(168,72,47);GRN=(58,96,122)
d.text((W/2,26),"壶嘴口径尺子纠错 · 前后对照",font=f(30),fill=INK,anchor="mm")
d.text((W/2,62),"水平行宽是斜管扫掠截宽，不是垂直于轴线的口径；v4.2 由伪读数 ×4.73 做成渐扩喇叭",font=f(16),fill=SUB,anchor="mm")
# ---------- 上排：三个模型壶嘴特写（同一边集按 ROI 放大）
CW,CH=470,420;Y0=100
def part_verts(g,pid=9):
    q=[p for p in g["parts"] if p["id"]==pid][0]
    return np.array(g["verts"][q["v_off"]:q["v_off"]+q["V"]],float)
def edges_of(g,pid=9):
    q=[p for p in g["parts"] if p["id"]==pid][0]
    lo,hi=q["v_off"],q["v_off"]+q["V"]
    return [[a-lo,b-lo] for a,b in g["edges"] if lo<=a<hi and lo<=b<hi]
def draw_spout(ox,tag,col,g,scale):
    d.rectangle([ox,Y0,ox+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+22),tag,font=f(17),fill=col,anchor="mm")
    V=part_verts(g);E=edges_of(g);dep=V[:,2];da,db=dep.min(),dep.max()
    cx=ox+CW/2-float(V[:,0].mean())*scale
    cy=Y0+CH/2+float(V[:,1].mean())*scale
    for li in range(5):
        c=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in E:
            dd=(dep[a]+dep[b])/2
            if min(4,int((dd-da)/(db-da+1e-12)*5))!=li:continue
            p1=(cx+V[a,0]*scale,cy-V[a,1]*scale);p2=(cx+V[b,0]*scale,cy-V[b,1]*scale)
            if ox<=p1[0]<=ox+CW and ox<=p2[0]<=ox+CW and Y0<=p1[1]<=Y0+CH and Y0<=p2[1]<=Y0+CH:
                d.line([p1,p2],fill=c)
draw_spout(30,"v4.2 伪渐扩喇叭（口 > 根）",ACC,G2,560)
draw_spout(530,"v4.3 梭形（根收尖→峰→口收敛）",GRN,G3,560)
# 参考放大图缩入第三格
ref=Image.open(A+"/参考_F4挂环与壶嘴放大.png").convert("RGB")
ref.thumbnail((CW-20,CH-50))
d.rectangle([1030,Y0,1030+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
d.text((1030+CW/2,Y0+22),"参考 · F4 挂环与壶嘴放大",font=f(17),fill=INK,anchor="mm")
im.paste(ref,(1030+(CW-ref.width)//2,Y0+36))
# ---------- 中排：口径折线图
y=Y0+CH+30
d.text((30,y),"沿轴线法向口径折线（原 px，18 点只作线性插值）",font=f(21),fill=INK)
PX,PW,PH=30,880,230
d.rectangle([PX,y+34,PX+PW,y+34+PH],fill=(251,249,242),outline=(217,210,192))
rows=M["main"]["rows"]
mx=max(q[1] for q in rows if q[1])
def xy(t,w):return (PX+40+t*(PW-70),y+34+PH-24-w/mx*(PH-50))
for i in range(len(rows)-1):
    a,b=rows[i],rows[i+1]
    if a[1] and b[1]:d.line([xy(*a),xy(*b)],fill=GRN,width=3)
for t,w in rows:
    if w:d.ellipse([xy(t,w)[0]-3,xy(t,w)[1]-3,xy(t,w)[0]+3,xy(t,w)[1]+3],fill=GRN)
# v4.2 伪读数水平行宽折线（不同对象，虚线感 + 标注 NOT_COMPARABLE）
fk=list(reversed(M["fake_v42"]["rows"]));fm=max(q[1] for q in fk)
def xy2(i,w):return (PX+40+(i/8)*(PW-70),y+34+PH-24-w/fm*(PH-50))
for i in range(len(fk)-1):d.line([xy2(i,fk[i][1]),xy2(i+1,fk[i+1][1])],fill=ACC,width=2)
d.text((PX+PW-340,y+50),"蓝：法向口径（真）｜红：水平行宽（伪，行序等距示意）",font=f(14),fill=INK)
d.text((PX+50,y+34+PH-16),"根尖",font=f(13),fill=SUB)
d.text((PX+PW-100,y+34+PH-16),"口",font=f(13),fill=SUB)
# 读数栏
RX=950;ry=y+40
items=[("F4 根→峰→口","32.0 → 68.7 → 47.0 px"),("峰→口收敛","×0.684"),
       ("F1 峰→口收敛","×0.676（差 0.008）"),("归一后曲线差","p50 5.00 / p95 8.26 px"),
       ("v4.2 伪读数","×4.73 渐扩 → 撤出"),("v4.3 实际","根→口 ×1.469、口部收敛"),
       ("跨图佐证","峰位 t=.75 / .70 一致")]
for i,(n,v) in enumerate(items):
    d.text((RX,ry+i*32),n,font=f(15),fill=SUB)
    d.text((RX+180,ry+i*32),v,font=f(15),fill=GRN if i!=4 else ACC)
# 底部
d.text((30,H-34),"PROVISIONAL：形制判定未恢复 ｜ t=0 根尖锚点为构造值 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成",font=f(15),fill=ACC)
OUT=A+"/铸铁壶_壶嘴口径_前后对照板.png";im.save(OUT,"PNG",optimize=True)
print("SPOUT_BOARD",OUT,os.path.getsize(OUT),"bytes")
