# -*- coding: utf-8 -*-
"""v2.4 用户新六视图逐行实测：图25 线描（基准）+ 图24 网格灰模（复核）。

用户：「复刻用起来 升级手把」。新图与原图41 属不同来源（R2 级），
读数独立成档、不混入原 13 行 M 级与原图41 的 R 级读数。

输出 assets/handle_measure_v24.json；不改任何既有产物。
"""
import json, os, sys, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, REF_IMG

OUT = str(ASSETS / "handle_measure_v24.json")
LINE = str(REF_IMG / "CMP_20261214190916985_74d2718a.png")   # 图25 纯线描六视图
MESH = str(REF_IMG / "CMP_20261214190914956_bc3238e2.png")    # 图24 网格灰模六格
A = np.asarray(Image.open(LINE).convert("L"), float)
H, W = A.shape

# 上排左一：正视 FRONT（最完整基准），裁掉下方文字标注区
BOX = (0, 0, 505, 615)
x0, y0, x1, y1 = BOX
B = A[y0:y1, x0:x1]
INK = B < 165                     # 墨线：浅灰线描，阈值实测可分


def runs(mask):
    """一维布尔数组的连续 True 段，返回 (start,end,len)。"""
    out, s = [], None
    for i, v in enumerate(mask):
        if v and s is None: s = i
        elif not v and s is not None: out.append((s, i-1, i-s)); s = None
    if s is not None: out.append((s, len(mask)-1, len(mask)-s))
    return out


def row_peaks(y_lo, y_hi, minrun=2):
    d = {}
    for y in range(y_lo, y_hi):
        r = [q for q in runs(INK[y]) if q[2] >= minrun]
        if r: d[y] = r
    return d


# ---- 1) 逐列扫描：墨线最上/最下位置，定拱顶、莲花顶、钩端 ----
col_top, col_bot = {}, {}
for x in range(B.shape[1]):
    ys = np.where(INK[:, x])[0]
    if len(ys): col_top[x], col_bot[x] = int(ys.min()), int(ys.max())
ALL_TOP = min(col_top.values()); ALL_BOT = max(col_bot.values())

# ---- 2) 束环：环上下唇是长水平线 → 在 [280,430] 找 rowcnt 峰，取最下两峰 ----
rowcnt = np.asarray([INK[y].sum() for y in range(B.shape[0])])
cand = sorted([(int(rowcnt[y]), y) for y in range(280, 430)], reverse=True)[:20]
# 过滤到彼此距离 > 6 的独立峰
pk = []
for c, y in cand:
    if all(abs(y-q[1]) > 6 for q in pk): pk.append((c, y))
pk.sort(key=lambda q: q[1])
RING_Y_LO, RING_Y_HI = pk[-2][1], pk[-1][1]
RING_Y_MID = (RING_Y_LO+RING_Y_HI)/2

# ---- 3) 束环跨距：环带内左右墨线 x 极值 ----
band = INK[RING_Y_LO:RING_Y_HI+1]
xs = np.where(band.any(axis=0))[0]
RING_L, RING_R = int(xs.min()), int(xs.max())
RING_SPAN = RING_R-RING_L
# 环宽：环中线行的首尾 run 宽度（含上下唇的横向鼓出）
ring_row = INK[int(RING_Y_MID)]
_r = [q for q in runs(ring_row) if q[2] >= 2]
RING_W = _r[0][2]+_r[-1][2] if len(_r) >= 2 else (max(q[2] for q in _r) if _r else 0)

# ---- 4) 直杆：环下方每行取左右两个「双线簇」，两线间距即杆径 ----
def side_pair(y):
    r = [q for q in runs(INK[y]) if q[2] >= 1]
    if not r: return None
    # 每侧取最外两根线，成对
    L = r[:2]; R = r[-2:]
    lc = (L[0][0]+L[-1][1])/2 if len(L) > 1 else (L[0][0]+L[0][1])/2
    rc = (R[0][0]+R[-1][1])/2 if len(R) > 1 else (R[0][0]+R[0][1])/2
    ld = (L[-1][1]-L[0][0]) if len(L) > 1 else L[0][2]
    rd = (R[-1][1]-R[0][0]) if len(R) > 1 else R[0][2]
    return lc, rc, ld, rd

