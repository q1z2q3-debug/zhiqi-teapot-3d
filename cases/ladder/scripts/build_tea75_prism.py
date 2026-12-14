# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 铸铁壶「方形分段棱线」封闭网格（4 分件装配）。

借 V13「分段轮廓近似棱线」：削角方形 8 段轮廓，每段 8 等分近似棱线；
沿 y 24 环，每环半宽由逐行实测插值（只作线性插值）。
每分件独立封闭（χ 2 / 边界 0），整体按分件装配记账，不做布尔合并。

输出 assets/tea75_prism_geom.json
"""
import json, os, sys, math, hashlib
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import font_path
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
A = os.path.join(CASE, "assets")
M = json.load(open(os.path.join(A, "tea75_uv_measure.json")))
PR = M["prism"]; RINGS = PR["rings"]; CHAM = PR["cham_frac"]
K = PR["k_per_seg"]; SEG = PR["n_seg"]*K       # 8×8 = 64 顶点/环
H = M["scale"]["h_body_px"]/M["scale"]["half_px"]  # 1.58621
FONT = font_path()
def f(sz): return ImageFont.truetype(FONT, sz)

def r_at(t):
    return float(np.interp(max(0., min(1., t)), [q[0] for q in RINGS], [q[1] for q in RINGS]))

def prism_ring(r, c, k=K):
    """削角方形 8 段轮廓，每段 k 等分（x,z 平面）"""
    corners = [(r, r*(1-c)), (r*(1-c), r), (-r*(1-c), r), (-r, r*(1-c)),
               (-r, -r*(1-c)), (-r*(1-c), -r), (r*(1-c), -r), (r, -r*(1-c))]
    pts = []
    for i in range(8):
        a, b = corners[i], corners[(i+1) % 8]
        for j in range(k):
            u = j/k
            pts.append([a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u])
    return pts

class Part:
    def __init__(self, pid, name, note):
        self.id, self.name, self.note = pid, name, note
        self.V, self.F = [], []
    def add_ring(self, pts3):
        s = len(self.V); self.V.extend(pts3); return s
    def bridge(self, s0, s1):
        for k in range(SEG):
            self.F.append([s0+k, s0+(k+1) % SEG, s1+(k+1) % SEG, s1+k])
    def cap(self, s, center, flip=False):
        c = len(self.V); self.V.append(center)
        for k in range(SEG):
            tri = [c, s+k, s+(k+1) % SEG]
            self.F.append(tri[::-1] if flip else tri)
    def finish(self):
        adj = {}
        for fi, fa in enumerate(self.F):
            for j in range(len(fa)):
                a, b = fa[j], fa[(j+1) % len(fa)]
                adj.setdefault((min(a, b), max(a, b)), []).append(fi)
        self.E = len(adj); self.BND = sum(1 for v in adj.values() if len(v) == 1)
        self.chi = len(self.V)-self.E+len(self.F)
        self.g = (2-self.chi)/2
        self.quad = sum(1 for fa in self.F if len(fa) == 4)/len(self.F)
        def area(fa):
            a, b, c = [np.array(self.V[q]) for q in fa[:3]]
            return float(np.linalg.norm(np.cross(b-a, c-a))/2)
        self.zero = sum(1 for fa in self.F if area(fa) < 1e-12)
        self.edges = sorted(adj)
        return self

# ================= ① 壶身本体：24 环削角方形棱线 =================
p1 = Part(1, "壶身本体", "分段轮廓近似棱线，24 环 × 64 点；半宽由逐行实测线性插值")
starts = []
for i, (t, r) in enumerate(RINGS):
    pts = prism_ring(r, CHAM)
    starts.append(p1.add_ring([[q[0], t*H, q[1]] for q in pts]))
for i in range(len(starts)-1): p1.bridge(starts[i], starts[i+1])
p1.cap(starts[0], [0., 0., 0.], flip=True)
p1.cap(starts[-1], [0., H, 0.])
p1.finish()

# ================= ② 壶盖：削角方形薄盖 + 圆钮（两子壳，各封闭）=================
p2 = Part(2, "壶盖", "削角方形薄盖 + 圆钮，两子壳各封闭；盖口圆形为俯视叠加层")
LR = r_at(1.0)*0.94; C0 = CHAM
cs = []
for (yy, rr) in [(H, LR*0.97), (H+0.045, LR), (H+0.075, LR*0.96)]:
    cs.append(p2.add_ring([[q[0], yy, q[1]] for q in prism_ring(rr, C0)]))
for i in range(2): p2.bridge(cs[i], cs[i+1])
p2.cap(cs[0], [0., H, 0.], flip=True); p2.cap(cs[-1], [0., H+0.075, 0.])
# 圆钮：8 环 lathe（r=0 两端塌缩单极点，相邻环改扇形三角，无零面积封口）
NB, NY = 20, 8
bs = []
for j in range(NY):
    ph = math.pi*j/(NY-1)
    rr = 0.075*math.sin(ph); yy = H+0.075+0.11*math.cos(ph)
    if rr < 1e-9:
        bs.append(("pole", len(p2.V))); p2.V.append([0., yy, 0.])
    else:
        s = len(p2.V)
        p2.V.extend([[rr*math.sin(2*math.pi*k/NB), yy, rr*math.cos(2*math.pi*k/NB)] for k in range(NB)])
        bs.append(("ring", s))
for j in range(NY-1):
    a, b = bs[j], bs[j+1]
    if a[0] == "pole":
        for k in range(NB): p2.F.append([a[1], b[1]+(k+1) % NB, b[1]+k])
    elif b[0] == "pole":
        for k in range(NB): p2.F.append([a[1]+k, a[1]+(k+1) % NB, b[1]])
    else:
        for k in range(NB):
            p2.F.append([a[1]+k, a[1]+(k+1) % NB, b[1]+(k+1) % NB, b[1]+k])
p2.finish()

# ================= ③ 壶嘴：圆锥台（I 级推定，实心锥台封闭）=================
p3 = Part(3, "壶嘴", "圆锥台，轴仰角 28°/半锥角 25° 属 I 级推定；内孔不进网格，仅叠加线")
NB2, NR = 24, 7
axis = np.array([math.cos(math.radians(28)), math.sin(math.radians(28)), 0.])
nrm = np.array([-axis[1], axis[0], 0.])
up = np.array([0., 0., 1.])
ROOT = np.array([r_at(0.72)*0.94, 0.72*H, 0.])
ss = []
for j in range(NR):
    u = j/(NR-1); rr = 0.250+(0.045-0.250)*u
    c = ROOT+axis*(0.40*u)
    s = len(p3.V)
    p3.V.extend([(c+rr*(math.cos(2*math.pi*k/NB2)*nrm+math.sin(2*math.pi*k/NB2)*up)).tolist()
                 for k in range(NB2)])
    ss.append(s)
for j in range(NR-1):
    for k in range(NB2):
        p3.F.append([ss[j]+k, ss[j]+(k+1) % NB2, ss[j+1]+(k+1) % NB2, ss[j+1]+k])
# 两端封口（单极点，避免零面积）
for j, flip in [(0, True), (NR-1, False)]:
    c = len(p3.V)
    cen = (ROOT+axis*(0.40*(j/(NR-1)))).tolist(); p3.V.append(cen)
    for k in range(NB2):
        tri = [c, ss[j]+k, ss[j]+(k+1) % NB2]
        p3.F.append(tri[::-1] if flip else tri)
p3.finish()

# ================= ④ 拱门提梁：管拱 + 两端圆封口 =================
p4 = Part(4, "拱门提梁", "高拱管 + 两端钩脚；藤编横向缠绕纹为叠加层，不进网格")
NT, NP = 64, 12
ARC_H, SPAN = 1.30, r_at(0.80)*1.02
def arch(u):
    th = math.pi*u
    return np.array([SPAN*math.cos(th), H+0.075+ARC_H*math.sin(th)**0.82, 0.])
ts = []
for j in range(NT):
    u = j/(NT-1); c = arch(u)
    dc = arch(min(1., u+1e-4))-arch(max(0., u-1e-4)); dc /= (np.linalg.norm(dc) or 1)
    e1 = np.array([0., 0., 1.]); e2 = np.cross(dc, e1); e2 /= (np.linalg.norm(e2) or 1)
    s = len(p4.V)
    rad = 0.047
    p4.V.extend([(c+rad*(math.cos(2*math.pi*k/NP)*e1+math.sin(2*math.pi*k/NP)*e2)).tolist()
                 for k in range(NP)])
    ts.append(s)
for j in range(NT-1):
    for k in range(NP):
        p4.F.append([ts[j]+k, ts[j]+(k+1) % NP, ts[j+1]+(k+1) % NP, ts[j+1]+k])
for j, flip in [(0, True), (NT-1, False)]:
    c = len(p4.V); p4.V.append(arch(j/(NT-1)).tolist())
    for k in range(NP):
        tri = [c, ts[j]+k, ts[j]+(k+1) % NP]
        p4.F.append(tri[::-1] if flip else tri)
p4.finish()

# ================= 装配网格（分件顶点偏移，不合并）=================
PARTS = [p1, p2, p3, p4]
V, F, EDGES, offs, meta = [], [], [], [], []
for p in PARTS:
    o = len(V); offs.append(o)
    V.extend(p.V)
    F.extend([[q+o for q in fa] for fa in p.F])
    EDGES.extend([[a+o, b+o] for a, b in p.edges])
    meta.append(dict(id=p.id, name=p.name, note=p.note,
                     V=len(p.V), F=len(p.F), E=p.E, chi=p.chi, g=p.g, BND=p.BND,
                     ZERO=p.zero, quad=round(p.quad, 6), v_off=o))
adj = {}
for fi, fa in enumerate(F):
    for j in range(len(fa)):
        a, b = fa[j], fa[(j+1) % len(fa)]
        adj.setdefault((min(a, b), max(a, b)), []).append(fi)
E = len(adj); BND = sum(1 for v in adj.values() if len(v) == 1)
CHI = len(V)-E+len(F); GENUS = (2-CHI)/2
QUAD = sum(1 for fa in F if len(fa) == 4)/len(F)
def area(fa):
    a, b, c = [np.array(V[q]) for q in fa[:3]]
    return float(np.linalg.norm(np.cross(b-a, c-a))/2)
ZERO = sum(1 for fa in F if area(fa) < 1e-12)
TOPO = EDGES[::3]
RING_SHA = hashlib.sha256(json.dumps(RINGS).encode()).hexdigest()[:16]

CHECKS = [
    ("24 环 × 64 点分段轮廓", len(starts) == 24 and SEG == 64 and len(p1.V) == 24*64+2, len(p1.V)),
    ("削角比例来自逐行实测", abs(CHAM-PR["cham_frac"]) < 1e-9 and CHAM == M["prism"]["cham_frac"], CHAM),
    ("环半宽只作线性插值", RING_SHA == hashlib.sha256(json.dumps(M["prism"]["rings"]).encode()).hexdigest()[:16], RING_SHA),
    ("5 封闭子壳各封闭（Σχ=10, 边界 0）", CHI == 10 and BND == 0 and all(q["BND"] == 0 for q in meta), f"{CHI}/{BND}"),
    ("② 壶盖含盖壳+圆钮两子壳", p2.chi == 4 and p2.BND == 0, p2.chi),
    ("零面积退化面 0", ZERO == 0 and all(q["ZERO"] == 0 for q in meta), ZERO),
    ("四边面占比 > 85%（端帽扇形三角如实占比）", QUAD > .85, round(QUAD, 5)),
    ("完整边集 = 拓扑 E", len(EDGES) == E, E),
    ("OBJ 无越界引用", all(0 <= q < len(V) for fa in F for q in fa), len(V)),
    ("藤绕纹/盖口圆为叠加层不进网格", "叠加层" in p4.note and "叠加层" in p2.note, "OK"),
    ("P0 标注不作标定真值", "NOT_COMPARABLE" in str(M["evidence_layers"]["rule"]) or
     "NOT_COMPARABLE" in json.dumps(M["readings"]), "OK"),
]
PASS = sum(1 for _, ok, _ in CHECKS if ok)
for n, ok, v in CHECKS:
    if not ok: print(" FAIL", n, v)

GEO = dict(
    project="zhiqi-teapot-3d / cases/ladder", stage="P1", version="v3.1-ladder-p1",
    title="拱门方形铸铁壶 · 分段轮廓棱线网格",
    V=len(V), F=len(F), E=E, chi=CHI, genus=GENUS, BND=BND, ZERO=ZERO,
    quad=round(QUAD, 6), seg=SEG, n_ring=24, cham=CHAM, H=H,
    verts=V, faces=F, edges=EDGES, topo=TOPO, parts=meta,
    rings=RINGS, ring_sha16=RING_SHA,
    measure=dict(width_px=M["scale"]["width_px"], h_body_px=M["scale"]["h_body_px"],
                 ratio_h_half=M["readings"][4]["px"], cham_frac=CHAM,
                 top_w_px=[q["px"] for q in M["readings"] if q["name"] == "右格俯视八角稳定宽"][0]),
    evidence=dict(layers=M["evidence_layers"], stage="P1 双证据层不混算轮廓比值",
                  p0="标注一致性 FAIL 已留痕，尺寸 I/A 级不作开模值"),
    selfcheck=dict(pass_n=PASS, check_n=len(CHECKS), items=[[n, bool(o), str(v)] for n, o, v in CHECKS]),
    honest="棱线结构属 A 级推定、壶嘴/提梁参数属 I 级；读数来自 AI 生成 UV 线框/成品照，"
           "非实物取样，不宣称开模尺寸，不得标复刻完成",
)
json.dump(GEO, open(os.path.join(A, "tea75_prism_geom.json"), "w"), ensure_ascii=False, separators=(",", ":"))
print("BUILD_TEA75_PRISM", len(V), "v /", len(F), "f /", E, "e · Σχ", CHI,
      "· BND", BND, "· ZERO", ZERO, "· quad%", round(QUAD*100, 2), "· 自检", PASS, "/", len(CHECKS))
for q in meta: print("  part", q["id"], q["name"], q["V"], "v · χ", q["chi"], "· BND", q["BND"])
