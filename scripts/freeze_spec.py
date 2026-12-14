# -*- coding: utf-8 -*-
"""P0：冻结 evaluation-spec-v1（机器可读，第三方可复算）。

写死：输入 SHA-256、ROI、形制区、阈值、τ、双向公式、装壶正反变换、
距离度量、舍入、采样密度、依赖版本、归约顺序、图层 ID、防作弊锁。
任何改动 => 协议版本 +1，旧分数不得继承。
"""
import json, os, sys, hashlib, platform
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

OUT = str(ASSETS / "evaluation-spec-v1.json")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    import numpy, scipy, cv2, PIL
    files = {
        "reference_image": str(REF_IMG / "CMP_20261214004529243_57f54007.png"),
        "wire_reference": str(REF_IMG / "CMP_20261214004528841_b5f84d83.png"),
        "geom": str(ASSETS / "geom.json"),
        "handle_strokes": str(ASSETS / "handle_strokes.json"),
        "handle_measure": str(ASSETS / "handle_measure.json"),
        "handle_params": str(ASSETS / "handle_params.json"),
    }
    hashes = {k: sha(v) for k, v in files.items() if os.path.exists(v)}
    spec = dict(
        protocol="evaluation-spec-v1",
        status="FROZEN",
        note="冻结协议：口径不可随结果漂移；任何改动产生版本 +1，旧分数不得继承",
        inputs=dict(paths={k: os.path.relpath(v, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                           for k, v in files.items()}, sha256=hashes),
        reference=dict(
            crop_box=[40, 100, 1060, 1240],
            ink_threshold_lum=150,
            ink_formula="0.299R + 0.587G + 0.114B < 150",
            region_form=dict(y_max=702, note="形制区 y<=702；含莲花/莲瓣/拱/束环"),
            region_adapt=dict(y_min=703, note="适配区；装壶裁切，单列适配达标，不计形制复刻度"),
        ),
        stroke_layer=dict(
            id="TRACE_V1", source="extract_strokes.py / cv2.findContours(RETR_LIST, CHAIN_APPROX_SIMPLE)",
            threshold=150, morph_close_kernel=[2, 2], min_len_px=7.0,
            count=40, total_len_px=20014.0, grade="R",
            note="墨线矢量转录，不进网格；与网格层独立输入、独立脚本、独立产物 ID",
        ),
        mesh_layer=dict(
            id="MESH_V1", source="build_geom.py / shell_grid + lathe + tube",
            grade="F/I/A", note="参数化壳 UV 网格；不得与描线层加权合并",
        ),
        transform=dict(
            name="装壶相似变换（F 级）",
            S=0.00164854, cx_px=549.85, yref=682.0, y0=0.811,
            px_to_model="X=(px-cx_px)*S ; Y=0.811+(682-py)*S",
            model_to_px="px=cx_px+X/S ; py=682-(Y-0.811)/S",
            note="只允许用于可追溯投影，不得参与真值构造",
        ),
        metric=dict(
            primary="逐笔复刻度（描线层）",
            tau_px=3.00, tau_curve=[1.0, 2.0, 3.0],
            distance="L2 / scipy.spatial.cKDTree.query(k=1, workers=-1)",
            densify_step_px=1.0,
            formula="P = 100 * mean( F_tau(R->D), F_tau(D->R) )",
            F_tau="sum( [min_dist(p,B) <= tau] ) / |A|",
            direction_rule="报双向并取 min 作 PASS 依据；禁止只报单向",
            H95="max(q95 d(R,D), q95 d(D,R))",
            H95_max_px=2.0,
            target_pct=99.9,
            rounding="round(x, 3) for percentages; round(x, 2) for px",
            reduction="numpy.mean on float64 array, single-threaded cKDTree query order fixed",
            float_precision="float64",
        ),
        stroke_events=dict(
            arc_samples_per_stroke=2000,
            gap="连续未命中弧长 > 0.2% 记一次断笔",
            crossing="一维投影顺序逆转记一次穿越",
            endpoint_swap="两端最近点交换记一次起讫错配",
            pass_requires="gap_count=crossing_count=endpoint_swap_count=0",
        ),
        controls=dict(
            positive="同一输入自比 => 100%",
            negative="任一笔平移 2 px => 必须 FAIL",
            permutation="打乱笔迹对应 => 分数显著下降",
            bit_identical="同一输入连续 3 次产物字节与所有指标位级一致",
            not_comparable_rule="指标上升但协议同时变化 => NOT_COMPARABLE",
        ),
        ledgers=["转录账(描线)", "几何账(网格/轮廓/法向/曲率/拓扑)", "装壶账(接口适配)",
                 "形制账(M/I/A/R/F 证据与 H1–H9)", "实物账(扫描/测量，当前空缺)"],
        locks=[
            "τ 预注册 3.00 px；τ=1/2/3 曲线只作诊断，不得事后选点",
            "禁止 weighted_total 字段；分层状态独立展示",
            "装壶变换不得参与真值构造；评价几何须在模型单位做三维/多视图采样",
            "盲测集 seal_hash 不得出现在调参日志；只用一次",
            "参数清单哈希封存；任何改动协议版本 +1",
        ],
        environment=dict(
            python=platform.python_version(), numpy=numpy.__version__, scipy=scipy.__version__,
            opencv=cv2.__version__, pillow=PIL.__version__,
            platform=platform.platform(),
        ),
        gate=dict(
            label="不得标复刻完成",
            rule="任一形制账 FAIL 或实物账空缺，则整体不得标「复刻完成」",
            levels=["L0 参考图转录", "L1 视觉候选", "L2 多视图相容", "L3 实物几何验证", "L4 实物工艺验证"],
            current_max_supported="L1（部分主张）",
        ),
    )
    json.dump(spec, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("SPEC", OUT, os.path.getsize(OUT), "bytes")
    print("inputs", len(hashes), "sha256 · τ", spec["metric"]["tau_px"],
          "target", spec["metric"]["target_pct"], "% · ledgers", len(spec["ledgers"]))
    return spec


if __name__ == "__main__":
    main()
