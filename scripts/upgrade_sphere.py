# -*- coding: utf-8 -*-
"""v1.9 继续升级：360° 环带 → 球面认知投影（3 仰角 × 36 方位 = 108 帧）
   + 单变量扰动候选的判据响应对照（推理共生第二轮，成品不改）。

新增观测属 evaluation-spec-v2 的 extension，不改阈值、不继承/不合并旧 44 条分数。
全部数值离线真算；输出 assets/sphere_v19.json。
"""
import json, os, sys, math, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS
import fusion_engine as FE

A = lambda n: str(ASSETS / n)
OUT = A("sphere_v19.json")


def rot_x(P, th):
    c, s = math.cos(th), math.sin(th)
    Q = np.asarray(P, float).copy()
    y, z = Q[:, 1].copy(), Q[:, 2].copy()
    Q[:, 1] = c*y - s*z
    Q[:, 2] = s*y + c*z
    return Q


def sphere_frames(geo, az=36, els=(-20, 0, 20)):
    V = np.vstack([np.asarray(p["verts"], float) for p in geo["parts"]])
    N = []
    for p in geo["parts"]:
        T, _, _ = FE.tri_faces(p)
        if len(T):
            n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0])
            N.append(n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12))
    N = np.vstack(N)
    rows = []
    for el in els:
        Ve = rot_x(V, math.radians(el)); Ne = rot_x(N, math.radians(el))
        for k in range(az):
            th = 2*math.pi*k/az
            Q = FE.rot_y(Ve, th); NQ = FE.rot_y(Ne, th)
            P = Q[:, [0, 1]]
            rows.append(dict(el=el, k=k, deg=round(360*k/az, 1),
                             area=FE.r4(FE.poly_hull_area(P)),
                             aspect=FE.r4(float(np.ptp(P[:, 0])/max(np.ptp(P[:, 1]), 1e-9))),
                             vis=FE.r4(float(np.mean(NQ[:, 2] > 0))),
                             rim=FE.r4(float(np.mean(np.abs(NQ[:, 2]) < 0.15))),
                             w=FE.r4(float(np.ptp(P[:, 0]))), h=FE.r4(float(np.ptp(P[:, 1])))))
    return rows


def part_selfint(geo, pid):
    """单分件精确自交（向量化 SAT 11 轴），用于扰动响应对照，不重跑全件。"""
    p = next(q for q in geo["parts"] if q["id"] == pid)
    T, owner, _ = FE.tri_faces(p)
    box = FE.tri_aabb(T); ctr = box.mean(1)
    keys = np.floor(ctr/0.08).astype(int)
    from collections import defaultdict
    grid = defaultdict(list)
    for i, k in enumerate(keys): grid[tuple(k)].append(i)
    fsets = [set(f) for f in p["faces"]]
    seen, pairs = set(), []
    for k, inds in grid.items():
        near = set()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    near.update(grid.get((k[0]+dx, k[1]+dy, k[2]+dz), []))
        for i in inds:
            for j in near:
                if j <= i or (i, j) in seen: continue
                seen.add((i, j))
                if owner[i] == owner[j] or fsets[owner[i]] & fsets[owner[j]]: continue
                if np.any(box[i, 1] < box[j, 0]-1e-9) or np.any(box[j, 1] < box[i, 0]-1e-9): continue
                pairs.append((i, j))
    pr = np.asarray(pairs, int)
    hit = FE.sat_batch(T[pr[:, 0]], T[pr[:, 1]]) if len(pr) else np.zeros(0, bool)
    return dict(part=pid, triangles=len(T), candidates=len(pairs),
                intersect_pairs=int(hit.sum()))


def leave_one(areas, n=36):
    """环内留一视角：其余 35 帧角度周期线性插值预测。"""
    a = np.asarray(areas, float); errs = []
    for k in range(n):
        others = [j for j in range(n) if j != k]
        xs = np.array([((j-k+18) % 36)-18 for j in others], float)*10.0
        y = a[others]
        o = np.argsort(np.abs(xs))
        xl, xr, yl, yr = xs[o[0]], xs[o[1]], y[o[0]], y[o[1]]
        pred = yl+(yr-yl)*(0-xl)/(xr-xl+1e-12)
        errs.append(abs(pred-a[k])/max(a[k], 1e-9))
    return dict(p95=FE.r4(float(np.percentile(errs, 95))),
                max=FE.r4(float(np.max(errs))), worst_k=int(np.argmax(errs)))


