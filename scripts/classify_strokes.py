# -*- coding: utf-8 -*-
"""P0/P1：Stroke Class Ledger（S/V/G/C 逐笔分类）+ 盲测集密封。

分类用可复算的几何规则（长度、跨度、区域、相对位置），不靠主观点名；
争议笔进「存疑稿另库」，延续上游「制器尚象」纪律。
盲测集由 SHA-256 决定成员，seal_hash 写入台账；调参日志不得出现该 hash。
"""
import json, os, sys, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

STK = str(ASSETS / "handle_strokes.json")
OUT = str(ASSETS / "stroke_ledger.json")
DISPUTED = str(ASSETS / "stroke_disputed.json")
SPEC = str(ASSETS / "evaluation-spec-v1.json")


def classify(P, L, span, q):
    """返回 (类别, 理由)。阈值由形制区笔画的长度分位数自动确定（可复算，非主观指定）。"""
    yc = (P[:, 1].min()+P[:, 1].max())/2
    if yc > 702:
        return "ADAPT", "适配区（装壶裁切），不计形制复刻度"
    # q = [25, 60, 90] 分位（px）
    if L >= q[1]:
        return "S", f"结构笔（长度 ≥ P60={q[1]:.0f}px）：L={L:.0f}, span={span:.0f}"
    if L >= q[0]:
        return "V", f"体积笔（P25–P60）：L={L:.0f}, span={span:.0f}"
    if L >= q[2]:
        return "G", f"手势笔（P10–P25）：L={L:.0f}, span={span:.0f}"
    return "C", f"修饰笔（< P10={q[2]:.0f}px）：L={L:.0f}, span={span:.0f}"


def main():
    stk = json.load(open(STK))
    spec = json.load(open(SPEC))
    # 形制区笔画的长度分位（自动阈值，写进台账供第三方复算）
    form_polys = [(p, L) for p, L in zip(stk["ref_px"], stk["lens_px"])
                  if (np.asarray(p, float)[:, 1].mean()) <= 702]
    q = [float(np.percentile([L for _, L in form_polys], v)) for v in (75, 40, 10)]
    # q[0]=P25(补), q[1]=P60, q[2]=P10  → 重排为 [P25, P60, P10]
    q = [float(np.percentile([L for _, L in form_polys], v)) for v in (25, 60, 10)]
    rows, disputed = [], []
    for i, (poly, L) in enumerate(zip(stk["ref_px"], stk["lens_px"])):
        P = np.asarray(poly, float)
        span = max(P[:, 0].max()-P[:, 0].min(), P[:, 1].max()-P[:, 1].min())
        k, why = classify(P, L, span, q)
        # 争议：边界附近（规则阈值 ±12%）或跨区（形制/适配交界）→ 另库存疑
        near = any(abs(L-v)/max(v, 1) < 0.03 for v in q)
        cross = P[:, 1].min() < 700 and P[:, 1].max() > 706
        row = dict(idx=i, len_px=round(L, 1), cls=k, reason=why,
                   x=[round(float(P[:, 0].min()), 1), round(float(P[:, 0].max()), 1)],
                   y=[round(float(P[:, 1].min()), 1), round(float(P[:, 1].max()), 1)],
                   disputed=bool(near or cross),
                   grade="R", ledger="转录账")
        rows.append(row)
        if row["disputed"]:
            disputed.append(row)

    # 盲测集：由 spec 输入哈希 + 固定盐决定，取 8 笔；只用一次
    seed = spec["inputs"]["sha256"]["reference_image"] + "|holdout-v1"
    order = sorted(range(len(rows)),
                   key=lambda i: hashlib.sha256((seed+f"|{i}").encode()).hexdigest())
    holdout = sorted(order[:8])
    seal = hashlib.sha256(("|".join(map(str, holdout))+"|"+seed).encode()).hexdigest()[:16]
    dev = [i for i in range(len(rows)) if i not in holdout]

    counts = {k: sum(1 for r in rows if r["cls"] == k) for k in ("S", "V", "G", "C", "ADAPT")}
    out = dict(
        protocol="evaluation-spec-v1", grade="R（参考图逐笔读数）",
        taxonomy=dict(S="结构笔：决定可制造边界/转折/搭接 → 网格几何 + 描线证据",
                      V="体积笔：厚度/起伏/明暗 → 网格曲率或位移",
                      G="手势笔：起收顿挫/速度/飞白 → 描线/装饰层",
                      C="修饰笔：纹理/污迹/重复排线 → 材质/注释层",
                      ADAPT="适配区笔：装壶裁切，不计形制复刻度"),
        rule="形制区笔画长度分位自动定阈（P25/P60/P10），可复算；争议笔（阈值 ±3%）另库",
        auto_thresholds_px=[round(v, 1) for v in q],
        counts=counts, disputed_count=len(disputed),
        strokes=rows,
        dev_set=dev, holdout_set=holdout, seal_hash=seal,
        blind_rule="盲测集只用一次；seal_hash 不得出现在调参日志；调参与验收断开",
        signoff=dict(designer="规则分类（自动）", geometry="规则分类（自动）",
                     note="争议笔进 stroke_disputed.json，另库另存标存疑"),
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump(dict(protocol="evaluation-spec-v1", note="存疑稿另库 · 不删除不覆盖",
                   strokes=disputed), open(DISPUTED, "w"), ensure_ascii=False, indent=1)
    print("LEDGER", OUT, os.path.getsize(OUT), "bytes")
    print("自动阈值 P25/P60/P10", [round(v, 1) for v in q])
    print("分类", counts, "争议", len(disputed), "开发/盲测", len(dev), len(holdout), "seal", seal)
    return out


if __name__ == "__main__":
    main()
