# -*- coding: utf-8 -*-
"""铸铁壶自主复刻 · 核心闭环（第 1 部分：参考轮廓提取 + 冻结判据）

与 P1 的区别：P1 拿「UV 经纬线」当比对对象，与模型面边集非同类 → 0/4 FAIL。
本轮把评价对象换成**正交投影下可比的 silhouette 外轮廓**（最大外轮廓填充），
几何、投影、评价被同一张契约绑定；判据预注册后冻结，不放大 τ、不合并总分、不事后改口径。

输出 assets/rep_spec.json（冻结协议）、assets/rep_ref.json（三格参考轮廓数据）
"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
W = np.asarray(Image.open(os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")).convert("RGB")).astype(int)
CY0 = (W[:, :, 1] > 100) & (W[:, :, 2] > 100) & (W[:, :, 0] < W[:, :, 1]-20)
# 水平尺寸线清理：P0 实测 y316/475/1064/1123 是连续 200–400px 的长尺寸线，
# 器物 UV 纬线是断续 2–12px 小段。按「连续段 >80px」精准剔除，不伤器物线。
CY = CY0.copy()
for y in range(CY.shape[0]):
    xx = np.where(CY0[y])[0]
    if len(xx) < 2: continue
    cuts = np.where(np.diff(xx) > 1)[0]
    segs = np.split(xx, cuts+1)
    for s in segs:
        if len(s) > 80: CY[y, s[0]:s[-1]+1] = False
N_HLINE = int((CY0 & ~CY).sum())
# 贯穿式视口框/标注竖线剔除：它们在 ROI 每一行都贡献一个端点，
# 使「最左最右填充」把空白区填成满格假轮廓；器物竖棱只占局部高度。
# 判据：列亮像素数 > 0.75 × ROI 高度（P0 实测 x26=634/800、x912=604/740、
# x1410=399/470 均命中；壶身棱 x53=285、x431=294 不命中）。
N_VLINE = 0
ROI_LIST = [(40,540,375,1100),(600,920,360,1100),(955,1420,560,1010)]
for (a0,a1,b0,b1) in ROI_LIST:
    cnt = CY[b0:b1,a0:a1].sum(0)
    for j in np.where(cnt > 0.75*(b1-b0))[0]:
        x = a0+int(j); CY[b0:b1, max(0,x-2):x+3] = False; N_VLINE += 1

# ---- 三格 ROI（与 P1 实测同源，边界由青线密度与视口框联合定界）----
CELLS = dict(L=(40, 540, 375, 1100), M=(600, 920, 360, 1100), R=(955, 1420, 560, 1010))

def extract(cell):
    """逐行最左/最右青线 → 最大外轮廓填充；剔除孤立短行（标注残线）"""
    x0, x1, y0, y1 = cell
    sub = CY[y0:y1, x0:x1]
    mask = np.zeros(sub.shape, bool)
    rows = []
    for i in range(sub.shape[0]):
        xx = np.where(sub[i])[0]
        if len(xx) > 10:
            mask[i, xx.min():xx.max()+1] = True
            rows.append((y0+i, x0+xx.min(), x0+xx.max()))
    # 孤立短行（宽度 < 邻域中位 1/3）视作标注残线，剔除
    w = np.array([q[2]-q[1] for q in rows])
    keep = np.ones(len(rows), bool)
    for i in range(2, len(rows)-2):
        med = np.median(w[max(0,i-4):i+5])
        if w[i] < med/3: keep[i] = False
    rows = [q for q, k in zip(rows, keep) if k]
    # 标注层清洗：P0 判 FAIL 的尺寸线（x26 / x912 / x1410）是**离群极值端点**，
    # 器物轮廓是局部连续曲线。用 21 行滚动窗口中位数剔端点离群，自动分离标注层，
    # 不用手工坐标清单；被剔端点数登记留痕。
    lo0 = np.array([q[1] for q in rows], float); hi0 = np.array([q[2] for q in rows], float)
    lm = np.array([np.median(lo0[max(0,i-10):i+11]) for i in range(len(rows))])
    hm = np.array([np.median(hi0[max(0,i-10):i+11]) for i in range(len(rows))])
    bad = (np.abs(lo0-lm) > 25) | (np.abs(hi0-hm) > 25)
    n_bad = int(bad.sum())
    rows = [[q[0], (lm[i] if abs(lo0[i]-lm[i]) > 25 else q[1]),
             (hm[i] if abs(hi0[i]-hm[i]) > 25 else q[2])] for i, q in enumerate(rows)]
    # 行间闭合：UV 网格是离散横线，逐行提取会留下大量断行，
    # 「最大外轮廓填充」须把间隔 ≤6 行的缺口线性插值补齐，否则 XOR 测的是尺子断行而非形制。
    yy = np.array([q[0]-y0 for q in rows]); lo = np.array([q[1]-x0 for q in rows]); hi = np.array([q[2]-x0 for q in rows])
    filled = np.zeros(sub.shape, bool); gaps = 0
    for r in range(sub.shape[0]):
        j = np.searchsorted(yy, r)
        a, b = j-1, j
        if a < 0 or b >= len(yy):
            if a < 0: a = b = 0
            else: a = b = len(yy)-1
        if yy[b]-yy[a] <= 6 and yy[a] <= r <= yy[b]:
            if yy[a] != yy[b] and (r-yy[a]) and (yy[b]-r): gaps += 1
            u = (r-yy[a])/max(1, yy[b]-yy[a])
            L = int(lo[a]+(lo[b]-lo[a])*u); R = int(hi[a]+(hi[b]-hi[a])*u)
        elif a >= 0 and abs(r-yy[a]) <= 3:
            L, R = int(lo[a]), int(hi[a]); gaps += 1
        elif b < len(yy) and abs(yy[b]-r) <= 3:
            L, R = int(lo[b]), int(hi[b]); gaps += 1
        else: continue
        filled[r, max(0, L):min(sub.shape[1], R+1)] = True
    return filled, rows, dict(gaps=gaps, endpoints_cleaned=n_bad)

REF = {}
for k, c in CELLS.items():
    m, rows, qc = extract(c)
    REF[k] = dict(mask=m, rows=rows, cell=c, clean=qc,
                  boundary=np.array([(q[2], q[0]) for q in rows] + [(q[1], q[0]) for q in rows], float))
    print("REF", k, "行", len(rows), "填充像素", int(m.sum()))

# ---- 格内标定：由 R 级逐行实测器形宽度定 s 与中心（不用 P0 那组矛盾标注）----
# 左格直壁宽 464 px ↔ 模型半宽 1.0；中格 267 px、右格 446 px 为同器形的另两视
LW, MW, RW = 464.0, 267.0, 446.0
CAL = dict(L=dict(s=LW/2, cx=285.0, y0=1040.0),
           M=dict(s=MW/2, cx=750.0, y0=1060.0),
           R=dict(s=RW/2, cx=1188.0, y0=None))
# 说明：中格是侧视（壶深方向），右格是俯视（x–z 平面），各自 s/cx 由格内轮廓实测中位定

# ---- 冻结协议（预注册，之后任何轮次不得改）----
SPEC = dict(
    version="rep-spec-v2", frozen=True,
    title="铸铁壶自主复刻 · 冻结判据协议 v2（ROI 排除标注带，阈值不变）",
    v1_note="v1 ROI 含标注带：L 的 y316 壶宽尺寸线/视口上边 y368、R 的 y475 尺寸线，"
            "使逐行外轮廓在器物起始行之上产生 450px 假轮廓与 164px Haus 离群。"
            "v2 按 P0 逐行实测标注线位置把 ROI 起点移到器物起始行（L 375 / R 560），"
            "三格 × 三指标与全部阈值一字不改；v1 分数标 NOT_COMPARABLE，不继承、不合并。",
    evaluation_object="正交投影 silhouette 最大外轮廓填充（模型与参考同类对象）",
    cells={k: dict(roi=list(v), s=CAL[k]["s"], cx=CAL[k]["cx"]) for k, v in CELLS.items()},
    metrics=dict(
        xor=dict(formula="|M XOR R| / |M OR R| per cell", threshold=0.035,
                 note="三格各自独立判定，不合并总分"),
        width=dict(formula="逐行 (|模型宽-参考宽|/参考宽) 的 p95", threshold=0.10),
        hausdorff=dict(formula="边界点双向最近邻 p95（像素）", threshold=6.0)),
    pass_rule="3 格 × 3 指标 = 9 条，全 PASS 才得标『复刻完成』；任一 FAIL 即 PARTIAL",
    locks=["不得放大阈值/τ", "不得合并总分或改归约", "不得事后改口径",
           "不得只报单向", "不得用 P0 矛盾标注作真值", "FAIL 不得包装成 PASS"],
    grade="R（像素逐行实测）/ A（结构推定）/ I（局部标注项不作开模值）",
    honest="读数来自 AI 生成 UV 线框，非实物取样；达标只证图像证据下的形制轮廓相容，不宣称开模尺寸",
)
json.dump(SPEC, open(os.path.join(A, "rep_spec.json"), "w"), ensure_ascii=False, indent=1)
json.dump(dict(cells={k: dict(rows=[[int(q[0]), int(q[1]), int(q[2])] for q in v["rows"]],
                                    cell=[int(q) for q in v["cell"]]) for k, v in REF.items()}, cal=CAL),
          open(os.path.join(A, "rep_ref.json"), "w"), separators=(",", ":"))
# 供后续脚本用的 mask 缓存
np.savez_compressed(os.path.join(A, "rep_ref_masks.npz"),
                    **{k: v["mask"] for k, v in REF.items()})
print("SPEC_FROZEN · 3 格 × 3 指标 = 9 条 · XOR≤3.5% / 宽度p95≤10% / Haus95≤6px")
for k in REF: print("  ", k, "s", CAL[k]["s"], "cx", CAL[k]["cx"], "行数", len(REF[k]["rows"]))