bar_rows = range(RING_Y_HI+5, ALL_BOT-6)
left_bar, right_bar, diam = [], [], []
for y in bar_rows:
    q = side_pair(y)
    if q and q[2] < 45 and q[3] < 45:
        left_bar.append((y, q[0])); right_bar.append((y, q[1]))
        diam += [q[2], q[3]]
BAR_D = int(np.median([d for d in diam if d > 2])) if diam else 0
def slope(seq):
    if len(seq) < 4: return 0.0
    ys2 = np.array([q[0] for q in seq], float); xs2 = np.array([q[1] for q in seq], float)
    return float(np.polyfit(ys2, xs2, 1)[0])
BAR_TILT_L, BAR_TILT_R = slope(left_bar), slope(right_bar)
BAR_LEN = (max(q[0] for q in left_bar)-RING_Y_HI) if left_bar else 0

# ---- 5) 钩脚端口：最底部 60 行内的短椭圆（圆口） ----
bot_band = INK[ALL_BOT-60:ALL_BOT+1]
bx = np.where(bot_band.any(axis=0))[0]
HOOK_L, HOOK_R = (int(bx.min()), int(bx.max())) if len(bx) else (0, 0)
PORT_D = 0
for y in range(ALL_BOT-55, ALL_BOT+1):
    r = [q for q in runs(INK[y]) if 2 <= q[2] <= 60]
    if r: PORT_D = max(PORT_D, max(q[2] for q in r))

# ---- 6) 拱：莲花顶 / 拱外缘跨距 / 拱高 ----
LOTUS_TOP = ALL_TOP
LOTUS_BOT = ALL_TOP+150          # 莲花区（逐行读数：169–206 为莲花/叶水平线密集区）
arch_l, arch_r = [], []
for y in range(LOTUS_BOT, RING_Y_LO-2):
    xx = np.where(INK[y])[0]
    if len(xx):
        arch_l.append((y, int(xx.min()))); arch_r.append((y, int(xx.max())))
ARCH_SPAN = max(r-l for (_, l), (_, r) in zip(arch_l, arch_r)) if arch_l else 0
ARCH_H = RING_Y_LO-ALL_TOP

# ---- 7) 单侧沿拱叶尖数：左缘 x(y) 平滑后的局部极小（向外凸 = 叶尖）----
xs_l = np.array([l for _, l in arch_l], float)
LEAF_TIPS = 0
if len(xs_l) > 20:
    k = 7; sm = np.convolve(xs_l, np.ones(k)/k, mode="same")
    last = -99
    for i in range(k, len(sm)-k):
        if sm[i] < sm[i-1] and sm[i] <= sm[i+1] and i-last > 10:
            last = i; LEAF_TIPS += 1

# ---- 8) 图24 网格复核：格数 / 灰模线密度（只登记形态，不冒充读数）----
M = np.asarray(Image.open(MESH).convert("L"), float)
MINK = M < 170
MESH_COLS = 3; MESH_ROWS = 2
grid_density = float(MINK.mean())

# ---- 9) 装壶归一化：以束环跨距 ↔ 提耳跨距（沿用 fit 口径） ----
HM = json.load(open(str(ASSETS / "handle_measure.json")))
FIT = HM["fit"]
S = (2*FIT["ear"][0])/RING_SPAN      # 单位/px，新图独立标定
def U(px): return round(px*S, 6)

