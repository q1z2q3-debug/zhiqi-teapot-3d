# -*- coding: utf-8 -*-
"""v4.5 · 壶嘴乱套自评审计（只读四版产物，不改网格/阈值/分数/判据）

量化三件事：
 1) 四版壶嘴结论互斥矩阵与连续推翻链
 2) 同一张 F4/F2 图被三把尺子读出三个结论
 3) 判据域变更未获外部签字、A 级先验占比上升（证据反而变少）
输出 spout_audit.json + 对照板 PNG
"""
import json,os,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE))
def J(p):return json.load(open(os.path.join(ROOT,"cases",p),encoding="utf-8"))
def sha(p):return hashlib.sha256(open(os.path.join(ROOT,"cases",p),"rb").read()).hexdigest()[:16]
S41=J("form_fix/assets/form_spec.json");G41=J("form_fix/assets/form_geom.json")
M42=J("position_form/assets/position_measure.json");S42=J("position_form/assets/position_spec.json");G42=J("position_form/assets/position_geom.json")
M43=J("spout_caliber/assets/spout_measure.json");S43=J("spout_caliber/assets/spout_spec.json");G43=J("spout_caliber/assets/spout_geom.json")
M44=J("organic_spout/assets/organic_measure.json");S44=J("organic_spout/assets/organic_spec.json");G44=J("organic_spout/assets/organic_geom.json")
CH=J("audit/assets/criteria_changelog.json")
def s(*ks):
    d=S41
    for k in ks:d=d[k]
    return d
# ------------------------------------------------ 1) 互斥矩阵
V=[
 dict(ver="v4.1",claim="渐缩直圆锥台",r=[s("structure","spout","r_root"),s("structure","spout","r_mouth")],
      ratio=s("structure","spout","r_mouth")/s("structure","spout","r_root"),
      caliber="未量口径；按 60.46° 圆锥台",parts=len(G41["parts"]),chi=G41["chi"],
      check=G41["selfcheck"]["pass_n"],gate="32/32",form="独立 Part 9"),
 dict(ver="v4.2",claim="渐扩弯曲喇叭",r=[S42["structure"]["spout"]["r_root"],S42["structure"]["spout"]["r_mouth"]],
      ratio=S42["structure"]["spout"]["expand"],caliber="F4 水平行暗段宽 15→71px",
      parts=len(G42["parts"]),chi=G42["chi"],check=G42["selfcheck"]["pass_n"],gate="37/37",form="独立 Part 9"),
 dict(ver="v4.3",claim="梭形（根收尖→峰→口收敛）",
      r=[S43["structure"]["spout"]["r_root"],S43["structure"]["spout"]["r_peak"],S43["structure"]["spout"]["r_mouth"]],
      ratio=S43["structure"]["spout"]["real_expand"],
      caliber="F4 沿轴法向 18 点折线（F1 交叉核）",
      parts=len(G43["parts"]),chi=G43["chi"],check=G43["selfcheck"]["pass_n"],gate="32/32",form="独立 Part 9"),
 dict(ver="v4.4",claim="器身线网隆起、单调收细（删独立件）",
      r=[S44["structure"]["organic"]["rho0"],S44["structure"]["organic"]["f2_ratio"]],
      ratio=S44["structure"]["organic"]["rho0"],
      caliber="F2 线网连续性 + F4 收敛段单比值",
      parts=len(G44["parts"]),chi=G44["chi"],check=G44["selfcheck"]["pass_n"],gate="37/37",form="器身同一 Part（位移场）")]
OVER=[dict(by="v4.2",kills="v4.1",reason="P3 壶嘴渐缩方向反",note="结论从 ×0.639 翻到 ×4.739"),
      dict(by="v4.3",kills="v4.2",reason="S1 水平行宽当口径 / S2 渐扩方向反且夸大",note="×4.73 撤出账本，真值 ×1.469"),
      dict(by="v4.4",kills="v4.3",reason="O1 非原生 / O2 梭形假峰",note="删 Part 9、删 t=.75 峰、只剩单比值")]
RULERS=[
 dict(ruler="F4 水平行暗段宽（v4.2）",reading="15→71 px，×4.73",conclusion="渐扩"),
 dict(ruler="F4 沿轴法向 18 点折线（v4.3）",reading="32→68.7→47 px",conclusion="先扩后收（梭形）"),
 dict(ruler="F2 轴测线网+法向扫（v4.4）",reading="349.5→258.5，×0.740，下降 15/17",conclusion="单调收细 + 器身原生")]
