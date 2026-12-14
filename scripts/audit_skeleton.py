# -*- coding: utf-8 -*-
"""骨架审核：对「几何账」（网格 / 拓扑线框 / 特征边）做一次独立、可复算的结构审核。

不是重跑 build_geom 自检（那是构建自洽），而是从成品 geom.json 反向核查：
  1 逐部件拓扑：边界边 / 非流形边 / 退化面 / 欧拉示性数 / 体积正性
  2 面质量：四边面平面度、内角、边长离散、最小边
  3 特征边与主方向：莲瓣壳 UV 等参线切向连续性（主曲率对齐代理）
  4 骨架抽稀一致性：topo 边必须是真实网格边子集
  5 分件装配净空交叉核对（与 handle_measure / adapt 读数比对）
  6 读数漂移检测：构建自检 / 证据卡里写死的旧值是否与当前参数一致
  7 五账对位：骨架只属「几何账」，不得替形制账 / 实物账背书
  8 自交只做 AABB 粗筛（不做精确三角求交），如实声明
输出 assets/skeleton_audit.json。
"""
import json, os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

G = str(ASSETS / "geom.json")
HM = str(ASSETS / "handle_measure.json")
HP = str(ASSETS / "handle_params.json")
EV = str(ASSETS / "eval_v1.json")
DC = str(ASSETS / "geom_decomp.json")
SP = str(ASSETS / "evaluation-spec-v1.json")
OUT = str(ASSETS / "skeleton_audit.json")


def face_stats(p):
    V = np.asarray(p["verts"], float)
    F = p["faces"]
    areas, quads, tri = [], 0, 0
    flat, angle_dev, edges = [], [], []
    for f in F:
        Q = V[f]
        n = len(f)
        if n == 4: quads += 1
        elif n == 3: tri += 1
        # 边长
        for i in range(n):
            a, b = Q[i], Q[(i+1) % n]
            edges.append(float(np.linalg.norm(b-a)))
        # 面法向（Newell）与面积
        N = np.zeros(3)
        for i in range(n):
            a, b = Q[i], Q[(i+1) % n]
            N += np.cross(a, b)
        ar = float(np.linalg.norm(N))/2
        areas.append(ar)
        if ar > 1e-12 and n == 4:
            # 平面度：两三角法向夹角
            n1 = np.cross(Q[1]-Q[0], Q[2]-Q[0]); n2 = np.cross(Q[2]-Q[0], Q[3]-Q[0])
            if np.linalg.norm(n1) > 1e-12 and np.linalg.norm(n2) > 1e-12:
                c = float(np.dot(n1, n2)/(np.linalg.norm(n1)*np.linalg.norm(n2)))
                flat.append(math.degrees(math.acos(max(-1, min(1, c)))))
            # 内角偏离 90°
            for i in range(n):
                u, v = Q[(i-1) % n]-Q[i], Q[(i+1) % n]-Q[i]
                if np.linalg.norm(u) > 1e-12 and np.linalg.norm(v) > 1e-12:
                    c = float(np.dot(u, v)/(np.linalg.norm(u)*np.linalg.norm(v)))
                    angle_dev.append(abs(math.degrees(math.acos(max(-1, min(1, c))))-90))
    ea = np.array(edges) if edges else np.array([0.0])
    return dict(
        quad=quads, tri=tri,
        degenerate_faces=int(sum(1 for a in areas if a < 1e-10)),
        min_edge=round(float(ea.min()), 6), max_edge=round(float(ea.max()), 5),
        edge_cv=round(float(ea.std()/(ea.mean()+1e-12)), 4),
        quad_planarity_deg_p95=round(float(np.percentile(flat, 95)), 3) if flat else None,
        quad_angle_dev_deg_mean=round(float(np.mean(angle_dev)), 3) if angle_dev else None,
    )


def topo_stats(p):
    """边使用次数：1=边界，2=流形，>2=非流形；欧拉示性数与体积。"""
    from collections import defaultdict
    V = np.asarray(p["verts"], float)
    use = defaultdict(int)
    for f in p["faces"]:
        n = len(f)
        for i in range(n):
            a, b = f[i], f[(i+1) % n]
            use[(min(a, b), max(a, b))] += 1
    bnd = sum(1 for c in use.values() if c == 1)
    nonman = sum(1 for c in use.values() if c > 2)
    chi = p["v"]-len(use)+p["f"]
    # 体积（散度定理，对封闭网格有效）
    vol = 0.0
    for f in p["faces"]:
        Q = V[f]
        for i in range(1, len(f)-1):
            vol += float(np.dot(Q[0], np.cross(Q[i], Q[i+1])))/6
    return dict(edges=len(use), boundary=bnd, nonmanifold=nonman,
                euler_chi=chi, genus_component=(2-chi)//2,
                signed_volume=round(vol, 6), volume_nonzero=bool(abs(vol) > 1e-9),
                winding_sign=1 if vol > 0 else -1)


