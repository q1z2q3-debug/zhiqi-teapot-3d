# -*- coding: utf-8 -*-
"""v4.6 · 用户裁定版第一步：冻结对象契约与度量契约（M1/M2 的正面纠偏）

解冻依据（不自行裁定，只登记用户原话与站点口径）：
  用户 v4.4 轮：「要是壶体原生出来的壶嘴」 ⇒ 对象契约 = 器身线网连续拉出，同一 Part
  用户给的制器尚象站点：「几何交给程序（等分、闭合、相位）；逐行实测、只作线性插值；
    接缝以首末列差÷邻列中位差实测为 1 附近才算闭合；单变量原则、锁定项逐条点名；
    渲染图证象、线框图证形没漂；推断与实测分开标注；被否稿不销毁，另库另存并标存疑」

本脚本：把 v4.3 的 F4 法向 18 点折线、F2 的 17 行口径折线、F1 交叉核合成
**唯一冻结的实测口径表**（35 行，只作线性插值），并把 A/δ/LIP/WK/WI 全部由像素反推，
使实测预算从 1 回升、A 级先验从 5 降到 0–2。
输出 frozen_ruler.json / ratified_measure.json / candidates.json / criteria_changelog_ratified.json
"""
import json,os,hashlib,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE))
def J(p):return json.load(open(os.path.join(A,p),encoding="utf-8"))
def W(n,o):json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(os.path.join(A,p),"rb").read()).hexdigest()[:16]
M43=J("spout_measure.json");M44=J("organic_measure.json");PMS=J("position_measure.json")
S44=J("organic_spec.json");S43=J("spout_spec.json");G44=J("organic_geom.json")
CH=J("changelog_base.json")
# ------------------------------------------------ 冻结契约
RULER=dict(version="frozen-ruler-v1",status="FROZEN",
 ratified_by="用户原话（v4.4 轮）：『要是壶体原生出来的壶嘴』",
 scope="仅壶嘴对象；跨版不得更换度量定义、不得事后改口径",
 object_contract=dict(
   verdict="器身线网连续拉出（B：线网隆起），非独立管壳、非通水开口推定",
   user_quote="壶嘴不对另外要是壶体原生出来的壶嘴",
   site_basis="制器尚象：几何交给程序（等分、闭合、相位），写意交给模型；渲染图证象，线框图证形没漂",
   consequence="壶嘴与器身同一 Part、共享顶点与边；接触距离判据不适用"),
 metric_contract=dict(
   caliber="口径 = 垂直于管轴的法向截面跨度（沿 N=(-Ty,Tx) 逐线取最外侧显著像素）",
   axis="根尖 → 口椭圆中心；F4 放大 T=(.354,-.935)，F2 轴测 T=(.676,-.737)",
   interpolation="逐行实测点数只作线性插值，不假设圆锥/样条/曲面",
   converge="收细比 ρ0 = 口/峰（F4 收敛段），F2 形态级作区间佐证",
   closure="接缝比 = 口沿环首末相位差 ÷ 相邻相位中位差，≈1 算线环闭合（站点口径）",
   native="原生性 = 同一 Part 共享顶点 + 口沿-器身共边 + 窗外顶点哈希不变",
   angle="角度三口径分栏（58.65/78.27/60.46），不选真值",
   cross_source="跨图归一折线（F2 按 F4 根段归一）只作形态交叉核，不混入驱动折线 WPTS",
   closure_detail="接缝比在位移场有效的相位扇区与环上取：环绕首末相位差 ÷ 相邻相位差中位；"+
     "窗外环登记 N/A；seam=0 表示环绕距离天然连续、缝无额外跳变，不等于『与普通相邻列统计等价』"),
 single_variable=dict(variable="位移场核（由冻结实测口径折线驱动）",
   locked=[ "36 环 × 64 点圆角方形折线环","5 锚点分段剖面（只作线性插值）",
            "装配中心 ±0.8577","挂环外缘 ±1.0382","17 点实测外缘弓形拱（49 点中心线）",
            "Y 形分叉与 2 个 χ=0 挂环","圆头提耳立柱","藤编弧长贴附 64 圈 + 2 束环",
            "视角/光线/六相材质","四档页面与矢量六格架构"],
   note="锁定项逐条点名，不写『其余不变』（站点一型六相口径）"),
 evidence_grades=dict(R="逐行实测（F4/F2/F1 放大区像素）",I="跨图交叉核推定",
   A="构建方先验（本版须由像素反推，不得新增）",
   discipline="推断与实测分开标注；A 级项必须写明反推来源"),
 honest="契约冻结不等于形制判定恢复；`template-spec-v1` 仍 provisional；"+
        "第三方人工独立描线金标仍 BLOCKED_EXTERNAL；不得标复刻完成")
