# -*- coding: utf-8 -*-
"""v2 细节深度优化总览：模数标注图 + 4 张局部特写拼图。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "shots"
OUT = S / "05_细节深度优化总览.png"
try:
    F = ImageFont.truetype("/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf", 22)
    f = ImageFont.truetype("/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf", 14)
except OSError:
    F = f = ImageFont.load_default()

items = [
    ("模数标注三视图", "detail_模数标注三视图.png"),
    ("提梁缠绳与环耳", "detail_提梁缠绳与环耳.png"),
    ("盖子口与同心圆", "detail_盖子口与同心圆.png"),
    ("流根喇叭与方嘴", "detail_流根喇叭与方嘴.png"),
    ("铭牌与方中寓圆", "detail_铭牌与方中寓圆.png"),
]
CW, CH, H = 380, 400, 30
im = Image.new("RGB", (3*(CW+8)+8, 2*(CH+H+8)+56), (243, 244, 247))
d = ImageDraw.Draw(im)
d.text((12, 8), "v2 细节深度优化 · 模数标注图 + 4 张局部特写（TEA-02 五项「待校」全部落地）",
       fill=(22, 42, 88), font=F)
d.text((12, 38), "左起：H=12U=120mm 标注 / 45圈缠绳与环耳穿孔 / 子口筒与同心圆 / 楔形鸭嘴 / 铭牌贴合",
       fill=(110, 118, 134), font=f)
for i, (tag, fn) in enumerate(items):
    src = Image.open(S / fn).convert("RGB")
    src.thumbnail((CW-8, CH-8), Image.LANCZOS)
    c = Image.new("RGB", (CW, CH+H), (252, 251, 249))
    c.paste(src, ((CW-src.width)//2, H+(CH-src.height)//2))
    ImageDraw.Draw(c).text((8, 4), tag, fill=(22, 42, 88), font=f)
    im.paste(c, (8+(i%3)*(CW+8), 56+(i//3)*(CH+H+8)))
im.save(OUT)
print("→", OUT)
