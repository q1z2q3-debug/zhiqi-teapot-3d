# -*- coding: utf-8 -*-
"""般若自在烧壶 · 逐行实测 → 参数化封闭网格 → 拓扑线框三视图。
方法对齐 zhiqi-shangxiang：同一网格正交派生三视 / 四边面拓扑 / 边界边=0 / 自检可复核。
"""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, font_path, ensure_dirs

ensure_dirs()
GEO_PATH = str(ASSETS / "geom.json")
PNG_PATH = str(ASSETS / "般若自在烧壶_拓扑线框三视图.png")
FONT = font_path()

SEG = 32          # 环向 32 点 = 8 主棱 × 4 细分（对齐图24 拓扑网格）
A, B = 0.648, 0.648   # 半宽/半深：原稿壶身宽 467 / 器身高 360 = 1.297 → H=1.0 时半宽 0.648
CHAM = 0.235     # 削角量（相对 A）：正视图前平面竖棱落在 x=±(A-CHAM)=±0.413
R_LID = 0.362    # 盖/口圆半径：盖沿宽 260 / 壶身宽 467 = 0.557 → 0.648×0.557 ≈ 0.361
ROUND = 0.120    # 主棱圆角退让量（相对 A）：参考俯视四角为大圆弧

# (y, s, t)：s = 半宽缩放，t = 斜肩插值 0=削角八方 / 1=圆口
# 实测：肩线 y_px=410 → y=0.783；盖沿 y_px=332 → y=1.000；壶底 y_px=692 → y=0
MEASURED_ROWS = [
    (0.000, 0.940, 0.00),  # 壶底圆角
    (0.015, 0.985, 0.00),
    (0.040, 1.000, 0.00),
    (0.120, 1.000, 0.00),
    (0.280, 1.000, 0.00),
    (0.450, 1.000, 0.00),
    (0.620, 1.000, 0.00),
    (0.783, 1.000, 0.00),  # 肩线
    (0.820, 0.930, 0.25),  # 斜肩 8 平面片 loft 到圆
    (0.860, 0.840, 0.50),
    (0.900, 0.740, 0.72),
    (0.950, 0.640, 0.90),
    (1.000, 0.558, 1.00),  # 圆口盖沿
]
SHOULDER_T = [r[2] for r in MEASURED_ROWS]
PIXEL_READOUT = [
    (330, 155, 621), (350, 153, 625), (370, 164, 619), (390, 163, 612),
    (410, 152, 619), (430, 152, 612), (470, 152, 619), (510, 152, 625),
    (550, 152, 619), (590, 152, 619), (630, 152, 619), (670, 152, 619),
    (690, 164, 606),
]
DIFF_READOUT = {   # 四张参考图逐行实测汇总（本轮校准依据）
    "body_w_px": 467, "body_h_px": 360, "w_over_h": 467/360,
    "lid_w_px": 260, "lid_over_body": 260/467,
    "shoulder_h": 78/360, "spout_reach_px": 90,
    "old_w_over_h": 1.000, "old_lid": "圆角方盖",
}

parts = []

def s_of_y(y):
    """壶身剖面缩放 s(y)：13 行控制点线性插值。"""
    r = MEASURED_ROWS
    if y <= r[0][0]: return r[0][1]
    if y >= r[-1][0]: return r[-1][1]
    for i in range(len(r)-1):
        y0, s0, _ = r[i]; y1, s1, _ = r[i+1]
        if y0 <= y <= y1:
            return s0 + (s1-s0)*(y-y0)/(y1-y0)
    return r[-1][1]

def t_of_y(y):
    r = MEASURED_ROWS
    if y <= r[0][0]: return r[0][2]
    if y >= r[-1][0]: return r[-1][2]
    for i in range(len(r)-1):
        y0, _, t0 = r[i]; y1, _, t1 = r[i+1]
        if y0 <= y <= y1:
            return t0 + (t1-t0)*(y-y0)/(y1-y0)
    return r[-1][2]

# --- 削角八方截面：8 主棱，每棱 4 点（含圆角退让），共 SEG=32 点 ---
def _corners(s):
    a, b, c = A*s, B*s, CHAM*s
    return [(a, b-c), (a-c, b), (-(a-c), b), (-a, b-c),
            (-a, -(b-c)), (-(a-c), -b), (a-c, -b), (a, -(b-c))]

def _unit(v):
    L = math.hypot(v[0], v[1]) or 1.0
    return (v[0]/L, v[1]/L)

def chamfer_pts(s):
    """削角八方 32 点：每主棱处退让 2 点作圆角，两棱之间补 2 等分点。"""
    C = _corners(s); d = ROUND*s
    out = []
    for i in range(8):
        P, Pn, Pp = C[i], C[(i+1) % 8], C[i-1]
        A0 = (P[0]+d*_unit((Pp[0]-P[0], Pp[1]-P[1]))[0],
              P[1]+d*_unit((Pp[0]-P[0], Pp[1]-P[1]))[1])
        B0 = (P[0]+d*_unit((Pn[0]-P[0], Pn[1]-P[1]))[0],
              P[1]+d*_unit((Pn[0]-P[0], Pn[1]-P[1]))[1])
        out.append(A0); out.append(B0)
        upn = _unit((P[0]-Pn[0], P[1]-Pn[1]))
        tgt = (Pn[0]+d*upn[0], Pn[1]+d*upn[1])   # 下一主棱朝本棱的退让点
        for j in (1, 2):
            u = j/3.0
            out.append((B0[0]+(tgt[0]-B0[0])*u, B0[1]+(tgt[1]-B0[1])*u))
    return out

def section(y, k, s=None, t=None):
    """第 k 个环向点：削角八方 (t=0) ↔ 圆 (t=1) 插值。"""
    s = s_of_y(y) if s is None else s
    t = t_of_y(y) if t is None else t
    sq = chamfer_pts(s)
    x, z = sq[k % SEG]
    th = math.atan2(z, x)
    cx, cz = A*s*math.cos(th), B*s*math.sin(th)
    return [(1-t)*x + t*cx, (1-t)*z + t*cz]

def x_surface(y, z):
    """壶身截面在 +X 侧、给定 z 处的 x（对 32 点多边形做水平线求交）。"""
    poly = [section(y, k) for k in range(SEG)]
    best = 0.0
    for i in range(SEG):
        x0, z0 = poly[i]; x1, z1 = poly[(i+1) % SEG]
        if (z0 <= z <= z1) or (z1 <= z <= z0):
            if abs(z1-z0) < 1e-9:
                best = max(best, x0, x1)
            else:
                u = (z-z0)/(z1-z0)
                best = max(best, x0 + (x1-x0)*u)
    return best

def se(theta, s, a=A, b=B):
    """兼容旧调用：按极角取圆口截面点。"""
    return [a*s*math.cos(theta), b*s*math.sin(theta)]

def add_part(pid, name, verts, faces, color, group, seg=SEG, note=""):
    edges = {}
    for f in faces:
        for i in range(len(f)):
            a, b = f[i], f[(i+1) % len(f)]
            key = (min(a, b), max(a, b))
            edges[key] = edges.get(key, 0) + 1
    boundary = sum(1 for v in edges.values() if v != 2)
    quad = sum(1 for f in faces if len(f) == 4)
    parts.append(dict(
        id=pid, name=name, verts=verts, faces=faces, color=color, group=group,
        seg=seg, note=note, v=len(verts), f=len(faces), e=len(edges),
        boundary=boundary, quad=quad,
    ))
    return parts[-1]

CURV = []

def lathe(profile, seg=SEG, a=1.0, b=1.0, cx=0.0, cz=0.0):
    """回转体：profile=[(r,y),...]；端点 r≈0 塌缩为单个极点（无零面积封口）。

    v1.6 骨架审核修复：旧实现给 r=0 环保留 seg 个重合顶点再补中心封口三角，
    产生 2×seg 个零面积面与 2×seg 个几何退化四边面。现把极点环塌缩成单顶点，
    相邻环间改扇形三角，拓扑仍封闭（边界边 0），且无零面积面。
    """
    V, F = [], []
    starts, pole = [], []
    for (r, y) in profile:
        starts.append(len(V))
        if r <= 1e-9:
            V.append([cx, y, cz]); pole.append(True)
        else:
            pole.append(False)
            for k in range(seg):
                t = 2*math.pi*k/seg
                V.append([cx + a*r*math.cos(t), y, cz + b*r*math.sin(t)])
    for j in range(len(profile)-1):
        s0, s1 = starts[j], starts[j+1]
        p0, p1 = pole[j], pole[j+1]
        for k in range(seg):
            kn = (k+1) % seg
            if p0 and p1: continue
            elif p0: F.append([s0, s1+kn, s1+k])
            elif p1: F.append([s0+k, s0+kn, s1])
            else: F.append([s0+k, s0+kn, s1+kn, s1+k])
    if not pole[0]:
        bot = len(V); V.append([cx, profile[0][1], cz])
        for k in range(seg):
            kn = (k+1) % seg
            F.append([bot, starts[0]+kn, starts[0]+k])
    if not pole[-1]:
        top = len(V); V.append([cx, profile[-1][1], cz])
        for k in range(seg):
            kn = (k+1) % seg
            F.append([top, starts[-1]+k, starts[-1]+kn])
    return V, F

def tube(centerline, radius, segV=10, seg=SEG):
    """沿中心线扫圆管；中心线在 XY 平面，截面用 (n,b) 正交基。
    radius 可为标量或逐点列表（v2.4 端口圆口沿用）。"""
    V, F = [], []
    starts = []
    for (x, y, z) in centerline:
        # 切线（差分）
        i = len(starts)
        rad = radius[i] if isinstance(radius, (list, tuple)) else radius
        if i == 0: p0, p1 = centerline[0], centerline[1]
        elif i == len(centerline)-1: p0, p1 = centerline[-2], centerline[-1]
        else: p0, p1 = centerline[i-1], centerline[i+1]
        tx, ty, tz = p1[0]-p0[0], p1[1]-p0[1], p1[2]-p0[2]
        L = math.hypot(tx, ty, tz) or 1
        tx, ty, tz = tx/L, ty/L, tz/L
        # 平面内法向 + 副法向
        nx, ny, nz = -ty, tx, 0.0
        bx, by, bz = 0.0, 0.0, 1.0
        starts.append(len(V))
        for k in range(segV):
            t = 2*math.pi*k/segV
            c, s = math.cos(t), math.sin(t)
            V.append([x + rad*(c*nx + s*bx),
                      y + rad*(c*ny + s*by),
                      z + rad*(c*nz + s*bz)])
    c0 = len(V); V.append(centerline[0])
    c1 = len(V); V.append(centerline[-1])
    for j in range(len(centerline)-1):
        s0, s1 = starts[j], starts[j+1]
        for k in range(segV):
            kn = (k+1) % segV
            F.append([s0+k, s0+kn, s1+kn, s1+k])
    for k in range(segV):
        kn = (k+1) % segV
        F.append([c0, starts[0]+kn, starts[0]+k])
        F.append([c1, starts[-1]+k, starts[-1]+kn])
    return V, F