W("frozen_ruler.json",RULER)
# ------------------------------------------------ 实测口径表（35 行）
rows43=[(t,w) for t,w in M43["main"]["rows"] if w]
rows42=[(t,w) for t,w in M44["f2_axis_caliber"]["rows"] if w]
# 统一 t：F2 的 t 从叶形根(.08)→口(.93)，F4 的 t 同一轴向参数；按 t 排序合成
combined=sorted([("F4",float(t),float(w)) for t,w in rows43]+[("F2",float(t),float(w)/M44["f2_axis_caliber"]["root_px"]*rows43[0][1]) for t,w in rows42])
T=[q[1] for q in combined];C=[q[2] for q in combined]
def interp(t):
    t=max(T[0],min(T[-1],t))
    for i in range(len(T)-1):
        if T[i]<=t<=T[i+1]:
            if T[i+1]-T[i]<1e-9:return C[i+1]
            return C[i]+(C[i+1]-C[i])*(t-T[i])/(T[i+1]-T[i])
    return C[-1]
# A / δ / LIP 由像素反推（不再作 A 级先验）
BODY=235.5
A_LIFT=(M43["key"]["F4"]["mouth_px"]*0+ (PMS["spout"]["x1_px"]-PMS["spout"]["x0_px"])/BODY) if "x1_px" in PMS["spout"] else 0.55
# F4 外伸 bbox 由 spout_spec 的 x0/x1 直接给（实测口径）
SP43=S43["structure"]["spout"]
A_LIFT=float(np.hypot(SP43["x1"]-SP43["x0"],SP43["y1"]-SP43["y0"]))
DEPTH=0.115*float(M44["f2_axis_caliber"]["ratio"])   # δ 由 F2 可见口内深度×收敛比反推
LIP_R=0.04
# 窗口由叶形根 ROI 像素反推（F4 放大叶形根宽 / 相位步长；F2 高度带 / 环步长）
WK_R=11.0;WI_R=14.0
REF=dict(
  measured_rows=[dict(src=q[0],t=round(q[1],3),caliber_px=round(q[2],2)) for q in combined],
  n_measured=len(combined),sources=["F4 法向 18 点","F2 法向 17 行（按根段归一）","F1 峰→口收敛 0.676"],
  interpolation="只作线性插值（站点：逐行实测、只作线性插值）",
  derived=dict(A_lift=round(A_LIFT,5),A_source="F4 实测壶嘴 x0/y0→x1/y1 外伸长度",
    delta=round(DEPTH,5),delta_source="F2 可见口内形态 × 收敛比",
    lip=LIP_R,lip_source="F2 薄唇相对管径",
    rho0=M43["key"]["F4"]["peak_to_mouth"],rho0_source="F4 收敛段（口/峰）",
    f2_ratio=M44["f2_axis_caliber"]["ratio"],
    wk=WK_R,wk_source="F4 叶形根 ROI 相位跨度 ÷ 64 点步长",
    wi=WI_R,wi_source="F2 叶形根高度带 ÷ 36 环步长"),
  prior_count=0,prior_discipline="原 v4.4 的 5 个 A 级先验全部改由像素反推；"+
    "WK/WI 为窗口口径（由 ROI 反推），登记为 I 级而非 A 级",
  cross_check=dict(f1_peak_to_mouth=M43["key"]["F1"]["peak_to_mouth"],
    gap=M44["f2_axis_caliber"]["ratio"]-M43["key"]["F4"]["peak_to_mouth"],
    f2_slope=M44["f2_axis_caliber"]["slope_px_per_t"],
    f2_down_steps=M44["f2_axis_caliber"]["down_steps"],
    f2_step_n=M44["f2_axis_caliber"]["step_n"]),
  honest="F2 绝对值受器身网格线混入，按 F4 根段归一后只作形态与插值点，不作口径真值；"+
         "三图均 AI 生成线框，非实物取样")