# 证据量：驱动几何的实测点数 vs 构造先验数
EVID=[dict(ver="v4.1",measured=0,priors=2,note="角度 60.46° + 两半径"),
      dict(ver="v4.2",measured=6,priors=4,note="6 行水平宽 + 弯曲/正交基/唇/根"),
      dict(ver="v4.3",measured=18,priors=4,note="18 点法向折线（F1 交叉核）"),
      dict(ver="v4.4",measured=1,priors=5,note="仅 ρ0=0.684；A/δ/LIP/WK/WI 属 A 级先验")]
AUD=dict(version="spout-audit-v1",verdict="乱套属实：同一对象连续 3 次被自己的下一版推翻",
 scope="仅审壶嘴；v4.1–v4.4 四版产物只读，未改网格/阈值/分数/判据/分支",
 matrix=V,overturn_chain=OVER,rulers=RULERS,evidence_budget=EVID,
 metacognition=[
  dict(id="M1",finding="对象契约未冻结",
   detail="『壶嘴是什么』三选一（独立管壳 / 器身线网隆起 / 通水开口）从未由用户裁定；"+
          "v4.1–v4.3 默认独立管壳，v4.4 改线网隆起，均为构建方自选对象",
   evidence="O1–O3、S1–S3、P3 全部是构建方自写诊断；模板给的形制词不含壶嘴对象定义"),
  dict(id="M2",finding="换尺子即宣布突破",
   detail="同一张 F4/F2 图被三把尺子读出三个互斥结论，每把都配『逐行实测/只作线性插值』外壳，"+
          "却未先冻结『口径 = 沿轴法向截面』这条度量约定",
   evidence="×4.73 渐扩 / 先扩后收 ×0.684 / 单调收细 ×0.740"),
  dict(id="M3",finding="判据域自写自签",
   detail="criteria_changelog 仍 PENDING_EXTERNAL，但 v4.2→v4.4 每版都新增或撤出判据域"+
          "（v4.3 标 v4.2 的 37/37 NOT_COMPARABLE；v4.4 撤 spout_to_body 接触判据），无非构建方签字",
   evidence=f"changelog signer={CH.get('signer')}, entries={len(CH.get('entries',[]))}"),
  dict(id="M4",finding="全绿陷阱的新形态",
   detail="不再是『35/35 全绿图还是错的』，而是『每轮真修一个错、判据全绿、闸门 7/7，"+
          "下一轮由用户指出另一个错』。诚实留痕 ≠ 诊断正确",
   evidence="四版自检 22→26→31→21 全绿，技术判据 32/37/32/37 全绿，连续 3 次推翻"),
  dict(id="M5",finding="『原生』是我自己定义的",
   detail="v4.4 的原生性判据是共享顶点/共边/窗外哈希/位移场连续 —— 属拓扑同件判据，"+
          "不等于用户要的『壶体原生出来的壶嘴』形制；⑥ 特写仍非圆管、无壁厚、口内为折返面，"+
          "专档已自认『不含独立管壳截面闭合、不宣称通水开口』",
   evidence="organic_geom 位移场 442 顶点，无独立管壳；口内折返 δ=0.115"),
  dict(id="M6",finding="证据预算反而下降",
   detail="v4.3 至少有 18 点实测折线驱动半径；v4.4 只剩 1 个比值 ρ0 + 5 个 A 级先验，"+
          "结构看着更简洁，几何受实测约束反而更少",
   evidence="measured 18→1，priors 4→5")],
 stable="装配中心 ±0.8577、挂环外缘 ±1.0382、17 点实测外缘弓形拱（49 点中心线）、"+
        "Y 形分叉、圆角方形器身与分段剖面、藤编弧长贴附 64 圈、矢量六格/四档页面/闸门工程链 —— 四版未翻烧",
 hold=dict(action="HOLD，不再出 v4.5",
   minimum="由用户裁定壶嘴对象契约（独立管壳 / 线网隆起 / 通水开口）→ 冻结口径尺子 → "+
           "判据域变更取得非构建方签字 → 再谈下一版；四版并列为 A/B/C/D 候选，不写作线性升级史"),
 honest="四图及放大区均 AI 生成线框，非实物取样；`template-spec-v1` 仍 provisional、形制判定未恢复；"+
        "两项 BLOCKED_EXTERNAL 未解除；H1–H9 未解锁；不得标复刻完成")
