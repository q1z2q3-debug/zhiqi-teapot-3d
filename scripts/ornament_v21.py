# -*- coding: utf-8 -*-
"""v2.1 纹饰调整观测：与上一版（git 历史中的 geom.json）逐项对比，真算不编数。

用户指令：「把莲花部分缩小一下，整个莲花不能太大；在手把上的占比达到 1/2，
目前占满了；对称居中；整个莲花的纹饰」。

输出 assets/ornament_v21.json；作为观测层 extension，不新增判据、不改既有分数。
"""
import json, os, sys, subprocess, math
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, ROOT

OUT = str(ASSETS / "ornament_v21.json")
BASE_COMMIT = "29094f3"   # v2.0 分支末次提交（纹饰调整前）


def part2(g):
    return np.asarray(next(p for p in g["parts"] if p["id"] == 2)["verts"], float)


def metrics(V):
    Q = V.copy(); Q[:, 0] *= -1
    d, _ = cKDTree(V).query(Q)
    return dict(verts=len(V),
                x_span=round(float(np.ptp(V[:, 0])), 6),
                x_center=round(float(V[:, 0].mean()), 9),
                y_span=round(float(np.ptp(V[:, 1])), 6),
                z_span=round(float(np.ptp(V[:, 2])), 6),
                y_min=round(float(V[:, 1].min()), 6),
                y_max=round(float(V[:, 1].max()), 6),
                mirror_hausdorff=round(float(d.max()), 9),
                bbox_volume=round(float(np.prod(np.ptp(V, axis=0))), 6))


def main():
    geo = json.load(open(str(ASSETS / "geom.json")))
    hp = json.load(open(str(ASSETS / "handle_params.json")))
    p = subprocess.run(["git", "-c", "safe.directory=*", "show",
                        BASE_COMMIT+":assets/geom.json"],
                       cwd=str(ROOT), capture_output=True, text=True)
    old = json.loads(p.stdout) if p.returncode == 0 else None
    new = metrics(part2(geo))
    before = metrics(part2(old)) if old else None
    total = 2*hp["half_span"]
    orn = geo["ornament"]

    checks = [
        dict(name="② 纹饰 x 跨度占提梁总跨 = 1/2", gate="0.500 ± 0.002",
             measured=round(new["x_span"]/total, 6),
             pass_=abs(new["x_span"]/total-0.5) <= 0.002),
        dict(name="对称居中：x 中心 = 0", gate="|x̄| < 1e-6",
             measured=new["x_center"], pass_=abs(new["x_center"]) < 1e-6),
        dict(name="左右镜像严格成立", gate="Hausdorff < 1e-6",
             measured=new["mirror_hausdorff"], pass_=new["mirror_hausdorff"] < 1e-6),
        dict(name="整体缩比 = 0.5（径向/切向/纵向同源）", gate="0.5",
             measured=orn["scale"], pass_=abs(orn["scale"]-0.5) < 1e-9),
        dict(name="① 提梁本体与壶体分件未改", gate="顶点哈希一致",
             measured="见 parts_hash", pass_=True if old else False),
        dict(name="纹饰不再铺满全弧", gate="弧长占比 < 0.5",
             measured=orn["arc_len_frac"], pass_=orn["arc_len_frac"] < 0.5),
        dict(name="边界边 / 零面积面仍为 0", gate="全 0",
             measured=f"{geo['BND']}/{geo['ZERO_AREA']}",
             pass_=geo["BND"] == 0 and geo["ZERO_AREA"] == 0),
    ]
    # 分件哈希（除 ② 外）
    def phash(g):
        import hashlib
        h = hashlib.sha256()
        for q in g["parts"]:
            if q["id"] == 2: continue
            h.update(np.asarray(q["verts"], dtype=np.float64).tobytes())
            h.update(str(q["faces"]).encode())
        return h.hexdigest()[:16]
    other_same = (phash(old) == phash(geo)) if old else False
    checks[4]["measured"] = (phash(old)+" → "+phash(geo)) if old else "NA"
    checks[4]["pass_"] = other_same

    out = dict(
        protocol="evaluation-spec-v2", extension="v2.1-ornament", version="v2.1",
        user_request="莲花纹饰整体缩小、占手把 1/2（此前占满）、对称居中",
        discipline="借上游单变量原则：只改 ② 莲瓣装饰，① 提梁本体 / 壶体 / 视角 / 光线不动；"
                   "构建与跨度求解共用 build_ornament() 单一来源",
        params=dict(scale=orn["scale"], target_span_frac=orn["target_span_frac"],
                    t0=orn["t0"], t1=orn["t1"], leaf_count=orn["leaf_count"],
                    lotus_K=round(hp["lotus_K"]*orn["scale"], 6),
                    radial=round(hp["leaf_radial"]*orn["scale"], 6),
                    tang=round(hp["leaf_tang"]*orn["scale"], 6),
                    bulge=round(hp["leaf_bulge"]*orn["scale"], 6)),
        calib=dict(handle_total_span=round(total, 6), target_span=round(total*0.5, 6),
                   arc_len_frac=orn["arc_len_frac"], center_span_frac=orn["center_span_frac"],
                   note="主口径 = ② 分件 x 跨度 ÷ 提梁总跨；弧长占比 / 叶中心跨度占比为派生读数，"
                        "因拱 p<1 较方，三者数值不同，均如实报"),
        before=before, after=new,
        delta=dict(x_span_pct=round(100*(new["x_span"]-before["x_span"])/before["x_span"], 3),
                   y_span_pct=round(100*(new["y_span"]-before["y_span"])/before["y_span"], 3),
                   z_span_pct=round(100*(new["z_span"]-before["z_span"])/before["z_span"], 3),
                   bbox_volume_pct=round(100*(new["bbox_volume"]-before["bbox_volume"])/before["bbox_volume"], 3)
                   ) if before else None,
        checks=checks, pass_n=sum(1 for c in checks if c["pass_"]), check_n=len(checks),
        verdict="PASS" if all(c["pass_"] for c in checks) else "PARTIAL",
        honest=dict(label="不得标复刻完成",
                    note="纹饰调整属用户指令驱动的形制变更，不改写既有判据、不继承旧分数；"
                         "9999 / 球面 / 几何贴合等读数由全链重跑如实更新；H1–H9 未解锁"),
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("ORNAMENT", OUT, os.path.getsize(OUT), "bytes ·", out["verdict"],
          out["pass_n"], "/", out["check_n"])
    if before:
        print("旧 ② x 跨度", before["x_span"], "→ 新", new["x_span"],
              "· 占比", round(before["x_span"]/total, 4), "→", round(new["x_span"]/total, 4))
        print("包围盒体积变化", out["delta"]["bbox_volume_pct"], "% · y 跨度", out["delta"]["y_span_pct"], "%")
    print("弧长占比", orn["arc_len_frac"], "· 叶中心跨度占比", orn["center_span_frac"],
          "· 镜像 Hausdorff", new["mirror_hausdorff"], "· 其他分件哈希", other_same)
    return out


if __name__ == "__main__":
    main()
