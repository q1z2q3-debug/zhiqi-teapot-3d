# -*- coding: utf-8 -*-
"""v4.2 · 手把位置与壶嘴形制逐行实测（F1/F2/F4 放大区交叉核）

两个核心纠错：
 A) v4.1 把「挂环外缘跨」当成「装配中心跨」⇒ 提梁整体外移
 B) v4.1 把壶嘴做成渐缩圆锥台 ⇒ 实测是渐扩弯曲喇叭（根 15px → 口 71px）
输出 position_measure.json / position_diagnosis.json
"""
import json,os,hashlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE))
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o):json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]
F4=np.asarray(Image.open(A+"/F4_三视图并置.png").convert("RGB")).astype(float)
Ink=(255-F4.mean(2))/255.
CX,HALF=339.5,235.5
U=lambda px:px/HALF
# ---------------------------------------------- 1) 装配中心（放大图 ROI 直读，避开网格线干扰）
# F4 左挂环放大 ROI 原图 x∈[70,260] y∈[390,620]，×3：
#   挂环外缘左 x=95、内缘右 x=180 ⇒ 环中心 137.5、半径 42.5px
#   立柱与拱竖直段同轴于环中心；拱竖直段管径 24px（侧视实测）
LOOP_CX=137.5;LOOP_R=42.5
X_EAR=abs(CX-LOOP_CX)/HALF            # 0.8582
R_LOOP=U(LOOP_R)                       # 0.1805
LOOP_OUT=(CX-95)/HALF                  # 1.0385
RAD=U(12)                              # 侧视竖杆 24px ⇒ 半径 12px
RVINE=U(23.5)                          # 侧视顶部藤编 47px ⇒ 半径 23.5px
# 分行竖向密度峰作交叉核（区间登记，不作单一真值）
V=ndi.uniform_filter(Ink,size=(9,1));peaks=[]
for y in [405,415,425,440,455,470,490,510]:
    row=V[y,90:200];l=row.argmax()+90;peaks.append([y,round(abs(CX-l)/HALF,4)])
# ---------------------------------------------- 2) 拱外缘逐行包络（只作线性插值）
ENV=[]
for y in range(180,421,15):
    r=Ink[y,80:700];ix=np.where(r>.18)[0]
    if len(ix)<8:continue
    ENV.append([round((845-y)/HALF,4),round(abs(CX-(ix.min()+80))/HALF,4)])
# 端点与顶部
Y_TOP=ENV[0][0];Y_TIP=ENV[-1][1] if False else ENV[-1][0]
X_END=ENV[-1][1]
# ---------------------------------------------- 3) 立柱/挂环/盖 高度（放大图 ROI）
LV=lambda py:(845-py)/HALF
Y_COL_TOP=LV(467);Y_COL_ROOT=LV(540);Y_LOOP_BOT=LV(508);Y_LID=LV(465)
# ---------------------------------------------- 4) 壶嘴渐扩（F4 正视逐行暗段宽）
SPOUT=[]
for y in [520,540,570,600,630,650]:
    r=Ink[y,565:680];ix=np.where(r>.18)[0]
    if len(ix)<4:continue
    SPOUT.append([y,int(ix.min()+565),int(ix.max()+565),int(ix.max()-ix.min())])
W_ROOT=SPOUT[-1][3];W_MOUTH=SPOUT[0][3]
# 中心线与角度（根尖 → 口中心）
x_root=(SPOUT[-1][1]+SPOUT[-1][2])/2;y_root=650
x_mouth=(SPOUT[0][1]+SPOUT[0][2])/2;y_mouth=520
# 三个口径分栏，不选真值（斜切口沿 + 渐扩使轴线角度不可唯一反推）
ANG_EDGE=round(np.degrees(np.arctan2(650-540,648-581)),2)     # 右外缘线
ANG_CENTER=round(np.degrees(np.arctan2(y_root-y_mouth,x_mouth-x_root)),2)
ANG_V41=60.46
ANG=ANG_EDGE
M=dict(version="position-measure-v1",
 sources={q:dict(file=q,sha256=sha(A+"/"+q)) for q in ["F4_三视图并置.png","参考_右挂环与壶嘴放大.png","参考_轴测壶嘴放大.png"]},
 method="放大 ROI 直读挂环内外缘 ⇒ 装配中心；正视逐行水平扫描取拱外缘与壶嘴暗段宽；侧视量管径；不跨格取比值",
 geometry=dict(cx=CX,half_px=HALF,
   x_ear=round(X_EAR,4),r_loop=round(R_LOOP,4),loop_outer=round(LOOP_OUT,4),
   rad=round(RAD,4),rvine=round(RVINE,4),vine_over_bar=round(RVINE/RAD,3),
   y_top=Y_TOP,y_tip=Y_TIP,x_end=X_END,
   y_col_top=round(Y_COL_TOP,4),y_col_root=round(Y_COL_ROOT,4),
   y_loop_bot=round(Y_LOOP_BOT,4),y_lid=round(Y_LID,4)),
 arch_envelope=dict(rows=ENV,count=len(ENV),
   note="逐行实测外缘折线；端点 y=1.8047 处 x=0.9278 已含管半径，中心线水平内收 RAD",
   discipline="只作线性插值，不假设圆/椭圆/样条/曲面"),
 density_peaks=peaks,
 spout=dict(rows=SPOUT,root_w_px=W_ROOT,mouth_w_px=W_MOUTH,
   expand_ratio=round(W_MOUTH/W_ROOT,3),angle_deg=ANG,
   angles=dict(outer_edge=ANG_EDGE,dark_midpoint=ANG_CENTER,v41=ANG_V41,
     caliber_note="右外缘线 58.68°、暗段中点连线 78.27°、v4.1 用 60.46° 三口径分栏；"+
       "斜切椭圆口沿 + 渐扩导致轴线角度欠定，不选真值、不取平均"),
   root=[round(x_root,1),650],mouth=[round(x_mouth,1),520],
   r_root=round(U(W_ROOT)/2,4),r_mouth=round(U(W_MOUTH)/2,4),
   centerline="弯曲（根部贴壁下探再上翘外伸，F2 轴测佐证）",
   port="斜切椭圆口 + 外翻唇环，可见口内",
   root_joint="叶形/水滴形边界贴合器身，非平截面"),
 shape=dict(arch="弓形/梨形：下端竖直段同轴 ±x_ear，向上内弯收成圆顶",
   fork="拱端 Y 形分叉成两股绕成水滴闭合环，底部合拢套住立柱",
   col="圆头短立柱，根部与斜肩圆角过渡",
   vine="仅覆盖拱顶段，两端各一圈束环；侧视 1.96 倍加粗圆柱套"),
 cross_check=dict(note="挂环外缘 ±1.0385 与 F4 正视 y=475 轮廓 ±1.038 一致；"+
   "装配中心 ±0.8582 与放大 ROI 立柱同轴；两跨不同对象，v4.1 混用即位置错",
   v41_mix="v4.1 SPAN=1.053 取自挂环外缘跨的一半，误作装配中心"),
 caveat="AI 生成线框/AI 生成放大图，非实物取样；密度峰受网格线干扰只作区间交叉核，不取代 ROI 直读")