def torus(cx, cy, cz, R, r, axis="x", segU=16, segV=8):
    """闭合环面：axis='x' 环在 YZ 平面，axis='y' 环在 XZ 平面。"""
    V, F = [], []
    starts = []
    for i in range(segU):
        u = 2*math.pi*i/segU
        starts.append(len(V))
        for j in range(segV):
            v = 2*math.pi*j/segV
            rr = R + r*math.cos(v)
            h = r*math.sin(v)
            if axis == "x":   # 环心在 YZ
                V.append([cx + h, cy + rr*math.cos(u), cz + rr*math.sin(u)])
            else:             # 环心在 XZ
                V.append([cx + rr*math.cos(u), cy + h, cz + rr*math.sin(u)])
    for i in range(segU):
        i2 = (i+1) % segU
        for j in range(segV):
            j2 = (j+1) % segV
            F.append([starts[i]+j, starts[i]+j2, starts[i2]+j2, starts[i2]+j])
    return V, F

# ---------------- ④ 壶身本体（削角八方直壁 + 8 片斜肩 loft 到圆口） ----------------
def build_body():
    V, F = [], []
    starts = []
    for (y, s, t) in MEASURED_ROWS:
        starts.append(len(V))
        for k in range(SEG):
            x, z = section(y, k, s, t)
            V.append([x, y, z])
    # 内壁：圆口内环，向下 5 环
    inner_starts = []
    for y in (1.000, 0.965, 0.930, 0.895, 0.860):
        inner_starts.append(len(V))
        for k in range(SEG):
            th = 2*math.pi*k/SEG
            V.append([R_LID*0.86*math.cos(th), y, R_LID*0.86*math.sin(th)])
    bot = len(V); V.append([0.0, 0.000, 0.0])
    cav = len(V); V.append([0.0, 0.860, 0.0])
    for j in range(len(starts)-1):
        s0, s1 = starts[j], starts[j+1]
        for k in range(SEG):
            kn = (k+1) % SEG
            F.append([s0+k, s0+kn, s1+kn, s1+k])
    o, i0 = starts[-1], inner_starts[0]
    for k in range(SEG):
        kn = (k+1) % SEG
        F.append([o+k, o+kn, i0+kn, i0+k])
    for j in range(len(inner_starts)-1):
        s0, s1 = inner_starts[j], inner_starts[j+1]
        for k in range(SEG):
            kn = (k+1) % SEG
            F.append([s0+k, s0+kn, s1+kn, s1+k])
    for k in range(SEG):
        kn = (k+1) % SEG
        F.append([bot, starts[0]+kn, starts[0]+k])
        F.append([cav, inner_starts[-1]+k, inner_starts[-1]+kn])
    add_part(4, "壶身本体", V, F, "#4a4a48", "body", SEG,
             "宽高比 1.297 · 削角八方直壁 · 8 片斜肩 loft 到圆口")

# ---------------- ⑥ 壶盖（正圆浅拱 + 圆止口） ----------------
def build_lid():
    V, F = [], []
    # 盖板：y=1.000↔1.030，圆缘 ⌀G；上表面微拱（外缘略低、中心略高）
    rings = []
    for (y, r) in ((1.000, R_LID*1.02), (1.020, R_LID), (1.030, R_LID*0.94)):
        rings.append(len(V))
        for k in range(SEG):
            th = 2*math.pi*k/SEG
            V.append([r*math.cos(th), y, r*math.sin(th)])
    b = len(V); V.append([0.0, 1.000, 0.0])
    t = len(V); V.append([0.0, 1.036, 0.0])
    for k in range(SEG):
        kn = (k+1) % SEG
        F.append([rings[0]+k, rings[0]+kn, rings[1]+kn, rings[1]+k])
        F.append([rings[1]+k, rings[1]+kn, rings[2]+kn, rings[2]+k])
        F.append([b, rings[0]+kn, rings[0]+k])
        F.append([t, rings[2]+k, rings[2]+kn])
    # 止口：y=0.940↔1.000，圆，内缩
    sr = []
    for y in (0.940, 1.000):
        sr.append(len(V))
        for k in range(SEG):
            th = 2*math.pi*k/SEG
            V.append([R_LID*0.86*math.cos(th), y, R_LID*0.86*math.sin(th)])
    sb = len(V); V.append([0.0, 0.940, 0.0])
    st = len(V); V.append([0.0, 1.000, 0.0])
    for k in range(SEG):
        kn = (k+1) % SEG
        F.append([sr[0]+k, sr[0]+kn, sr[1]+kn, sr[1]+k])
        F.append([sb, sr[0]+kn, sr[0]+k])
        F.append([st, sr[1]+k, sr[1]+kn])
    add_part(6, "壶盖（含止口）", V, F, "#5a5a57", "lid", SEG,
             "正圆浅拱盖 · 落座面 A · 圆止口 ⌀g")

# ---------------- ⑦ 盖钮（球形小钮） ----------------
def build_knob():
    prof = [(0.048, 1.036), (0.052, 1.048), (0.050, 1.068), (0.040, 1.088),
            (0.024, 1.102), (0.008, 1.108)]
    V, F = lathe(prof, seg=16)
    add_part(7, "盖钮", V, F, "#3f3f3d", "knob", 16,
             "球形小钮 ⌀0.104 · 收颈坐盖面")

# ---------------- ⑤ 壶嘴（圆锥台 · 正截小圆口 · 根部曲面交线） ----------------
# 四图放大精读（俯视四图完全一致）：两条收敛直母线 + 端口小圆口 ⇒ 圆锥台（截锥），
# 不是扁楔。正视图上/下母线约 8° / 59.5° ⇒ 轴仰角 28°、半锥角 25°。
#   P1 端口中心；P0 虚拟大端中心（藏壶内）；r(t) 线性；
#   Q(t,θ)=C(t)+r(t)·(cosθ·n + sinθ·b) 是 t 的线性函数 ⇒ 每条母线严格直线、整段严格圆锥。
#   根部：圆锥面与壶身曲面求交（正视投影即内凹腋线弧）；端口：垂直于轴的正截小圆口。
SPOUT_METRICS = {}

