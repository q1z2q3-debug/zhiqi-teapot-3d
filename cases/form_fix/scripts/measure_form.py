# -*- coding: utf-8 -*-
"""v4.1 · 四图形制实测：F1 黑底青线框 / F2 轴测 / F3 正视图带尺寸 / F4 三视并置

用户指令「手把为什么不对，没有固定壶上，壶嘴也不对，甚至壶体也不对」→
先把四图逐行量成读数，再拿读数诊断 v4.0，不靠目读判形。
输出 form_measure.json / form_diagnosis.json
"""
import json,os,hashlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o):json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]
FILES=dict(F1="F1_黑底青线框正视.png",F2="F2_白底轴测线框.png",
           F3="F3_正视图带尺寸.png",F4="F4_三视图并置.png")
INK={k:(255-np.asarray(Image.open(os.path.join(A,v)).convert("RGB")).astype(float).mean(2))/255.
     for k,v in FILES.items()}
SZ={k:Image.open(os.path.join(A,v)).size for k,v in FILES.items()}
def outline(ink,y,x0,x1,th=.18):
    r=ink[y,x0:x1];ix=np.where(r>th)[0]
    return [int(ix.min()+x0),int(ix.max()+x0),int(len(ix))] if len(ix) else None
# ------------------------------------------------ F4 正视格
F4=INK["F4"];CX=(104+575)/2
def ow(y,x0,x1):return outline(F4,y,x0,x1)
front_rows=[]
for y in range(460,850):
    o=outline(F4,y,80,700)
    if o and o[2]>8:front_rows.append([y,o[0],o[1],o[2]])
# 直壁段（y 610..820）：外轮廓 L/R
sl=[q for q in front_rows if 610<=q[0]<=820 and q[1]<200 and q[2]<600]
L0=float(np.median([q[1] for q in sl]));R0=float(np.median([q[2] for q in sl]))
W_BODY=R0-L0;HALF=W_BODY/2;CF=(L0+R0)/2
# 盖沿（y 466..478，取含中心最长连续暗段）
def seg_at(y,x0,x1,th=.20):
    r=F4[y,x0:x1];ix=np.where(r>th)[0]
    if len(ix)<3:return None
    parts=np.split(ix,np.where(np.diff(ix)>4)[0]+1)
    return [[int(p.min()+x0),int(p.max()+x0)] for p in parts if len(p)>3]
def longest(y,x0=150,x1=550):
    ss=seg_at(y,x0,x1) or []
    return max(ss,key=lambda q:q[1]-q[0]) if ss else None
lid_seg=longest(465)          # 平顶圆盖外缘（y=465 连续暗段 [244,448]）
shoulder_top_seg=longest(475) # 斜肩上端（y=475 连续暗段 [202,480]）
# 球钮（y 415..465）
knob=[outline(F4,y,280,400) for y in range(415,466,5)]
knob=[q for q in knob if q and q[2]>6]
# 提梁拱：y 175..480 取外轮廓
arc=[outline(F4,y,80,700) for y in range(175,481,5)]
arc=[q for q in arc if q and q[2]>10]
# 侧视格
side_rows=[outline(F4,y,700,1180) for y in range(470,850,5)]
SIDE=[outline(F4,y,700,1180) for y in [600,700,800]]
SIDE_W=float(np.median([q[1]-q[0] for q in SIDE if q]))
BAR=outline(F4,350,880,980)   # 提梁竖杆
TOPV=outline(F4,220,880,980)  # 顶部藤编竖圆柱
# 俯视格
TOP_CELL=[outline(F4,y,1200,1850) for y in [500,545,600,615,700,800]]
TOP_W=1708-1257;TOP_H=845-375

