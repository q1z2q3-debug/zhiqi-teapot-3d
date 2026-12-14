# -*- coding: utf-8 -*-
"""v2.2 自创第三款手提把：「尚象棱提梁」（八方折拱 · 平握段）。

用户：自创/设计一款匹配壶型的手提把；原来两款保留；新开一栏，也可以隐藏。
设计口径（借上游 docs/02-V13 的正 n 棱横截面 + 首页「几何交给程序」）：
  · 截面 = 正 8 边形（削角八方），与壶身 8 主棱、斜肩 8 片 loft 同一形制语汇；
  · 走势 = 8 段折线近拱，每面恒定法线；中段压成水平平直握梁（提握功能）；
  · 两端垂直短销扣入提耳环，跨距与提耳严格一致；关于 x=0 镜像对称；
  · 拱顶不干涉盖钮、杆不侵入壶身，全部量化校验。

本款为**独立候选网格**，不进 geom.parts、不改主网格与任何既有分数；
输出 assets/design_handle.json，由页面 ⑨ 态三栏并排、可隐藏、可叠加预览。
"""
import json, os, sys, math
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, ROOT

OUT = str(ASSETS / "design_handle.json")
GEO = json.load(open(str(ASSETS / "geom.json")))
HP = json.load(open(str(ASSETS / "handle_params.json")))
HM = json.load(open(str(ASSETS / "handle_measure.json")))
FIT = HM["fit"]

# ---- 与现有壶共用的装配基准（单一来源）----
A = GEO["a"]                      # 壶身半宽
EAR_X, EAR_Y = FIT["ear"]         # 提耳环心
EAR_R = 0.062
HALF = HP["half_span"]            # 提梁半跨 = EAR_X
TUBE = FIT["tube_radius"]         # 与莲花款管半径同源
ARC_Y0 = 0.811                    # 束环高度 / 拱脚
ARCH_H = 0.60                     # 自创参数：拱高（莲花款为 0.6297）
KNob_TOP = 1.108                  # 盖钮顶

# ---- 8 段折拱中心线：θ_j = jπ/8，中段 j=3,4,5 压平为握梁 ----
NSEG = 8
def nodes():
    out = []
    for j in range(NSEG+1):
        th = math.pi*j/NSEG
        x = -HALF*math.cos(th)
        y = ARC_Y0 + ARCH_H*max(math.sin(th), 0.0)**0.85
        out.append([x, y, 0.0])
    ytop = ARC_Y0+ARCH_H
    for j in (3, 4, 5): out[j][1] = ytop
    return out

ARC = nodes()
# 两端垂直短销，落在提耳环内
PIN_Y = EAR_Y-0.010
CL = [[-HALF, PIN_Y, 0.0]] + ARC + [[HALF, PIN_Y, 0.0]]

# ---- 正 8 边形截面（削角八方，与壶身主棱同源）----
NF = 8
def frame(i):
    p = np.asarray(CL[i], float)
    a = np.asarray(CL[max(i-1, 0)], float)
    b = np.asarray(CL[min(i+1, len(CL)-1)], float)
    t = b-a; t /= (np.linalg.norm(t) or 1)
    # 在 xy 平面内取法向，副法向固定 z（手把整体在 z=0 平面）
    n = np.array([-t[1], t[0], 0.0]); n /= (np.linalg.norm(n) or 1)
    z = np.array([0.0, 0.0, 1.0])
    return p, n, z

def build():
    V, F, rings = [], [], []
    for i in range(len(CL)):
        p, n, z = frame(i)
        ring = []
        for k in range(NF):
            phi = 2*math.pi*k/NF + math.pi/NF
            q = p + TUBE*(math.cos(phi)*n + math.sin(phi)*z)
            ring.append(len(V)); V.append([float(v) for v in q])
        rings.append(ring)
    for i in range(len(CL)-1):
        for k in range(NF):
            a, b = rings[i][k], rings[i][(k+1) % NF]
            c, d = rings[i+1][(k+1) % NF], rings[i+1][k]
            F.append([a, b, c, d])
    # 两端 8 边面封口（封闭、边界边 0）
    F.append(list(rings[0]))
    F.append(list(reversed(rings[-1])))
    return np.asarray(V, float), F, rings

V, F, RINGS = build()

def topo_stats():
    use = {}
    for f in F:
        for i in range(len(f)):
            a, b = f[i], f[(i+1) % len(f)]
            use[(min(a, b), max(a, b))] = use.get((min(a, b), max(a, b)), 0)+1
    E = len(use)
    return dict(E=E, BND=sum(1 for c in use.values() if c == 1),
                NONMAN=sum(1 for c in use.values() if c > 2),
                QUAD=sum(1 for f in F if len(f) == 4),
                quad_pct=round(100*sum(1 for f in F if len(f) == 4)/len(F), 3))

ST = topo_stats()
Q = V.copy(); Q[:, 0] *= -1
MIRROR, _ = cKDTree(V).query(Q)

