# -*- coding: utf-8 -*-
"""四张参考图 ↔ 本轮新版：形制差别对照板 + 壶嘴详图 + 十态预览。"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, REF_IMG, SHOTS, font_path, ensure_dirs
import json
G = json.load(open(str(ASSETS / "geom.json")))

ensure_dirs()
FONT = font_path()
def f(s): return ImageFont.truetype(FONT, s)

REF_BLACK = str(REF_IMG / "CMP_20261212065456825_4d7c5e68.png")
REF_WIRE  = str(REF_IMG / "CMP_20261212072524103_633e01ee.png")
REF_WHITE = str(REF_IMG / "CMP_20261212072523403_b3e82d30.png")
NEW_PNG   = str(ASSETS / "般若自在烧壶_拓扑线框三视图.png")
SHOT_DIR  = str(SHOTS)
OUT_CMP   = str(ASSETS / "般若自在烧壶_形制差别对照板.png")
OUT_SPOUT = str(ASSETS / "般若自在烧壶_壶嘴交界详图.png")
OUT_FIVE  = str(ASSETS / "般若自在烧壶_十态预览.png")

BG = (248, 245, 236); INK = (51, 50, 47); INK2 = (120, 118, 112)
LINE = (214, 208, 194); ACC = (168, 72, 48); GREEN = (58, 110, 92)

def load(p): return Image.open(p).convert("RGB")

def contain(im, bw, bh):
    w, h = im.size
    sc = min(bw/w, bh/h)
    nw, nh = max(1, int(w*sc)), max(1, int(h*sc))
    return im.resize((nw, nh), Image.LANCZOS), ((bw-nw)//2, (bh-nh)//2)

# ===================== 1) 形制差别对照板 =====================
W, H = 1600, 1420
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)

d.text((W/2, 40), "般若自在烧壶 · 四图形制差别对照", font=f(34), fill=INK, anchor="mm")
d.text((W/2, 82), "左：参考图（素坯黑陶 / 拓扑线框 / 德化白俯视）　｜　右：本轮按逐行实测校准后的同一封闭网格（图22 工程详图用于盖面细节）",
       font=f(15), fill=INK2, anchor="mm")
d.line([(50, 108), (W-50, 108)], fill=LINE, width=1)

d.text((410, 132), "参考（用户四图）", font=f(18), fill=INK, anchor="mm")
d.text((1190, 132), "本轮校准后", font=f(18), fill=ACC, anchor="mm")

rows = [
    ("① 正视 · 形与明暗面",
     load(REF_BLACK).crop((100, 20, 700, 730)),
     load(SHOT_DIR + "/shot_solid.png").crop((400, 120, 1010, 745))),
    ("② 正视 · 拓扑线框",
     load(REF_WIRE).crop((100, 20, 700, 730)),
     load(NEW_PNG).crop((140, 170, 660, 700))),
    ("③ 俯视 · 结构",
     load(REF_WHITE).crop((430, 860, 1050, 1420)),
     load(NEW_PNG).crop((140, 880, 660, 1400))),
]
y0 = 152
for i, (label, a, b) in enumerate(rows):
    yy = y0 + i*330
    d.text((60, yy+12), label, font=f(17), fill=INK, anchor="lm")
    for xx, src in ((40, a), (820, b)):
        d.rectangle([xx, yy+30, xx+740, yy+316], outline=LINE, width=1)
        pic, (ox, oy) = contain(src, 736, 280)
        im.paste(pic, (xx+2+ox, yy+32+oy))
    d.line([(790, yy+40), (810, yy+40)], fill=ACC, width=2)

d.line([(50, 1150), (W-50, 1150)], fill=LINE, width=1)
d.text((60, 1176), "✓ 已按逐行实测修正（10 条）", font=f(19), fill=GREEN, anchor="lm")
fixed = [
    "宽高比 1.000 → 1.296　原稿 467/360 = 1.297",
    "盖 / 口：圆角方 → 正圆 直径 0.724　俯视同心圆",
    "直壁：回转体 → 削角八方 8 主棱　正视两条竖棱",
    "斜肩：连续曲面 → 8 片 loft 收向圆口　网格放射收敛",
    "壶嘴：扁楔 → 严格圆锥台（轴 28° / 半锥角 25°）　正截小圆口 + 腋线弧",
    "线框：均匀环向 → 按棱分段 + 空心顶点 + 俯视 8 放射线",
    "侧视：误画壶嘴 → 按原稿隐藏被壶身遮挡部分",
    "实体着色：按面法向分三级明暗，前平面 / 斜面 / 侧平面可辨",
    "四角圆角 0.095 → 0.120，提梁改平顶拱、螺旋切线数值差分",
    "俯视补肩面凹线 + 对称小孔 ×2（图22 C 放大图，叠加层）",
]
for i, t in enumerate(fixed):
    d.text((70, 1202 + i*19), t, font=f(14), fill=INK, anchor="lm")

d.text((820, 1176), "· 仍如实存在的差别（4 条）", font=f(19), fill=ACC, anchor="lm")
remain = [
    "渲染态为软光栅近似：釉色 / 笔意 / 纸纹 / 柔光阴影不逐条复刻",
    "原稿三格非等比（s 离散 8.03%）；已量化标定，accuracy95 17–26 px 仍 FAIL",
    "端口按圆锥正截小圆口；原稿俯视正圆 / 正视 45° 斜线为手绘示意，严格正交下二者不能同时成立",
    "三视出图为带视口框的等比留白构图，与原稿满幅排布不同（版式）",
]
for i, t in enumerate(remain):
    d.text((830, 1206 + i*23), t, font=f(14), fill=INK2, anchor="lm")

d.line([(50, 1392), (W-50, 1392)], fill=LINE, width=1)
d.text((60, 1408), "构建自检 48/48 ｜ 页面运行时 52/52 ｜ 骨架 PASS 9/9 ｜ 999 协议 PARTIAL ｜ 9999 协议 PARTIAL 33/44（75.0%）｜ 球面 PARTIAL 6/7 ｜ 纹饰 v2.1 PASS 7/7 ｜ ⑨ 三款 / 自创款 PASS 11/11 ｜ 帧回读 PASS 10/10 ｜ 闸门 PASS 10/10 ｜ 形制判据 16/29 PASS ｜ 7838 v / 7920 f ｜ 边界边 0",
       font=f(14), fill=INK, anchor="lm")
d.text((W-60, 1408), "单文件 · 零外链 · 断网可开 ｜ 非工程开模图", font=f(14), fill=INK2, anchor="rm")
im.save(OUT_CMP, "PNG")
print("CMP", OUT_CMP, im.size)

# ===================== 2) 壶嘴交界详图（裁掉浏览器页眉页脚） =====================
sp = load(SHOT_DIR + "/shot_spout.png").crop((0, 58, 1440, 862))
sp.save(OUT_SPOUT, "PNG")
print("SPOUT", OUT_SPOUT, sp.size)

# ===================== 3) 十态预览 =====================
items = [("solid", "① 三维实体"), ("wire", "② 拓扑线框"), ("views", "③ 正交三视"),
         ("back", "④ 反投影校验"), ("spout", "⑤ 壶嘴交界"), ("audit", "⑥ 复刻审计"),
         ("handle", "⑦ 莲花提梁"), ("fusion", "⑧ 融合互证"),
         ("handles", "⑨ 手提把三款"), ("topology", "⑩ 全器拓扑")]
CW, CH = 720, 430
out = Image.new("RGB", (CW*2, CH*6), BG)
d2 = ImageDraw.Draw(out)
for i, (k, label) in enumerate(items):
    pic = load(SHOT_DIR + "/shot_" + k + ".png").resize((CW, CH-34), Image.LANCZOS)
    x, y = (i % 2)*CW, (i // 2)*CH
    out.paste(pic, (x, y+34))
    d2.rectangle([x, y, x+CW, y+34], fill=BG)
    d2.text((x+16, y+17), label, font=f(18), fill=INK, anchor="lm")
    d2.line([(x, y+33), (x+CW, y+33)], fill=LINE, width=1)

x, y = 0, 5*CH
d2.rectangle([x, y, x+CW*2, y+CH], fill=BG)
d2.text((x+30, y+36), "v1.1 · 四图形制校准 + 专家方案升级", font=f(22), fill=INK, anchor="lm")
lines = [
    "v2.4 手把复刻：新六视图 15 项 R2 读数",
    "  鳞片叠压叶 / 3 层莲花 / 扁鼓双唇环 / 圆口沿",
    "⑩ 全器拓扑：用户给的图41/图40 + 三层拓扑 + A/B 比对",
    "  拓扑 PARTIAL 13/14 · 图编辑距离 7 · cycle rank 0→1",
    "⑨ 手提把三款：原两款保留 + 自创款可隐藏",
    "  自创「尚象棱提梁」正 8 边截面 / 8 段折拱 / 平握段",
    "宽高比 1.000 → 1.296（原稿 1.297）",
    "盖 / 口 圆角方 → 正圆，俯视同心圆",
    "直壁 回转体 → 削角八方 8 主棱",
    "斜肩 曲面 → 8 片 loft 收向圆口",
    "壶嘴 扁楔 → 严格圆锥台 + 正截小圆口",
    "全 7 环同一圆锥直母线 · 母线残差 0",
    "线框 按棱分段 + 空心顶点 + 8 放射线",
    "侧视 按原稿隐藏被遮挡的壶嘴",
    "收尾：分面明暗 / 大圆角 / 平顶提梁 / 肩面凹线",
    "自检 构建 48/48 · 页面运行时 52/52",
    "骨架审核 PASS 9/9 · 零面积面 0 · 漂移 0",
    "形制判据 16/29 PASS（FAIL 项如实外显）",
    "球面升维 108 帧 · 扰动候选 3/3 否决",
    "纹饰 v2.1：占手把 0.5000 · 对称居中 · 缩比 0.5",
    "跨仓互补：帧回读 10/10 · 内核契约 10/10",
    "  登记册 26 步 · 发布闸门 10/10",
    "6 引擎 + 1 仲裁 · 9999 PARTIAL 33/44",
    "  360° 36 帧 · 留一 p95 6.17% · 最坏 90°",
    "  饱满度 凸包比 0.577 · 精确自交 4574 对",
    "999 冻结协议 PARTIAL 6/9 · 99.9% 未达",
    "  旧 100% 为聚合口径 · dev 93.188% / blind 75.737%",
    "  40 笔 S/V/G/C 分类 · 逐笔断笔 3 · 争议另库 13 笔",
    "几何误差 6 分量 · 形状残差缺口 47.119 pt · 99.9% 不可达",
    "逐笔复刻度 100%（聚合口径）· 40 笔矢量转录",
    "几何网格贴合 22.878%（纹饰缩比后；v1.4 最优 52.663%）",
    "⑥ 复刻审计：标定 / 分区归因 / 规格层 / 硬边界",
    "⑦ 莲花提梁：逐笔对照 + 复刻度仪表（v1.4）",
    "⑧ 融合互证：360 环带 + 7×7 矩阵 + 饱满度（v1.8）",
    "⑨ 手提把三款：丙 尚象棱提梁（自创 D 级）",
    f"{G['V']} v / {G['F']} f · 边界边 0 · 四边面 {round(100*G['QUAD']/G['F'],3)}%",
]
for i, t in enumerate(lines):
    d2.text((x+30 + (i//7)*CW, y+68 + (i%7)*46), t, font=f(14), fill=(90, 88, 82), anchor="lm")
d2.line([(x+30, y+CH-46), (x+CW-30, y+CH-46)], fill=LINE, width=1)
d2.text((x+30, y+CH-24), "单文件 · 零外链 · 断网可开 · 非工程开模图",
        font=f(13), fill=INK2, anchor="lm")
d2.line([(CW, 0), (CW, CH*4)], fill=LINE, width=1)
for r in (CH, 2*CH, 3*CH, 4*CH):
    d2.line([(0, r), (CW*2, r)], fill=LINE, width=1)
out.save(OUT_FIVE, "PNG")
print("FIVE", OUT_FIVE, out.size)
