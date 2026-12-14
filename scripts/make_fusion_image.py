# -*- coding: utf-8 -*-
"""出图：360° 认知投影环带 + 7 引擎互证矩阵 + 饱满度仪表 + 9999 判据摘要。

纯离线 PIL 绘制；数值全部读 assets/fusion_v2.json，不重算不现编。
"""
import json, os, sys, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

OUT = str(ASSETS / "般若自在烧壶_融合互证360环带.png")
F = json.load(open(str(ASSETS / "fusion_v2.json")))
W, H = 1440, 960
BG, INK, ACC, ACC2, LINE = "#fbf8ef", "#2b2a26", "#a8482f", "#2f6f5b", "#ded9cd"


def f(sz, bold=False):
    for p in ("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"):
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()


def main():
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    F14, F18, F22, F30 = f(14), f(18), f(22), f(30)
    d.text((30, 22), "⑧ 融合互证 · 360° 认知投影环带与饱满立体", font=F30, fill=INK)
    d.text((30, 66), "evaluation-spec-v2 ｜ 6 引擎 + 1 仲裁总线 ｜ 36 方位 × 4 通道认知向量 ｜ "
            + F["verdict"] + " " + str(F["pass_n"]) + "/" + str(F["check_n"])
            + " ｜ 协议通过率 " + str(F["rate_pct"]) + "% / 目标 " + str(F["target_pct"]) + "%",
            font=F18, fill=ACC)

    # ---- 左：360 极坐标环带 ----
    cx, cy, R0, R1 = 390, 500, 150, 330
    cog = F["projection360"]["cognitive"]
    areas = [c[0] for c in cog]; a0, a1 = min(areas), max(areas)
    vis = [c[3] for c in cog]; rims = [c[2] for c in cog]
    n = len(cog)
    for k in range(n):
        a = -math.pi/2 + 2*math.pi*k/n
        b = -math.pi/2 + 2*math.pi*(k+1)/n
        ar = (areas[k]-a0)/max(a1-a0, 1e-9)
        rr = R0 + (R1-R0)*ar
        col = (168, 72, 48) if vis[k] >= 0.5 else (47, 111, 91)
        d.pieslice((cx-rr, cy-rr, cx+rr, cy+rr), math.degrees(a), math.degrees(b),
                   fill=tuple(int(q*(0.55+0.45*vis[k])) for q in col))
        d.arc((cx-rr, cy-rr, cx+rr, cy+rr), math.degrees(a), math.degrees(b), fill=INK, width=1)
        if k % 3 == 0:
            lx, ly = cx+(R1+22)*math.cos((a+b)/2), cy+(R1+22)*math.sin((a+b)/2)
            d.text((lx-14, ly-7), str(k*10)+"°", font=F14, fill=INK)
    # 内圈：rim 通道（第二认知通道）
    for k in range(n):
        a = -math.pi/2 + 2*math.pi*k/n; b = -math.pi/2 + 2*math.pi*(k+1)/n
        rr = R0*0.55*rims[k]/max(max(rims), 1e-9)
        d.pieslice((cx-rr, cy-rr, cx+rr, cy+rr), math.degrees(a), math.degrees(b), fill="#d8c9a8")
    d.ellipse((cx-6, cy-6, cx+6, cy+6), fill=BG, outline=INK)
    d.text((cx-6, cy-6), "壶", font=F14, fill=INK)
    d.text((120, 840), "外环：凸包剪影面积（红=可见面多／绿=可见面少）", font=F18, fill=INK)
    d.text((120, 866), "内圈：rim 法向临界通道 ｜ 0°≡360° 闭合 ｜ 红线：留一视角最坏方向", font=F18, fill=INK)
    wk = F["cross_dim"]["inspection_feedback"]["worst_view_k"]
    wa = -math.pi/2 + 2*math.pi*(wk+0.5)/n
    d.line((cx+R0*math.cos(wa), cy+R0*math.sin(wa), cx+(R1+40)*math.cos(wa), cy+(R1+40)*math.sin(wa)),
           fill=ACC, width=3)
    d.text((120, 894), "留一视角最坏方向："
           +str(int(F["cross_dim"]["inspection_feedback"]["worst_view_deg"]))+"°（红线）", font=F14, fill=ACC)

    # ---- 右上：7×7 互证矩阵 ----
    x0, y0, cell = 780, 130, 42
    labs = ["E1", "E2", "E3", "E4", "E5", "E6", "E7"]
    for j in range(7): d.text((x0+30+j*cell, y0-24), labs[j], font=F14, fill=INK)
    for i in range(7):
        d.text((x0-28, y0+8+i*cell), labs[i], font=F14, fill=INK)
        for j in range(7):
            v = F["matrix"][i][j]
            t = min(1.0, v/9.0)
            c = (int(250-120*t), int(246-90*t), int(237-70*t)) if i != j else (47, 111, 91)
            d.rectangle((x0+30+j*cell, y0+i*cell, x0+30+j*cell+cell-4, y0+i*cell+cell-4), fill=c, outline=LINE)
            d.text((x0+38+j*cell, y0+10+i*cell), str(v), font=F14, fill=(255, 255, 255) if i == j else INK)
    d.text((780, 440), "7×7 互证矩阵（对角=该引擎判据数）", font=F18, fill=INK)
    d.text((780, 470), "冲突裁决 "+str(len(F["conflicts"]))+" 条逐条留痕 ｜ 五账分列 ｜ 禁止 weighted_total",
           font=F14, fill=ACC2)

    # ---- 右中：饱满度仪表 ----
    full = F["fullness"]
    bars = [("凸包体积比", full["hull_ratio"], 1.0), ("AABB 填充率", full["aabb_fill"], 1.0),
            ("球形度", full["sphericity"], 1.0), ("投影面积 CV", F["projection360"]["area_cv"], 0.2)]
    yy = 480
    d.text((780, yy), "饱满立体指标族（离散网格代理量）", font=F22, fill=INK)
    for name, v, lim in bars:
        yy += 34
        d.text((780, yy), name, font=F14, fill=INK)
        d.rectangle((940, yy+2, 1240, yy+18), fill=LINE)
        d.rectangle((940, yy+2, 940+300*min(1, v/lim), yy+18),
                    fill=ACC if name != "投影面积 CV" else ACC2)
        d.text((1250, yy), str(v), font=F14, fill=INK)
    yy += 32
    d.text((780, yy), "体积 "+str(full["volume"])+" ｜ 表面积 "+str(full["surface_area"])
           +" ｜ 凸包 "+str(full["convex_hull_volume"])+" ｜ 宽高比 "+str(full["aspect"]), font=F14, fill=INK)

    # ---- 右下：判据与诚实声明 ----
    yy += 30
    d.text((780, yy), "9999 协议 " + F["verdict"] + "  " + str(F["pass_n"]) + "/" + str(F["check_n"])
           + " ｜ 距目标 " + str(F["gap_pt"]) + " pt", font=F22, fill=ACC)
    yy += 34
    for e in labs:
        b = F["engines"]["by_engine"][e]
        col = ACC2 if b["pass_n"] == b["check_n"] else ACC
        d.text((780, yy), e+" "+str(b["pass_n"])+"/"+str(b["check_n"])+" ("+str(b["rate_pct"])+"%)", font=F14, fill=col)
        yy += 19
    yy += 4
    bp = F["self_intersection"]["by_part"]
    d.text((780, yy), "精确自交 "+str(F["self_intersection"]["intersect_pairs"])+" 对 · ①提梁 "
           +str(bp.get("1", 0))+" / ②莲瓣 "+str(bp.get("2", 0))+" ｜ 升维候选差 "
           +str(F["candidate"]["mean_rel_pct"])+"% → 否决", font=F14, fill=ACC)
    d.text((780, 886), "9999 只评价融合互证协议，非几何复刻度；几何 99.9% 仍不可达。", font=F14, fill=INK)
    d.text((780, 904), "H1–H9 未解锁，实物账空缺，不得标复刻完成。", font=F14, fill=ACC)

    d.line((30, 920, 1410, 920), fill=LINE)
    d.text((30, 926), "离线真算 · 数值来自 assets/fusion_v2.json ｜ 脚本 scripts/make_fusion_image.py ｜ 零外链",
           font=F14, fill=INK)
    im.save(OUT)
    print("FUSIONIMG", OUT, os.path.getsize(OUT), "bytes ·", im.size)
    return OUT


if __name__ == "__main__":
    main()