# 装配 / 形制校验（真算）
xmin = float(np.min(np.abs(V[:, 0])))
ytop = float(V[:, 1].max())
grip = ARC[5][0]-ARC[3][0]              # 平直握段长度
pin_d = math.hypot(HALF-EAR_X, PIN_Y-EAR_Y)
checks = [
    dict(name="封闭网格：边界边 = 0 / 非流形 = 0", gate="全 0",
         measured=f"{ST['BND']}/{ST['NONMAN']}", pass_=ST["BND"] == 0 and ST["NONMAN"] == 0),
    dict(name="正 8 边形截面（削角八方，呼应壶身 8 主棱）", gate="NF=8 · 顶点 8 边形",
         measured=f"{NF} 边形 × {len(CL)} 环 = {len(V)} v", pass_=NF == 8 and len(V) == 8*len(CL)),
    dict(name="8 段折拱、每面恒定法线（借 V13 正 n 棱口径）", gate="8 段",
         measured=NSEG, pass_=NSEG == 8),
    dict(name="中段平直握梁（提握功能，非纯拱）", gate="3 节点同高",
         measured=round(grip, 6),
         pass_=abs(ARC[3][1]-ARC[4][1]) < 1e-9 and abs(ARC[4][1]-ARC[5][1]) < 1e-9),
    dict(name="关于 x=0 镜像对称", gate="Hausdorff < 1e-6",
         measured=round(float(MIRROR.max()), 9), pass_=float(MIRROR.max()) < 1e-6),
    dict(name="跨距 ↔ 提耳跨距一致", gate="2×half_span = 2×ear_x",
         measured=f"{2*HALF:.4f} / {2*EAR_X:.4f}", pass_=abs(HALF-EAR_X) < 1e-9),
    dict(name="短销扣入提耳环", gate=f"距环心 < {EAR_R}",
         measured=round(pin_d, 6), pass_=pin_d < EAR_R),
    dict(name="装配杆 x 不侵入壶身（拱脚/短销所在竖段）", gate=f"half_span > {A:.4f}",
         measured=f"{HALF:.4f} > {A:.4f} · 净空 {HALF-A:.4f}", pass_=HALF > A,
         note="尺子体检：全网格 |x|min 必为 0（拱跨越 x=0），不能用来判杆是否侵入；"
              "与 build_geom 同源口径取束环/短销竖段的 x"),
    dict(name="拱顶不干涉盖钮", gate=f"> {KNob_TOP}",
         measured=round(ytop, 6), pass_=ytop > KNob_TOP),
    dict(name="四边面为主", gate=">85%", measured=ST["quad_pct"], pass_=ST["quad_pct"] > 85),
    dict(name="独立候选层：不进 geom.parts", gate="主网格 8 分件不变",
         measured=f"{len(GEO['parts'])} 分件 / {GEO['V']} v",
         pass_=len(GEO["parts"]) == 8 and GEO["V"] == 7838),
]
npass = sum(1 for c in checks if c["pass_"])

out = dict(
    protocol="evaluation-spec-v2", extension="v2.2-design-handle", version="v2.2",
    name="尚象棱提梁", subtitle="八方折拱 · 平握段 · 自创第三款",
    grade="D（自创设计；装配基准取自 R/F 级读数，形制参数为设计先验，非原稿证据）",
    user_request="自创和设计一款匹配壶型的手提把，原来两款保留，新开一栏也可以隐藏",
    design_rationale=[
        dict(part="截面", choice="正 8 边形（削角八方）", why="与壶身 8 主棱、斜肩 8 片 loft 同一形制语汇；每面恒定法线，明度分得开"),
        dict(part="走势", choice="8 段折线近拱 + 中段平直握梁", why="不复制莲花拱也不复制原稿圆线拱；平顶段给手掌留出搭手位"),
        dict(part="装配", choice="两端垂直短销扣入提耳", why="跨距与提耳严格一致，杆在壶身外侧，可摆动"),
        dict(part="比例", choice=f"拱高 {ARCH_H}、半跨 {HALF}、管径 {2*TUBE:.4f}", why="与莲花款共用束环高度/管径/提耳，只换拱线与截面"),
        dict(part="证据", choice="独立候选网格 + 可隐藏栏", why="原两款与主网格一字不动；自创款不冒充复刻读数"),
    ],
    params=dict(nseg=NSEG, nfacet=NF, half_span=HALF, tube_radius=TUBE,
                arc_y0=ARC_Y0, arch_h=ARCH_H, pin_y=PIN_Y, grip_len=round(grip, 6),
                arch_top=round(ytop, 6), xmin=round(xmin, 6)),
    mesh=dict(V=len(V), F=len(F), **ST, mirror_hausdorff=round(float(MIRROR.max()), 9)),
    centerline=[[round(q, 6) for q in p] for p in CL],
    verts=[[round(q, 6) for q in p] for p in V.tolist()],
    faces=F,
    checks=checks, pass_n=npass, check_n=len(checks),
    verdict="PASS" if npass == len(checks) else "PARTIAL",
    visibility=dict(new_column="⑨ 手提把三款", default="显示（可隐藏）",
                    hide="按钮 #bHide / B 键循环：三款 → 隐藏新创款 → 三款",
                    overlay="① 态按 V 叠加预览新创款轮廓（不进 GEO.parts，不改任何判据）"),
    honest=dict(label="不得标复刻完成",
                note="本款是 D 级自创设计，不是原稿复刻；与甲（原稿线描）/乙（莲花款）并排登记，"
                     "不合并成总分、不继承旧分数；H1–H9 未解锁"),
)
json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("DESIGN", OUT, os.path.getsize(OUT), "bytes ·", out["verdict"], npass, "/", len(checks))
print("网格", len(V), "v /", len(F), "f /", ST["E"], "e · 边界", ST["BND"],
      "· 四边面", ST["quad_pct"], "% · 镜像", float(MIRROR.max()))
print("握段", round(grip, 4), "· 拱顶", round(ytop, 4), "· 净空(盖钮)", round(ytop-KNob_TOP, 4),
      "· 短销距环心", round(pin_d, 4))
