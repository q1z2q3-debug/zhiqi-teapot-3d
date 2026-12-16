# -*- coding: utf-8 -*-
"""v4.2 · 前后对照板：v4.1（位置外移 + 渐缩嘴）↔ v4.2（中心复位 + 渐扩喇叭）"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));FX=os.path.join(ROOT,"cases","form_fix","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
G1=J(FX+"/form_geom.json");S1=J(FX+"/form_spec.json")["structure"]
G2=J(A+"/position_geom.json");S2=J(A+"/position_spec.json")
PM=J(A+"/position_measure.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
W,H=1500,1080;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(115,112,104);ACC=(168,72,47);GRN=(58,96,122)
d.text((W/2,26),"手把位置与壶嘴形制 · 前后对照",font=f(30),fill=INK,anchor="mm")
d.text((W/2,62),"两版同一套圆角方形器身与分段剖面；只换装配中心、拱包络、壶嘴锥度、藤编贴附",font=f(16),fill=SUB,anchor="mm")
SCL=185;CW,CH=690,660;Y0=100
def draw(g,ox,tag,col,xear,loopout):
    d.rectangle([ox,Y0,ox+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+22),tag,font=f(19),fill=col,anchor="mm")
    V=np.asarray(g["verts"],float);E=g["edges"]
    cx=ox+CW/2;cy=Y0+CH*0.86
    dep=V[:,2];da,db=dep.min(),dep.max()
    for li in range(5):
        c=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in E:
            dd=(dep[a]+dep[b])/2
            if min(4,int((dd-da)/(db-da+1e-12)*5))!=li:continue
            p1=(cx+V[a,0]*SCL,cy-V[a,1]*SCL);p2=(cx+V[b,0]*SCL,cy-V[b,1]*SCL)
            if ox<=p1[0]<=ox+CW and ox<=p2[0]<=ox+CW and Y0<=p1[1]<=Y0+CH and Y0<=p2[1]<=Y0+CH:
                d.line([p1,p2],fill=c)
    # 装配中心竖线（虚线感）
    for sgn in (-1,1):
        x=cx+sgn*xear*SCL
        d.line([(x,Y0+CH*.30),(x,Y0+CH*.62)],fill=col,width=1)
    d.text((cx,Y0+CH-22),"装配中心 ±%.4f ｜ 挂环外缘 ±%.4f"%(xear,loopout),font=f(14),fill=col,anchor="mm")
draw(G1,30,"v4.1 形制纠错（位置外移 / 渐缩嘴）",ACC,S1["span"],S1["span"])
draw(G2,780,"v4.2 位置与形制升级（中心复位 / 渐扩喇叭）",GRN,
     S2["structure"]["x_ear"],S2["structure"]["loop_outer"])
# 读数对照条
y=Y0+CH+22
rows=[("装配中心 x_ear","±%.4f"%S1["span"],"±%.4f"%S2["structure"]["x_ear"],"内移 %.2f%%"%S2["structure"]["shift_pct"]),
      ("挂环外缘","与中心混用","±%.4f"%S2["structure"]["loop_outer"],"两跨分栏"),
      ("提梁拱","sin(πu)^0.85 幂拱","%d 点实测外缘折线"%len(PM["arch_envelope"]["rows"]),"只作线性插值"),
      ("壶嘴半径 根→口","%.4f → %.4f（×%.2f 渐缩）"%(S1["spout"]["r_root"],S1["spout"]["r_mouth"],S1["spout"]["r_mouth"]/S1["spout"]["r_root"]),
       "%.4f → %.4f（×%.2f 渐扩）"%(S2["structure"]["spout"]["r_root"],S2["structure"]["spout"]["r_mouth"],S2["structure"]["spout"]["expand"]),"方向反错已纠"),
      ("壶嘴截面","固定坐标面","切向正交基 V⊥T","弯曲喇叭 + 外翻唇"),
      ("拱端↔装配点同轴差","0.0000（同轴但整体外移）",
       "%.4f"%S2["structure"]["coax"]["fork_gap"] if "coax" in S2["structure"] else "0.0000","严格锚定")]
d.text((30,y),"读数对照",font=f(20),fill=INK)
for i,(n,v1,v2,note) in enumerate(rows):
    yy=y+34+i*34
    d.text((40,yy),n,font=f(15),fill=SUB)
    d.text((300,yy),v1,font=f(15),fill=ACC)
    d.text((790,yy),v2,font=f(15),fill=GRN)
    d.text((1250,yy),note,font=f(14),fill=INK)
d.text((30,H-36),"PROVISIONAL：形制判定未恢复 ｜ 角度三口径分栏不选真值 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成",font=f(15),fill=ACC)
OUT=A+"/铸铁壶_位置形制_前后对照板.png";im.save(OUT,"PNG",optimize=True)
print("BOARD",OUT,os.path.getsize(OUT),"bytes")