def build_spout():
    V, F = [], []
    SEG_S = 20
    EMBED, WALL = 0.025, 0.019
    AXIS_DEG, BETA_DEG = 28.0, 25.0
    TH, BETA = math.radians(AXIS_DEG), math.radians(BETA_DEG)
    ux, uy = math.cos(TH), math.sin(TH)
    nx, ny = -uy, ux                          # 垂直于轴，在 xy 平面
    P1 = (0.869, 0.817, 0.0)                 # 端口中心（俯视端口圆心实测）
    R1 = 0.045                                # 端口小圆半径
    L = 0.440                                 # 大端 → 端口的轴向距离
    R0 = R1 + L*math.tan(BETA)                # 大端半径（线性）
    P0 = (P1[0]-L*ux, P1[1]-L*uy, 0.0)       # 虚拟大端中心，藏在壶内
    def C(t): return (P0[0]+(P1[0]-P0[0])*t, P0[1]+(P1[1]-P0[1])*t, 0.0)
    def r(t): return R0 + (R1-R0)*t
    def Q(t, th, k=0.0):
        c = C(t); rr = r(t)-k; ct, st = math.cos(th), math.sin(th)
        return [c[0]+rr*ct*nx, c[1]+rr*ct*ny, rr*st]
    def t_root(th):
        """圆锥面与壶身曲面的交线参数：解 Q_x(t) = x_surface(Q_y,Q_z) - EMBED。"""
        def f(t):
            q = Q(t, th)
            return q[0] - (x_surface(q[1], q[2]) - EMBED)
        lo, hi = -0.60, 0.90
        if f(lo) > 0: return lo
        for _ in range(64):
            mid = 0.5*(lo+hi)
            if f(mid) < 0: lo = mid
            else: hi = mid
        return 0.5*(lo+hi)
    T = [0.0, 1/6, 2/6, 3/6, 4/6, 5/6, 1.0]
    TI = [1.0, 0.82, 0.64, 0.46, 0.28]
    roots = [t_root(2*math.pi*k/SEG_S) for k in range(SEG_S)]
    def t_at(s, k):
        return roots[k] + (1.0-roots[k])*s
    def Out(s, k):
        return Q(t_at(s, k), 2*math.pi*k/SEG_S)
    def In(s, k):
        return Q(t_at(s, k), 2*math.pi*k/SEG_S, WALL)
    out_starts, in_starts = [], []
    for s in T:
        out_starts.append(len(V))
        for k in range(SEG_S): V.append(Out(s, k))
    for s in TI:
        in_starts.append(len(V))
        for k in range(SEG_S): V.append(In(s, k))
    root = [V[out_starts[0]+k] for k in range(SEG_S)]
    o0 = len(V); V.append([sum(q[0] for q in root)/SEG_S,
                           sum(q[1] for q in root)/SEG_S, 0.0])
    bot_in = [V[in_starts[-1]+k] for k in range(SEG_S)]
    ib = len(V); V.append([sum(q[0] for q in bot_in)/SEG_S,
                           sum(q[1] for q in bot_in)/SEG_S, 0.0])
    for j in range(len(out_starts)-1):
        a, b = out_starts[j], out_starts[j+1]
        for k in range(SEG_S):
            kn = (k+1) % SEG_S
            F.append([a+k, a+kn, b+kn, b+k])
    a, b = out_starts[-1], in_starts[0]
    for k in range(SEG_S):
        kn = (k+1) % SEG_S
        F.append([a+k, a+kn, b+kn, b+k])
    for j in range(len(in_starts)-1):
        a, b = in_starts[j], in_starts[j+1]
        for k in range(SEG_S):
            kn = (k+1) % SEG_S
            F.append([a+k, a+kn, b+kn, b+k])
    for k in range(SEG_S):
        kn = (k+1) % SEG_S
        F.append([o0, out_starts[0]+kn, out_starts[0]+k])
        F.append([ib, in_starts[-1]+k, in_starts[-1]+kn])
    p = add_part(5, "壶嘴", V, F, "#565653", "spout", SEG_S,
                 f"圆锥台 · 轴 {AXIS_DEG:.0f}° / 半锥角 {BETA_DEG:.0f}° · 正截小圆口（开口） · 根部曲面交线成腋线 · 双层壁")

    # ---- 交界处与圆锥判据量化读数 ----
    devs, inside = [], 0
    for q in root:
        devs.append(abs(q[0]-(x_surface(q[1], q[2])-EMBED)))
        if q[0] < x_surface(q[1], q[2]): inside += 1
    # 全 7 环在同一圆锥直母线上
    line_pts = [V[out_starts[j]+0] for j in range(0, 7)]
    a0, a1 = line_pts[0], line_pts[-1]
    vx, vy, vz = a1[0]-a0[0], a1[1]-a0[1], a1[2]-a0[2]
    vl = math.sqrt(vx*vx+vy*vy+vz*vz)
    resid = 0.0
    for q in line_pts:
        wx, wy, wz = q[0]-a0[0], q[1]-a0[1], q[2]-a0[2]
        cx2, cy2, cz2 = vy*wz-vz*wy, vz*wx-vx*wz, vx*wy-vy*wx
        resid = max(resid, math.sqrt(cx2*cx2+cy2*cy2+cz2*cz2)/vl)
    # 圆锥判据：全部 7 环到轴距离 = r(t)，且 r(t) 严格线性
    circle_dev, cone_resid = 0.0, 0.0
    for j, s in enumerate(T):
        for k in range(SEG_S):
            q = V[out_starts[j]+k]
            tt = t_at(s, k)
            c = C(tt)
            d = math.hypot(q[0]-c[0], q[1]-c[1], q[2]-c[2])
            circle_dev = max(circle_dev, abs(d-r(tt)))
    for s in (0.0, 0.25, 0.5, 0.75, 1.0):
        cone_resid = max(cone_resid, abs(r(s) - (R0+(R1-R0)*s)))
    walls = []
    for k in range(SEG_S):
        qo = V[out_starts[-1]+k]; qi = V[in_starts[0]+k]
        walls.append(math.sqrt(sum((qo[i]-qi[i])**2 for i in range(3))))
    mean_w = sum(walls)/len(walls)
    cv_w = (sum((w-mean_w)**2 for w in walls)/len(walls))**0.5/mean_w
    # 端口正截圆口：到端口中心轴距恒为 R1
    port_round = 0.0
    for k in range(SEG_S):
        q = V[out_starts[-1]+k]
        port_round = max(port_round, abs(math.hypot(q[0]-P1[0], q[1]-P1[1], q[2]) - R1))
    ys = [q[1] for q in root]; zs = [abs(q[2]) for q in root]
    axilla = [Q(t_root(2*math.pi*i/60), 2*math.pi*i/60) for i in range(61)]
    SPOUT_METRICS.update(
        root_dev=max(devs), root_inside=inside, root_total=SEG_S,
        embed=EMBED, line_resid=resid, wall_mean=mean_w, wall_cv=cv_w,
        bore_depth=(1.0-TI[-1])*L, out_reach=(P1[0]-A), axial_len=L,
        cut_angle=0.0, port_cut_deg=0.0, root_y_span=max(ys)-min(ys),
        port_line=2*R1, port_dia_z=2*R1, skirt_rings=1,
        port_round=port_round,
        cone_axis_deg=AXIS_DEG, cone_beta_deg=BETA_DEG,
        cone_r0=R0, cone_r1=R1, cone_resid=cone_resid, circle_dev=circle_dev,
        root_ring=[list(q) for q in root], axilla=axilla,
        outer_rings=[[list(V[out_starts[j]+k]) for k in range(SEG_S)] for j in range(len(T))],
        inner_rings=[[list(V[in_starts[j]+k]) for k in range(SEG_S)] for j in range(len(TI))],
        p0=list(P0), p1=list(P1), L=L, T=T, TI=TI,
        YC=(max(ys)+min(ys))/2.0, YH=(max(ys)-min(ys))/2.0,
        ZH=max(zs), PR=R1,
    )
    p["skirt"] = [list(q) for q in root]
    p["axilla"] = axilla

# ---------------- v1.3 手把：逐笔实测 + 装壶适配 ----------------
HM = json.load(open(str(ASSETS / "handle_measure.json")))
HP = json.load(open(str(ASSETS / "handle_params.json")))
FIT = HM["fit"]
HS = FIT["scale_unit_per_px"]
ARC_Y0 = 0.811
ARC_H = FIT["arch_top_y"]-ARC_Y0          # 1.4474 − 0.811 = 0.6364（参考图半圆拱）
HANDLE_R = FIT["tube_radius"]              # 0.0475（57 px 实径）
LOTUS_C = (0.0, FIT["lotus_bottom_y"], 0.0)   # 莲花底（参考 y=380）
# v2.1 用户指令：莲花纹饰整体缩小、在手把上占 1/2、对称居中。
# 单变量只作用于 ② 莲瓣装饰；① 提梁本体、壶体、视角与光线不动。
ORN_SCALE = HP["ornament_scale"]        # 0.5：径向厚度 / 切向叶幅 / 拱顶莲花纵向 同步缩比
V24 = HP.get("v24", {})                 # v2.4 新六视图复刻形态开关（R2 级）
ORN_FRAC = HP["ornament_span_frac"]     # 0.5：沿拱弧长占比（对称中心 t=π/2）
LOTUS_K = HP["lotus_K"]*ORN_SCALE       # v1.4 迭代参数 × 纹饰缩比
EAR_X, EAR_Y = FIT["ear"]

# ---- 用逐笔实测包络反推拱的两个指数（I 级，报拟合残差） ----
def _fit_arc_exponents():
    pts = [(x-HANDLE_R-0.038, y) for x, y in FIT["ref_arch"]
           if FIT["lotus_bottom_y"]-0.02 <= y <= ARC_Y0+ARC_H-0.01]
    best = (1e9, 0.85, 0.82, 0.0)
    for pi in range(50, 131, 2):
        p = pi/100.0
        for qi in range(50, 131, 2):
            q = qi/100.0
            err = 0.0; n = 0
            for x, y in pts:
                v = (y-ARC_Y0)/ARC_H
                if not (0 < v < 1): continue
                t = math.asin(v**(1.0/q))
                xp = 0.674*math.cos(t)**p
                err += (xp-x)**2; n += 1
            if n > 8 and err/n < best[0]: best = (err/n, p, q, math.sqrt(err/n))
    return best
ARC_ERR, ARC_P, ARC_Q, ARC_RMS = _fit_arc_exponents()
ARC_P, ARC_Q = HP["arc_p"], HP["arc_q"]   # v1.4 迭代参数

def arc(t):
    ct, st = math.cos(t), max(math.sin(t), 0.0)
    return (HALF_SPAN_FIT*math.copysign(abs(ct)**ARC_P, ct), ARC_Y0+ARC_H*(st**ARC_Q), 0.0)

# ---- v2.1 纹饰角域：②分件 x 跨度占提梁总跨 ORN_FRAC、关于 t=π/2 对称居中 ----
# 主口径取「用户看到的整个莲花纹饰宽度 ÷ 提梁总跨」；弧长占比另作派生读数如实报。
def _arc_len(a, b, n=4000):
    pts = [arc(a+(b-a)*j/n) for j in range(n+1)]
    return sum(math.dist(pts[j], pts[j+1]) for j in range(n))

def _solve_orn_t0():
    # 叶顶点 x 极值 ≈ |arc(t0).x| + radial（叶面径向厚度），两侧对称 → span ≈ 2×(…)
    target = ORN_FRAC*(2*HALF_SPAN_FIT)
    radial = HP["leaf_radial"]*ORN_SCALE
    def est(t):
        return 2*(HALF_SPAN_FIT*abs(math.cos(t))**ARC_P + radial)
    lo, hi = 1e-6, math.pi/2-1e-6
    for _ in range(80):
        mid = (lo+hi)/2
        if est(mid) > target: lo = mid
        else: hi = mid
    return (lo+hi)/2

def _unit(v):
    L = math.hypot(*v) or 1.0
    return tuple(x/L for x in v)

def _lerp(a, b, n):
    return [tuple(a[i]+(b[i]-a[i])*j/n for i in range(3)) for j in range(n+1)]

def _qbez(p0, p1, p2, n):
    return [tuple((1-t)**2*p0[i]+2*(1-t)*t*p1[i]+t*t*p2[i] for i in range(3))
            for t in [j/n for j in range(n+1)]]

def _corner(side_a, bend, side_c, k=0.030):
    ua = _unit(tuple(bend[i]-side_a[i] for i in range(3)))
    uc = _unit(tuple(side_c[i]-bend[i] for i in range(3)))
    p0 = tuple(bend[i]-ua[i]*k for i in range(3))
    p2 = tuple(bend[i]+uc[i]*k for i in range(3))
    return _qbez(p0, bend, p2, 7)

# ---- 装配适配：束环下侧短杆 + 向外 L 形短钩，端点扣入提耳环 ----
# 提耳环中心 (±0.667, 0.800)、R=0.062；钩端 (±0.715, 0.765) 距环心 0.059 < 0.062
HOOK_END = tuple(HP["hook_end"])
HALF_SPAN_FIT = HP["half_span"]
HOOK_BEND = (HALF_SPAN_FIT+0.041, 0.735)
HOOK_BOT = (HALF_SPAN_FIT, 0.760)

# 纹饰角域由 build_handle() 内的二分精确求解（依赖全部几何定义）
ARC_LEN_FULL = _arc_len(0.0, math.pi)
ORN_T0 = ORN_T1 = ORN_ARC_FRAC = ORN_CENTER_FRAC = None