readings = [
    dict(name="束环跨距 RING_SPAN", px=RING_SPAN, unit=U(RING_SPAN), note="↔ 提耳跨距 2×0.667，定义新图标定 S"),
    dict(name="束环带宽", px=RING_Y_HI-RING_Y_LO, unit=U(RING_Y_HI-RING_Y_LO), note="扁鼓环上下唇"),
    dict(name="单侧环宽 RING_W", px=int(RING_W), unit=U(RING_W), note="环在 x 向的厚度"),
    dict(name="直杆径 BAR_D", px=int(BAR_D), unit=U(BAR_D), note="新图圆管径"),
    dict(name="直杆长 BAR_LEN", px=BAR_LEN, unit=U(BAR_LEN), note="束环下缘 → 弯钩起点"),
    dict(name="左杆内倾斜率", px=round(BAR_TILT_L, 5), unit=None, note="dx/dy，负=向上内收"),
    dict(name="右杆内倾斜率", px=round(BAR_TILT_R, 5), unit=None, note="dx/dy，正=向上外撇"),
    dict(name="底部两端跨距", px=HOOK_R-HOOK_L, unit=U(HOOK_R-HOOK_L), note="钩脚端口外缘"),
    dict(name="钩脚端口径 PORT_D", px=int(PORT_D), unit=U(PORT_D), note="90°弯后端面圆口"),
    dict(name="拱外缘跨距 ARCH_SPAN", px=ARCH_SPAN, unit=U(ARCH_SPAN), note="不含莲花"),
    dict(name="拱高（莲花顶→束环）", px=ARCH_H, unit=U(ARCH_H), note="含顶部莲花"),
    dict(name="莲花顶 y", px=ALL_TOP, unit=None, note="线描最上墨线"),
    dict(name="束环中心 y", px=round(RING_Y_MID, 1), unit=None, note="环带中位"),
    dict(name="左缘叶尖局部峰 LEAF_TIPS", px=LEAF_TIPS, unit=None, note="曲率代理读数，仅作形态参考，非精确计数"),
    dict(name="图24 灰模线密度", px=round(grid_density, 5), unit=None, note="六格拓扑网格复核，不冒充形制读数"),
]

out = dict(
    protocol="evaluation-spec-v2", extension="v2.4-handle-v24", version="v2.4",
    source=dict(line=os.path.basename(LINE), mesh=os.path.basename(MESH),
                box=list(BOX), ink_threshold=165,
                mesh_grid=f"{MESH_COLS}×{MESH_ROWS} 六格",
                grade="R2（用户新六视图逐行实测；与原稿 13 行 M 级、原图41 R 级分栏）"),
    scale=dict(unit_per_px=round(S, 8), anchor="束环跨距 ↔ 提耳跨距 2×0.667",
               note="与 v1.3 的 S=0.00164854 属不同图源标定，不混用"),
    front=dict(all_top=ALL_TOP, all_bot=ALL_BOT,
               ring_y=[RING_Y_LO, RING_Y_HI], ring_mid=round(RING_Y_MID, 2),
               ring_l=RING_L, ring_r=RING_R, ring_span=RING_SPAN, ring_w=int(RING_W),
               arch_span=ARCH_SPAN, arch_h=ARCH_H, lotus_top=ALL_TOP,
               bar_d=int(BAR_D), bar_len=BAR_LEN,
               bar_tilt=[round(BAR_TILT_L, 5), round(BAR_TILT_R, 5)],
               hook_l=HOOK_L, hook_r=HOOK_R, port_d=int(PORT_D),
               leaf_tips_proxy=LEAF_TIPS, mesh_ink_density=round(grid_density, 5)),
    readings=readings, n=len(readings),
    morphology=dict(
        arch="管状拱，沿拱弧被连续交错尖叶包覆（鳞片状叠压），叶缝间可见本体管网格",
        leaves="单侧约 4–5 片沿拱方向分段、环向交替；叶尖朝拱顶方向叠压，不是并行双排",
        lotus="拱顶多层莲花：中心莲蓬/花心球瓣 + 外层 5–6 片大尖瓣仰起 + 内层错开小尖瓣",
        ring="束环为扁鼓形圆箍，有上下唇、中段鼓起，非普通圆环",
        hook="直杆垂直略内倾，底端 90° 圆角弯出短钩脚，端口为可见圆口/圆封端面",
        views="六视图：正视 / 45° / 侧视 / 背视 / 俯视低角 ×2，均为同一件"),
    honest="形态条目为 R2 级目读拟合与逐行读数，非原稿证据；不替代像素级贴合，不改写既有判据",
)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("MEASURE_V24", OUT, os.path.getsize(OUT), "bytes · S =", round(S, 8))
for r in readings: print(" ", r["name"], r["px"], r["unit"] if r["unit"] is not None else "")
