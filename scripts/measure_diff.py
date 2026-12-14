# -*- coding: utf-8 -*-
"""对照四张参考图，实测宽高比 / 竖棱 / 盖圆 / 壶嘴扇形的像素读数。"""
import os, sys
from PIL import Image
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import REF_IMG

FILES = {
    "图23 德化白": str(REF_IMG / "CMP_20261212072523403_b3e82d30.png"),
    "图24 拓扑线框": str(REF_IMG / "CMP_20261212072524103_633e01ee.png"),
    "图25 素坯黑陶": str(REF_IMG / "CMP_20261212065456825_4d7c5e68.png"),
}

def load(p, mode="gray"):
    im = Image.open(p).convert("RGB")
    a = np.asarray(im)
    lum = (0.299*a[:,:,0] + 0.587*a[:,:,1] + 0.114*a[:,:,2])
    return im, a, lum

def runs(xs, gap=3):
    if len(xs) == 0: return []
    out = []; cur = [int(xs[0]), int(xs[0])]
    for x in xs[1:]:
        x = int(x)
        if x - cur[1] <= gap+1: cur[1] = x
        else: out.append(tuple(cur)); cur = [x, x]
    out.append(tuple(cur))
    return [(s, e, e-s+1) for s, e in out]

for name, p in FILES.items():
    im, a, lum = load(p)
    H, W = lum.shape
    print(f"\n===== {name}  {W}×{H} =====")
    # 黑陶 / 白瓷：按材质阈值取壶身
    if "黑陶" in name:
        mask = lum < 120
    elif "白" in name:
        # 白瓷比背景略暗/略灰，用局部对比：R-B 差 + 亮度 < 225
        mask = (lum < 218) & (np.abs(a[:,:,0].astype(int)-a[:,:,2].astype(int)) < 28)
    else:
        mask = lum < 175   # 线框墨线
    # 正视图 ROI x=100..640, y=300..720 逐行取主体左右边界
    print("-- 正视图逐行（主体左右边界）--")
    for y in (330, 360, 400, 410, 440, 500, 560, 620, 670, 690):
        xs = np.where(mask[y, 100:640])[0] + 100
        rr = [r for r in runs(xs) if r[2] >= 4]
        if rr:
            print(f"  y={y:4d}  L={rr[0][0]:4d}  R={rr[-1][1]:4d}  segs={[(s,e) for s,e,l in rr][:9]}")
        else:
            print(f"  y={y:4d}  --")
    # 俯视图 ROI
    print("-- 俯视图逐行（x=430..1000）--")
    for y in (900, 940, 980, 1020, 1060, 1100, 1140, 1180, 1220, 1260, 1300, 1340):
        xs = np.where(mask[y, 430:1000])[0] + 430
        rr = [r for r in runs(xs) if r[2] >= 4]
        if rr:
            print(f"  y={y:4d}  L={rr[0][0]:4d}  R={rr[-1][1]:4d}  segs={[(s,e) for s,e,l in rr][:8]}")
        else:
            print(f"  y={y:4d}  --")

# 图24 线框：青色网格线专测（G,B 高于 R）
im, a, lum = load(FILES["图24 拓扑线框"])
cyan = (a[:,:,2].astype(int) - a[:,:,0].astype(int) > 12) & (lum < 225)
print("\n===== 图24 青色网格线定位 =====")
for y in (400, 430, 470, 500, 540, 580, 620, 660, 690):
    xs = np.where(cyan[y, 100:640])[0] + 100
    rr = [r for r in runs(xs) if r[2] >= 2]
    print(f"  y={y:4d}  经线 x={[r[0] for r in rr]}")
print("-- 俯视放射线（各行青色点）--")
for y in (920, 960, 1000, 1040, 1080, 1120, 1160, 1200, 1240, 1280, 1320):
    xs = np.where(cyan[y, 430:1000])[0] + 430
    rr = [r for r in runs(xs) if r[2] >= 2]
    print(f"  y={y:4d}  {[r[0] for r in rr][:14]}")

# 关键比例汇总（用原稿线稿已测读数）
print("\n===== 比例汇总（原稿线稿 px）=====")
bw, bh = 619-152, 692-332
print(f"壶身宽 {bw} / 器身高 {bh} = {bw/bh:.3f}  ← 我上一版按 1.000 建模")
print(f"盖沿宽 260 / 壶身宽 {bw} = {260/bw:.3f}")
print(f"斜肩高 (410-332)=78 / 器身高 {bh} = {78/bh:.3f}")