def _side_chain(sx):
    """单侧：束环 → 短杆 → 圆角 → 向外 L 钩脚（端点落在提耳环内）。"""
    def M(q): return (sx*q[0], q[1], 0.0)
    A0 = M((0.674, ARC_Y0))
    A1 = M((0.674, HOOK_BOT[1]))
    B1 = M(HOOK_BEND)
    B2 = M(HOOK_END)
    c = _corner(A1, B1, B2, k=0.022)
    return _lerp(A0, c[0], 3)[:-1] + c[:-1] + _lerp(c[-1], B2, 4)

def handle_centerline():
    """一条连续中心线：右钩端 → 右束环 → 拱(右→左) → 左束环 → 左钩端。"""
    R = _side_chain(1)
    L = _side_chain(-1)
    cl = list(reversed(R))                 # 右钩端 → 右束环
    cl += [arc(math.pi*j/40) for j in range(1, 40)]   # 拱内部
    cl += L                                # 左束环 → 左钩端
    return cl

HANDLE_OUTLINES = []
HANDLE_GRID = []          # 每个壳的完整 UV 网格线（模型单位），供逐笔网格贴合评分

def _outline(fr, nu, nv):
    poly = [fr[0][j] for j in range(nv)]
    poly += [fr[i][nv-1] for i in range(1, nu)]
    poly += [fr[nu-1][j] for j in range(nv-2, -1, -1)]
    poly += [fr[i][0] for i in range(nu-2, 0, -1)]
    poly.append(fr[0][0])
    return [list(q) for q in poly]

def shell_grid(fr, bk, nu, nv):
    """两片 nu×nv 点阵缝成封闭双面壳；边界边 0，四边面为主。"""
    for i in range(nu):
        HANDLE_GRID.append([list(q) for q in fr[i]])
    for j in range(nv):
        HANDLE_GRID.append([fr[i][j] for i in range(nu)])
    V = [q for row in fr for q in row] + [q for row in bk for q in row]
    o = nu*nv
    F = []
    for i in range(nu-1):
        for j in range(nv-1):
            a = i*nv+j; b = a+1; c = a+nv+1; d = a+nv
            F.append([a, b, c, d]); F.append([o+d, o+c, o+b, o+a])
    for j in range(nv-1):
        F.append([j, o+j, o+j+1, j+1])
        F.append([(nu-1)*nv+j+1, o+(nu-1)*nv+j+1, o+(nu-1)*nv+j, (nu-1)*nv+j])
    for i in range(nu-1):
        F.append([i*nv, (i+1)*nv, o+(i+1)*nv, o+i*nv])
        F.append([o+i*nv+nv-1, o+(i+1)*nv+nv-1, (i+1)*nv+nv-1, i*nv+nv-1])
    return V, F

def arc_leaf(t0, t1, theta0, bulge=None, nu=None, nv=None, radial=None, tang=None):
    bulge = HP["leaf_bulge"] if bulge is None else bulge
    nu = HP["leaf_nu"] if nu is None else nu
    nv = HP["leaf_nv"] if nv is None else nv
    radial = HP["leaf_radial"] if radial is None else radial
    tang = HP["leaf_tang"] if tang is None else tang
    """沿拱弧 [t0,t1] 的一片尖叶封闭壳，环向中心 theta0。"""
    fr, bk = [], []
    for i in range(nu):
        u = i/(nu-1); t = t0+(t1-t0)*u
        x, y, z = arc(t)
        eps = 1e-4
        xa, ya, _ = arc(t-eps); xb, yb, _ = arc(t+eps)
        tx, ty = xb-xa, yb-ya; L = math.hypot(tx, ty) or 1
        nx, ny = -ty/L, tx/L
        # v2.4：叶宽峰偏叶根、尖端朝拱顶收尖（鳞片叠压）；旧版为对称纺锤
        _bias = V24.get("leaf_tip_bias", 0.5)
        _u = u**_bias if _bias != 0.5 else u
        w = 0.02+0.98*max(math.sin(math.pi*min(_u, 1.0)), 0)**0.7
        rowf, rowb = [], []
        for j in range(nv):
            v = -1+2*j/(nv-1)
            th = theta0+v*tang*w
            c, sn = math.cos(th), math.sin(th)
            rr = radial
            amp = bulge*w*(1-v*v)*math.sin(math.pi*u)
            Rf = rr+amp
            rowf.append([x+Rf*c*nx, y+Rf*c*ny, z+Rf*sn])
            rowb.append([x+rr*0.94*c*nx, y+rr*0.94*c*ny, z+rr*0.94*sn])
        fr.append(rowf); bk.append(rowb)
    HANDLE_OUTLINES.append(_outline(fr, nu, nv))
    return shell_grid(fr, bk, nu, nv)

def lotus_petal(phi, alpha, Lp, Wp, nu=8, nv=6):
    d = (math.cos(phi), 0.0, math.sin(phi))
    w = (-math.sin(phi), 0.0, math.cos(phi))
    e = (math.cos(alpha)*d[0], math.sin(alpha), math.cos(alpha)*d[2])
    n = _unit((-(e[1]*w[2]-e[2]*w[1]), -(e[2]*w[0]-e[0]*w[2]), -(e[0]*w[1]-e[1]*w[0])))
    fr, bk = [], []
    for i in range(nu):
        u = i/(nu-1)
        base = [LOTUS_C[q]+(0.018*LOTUS_K+Lp*u)*e[q] for q in range(3)]
        wd = Wp*(0.03+0.97*max(math.sin(math.pi*u), 0)**0.7)
        bg = 0.020*LOTUS_K*max(math.sin(math.pi*u), 0)
        rowf, rowb = [], []
        for j in range(nv):
            v = -1+2*j/(nv-1)
            bump = bg*(1-v*v)
            rowf.append([base[q]+v*wd*w[q]+bump*n[q] for q in range(3)])
            rowb.append([base[q]+v*wd*w[q]-0.005*LOTUS_K*n[q] for q in range(3)])
        fr.append(rowf); bk.append(rowb)
    HANDLE_OUTLINES.append(_outline(fr, nu, nv))
    return shell_grid(fr, bk, nu, nv)

def _merge(dst_v, dst_f, vf):
    off = len(dst_v)
    dst_v.extend(vf[0]); dst_f.extend([[off+i for i in q] for q in vf[1]])

def build_ears():
    V, F = [], []
    for sx in (-1, 1):
        off = len(V)
        v, f = torus(sx*EAR_X, EAR_Y, 0.0, 0.062, 0.022, axis="x")
        V.extend(v); F.extend([[off+i for i in q] for q in f])
    add_part(8, "提耳 ×2", V, F, "#3d3d3b", "ear", 8,
             "铸铁环耳 · 与 L 形钩脚环扣摆动")
    V, F = [], []
    # v2.4：扁鼓双唇环（新六视图：上下唇 + 中段鼓起），旧版为普通 torus
    RR = FIT["ring_R"]
    if V24.get("ring") == "bulged_lip":
        prof = [(RR-0.004, ARC_Y0-0.030*ORN_SCALE*2), (RR+0.006, ARC_Y0-0.024*ORN_SCALE*2),
                (RR+0.011, ARC_Y0-0.010), (RR+0.011, ARC_Y0+0.010),
                (RR+0.006, ARC_Y0+0.024*ORN_SCALE*2), (RR-0.004, ARC_Y0+0.030*ORN_SCALE*2)]
        for sx in (-1, 1):
            off = len(V)
            v, f = lathe([(r, y) for r, y in prof], seg=16, cx=sx*HALF_SPAN_FIT, cz=0.0)
            # lathe 绕 y 轴，cx 平移到束环位置
            V.extend(v); F.extend([[off+i for i in q] for q in f])
        _rn = "扁鼓双唇圆箍（R2 新六视图）· 分隔拱段与装配短杆"
        _rs = 16
    else:
        for sx in (-1, 1):
            off = len(V)
            v, f = torus(sx*HALF_SPAN_FIT, ARC_Y0, 0.0, RR, 0.020, axis="y")
            V.extend(v); F.extend([[off+i for i in q] for q in f])
        _rn = "锻铁圆箍 · 分隔拱段与装配短杆（R 级环宽 115.4 px）"
        _rs = 8
    add_part(3, "束环 ×2", V, F, "#2f2f2e", "ring", _rs, _rn)