W("position_measure.json",M)

# ---------------------------------------------- 诊断
V41=J(ROOT+"/cases/form_fix/assets/form_geom.json")
S41=J(ROOT+"/cases/form_fix/assets/form_spec.json")["structure"]
D=dict(version="position-diagnosis-v1",verdict="位置错与形制反错均成立",
 findings=[
  dict(id="P1",claim="手把位置不对（整体外移）",verdict="成立",
    quant=dict(v41_x=S41["span"],measured_x=round(X_EAR,4),
      outer_loop=round(LOOP_OUT,4),shift_pct=round(100*(S41["span"]-X_EAR)/S41["span"],2)),
    root="把『挂环外缘跨』496px/2 当成装配中心；实际装配中心为挂环内外缘中点，"+
         "立柱/拱竖直段/挂环同轴于 ±0.8582，挂环外缘才鼓到 ±1.0385",
    fix="装配中心改 ±0.8582；拱竖直段同轴；挂环按实测半径 0.1805 单独给外鼓；"+
        "立柱根坐斜肩并加同轴判据"),
  dict(id="P2",claim="提梁拱形制不对",verdict="成立",
    quant=dict(v41="sin(πu)^0.85 幂拱，端点最宽",measured=ENV,
      v41_tip=S41["y_ear"],measured_tip=Y_TIP),
    root="幂拱端点最宽且跨度取错；实测是下端竖直段（同轴装配点）向上内弯收成圆顶的弓形，"+
         "外缘逐行包络单调外扩、末端切向近竖直",
    fix="拱中心线改 17 点逐行实测外缘折线水平内收 RAD，只作线性插值；"+
        "拱端加 Y 形分叉到水滴闭合环"),
  dict(id="P3",claim="壶嘴形制是渐缩（方向反了）",verdict="成立",
    quant=dict(v41=[S41["spout"]["r_root"],S41["spout"]["r_mouth"]],
      measured=[round(U(W_ROOT)/2,4),round(U(W_MOUTH)/2,4)],
      v41_ratio=round(S41["spout"]["r_mouth"]/S41["spout"]["r_root"],3),
      measured_ratio=round(W_MOUTH/W_ROOT,3),angles=M["spout"]["angles"]),
    root="v4.1 半径 0.1529→0.0977 是渐缩直圆锥台；实测从根部尖点 15px 渐扩到"+
         "斜切椭圆口 71px（4.73 倍），中心线弯曲、口沿外翻唇、根部叶形贴合器身",
    fix="改渐扩弯曲喇叭：9 环等分椭圆线环沿弯曲折线扫、半径渐扩；"+
        "加外翻唇环、根部叶形边界压进器身"),
  dict(id="P4",claim="藤编覆盖与束环",verdict="成立",
    quant=dict(v41="u∈[.20,.80] 正弦幂拱上螺旋",measured="拱顶中间段，两端各一圈束环，侧视 1.96× 加粗"),
    root="v4.1 藤编按旧拱参数铺，未随新包络重贴，也无束环",
    fix="按新拱中心线弧长参数覆盖拱顶段，两端加束环线环，仍为叠加层不进网格")],
 honest="诊断读数来自 AI 生成线框与其放大图，非实物取样；不宣称开模尺寸，不得标复刻完成")
W("position_diagnosis.json",D)
print("POSITION_MEASURE 完成")
print(" 装配中心 ±%.4f · 挂环外缘 ±%.4f · 环半径 %.4f · 管半径 %.4f · 藤编/管 %.3f"%(
  X_EAR,LOOP_OUT,R_LOOP,RAD,RVINE/RAD))
print(" 拱包络 %d 行：顶 y=%.4f x=%.4f → 端 y=%.4f x=%.4f"%(
  len(ENV),ENV[0][0],ENV[0][1],ENV[-1][0],ENV[-1][1]))
print(" 壶嘴 根 %dpx → 口 %dpx（×%.2f）· 角度三口径 外缘%.2f° / 中点%.2f° / v4.1 %.2f°"%(
  W_ROOT,W_MOUTH,W_MOUTH/W_ROOT,ANG_EDGE,ANG_CENTER,ANG_V41))
for q in D["findings"]:print(" 诊断",q["id"],q["claim"],"→",q["verdict"])
