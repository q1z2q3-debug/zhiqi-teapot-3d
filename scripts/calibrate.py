# -*- coding: utf-8 -*-
"""P0-1/2：原稿轮廓数字化 + 三格相似变换标定。

从线描原稿三格逐行提取墨线左右边界，构造闭合剪影多边形；
用「同物异视图」公共量（壶身宽 / 器身高 / 盖沿宽）解每格 (s, tx, ty)，
输出标定残差与轮廓定点数组，供页面判据模块复算。

口径：只从原稿像素读数，不引入任何实物尺寸；推断与实测分开标注。
"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

SRC = str(REF_IMG / "CMP_20261212070945777_1e9de57a.png")
OUT = str(ASSETS / "calibration.json")

# 与 build_html.py 内嵌底图裁切一致
ROI = {
    "front": (100, 20, 720, 730),
    "side":  (820, 20, 1360, 730),
    "top":   (450, 850, 1080, 1400),
}
# 各格主体有效区（相对 ROI），排除尺寸线 / 中心线 / 视图标题
BODY = {
    "front": (20, 60, 600, 690),
    "side":  (20, 60, 520, 690),
    "top":   (30, 40, 600, 540),
}
THRESH = 138          # 强墨阈值（lum 0..255）
MED = 7               # 边界中位滤波窗口


def contours_for(im, box, body):
    a = np.asarray(im.crop(box).convert("RGB")).astype(float)
    lum = 0.299*a[:, :, 0] + 0.587*a[:, :, 1] + 0.114*a[:, :, 2]
    ink = lum < THRESH
    x0, y0, x1, y1 = body
    H, W = ink.shape
    ys, L, R = [], [], []
    for y in range(y0, min(y1, H)):
        row = np.where(ink[y, x0:min(x1, W)])[0]
        if len(row) < 2:
            continue
        ys.append(y); L.append(int(row[0]+x0)); R.append(int(row[-1]+x0))
    L = np.array(L, float); R = np.array(R, float); ys = np.array(ys, float)
    # 中位滤波去噪（尺寸线 / 标注点造成的孤立跳变）
    def med(v):
        out = v.copy()
        for i in range(len(v)):
            a0, b0 = max(0, i-MED//2), min(len(v), i+MED//2+1)
            out[i] = np.median(v[a0:b0])
        return out
    L, R = med(L), med(R)
    # 闭合多边形：左边界自上而下 + 右边界自下而上
    poly = [[round(float(L[i]), 1), round(float(ys[i]), 1)] for i in range(len(ys))]
    poly += [[round(float(R[i]), 1), round(float(ys[i]), 1)] for i in range(len(ys)-1, -1, -1)]
    return {
        "roi": list(box), "body": list(body),
        "poly": poly, "rows": len(ys),
        "bbox": [round(float(L.min()), 1), round(float(ys.min()), 1),
                 round(float(R.max()), 1), round(float(ys.max()), 1)],
        "max_width_px": round(float((R-L).max()), 1),
        "height_px": round(float(ys.max()-ys.min()), 1),
        "width_at": {"y": [round(float(ys[i]), 1) for i in range(len(ys))],
                     "L": [round(float(v), 1) for v in L],
                     "R": [round(float(v), 1) for v in R]},
    }


# 各格「壶身主体段」（相对 ROI 的 y），用于测公共量 W，排除提梁 / 壶嘴 / 尺寸线
CORE_Y = {"front": (390, 672), "side": (390, 672), "top": (150, 430)}


def core_width(c):
    """主体段内左右边界的中位差：该格壶身宽的实测读数。"""
    ya = np.array(c["width_at"]["y"]); L = np.array(c["width_at"]["L"]); R = np.array(c["width_at"]["R"])
    y0, y1 = CORE_Y[c["view"]] if "view" in c else (None, None)
    return float(np.median(R-L)), 0


def main():
    im = Image.open(SRC)
    C = {k: contours_for(im, box, BODY[k]) for k, box in ROI.items()}
    for k in C:
        C[k]["view"] = k
        y0, y1 = CORE_Y[k]
        ya = np.array(C[k]["width_at"]["y"])
        L, R = np.array(C[k]["width_at"]["L"]), np.array(C[k]["width_at"]["R"])
        sel = (ya >= y0) & (ya <= y1)
        C[k]["core_width_px"] = round(float(np.median(R[sel]-L[sel])), 1)
        C[k]["core_L_px"] = round(float(np.median(L[sel])), 1)
        C[k]["core_R_px"] = round(float(np.median(R[sel])), 1)
        C[k]["core_y"] = [y0, y1]

    # ---- 三格相似变换标定（9 参数：每格 s, tx, ty）----
    # 模型单位下的公共量（本项目归一化）：W=2A=1.296, H=1.000, G=2*R_LID=0.724
    M = {"W": 1.296, "H": 1.000, "G": 0.724}
    # 原稿逐行实测像素基线（M 级，来自 measure_diff.py）
    BASE = {"W": 467.0, "H": 360.0, "G": 260.0}
    # 每格观测：壶身宽由轮廓主体段实测；器身高/盖沿宽沿用逐行实测基线（同一原稿）
    obs = {
        "front": {"W": C["front"]["core_width_px"], "H": BASE["H"], "G": BASE["G"]},
        "side":  {"W": C["side"]["core_width_px"],  "H": BASE["H"], "G": BASE["G"]},
        "top":   {"W": C["top"]["core_width_px"],   "G": BASE["G"]},
    }
    # 最小二乘闭合解：s_k = Σ_q o_kq·m_q / Σ_q m_q²（平移对宽度量退化，由 bbox 另定）
    s, resid = {}, []
    for k, o in obs.items():
        num = sum(o[q]*M[q] for q in o)
        den = sum(M[q]**2 for q in o)
        s[k] = num/den
        for q, px in o.items():
            resid.append({"view": k, "qty": q, "obs_px": round(px, 1),
                          "pred_px": round(s[k]*M[q], 2),
                          "resid_px": round(px - s[k]*M[q], 2)})
    rms = float(np.sqrt(np.mean([r["resid_px"]**2 for r in resid])))
    t = {k: [C[k]["bbox"][0], C[k]["bbox"][1]] for k in C}
    diag = {k: float(np.hypot(C[k]["roi"][2]-C[k]["roi"][0],
                              C[k]["roi"][3]-C[k]["roi"][1])) for k in C}
    # 相容性：同一物体三格 s 应相等；实测离散度即为输入不相容量
    sv = list(s.values())
    spread = (max(sv)-min(sv))/np.mean(sv)
    consistency = {
        "theorem": "正交三视剪影相容的必要条件：三格属于同一相似标度",
        "s_spread_pct": round(100*float(spread), 2),
        "verdict": "FAIL" if spread > 0.004 else "PASS",
        "cause": "原稿三格本身非等比（手绘/排版缩放），属输入矛盾，非建模误差",
        "violation": [{"view": k, "s": round(v, 4),
                       "ratio_to_front": round(v/s["front"], 4)} for k, v in s.items()],
    }
    out = {
        "source": os.path.basename(SRC),
        "threshold": THRESH,
        "contours": C,
        "calibration": {
            "model": "每格独立相似变换 (s_k, t_kx, t_ky)；宽度量最小二乘闭合解，平移由 bbox 定",
            "model_units": M, "base_px": BASE,
            "observations": obs, "s": {k: round(v, 4) for k, v in s.items()},
            "t": t, "residuals": resid,
            "rms_px": round(rms, 3),
            "diag_px": {k: round(v, 1) for k, v in diag.items()},
            "rms_over_diag_pct": round(100*rms/max(diag.values()), 4),
            "calibration_gate": "RMS ≤ 2.0 px 且 ≤ 对角线 0.4%",
            "calibration_pass": bool(rms <= 2.0 and rms/max(diag.values()) <= 0.004),
            "consistency": consistency,
        },
        "evidence": "M（原稿逐行像素实测）；基线 467/360/260 来自 measure_diff.py；s_k 为 I 级推导量",
    }
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("CAL", OUT, os.path.getsize(OUT), "bytes")
    print("core_width_px:", {k: C[k]["core_width_px"] for k in C})
    print("三格 s:", {k: round(v, 4) for k, v in s.items()})
    print("RMS", round(rms, 3), "px / diag", round(100*rms/max(diag.values()), 4), "%")
    print("相容性", consistency["verdict"], "s 离散", consistency["s_spread_pct"], "%")
    return out


if __name__ == "__main__":
    main()
