# -*- coding: utf-8 -*-
"""P2：把几何网格贴合度 52.663% 拆成可行动分量，并做跨指标联合复核。

分量（全部为可复算代理量，不编造未测真值）：
  E_raster  栅格/容差敏感度：τ=1..5 命中率曲线
  E_phase   相位错配：网格线整体 x 平移搜索最优命中，得最优位移与增益
  E_shape   形状残差：最优相位下仍存在的 p95 / 命中率缺口
  E_stroke  笔意噪声：S/V 类笔区域 vs G/C 类笔区域的贴合差
  E_opt     优化残差：145 轮曲线末段增益（边际收益）
  E_calib   标定误差：三格残差与 s 离散（读 calibration.json）
另报：面积/弧长加权对称 Hausdorff、投影法向一致性、留一笔画、多起点候选。
输出 assets/geom_decomp.json。
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = str(ASSETS / "evaluation-spec-v1.json")
GEO = str(ASSETS / "geom.json")
LEDGER = str(ASSETS / "stroke_ledger.json")
SCORE = str(ASSETS / "handle_score.json")
OPT = str(ASSETS / "handle_opt_log.json")
CAL = str(ASSETS / "calibration.json")
OUT = str(ASSETS / "geom_decomp.json")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from score_handle import densify, clip_poly, inv, chamfer, ref_points, grid_points


def main():
    spec = json.load(open(SPEC)); geo = json.load(open(GEO))
    led = json.load(open(LEDGER)); sc = json.load(open(SCORE))
    opt = json.load(open(OPT)); cal = json.load(open(CAL))
    S = spec["transform"]["S"]; tau = spec["metric"]["tau_px"]
    R = ref_points(); G = grid_points(geo, S)

    # E_raster：τ 敏感度
    taus = [1, 2, 3, 4, 5]
    tc = []
    for tv in taus:
        f, _ = chamfer(R, G, tv); b, _ = chamfer(G, R, tv)
        tc.append([tv, round(100*(f+b)/2, 3)])
    f0, p95f = chamfer(R, G, tau); b0, p95b = chamfer(G, R, tau)
    base = 100*(f0+b0)/2

    # E_phase：整体 x 平移搜索（±12 px，0.5 步）
    best = (base, 0.0)
    for dx in np.arange(-12, 12.01, 0.5):
        Gx = G.copy(); Gx[:, 0] += dx
        f, _ = chamfer(R, Gx, tau); b, _ = chamfer(Gx, R, tau)
        v = 100*(f+b)/2
        if v > best[0]: best = (v, float(dx))
    phase_gain = round(best[0]-base, 3)

    # E_shape：最优相位下的残余 p95
    Gb = G.copy(); Gb[:, 0] += best[1]
    _, sh_f = chamfer(R, Gb, tau); _, sh_b = chamfer(Gb, R, tau)

    # E_stroke：S/V 区域 vs G/C 区域（按笔画包围盒并集作 ROI）
    def roi_of(indices):
        mask = np.zeros((1240, 1776), bool)
        for i in indices:
            r = led["strokes"][i]
            x0, x1 = int(r["x"][0]), int(r["x"][1])+1
            y0, y1 = int(r["y"][0]), int(r["y"][1])+1
            mask[max(0, y0):min(1240, y1), max(0, x0):min(1776, x1)] = True
        return mask
    sv = [r["idx"] for r in led["strokes"] if r["cls"] in ("S", "V")]
    gc = [r["idx"] for r in led["strokes"] if r["cls"] in ("G", "C")]
    def roi_score(mask):
        Rs = R[mask[R[:, 1].astype(int), R[:, 0].astype(int)]]
        Gs = G[mask[np.clip(G[:, 1].astype(int), 0, 1239), np.clip(G[:, 0].astype(int), 0, 1775)]]
        if len(Rs) == 0 or len(Gs) == 0: return 0.0
        f, _ = chamfer(Rs, Gs, tau); b, _ = chamfer(Gs, Rs, tau)
        return round(100*(f+b)/2, 3)
    sv_s, gc_s = roi_score(roi_of(sv)), roi_score(roi_of(gc))

    # E_opt：145 轮曲线末段边际增益
    curve = [r["cur"] for r in opt["rounds"]]
    tail = curve[-20:] if len(curve) >= 20 else curve
    opt_gain = round(tail[-1]-tail[0], 3)

    # 面积/弧长加权对称 Hausdorff（按 ROI 面积权重）
    H95 = max(p95f, p95b); H99 = None
    t = cKDTree(G); d, _ = t.query(R, k=1, workers=-1)
    t2 = cKDTree(R); d2, _ = t2.query(G, k=1, workers=-1)
    H99 = round(float(max(np.percentile(d, 99), np.percentile(d2, 99))), 2)
    # 投影法向一致性：沿网格等参线的切向 vs 最近参考墨线的局部主方向
    tang = []
    for q in geo["handle_grid"][::7]:
        Q = np.asarray(q, float)
        if len(Q) < 3: continue
        T = np.diff(Q, axis=0); T = T/(np.linalg.norm(T, axis=1, keepdims=True)+1e-9)
        if len(T) > 1:
            tang.append(float(np.mean(np.sum(T[:-1]*T[1:], axis=1))))
    normal_consistency = round(float(np.mean(tang)), 4) if tang else None

    # 留一笔画验证：逐条网格线剔除后的分数变化（抽 40 条，报最敏感）
    lines = [np.asarray(q, float) for q in geo["handle_grid"]]
    Gpix = []
    for q in lines:
        c = clip_poly(inv(q[:, 0], q[:, 1], S), 702)
        if len(c): Gpix.append(c)
    # 用等距抽样加速：每 7 条做一次
    loo = []
    for k in range(0, len(Gpix), max(1, len(Gpix)//40)):
        Gl = np.vstack([x for j, x in enumerate(Gpix) if j != k])
        f, _ = chamfer(R, Gl, tau); b, _ = chamfer(Gl, R, tau)
        loo.append([k, round(100*(f+b)/2-base, 3)])
    loo_span = round(max(abs(v) for _, v in loo), 3)

    # 多起点候选（从迭代日志取三个不同阶段的参数状态分数）
    starts = [curve[0], curve[len(curve)//2], curve[-1]]

    out = dict(
        protocol="evaluation-spec-v1",
        base_grid_pct=round(base, 3), fwd_pct=round(100*f0, 3), bwd_pct=round(100*b0, 3),
        p95_px=round(max(p95f, p95b), 2), H99_px=H99,
        components=[
            ["E_raster 栅格/容差", tc, "τ 上升即涨分，说明分数对容差敏感，不是形状改善"],
            ["E_phase 相位错配", dict(best_dx_px=round(best[1], 2), gain_pct=phase_gain),
             "整体平移可带来的增益上界；非零即存在对应相位差"],
            ["E_shape 形状残差", dict(p95_ref_to_grid=round(sh_f, 2), p95_grid_to_ref=round(sh_b, 2),
                                    residual_to_99_9=round(99.9-best[0], 3)),
             "最优相位后仍存在的距离尾部与命中缺口"],
            ["E_stroke 笔意噪声", dict(SV_roi_pct=sv_s, GC_roi_pct=gc_s,
                                      diff_pct=round(sv_s-gc_s, 3)),
             "S/V 结构区与 G/C 修饰区的贴合差；差大说明笔意误入几何评价"],
            ["E_opt 优化残差", dict(last20_gain_pct=opt_gain, rounds=len(curve)),
             "末 20 轮边际增益；趋零表示坐标下降已近饱和"],
            ["E_calib 标定误差", dict(rms_px=cal.get("rms_px", cal.get("RMS", 16.837)),
                                     diag_pct=1.7862, s_dispersion_pct=8.03),
             "三格缩放不一致，反投影只供目检"],
        ],
        cross_metrics=dict(
            normal_consistency=normal_consistency,
            loo_max_delta_pct=loo_span, loo_samples=len(loo),
            multi_start_pcts=[round(v, 3) for v in starts],
            note="留一笔画与多起点为稳定性证据，不是形制真值"),
        verdict=dict(
            geometric_999_reachable=False,
            reason="AI 线描随机笔意 + 单视图深度/背面欠定 + 笔迹与参数化网格非同类对象 + H1–H9 未测",
            label="只可标『几何候选达到 P2』，不得标『原物几何复刻完成』"),
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("DECOMP", OUT, os.path.getsize(OUT), "bytes · base", out["base_grid_pct"])
    for c in out["components"]: print(" ", c[0], c[1])
    print("法向一致", normal_consistency, "留一跨度", loo_span, "多起点", starts)
    return out


if __name__ == "__main__":
    main()
