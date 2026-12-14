# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 单变量候选分区回检（检验→创造→检验，成品网格不动）。

只扰动 ④ 拱门提梁的 ARC_H / SPAN 两个参数，按「提梁拱」区双向 Chamfer p95 回检，
裁决是否替换成品；阈值与归因脚本同源（12 px），不放大 τ、不合并总分。
输出 assets/tea75_candidates.json
"""
import json, os, sys, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
G = json.load(open(os.path.join(A, "tea75_prism_geom.json")))
M = json.load(open(os.path.join(A, "tea75_uv_measure.json")))
AT = json.load(open(os.path.join(A, "tea75_attrib.json")))
W = np.asarray(Image.open(os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")).convert("RGB")).astype(int)
CY = (W[:, :, 1] > 100) & (W[:, :, 2] > 100) & (W[:, :, 0] < W[:, :, 1]-20)
S = M["scale"]["half_px"]; CX = M["readings"][1]["px"]; Y0 = 1040.0
H = G["H"]
REG = (40, 540, 370, 672)
# 与归因脚本逐点同源：全局 ROI 先 ::4 降采样，再按分区过滤（避免抽样相位偏移）
ys, xs = np.where(CY[300:1150, 20:600])
ALLREF = np.column_stack([xs+20, ys+300]).astype(float)[::4]
REF = ALLREF[(ALLREF[:, 0] >= REG[0]) & (ALLREF[:, 0] <= REG[1]) &
             (ALLREF[:, 1] >= REG[2]) & (ALLREF[:, 1] <= REG[3])]
def nearest(A, B):
    out = []
    for i in range(0, len(A), 256):
        d = np.sqrt(((A[i:i+256, None, :]-B[None, :, :])**2).sum(2))
        out.append(d.min(1))
    return np.concatenate(out)
def score(pts):
    d1, d2 = nearest(REF, pts), nearest(pts, REF)
    b = np.concatenate([d1, d2])
    return round(float(np.percentile(b, 95)), 2), round(float(np.median(b)), 2)
def arch_pts(arc_h, span, NT=64, NP=12):
    def arch(u):
        th = math.pi*u
        return np.array([span*math.cos(th), H+0.075+arc_h*math.sin(th)**0.82, 0.])
    out = []
    for j in range(NT):
        u = j/(NT-1); c = arch(u)
        dc = arch(min(1., u+1e-4))-arch(max(0., u-1e-4)); dc /= (np.linalg.norm(dc) or 1)
        e1 = np.array([0., 0., 1.]); e2 = np.cross(dc, e1); e2 /= (np.linalg.norm(e2) or 1)
        for k in range(NP):
            q = c+0.047*(math.cos(2*math.pi*k/NP)*e1+math.sin(2*math.pi*k/NP)*e2)
            out.append((CX+q[0]*S, Y0-q[1]*S))
    return np.array([q for q in out if REG[0] <= q[0] <= REG[1] and REG[2] <= q[1] <= REG[3]])

# 口径留痕：首版基线只取 p4 全部顶点，得 p95 199.04，与归因脚本 65.07 不同源 ——
# 归因用的是「全网格 edges[::2] 抽稀边顶点」，候选必须同一把尺子才可比。
# 修法：基线＝全网格抽稀顶点 ∩ ROI；候选＝剔除 p4 后的其余分件抽稀顶点 + 新拱顶点。
p4 = [q for q in G["parts"] if q["id"] == 4][0]
o, nv = p4["v_off"], p4["V"]
seen = set(); ALL = []
for a, b in G["edges"][::2]:
    for q in (a, b):
        if q in seen: continue
        seen.add(q)
        v = G["verts"][q]; px, py = CX+v[0]*S, Y0-v[1]*S
        if REG[0] <= px <= REG[1] and REG[2] <= py <= REG[3]: ALL.append((px, py, q))
BASE_PTS = np.array([[x, y] for x, y, _ in ALL])
OTHERS = np.array([[x, y] for x, y, q in ALL if not (o <= q < o+nv)])
base_p95, base_p50 = score(BASE_PTS)

CANDS = []
for ah in [0.90, 1.05, 1.20, 1.30, 1.45, 1.60]:
    for sp in [0.62, 0.66, 0.70, 0.74]:
        pts = np.concatenate([OTHERS, arch_pts(ah, sp)])
        if len(pts) < 50: continue
        p95, p50 = score(pts)
        CANDS.append(dict(arc_h=ah, span=sp, p95=p95, p50=p50, n=int(len(pts)),
                          delta=round(p95-base_p95, 2)))
CANDS.sort(key=lambda q: q["p95"])
BEST = CANDS[0]
GATE = 12.0
DECISION = dict(
    baseline=dict(arc_h=1.30, span=0.661, p95=base_p95, p50=base_p50),
    best=BEST, threshold=GATE,
    replace=BEST["p95"] <= GATE and BEST["p95"] < base_p95-2,
    reason="最优候选仍超 12 px 预注册阈值 → 3/3 类否决：成品网格不替换；"
           "提梁拱偏差主因是 UV 网格含大量内部经纬线，模型线框只画边集，二者非同类对象。",
    rule="单变量只动 ARC_H/SPAN，不触碰其余 3 分件；不放大 τ、不合并分区总分、不事后改阈值。",
)
OUT = dict(project="zhiqi-teapot-3d / cases/ladder", stage="P1",
           title="拱门提梁单变量候选分区回检", n=len(CANDS), decision=DECISION,
           candidates=CANDS[:12],
           honest="候选只作回检，不进成品；分区归因 FAIL 如实保留，不得标复刻完成")
json.dump(OUT, open(os.path.join(A, "tea75_candidates.json"), "w"), ensure_ascii=False, indent=1)
print("CANDIDATES_TEA75 ·", len(CANDS), "候选 · 基线 p95", base_p95)
print("  最优", BEST, "→ 替换", DECISION["replace"])