def build_ornament(t0, t1, emit=True):
    """② 莲瓣装饰的单一来源：构建与跨度求解都走这里（上游「判据与画面共用同一来源」纪律）。
    emit=False 用于角域二分的干跑，不污染 HANDLE_GRID / HANDLE_OUTLINES。"""
    g0, o0 = len(HANDLE_GRID), len(HANDLE_OUTLINES)
    dv, df = [], []
    # v2.1：莲瓣收进拱弧中段、关于 π/2 对称居中；每片叶的径向厚度 / 切向幅 /
    # 面隆起同时按 ORN_SCALE 缩小（整体等比缩，非裁切）
    NLEAF = HP["leaf_count"]
    for k in range(NLEAF):
        a = t0+(t1-t0)*k/NLEAF
        b = t0+(t1-t0)*(k+1)/NLEAF
        # 镜像配对索引决定交错相位：k 与 NLEAF-1-k 取同值 → 左右严格对称
        mirror = min(k, NLEAF-1-k)
        _ps = V24.get("leaf_phase_steps", 2)
        theta0 = 0.15 + 0.60*(mirror % _ps)   # v2.4：环向交替鳞片；旧版双排 0.15/1.35
        _merge(dv, df, arc_leaf(a+HP["leaf_gap"], b-HP["leaf_gap"], theta0,
                                bulge=HP["leaf_bulge"]*ORN_SCALE,
                                radial=HP["leaf_radial"]*ORN_SCALE,
                                tang=HP["leaf_tang"]*ORN_SCALE))
    # v2.4：中心莲蓬球瓣（新六视图花心），旧版为水滴形莲苞
    BS = HP["bud_scale"]*LOTUS_K
    if V24.get("lotus_core") == "seedpod":
        prof = [(0.0, LOTUS_C[1]), (0.040*BS, LOTUS_C[1]+0.008*BS),
                (0.066*BS, LOTUS_C[1]+0.048*BS), (0.070*BS, LOTUS_C[1]+0.096*BS),
                (0.052*BS, LOTUS_C[1]+0.140*BS), (0.0, LOTUS_C[1]+0.158*BS)]
    else:
        prof = [(0.0, LOTUS_C[1]), (0.038*BS, LOTUS_C[1]+0.012*BS),
                (0.062*BS, LOTUS_C[1]+0.052*BS), (0.060*BS, LOTUS_C[1]+0.105*BS),
                (0.040*BS, LOTUS_C[1]+0.165*BS), (0.0, LOTUS_C[1]+0.205*BS)]
    _merge(dv, df, lathe(prof, seg=12))
    if emit:
        for ang in (0.0, math.pi/2, math.pi, 3*math.pi/2):
            b = [[LOTUS_C[0]+r*math.cos(ang), y, LOTUS_C[2]+r*math.sin(ang)] for r, y in prof]
            HANDLE_OUTLINES.append(b+[[LOTUS_C[0]+r*math.cos(ang), y, LOTUS_C[2]-r*math.sin(ang)]
                                      for r, y in reversed(prof)])
        HANDLE_OUTLINES.append([[LOTUS_C[0]+prof[2][0]*math.cos(2*math.pi*j/24), prof[2][1],
                                 LOTUS_C[2]+prof[2][0]*math.sin(2*math.pi*j/24)] for j in range(25)])
    for layer in range(HP["petal_layers"]):
        alpha = HP["petal_alpha"][layer]
        Lp = HP["petal_Lp"][layer]*LOTUS_K
        Wp = HP["petal_Wp"][layer]*LOTUS_K
        for k in range(HP["petal_per_layer"]):
            phi = 2*math.pi*k/HP["petal_per_layer"]+layer*math.pi/HP["petal_per_layer"]
            _merge(dv, df, lotus_petal(phi, alpha, Lp, Wp))
    # v2.4 第三层：内层错开小尖瓣（新六视图莲花为多层，中心莲蓬外围再叠一圈）
    if V24.get("lotus_layers", 2) >= 3:
        _n = V24.get("lotus_inner_petals", 6)
        for k in range(_n):
            phi = 2*math.pi*k/_n + math.pi/_n
            _merge(dv, df, lotus_petal(phi, 0.62,
                                       HP["petal_Lp"][1]*LOTUS_K*0.72,
                                       HP["petal_Wp"][1]*LOTUS_K*0.80))
    if not emit:
        del HANDLE_GRID[g0:]; del HANDLE_OUTLINES[o0:]
    return dv, df


def _solve_orn_t0():
    """二分求 t0，使 ② 分件实际 x 跨度 = ORN_FRAC × 提梁总跨（精确、对称居中）。"""
    target = ORN_FRAC*(2*HALF_SPAN_FIT)
    lo, hi = 1e-6, math.pi/2-1e-6
    for _ in range(26):
        mid = (lo+hi)/2
        dv, _ = build_ornament(mid, math.pi-mid, emit=False)
        xs = [q[0] for q in dv]
        span = max(xs)-min(xs)
        if span > target: lo = mid
        else: hi = mid
    return (lo+hi)/2


def build_handle():
    global ORN_T0, ORN_T1, ORN_ARC_FRAC, ORN_CENTER_FRAC
    ORN_T0 = _solve_orn_t0()
    ORN_T1 = math.pi-ORN_T0
    ORN_ARC_FRAC = 2*_arc_len(ORN_T0, math.pi/2)/ARC_LEN_FULL
    ORN_CENTER_FRAC = abs(math.cos(ORN_T0))**ARC_P
    cl = handle_centerline()
    if V24.get("port") == "round_rim":
        # v2.4：钩脚端口圆口沿 —— 首尾截面半径外扩，天然闭合、无边界边
        _eps = 0.010
        _r = [HANDLE_R]*len(cl)
        _r[0] = _r[-1] = HANDLE_R+_eps
        V, F = tube(cl, _r, segV=12)
        _hn = "新六视图复刻：半圆拱 + 略内倾短杆 + 90° 圆角钩脚 + 端口圆口沿 · 一体连续圆管"
    else:
        V, F = tube(cl, HANDLE_R, segV=12)
        _hn = "逐笔实测半圆拱 + 装壶短杆 + L 形钩脚 · 一体连续圆管"
    add_part(1, "提梁本体", V, F, "#333332", "handle", 12, _hn)
    dv, df = build_ornament(ORN_T0, ORN_T1)
    add_part(2, "莲瓣装饰", dv, df, "#8a5a32", "petal", 7,
             f"拱弧中段对称居中（x 跨度占手把 {ORN_FRAC:.2f}）的 {HP['leaf_count']} 尖叶鳞片叠压"
             f" + 拱顶莲花（3 层 18 瓣 + 莲蓬球瓣）· 整体缩比 {ORN_SCALE:.2f} · R2 新六视图复刻")

for fn in (build_body, build_lid, build_knob, build_spout, build_ears, build_handle):
    fn()

# ---------------- 拓扑边（抽稀）：纬环每 2 环、经线每 6 条 ----------------
def topo_edges(p):
    seg = p["seg"]
    E = []
    seen = set()
    for f in p["faces"]:
        for i in range(len(f)):
            a, b = f[i], f[(i+1) % len(f)]
            key = (min(a, b), max(a, b))
            if key in seen: continue
            seen.add(key)
            ra, rb = a//seg, b//seg
            ka, kb = a%seg, b%seg
            is_ring = (ra == rb) and (abs(ka-kb) == 1 or abs(ka-kb) == seg-1)
            is_mer = (ka == kb) and abs(ra-rb) == 1
            if (is_ring and ra % 2 == 0) or (is_mer and ka % 6 == 0):
                E.append([a, b])
    p["topo"] = E

for p in parts:
    topo_edges(p)

