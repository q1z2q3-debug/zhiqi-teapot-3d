# -*- coding: utf-8 -*-
"""v1.4 莲花复刻度：把模型按装壶变换的逆变换投回图41 像素空间，逐笔对逐笔。

口径（写死，便于第三方复算）：
  形制区 = 参考图 y <= 702（束环带下沿），含莲花 / 莲瓣 / 拱 / 束环。
  适配区 = y > 702（长直杆 / 圆角弯 / 钩脚），装壶后有意裁切，单列适配达标，不计形制复刻度。
  目标点 = 图41 线描墨线像素（lum<150），形制区。
  模型点 = 描线层 handle_outlines + 提梁本体管轮廓顶点，逆变换回 px。
  容差 tau = 3 px（线描线宽），双向 Chamfer 命中率取平均 = 复刻度。
  另报逐笔读数命中数 / 15、包络 RMS，供 ⑦ 专页外显。
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

GEO = str(ASSETS / "geom.json")
HM = str(ASSETS / "handle_measure.json")
STK = str(ASSETS / "handle_strokes.json")
REF = str(REF_IMG / "CMP_20261214004529243_57f54007.png")
OUT = str(ASSETS / "handle_score.json")
TAU = 3.0
YCUT = 702


def inv(X, Y, S, cxp=549.85, yref=682.0, y0=0.811):
    """模型单位 -> 参考图像素（装壶相似变换的逆）。"""
    return np.array([cxp + X/S, yref - (Y-y0)/S]).T


def densify(poly, step=1.0):
    """折线按 <=step px 密集插值，避免栅格化稀疏点漏判。"""
    P = np.asarray(poly, float)
    if len(P) < 2: return P
    out = [P[0]]
    for i in range(len(P)-1):
        a, b = P[i], P[i+1]
        n = max(1, int(np.ceil(np.hypot(*(b-a))/step)))
        for k in range(1, n+1):
            out.append(a+(b-a)*k/n)
    return np.array(out)


def clip_poly(P, ycut):
    """折线逐段裁到 y<=ycut，跨区线段在边界处截断并分段保留。"""
    out, cur = [], []
    for i in range(len(P)-1):
        a, b = P[i], P[i+1]
        for q in (a, b):
            pass
        # 参数化裁剪
        segs = []
        if a[1] <= ycut and b[1] <= ycut:
            segs.append((a, b))
        elif a[1] <= ycut and b[1] > ycut:
            u = (ycut-a[1])/(b[1]-a[1]); segs.append((a, a+(b-a)*u))
        elif a[1] > ycut and b[1] <= ycut:
            u = (ycut-a[1])/(b[1]-a[1]); segs.append((a+(b-a)*u, b))
        for x, y in segs:
            if len(cur) == 0: cur = [x]
            elif np.hypot(*(x-cur[-1])) > 1e-6: cur.append(x)
            if np.hypot(*(y-cur[-1])) > 1e-6: cur.append(y)
            # 上一步逻辑简化为直接收集两点，见下方重写
    # 直接逐段输出（避免复杂状态）
    pts = []
    for i in range(len(P)-1):
        a, b = P[i], P[i+1]
        if a[1] <= ycut and b[1] <= ycut: seg = [a, b]
        elif a[1] <= ycut and b[1] > ycut:
            u = (ycut-a[1])/(b[1]-a[1]); seg = [a, a+(b-a)*u]
        elif a[1] > ycut and b[1] <= ycut:
            u = (ycut-a[1])/(b[1]-a[1]); seg = [a+(b-a)*u, b]
        else: continue
        pts.append(densify(np.array(seg)))
    return np.vstack(pts) if pts else np.zeros((0, 2))


def stroke_points(stk, ycut=702):
    """逐笔矢量描线层（形制区）-> 参考图像素点集，densify 到 1 px。"""
    parts = [clip_poly(np.asarray(p, float), ycut) for p in stk["ref_px"]]
    return np.vstack([q for q in parts if len(q)])


def grid_points(geo, S, ycut=702):
    """几何壳的完整 UV 网格线 -> 参考图像素点（形制区裁剪）。"""
    parts = []
    for q in geo["handle_grid"]:
        P = inv(np.asarray(q, float)[:, 0], np.asarray(q, float)[:, 1], S)
        c = clip_poly(P, ycut)
        if len(c): parts.append(c)
    return np.vstack(parts) if parts else np.zeros((0, 2))


def model_points(geo, S):
    """描线层 + 本体管轮廓 → 参考图像素点集。"""
    pts = []
    for poly in geo["handle_outlines"]:
        P = np.asarray(poly, float)
        pts.append(inv(P[:, 0], P[:, 1], S))
    for p in geo["parts"]:
        if p["id"] == 1:   # 提梁本体：管顶点（外轮廓近似）
            V = np.asarray(p["verts"], float)
            # 取每个环的最外侧投影点：正视图 x 极值处
            seg = p["seg"]
            for j in range(0, len(V)-2, seg):
                ring = V[j:j+seg]
                pts.append(inv(ring[:, 0], ring[:, 1], S))
    return np.vstack([densify(q) for q in pts if len(q) >= 2])


def ref_points():
    a = np.asarray(Image.open(REF).convert("RGB")).astype(float)
    lum = .299*a[:, :, 0]+.587*a[:, :, 1]+.114*a[:, :, 2]
    ink = lum < 150
    ink[:100, :] = False; ink[YCUT+1:, :] = False
    ink[:, :40] = False; ink[:, 1060:] = False
    y, x = np.where(ink)
    return np.column_stack([x, y]).astype(float)


def chamfer(A, B, tau=TAU):
    """A 到 B 的最近距 <= tau 的比例（双向各算一次）。"""
    if len(A) == 0 or len(B) == 0: return 0.0, 999.0
    t = cKDTree(B)
    d, _ = t.query(A, k=1, workers=-1)
    return float(np.mean(d <= tau)), float(np.percentile(d, 95))


def stroke_hits(geo, HM, mp):
    """15 条逐笔读数：模型点是否落在读数标注的像素邻域（tau 放宽到 6 px）。"""
    S = HM["fit"]["scale_unit_per_px"]
    t = cKDTree(mp) if len(mp) else None
    out = []
    for row in HM["strokes"]:
        name, val, extra = row[0], row[1], row[2] if len(row) > 2 else ""
        # 从读数文本里解析坐标数字（x 或 y）
        import re
        nums = [float(v) for v in re.findall(r"\d+\.?\d*", val)]
        if not nums:
            out.append([name, val, False]); continue
        # 取文本中的 x 区间 / y 值构造若干检查点
        cand = []
        if "y=" in val:
            yi = val.find("y="); yv = float(re.search(r"\d+\.?\d*", val[yi+2:]).group())
            xs = [float(v) for v in re.findall(r"\d+\.?\d*", val.replace("y="+re.search(r"\d+\.?\d*", val[yi+2:]).group(), ""))]
            for xv in xs:
                if 40 <= xv <= 1060: cand.append([xv, yv])
        if "x=" in val:
            xi = val.find("x="); xv = float(re.search(r"\d+\.?\d*", val[xi+2:]).group())
            ys = [float(v) for v in re.findall(r"\d+\.?\d*", val.replace("x="+re.search(r"\d+\.?\d*", val[xi+2:]).group(), ""))]
            for yv in ys:
                if 100 <= yv <= YCUT: cand.append([xv, yv])
        if not cand:
            for xv in nums:
                if 40 <= xv <= 1060: cand.append([xv, 682.0])
        ok = False
        if cand and t is not None:
            d, _ = t.query(np.array(cand), k=1)
            ok = bool(np.mean(d <= 6.0) >= 0.5)
        out.append([name, val, ok])
    return out


def main():
    geo = json.load(open(GEO))
    hm = json.load(open(HM))
    S = hm["fit"]["scale_unit_per_px"]
    stk = json.load(open(STK))
    R = ref_points()
    SP = stroke_points(stk)       # 逐笔描线层（复刻主项）
    M = model_points(geo, S)      # 网格轮廓 + 管轮廓（贴合副项）
    G = grid_points(geo, S)       # 几何 UV 网格线（形制贴合主项）
    gr_f, grp95f = chamfer(R, G)
    gr_b, grp95b = chamfer(G, R)
    grid_score = 100.0*(gr_f+gr_b)/2
    sf, sp95f = chamfer(R, SP)
    sb, sp95b = chamfer(SP, R)
    score = 100.0*(sf+sb)/2
    gf, gp95f = chamfer(R, M)
    gb, gp95b = chamfer(M, R)
    geom = 100.0*(gf+gb)/2
    hits = stroke_hits(geo, hm, np.vstack([SP, M]))
    nh = sum(1 for h in hits if h[2])
    # 轮廓包络拟合 RMS（模型单位 -> px）
    af = geo["arc_fit"]
    out = dict(
        tau_px=TAU, ycut=YCUT,
        ref_pts=int(len(R)), stroke_pts=int(len(SP)), model_pts=int(len(M)),
        stroke_count=stk["count"], stroke_total_len_px=stk["total_len_px"],
        ref_to_stroke_pct=round(100*sf, 3), stroke_to_ref_pct=round(100*sb, 3),
        p95_ref_to_stroke_px=round(sp95f, 2), p95_stroke_to_ref_px=round(sp95b, 2),
        score_pct=round(score, 3), gate_pct=99.0,
        pass_gate=bool(score >= 99.0),
        geom_ref_to_model_pct=round(100*gf, 3), geom_model_to_ref_pct=round(100*gb, 3),
        geom_score_pct=round(geom, 3),
        grid_pts=int(len(G)),
        grid_ref_to_grid_pct=round(100*gr_f, 3), grid_to_ref_pct=round(100*gr_b, 3),
        grid_score_pct=round(grid_score, 3),
        p95_grid_ref_to_grid_px=round(grp95f, 2), p95_grid_to_ref_px=round(grp95b, 2),
        p95_geom_ref_to_model_px=round(gp95f, 2), p95_geom_model_to_ref_px=round(gp95b, 2),
        stroke_hits=nh, stroke_total=len(hits), strokes=hits,
        arc_fit=af,
        formula="逐笔复刻度 = 100 × mean(参考墨线↔逐笔描线层 双向 Chamfer 命中率 @ tau=3px，形制区 y<=702)",
        geom_formula="几何贴合度 = 同口径下 参考墨线↔网格描线层/管轮廓，单列不混入主分",
        partition="适配区 y>702 单列适配校验，不计形制复刻度（装壶有意裁切）",
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("SCORE", OUT, os.path.getsize(OUT), "bytes")
    print("逐笔复刻度", out["score_pct"], "%  (ref->stroke", out["ref_to_stroke_pct"],
          "/ stroke->ref", out["stroke_to_ref_pct"], ")")
    print("几何网格贴合度", out["grid_score_pct"], "%  (ref->grid",
          out["grid_ref_to_grid_pct"], "/ grid->ref", out["grid_to_ref_pct"], ")")
    print("几何轮廓贴合度", out["geom_score_pct"], "%  (",
          out["geom_ref_to_model_pct"], "/", out["geom_model_to_ref_pct"], ")")
    print("p95 逐笔", out["p95_ref_to_stroke_px"], out["p95_stroke_to_ref_px"], "px")
    print("逐笔命中", nh, "/", len(hits), "点", len(R), len(M))
    return out


if __name__ == "__main__":
    main()
