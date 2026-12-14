# -*- coding: utf-8 -*-
"""在原三视图线稿上叠加：盖子零件细节 + 盖与壶体的装配匹配细节。"""
from PIL import Image, ImageDraw, ImageFont, ImageChops
import math

SRC = "/data/inputs/CMP_20261212070945777_1e9de57a.png"
OUT = "/data/workspace/盖子与壶体匹配详图.png"
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"

im = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(im)
INK = (72, 70, 66)
INK2 = (118, 114, 106)
GRID = (205, 201, 190)

def f(sz):
    return ImageFont.truetype(FONT, sz)

def text(cx, cy, s, size=18, anchor="mm", color=INK):
    d.text((cx, cy), s, font=f(size), fill=color, anchor=anchor)

def tw(s, size=18):
    b = d.textbbox((0, 0), s, font=f(size))
    return b[2] - b[0]

def line(pts, width=1, color=INK):
    d.line(pts, fill=color, width=width, joint="curve")

def dot(p, r=2.6):
    d.ellipse([p[0]-r, p[1]-r, p[0]+r, p[1]+r], fill=INK)

def ball(cx, cy, s, r=14, color=INK):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=color, width=1)
    text(cx, cy-1, str(s), 16, color=color)

def num_ball(cx, cy, n, r=13):
    ball(cx, cy, n, r)

def leader(ball_pt, target, via=None, r=13):
    bx, by = ball_pt
    pts = [(bx, by)] + ([via] if via else []) + [target]
    nx, ny = pts[1]
    ang = math.atan2(ny-by, nx-bx)
    start = (bx + r*math.cos(ang), by + r*math.sin(ang))
    line([start] + pts[1:], 1)
    dot(target)

def tag(target, label, lx, ly):
    """文字端经直线连到部件，末端实心点。"""
    line([(lx, ly), target], 1)
    dot(target)
    text(lx, ly-10, label, 15, anchor="lm", color=INK2)

def dashed_circle(cx, cy, r, dash=9, gap=7, color=INK2, width=1):
    circ = 2*math.pi*r
    n = max(12, int(circ/(dash+gap)))
    step = 360/n
    for i in range(n):
        a0 = i*step
        a1 = a0 + step*dash/(dash+gap)
        d.arc([cx-r, cy-r, cx+r, cy+r], a0, a1, fill=color, width=width)

def arrow_h(x, y, direction, size=6):
    pts = [(x, y), (x-size, y-size/2), (x-size, y+size/2)] if direction > 0 else \
          [(x, y), (x+size, y-size/2), (x+size, y+size/2)]
    d.polygon(pts, fill=INK)

def arrow_v(x, y, direction, size=6):
    pts = [(x, y), (x-size/2, y-size), (x+size/2, y-size)] if direction > 0 else \
          [(x, y), (x-size/2, y+size), (x+size/2, y+size)]
    d.polygon(pts, fill=INK)

def dim_h(x1, x2, y, label, ext=None, size=15, color=INK):
    if ext:
        for ex, ey in ext:
            line([(ex, ey), (ex, y+7)], 1, color)
    cx = (x1+x2)/2
    half = tw(label, size)/2 + 7
    line([(x1, y), (cx-half, y)], 1, color)
    line([(cx+half, y), (x2, y)], 1, color)
    arrow_h(x1, y, 1); arrow_h(x2, y, -1)
    text(cx, y-10, label, size, color=color)

def dim_v(y1, y2, x, label, ext=None, size=15, color=INK):
    if ext:
        for ex, ey in ext:
            line([(ex, ey), (x+7, ey)], 1, color)
    cy = (y1+y2)/2
    half = size*len(label)/2 + 7
    line([(x, y1), (x, cy-half)], 1, color)
    line([(x, cy+half), (x, y2)], 1, color)
    arrow_v(x, y1, 1); arrow_v(x, y2, -1)
    for i, ch in enumerate(label):
        text(x, cy - (len(label)-1)*size/2 + i*size - 9, ch, size, color=color)