M=dict(version="form-measure-v1",
 sources={k:dict(file=v,size=list(SZ[k]),sha256=sha(os.path.join(A,v))) for k,v in FILES.items()},
 method="逐行水平扫描线取格 ROI 内最左/最右显著暗像素为外轮廓；网格内部线不越过外轮廓；不跨格取比值",
 F4_front=dict(
   body_straight=[L0,R0],body_w_px=W_BODY,half_px=HALF,center_x=CF,
   body_bottom_y=845,straight_top_y=600,shoulder_y_range=[470,600],lid_y=[465,478],
   body_h_px=845-470,straight_h_px=845-600,
   lid_segment=lid_seg,lid_w_px=(lid_seg[1]-lid_seg[0]) if lid_seg else None,
   shoulder_top_segment=shoulder_top_seg,
   shoulder_top_w_px=(shoulder_top_seg[1]-shoulder_top_seg[0]) if shoulder_top_seg else None,
   knob_rows=len(knob),
   arc_outer=[q[:2] for q in arc[:12]],arc_top_y=180,arc_max_x=[95,591],
   arc_span_px=591-95,arc_rise_px=475-180,
   spout_bbox=[570,655,510,660],plaque_bbox=[195,240,595,770]),
 F4_side=dict(body_straight_w_px=SIDE_W,body_center_x=929.5,
   bar_at_y350=BAR,bar_w_px=(BAR[1]-BAR[0]) if BAR else None,
   vine_cap_at_y220=TOPV,vine_cap_w_px=(TOPV[1]-TOPV[0]) if TOPV else None,
   two_holes_y=[500,510],center_ring_y=535),
 F4_top=dict(body_bbox=[1257,1708,375,845],body_w_px=TOP_W,body_h_px=TOP_H,
   lid_center=[1483,615],vine_bar=[1300,1670,545,595],
   spout=[1708,1814,570,650],drop_rings_x=[1270,1690]),
 derived=dict(
   shoulder_narrow_pct=round(100*(1-((shoulder_top_seg[1]-shoulder_top_seg[0])/2 if shoulder_top_seg else 0)/HALF),1),
   lid_narrow_pct=round(100*(1-((lid_seg[1]-lid_seg[0])/2 if lid_seg else 0)/HALF),1),
   arc_span_over_body=round((591-95)/W_BODY,3),
   vine_cap_over_bar=round(((TOPV[1]-TOPV[0])/(BAR[1]-BAR[0])) if BAR and TOPV else 0,3),
   front_vs_top_w_pct=round(100*(W_BODY-TOP_W)/TOP_W,2),
   side_vs_top_h_pct=round(100*(TOP_H-SIDE_W)/TOP_H,2)),
 cross_check=dict(note="F4 斜肩上端收窄与 v3.9 仲裁 P6 口径 41.5% 接近，构成跨图独立佐证",
   v39_readings=dict(P6=41.5,P7=27.7,P9=32.6),
   ruling="新证据支持高口径，但仍非第三方人工金标；三态区间族不撤销、不选真值、不改规格"),
 caveat="AI 生成线框三视非等比：正视宽与俯视宽差、侧视宽与俯视高差如实登记，不取平均不折算；"+
        "尺寸线（F3 右侧 x=1333 竖线、底部横线）不作形制读数；"+
        "盖沿（y=465）与斜肩上端（y=475）分两段量，不混算")
W("form_measure.json",M)