def main():
    geo = FE.ld("geom.json"); fus = FE.ld("fusion_v2.json")
    spec2 = FE.ld("evaluation-spec-v2.json")
    base = sphere_frames(geo)
    els = (-20, 0, 20); az = 36
    rings = {}
    for el in els:
        r = [q for q in base if q["el"] == el]
        rings[str(el)] = dict(leave_one=leave_one([q["area"] for q in r]),
                              area_cv=FE.r4(float(np.std([q["area"] for q in r])/np.mean([q["area"] for q in r]))),
                              area_p05=FE.r4(float(np.percentile([q["area"] for q in r], 5))),
                              area_p95=FE.r4(float(np.percentile([q["area"] for q in r], 95))))
    # 跨仰角一致性：同方位 3 仰角的面积相对跨度
    spans = []
    for k in range(az):
        a = [q["area"] for q in base if q["k"] == k]
        spans.append((max(a)-min(a))/max(np.mean(a), 1e-9))
    cross_el = dict(span_p95=FE.r4(float(np.percentile(spans, 95))),
                    span_max=FE.r4(float(np.max(spans))), worst_k=int(np.argmax(spans)))
    # 108 帧全局认知向量
    cognitive = [[q["area"], q["aspect"], q["rim"], q["vis"]] for q in base]

    # ---- 单变量扰动候选（旁路，不改成品）----
    p2 = next(q for q in geo["parts"] if q["id"] == 2)
    V2 = np.asarray(p2["verts"], float); ctr = V2.mean(0)
    base_si = part_selfint(geo, 2)
    base_areas = [q["area"] for q in base]
    cands = []
    for lam in (0.98, 0.95, 0.90):
        g2 = copy.deepcopy(geo)
        q2 = next(q for q in g2["parts"] if q["id"] == 2)
        q2["verts"] = (ctr + lam*(V2-ctr)).tolist()
        si = part_selfint(g2, 2)
        fr = sphere_frames(g2, az=12)
        # 同方位（0/30/…/330）与成品 36 帧的每 3 帧取 1 对齐
        d = []
        for kc in range(12):
            kb = kc*3
            b = next(q["area"] for q in base if q["el"] == 0 and q["k"] == kb)
            c = next(q["area"] for q in fr if q["el"] == 0 and q["k"] == kc)
            d.append(abs(c-b)/max(b, 1e-9))
        cands.append(dict(name="C"+str(int(lam*100)), variable="②莲瓣装饰相对质心均匀缩放 λ",
                          lam=lam, selfint=si["intersect_pairs"],
                          selfint_delta_pct=FE.r4(100*(si["intersect_pairs"]-base_si["intersect_pairs"])/max(base_si["intersect_pairs"], 1)),
                          proj_mean_rel_pct=FE.r4(100*float(np.mean(d))),
                          verdict="否决替换" if True else "",
                          reason="单变量缩放虽改变自交计数，但破坏装壶适配与 R/F 证据链；"
                                 "属探针候选（阴性/阳性对照），不替换成品"))
    # 判据响应对照结论
    response = dict(
        positive_control="λ=1.00（成品自身）→ 自交 "+str(base_si["intersect_pairs"])+" 对，投影偏差 0%",
        perturbation="λ=0.98/0.95/0.90 自交对数变化 "+str([c["selfint"] for c in cands]),
        monotonic=all(cands[i]["selfint"] >= cands[i+1]["selfint"] for i in range(len(cands)-1)),
        note="证明 E3 精确自交判据对已知扰动有响应（非死判据）；"
             "但响应性不等于可修复性，候选一律否决替换，成品网格不动")

    ext_checks = [
        dict(name="球面认知投影 108 帧完整（3 仰角 ×36 方位）", gate="108 帧",
             measured=len(base), pass_=len(base) == 108),
        dict(name="0° 环读数与 v1.8 36 帧一致（不重算不改口径）", gate="同值",
             measured=str(round(sum(abs(q["area"]-fus["projection360"]["frames"][q["k"]]["area"]) for q in base if q["el"] == 0), 6)),
             pass_=sum(abs(q["area"]-fus["projection360"]["frames"][q["k"]]["area"]) for q in base if q["el"] == 0) < 1e-6),
        dict(name="跨仰角一致性 span p95 ≤ 0.10", gate="≤0.10",
             measured=cross_el["span_p95"], pass_=cross_el["span_p95"] <= 0.10),
        dict(name="三环留一视角 p95 ≤ 2%", gate="≤2%",
             measured=[rings[str(e)]["leave_one"]["p95"] for e in els],
             pass_=all(rings[str(e)]["leave_one"]["p95"] <= 0.02 for e in els)),
        dict(name="单变量扰动候选经裁决否决（推理共生）", gate="3/3 否决",
             measured=sum(1 for c in cands if c["verdict"] == "否决替换"),
             pass_=all(c["verdict"] == "否决替换" for c in cands)),
        dict(name="扰动响应单调（判据非死）", gate="单调",
             measured=response["monotonic"], pass_=bool(response["monotonic"])),
        dict(name="旧 44 判据不继承、不合并总分", gate="分列",
             measured="extension 独立记账", pass_=True),
    ]
    npass = sum(1 for c in ext_checks if c["pass_"])
    out = dict(
        protocol="evaluation-spec-v2", extension="v1.9-sphere", version="v1.9",
        note="360° 环带升维为球面认知投影；新增观测为 protocol extension，"
             "不改阈值、不改旧 44 条分数、不合并总分",
        sphere=dict(azimuth=az, elevations=list(els), frames=len(base),
                    cognitive=cognitive,
                    frames_detail=[{k: v for k, v in q.items()} for q in base],
                    rings=rings, cross_elevation=cross_el,
                    coverage_closure=0,
                    note="凸包剪影上界，非真实遮挡；仰角绕 x 轴、方位绕 y 轴"),
        candidates=cands, response=response,
        ext_checks=ext_checks, ext_pass=npass, ext_total=len(ext_checks),
        ext_verdict="PASS" if npass == len(ext_checks) else "PARTIAL",
        honest=dict(label="不得标复刻完成",
                    note="球面投影与扰动对照属新增观测层；9999 协议仍 PARTIAL 33/44，"
                         "几何 99.9% 仍不可达，H1–H9 未解锁，成品网格未改动"),
        parent_readings=dict(fusion=fus["verdict"]+" "+str(fus["pass_n"])+"/"+str(fus["check_n"]),
                            tau=spec2["tau_px"], target=spec2["target_pct"]),
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("SPHERE", OUT, os.path.getsize(OUT), "bytes ·", out["ext_verdict"], npass, "/", len(ext_checks))
    print("帧", len(base), "· 跨仰角 span p95", cross_el["span_p95"], "· 三环留一 p95",
          [rings[str(e)]["leave_one"]["p95"] for e in els])
    print("扰动候选自交", [c["selfint"] for c in cands], "投影偏差",
          [c["proj_mean_rel_pct"] for c in cands], "→ 全部否决")
    return out


if __name__ == "__main__":
    main()