def hatch(polys, spacing=9, color=(160, 156, 148)):
    """给闭合多边形填充 45° 剖面线。"""
    global d
    mask = Image.new("L", im.size, 0)
    md = ImageDraw.Draw(mask)
    for p in polys:
        md.polygon(p, fill=255)
    lines = Image.new("L", im.size, 0)
    ld = ImageDraw.Draw(lines)
    W, H = im.size
    for k in range(-H, W, spacing):
        ld.line([(k, 0), (k+H, H)], fill=255, width=1)
    alpha = ImageChops.multiply(mask, lines)
    im.paste(Image.new("RGB", im.size, color), (0, 0), alpha)
    d = ImageDraw.Draw(im)

# ===================== 一、三视图上的盖部索引 =====================
# 正视图：⑥盖、⑦盖钮 + A 放大索引
num_ball(286, 244, 6)
leader((286, 244), (286, 330))
num_ball(392, 244, 7)
leader((392, 244), (386, 298))
dashed_circle(386, 352, 82)
ball(470, 278, "A", 14)

# 侧视图：B 放大索引 + 对称小孔 + 落座面 A
dashed_circle(1072, 352, 68)
ball(1150, 292, "B", 14)
tag((1112, 366), "对称小孔 ×2", 1200, 306)
tag((1000, 332), "A 落座面", 940, 300)

# 俯视图：C 放大索引 + 盖外缘引线
dashed_circle(728, 1116, 168)
ball(896, 962, "C", 14)
tag((840, 1030), "盖外缘 ⌀G", 930, 1000)

# ===================== 二、左栏：盖零件细节 =====================
LX = 64
text(LX, 920, "盖零件细节 · ⑥⑦", 22, anchor="lm")
line([(LX, 942), (462, 942)], 1)

# (a) C 盖面俯视放大
ccx, ccy = 196, 1026
d.ellipse([ccx-66, ccy-66, ccx+66, ccy+66], outline=INK, width=1)
dashed_circle(ccx, ccy, 50, color=INK2)
d.ellipse([ccx-13, ccy-13, ccx+13, ccy+13], outline=INK, width=1)
d.ellipse([ccx-7, ccy-7, ccx+7, ccy+7], outline=INK2, width=1)
for px, py in [(166, 1000), (226, 1000)]:
    d.ellipse([px-4, py-4, px+4, py+4], outline=INK, width=1)
line([(ccx, ccy-66), (ccx, ccy+66)], 1, GRID)
line([(ccx-66, ccy), (ccx+66, ccy)], 1, GRID)
tag((262, 1000), "⌀G 盖外径", 286, 984)
tag((246, 1026), "⌀g 止口外径", 286, 1014)
tag((209, 1026), "⌀d 钮径", 286, 1044)
tag((166, 1000), "对称小孔 ×2", 286, 1074)
text(LX, 1102, "C 盖面俯视放大（示意）", 16, anchor="lm", color=INK2)

# (b) D 盖钮连接剖面
gby = 1190
hatch([[(100, gby), (290, gby), (290, gby+12), (100, gby+12)],
       [(186, 1176), (206, 1176), (206, gby), (186, gby)]])
d.rectangle([100, gby, 290, gby+12], outline=INK, width=1)
d.rectangle([186, 1176, 206, gby], outline=INK, width=1)
hatch([[(178, 1158), (214, 1158), (214, 1176), (178, 1176)]])
d.ellipse([178, 1140, 214, 1176], outline=INK, width=1)
dim_v(1140, gby, 320, "h₁", size=15)
tag((214, 1158), "⌀d 球径", 336, 1150)
text(LX, 1226, "D 盖钮连接剖面 · 一体铸 / 螺纹待定", 16, anchor="lm", color=INK2)

# (c) E 盖沿止口剖面（半剖，右侧）
hatch([[(100, 1268), (300, 1268), (300, 1282), (100, 1282)],
       [(270, 1282), (300, 1282), (300, 1326), (270, 1326)]])
