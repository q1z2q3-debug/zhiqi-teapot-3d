# -*- coding: utf-8 -*-
"""在烧壶三视图线稿上精确叠加分件序号、尺寸标注、剖面详图与分件明细。"""
from PIL import Image, ImageDraw, ImageFont
import math

SRC = "/data/inputs/CMP_20261212070945777_1e9de57a.png"
OUT = "/data/workspace/烧壶分件工程总图.png"
FONT = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"

im = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(im)
INK = (72, 70, 66)
INK2 = (105, 102, 96)
GRID = (205, 201, 190)

def f(sz):
    return ImageFont.truetype(FONT, sz)

def text(cx, cy, s, size=20, anchor="mm", color=INK):
    d.text((cx, cy), s, font=f(size), fill=color, anchor=anchor)

def tw(s, size=20):
    b = d.textbbox((0, 0), s, font=f(size))
    return b[2] - b[0]

def line(pts, width=1, color=INK):
    d.line(pts, fill=color, width=width, joint="curve")

def dot(p, r=2.6):
    d.ellipse([p[0]-r, p[1]-r, p[0]+r, p[1]+r], fill=INK)

def num_ball(cx, cy, n, r=13):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], outline=INK, width=1)
    text(cx, cy-1, str(n), 16)

def leader(ball, target, via=None, r=13):
    bx, by = ball
    pts = [(bx, by)] + ([via] if via else []) + [target]
    nx, ny = pts[1]
    ang = math.atan2(ny-by, nx-bx)
    start = (bx + r*math.cos(ang), by + r*math.sin(ang))
    line([start] + pts[1:], 1)
    dot(target)

def arrow_h(x, y, direction, size=6):
    pts = [(x, y), (x-size, y-size/2), (x-size, y+size/2)] if direction > 0 else \
          [(x, y), (x+size, y-size/2), (x+size, y+size/2)]
    d.polygon(pts, fill=INK)

def arrow_v(x, y, direction, size=6):
    pts = [(x, y), (x-size/2, y-size), (x+size/2, y-size)] if direction > 0 else \
          [(x, y), (x-size/2, y+size), (x+size/2, y+size)]
    d.polygon(pts, fill=INK)

def dim_h(x1, x2, y, label, ext=None, size=19):
    if ext:
        for ex, ey in ext:
            line([(ex, ey), (ex, y+8)], 1)
    cx = (x1+x2)/2
    half = tw(label, size)/2 + 8
    line([(x1, y), (cx-half, y)], 1)
    line([(cx+half, y), (x2, y)], 1)
    arrow_h(x1, y, 1); arrow_h(x2, y, -1)
    text(cx, y-11, label, size)

def dim_v(y1, y2, x, label, ext=None, size=19):
    if ext:
        for ex, ey in ext:
            line([(ex, ey), (x+8, ey)], 1)
    cy = (y1+y2)/2
    half = size*len(label)/2 + 8
    line([(x, y1), (x, cy-half)], 1)
    line([(x, cy+half), (x, y2)], 1)
    arrow_v(x, y1, 1); arrow_v(x, y2, -1)
    for i, ch in enumerate(label):
        text(x, cy - (len(label)-1)*size/2 + i*size - 10, ch, size)

# ===== 一、正视图：提梁系统 =====
num_ball(96, 112, 2)
leader((96, 112), (272, 96), via=(180, 96))           # ② 拱顶藤编缠绕段

num_ball(672, 96, 1)
leader((672, 96), (580, 168), via=(624, 130))         # ① 弧形金属提梁

num_ball(672, 292, 3)
leader((672, 292), (592, 344), via=(636, 320))        # ③ 提耳挂环

# ===== 二、正视图：壶体系统 =====
num_ball(300, 246, 6)
leader((300, 246), (300, 330))                        # ⑥ 壶盖平顶板

num_ball(392, 246, 7)
leader((392, 246), (386, 298))                        # ⑦ 盖顶圆珠钮

num_ball(712, 404, 5)
leader((712, 404), (660, 430), via=(688, 408))        # ⑤ 壶嘴

num_ball(712, 476, 8)
leader((712, 476), (598, 372), via=(660, 452))        # ⑧ 壶身侧提耳

num_ball(712, 596, 4)
leader((712, 596), (612, 596), via=(660, 596))        # ④ 壶身本体

# ===== 三、尺寸标注 =====
dim_h(158, 612, 742, "身宽", ext=[(158, 692), (612, 692)])
dim_h(872, 1272, 742, "身深", ext=[(872, 692), (1272, 692)])
dim_v(332, 692, 772, "总高", ext=[(510, 332), (612, 692)])
dim_v(332, 410, 838, "肩高", ext=[(960, 332), (872, 410)])

# ===== 四、俯视图补充标注 =====
num_ball(586, 992, 2)
leader((586, 992), (620, 1086), via=(586, 1040))

