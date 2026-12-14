# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 双证据层分区归因 + 矢量完整拓扑线框四视图。

归因：模型正交投影到图75 左格像素坐标，与 UV 青线逐行轮廓做双向最近邻，
按分件 ROI 拆开报 p95/中位；不刷分、不改阈值、FAIL 如实留。
四视图：全部唯一面边逐视全画、深度五档、正/侧/俯/轴测同一网格同一比例，纯 SVG。
输出 assets/tea75_attrib.json、tea75_topo_edges.json、tea75_topo_views.json、
     压手杯同名口径的「铸铁壶_完整拓扑线框四视图.svg/.png」
"""
import json, os, sys, math, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG, font_path

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
A = os.path.join(CASE, "assets")
G = json.load(open(os.path.join(A, os.environ.get("TEA_GEOM","tea75_prism_geom.json"))))
M = json.load(open(os.path.join(A, "tea75_uv_measure.json")))
W = np.asarray(Image.open(os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")).convert("RGB")).astype(int)
CY = (W[:, :, 1] > 100) & (W[:, :, 2] > 100) & (W[:, :, 0] < W[:, :, 1]-20)
FONT = font_path()
def f(sz): return ImageFont.truetype(FONT, sz)
V, FACES, E_N = G["verts"], G["faces"], G["E"]

# ================= 1) 双证据层分区归因 =================
S = M["scale"]["half_px"]; CX = M["readings"][1]["px"]; Y0 = 1040.0   # y=0 → 底收
TOP_Y = 672.0
def to_px(q):
    return (CX+q[0]*S, Y0-q[1]*S)
# 模型投影边缘点（用抽稀边集，均匀取样）
EUSED = G["edges"][::2]
model_pts = []
seen = set()
for a, b in EUSED:
    for q in (a, b):
        if q in seen: continue
        seen.add(q)
        p = to_px(V[q])
        if 0 < p[0] < 600 and 300 < p[1] < 1150: model_pts.append(p)
model_pts = np.array(model_pts)
# 参考青线（左格 ROI，降采样）
ys, xs = np.where(CY[300:1150, 20:600])
ref_all = np.column_stack([xs+20, ys+300]).astype(float)
ref_all = ref_all[::4]
REGIONS = {
    "壶身直壁": (40, 540, 700, 1040),
    "提梁拱":   (40, 540, 370, 672),
    "壶嘴":     (510, 600, 650, 900),
    "盖与钮":   (200, 380, 620, 690),
}
def nearest(A, B):
    if len(A) == 0 or len(B) == 0: return None
    out = []
    for i in range(0, len(A), 256):
        d = np.sqrt(((A[i:i+256, None, :]-B[None, :, :])**2).sum(2))
        out.append(d.min(1))
    return np.concatenate(out)
ATTR = {}
for name, (x0, x1, y0, y1) in REGIONS.items():
    r = ref_all[(ref_all[:, 0] >= x0) & (ref_all[:, 0] <= x1) &
                (ref_all[:, 1] >= y0) & (ref_all[:, 1] <= y1)]
    m = model_pts[(model_pts[:, 0] >= x0) & (model_pts[:, 0] <= x1) &
                  (model_pts[:, 1] >= y0) & (model_pts[:, 1] <= y1)]
    if len(r) == 0 or len(m) == 0:
        ATTR[name] = dict(n_ref=len(r), n_model=len(m), verdict="NO_DATA"); continue
    d1 = nearest(r, m); d2 = nearest(m, r)
    both = np.concatenate([d1, d2])
    ATTR[name] = dict(n_ref=int(len(r)), n_model=int(len(m)),
                      p50=round(float(np.median(both)), 2),
                      p95=round(float(np.percentile(both, 95)), 2),
                      ref_to_model_p95=round(float(np.percentile(d1, 95)), 2),
                      model_to_ref_p95=round(float(np.percentile(d2, 95)), 2),
                      verdict="PASS" if np.percentile(both, 95) <= 12 else "FAIL")
N_PASS = sum(1 for q in ATTR.values() if q.get("verdict") == "PASS")
ATTR_OUT = dict(
    project="zhiqi-teapot-3d / cases/ladder", stage="P1",
    title="双证据层分区归因（模型正交投影 ↔ 图75 UV 青线）",
    scale=dict(px_per_unit=S, cx=CX, y0=Y0, note="模型半宽=1.0 ↔ 232 px；y=0 ↔ 底收 y1040"),
    regions=ATTR, pass_n=N_PASS, check_n=len(REGIONS),
    verdict="PARTIAL" if N_PASS < len(REGIONS) else "PASS",
    rule="阈值 12 px 预注册；不按分件合并总分、不放大 τ、不事后改口径；FAIL 如实留",
    honest="UV 网格是曲面经纬而非正交轮廓，偏差含 UV 密度与透视/标注线，不等同形制误差",
)
json.dump(ATTR_OUT, open(os.path.join(A, os.environ.get("TEA_ATTR","tea75_attrib.json")), "w"), ensure_ascii=False, indent=1)

# ================= 2) 矢量完整拓扑四视图 =================
adj = {}
for fi, fa in enumerate(FACES):
    for j in range(len(fa)):
        a, b = fa[j], fa[(j+1) % len(fa)]
        adj.setdefault((min(a, b), max(a, b)), []).append(fi)
EDGES = sorted(adj); assert len(EDGES) == E_N
YAW, PITCH = math.radians(35), math.radians(22)
def rot(q):
    x, y, z = q; cy, sy, cp, sp = math.cos(YAW), math.sin(YAW), math.cos(PITCH), math.sin(PITCH)
    X = x*cy+z*sy; Z = -x*sy+z*cy
    return (X, y*cp-Z*sp, y*sp+Z*cp)
VIEWS = [
    dict(key="front", title="① 正视 FRONT", proj=lambda q: (q[0], q[1]), depth=lambda q: q[2]),
    dict(key="side",  title="② 侧视 SIDE",  proj=lambda q: (q[2], q[1]), depth=lambda q: q[0]),
    dict(key="top",   title="③ 俯视 TOP",   proj=lambda q: (q[0], -q[2]), depth=lambda q: q[1]),
    dict(key="iso",   title="④ 轴测立体 ISO", proj=lambda q: (rot(q)[0], rot(q)[1]), depth=lambda q: rot(q)[2]),
]
for v in VIEWS:
    pts = [v["proj"](q) for q in V]
    v["xmin"], v["xmax"] = min(p[0] for p in pts), max(p[0] for p in pts)
    v["ymin"], v["ymax"] = min(p[1] for p in pts), max(p[1] for p in pts)
    ds = [v["depth"](q) for q in V]
    v["dmin"], v["dmax"] = min(ds), max(ds)
SCALE, CELL_W, CELL_H = 200.0, 700.0, 760.0
PAD_L, PAD_T = 40.0, 96.0
ORIGIN = [(PAD_L, PAD_T), (PAD_L+CELL_W, PAD_T), (PAD_L, PAD_T+CELL_H), (PAD_L+CELL_W, PAD_T+CELL_H)]
Wi, Hi = int(PAD_L*2+CELL_W*2), int(PAD_T+CELL_H*2+70)
def to_sv(v, idx, q):
    ox, oy = ORIGIN[idx]; p = v["proj"](q)
    cx, cy = (v["xmin"]+v["xmax"])/2, (v["ymin"]+v["ymax"])/2
    return (ox+CELL_W/2+(p[0]-cx)*SCALE, oy+CELL_H/2-(p[1]-cy)*SCALE)
def fmt(x):
    s = "%.1f" % x
    return s[:-2] if s.endswith(".0") else s
LEVELS, LEVEL_COL, WBOUND = 5, ["#2f3f4a", "#4a6270", "#6c8490", "#96a8ae", "#c4cdd0"], 0.34
def seg_groups(idx):
    v = VIEWS[idx]; bk = [[] for _ in range(LEVELS)]
    for a, b in EDGES:
        d = (v["depth"](V[a])+v["depth"](V[b]))/2
        li = min(LEVELS-1, int((d-v["dmin"])/(v["dmax"]-v["dmin"]+1e-12)*LEVELS))
        x1, y1 = to_sv(v, idx, V[a]); x2, y2 = to_sv(v, idx, V[b])
        bk[li].append("M%s,%sL%s,%s" % (fmt(x1), fmt(y1), fmt(x2), fmt(y2)))
    return bk
ALLB = [seg_groups(i) for i in range(4)]
def esc(s): return html.escape(str(s))
sv = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (Wi, Hi, Wi, Hi),
      '<title>拱门方形铸铁壶 · 矢量完整拓扑线框四视图</title>',
      '<desc>分段轮廓近似棱线；4 分件 / 5 封闭子壳；全部 %d 条唯一面边逐视全画；深度五档；纯矢量零外链。</desc>' % E_N,
      '<rect width="100%" height="100%" fill="#f8f5ec"/>',
      '<g font-family="\'WenQuanYi Micro Hei\',\'Noto Serif CJK SC\',serif">',
      '<text x="%s" y="42" font-size="28" fill="#33322f" text-anchor="middle">拱门方形铸铁壶 · 分段轮廓棱线 · 矢量完整拓扑四视图</text>' % fmt(Wi/2),
      '<text x="%s" y="70" font-size="15" fill="#78746b" text-anchor="middle">同一份装配网格正交派生 ｜ 24 环 × 64 点削角方形 ｜ 全部 %d 条唯一面边，不抽稀</text>' % (fmt(Wi/2), E_N)]
for idx, v in enumerate(VIEWS):
    ox, oy = ORIGIN[idx]
    sv.append('<rect x="%s" y="%s" width="%s" height="%s" fill="#fbf9f2" stroke="#d9d2c0" stroke-width="1"/>' % (fmt(ox), fmt(oy), fmt(CELL_W), fmt(CELL_H)))
    sv.append('<text x="%s" y="%s" font-size="17" fill="#33322f" text-anchor="middle">%s</text>' % (fmt(ox+CELL_W/2), fmt(oy+26), esc(v["title"])))
    cx, cy = ox+CELL_W/2, oy+CELL_H/2
    sv.append('<path d="M%s,%sL%s,%sM%s,%sL%s,%s" stroke="#c9b9a4" stroke-width=".7" stroke-dasharray="7,5,2,5" fill="none"/>'
              % (fmt(cx), fmt(oy+40), fmt(cx), fmt(oy+CELL_H-30), fmt(ox+30), fmt(cy), fmt(ox+CELL_W-30), fmt(cy)))
    for li in range(LEVELS):
        sv.append('<path d="%s" stroke="%s" stroke-width="%s" fill="none" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
                  % ("".join(ALLB[idx][li]), LEVEL_COL[li], WBOUND*(1+0.12*li)))
y0 = PAD_T+CELL_H*2+16
sv.append('<g font-size="13" fill="#78746b">')
sv.append('<text x="40" y="%s">深度色阶（近→远）：</text>' % fmt(y0+12))
for li, c in enumerate(LEVEL_COL):
    sv.append('<rect x="%s" y="%s" width="44" height="4" fill="%s"/>' % (fmt(210+li*66), fmt(y0+4), c))
sv.append('<text x="%s" y="%s" text-anchor="end">完整边 %d ｜ %d v / %d f / %d e ｜ Σχ %d · 边界 %d · 分区归因 %d/%d</text>'
          % (fmt(Wi-40), fmt(y0+12), E_N, G["V"], G["F"], G["E"], G["chi"], G["BND"], N_PASS, len(REGIONS)))
sv.append('<text x="40" y="%s">削角比例 %s ｜ 24 环 × 64 点 ｜ 盖壳+圆钮两子壳 ｜ 自检 %d/%d</text>'
          % (fmt(y0+38), G["cham"], G["selfcheck"]["pass_n"], G["selfcheck"]["check_n"]))
sv.append('<text x="%s" y="%s" text-anchor="end" fill="#a8482f">纯矢量 · 零外链 · 读数来自 AI 生成 UV 线框，非实物取样</text>' % (fmt(Wi-40), fmt(y0+38)))
sv.append('</g></g></svg>')
SVG_PATH = os.path.join(A, os.environ.get("TEA_SVG","铸铁壶_完整拓扑线框四视图.svg"))
open(SVG_PATH, "w", encoding="utf-8").write("\n".join(sv))

# PNG 预览
im = Image.new("RGB", (Wi, Hi), (248, 245, 236)); d = ImageDraw.Draw(im)
d.text((Wi/2, 42), "拱门方形铸铁壶 · 分段轮廓棱线 · 矢量完整拓扑四视图", font=f(28), fill=(51,50,47), anchor="mm")
d.text((Wi/2, 70), "同一份装配网格正交派生 ｜ 24 环 × 64 点削角方形 ｜ 全部 %d 条唯一面边，不抽稀" % E_N,
       font=f(15), fill=(120,118,112), anchor="mm")
for idx, v in enumerate(VIEWS):
    ox, oy = ORIGIN[idx]
    d.rectangle([ox,oy,ox+CELL_W,oy+CELL_H], fill=(251,249,242), outline=(217,210,192))
    d.text((ox+CELL_W/2, oy+26), v["title"], font=f(17), fill=(51,50,47), anchor="mm")
    cx, cy = ox+CELL_W/2, oy+CELL_H/2
    d.line([cx,oy+40,cx,oy+CELL_H-30], fill=(201,185,164)); d.line([ox+30,cy,ox+CELL_W-30,cy], fill=(201,185,164))
    for li in range(LEVELS):
        col = tuple(int(LEVEL_COL[li][j:j+2], 16) for j in (1,3,5))
        for a, b in EDGES:
            dep = (v["depth"](V[a])+v["depth"](V[b]))/2
            if min(LEVELS-1, int((dep-v["dmin"])/(v["dmax"]-v["dmin"]+1e-12)*LEVELS)) != li: continue
            x1,y1 = to_sv(v,idx,V[a]); x2,y2 = to_sv(v,idx,V[b])
            d.line([x1,y1,x2,y2], fill=col)
d.text((40, y0+12), "深度色阶（近→远）：", font=f(13), fill=(120,118,112))
for li, c in enumerate(LEVEL_COL):
    d.rectangle([210+li*66,y0+4,210+li*66+44,y0+8], fill=tuple(int(c[j:j+2],16) for j in (1,3,5)))
d.text((Wi-40, y0+12), "完整边 %d ｜ %d v / %d f / %d e ｜ Σχ %d · 边界 %d · 分区归因 %d/%d"
       % (E_N,G["V"],G["F"],G["E"],G["chi"],G["BND"],N_PASS,len(REGIONS)), font=f(13), fill=(120,118,112), anchor="ra")
d.text((40, y0+38), "削角比例 %s ｜ 24 环 × 64 点 ｜ 盖壳+圆钮两子壳 ｜ 自检 %d/%d"
       % (G["cham"],G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]), font=f(13), fill=(120,118,112))
PNG = os.path.join(A, os.environ.get("TEA_PNG","铸铁壶_完整拓扑线框四视图.png")); im.save(PNG, "PNG", optimize=True)

json.dump(dict(edges=EDGES, E=E_N, levels=LEVELS, scale=SCALE,
               cell=[CELL_W,CELL_H], origin=ORIGIN, views=[v["key"] for v in VIEWS]),
          open(os.path.join(A,os.environ.get("TEA_EDGES","tea75_topo_edges.json")),"w"), separators=(",", ":"))
META = dict(svg=os.path.basename(SVG_PATH), png=os.path.basename(PNG),
            svg_bytes=os.path.getsize(SVG_PATH), png_bytes=os.path.getsize(PNG),
            W=Wi, H=Hi, scale=SCALE, views=[v["title"] for v in VIEWS],
            n_edges=E_N, n_segments=4*E_N, n_levels=LEVELS, n_paths=4*LEVELS+6,
            honest="完整边集由成品网格真算；深度色阶为可视化分层，不改几何；读数非实物取样")
json.dump(META, open(os.path.join(A,os.environ.get("TEA_VIEWS","tea75_topo_views.json")), "w"), ensure_ascii=False, indent=1)
print("ATTR_TEA75", ATTR_OUT["verdict"], N_PASS, "/", len(REGIONS))
for k, q in ATTR.items(): print(" ", k, q)
print("TOPO_TEA75", META["svg_bytes"], "bytes ·", E_N, "边 × 4 =", META["n_segments"], "线段")