json.dump(AUD,open(os.path.join(A,"spout_audit.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)

# ------------------------------------------------ 对照板
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
W,H=1560,1240;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(115,112,104);ACC=(168,72,47);GRN=(58,96,122)
d.text((W/2,26),"壶嘴乱套 · 自评审计",font=f(30),fill=INK,anchor="mm")
d.text((W/2,60),"四版连续 3 次被自己的下一版推翻；判据全绿、诚实留痕，不等于诊断正确",font=f(16),fill=ACC,anchor="mm")
# 四版形态（用各版 geom 中壶嘴相关边）
CW,CHH=365,330;Y0=92
def draw(ox,ver,tag,col,g,ids,frame,scale=700):
    d.rectangle([ox,Y0,ox+CW,Y0+CHH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,Y0+20),ver+" "+tag,font=f(16),fill=col,anchor="mm")
    V=np.array(g["verts"],float);dep=V[:,2];da,db=dep.min(),dep.max()
    keep=set()
    for q in g["parts"]:
        if q["id"] in ids:keep.update(range(q["v_off"],q["v_off"]+q["V"]))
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
for i,(q,frame,tag,col,g,ids) in enumerate([
  (V[0],(1.09,1.10),"渐缩",ACC,G41,{1,9}),(V[1],(1.09,1.10),"渐扩",ACC,G42,{1,9}),
  (V[2],(1.09,1.10),"梭形",ACC,G43,{1,9}),(V[3],(1.05,1.12),"线网隆起",GRN,G44,{1})]):
    draw(20+i*385,q["ver"],tag,col,g,ids,frame)
# 互斥矩阵
y=Y0+CHH+26
d.text((20,y),"结论互斥矩阵（同一对象、四个真相）",font=f(21),fill=INK)
hdr=["版本","断言","驱动尺子","关键比值","分件/Σχ","自检/判据"]
xs=[20,110,430,880,1080,1260]
for i,h in enumerate(hdr):d.text((xs[i],y+34),h,font=f(15),fill=SUB)
for j,q in enumerate(V):
    yy=y+60+j*36
    vals=[q["ver"],q["claim"],q["caliber"],
          ("×%.3f"%q["ratio"]) if q["ver"]!="v4.4" else "ρ0=0.684 / F2 0.740",
          "%d / %d"%(q["parts"],q["chi"]),"%d / %s"%(q["check"],q["gate"])]
    for i,v in enumerate(vals):d.text((xs[i],yy),str(v)[:34],font=f(14),fill=GRN if q["ver"]=="v4.4" else INK)
# 推翻链
y2=y+60+4*36+18
d.text((20,y2),"推翻链：v4.2 否 v4.1 → v4.3 否 v4.2 → v4.4 否 v4.3（间隔均为 1 轮）",font=f(19),fill=ACC)
for j,q in enumerate(OVER):
    d.text((40,y2+32+j*28),q["by"]+" 否 "+q["kills"]+"："+q["reason"]+"（"+q["note"]+"）",font=f(14),fill=INK)
# 三把尺子 / 证据预算
y3=y2+32+3*28+18
d.text((20,y3),"同一张图的三把尺子",font=f(19),fill=INK)
for j,q in enumerate(RULERS):
    d.text((40,y3+30+j*28),q["ruler"]+" → "+q["reading"]+" ⇒ "+q["conclusion"],font=f(14),fill=INK)
d.text((820,y3),"实测点数 vs 构造先验",font=f(19),fill=INK)
for j,q in enumerate(EVID):
    d.text((840,y3+30+j*28),q["ver"]+"：实测 "+str(q["measured"])+" / 先验 "+str(q["priors"])+"　"+q["note"],font=f(14),fill=ACC if q["ver"]=="v4.4" else INK)
d.text((20,H-40),"HOLD：由用户裁定壶嘴对象契约后，再冻结尺子与判据域签字 ｜ 不得标复刻完成",font=f(16),fill=ACC)
OUT=os.path.join(A,"壶嘴乱套_自评审计板.png");im.save(OUT,"PNG",optimize=True)
print("AUDIT",A+"/spout_audit.json",os.path.getsize(A+"/spout_audit.json"),"bytes")
print("BOARD",OUT,os.path.getsize(OUT),"bytes")
print("推翻链",len(OVER),"· 尺子",len(RULERS),"· 元认知",len(AUD["metacognition"]))
print("判据签字",CH.get("signer"),"· 实测预算 18→1，先验 4→5")