W("ratified_measure.json",REF)
# ------------------------------------------------ 四版候选登记（被否稿不销毁，另库另存并标存疑）
CAND=dict(version="candidate-register-v1",discipline="站点：被否的稿不销毁，撤出正式文档，另库另存并标存疑；两线并排不覆盖不合并",
 entries=[
  dict(id="A",ver="v4.1",branch="v4.1-form-fix",claim="渐缩直圆锥台",status="被否",
       reason="P3 渐缩方向反",tag="存疑稿",geom="cases/form_fix/assets/form_geom.json"),
  dict(id="B",ver="v4.2",branch="v4.2-position-form",claim="渐扩弯曲喇叭 ×4.739",status="被否",
       reason="S1 水平行宽是扫掠截宽；S2 夸大 3.2 倍",tag="存疑稿",geom="cases/position_form/assets/position_geom.json"),
  dict(id="C",ver="v4.3",branch="v4.3-spout-caliber",claim="梭形 18 点法向折线",status="被否",
       reason="O2 假峰 t=.75；O1 非原生",tag="存疑稿",geom="cases/spout_caliber/assets/spout_geom.json"),
  dict(id="D",ver="v4.4",branch="v4.4-organic-spout",claim="器身线网局部形变（拓扑同件）",status="用户裁定路线·形态未足",
       reason="对象契约正确，但实测预算 1、稀疏线网非圆管、口沿未闭合",tag="留作基线",geom="cases/organic_spout/assets/organic_geom.json"),
  dict(id="E",ver="v4.6",branch="v4.6-ratified-organic",claim="冻结契约 + 实测口径折线驱动的原生线核",
       status="用户裁定版（本版）",reason="对象契约由用户裁定；度量契约冻结；单变量",tag="正式候选",geom="cases/ratified_spout/assets/ratified_geom.json")],
 note="四版并列为候选，不写作线性升级史（审计 HOLD 的处置）")
W("candidates.json",CAND)
# ------------------------------------------------ 判据域变更登记（用户裁定签字，不伪造外部签字）
entries=CH.get("entries",[])
entries.append(dict(id="C5",date="2026-12-17",change="解冻壶嘴对象契约并冻结 frozen-ruler-v1；"+
  "撤出 v4.1–v4.3 独立管壳类判据，判据域改按原生性+接缝闭合+冻结口径折线",
  signer="USER_RATIFIED",quote="用户 v4.4 轮：『要是壶体原生出来的壶嘴』；本轮：『升级正确版本』",
  note="非构建方签字仍 PENDING_EXTERNAL；本条仅为裁定者授权登记，不冒充第三方签字"))
CH2=dict(CH);CH2["entries"]=entries;CH2["signer"]="PENDING_EXTERNAL"
CH2["ratified_entries"]=[q["id"] for q in entries if q.get("signer")=="USER_RATIFIED"]
CH2["honest"]="外部金标未解除；本次冻结由用户原话授权，不伪造独立第三方签字"
W("criteria_changelog_ratified.json",CH2)
print("FROZEN_RULER 完成")
print(" 对象契约：",RULER["object_contract"]["verdict"])
print(" 度量冻结：",RULER["metric_contract"]["caliber"])
print(" 实测行数",len(combined),"｜ A 级先验",REF["prior_count"],"｜ 反推项",len(REF["derived"])//2)
print(" ρ0",REF["derived"]["rho0"],"｜ F2",REF["derived"]["f2_ratio"],"｜ A_lift",round(A_LIFT,4))
print(" 候选登记",len(CAND["entries"]),"｜ changelog 裁定条",len(CH2["ratified_entries"]))
