# -*- coding: utf-8 -*-
"""用户原线稿三视图 ↔ 3D 复刻三视图 并排对照（纯 PIL，不占浏览器）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
A, SHOTS = ROOT / "assets", ROOT / "shots"
SRC = A / "参考_三视图线稿.jpg"
TRI = SHOTS / "03_三视图.png"
OUT = SHOTS / "04_原图与复刻对照.png"
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf", 22)
    FS = ImageFont.truetype("/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf", 15)
except OSError:
    F = FS = ImageFont.load_default()

src = Image.open(SRC).convert("RGB")
tri = Image.open(TRI).convert("RGB")
# 原图裁块（按 1440×1486 的版面估算，含视图标注）
orig = {
    "正视图": src.crop((80, 0, 760, 800)),
    "侧视图": src.crop((820, 0, 1420, 800)),
    "俯视图": src.crop((430, 850, 1130, 1486)),
}
# 3D 渲染四格：上半屏 01/02，下半屏 03/04
W, H = tri.size
hw, hh = W // 2, H // 2
rend = {
    "正视图": tri.crop((0, 0, hw, hh)),
    "侧视图": tri.crop((hw, 0, W, hh)),
    "俯视图": tri.crop((0, hh, hw, H)),
}
CW, CH, HEAD = 420, 560, 34
sheet = Image.new("RGB", (2 * (CW + 10) + 10, 3 * (CH + HEAD + 10) + 56), (243, 244, 247))
d = ImageDraw.Draw(sheet)
d.text((14, 8), "《般若自在烧壶》三视图线稿 ↔ 3D 立体复刻 · 逐视对位", fill=(22, 42, 88), font=F)
d.text((14, 38), "左：用户上传线稿　右：本项目可旋转 3D 模型的正交投影（同一机位口径）",
       fill=(110, 118, 134), font=FS)
for r, tag in enumerate(["正视图", "侧视图", "俯视图"]):
    for c, (im, lab) in enumerate([(orig[tag], "原线稿 · " + tag), (rend[tag], "3D 复刻 · " + tag)]):
        cell = Image.new("RGB", (CW, CH + HEAD), (252, 251, 249))
        fit = im.copy(); fit.thumbnail((CW - 8, CH - 8), Image.LANCZOS)
        cell.paste(fit, ((CW - fit.width) // 2, HEAD + (CH - fit.height) // 2))
        ImageDraw.Draw(cell).text((8, 6), lab, fill=(22, 42, 88), font=FS)
        sheet.paste(cell, (10 + c * (CW + 10), 56 + r * (CH + HEAD + 10)))
sheet.save(OUT)
print("→", OUT)
