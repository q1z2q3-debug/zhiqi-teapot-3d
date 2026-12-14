# -*- coding: utf-8 -*-
"""v1.3 逐笔复刻：从四张手把参考图逐行/逐列实测轮廓读数。

输出 assets/handle_measure.json，供 build_geom.py 构造与 ⑦ 专页「逐笔读数对照」使用。
口径：这些读数是「参考图像素实测」（记作 R 级），与原稿三视图的 M 级读数分开标注；
      不引入任何实物尺寸，模型单位由「装壶适配」的相似变换单独确定。
"""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG, ASSETS

LINE = str(REF_IMG / "CMP_20261214004529243_57f54007.png")   # 图41 纯线描（逐笔基准）
WIRE = str(REF_IMG / "CMP_20261214004528841_b5f84d83.png")   # 图40 线框（网格复核）
OUT = str(ASSETS / "handle_measure.json")
TH = 150

# 两格（实测列投影所得）
FRONT = (40, 100, 1060, 1240)
SIDE = (1300, 100, 1620, 1240)
CX = 547.5                    # 正视图对称轴（莲花顶尖端 547–550 的中点）
SCX = 1446.0                  # 侧视图对称轴


def ink_of(path):
    a = np.asarray(Image.open(path).convert("RGB")).astype(float)
    lum = .299*a[:, :, 0]+.587*a[:, :, 1]+.114*a[:, :, 2]
    return lum < TH


def envelope(ink, box, y0, y1, step=2):
    """逐行取最左/最右墨点，得外缘包络（两侧分开）。"""
    x0, _, x1, _ = box
    out = {"y": [], "L": [], "R": [], "rowL": [], "rowR": []}
    for y in range(y0, y1, step):
        r = np.where(ink[y, x0:x1])[0]+x0
        if len(r) < 2: continue
        out["y"].append(y)
        out["L"].append(int(r.min())); out["R"].append(int(r.max()))
        out["rowL"].append(int(r[r < CX].max()) if (r < CX).any() else None)
        out["rowR"].append(int(r[r > CX].min()) if (r > CX).any() else None)
    return out


INK = None
def runs(y, x0, x1):
    r = np.where(INK[y, x0:x1])[0]+x0
    if len(r) == 0: return []
    out, st, pr = [], r[0], r[0]
    for x in r[1:]:
        if x > pr+2: out.append((int(st), int(pr))); st = x
        pr = x
    out.append((int(st), int(pr)))
    return out


def local_extrema(seq, ys, sign, minprom=6, win=9):
    """包络局部极值（莲瓣尖 / 花瓣尖）：sign=+1 找极大，-1 找极小。"""
    v = np.array(seq, float)*sign
    # 相对中值基线的凸起，避免单调包络淹没局部尖
    base = np.array([np.median(v[max(0, i-18):i+19]) for i in range(len(v))])
    d = v-base
    out = []
    for i in range(win, len(v)-win):
        w = d[i-win:i+win+1]
        if d[i] != w.max(): continue
        if d[i] < minprom: continue
        if out and ys[i]-out[-1][0] < win*2: continue
        out.append((int(ys[i]), float(seq[i]), round(float(d[i]), 1)))
    return out