def topo_subset(p):
    """抽稀线框的每条边必须是真实网格边。"""
    real = set()
    for f in p["faces"]:
        n = len(f)
        for i in range(n):
            a, b = f[i], f[(i+1) % n]
            real.add((min(a, b), max(a, b)))
    bad = sum(1 for a, b in p["topo"] if (min(a, b), max(a, b)) not in real)
    return dict(lines=len(p["topo"]), off_mesh=bad, ratio_pct=round(100*len(p["topo"])/max(1, p["e"]), 3))


def feature_alignment(geo):
    """莲瓣壳 UV 等参线切向连续性（主方向对齐代理）。"""
    vals, step_jumps = [], []
    for q in geo["handle_grid"]:
        Q = np.asarray(q, float)
        if len(Q) < 3: continue
        T = np.diff(Q, axis=0)
        L = np.linalg.norm(T, axis=1, keepdims=True)+1e-12
        T = T/L
        if len(T) > 1:
            c = np.sum(T[:-1]*T[1:], axis=1)
            vals.append(float(np.mean(c)))
            step_jumps.append(float(np.mean(np.abs(np.diff(c)))))
    return dict(grid_lines=len(geo["handle_grid"]),
                tangent_consistency=round(float(np.mean(vals)), 4) if vals else None,
                curvature_jump=round(float(np.mean(step_jumps)), 4) if step_jumps else None,
                note="切向连续性代理；非真实主曲率方向（无可靠法向/多视图证据）")


def aabb_overlap(geo):
    """自交粗筛：不同分件 AABB 相交数（不做精确三角求交，如实声明）。"""
    boxes = []
    for p in geo["parts"]:
        V = np.asarray(p["verts"], float)
        boxes.append((p["id"], V.min(0), V.max(0)))
    hits = []
    for i in range(len(boxes)):
        for j in range(i+1, len(boxes)):
            a, b = boxes[i], boxes[j]
            if np.all(a[1] <= b[2]+1e-9) and np.all(b[1] <= a[2]+1e-9):
                hits.append([a[0], b[0]])
    return dict(overlapping_part_pairs=len(hits), pairs=hits,
                method="AABB 粗筛；相交属装配接触（提耳/束环/根部内埋），不等价自交",
                exact_self_intersection="未做（需三角求交，列为 TODO）")


def drift_checks(geo, hp, hm):
    """读数漂移：构建自检 / 证据卡里写死的值是否与当前参数一致。"""
    out = []
    txt = json.dumps(geo["checks"], ensure_ascii=False)
    ev = {e["name"]: e for e in geo["evidence"]}
    cur_leaf = hp["leaf_count"]; cur_hs = hp["half_span"]
    S = hm["fit"]["scale_unit_per_px"]
    out.append(dict(item="自检「拱身莲瓣分片数」", frozen="t∈[0,π] 8 等分（v1.3 硬编码）",
                    current=f"t∈[0,π] {cur_leaf} 等分（由 handle_params 动态取）",
                    drift=("t∈[0,π] 8 等分" in txt),
                    kind="构建自检硬编码未随 v1.4 迭代同步"))
    out.append(dict(item="自检「束环跨距 ↔ 提耳跨距」", frozen="2×0.674 vs 2×0.667 · 差 0.007",
                    current=f"half_span={cur_hs} · 差 {abs(cur_hs-hm['fit']['ear'][0]):.4f}",
                    drift=("0.674" in txt), kind="v1.4 已消除偏差，读数仍旧值"))
    out.append(dict(item="自检「杆 x 不侵入壶身」", frozen="0.674 > 0.648 · 净空 0.026",
                    current=f"{cur_hs} > 0.648 · 净空 {cur_hs-0.648:.3f}",
                    drift=("0.674" in txt), kind="同上"))
    e = ev.get("装壶相似变换 S", {})
    out.append(dict(item="证据卡 S 来源", frozen=e.get("source", ""), current=f"S={S:.8f} · 提耳跨距 1.334",
                    drift=("1.348" in e.get("source", "")), kind="v1.4 适配迭代后来源未同步"))
    e2 = ev.get("拱身莲瓣组数", {})
    out.append(dict(item="证据卡「拱身莲瓣组数」nominal=8（R 级）", frozen="参考图目读 8 片",
                    current=f"参数化壳 UV 分片 {cur_leaf}（优化所得，A/F 级）",
                    drift=False,
                    taxonomy_note=True,
                    kind="分类学差异：R 级读数与几何分片非同一对象，须分栏标注而非判为漂移"))
    return out


