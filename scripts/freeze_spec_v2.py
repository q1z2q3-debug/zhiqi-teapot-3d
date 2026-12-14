# -*- coding: utf-8 -*-
"""P0：先冻结 evaluation-spec-v2（9999 融合互证协议），再允许任何打分。

纪律：口径不可随结果漂移；v1 的旧分数不得继承；τ 仍为 3.00（不放大）；
盲测集 v1 已用一次，v2 用「留一视角」作独立盲测，不复用 v1 笔迹集。
"""
import json, os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

OUT = str(ASSETS / "evaluation-spec-v2.json")
V1 = str(ASSETS / "evaluation-spec-v1.json")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    v1 = json.load(open(V1))
    files = dict(
        geom=str(ASSETS / "geom.json"), handle_strokes=str(ASSETS / "handle_strokes.json"),
        handle_params=str(ASSETS / "handle_params.json"),
        handle_measure=str(ASSETS / "handle_measure.json"),
        calibration=str(ASSETS / "calibration.json"), audit=str(ASSETS / "audit.json"),
        eval_v1=str(ASSETS / "eval_v1.json"),
        geom_decomp=str(ASSETS / "geom_decomp.json"),
        skeleton_audit=str(ASSETS / "skeleton_audit.json"),
        stroke_ledger=str(ASSETS / "stroke_ledger.json"),
        spec_v1=V1,
    )
    hashes = {k: sha(v) for k, v in files.items()}
    spec = dict(
        protocol="evaluation-spec-v2", status="FROZEN",
        parent="evaluation-spec-v1", parent_sha256=sha(V1),
        note="9999 = 四个九 99.99% 融合互证协议通过率（每万受检原子特征 ≤1 违例）；"
             "不是几何复刻度，不得与 99/999 分数合并或继承",
        inputs=dict(sha256=hashes),
        engines=dict(
            count=6, arbiter=1, total=7,
            labels=["E1 1D 弧长/剖面", "E2 2D 三视/描线", "E3 3D 立体/骨架",
                    "E4 4D 版本/证据/材质族", "E5 360° 认知投影", "E6 检验↔创造共生",
                    "E7 融合互证仲裁总线"],
            note="6 引擎 + 1 仲裁器；不引入 trimesh / torch / Kaolin 等重型依赖，"
                 "沿用 numpy/scipy/cv2，保住零外链与单文件红线",
        ),
        borrowed_methods=[
            "trimesh / meshbench：watertight、winding consistency、normal consistency、feature edge、curvature 口径",
            "geomcheck：self-intersection、hidden surface、thin wall 的确定性探针思路",
            "Kaolin / SoftRas：多视图剪影与可微渲染的「独立观测通道」思想（本版不部署训练栈）",
            "Metro / Chamfer / Hausdorff / F-score / Normal Consistency：表面误差分列度量",
            "上游制器尚象：接缝比、单变量原则、几何交给程序写意交给模型",
        ],
        created_tools=["E1–E6 六引擎（纯 numpy/scipy 离线实现）", "E7 互证矩阵与冲突裁决器",
                       "360 认知投影环带与留一视角盲测", "饱满度指标族（凸包比 / AABB 填充 / 球形度 / 投影面积稳定性）",
                       "同部件非邻接三角对精确求交（替代 AABB 粗筛）", "升维候选生成 + 回检否决链"],
        tau_px=3.00, target_pct=99.99,
        projection=dict(n_azimuth=36, step_deg=10.0, elevation_deg=0.0,
                        blind="留一视角（逐帧用其余 35 帧插值预测，v1 笔迹盲测集不复用）",
                        note="0° 与 360° 为同一帧，覆盖闭合差必须为 0"),
        thresholds=dict(
            mother_line_resid=1e-5, seam_band=[0.68, 1.21], arc_resample_rel=0.005,
            view_area_pred_rel=0.02, view_iou_p05=0.80, coverage_closure_px=0.0,
            self_intersect_max=0, volume_positive_min=1e-9,
            quad_pct_min=85.0, evidence_grade_set="MIARF",
            protocol_chain=["evaluation-spec-v1", "evaluation-spec-v2"],
        ),
        locks=[
            "τ 不放大，仍 3.00 px；τ 曲线只作诊断",
            "v1 分数不继承；v1 笔迹盲测集只用一次，v2 用留一视角",
            "禁止 weighted_total；五账分列不变",
            "装壶变换不参与真值构造；评价几何在模型单位做",
            "升维候选不得因分数高就替换成品；须经 360 回检裁决",
            "任何阈值改动 => 协议版本 +1，旧结果 NOT_COMPARABLE",
        ],
        ledgers=v1["ledgers"],
        gate=dict(label="不得标复刻完成", rule=v1["gate"]["rule"],
                  current_max_supported=v1["gate"]["current_max_supported"],
                  note="四个九只评价融合互证协议，不解锁 H1–H9、不解锁实物账"),
        rounding="round(x,4) for percentages; round(x,6) for geometry",
        float_precision="float64",
    )
    json.dump(spec, open(OUT, "w"), ensure_ascii=False, indent=1)
    print("SPEC2", OUT, os.path.getsize(OUT), "bytes ·", spec["engines"]["total"], "engines ·",
          spec["projection"]["n_azimuth"], "views · target", spec["target_pct"], "%")
    print("inputs", len(hashes), "sha256 · parent", spec["parent_sha256"][:16])
    return spec


if __name__ == "__main__":
    main()
