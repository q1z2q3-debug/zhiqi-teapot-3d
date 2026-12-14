import os, sys
# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 证据与四档对照板（3×3）。输出 assets/铸铁壶_P1对照板.png"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG, font_path

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
SHOTS = os.path.join(CASE, "docs", "screenshots")
G = json.load(open(os.path.join(A, os.environ.get("TEA_GEOM","tea75_prism_geom.json"))))
AT = json.load(open(os.path.join(A, "tea75_attrib.json")))
CD = json.load(open(os.path.join(A, "tea75_candidates.json")))
E = json.load(open(os.path.join(A, "tea75_p1_eval.json"))) if os.path.exists(os.path.join(A, "tea75_p1_eval.json")) else dict(pass_n="—",check_n="—")
FONT = font_path()
def f(sz): return ImageFont.truetype(FONT, sz)
BG, INK, INK2, LINE, ACC = (248,245,236), (51,50,47), (120,118,112), (217,210,192), (168,72,48)
def load(p): return Image.open(p).convert("RGB")
def contain(im, w, h):
    s = min(w/im.width, h/im.height)
    return im.resize((max(1,int(im.width*s)), max(1,int(im.height*s))), Image.LANCZOS)
W, H = 1600, 1700
im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
d.text((W/2, 40), os.environ.get("TEA_TITLE","拱门方形铸铁壶 · P1 分段轮廓棱线 · 证据与四档对照"), font=f(32), fill=INK, anchor="mm")
d.text((W/2, 78), "图75 UV 线框 ＋ P0 标注重检 ＋ 四档单文件 ＋ 分区归因仪表 ｜ v3.1 独立阶梯分支", font=f(16), fill=INK2, anchor="mm")
items = [
    ("图75 · 拱门方形铸铁壶三视图", os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")),
    ("P0 · 6 条尺寸线重检（FAIL）", os.path.join(A, "铸铁壶_标注重检图.png")),
    ("① 三维实体（分件着色）", os.path.join(SHOTS, "shot_solid.png")),
    ("② 线稿三视", os.path.join(SHOTS, "shot_wire.png")),
    ("③ 完整拓扑四视图", os.path.join(SHOTS, "shot_topo4.png")),
    ("矢量四视图主交付 PNG", os.path.join(A, os.environ.get("TEA_PNG","铸铁壶_完整拓扑线框四视图.png"))),
    ("④ 线稿三维 · 可旋转", os.path.join(SHOTS, "shot_wire3d.png")),
    ("④ 拖拽旋转后（Δyaw 1.44）", os.path.join(SHOTS, "shot_rotated.png")),
    ("P 参考衬底叠加目检", os.path.join(SHOTS, "shot_ref.png")),
]
for i, (name, p) in enumerate(items):
    x = 20+(i % 3)*525; y = 120+(i//3)*420
    d.rectangle([x, y, x+505, y+395], outline=LINE, width=1)
    d.text((x+252, y+18), name, font=f(17), fill=INK, anchor="mm")
    pic = contain(load(p), 475, 345)
    im.paste(pic, (x+(505-pic.width)//2, y+38+(345-pic.height)//2))
d.text((60, 1400), os.environ.get("TEA_SUB","P1 · 逐行实测、分区归因与工程判据"), font=f(21), fill=ACC)
rows = [
    "V13 分段轮廓近似棱线：削角方形 8 段 × 8 等分 = 64 点/环，24 环半宽由逐行实测 ±10 行窗口中位数稳健插值",
    "14 项读数：直壁宽 464 px ｜ 肩 485 px｜壶身高 368 px ｜ 削角 0.33728 ｜ 竖向棱线簇 [54,125,432.5,515.5]",
    "4 分件 / 5 封闭子壳：壶身 1538 v · 壶盖 316 v(χ4) · 壶嘴 170 v · 提梁 770 v；Σχ 10 · 边界 0 · 零面积 0",
    "网格 "+str(G["V"])+" v / "+str(G["F"])+" f / "+str(G["E"])+" e ｜ 自检 "+str(G["selfcheck"]["pass_n"])+"/"+str(G["selfcheck"]["check_n"])
      +" ｜ 矢量四视 "+str(4*G["E"])+" 线段（纯 path 零外链）",
    "P0 标注一致性 FAIL（冲突 0.52816）｜ 双证据层 NOT_COMPARABLE（ROI 错配假读数 1.78776 已撤出）",
    "分区归因 "+AT["verdict"]+" "+str(AT["pass_n"])+"/"+str(AT["check_n"])
      +"（壶身 27.11 / 提梁 65.46 / 壶嘴 19.12 / 盖钮 15.03 px p95，阈值 12 预注册，FAIL 如实留）",
    "单变量候选 "+str(CD["n"])+" 个：提梁拱 "+str(CD["decision"]["baseline"]["p95"])+"→"+str(CD["decision"]["best"]["p95"])
      +" px，仍超阈值 → 否决替换，成品网格不动",
    "判据 "+str(E["pass_n"])+"/"+str(E["check_n"])+" ｜ 四档零外链 1.66 MB ｜ 移动端 390 宽无溢出 · 控制台零报错 ｜ 不得标复刻完成",
]
for i, t in enumerate(rows): d.text((60, 1432+i*29), "· "+t, font=f(15), fill=INK if i == 0 else INK2)
OUT = os.path.join(A, os.environ.get("TEA_BOARD","铸铁壶_P1对照板.png")); im.save(OUT, "PNG", optimize=True)
print("TEA75_BOARD", OUT, os.path.getsize(OUT), "bytes")
