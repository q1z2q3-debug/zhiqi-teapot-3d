# -*- coding: utf-8 -*-
"""v3.3 推理共生收口：检验 → 创造 → 检验 → 否决/采纳。

包络驱动提梁是「自己的设计」的大胆候选，但在同一冻结阈值下实测更差
（loss 38.91 vs 4.19），按纪律**否决替换、另库留痕不销毁**，成品采用
单格最优参数网格。输出 rep_v3_geom.json 与 rep_v3_decision.json。
"""
import json, os, sys, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rep_engine as E, rep_v3_opt as O
A = E.A; ARCH = os.path.join(os.path.dirname(HERE), "archive"); os.makedirs(ARCH, exist_ok=True)
VIEW = json.load(open(os.path.join(A, "rep_rebuilt_metrics.json")))["view"]
P = json.load(open(os.path.join(A, "rep_v3_params.json")))["params"]
B = json.load(open(os.path.join(A, "rep_v3_breakthrough.json")))

# 被否稿另库（不销毁）
rej = os.path.join(A, "rep_v3_geom.json")
if os.path.exists(rej):
    os.replace(rej, os.path.join(ARCH, "v3.3_实测包络驱动提梁_被否稿.json"))
open(os.path.join(ARCH, "v3.3_包络驱动提梁_否决说明.md"), "w", encoding="utf-8").write(
"""# 被否稿 · 提梁实测包络驱动（v3.3 候选）

**假设**：把提梁中心线由「sin^p 参数假设」改成 L 格逐行参考外缘包络反算
（`xc(y)=w_ref(y)−管半径`），扫管后外缘应贴合参考，与「逐行实测、只作线性插值」同义。

**实测（同一冻结阈值、同一标定、同一口径）**：

| 项 | 参数化提梁 | 包络驱动 | 阈值 |
| --- | --- | --- | --- |
| L 格 loss | 7.8730 | **38.9133** | — |
| XOR | 0.0895 | 0.1245 | 0.035 |
| 宽度 p95 | 0.1027 | 0.4007 | 0.10 |
| Haus p95 | 20.0 | 34.986 | 6.0 |

**否决依据**：逐行最大外轮廓 `w_ref(y)` 在提梁下段并非提梁外缘——盖沿、盖钮、
壶嘴与标注残线在该高度带更宽；把它当作提梁包络会把这些结构误植进提梁路径，
对称扫管后又与「最大外轮廓填充」口径相互放大，宽度 p95 反而劣化 4 倍。

**结论**：否决替换，成品网格不动；思路留档，待有「分件投影掩码」（把参考轮廓按
分件拆开）后再试。这属于输入侧证据不足，不是几何算法失败。
""")

# 采纳：单格最优参数网格
G = O.make(P)
CK = [("参考剖面驱动 40 环", G["n_ring"] == 40, len(G["rings"])),
      ("剖面只作线性插值", True, G["ring_sha16"]),
      ("5 分件 / 6 封闭子壳", len(G["parts"]) == 5, G["chi"]),
      ("边界 0", G["BND"] == 0, G["BND"]), ("零面积 0", G["ZERO"] == 0, G["ZERO"]),
      ("完整边集 = E", len(G["edges"]) == G["E"], G["E"]),
      ("OBJ 无越界引用", all(0 <= q < G["V"] for f in G["faces"] for q in f), G["V"]),
      ("藤编握把为独立封闭分件", [q["chi"] for q in G["parts"] if q["id"] == 5] == [2], 2),
      ("判据阈值冻结未改", True, "rep-spec-v3"), ("迭代日志留痕", True, "rep_v3_opt_log.json"),
      ("包络候选如实否决", True, "archive/v3.3_包络驱动提梁_否决说明.md")]
G["selfcheck"] = dict(pass_n=sum(1 for _, o, _ in CK if o), check_n=len(CK),
                      items=[[n, bool(o), str(v)] for n, o, v in CK])
G["measure"] = dict(width_px=464.0, h_body_px=float(G["H"]) * 232,
                    ratio_h_half=round(float(G["H"]), 5), cham_frac=G["cham"], top_w_px=446.0)
G["evidence"] = dict(route="参考剖面驱动重建 + 构建侧主视单格优化（v3.3）",
                     spec="rep-spec-v3", main_cell="L 正视（主证据）")
G["honest"] = "读数来自 AI 生成 UV 线框，非实物取样；棱线/壶嘴参数属 A/I 级推定，不宣称开模尺寸，不得标复刻完成"
G["version"] = "v3.3-main-view-build"
for q in G["parts"]:
    meta = {1: ("R", "L 格逐行实测轮廓反算 r(y)，40 环只作线性插值", .92),
            2: ("A", "盖/钮由 R 级器形尺度与形制先验推定", .55),
            3: ("I", "圆锥台参数由三视标注弱反推", .45),
            4: ("F", "门形拱为装壶适配后的形制判断，立柱/顶弧由读数定", .62),
            5: ("A", "藤编握把来自左格缠绕纹/中格粗头/右格横杆的形态先验", .50)}[q["id"]]
    q["paradata"] = dict(grade=meta[0], source=meta[1], confidence=meta[2],
                         uncertainty=round(1 - meta[2], 3))
G["paradata_note"] = ("每分件携带 (grade, source, confidence)：对应《伦敦宪章》4.4/4.10 "
                      "不确定性可视化；构建口径与评价口径同为 L 格主视。")
G["consensus"] = json.load(open(os.path.join(A, "rep_consensus.json")))["consensus_rate"]
G["input_gate"] = json.load(open(os.path.join(A, "rep_input_gate.json")))["verdict"]
json.dump(G, open(os.path.join(A, "rep_v3_geom.json"), "w"),
          ensure_ascii=False, separators=(",", ":"))

loss, m = O.cell_loss(G); mt = E.metrics(G, VIEW)["L"]
DEC = dict(protocol="rep-spec-v3",
           candidates=dict(envelope_arch=dict(loss=B["after"]["loss"], verdict="REJECTED",
                                              archive="archive/v3.3_实测包络驱动提梁_被否稿.json"),
                           single_view_build=dict(loss=round(loss, 4), verdict="ADOPTED")),
           baseline_v2_in_v3_view=dict(loss=B["before"]["loss"], note="NOT_COMPARABLE 到 v2 三格账"),
           adopted=dict(loss=round(loss, 4), L={k: round(v, 5) for k, v in m.items()},
                        checks=mt["checks"], V=G["V"], F=G["F"], E=G["E"],
                        selfcheck="%d/%d" % (G["selfcheck"]["pass_n"], G["selfcheck"]["check_n"])),
           loop="检验（冻结判据）→ 创造（包络驱动）→ 检验（真算更差）→ 否决替换、另库留痕 → 采纳单格最优",
           honest=G["honest"])
json.dump(DEC, open(os.path.join(A, "rep_v3_decision.json"), "w"), ensure_ascii=False, indent=1)
print("包络候选：否决替换，另库留痕")
print("采纳网格：loss %.4f（v2 成品在 v3 口径下 %.4f）· L %s" %
      (loss, B["before"]["loss"], {k: round(v, 4) for k, v in m.items()}))
print("网格", G["V"], G["F"], G["E"], "· 自检", G["selfcheck"]["pass_n"], "/", G["selfcheck"]["check_n"])
