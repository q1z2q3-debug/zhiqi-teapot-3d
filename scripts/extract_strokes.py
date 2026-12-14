# -*- coding: utf-8 -*-
"""v1.4 逐笔复刻核心：把图41 线描的每一笔墨线矢量化，作为独立描线层。

口径：线描笔意无法由参数化几何「生成」，只能忠实转录。
  与项目既有「铭文为叠加层，不进网格」「轮廓为描线层」一致：
  逐笔复刻落在描线层，形制落在网格层，两层分开记账、分别报分。
输出 assets/handle_strokes.json：
  ref_px   逐笔折线（参考图像素坐标，供 ⑦ 正视图按原坐标画）
  model    逐笔折线（模型单位，供 3D 态叠加）
  z_hint   侧视图宽度给出的 z 分层提示（A 级）
"""
import json, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

REF = str(REF_IMG / "CMP_20261214004529243_57f54007.png")
HM = str(ASSETS / "handle_measure.json")
OUT = str(ASSETS / "handle_strokes.json")
TH = 150
MIN_LEN = 7.0
BOX = (40, 100, 1060, 1240)     # 正视图格


def main():
    hm = json.load(open(HM))
    S = hm["fit"]["scale_unit_per_px"]
    CXP, YREF, Y0 = hm["fit"]["cx_px"], 682.0, 0.811
    a = np.asarray(Image.open(REF).convert("RGB")).astype(float)
    lum = .299*a[:, :, 0]+.587*a[:, :, 1]+.114*a[:, :, 2]
    ink = (lum < TH).astype(np.uint8)*255
    x0, y0, x1, y1 = BOX
    mask = np.zeros_like(ink); mask[y0:y1, x0:x1] = ink[y0:y1, x0:x1]
    # 轻微闭运算连断口，不改变笔迹位置
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    cl = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    cts, _ = cv2.findContours(cl, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)

    ref_px, model = [], []
    lens = []
    for c in cts:
        L = cv2.arcLength(c, False)
        if L < MIN_LEN: continue
        P = c[:, 0, :].astype(float)
        P[:, 0] += x0*0  # 坐标已是全图绝对
        ref_px.append([[round(float(q[0]), 1), round(float(q[1]), 1)] for q in P])
        X = (P[:, 0]-CXP)*S
        Y = Y0+(YREF-P[:, 1])*S
        model.append([[round(float(X[i]), 5), round(float(Y[i]), 5)] for i in range(len(P))])
        lens.append(L)
    # 按长度降序（大轮廓先画）
    order = np.argsort(lens)[::-1]
    ref_px = [ref_px[i] for i in order]
    model = [model[i] for i in order]
    lens = [lens[i] for i in order]

    out = dict(
        source=os.path.basename(REF), grade="R（参考图逐笔墨线矢量转录，非原稿 M 级）",
        threshold=TH, min_len_px=MIN_LEN, box=list(BOX),
        transform=dict(S=S, cx_px=CXP, yref=YREF, y0=Y0,
                       px_to_model="X=(px−cx_px)·S ; Y=0.811+(682−py)·S",
                       model_to_px="px=cx_px+X/S ; py=682−(Y−0.811)/S"),
        count=len(ref_px),
        total_len_px=round(float(sum(lens)), 1),
        lens_px=[round(float(v), 1) for v in lens],
        ref_px=ref_px, model=model,
        note="每笔为一条闭合折线（墨线双侧轮廓）；描线层不进网格，3D 态按 z_hint 贴附",
        z_hint=dict(lotus=hm["fit"]["side_lotus_width"],
                    ring=hm["fit"]["side_ring_width"],
                    leg=hm["fit"]["side"]["leg_width_px"] if "side" in hm["fit"] else 60),
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("STROKES", OUT, os.path.getsize(OUT), "bytes")
    print("笔画数", out["count"], "总长 px", out["total_len_px"],
          "最长", round(max(lens), 1), "中位", round(float(np.median(lens)), 1))
    return out


if __name__ == "__main__":
    main()