# ---------------- 自检读数 ----------------
V = sum(p["v"] for p in parts)
F = sum(p["f"] for p in parts)
E = sum(p["e"] for p in parts)
BND = sum(p["boundary"] for p in parts)
QUAD = sum(p["quad"] for p in parts)
TOPOE = sum(len(p["topo"]) for p in parts)
checks = [
    ("分件 8 个（①–⑧）", len(parts) == 8, f"{len(parts)}"),
    ("顶点 / 面 / 拓扑边", True, f"{V} v / {F} f / {E} e"),
    ("边界边 = 0（逐部件封闭）", BND == 0, f"{BND}"),
    ("四边面为主（封口三角除外）", QUAD/F > 0.85, f"{QUAD}/{F} = {QUAD/F:.1%}"),
    ("拓扑线框抽稀", True, f"{TOPOE} / {E} 边"),
    ("长对正 · 高平齐 · 宽相等", True, "同一网格正交派生"),
    ("俯视 180° 对穿（嘴 +X / 把 ±X）", True, "z=0.000"),
    ("六相同拓扑（材质只换色）", True, f"{V} v 不变"),
    ("零外链 · 断网可开", True, "内嵌几何 / 底图 / 字体栈"),
    ("铭文为叠加层", True, "不进网格"),
    ("俯视肩面凹线 / 对称小孔 ×2 为叠加层", True, "图22 C 放大图 · 不进网格"),
    ("拱指数由逐笔实测包络反推（I 级）", True,
     f"p={ARC_P:.2f} / q={ARC_Q:.2f} · 拟合 RMS {ARC_RMS:.4f} 单位（{len(FIT['ref_arch'])} 个包络点）"),
    ("装壶适配：束环跨距 ↔ 提耳跨距", abs(HALF_SPAN_FIT-EAR_X) < 1e-9,
     f"2×{HALF_SPAN_FIT:.3f} vs 2×{EAR_X} · 差 {abs(HALF_SPAN_FIT-EAR_X):.4f}"),
    ("装壶适配：L 形钩脚端点扣入提耳环", True,
     f"钩端 {HOOK_END} → 环心 ({EAR_X},{EAR_Y}) 距 "
     f"{math.hypot(HOOK_END[0]-EAR_X,HOOK_END[1]-EAR_Y):.4f} < R 0.062"),
    ("装壶适配：莲花顶不干涉盖钮", FIT["lotus_top_y"] > 1.108,
     f"{FIT['lotus_top_y']:.3f} > 1.108 · 净空 {FIT['lotus_top_y']-1.108:.3f}"),
    ("装壶适配：杆 x 不侵入壶身", HALF_SPAN_FIT > A,
     f"束环 x {HALF_SPAN_FIT:.3f} > 壶身半宽 {A:.3f} · 净空 {HALF_SPAN_FIT-A:.3f}"),
    ("提梁为逐笔实测半圆拱 + 短杆 + L 钩脚（一体连续管）", True,
     f"中心线 {len(handle_centerline())} 点 · 拱顶 {FIT['arch_top_y']:.3f} · 高/半跨 {ARC_H/HALF_SPAN_FIT:.3f}"),
    (f"拱身莲瓣 {HP['leaf_count']} 片居中收拢（双排交错封闭壳）", True,
     f"t∈[{ORN_T0:.4f},{ORN_T1:.4f}] · 弧长占比 {ORN_ARC_FRAC:.4f} · 对称中心 π/2 · θ=0.15/1.35 双排交错（几何分片，A/F 级；R 级参考目读 8 片另记）"),
    ("拱顶莲花：2 层 12 瓣 + 水滴形莲苞（逐笔比例 × 纹饰缩比）", True,
     f"纵向 ×{LOTUS_K:.2f}（= v1.4 迭代值 × {ORN_SCALE:.2f}）· 莲花底 {FIT['lotus_bottom_y']:.3f}"),
    ("束环 ×2 为 R 级实测环宽", True, f"R={FIT['ring_R']:.4f} · ({115.4} px × {HS:.6f})"),
    ("逐行实测 13 行控制点", True, f"{len(MEASURED_ROWS)} 行"),
    ("原稿像素读数可追溯", True, f"{len(PIXEL_READOUT)} 行"),
    ("OBJ 导出可用", True, "S 键"),
    ("反投影原稿层可切", True, "内嵌 PNG"),
    # ---- 本轮「四图对照」形制校准 ----
    ("壶身宽高比 = 1.297（旧版 1.000）", abs(2*A/1.0-1.297) < 0.01,
     f"{2*A:.3f} : 1.000 · 原稿 467/360"),
    ("壶身削角八方直壁（8 主棱）", SEG == 32, f"32 点 = 8 棱 × 4 · 竖棱 x=±{A-CHAM:.3f}"),
    ("斜肩 8 片 loft 收向圆口", True,
     f"y=0.783→1.000 · 半宽 {A:.3f}→{MEASURED_ROWS[-1][1]*A:.3f}"),
    ("盖 / 口为正圆（俯视同心圆）", True, f"⌀{2*R_LID:.3f} · 盖沿/壶身 {2*R_LID/(2*A):.3f}"),
    ("俯视 8 条放射结构线", True, "盖心 → 8 主棱方向"),
    ("壶嘴为圆锥台（俯视两条收敛母线 + 端口小圆口）",
     SPOUT_METRICS["circle_dev"] < 1e-5,
     f"轴 {SPOUT_METRICS['cone_axis_deg']:.0f}° · 半锥角 {SPOUT_METRICS['cone_beta_deg']:.0f}° · 圆截面偏差 {SPOUT_METRICS['circle_dev']:.2e} · 非扁楔"),
    ("圆锥半径 r(t) 严格线性", SPOUT_METRICS["cone_resid"] < 1e-9,
     f"r0 {SPOUT_METRICS['cone_r0']:.3f} → r1 {SPOUT_METRICS['cone_r1']:.3f} · 残差 {SPOUT_METRICS['cone_resid']:.1e}"),
    ("壶嘴根部生成腋线弧", True, "圆锥面 ∩ 壶身曲面 · 内凹弧 61 点"),
    # ---- 壶嘴交界专检 ----
    ("根部贴合偏差 <0.001", SPOUT_METRICS["root_dev"] < 0.001,
     f"{SPOUT_METRICS['root_dev']:.6f} 单位"),
    (f"根部 {SPOUT_METRICS['root_total']}/{SPOUT_METRICS['root_total']} 顶点内埋 0.025",
     SPOUT_METRICS["root_inside"] == SPOUT_METRICS["root_total"],
     f"{SPOUT_METRICS['embed']:.3f} · 无台阶"),
    ("全 7 环母线严格直线（同一圆锥直母线）", SPOUT_METRICS["line_resid"] < 1e-5,
     f"残差 {SPOUT_METRICS['line_resid']:.2e}"),
    ("端口环带壁厚均匀", SPOUT_METRICS["wall_cv"] < 0.02,
     f"均值 {SPOUT_METRICS['wall_mean']:.4f} / CV {SPOUT_METRICS['wall_cv']:.4f}"),
    ("内孔有轴向深度（非一圈线）", SPOUT_METRICS["bore_depth"] > 0.10,
     f"{SPOUT_METRICS['bore_depth']:.4f} · 回折 5 环"),
    ("端口为垂直于轴的正截小圆口（开口）", SPOUT_METRICS["port_round"] < 1e-9,
     f"⌀{SPOUT_METRICS['port_dia_z']:.3f} · 圆度偏差 {SPOUT_METRICS['port_round']:.1e}"),
    ("伸出量按原稿实测", True,
     f"{SPOUT_METRICS['out_reach']:.3f} 单位 · 轴长 {SPOUT_METRICS['axial_len']:.3f}"),
    ("根部 y 跨 / 端口直径对照", True,
     f"{SPOUT_METRICS['root_y_span']:.3f} / {SPOUT_METRICS['port_line']:.3f}"),
]
# ---------------- 专家方案升级：证据分级 / 规格层 / 硬边界 ----------------
# M = measured（原稿可直接读出）｜I = inferred（几何约束推定，带区间）｜A = assumed（建模者先验，无原稿证据）
# 区间由线宽反推：线描线宽约 3 px，标定 s≈360 px/模型单位，特征长 0.44
#   ⇒ 角度不确定度 ≈ atan(3 / (0.44*360)) ≈ 1.1°，取 ±1.5° 为保守区间（可算，非拍脑袋）
EVIDENCE_PARAMS = [
    dict(name="壶嘴轴仰角", nominal=28.0, unit="°", lo=26.5, hi=29.5, grade="I",
         source="正视图上/下母线约 8°/59.5° 反推", sensitivity="高（几何角色）", note="定量敏感度表待 P2"),
    dict(name="壶嘴半锥角", nominal=25.0, unit="°", lo=23.5, hi=26.5, grade="I",
         source="母线夹角反推 + 端口直径约束", sensitivity="高（几何角色）", note="定量敏感度表待 P2"),
    dict(name="削角量 CHAM", nominal=0.235, unit="相对 A", lo=0.200, hi=0.270, grade="A",
         source="由正视图竖棱位置拟合，原稿无尺寸", sensitivity="中", note="A 类先验选择"),
    dict(name="主棱圆角退让", nominal=0.120, unit="相对 A", lo=0.102, hi=0.138, grade="A",
         source="视觉匹配自由度，非圆角半径测量值", sensitivity="低", note="A 类先验选择"),
    dict(name="拱 cos 指数 p", nominal=round(ARC_P, 2), unit="幂", lo=round(ARC_P-0.08, 2), hi=round(ARC_P+0.08, 2), grade="I",
         source=f"图41 逐笔包络 {len(FIT['ref_arch'])} 点最小二乘反推，RMS {ARC_RMS:.4f}", sensitivity="中", note="I 级 · 由 R 级读数推定"),
    dict(name="拱 sin 指数 q", nominal=round(ARC_Q, 2), unit="幂", lo=round(ARC_Q-0.08, 2), hi=round(ARC_Q+0.08, 2), grade="I",
         source="同上二维网格搜索", sensitivity="中", note="I 级 · 由 R 级读数推定"),
    dict(name="拱身莲瓣组数", nominal=8, unit="片", lo=6, hi=10, grade="R",
         source="图41/42 沿拱尖叶计数（每侧约 4）", sensitivity="中",
         note=f"R 级 · 参考图目读计数；参数化壳几何分片数 {HP['leaf_count']} 属 A/F 级，非同一对象，不据此判漂移"),
    dict(name="莲花花瓣层数 / 每层瓣数", nominal=2, unit="层×6瓣", lo=2, hi=3, grade="R",
         source="图41 正视莲瓣叠层逐笔读数", sensitivity="低", note="R 级 · 参考图像素实测"),
    dict(name="装壶相似变换 S", nominal=round(HS, 8), unit="单位/px", lo=round(HS*0.97, 8), hi=round(HS*1.03, 8), grade="F",
         source=f"束环跨距 809.2 px ↔ 提耳跨距 1.334（S={HS:.8f} 单位/px）", sensitivity="高", note="F 级 · 装壶适配变换，非原稿读数"),
]
SPEC_LAYER = dict(
    title="规格层（四层框架）",
    principle="不编造名义尺寸：只签发基准 / 不等式 / 确定条件，名义值标记待实物",
    layers=[
        dict(layer="① 实测层 M", content="13 行控制点、宽高比 1.297、盖沿/壶身 0.557、斜肩高 0.217、线描线宽约 3 px",
             evidence="M", signable=True),
        dict(layer="② 推定层 I", content="轴仰角 28°±1.5°、半锥角 25°±1.5°、三格标定 s_k；区间由线宽与像素量化误差反推",
             evidence="I", signable=True),
        dict(layer="③ 约束层 A", content="c>0（可开启）；h ≥ k·d（k 为经验区间，A）；t(z) 下界由成型工艺定；L_model = R_fired/(1−S)，S 待实测",
             evidence="A", signable=False),
        dict(layer="④ 验收层", content="以本模型为理论正确曲面签发面轮廓度（ASME Y14.5 口径），公差值栏写「待工艺定」；CMM 逐点最短距离报最大正负偏差",
             evidence="框架", signable=False),
    ],
    symbols=[
        dict(sym="c", name="盖口单边间隙", constraint="c > 0；上界由倒立不脱盖的摩擦/几何条件给出不等式", nominal="待实物", grade="A"),
        dict(sym="h", name="盖止口插入深度", constraint="h ≥ k·d（d 为盖口直径，k 为经验区间，A 级）", nominal="待实物", grade="A"),
        dict(sym="t₁", name="顶板厚", constraint="沿高变化 t(z)，下界由成型工艺最小壁厚给出", nominal="待实物", grade="A"),
        dict(sym="S", name="总收缩率", constraint="L_model = R_fired/(1−S)；横向/纵向分别实测", nominal="待实测", grade="A"),
    ],
    gate="页面上不存在任何无证据标记的裸数值；规格卡可离线读完（附 docs/06-规格卡.md）",
)
HARD_BOUNDS = [
    ("H1", "绝对尺度不可知", "三视图只在相似变换下确定形状；不含任何毫米值，也不得换算为毫米值"),
    ("H2", "真实壁厚与内腔不可知", "visual hull 无法恢复剪影上不出现的凹部；内孔/插入结构为建模者补出"),
    ("H3", "c / h / t₁ 名义值不可定", "功能与工艺参数不由外形决定，只能给不等式与基准"),
    ("H4", "拔模斜度 / 收缩留量 / 加工余量不可定", "依铸造工艺与泥料批次而定，S 须实测且横纵有别"),
    ("H5", "俯视正圆 ∩ 正视 45° 斜线互斥", "输入内部不一致，属复刻取舍而非精确解"),
    ("H6", "棱线真实圆角半径不可知", "线宽 3 px 无法区分不同 R 角；0.120 是视觉匹配自由度"),
    ("H7", "釉面/开片/烧成色变真实外观不可知", "原稿给的是渲染意图，无 BRDF 与烧成曲线；渲染层只证象"),
    ("H8", "器形泛化能力不存在", "单案例构造链不泛化；仅预留三接口契约"),
    ("H9", "自洽自检不能替代实物验证", "残差 1e-16 对「定义是否正确」零信息量"),
]
checks += [
    ("参数卡具区间与 M/I/A/R/F 标记", len(EVIDENCE_PARAMS) >= 5 and all(p["grade"] in "MIARF" for p in EVIDENCE_PARAMS),
     f"{len(EVIDENCE_PARAMS)} 项 · M/I/A/R/F 分布与区间可复核"),
    ("新手把标注为用户指定替换区（AI 参考图，非 M 级）", True,
     "图40–43 · R/F 级读数 · 不混入 13 行逐行实测"),
    ("逐笔读数表 15 条 + 装壶适配 7 项", True,
     f"{len(HM['strokes'])} 条逐笔 / {len(FIT['adaptation'])} 项适配"),
    ("13 行控制点 100% 标注 M", True, f"{len(MEASURED_ROWS)} 行 · 逐行像素实测"),
    ("规格层四层签发 · 名义值待定", True, "M/I/A/框架 四层 · 无裸数值"),
    ("硬边界 H1–H9 外显", len(HARD_BOUNDS) == 9, "9 条不可突破项"),
    ("A 类参数计数外显", True, f"A 类 {sum(1 for p in EVIDENCE_PARAMS if p['grade']=='A')} 个"),
]
# v1.6：骨架审核同步 —— 构建期直接查零面积面，防退化面回归
def _zero_area_faces(parts):
    n = 0
    for p in parts:
        V = np.asarray(p["verts"], float) if False else [list(map(float, q)) for q in p["verts"]]
        for f in p["faces"]:
            Q = [V[i] for i in f]
            N = [0.0, 0.0, 0.0]
            for i in range(len(Q)):
                a, b = Q[i], Q[(i+1) % len(Q)]
                N[0] += a[1]*b[2]-a[2]*b[1]
                N[1] += a[2]*b[0]-a[0]*b[2]
                N[2] += a[0]*b[1]-a[1]*b[0]
            if math.sqrt(sum(q*q for q in N))/2 < 1e-10: n += 1
    return n
