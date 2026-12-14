# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 铸铁壶「分段轮廓近似棱线」逐行实测。

主证据：图75 左格正视图 UV 青线（最干净）；辅证据：右格俯视八角、母本深色实体三视。
借 V13「分段轮廓近似棱线」口径：削角方形截面 8 段轮廓，每段等分近似棱线；
沿 y 分环，每环半宽由逐行实测插值。P0 已判 FAIL 的标注不作标定真值，只作 I 级参考。

输出 assets/tea75_uv_measure.json
"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
A = os.path.join(CASE, "assets")
W = np.asarray(Image.open(os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")).convert("RGB")).astype(int)
P = np.asarray(Image.open(os.path.join(REF_IMG, "CMP_20261212065456825_4d7c5e68.png")).convert("RGB")).astype(int)
CY = (W[:, :, 1] > 100) & (W[:, :, 2] > 100) & (W[:, :, 0] < W[:, :, 1]-20)
DK = P.mean(2) < 110

def spans(mask, y0, y1, x0, x1, minn=10):
    out = []
    for y in range(y0, y1):
        xx = np.where(mask[y, x0:x1])[0]
        if len(xx) > minn:
            out.append((y, int(xx.min()+x0), int(xx.max()+x0), int(xx.max()-xx.min())))
    return out

# ---- 1) 左格正视：壶身逐行轮廓（UV 青线）----
L = spans(CY, 640, 1070, 40, 540)
# 直壁稳定段：y 880..1030，取左/右中位数
STABLE = [q for q in L if 880 <= q[0] <= 1030]
LEFT = float(np.median([q[1] for q in STABLE])); RIGHT = float(np.median([q[2] for q in STABLE]))
WIDTH = RIGHT-LEFT; CENTER = (LEFT+RIGHT)/2
# 肩部略宽（盖沿/肩线）
SHOULDER = [q for q in L if 655 <= q[0] <= 690]
SH_W = max(q[3] for q in SHOULDER); SH_Y = [q[0] for q in SHOULDER if q[3] == SH_W][0]
# 底部收口起
BOT = [q for q in L if q[0] >= 1040]
BOT_Y = min(q[0] for q in BOT)
TOP_Y = 672
H_BODY_PX = BOT_Y-TOP_Y
HALF = WIDTH/2

# ---- 2) 削角量：竖向棱线簇（左格）----
sub = CY[760:1030, 40:540]; c = sub.sum(0)
pk = [40+i for i, v in enumerate(c) if v > 90]
grp = []; cur = [pk[0]] if pk else []
for x in pk[1:]:
    if x <= cur[-1]+3: cur.append(x)
    else: grp.append(cur); cur = [x]
if cur: grp.append(cur)
RIDGES = [float(np.mean(q)) for q in grp]
# 取靠外的两对：左平边棱 / 左削角棱 / 右削角棱 / 右平边棱
inner = [q for q in RIDGES if LEFT+20 < q < RIGHT-20]
CHAM_L = min(inner)-LEFT if inner else 0
CHAM_R = RIGHT-max(inner) if inner else 0
CHAM_PX = (CHAM_L+CHAM_R)/2
CHAM_FRAC = round(CHAM_PX/HALF, 5)

# ---- 3) 水平纬环（UV 审美密度，不作几何环数真值）----
r = CY[640:1070, 40:540].sum(1)
rp = [640+i for i, v in enumerate(r) if v > 200]
gr = []; cur = [rp[0]] if rp else []
for y in rp[1:]:
    if y <= cur[-1]+3: cur.append(y)
    else: gr.append(cur); cur = [y]
if cur: gr.append(cur)
LAT_PEAKS = [float(np.mean(q)) for q in gr]

# ---- 4) 右格俯视八角（辅证据）----
R = spans(CY, 560, 1000, 955, 1420)
RST = [q for q in R if 640 <= q[0] <= 740]
TOP_W = float(np.median([q[3] for q in RST])) if RST else 446.0

# ---- 5) 母本深色实体（辅证据层，仅登记不混算）----
# 口径留痕：首版拿「同 ROI 逐行暗线」算双证据层相对差得 1.78776，是假读数。
# 根因：母本虽同为 1440×1486 画布，但**视图排布与缩放不同**（米白纸深色实体、
# 正视图在上方），左格 y640–1070 ROI 只截到壶底一角，与图75 三格横排不对位。
# 按 P0「证据源结论」纪律撤出账本，标 NOT_COMPARABLE，不作形制偏差也不作通过项。
M_DARK_PX = int(DK[640:1070, 40:540].sum())
M_W = None
DUAL_DIFF = "NOT_COMPARABLE"
DUAL_NOTE = "母本与图75 同画布尺寸但视图排布/缩放不同，ROI 不对位；跨图轮廓比值撤出账本，仅登记证据层存在"

# ---- 6) 模型单位：壶身半宽 = 1.0 ----
def unit(px): return round(px/HALF, 6)
def t_of(y): return round(1.0-(y-TOP_Y)/H_BODY_PX, 6)   # 底 t=0, 肩 t=1
# 分段轮廓逐环半宽（24 环，逐行实测稳健中位数插值）
# 口径留痕：首版用单点最近邻，t=0.609/0.652 两环撞上图75 标注线/提梁遮挡行，
# 半宽骤降 0.222 → 网格正面出现水平裂缝。改 ±10 行窗口中位数稳健化，
# 属「修尺子/抗遮挡口径」，不是改数据迎合；离群行数与幅度如实登记。
Lw = {q[0]: q[3] for q in L}
def robust_span(y):
    vals = [Lw[z[0]] for z in L if abs(z[0]-y) <= 10]
    return float(np.median(vals)) if vals else float(min(L, key=lambda z: abs(z[0]-y))[3])
N_RING = 24
RINGS = []
for i in range(N_RING):
    y = TOP_Y+H_BODY_PX*i/(N_RING-1)
    RINGS.append([t_of(y), unit(robust_span(y)/2)])
RINGS.sort(key=lambda q: q[0])
OUTLIERS = [dict(i=i, t=RINGS[i][0], r=RINGS[i][1],
                 raw=unit(min(L, key=lambda z: abs(z[0]-(TOP_Y+H_BODY_PX*i/(N_RING-1))))[3]/2))
            for i in range(N_RING) if abs(RINGS[i][1]-unit(min(L, key=lambda z: abs(z[0]-(TOP_Y+H_BODY_PX*i/(N_RING-1))))[3]/2)) > .05]

READ = [
    dict(name="左格直壁宽", px=WIDTH, unit=unit(WIDTH), grade="R"),
    dict(name="直壁中心 x", px=CENTER, grade="R"),
    dict(name="肩部最宽 / 所在 y", px=[SH_W, SH_Y], grade="R"),
    dict(name="壶身高（肩→底收）", px=H_BODY_PX, unit=unit(H_BODY_PX), grade="R"),
    dict(name="身/半宽高比", px=round(H_BODY_PX/HALF, 5), grade="R"),
    dict(name="削角量（单侧）", px=round(CHAM_PX, 2), unit=CHAM_FRAC, grade="R"),
    dict(name="竖向棱线簇 x", px=[round(q, 1) for q in RIDGES], grade="R"),
    dict(name="水平纬环峰 y", px=[round(q, 1) for q in LAT_PEAKS], grade="R",
         note="UV 网格密度是审美对象，不作几何环数真值"),
    dict(name="右格俯视八角稳定宽", px=TOP_W, grade="R", source="俯视辅证据"),
    dict(name="母本实体暗线像素（同 ROI 登记）", px=M_DARK_PX, grade="R", source="母本辅证据",
         note="仅登记证据层存在，不作轮廓比值"),
    dict(name="双证据层直壁相对差", px=DUAL_DIFF, grade="X",
         note=DUAL_NOTE),
    dict(name="分段轮廓环数", px=N_RING, grade="A", note="借 V13 分段轮廓近似棱线"),
    dict(name="截面分段数（削角方形）", px=8, grade="A"),
    dict(name="每段等分点数", px=8, grade="A", note="8 段 × 8 点 = 64 顶点/环"),
]
OUT = dict(
    project="zhiqi-teapot-3d / cases/ladder", stage="P1", version="v3.1-ladder-p1",
    title="铸铁壶 · 分段轮廓近似棱线逐行实测",
    sources=dict(uv="CMP_20261214235741410_b272cb34.png", photo="CMP_20261212065456825_4d7c5e68.png",
                 grade="R（UV 青线逐行实测）/ A（分段轮廓结构推定）/ I（P0 标注不作真值）"),
    cell=dict(front=[40, 540, 640, 1070], top=[955, 1420, 560, 1000]),
    scale=dict(half_px=HALF, width_px=WIDTH, h_body_px=H_BODY_PX, unit="壶身半宽=1.0"),
    prism=dict(n_seg=8, k_per_seg=8, cham_frac=CHAM_FRAC, cham_px=round(CHAM_PX, 2),
               n_ring=N_RING, rings=RINGS, robust_window=10, outliers=OUTLIERS,
               note="削角方形 8 段轮廓，每段 8 等分近似棱线；每环半宽由逐行实测 ±10 行窗口中位数稳健插值，"
                    "抑制标注线/提梁遮挡的离群行；离群登记不删数据"),
    readings=READ, n=len(READ),
    evidence_layers=dict(uv_grid="图75 青色 UV 经纬（主）", photo="母本深色实体（辅）",
                         canvas="两图同为 1440×1486，但视图排布与缩放不同：图75 三格横排 UV 线框，"
                                "母本米白纸深色实体、正视图在上方",
                         rule="P0 标注一致性 FAIL → 跨格 s 比值只作 I 级参考，不作标定真值；"
                              "双证据层不混算轮廓比值（NOT_COMPARABLE）",
                         withdrawn=dict(name="双证据层直壁相对差", first_value=1.78776,
                                        reason="ROI 错配假读数，撤出账本")),
    honest="读数来自 AI 生成 UV 线框/成品照，非实物取样；棱线结构属 A 级推定，不宣称开模尺寸，不得标复刻完成",
)
json.dump(OUT, open(os.path.join(A, "tea75_uv_measure.json"), "w"), ensure_ascii=False, indent=1)
print("MEASURE_TEA75_UV ·", len(READ), "项读数 ·", N_RING, "环 · 8×8 分段轮廓")
for q in READ: print(" ", q["name"], q["px"])