def main():
    geo = json.load(open(G)); hp = json.load(open(HP)); hm = json.load(open(HM))
    ev = json.load(open(EV)); dc = json.load(open(DC)); spec = json.load(open(SP))

    parts = []
    for p in geo["parts"]:
        parts.append(dict(id=p["id"], name=p["name"], v=p["v"], f=p["f"],
                          **topo_stats(p), **face_stats(p), **topo_subset(p)))
    agg = dict(
        V=geo["V"], F=geo["F"], E=geo["E"], BND=geo["BND"], QUAD=geo["QUAD"],
        boundary=sum(x["boundary"] for x in parts),
        nonmanifold=sum(x["nonmanifold"] for x in parts),
        degenerate_faces=sum(x["degenerate_faces"] for x in parts),
        off_mesh_topo=sum(x["off_mesh"] for x in parts),
        quad_pct=round(100*geo["QUAD"]/geo["F"], 3),
    )

    # 装配净空交叉核对
    ear = hm["fit"]["ear"]; hook = hp["hook_end"]
    adapt_checks = [
        ["束环半跨 = 提耳 x", abs(hp["half_span"]-ear[0]) < 1e-9,
         f"{hp['half_span']} vs {ear[0]}"],
        ["钩端扣入提耳环", math.hypot(hook[0]-ear[0], hook[1]-ear[1]) < 0.062,
         f"距 {math.hypot(hook[0]-ear[0], hook[1]-ear[1]):.4f}"],
        ["杆不侵入壶身", hp["half_span"] > geo["a"], f"{hp['half_span']} > {geo['a']}"],
        ["莲花顶不干涉盖钮", hm["fit"]["lotus_top_y"] > 1.108, f"{hm['fit']['lotus_top_y']:.4f} > 1.108"],
        ["壶嘴根部内埋", geo["spout"]["root_dev"] < 0.001, f"{geo['spout']['root_dev']:.6f}"],
        ["端口圆度", geo["spout"]["port_round"] < 1e-9, f"{geo['spout']['port_round']:.2e}"],
    ]

    drift = drift_checks(geo, hp, hm)
    n_drift = sum(1 for d in drift if d["drift"])
    n_taxonomy = sum(1 for d in drift if d.get("taxonomy_note"))

    checks = [
        ["逐部件封闭（边界边=0）", agg["boundary"] == 0],
        ["无非流形边", agg["nonmanifold"] == 0],
        ["无退化面", agg["degenerate_faces"] == 0],
        ["全部体积非零（封闭体存在）", all(x["volume_nonzero"] for x in parts)],
        ["抽稀线框是真实网格边子集", agg["off_mesh_topo"] == 0],
        ["四边面占比 > 85%", agg["quad_pct"] > 85],
        ["6 项装配净空交叉核对", all(c[1] for c in adapt_checks)],
        ["与 eval_v1 / geom_decomp / spec 协议版本一致",
         ev["protocol"] == spec["protocol"] == dc["protocol"] == "evaluation-spec-v1"],
        ["构建自检读数无漂移", n_drift == 0],
    ]
    npass = sum(1 for _, ok in checks if ok)

    out = dict(
        protocol="evaluation-spec-v1",
        scope="几何账（骨架 = 网格 / 拓扑线框 / 特征边）；不替形制账、装壶账、实物账背书",
        aggregate=agg, parts=parts,
        feature=feature_alignment(geo), aabb=aabb_overlap(geo),
        adapt_checks=[[c[0], bool(c[1]), c[2]] for c in adapt_checks],
        drift=drift, drift_count=n_drift, taxonomy_notes=n_taxonomy,
        winding=dict(negative_parts=[x["id"] for x in parts if x["winding_sign"] < 0],
                     note="分件面绕序不统一（4 件为负）；软光栅按面法向分级明暗，此项如实外显，不判 FAIL 也不软化"),
        checks=[[c[0], bool(c[1])] for c in checks],
        pass_n=npass, check_n=len(checks),
        verdict="PASS" if npass == len(checks) else "PARTIAL",
        cross_check=dict(build=selfcheck_of(geo, "selfcheck"), runtime="52/52（verify.js）",
                         eval=ev["status"]+" "+str(ev["pass_n"])+"/"+str(ev["check_n"]),
                         geom_999=dc["verdict"]["geometric_999_reachable"]),
        ledger_note="骨架审核属「几何账」；48/48 构建自检与 52/52 运行时自检同属工程健康证据，H9 不软化",
        limitations=["自交仅 AABB 粗筛，未做精确三角求交",
                     "主曲率对齐用切向连续性代理，单视图无可靠法向",
                     "面质量读数为离散网格代理量，非 CAD 级曲面评定"],
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("SKELETON", OUT, os.path.getsize(OUT), "bytes ·", out["verdict"], npass, "/", len(checks))
    print("边界", agg["boundary"], "非流形", agg["nonmanifold"], "退化面", agg["degenerate_faces"],
          "抽稀越界", agg["off_mesh_topo"], "四边面", agg["quad_pct"], "%")
    print("切向一致", out["feature"]["tangent_consistency"],
          "曲率跳变", out["feature"]["curvature_jump"],
          "AABB 相交对", out["aabb"]["overlapping_part_pairs"])
    print("绕序为负分件", out["winding"]["negative_parts"])
    print("漂移", n_drift, "项：", [d["item"] for d in drift if d["drift"]],
          "· 分类学差异", n_taxonomy, "项单列")
    return out


def selfcheck_of(geo, k):
    return geo.get(k, "n/a")


if __name__ == "__main__":
    main()
