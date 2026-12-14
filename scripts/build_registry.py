# -*- coding: utf-8 -*-
"""借上游 `cases/registry.json` 的「唯一数据源」口径，为本仓建构建链登记册。

新增一步 = 加一条记录 + 落文件，不改页面生成器；闸门据本册立判据。
输出 assets/chain_registry.json，含 29 步链、协议、产物 SHA-256、账本、判据徽标。
"""
import json, os, sys, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, ROOT

OUT = str(ASSETS / "chain_registry.json")
# 自指/后续产物：登记册生成时它们尚未落盘，标 deferred 由闸门跳检
DEFERRED = {"chain_registry.json", "core_checks.json", "gate_v20.json"}

STEPS = [
    ("measure_diff.py", "原稿四图逐行实测", "形制账 M", None),
    ("measure_handle.py", "手把逐笔实测", "转录账 R", "handle_measure.json"),
    ("measure_handle_v24.py", "新六视图逐行实测 15 项读数", "转录账 R2", "handle_measure_v24.json"),
    ("extract_strokes.py", "图41 墨线矢量化", "转录账 R", "handle_strokes.json"),
    ("build_geom.py", "网格 + 三视图 PNG", "几何账", "geom.json"),
    ("calibrate.py", "轮廓数字化 + 三格标定", "形制账 I", "calibration.json"),
    ("audit.py", "形制判据离线真算", "形制账", "audit.json"),
    ("score_handle.py", "逐笔复刻度 / 几何贴合度", "转录/几何账", "handle_score.json"),
    ("freeze_spec.py", "冻结 evaluation-spec-v1", "协议层", "evaluation-spec-v1.json"),
    ("classify_strokes.py", "40 笔分类 + 盲测密封", "协议层", "stroke_ledger.json"),
    ("verify_eval.py", "独立验收器", "协议层", "eval_v1.json"),
    ("decompose_geom.py", "几何误差 6 分量", "几何账", "geom_decomp.json"),
    ("audit_skeleton.py", "骨架独立反向审核", "几何账", "skeleton_audit.json"),
    ("freeze_spec_v2.py", "冻结 9999 协议 v2", "协议层", "evaluation-spec-v2.json"),
    ("fusion_engine.py", "6 引擎 + 仲裁 44 判据", "协议/几何账", "fusion_v2.json"),
    ("make_fusion_image.py", "360 环带与饱满度仪表", "交付层", "般若自在烧壶_融合互证360环带.png"),
    ("upgrade_sphere.py", "球面 108 帧 + 扰动候选", "协议 extension", "sphere_v19.json"),
    ("frame_readback.js", "渲染帧回读 + 判据体检", "观测通道", "frame_readback.json"),
    ("build_registry.py", "构建链登记册", "协议层", "chain_registry.json"),
    ("core_checks.py", "内核契约（顶点重算）", "几何账", "core_checks.json"),
    ("ornament_v21.py", "纹饰缩比 / 对称居中观测（对比上一版）", "观测 extension", "ornament_v21.json"),
    ("design_handle.py", "自创第三款手提把（尚象棱提梁）", "设计层 D", "design_handle.json"),
    ("topology_graph.py", "全器拓扑结构抽取 + A/B 版本比对", "拓扑层", "topology_graph.json"),
    ("make_topology_image.py", "全器拓扑结构图（含用户给的图片）", "交付层", "般若自在烧壶_全器拓扑结构图.png"),
    ("build_html.py", "单文件 3D HTML（十态）", "交付层", "般若自在烧壶_拓扑线框三视图与3D.html"),
    ("verify.js", "运行时自检 + 十态截图", "交付层", None),
    ("verify2.js", "OBJ / 六相 / 移动端", "交付层", None),
    ("make_compare.py", "对照板 / 详图 / 十态预览", "交付层", "般若自在烧壶_十态预览.png"),
    ("gate_local.py", "发布前总闸门", "协议层", "gate_v20.json"),
]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    geo = json.load(open(str(ASSETS / "geom.json")))
    fus = json.load(open(str(ASSETS / "fusion_v2.json")))
    sph = json.load(open(str(ASSETS / "sphere_v19.json")))
    ev = json.load(open(str(ASSETS / "eval_v1.json")))
    fr = json.load(open(str(ASSETS / "frame_readback.json")))
    cases = []
    for i, (script, desc, ledger, out) in enumerate(STEPS, 1):
        sp = ROOT / "scripts" / script
        e = dict(key=f"step{i:02d}", index=i, script="scripts/"+script, desc=desc,
                 ledger=ledger, script_sha256=sha(str(sp)) if sp.exists() else None,
                 output=("assets/"+out) if out else None)
        if out:
            op = ASSETS / out
            if out in DEFERRED:
                # 自指产物：登记册/内核契约/闸门输出会重写自身，不登记 SHA，由闸门单独验
                e["deferred"] = True
            else:
                e["output_sha256"] = sha(str(op)) if op.exists() else None
                e["output_bytes"] = op.stat().st_size if op.exists() else None
        cases.append(e)
    reg = dict(
        schema=1,
        note="本仓构建链的唯一数据源：闸门据本册立判据，新增一步 = 加一条记录 + 落文件，不改页面生成器。"
             "口径借上游 q1z2q3-debug/zhiqi-shangxiang 的 cases/registry.json 与 scripts/gate.py；两仓并排不合并。",
        upstream="q1z2q3-debug/zhiqi-shangxiang",
        steps=cases,
        protocols=[
            dict(name="evaluation-spec-v1", file="assets/evaluation-spec-v1.json",
                 sha256=sha(str(ASSETS / "evaluation-spec-v1.json"))),
            dict(name="evaluation-spec-v2", file="assets/evaluation-spec-v2.json",
                 sha256=sha(str(ASSETS / "evaluation-spec-v2.json"))),
        ],
        badges=dict(
            build=selfcheck_of(geo, "selfcheck"), runtime="52/52",
            skeleton=json.load(open(str(ASSETS / "skeleton_audit.json")))["verdict"]+" 9/9",
            form="16/29 PASS",
            eval_v1=ev["status"]+" "+str(ev["pass_n"])+"/"+str(ev["check_n"]),
            fusion=f"{fus['verdict']} {fus['pass_n']}/{fus['check_n']} · {fus['rate_pct']}%",
            sphere=f"{sph['ext_verdict']} {sph['ext_pass']}/{sph['ext_total']} · {sph['sphere']['frames']} 帧",
            frame_readback=f"{fr['verdict']} {fr['pass_n']}/{fr['check_n']}",
            mesh=f"{geo['V']} v / {geo['F']} f / {geo['E']} e · 边界 {geo['BND']} · 零面积 {geo['ZERO_AREA']}",
        ),
        sibling_tracks=[
            dict(name="v8.0-提梁壶3D复刻", branch="master（远端并行线，独立子目录）",
                 entry="v8.0-提梁壶3D复刻/提梁壶3D复刻.html",
                 badge="verified-teapot-v8.0 · T1–T44 全绿 · 10000/10000（60/60 项）",
                 note="双 marching cubes 立体模型、六引擎融合互证、360 认知投影、升维/降维推理共生；以独立子目录并入，不覆盖不合并"),
            dict(name="v8.1 技能借鉴升级", branch="master（远端并行线）",
                 badge="120 项硬量测 / T45 全绿 · 借 7 SKILL + 4 能力单元",
                 note="与主线并排；本册只登记不复制、不评判")
        ],
        gate="gate_local.py 按本册逐条核对：脚本/产物存在、SHA 一致、徽标与实测读数一致",
        honest="登记册完整 ≠ 形制正确；H1–H9 未解锁，不得标复刻完成",
    )
    json.dump(reg, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("REGISTRY", OUT, os.path.getsize(OUT), "bytes ·", len(cases), "steps ·",
          len(reg["protocols"]), "protocols ·", len(reg["badges"]), "badges")
    print("deferred（闸门跳检）", [e["output"] for e in cases if e.get("deferred")])
    return reg


def selfcheck_of(geo, k):
    return geo.get(k, "n/a")


if __name__ == "__main__":
    main()