d.rectangle([100, 1268, 300, 1282], outline=INK, width=1)
d.rectangle([270, 1282, 300, 1326], outline=INK, width=1)
line([(100, 1282), (270, 1282)], 1, INK)   # 落座面 A
dim_v(1268, 1282, 88, "t₁", size=15)
dim_v(1282, 1326, 330, "h", size=15)
tag((300, 1305), "⌀g 止口外径", 352, 1296)
text(LX, 1362, "E 盖沿止口剖面 · 半剖（落座面 A）", 16, anchor="lm", color=INK2)
line([(LX, 1382), (462, 1382)], 1, GRID)
text(LX, 1406, "注：未注尺寸按实物取样；铸铁件留拔模斜度", 15, anchor="lm", color=INK2)

# ===================== 三、右栏：盖 ↔ 壶 匹配 =====================
RX = 1036
text(RX, 920, "盖 ↔ 壶口 匹配 · 剖面 B", 22, anchor="lm")
line([(RX, 942), (1400, 942)], 1)

# 壶口沿 + 盖顶板 + 盖止口（剖面）
hatch([[(1148, 1020), (1172, 1020), (1172, 1090), (1148, 1090)],
       [(1268, 1020), (1292, 1020), (1292, 1090), (1268, 1090)],
       [(1140, 1004), (1300, 1004), (1300, 1020), (1140, 1020)],
       [(1176, 1020), (1264, 1020), (1264, 1064), (1176, 1064)]])
d.rectangle([1148, 1020, 1172, 1090], outline=INK, width=1)
d.rectangle([1268, 1020, 1292, 1090], outline=INK, width=1)
d.rectangle([1140, 1004, 1300, 1020], outline=INK, width=1)
d.rectangle([1176, 1020, 1264, 1064], outline=INK, width=1)
line([(1140, 1020), (1148, 1020)], 1, INK)
line([(1292, 1020), (1300, 1020)], 1, INK)

dim_h(1140, 1300, 976, "⌀G 盖外径", ext=[(1140, 1004), (1300, 1004)])
dim_h(1176, 1264, 1112, "⌀g 止口外径", ext=[(1176, 1064), (1264, 1064)])
dim_h(1172, 1268, 1150, "⌀K 口内径", ext=[(1172, 1090), (1268, 1090)])
dim_v(1020, 1064, 1352, "h")
tag((1266, 1042), "c 单边间隙", 1304, 1076)
tag((1155, 1020), "A 落座面", 1044, 1000)

# 配合关系表
line([(RX, 1184), (1400, 1184)], 1)
cols = [RX, 1176, 1300]
for x, h in zip(cols, ["配合副", "配合性质", "控制量"]):
    text(x, 1200, h, 15, anchor="lm", color=INK2)
line([(RX, 1214), (1400, 1214)], 1)
rows = [
    ("⑥止口 ↔ ④口沿", "间隙配合", "单边 c"),
    ("⑦盖钮 ↔ ⑥盖面", "一体铸 / 螺纹", "待定"),
    ("③挂环 ↔ ⑧提耳", "环扣摆动", "环径 > 孔径"),
    ("⑤壶嘴 ↔ ④壶身", "铸接贯通", "内孔连续"),
]
for i, (a, b, c) in enumerate(rows):
    y = 1238 + i*38
    text(cols[0], y, a, 14, anchor="lm")
    text(cols[1], y, b, 14, anchor="lm", color=INK2)
    text(cols[2], y, c, 14, anchor="lm", color=INK2)
    if i < 3:
        line([(RX, y+19), (1400, y+19)], 1, GRID)
line([(RX, 1392), (1400, 1392)], 1)
text(RX, 1414, "注：c、h 按实物取样；铸铁收缩与变形留余量", 15, anchor="lm", color=INK2)

im.save(OUT, "PNG")
print("saved", OUT, im.size)