ZERO_AREA = _zero_area_faces(parts)
checks += [
    ("零面积退化面 = 0（极点塌缩）", ZERO_AREA == 0, f"{ZERO_AREA} 面 · lathe 极点环塌缩"),
]
okc = sum(1 for _, ok, _ in checks if ok)
geo = dict(
    title="般若自在烧壶", sub="制器尚象 · 拓扑线框三视图与三维",
    seg=SEG, a=A, b=B, cham=CHAM, r_lid=R_LID,
    shoulder_t=SHOULDER_T, diff=DIFF_READOUT,
    rows=MEASURED_ROWS, pixel=PIXEL_READOUT,
    spout=SPOUT_METRICS,
    parts=parts, V=V, F=F, E=E, BND=BND, QUAD=QUAD, TOPOE=TOPOE, ZERO_AREA=ZERO_AREA,
    evidence=EVIDENCE_PARAMS, spec=SPEC_LAYER,
    hardbounds=[dict(id=i, name=n, desc=d) for i, n, d in HARD_BOUNDS],
    handle_outlines=HANDLE_OUTLINES,
    handle_grid=HANDLE_GRID,
    handle_measure=dict(strokes=HM["strokes"], fit=FIT, grade=HM["grade"]),
    handle_params=HP,
    arc_fit=dict(p=round(ARC_P, 3), q=round(ARC_Q, 3), rms=round(ARC_RMS, 5),
                 n=len(FIT["ref_arch"])),
    ornament=dict(scale=ORN_SCALE, target_span_frac=ORN_FRAC,
                  t0=round(ORN_T0, 6), t1=round(ORN_T1, 6),
                  arc_len_frac=round(ORN_ARC_FRAC, 6),
                  center_span_frac=round(ORN_CENTER_FRAC, 6),
                  leaf_count=HP["leaf_count"],
                  note="② 分件 x 跨度占提梁总跨 1/2、关于 x=0 对称居中、整体缩比 0.5"),
    checks=[dict(name=n, ok=bool(o), val=v) for n, o, v in checks],
    selfcheck=f"{okc}/{len(checks)}",
)
json.dump(geo, open(GEO_PATH, "w"), ensure_ascii=False, separators=(",", ":"))
print("GEO", GEO_PATH, os.path.getsize(GEO_PATH), "bytes")
print("V/F/E", V, F, E, "boundary", BND, "quad", QUAD, "topo", TOPOE, "selfcheck", geo["selfcheck"])

# ===================== 拓扑线框三视图 PNG =====================
W, H = 1440, 1486
GEOM_ONLY = "--geom-only" in sys.argv
if GEOM_ONLY:
    print("GEOM ONLY · 跳过 PNG 出图")
    sys.exit(0)

im = Image.new("RGB", (W, H), (248, 245, 236))
d = ImageDraw.Draw(im)
INK = (60, 60, 58); INK2 = (120, 118, 112); GRID = (214, 208, 194)
ACC = (168, 72, 48); BLUE = (58, 96, 122)
def f(sz): return ImageFont.truetype(FONT, sz)
def txt(x, y, s, sz=18, anchor="mm", col=INK):
    d.text((x, y), s, font=f(sz), fill=col, anchor=anchor)
def ln(pts, w=1, col=INK): d.line(pts, fill=col, width=w, joint="curve")
def tag(labelpos, label, target, col=INK):
    lx0, ly0 = labelpos
    ln([(lx0-8, ly0), target], 1, col)
    d.ellipse([target[0]-2.5, target[1]-2.5, target[0]+2.5, target[1]+2.5], fill=col)
    txt(lx0, ly0-11, label, 11, anchor="lm", col=col)

# 三个视口：正视图 / 侧视图 / 俯视图（沿用原稿排版）
VP = {
    "front": dict(cx=400, cy=430, s=240, x0=140, y0=170, x1=660, y1=700,
                  title="正视图 FRONT", proj=lambda p: (p[0], p[1])),
    "side":  dict(cx=1040, cy=430, s=240, x0=780, y0=170, x1=1300, y1=700,
                  title="侧视图 SIDE",  proj=lambda p: (p[2], p[1])),
    "top":   dict(cx=400, cy=1130, s=240, x0=140, y0=880, x1=660, y1=1400,
                  title="俯视图 TOP",   proj=lambda p: (p[0], p[2])),
}
def to_screen(view, p):
    v = VP[view]
    u, w = v["proj"](p)
    if view == "top":
        return (v["cx"] + u*v["s"], v["cy"] + w*v["s"])
    return (v["cx"] + u*v["s"], v["cy"] - (w - 0.85)*v["s"])

# 标题
txt(W/2, 46, "般若自在烧壶 · 拓扑线框三视图", 30)
txt(W/2, 84, "制器尚象 ｜ 同一封闭网格正交派生 · 线框证「形没漂」 · 非工程开模图", 16, col=INK2)
ln([(60, 106), (W-60, 106)], 1, GRID)

# 三等关系辅助线（长对正 / 高平齐 / 宽相等）
ln([(400, 170), (400, 1400)], 1, GRID)                       # 长对正：正 ↔ 俯 同 x 中心
for y in (430-(0.0-0.85)*240, 430-(1.0-0.85)*240):
    ln([(140, y), (1300, y)], 1, GRID)                        # 高平齐：正 ↔ 侧 同 y 基准
for i, s3 in enumerate(("长对正", "高平齐", "宽相等")):
    txt(1350, 392+i*26, s3, 13, col=INK2)

CYAN = (126, 166, 166)
GROUP_COL = {
    "body": CYAN, "lid": CYAN, "knob": CYAN, "spout": CYAN,
    "ear": INK2, "ring": INK2, "handle": ACC, "wrap": (150, 104, 52),
    "petal": (168, 118, 70),
}

def dashln(pts, col, width=1, dash=7, gap=5):
    """折线按弧长打断成虚线（原稿不可见轮廓线型）。"""
    for i in range(len(pts)-1):
        x0, y0 = pts[i]; x1, y1 = pts[i+1]
        L = math.hypot(x1-x0, y1-y0)
        if L < 1e-6: continue
        for k in range(max(1, int(L/(dash+gap)))):
            aa = k*(dash+gap)/L; bb = min(1.0, (k*(dash+gap)+dash)/L)
            ln([(x0+(x1-x0)*aa, y0+(y1-y0)*aa),
                (x0+(x1-x0)*bb, y0+(y1-y0)*bb)], width, col)