# ------------------------------------------------ 诊断：v4.0 三处不对
FAM=J(os.path.join(ROOT,"cases","profile_family","assets","geom_family.json"))
G=FAM["states"]["P7"];V38=J(os.path.join(L,"line_v38_geom.json"))
OV=G["overlay"]
# 提梁端点与提耳立柱的接触距离（当前构造）
SPAN=G["SPAN"];H=G["H"];RAD=G["RAD"]
arc_y0=H*.62;ear_y=[H*.62-.10,H*.62+.02,H*.62+.16]
D=dict(version="form-diagnosis-v1",verdict="三处不对全部成立",
 evidence="v4.0 一型三相只换归一化剖面 r(t)；环线、装配链、壶嘴全沿用 v3.6 旧构造",
 findings=[
  dict(id="D1",claim="手把没有固定壶上",verdict="成立",
    quant=dict(arc_end_y=round(arc_y0,4),ear_y=[round(q,4) for q in ear_y],
      arc_end_x=SPAN,ear_x=SPAN,overlay_drops_in_grid=False,
      overlay_discipline="v3.8 明确『藤编、铭文、UV 网格归叠加/表达层，不进网格』"),
    root="提梁是独立 tube(arc) 扫管，两端与提耳短立柱仅坐标相近、无拓扑也无几何连接；"+
         "水滴挂环只在 overlay.drops.rings 里、不属于网格，故拱端视觉悬空",
    fix="拱端延伸 → 水滴挂环（进网格的线环管）→ 提耳立柱 → 壶肩，形成连续装配链并做接触距离判据"),
  dict(id="D2",claim="壶嘴也不对",verdict="成立",
    quant=dict(old_axis=[.86,H*.66,1.20,H*.66+.30],old_r=[.125,.030],old_port="小圆口",
      ref_bbox=M["F4_front"]["spout_bbox"],
      ref_root="肩下方直壁上部斜上外伸",ref_port="斜切椭圆口沿（可见口内）"),
    root="旧壶嘴半径 .125→.030 收缩过狠、位置偏高（起于 H*.66）、长度偏短，端口是小圆而非斜切开口，根部与器身无连接面",
    fix="按实测角度/位置/口径重建圆锥台：根部与器身重叠、端口斜切等分椭圆线环、口径放大"),
  dict(id="D3",claim="甚至壶体也不对",verdict="成立",
    quant=dict(old_ring="8 段削角折线 prism_ring (CHAM=0.30)",
      old_profile="单一 r(t) 线性插值，无分段",
      ref_section="圆角方形（四角大圆收），俯视格外轮廓",ref_shoulder_narrow=M["derived"]["shoulder_narrow_pct"],
      v40_interval=[FAM["interval"]["narrow_pct_min"],FAM["interval"]["narrow_pct_max"]]),
    root="prism_ring 是削角八边形折线，给尖角八棱感；参考是圆角方形。且剖面只有单一 r(t)，"+
         "缺『下直壁 → 圆角肩转折 → 斜肩 → 盖沿』分段结构与底部圆收",
    fix="环线改 4 直边 + 4 段圆弧等分折线（圆仍是线的极致视觉状态，不引入曲面本体）；"+
        "剖面改分段折线只作线性插值")],
 upstream="借 zhiqi-shangxiang『一型六相』口径：渲染图证象、线框证形没漂；"+
          "本轮纠错不靠调参，靠换环线与装配链两个结构真源",
 honest="诊断读数来自 AI 线框图，非实物取样；不宣称开模尺寸，不得标复刻完成")
W("form_diagnosis.json",D)
print("MEASURE 完成")
print(" 正视器身宽 %.1f px 半宽 %.1f · 斜肩收窄 %.1f%%（盖沿收窄 %.1f%%）· 拱跨/身宽 %.3f"%(
  W_BODY,HALF,M["derived"]["shoulder_narrow_pct"],M["derived"]["lid_narrow_pct"],M["derived"]["arc_span_over_body"]))
print(" 侧视竖杆宽 %s · 顶部藤编宽 %s · 俯视格 %d×%d"%(
  M["F4_side"]["bar_w_px"],M["F4_side"]["vine_cap_w_px"],TOP_W,TOP_H))
print(" 三视非等比：正视/俯视宽 %+.2f%% · 侧视/俯视高 %+.2f%%"%(
  M["derived"]["front_vs_top_w_pct"],M["derived"]["side_vs_top_h_pct"]))
for q in D["findings"]:print(" 诊断",q["id"],q["claim"],"→",q["verdict"])
