# -*- coding: utf-8 -*-
"""v4.6 · 用户裁定版对照板：象/形双证 + 四版候选登记 + 冻结契约读数"""
import json,os
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(p):return json.load(open(os.path.join(A,p),encoding="utf-8"))
G=J("ratified_geom.json");SP=J("ratified_spec.json");REF=J("ratified_measure.json")
RUL=J("frozen_ruler.json");CAND=J("candidates.json");G44=J("organic_geom.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
W,H=1560,1010;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(115,112,104);ACC=(168,72,47);GRN=(58,96,122)
d.text((W/2,26),"用户裁定版 · 冻结契约 + 实测口径折线驱动",font=f(30),fill=INK,anchor="mm")
d.text((W/2,60),"对象契约由用户原话裁定，度量契约 FROZEN；唯一变量＝位移场核；被否稿另库并标存疑",font=f(16),fill=SUB,anchor="mm")
# ---------- 双证：渲染态证象 / 线框态证形没漂
CW,CHH=470,430;Y0=92
def wire(ox,tag,col,g,frame,scale=700):
    d.rectangle([ox,Y0,ox+CW,Y0+CHH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+22),tag,font=f(17),fill=col,anchor="mm")
    V=np.array(g["verts"],float);dep=V[:,2];da,db=dep.min(),dep.max()
    keep=set()
    for q in g["parts"]:
        if q["id"]==1:keep.update(range(q["v_off"],q["v_off"]+q["V"]))
    E=[[a,b] for a,b in g["edges"] if a in keep or b in keep]
    ccx,ccy=frame;cx=ox+CW/2-ccx*scale;cy=Y0+CHH/2+ccy*scale
    for li in range(5):
        c=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in E:
            dd=(dep[a]+dep[b])/2
            if min(4,int((dd-da)/(db-da+1e-12)*5))!=li:continue
            p1=(cx+V[a,0]*scale,cy-V[a,1]*scale);p2=(cx+V[b,0]*scale,cy-V[b,1]*scale)
            if ox<=p1[0]<=ox+CW and ox<=p2[0]<=ox+CW and Y0<=p1[1]<=Y0+CHH and Y0<=p2[1]<=Y0+CHH:
                d.line([p1,p2],fill=c)
wire(20,"形证 · v4.4 基线线框（稀疏）",SUB,G44,(1.05,1.12))
wire(510,"形证 · v4.6 实测折线线核",GRN,G,(1.05,1.12))
# 象证：软光栅近似（面填充 + 同色描边），证「线读出圆管相」
def solid(ox):
    d.rectangle([ox,Y0,ox+CW,Y0+CHH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+22),"象证 · 渲染态（折叠面如实显，象未成立）",font=f(17),fill=ACC,anchor="mm")
    V=np.array(G["verts"][:2304],float);FA=[q for q in G["faces"] if all(x<2304 for x in q)]
    ccx,ccy=(1.05,1.12);scale=700
    cx=ox+CW/2-ccx*scale;cy=Y0+CHH/2+ccy*scale
    order=sorted(FA,key=lambda fa:np.mean([V[q][2] for q in fa]))
    for fa in order:
        pts=[(cx+V[q][0]*scale,cy-V[q][1]*scale) for q in fa]
        if not all(ox<=p[0]<=ox+CW and Y0<=p[1]<=Y0+CHH for p in pts):continue
        z=float(np.mean([V[q][2] for q in fa]));sh=int(150+80*(z-V[:,2].min())/(np.ptp(V[:,2])+1e-9))
        c=(sh,int(sh*1.03),int(sh*1.06))
        d.polygon(pts,fill=c);d.line(pts+[pts[0]],fill=c)
solid(1010)
# ---------- 冻结契约 + 证据预算
y=Y0+CHH+24
d.text((20,y),"冻结契约与证据预算（审计 M6 的正面纠偏）",font=f(21),fill=INK)
OF=SP["structure"]["organic_field"];EB=SP["evidence_budget"]
items=[("对象契约",RUL["object_contract"]["verdict"][:22]),
       ("度量契约",RUL["metric_contract"]["caliber"][:26]),
       ("冻结状态",RUL["version"]+" "+RUL["status"]),
       ("实测行数",str(EB["measured_rows"])+" 行（v4.4：1）"),
       ("A 级先验",str(EB["prior_count"])+"（v4.4：5，全改像素反推）"),
       ("锁定项","逐条点名 10 条"),
       ("接缝比",str(SP["closure"]["seam_ratio"])+" ≤ SEAM_MAX 1.35"),
       ("如实留 FAIL","C⁰ 相邻差 0.3279 > 0.25（不改阈值）")]
for i,(n,v) in enumerate(items):
    col=(i//4)*760;row=i%4
    d.text((20+col,y+34+row*32),n,font=f(15),fill=SUB)
    d.text((20+col+170,y+34+row*32),v,font=f(14),fill=ACC if "FAIL" in n else GRN)
# ---------- 候选登记
y2=y+34+4*32+18
d.text((20,y2),"四版候选登记：被否稿不销毁，另库另存并标存疑（不写作升级史）",font=f(20),fill=INK)
hdr=["ID","版本","断言","状态","否决/保留理由"]
xs=[20,80,180,620,880]
for i,h in enumerate(hdr):d.text((xs[i],y2+32),h,font=f(15),fill=SUB)
for j,q in enumerate(CAND["entries"]):
    yy=y2+56+j*32
    vals=[q["id"],q["ver"],q["claim"][:26],q["status"],q["reason"][:44]]
    for i,v in enumerate(vals):
        d.text((xs[i],yy),v,font=f(14),fill=GRN if q["id"]=="E" else (ACC if q["status"]=="被否" else INK))
# 底部
d.text((20,H-40),"PROVISIONAL：对象/度量契约已解冻，形制判定未恢复 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成",font=f(16),fill=ACC)
OUT=A+"/铸铁壶_用户裁定版_双证与候选登记.png";im.save(OUT,"PNG",optimize=True)
print("RATIFIED_BOARD",OUT,os.path.getsize(OUT),"bytes")