num_ball(1006, 1032, 5)
leader((1006, 1032), (1032, 1106), via=(1032, 1052))

num_ball(566, 1246, 8)
leader((566, 1246), (528, 1090), via=(528, 1190))

num_ball(898, 1302, 4)
leader((898, 1302), (908, 1252), via=(918, 1272))

# ===== 五、左侧留白：分件明细 =====
MX = 72
text(MX, 934, "分件明细", 24, anchor="lm")
line([(MX, 956), (452, 956)], 1)
rows = [
    ("①", "提梁本体", "锻铁圆线", "1"),
    ("②", "藤编握把", "藤皮缠绕", "1"),
    ("③", "提耳挂环", "锻铁", "2"),
    ("④", "壶身本体", "铸铁", "1"),
    ("⑤", "壶嘴", "铸铁", "1"),
    ("⑥", "壶盖", "铸铁", "1"),
    ("⑦", "盖钮", "铸铁", "1"),
    ("⑧", "提耳", "铸铁", "2"),
]
for i, (n, name, mat, qty) in enumerate(rows):
    y = 990 + i*44
    text(MX+10, y, n, 19, anchor="lm")
    text(MX+44, y, name, 19, anchor="lm")
    text(MX+232, y, mat, 18, anchor="lm", color=INK2)
    text(MX+352, y, qty, 19, anchor="lm")
    if i < len(rows)-1:
        line([(MX, y+22), (440, y+22)], 1, color=GRID)
text(MX, 1362, "注：未注尺寸按实物取样", 16, anchor="lm", color=INK2)

# ===== 六、右侧留白：剖面详图 =====
RX = 1092
text(RX, 912, "提梁 / 壶体剖面详图", 22, anchor="lm")
line([(RX, 932), (1392, 932)], 1)

# (a) 藤编握把横剖
cx, cy = RX+44, 1000
d.ellipse([cx-30, cy-30, cx+30, cy+30], outline=INK, width=1)
d.ellipse([cx-19, cy-19, cx+19, cy+19], outline=INK, width=1)
d.ellipse([cx-9, cy-9, cx+9, cy+9], outline=INK, width=1)
text(cx, cy+44, "②藤皮 / ①金属芯", 16)
line([(cx-30, cy-42), (cx+30, cy-42)], 1)
arrow_h(cx-30, cy-42, 1, 5); arrow_h(cx+30, cy-42, -1, 5)
text(cx, cy-56, "缠绕节距 p", 16)

# (b) 壶身转角横剖
bx, by = RX+210, 1000
d.rounded_rectangle([bx-32, by-32, bx+32, by+32], radius=12, outline=INK, width=1)
d.rounded_rectangle([bx-25, by-25, bx+25, by+25], radius=9, outline=INK2, width=1)
line([(bx+32, by), (bx+52, by)], 1)
text(bx+56, by, "t 壁厚", 16, anchor="lm")
text(bx, by+48, "④壶身圆角横剖", 16)

# (c) 壶嘴纵剖
sx, sy = RX+20, 1112
outer = [(sx, sy-18), (sx+118, sy-9), (sx+132, sy-2), (sx+132, sy+2),
         (sx+118, sy+9), (sx, sy+18)]
d.line(outer + [outer[0]], fill=INK, width=1)
inner = [(sx, sy-8), (sx+118, sy-4), (sx+132, sy-1),
         (sx+132, sy+1), (sx+118, sy+4), (sx, sy+8)]
d.line(inner + [inner[0]], fill=INK2, width=1)
dim_h(sx, sx+132, sy-38, "嘴伸 L", size=16)
text(sx+66, sy+34, "内孔贯通", 16)
text(sx+150, sy, "口径 d", 16, anchor="lm")
text(sx+66, sy+58, "⑤壶嘴纵剖 · 出水口", 16)

# (d) 盖与口沿扣合剖面
gx, gy = RX+20, 1244
d.line([(gx, gy+22), (gx, gy-6), (gx+18, gy-6), (gx+18, gy+6),
        (gx+34, gy+6), (gx+34, gy-20), (gx+96, gy-20), (gx+96, gy+6),
        (gx+116, gy+6), (gx+116, gy+22)], fill=INK, width=1)
text(gx+58, gy-34, "⑥盖沿止口", 16)
text(gx+58, gy+40, "盖 / 口沿扣合剖面", 16)

# (e) 提耳挂环示意
hx, hy = RX+250, 1196
d.ellipse([hx-22, hy-22, hx+22, hy+22], outline=INK, width=1)
d.ellipse([hx-11, hy-11, hx+11, hy+11], outline=INK, width=1)
text(hx, hy+38, "③ / ⑧", 16)

im.save(OUT, "PNG")
print("saved", OUT, im.size)