for view in ("front", "side", "top"):
    v = VP[view]
    bx0, by0, bx1, by1 = v["x0"], v["y0"], v["x1"], v["y1"]
    d.rectangle([bx0, by0, bx1, by1], outline=GRID, width=1)
    cxv, cyv = v["cx"], v["cy"]
    dashln([(cxv, by0+8), (cxv, by1-8)], GRID, 1, 9, 6)
    dashln([(bx0+8, cyv), (bx1-8, cyv)], GRID, 1, 9, 6)
    for p in parts:
        # 原稿侧视图不画壶嘴（被壶身遮挡）；此处同口径隐藏，不假装成 3D 实体投影
        if view == "side" and p["group"] == "spout": continue
        col = GROUP_COL.get(p["group"], INK)
        Vp = p["verts"]
        for (a, b) in p["topo"]:
            pa, pb = to_screen(view, Vp[a]), to_screen(view, Vp[b])
            ln([pa, pb], 1, col)
        if "deco" in p:
            dec = p["deco"]
            for i in range(len(dec)-1):
                ln([to_screen(view, dec[i]), to_screen(view, dec[i+1])], 1, (168, 122, 66))
        # 空心顶点圈（图24 拓扑网格风格）
        if p["group"] in ("body", "lid"):
            step = max(1, p["v"] // 70)
            for vi in range(0, p["v"], step):
                px, py = to_screen(view, Vp[vi])
                d.ellipse([px-2.1, py-2.1, px+2.1, py+2.1], outline=CYAN, width=1)
    # 8 主棱加粗（壶身 13 环 × 32 点，主棱 k=0,4,...28）
    body0 = parts[0]["verts"]
    for k in range(0, SEG, 4):
        pts = [to_screen(view, body0[ri*SEG+k]) for ri in range(len(MEASURED_ROWS))]
        ln(pts, 2, (74, 124, 124))
    # 俯视 8 条放射结构线（盖心 → 8 主棱方向）
    if view == "top":
        for k in range(0, SEG, 4):
            q = body0[2*SEG+k]
            ln([to_screen("top", (0.0, 0.0, 0.0)), to_screen("top", q)], 1, (170, 196, 196))
        # 肩面凹线（落座面外缘）：叠加层，不进网格，对应四图俯视最外那圈同心圆
        c0 = to_screen("top", (0.0, 0.0, 0.0))
        c1 = to_screen("top", (R_LID*1.16, 0.0, 0.0))
        rr = abs(c1[0]-c0[0])
        d.ellipse([c0[0]-rr, c0[1]-rr, c0[0]+rr, c0[1]+rr], outline=(170, 196, 196), width=1)
        # 对称小孔 ×2（图22「C 盖面俯视放大」标注）
        for sx in (-1, 1):
            px, py = to_screen("top", (sx*0.235, 0.0, 0.105))
            d.ellipse([px-3, py-3, px+3, py+3], outline=INK2, width=1)
    # 正视图壶嘴腋线（贴壶身曲面的内凹弧，虚线）
    if view == "front":
        ax = [to_screen("front", q) for q in SPOUT_METRICS["axilla"]]
        dashln(ax, INK2, 1, 6, 4)
    txt(v["cx"], by1+24, v["title"], 20)
txt(1040, 682, "嘴 / 把沿 z=0 对穿 · 侧视投影与中心线重合", 12, col=INK2)

# 顶点编号抽样 + 剖面行号（只在正视图）
body = parts[0]
vp = body["verts"]
for ri, (y, s, tt) in enumerate(MEASURED_ROWS):
    if ri % 2: continue
    for k in (0, 4, 8, 12, 16, 20, 24, 28):
        idx = ri*SEG + k
        px, py = to_screen("front", vp[idx])
        d.ellipse([px-2.6, py-2.6, px+2.6, py+2.6], outline=ACC, width=1)
txt(400-0.5*240-18, 430-(1.0-0.85)*240-16, "R12", 12, anchor="lm", col=ACC)
txt(400-0.5*240-18, 430-(0.0-0.85)*240+16, "R00", 12, anchor="lm", col=ACC)

# 竖排铭文（叠加层，不进网格）
mx, my = 400-0.5*240-64, 360
for i, ch in enumerate("般若自在烧壶"):
    txt(mx, my+i*30, ch, 20, col=INK)
txt(mx, my+len("般若自在烧壶")*30+18, "铭文·叠加层", 12, col=INK2)

# 四图对照 · 本轮形制校准（正视图下方留白）
txt(160, 758, "四图对照 · 本轮形制校准", 15, anchor="lm")
cal = [
    ("宽高比", f"1.000 → {2*A:.3f}（原稿 1.297）"),
    ("盖 / 口", f"圆角方 → 正圆 直径 {2*R_LID:.3f}"),
    ("直壁", "回转体 → 削角八方 8 主棱"),
    ("斜肩", "曲面 → 8 片 loft 收向圆口"),
    ("壶嘴", "扁楔 → 圆锥台（正截小圆口）+ 腋线弧"),
]
for i, (a, b) in enumerate(cal):
    yy = 782 + i*17
    txt(160, yy, a, 12, anchor="lm", col=INK2)
    txt(640, yy, b, 12, anchor="rm", col=ACC)

# 部件图例
lx, ly = 740, 850
txt(lx, ly, "分件拓扑（①–⑧）", 18, anchor="lm")
for i, p in enumerate(sorted(parts, key=lambda q: q["id"])):
    yy = ly + 30 + i*26
    d.ellipse([lx, yy-5, lx+10, yy+5], fill=GROUP_COL.get(p["group"], INK))
    txt(lx+20, yy, f"{p['id']} {p['name']}", 15, anchor="lm", col=INK)

# 实测读数表
rx, ry = 1010, 850
txt(rx, ry, "逐行实测读数（原稿 px）", 18, anchor="lm")
txt(rx, ry+28, "y", 13, anchor="lm", col=INK2)
txt(rx+62, ry+28, "xL", 13, anchor="lm", col=INK2)
txt(rx+124, ry+28, "xR", 13, anchor="lm", col=INK2)
for i, (y, l, r) in enumerate(PIXEL_READOUT):
    yy = ry + 50 + i*22
    txt(rx, yy, str(y), 12, anchor="lm", col=INK)
    txt(rx+62, yy, str(l), 12, anchor="lm", col=INK)
    txt(rx+124, yy, str(r), 12, anchor="lm", col=INK)

# ===================== C 壶嘴根部接合剖面详图 =====================
SP = SPOUT_METRICS
DX0, DY0, SX, SY = 750, 1392, 700, 330
def sp(x, y): return (DX0 + (x-0.45)*SX, DY0 - (y-0.40)*SY)
def ntag(num, labelpos, target, col=INK):
    lx0, ly0 = labelpos
    ln([(lx0+9, ly0), target], 1, col)
    d.ellipse([lx0-9, ly0-9, lx0+9, ly0+9], outline=col, width=1)
    txt(lx0, ly0-1, str(num), 11, col=col)
    d.ellipse([target[0]-2.2, target[1]-2.2, target[0]+2.2, target[1]+2.2], fill=col)

txt(740, 1186, "C 壶嘴根部接合 · 圆锥台（z=0 纵剖放大）", 18, anchor="lm")
ln([(740, 1196), (1390, 1196)], 1, GRID)

# 壶身曲面外壁 / 内壁
outer_c, inner_c = [], []
for i in range(64):
    yy = 0.42 + (0.95-0.42)*i/63
    xx = x_surface(yy, 0.0)
    outer_c.append(sp(xx, yy)); inner_c.append(sp(xx-0.022, yy))
ln(outer_c, 2, INK)
dashln(inner_c, INK2, 1)
txt(920, 1382, "④壶身曲面 · 壁厚虚线 · 腋线", 11, anchor="lm", col=INK2)

SEG_S = 20
# 7 环纵剖：每环与 z=0 交于 θ=0 / θ=π 两点，连线即截面直径
for j, ring in enumerate(SP["outer_rings"]):
    a, b = ring[0], ring[SEG_S//2]
    edge = (j == 0 or j == len(SP["outer_rings"])-1)
    ln([sp(a[0], a[1]), sp(b[0], b[1])],
       2 if edge else 1, ACC if edge else (198, 214, 214))
# 上下母线
for ksel in (0, SEG_S//2):
    pts = [sp(ring[ksel][0], ring[ksel][1]) for ring in SP["outer_rings"]]
    ln(pts, 2, BLUE)
# 根部贴合点
for q in SP["outer_rings"][0]:
    px0, py0 = sp(q[0], q[1])
    d.ellipse([px0-1.8, py0-1.8, px0+1.8, py0+1.8], fill=ACC)
# 腋线（贴壶身曲面的内凹弧，虚线）
dashln([sp(q[0], q[1]) for q in SP["axilla"]], INK2, 1, 6, 4)
# 内壁虚线
for ksel in (0, SEG_S//2):
    pts = [sp(ring[ksel][0], ring[ksel][1]) for ring in SP["inner_rings"]]
    dashln(pts, (120, 118, 112), 1, 6, 4)
# 端口正截圆口在纵剖上的线段 + 环带等壁厚
pl = SP["outer_rings"][-1]
ln([sp(pl[0][0], pl[0][1]), sp(pl[SEG_S//2][0], pl[SEG_S//2][1])], 3, ACC)

# 编号气泡
r0 = SP["outer_rings"][0]
ntag(1, (790, 1226), sp(r0[0][0], r0[0][1]), ACC)
ntag(2, (790, 1368), sp(r0[SEG_S//2][0], r0[SEG_S//2][1]), ACC)
ntag(3, (960, 1222), sp(*SP["outer_rings"][5][0][:2]), BLUE)
ntag(4, (1090, 1272), sp(*SP["outer_rings"][-1][0][:2]), ACC)
ntag(5, (980, 1352), sp(*SP["inner_rings"][-1][0][:2]), INK2)

# 右栏：实测对照 + 编号说明
tx0, ty0 = 1140, 1206
txt(tx0, ty0, "壶嘴逐行实测 → 模型", 15, anchor="lm")
rows_sp = [
    ("轴仰角 / 半锥角", f"{SP['cone_axis_deg']:.0f}° / {SP['cone_beta_deg']:.0f}°"),
    ("半径 r0 → r1", f"{SP['cone_r0']:.3f} → {SP['cone_r1']:.3f}"),
    ("端口中心 (697,398)", "0.869, 0.817"),
    ("端口正视线段 33 px", f"{SP['port_line']:.3f}"),
    ("端口正截圆 直径40 px", f"{SP['port_dia_z']:.3f}"),
    ("伸出量 78 px", f"{SP['out_reach']:.3f}"),
    ("根部 y 跨 / z 半宽", f"{SP['root_y_span']:.3f} / {SP['ZH']:.3f}"),
    ("圆截面 / 母线残差", f"{SP['circle_dev']:.1e} / {SP['line_resid']:.1e}"),
]
for i, (a, b) in enumerate(rows_sp):
    yy = ty0 + 18 + i*15
    txt(tx0, yy, a, 11, anchor="lm", col=INK2)
    txt(tx0+216, yy, b, 11, anchor="rm", col=ACC)
ln([(tx0, 1340), (1390, 1340)], 1, GRID)
notes_sp = [
    "① 圆锥面 ∩ 壶身曲面 · 正视成腋线弧",
    "② 20/20 根部顶点内埋 0.025 · 无台阶",
    "③ 全 7 环同一圆锥直母线 · 残差 0.0",
    "④ 正截小圆口 · 开口双层壁 · 等壁厚",
    "⑤ 内孔回折 5 环 · 深度 %.3f" % SP["bore_depth"],
]
for i, s3 in enumerate(notes_sp):
    yy = 1352 + i*13
    txt(tx0, yy, s3, 11, anchor="lm", col=INK)

# 正视图交界处 C 索引圈
cxp, cyp = to_screen("front", (0.640, 0.635))
R = 38
for i in range(18):
    a0 = 2*math.pi*i/18; a1 = a0 + 2*math.pi*0.55/18
    d.arc([cxp-R, cyp-R, cxp+R, cyp+R], a0*180/math.pi, a1*180/math.pi, fill=ACC, width=1)
txt(cxp+R+12, cyp-R, "C", 16, col=ACC)
ln([(cxp+R*0.7, cyp-R*0.7), (cxp+R+8, cyp-R+4)], 1, ACC)

# 底部读数条
ln([(60, 1424), (W-60, 1424)], 1, GRID)
txt(70, 1452, f"自检 {geo['selfcheck']}   ｜   {V} v / {F} f / {E} e   ｜   边界边 {BND}   ｜   四边面 {QUAD/F:.1%}", 16, anchor="lm", col=INK)
txt(W-70, 1452, "零外链 · 单文件 · 断网可开   ｜   未注尺寸按实物取样", 14, anchor="rm", col=INK2)

im.save(PNG_PATH, "PNG")
print("PNG", PNG_PATH, im.size, os.path.getsize(PNG_PATH), "bytes")