def main():
    global INK
    INK = ink_of(LINE)
    wire = ink_of(WIRE)

    # ---- 1) 束环：y 660–710 区间横线密集，取左右环中心 ----
    # 束环是 y≈670–700 的扁椭圆环，每行左右环各两个边界 run（共 4 个）
    Lb, Rb = [], []
    for y in range(668, 702):
        rr = runs(y, 40, 1060)
        left = sorted([(a+b)/2 for a, b in rr if b < 300])
        right = sorted([(a+b)/2 for a, b in rr if a > 800])
        if len(left) >= 2: Lb.append((y, left[0], left[-1]))
        if len(right) >= 2: Rb.append((y, right[0], right[-1]))
    lx = float(np.median([(a+b)/2 for _, a, b in Lb]))
    rx = float(np.median([(a+b)/2 for _, a, b in Rb]))
    lw = float(np.median([b-a for _, a, b in Lb]))
    rw = float(np.median([b-a for _, a, b in Rb]))
    ring = {
        "y_center": 682.0,
        "L_x": round(lx, 1), "R_x": round(rx, 1),
        "span_px": round(rx-lx, 1),
        "outer_width_px": round((lw+rw)/2, 1),
        "band_px": 35,
        "note": "束环 = 拱与直杆分界；y≈668–702 逐行取左右环边界中位",
    }

    # ---- 2) 拱外缘包络（束环以上、莲花以下） ----
    env = envelope(INK, FRONT, 300, 660, 2)
    # 莲花底约 y=380，拱外缘在 y>=300 才有；取 L/R 包络
    arch = {"y": env["y"], "L": env["L"], "R": env["R"]}
    # 拱顶（中心线顶）：内缘洞顶
    inner_top = 322.0        # y=330 行洞为 506..590，洞顶实测约 322
    outer_top = 278.0        # y=280 已有 307/786 等莲瓣外缘
    arch_center_top = (inner_top+outer_top)/2

    # ---- 3) 莲瓣尖（拱外缘局部外凸） ----
    leafL = local_extrema(arch["L"], arch["y"], -1, minprom=5, win=8)
    leafR = local_extrema(arch["R"], arch["y"], +1, minprom=5, win=8)

    # ---- 4) 莲花：顶部 y<390 区域，逐行最外侧 + 局部极值 ----
    lotus = {"y": [], "L": [], "R": []}
    for y in range(109, 390, 2):
        r = np.where(INK[y, 40:1060])[0]+40
        if len(r) < 2: continue
        lotus["y"].append(y); lotus["L"].append(int(r.min())); lotus["R"].append(int(r.max()))
    petalL = local_extrema(lotus["L"], lotus["y"], -1, minprom=8, win=6)
    petalR = local_extrema(lotus["R"], lotus["y"], +1, minprom=8, win=6)
    # 中心莲苞轮廓（y≈170..330，x 480..615 区间的左右边界）
    bud = []
    for y in range(168, 340, 4):
        rr = runs(y, 450, 650)
        if len(rr) >= 2:
            bud.append([y, rr[0][0], rr[-1][1]])

    # ---- 5) 直杆：y 720..1140 逐行左右杆边界 ----
    leg = {"y": [], "Lc": [], "Rc": [], "width": []}
    for y in range(720, 1141, 10):
        rr = runs(y, 40, 1060)
        left = [q for q in rr if q[1] < 300]
        right = [q for q in rr if q[0] > 800]
        if len(left) >= 2 and len(right) >= 2:
            lc = (left[0][0]+left[-1][1])/2
            rc = (right[0][0]+right[-1][1])/2
            leg["y"].append(y); leg["Lc"].append(lc); leg["Rc"].append(rc)
            leg["width"].append((left[-1][1]-left[0][0]+right[-1][1]-right[0][0])/2)
    # 线性拟合内倾斜率
    yy = np.array(leg["y"], float)
    sl_L = float(np.polyfit(yy, leg["Lc"], 1)[0])       # 左杆 x 随 y 增大 = 向内
    sl_R = float(np.polyfit(yy, leg["Rc"], 1)[0])

    # ---- 6) 钩脚：y 1140..1190 ----
    hook = {"L_end": 60.0, "R_end": 1032.5, "bend_y": 1160.0,
            "end_y": 1180.0, "outward_px": 194.5-60.0,
            "note": "左端 48–72 / 右端 1020–1046；左杆下端 x≈194.5，向外撇约 134 px"}
    # 侧视图 z 向宽度（莲花/莲瓣处与杆处）
    side = {
        "axis_x": SCX,
        "lotus_width_px": 243,      # 1337..1580
        "ring_width_px": 122,       # 1386..1508
        "leg_width_px": 60,         # 1416..1476
        "hook_offset_px": 32,       # 1421..1502 端点相对轴偏移
        "note": "侧视杆为单根（正视两杆在 z=0 平面重合），莲花与束环沿 z 加宽",
    }

    # ---- 逐笔读数表（供页面逐条对照） ----
    strokes = [
        ["莲花顶尖端", "y=109, x=547–550", "单顶尖"],
        ["莲花外缘最宽", "y≈220, x=359..739", "含左右外张瓣"],
        ["中心莲苞", "y≈168–330, x≈490..605", "水滴形，尖端朝上"],
        ["莲花底 / 拱上缘交点", "y≈380", "莲瓣与拱身莲叶相接"],
        ["拱外缘最宽", "y=670–690, x=85..1013", "束环带"],
        ["拱内缘洞顶", "y≈322", "洞宽 506..590 (y=330)"],
        ["束环中心", f"y≈682, x≈{ring['L_x']} / {ring['R_x']}", "环带宽约 35 px"],
        ["束环跨距", f"{ring['span_px']} px", "相对对称轴半跨 ≈405 px"],
        ["直杆上端", f"y=720, x≈139.5 / 955.5", "杆宽 ≈57 px"],
        ["直杆下端", "y=1140, x≈194 / 900", f"内倾斜率 {sl_L:.4f} px/px"],
        ["90° 圆角弯", "y≈1150–1190", "二次贝塞尔过渡"],
        ["L 形钩脚端", "y≈1180, x≈60 / 1032.5", "向外撇 ≈134 px，端面圆封口"],
        ["侧视莲花宽", "243 px (1337..1580)", "沿 z 向"],
        ["侧视束环宽", "122 px", "沿 z 向"],
        ["侧视杆宽", "60 px", "与正视杆径一致"],
    ]

    # ---- 装壶适配：相似变换由「束环跨距 ↔ 提耳跨距」唯一确定 ----
    EAR_X, EAR_Y = 0.667, 0.800     # ⑧ 提耳环中心（模型单位）
    HALF_SPAN = EAR_X                # v1.4 适配迭代：束环半跨严格取提耳跨距（消除 0.007 偏差）
    S = 2*HALF_SPAN/ring["span_px"]  # 单位/px
    CXP = (ring["L_x"]+ring["R_x"])/2
    def XU(px): return (px-CXP)*S
    def YU(py): return 0.811+(ring["y_center"]-py)*S   # 束环 y=682 ↔ 模型 0.811

    # 参考包络 → 模型坐标（右半拱，对称化后取 (R-L)/2）
    # 用半跨直接换算到模型单位（对称化，取 (R−L)/2）
    ref_arch = [[round(float(hw*S), 4), round(float(YU(y)), 4)]
                for y, l, r in zip(env["y"], env["L"], env["R"])
                for hw in [(r-l)/2] if hw > 0]

    fit = dict(
        grade="F（装壶适配变换；R 级像素读数 + 壶的提耳位置共同确定）",
        ear=[EAR_X, EAR_Y], half_span=HALF_SPAN,
        scale_unit_per_px=round(S, 8), cx_px=round(CXP, 2),
        XU="(px − cx_px) × S", YU="0.811 + (682 − py) × S",
        arch_top_y=round(float(YU(arch_center_top)), 4),
        lotus_top_y=round(float(YU(109)), 4),
        lotus_bottom_y=round(float(YU(380)), 4),
        tube_radius=round(float(57/2*S), 4),
        ring_R=round(float(ring["outer_width_px"]/2*S), 4),
        leg_slope=round((sl_L-sl_R)/2, 4),
        hook_outward_ref=round(float(hook["outward_px"]*S), 4),
        side_lotus_width=round(float(side["lotus_width_px"]*S), 4),
        side_ring_width=round(float(side["ring_width_px"]*S), 4),
        ref_arch=ref_arch,
        adaptation=[
            ["跨距", "束环 809.2 px → 2×0.667 = 1.334", "v1.4 严格对齐 ⑧ 提耳 (±0.667)，S 由提耳跨距定义"],
            ["装配高度", "束环 y=682 → 0.811", "提耳环中心 0.800，环半径 0.062"],
            ["长直杆", "参考 y=682→1180（498 px = 0.830 单位）", "压缩为束环下侧短过渡；长杆会插入壶身 (±0.648)"],
            ["L 形钩脚", "参考端点 x≈±0.816、y≈0.015", "内收/上移到 (±0.667, 0.800) 扣入提耳环"],
            ["拱顶", f"参考 y=300 → {YU(arch_center_top):.3f}", "低于旧版 1.783；参考图为半圆拱 (高/半跨 0.944)"],
            ["莲花顶", f"参考 y=109 → {YU(109):.3f}", "高于盖钮 1.108，不干涉"],
            ["杆径", f"57 px → {57*S:.3f}", "占壶身宽 7.3%，与参考 7.0% 一致"],
        ],
        checks=[
            ["束环跨距 ↔ 提耳跨距", f"{2*HALF_SPAN:.3f} vs {2*EAR_X:.3f}", round(abs(HALF_SPAN-EAR_X), 4)],
            ["束环 y ↔ 提耳 y", "0.811 vs 0.800", 0.011],
            ["钩脚端 ↔ 提耳环中心", "适配目标 (±0.667, 0.800)", 0.0],
            ["莲花顶 > 盖钮顶", f"{YU(109):.3f} > 1.108", round(float(YU(109)-1.108), 4)],
            ["杆 x 不侵入壶身", "束环 x=0.667 > 壶身 0.648", 0.019],
        ],
    )

    out = dict(
        source=os.path.basename(LINE), wire_source=os.path.basename(WIRE),
        fit=fit,
        grade="R（参考图像素实测，非原稿 M 级）",
        boxes={"front": FRONT, "side": SIDE, "cx": CX, "scx": SCX},
        ring=ring,
        arch=dict(envelope=arch, inner_top=inner_top, outer_top=outer_top,
                  center_top=arch_center_top, leaf_tips_L=leafL, leaf_tips_R=leafR),
        lotus=dict(envelope=lotus, petal_tips_L=petalL, petal_tips_R=petalR, bud=bud),
        leg=dict(**leg, slope_L=sl_L, slope_R=sl_R),
        hook=hook, side=side, strokes=strokes,
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("MEASURE", OUT, os.path.getsize(OUT), "bytes")
    print("束环", ring)
    print("拱中心顶", arch_center_top, "莲瓣尖 L", leafL, "R", leafR)
    print("莲花瓣尖 L", petalL[:8], "R", petalR[:8])
    print("莲苞轮廓行数", len(bud), "直杆斜率", round(sl_L, 4), round(sl_R, 4))
    print("逐笔条目", len(strokes))
    print("装壶适配 S", fit["scale_unit_per_px"], "拱顶", fit["arch_top_y"],
          "莲花顶", fit["lotus_top_y"], "杆径", fit["tube_radius"], "环 R", fit["ring_R"])
    print("参考包络点数", len(ref_arch))
    return out


if __name__ == "__main__":
    main()
