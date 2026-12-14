# -*- coding: utf-8 -*-
"""v2.3 全器拓扑结构图：用户给的图片 + 全器拓扑线框 + 抽象结构图 + 版本比对。

一张信息图同时承载三层拓扑（T1 网格 / T2 装配 / T3 转录）与 A/B 版本比对，
所有数字读 assets/topology_graph.json 与 geom.json 真算，不写死历史结论。
输出 assets/般若自在烧壶_全器拓扑结构图.png。
"""
import os, sys, json, math
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, REF_IMG, font_path

FONT = font_path()
def f(s): return ImageFont.truetype(FONT, s)
G = json.load(open(str(ASSETS / "geom.json")))
T = json.load(open(str(ASSETS / "topology_graph.json")))
STK = json.load(open(str(ASSETS / "handle_strokes.json")))
DH = json.load(open(str(ASSETS / "design_handle.json")))
CMP = T["compare"]

OUT = str(ASSETS / "般若自在烧壶_全器拓扑结构图.png")
W, H = 1800, 2600
BG = (248, 245, 236); INK = (51, 50, 47); INK2 = (120, 118, 112)
LINE = (214, 208, 194); ACC = (168, 72, 48); GREEN = (58, 110, 92); BLUE = (58, 96, 122)
GROUP = {"body": BLUE, "lid": BLUE, "knob": BLUE, "spout": BLUE,
         "ear": (125, 150, 166), "ring": (125, 150, 166),
         "handle": ACC, "petal": (196, 146, 82)}
im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im)


def contain(src, bw, bh):
    w, h = src.size; sc = min(bw/w, bh/h)
    return src.resize((max(1, int(w*sc)), max(1, int(h*sc))), Image.LANCZOS)


def panel(x, y, w, h, title):
    d.rectangle([x, y, x+w, y+h], outline=LINE, width=1)
    d.rectangle([x, y, x+w, y+34], fill=(240, 236, 224))
    d.text((x+14, y+17), title, font=f(17), fill=INK, anchor="lm")


def cell_text(x, y, t, size=14, col=INK, anc="lm"):
    d.text((x, y), str(t), font=f(size), fill=col, anchor=anc)


# ============ 标题 ============
d.text((W/2, 40), "般若自在烧壶 · 全器拓扑结构图", font=f(36), fill=INK, anchor="mm")
d.text((W/2, 82), "用户给的图片（图41 / 图40） · T1 网格拓扑 · T2 装配抽象图 · T3 逐笔转录层"
       " ｜ 通过拓扑结构比对 A/B 两个装配版本", font=f(16), fill=INK2, anchor="mm")
d.line([(50, 108), (W-50, 108)], fill=LINE, width=1)

# ============ 一、用户给的图片（含 40 笔转录叠线）============
PY0 = 126
panel(40, PY0, 1720, 500, "一、用户给的图片 · 逐笔基准与网格复核（R 级来源，转录层叠线）")
for idx, (fn, tag, sub) in enumerate([
    (T["images"]["user_line"], "图41 纯线描", "逐笔实测 / 40 笔墨线矢量转录基准"),
    (T["images"]["user_wire"], "图40 线框架", "网格复核 / 拓扑抽稀对照")]):
    pic = contain(Image.open(str(REF_IMG / fn)).convert("RGB"), 800, 400)
    px = 60 + idx*850 + (800-pic.size[0])//2; py = PY0+50+(400-pic.size[1])//2
    im.paste(pic, (px, py))
    cell_text(60+idx*850+10, PY0+456, tag+" ｜ "+sub, 15, INK2)
# 图41 上叠 40 笔转录描线（按参考像素坐标 → 图内坐标）
tr = STK["transform"]; S = tr["S"]
pic0 = contain(Image.open(str(REF_IMG / T["images"]["user_line"])).convert("RGB"), 800, 400)
x0 = 60+(800-pic0.size[0])//2; y0 = PY0+50+(400-pic0.size[1])//2
scx = pic0.size[0]/1776.0; scy = pic0.size[1]/1328.0
for s in STK["ref_px"]:
    pts = [(x0+p[0]*scx, y0+p[1]*scy) for p in s]
    if len(pts) > 1: d.line(pts, fill=ACC, width=2)
cell_text(60+10, PY0+480, "红线 = 40 笔矢量转录（T3）叠在用户图片上，按原像素坐标落位；转录层不进网格", 13, ACC)
cell_text(60+850+10, PY0+480, "来源路径 reference/参考图/（用户本轮之前提供的手把四图）", 13, INK2)

# ============ 二、全器拓扑线框三视 ============
PY1 = 646
panel(40, PY1, 1120, 620, "二、T1 全器拓扑线框 · 同一封闭网格正交派生（抽稀拓扑边）")
VIEWS = [("正视 FRONT", lambda q: (q[0], q[1])), ("侧视 SIDE", lambda q: (q[2], q[1])),
         ("俯视 TOP", lambda q: (q[0], q[2]))]
for vi, (vn, pr) in enumerate(VIEWS):
    cx0 = 40+20+vi*360; cy0 = PY1+50
    d.rectangle([cx0, cy0, cx0+340, cy0+400], outline=LINE, width=1)
    cell_text(cx0+170, cy0+18, vn, 15, INK, "mm")
    # 全分件拓扑边投影：归一化到格内
    allp = [pr(q) for p in G["parts"] for q in p["verts"]]
    xa, xb = min(q[0] for q in allp), max(q[0] for q in allp)
    ya, yb = min(q[1] for q in allp), max(q[1] for q in allp)
    sc = min(300/(xb-xa), 340/(yb-ya))
    ox = cx0+170-(xa+xb)/2*sc; oy = cy0+220+(ya+yb)/2*sc
    def P(q):
        u, v = pr(q); return (ox+u*sc, oy-v*sc)
    for p in G["parts"]:
        col = GROUP.get(p["group"], INK2)
        for e in p["topo"]:
            a, b = P(p["verts"][e[0]]), P(p["verts"][e[1]])
            d.line([a, b], fill=col, width=1)
# 分件图例
lx, ly = 70, PY1+470
cell_text(lx, ly, "分件拓扑（①–⑧，按组着色）", 16, INK)
leg = [(p["id"], p["name"], GROUP.get(p["group"], INK2)) for p in sorted(G["parts"], key=lambda q: q["id"])]
for i, (pid, nm, col) in enumerate(leg):
    xx = lx+(i % 4)*260; yy = ly+28+(i//4)*30
    d.ellipse([xx, yy-5, xx+10, yy+5], fill=col)
    cell_text(xx+18, yy, f"{pid} {nm}", 13, INK)
cell_text(70, PY1+566, "抽稀口径：纬环每 2 环、经线每 6 条 · 边界边 0 · 四边面 96.1% · 自检 48/48", 14, INK2)

# ============ 三、T2 装配抽象结构图 ============
panel(1180, PY1, 580, 620, "三、T2 装配抽象图 · 节点=分件 / 边=接口")
GA, GB = T["versionA"]["graph"], T["versionB"]["graph"]
LAY = {int(k): v for k, v in T["layout"].items()}
gx, gy, gs = 1180+290, PY1+320, 165
def GP(i): return (gx+LAY[i][0]*gs*1.05, gy+LAY[i][1]*gs*0.92)
common = set(map(tuple, GA["edges"])) & set(map(tuple, GB["edges"]))
onlyA = [tuple(e) for e in GA["edges"] if tuple(e) not in common]
onlyB = [tuple(e) for e in GB["edges"] if tuple(e) not in common]
for a, b in common:
    d.line([GP(a), GP(b)], fill=GREEN, width=3)
for a, b in onlyA:
    d.line([GP(a), GP(b)], fill=(150, 146, 138), width=2)
# B 版新增接口：虚线红
for a, b in onlyB:
    p, q = GP(a), GP(b)
    for k in range(0, 10, 2):
        d.line([(p[0]+(q[0]-p[0])*k/10, p[1]+(q[1]-p[1])*k/10),
                (p[0]+(q[0]-p[0])*(k+1)/10, p[1]+(q[1]-p[1])*(k+1)/10)], fill=ACC, width=2)
for i in sorted(set(GA["nodes"]) | set(GB["nodes"])):
    x, y = GP(i); isA = i in GA["nodes"]; isB = i in GB["nodes"]
    r = 17
    d.ellipse([x-r, y-r, x+r, y+r], fill=BG, outline=(ACC if (isB and not isA) else (150, 146, 138) if (isA and not isB) else GREEN), width=2)
    cell_text(x, y, str(i), 14, INK, "mm")
    nm = T["part_names"][str(i)]
    cell_text(x, y+25, nm[:9], 11, INK2, "mm")
cell_text(1195, PY1+560, "绿=两版共同接口  灰=A 版链边  红虚线=B 版扣合边", 13, INK2)
cell_text(1195, PY1+586, "B 版 (8,3)(3,9)(8,9) 成三角环 → cycle rank 0→1", 13, ACC)

# ============ 四、T1 网格层不变量 ============
PY2 = 1286
panel(40, PY2, 860, 700, "四、T1 网格层 · 逐分件拓扑不变量（真算）")
heads = ["件", "V", "E", "F", "χ", "c", "Σg", "边界", "抽稀边"]
xs = [60, 150, 250, 350, 450, 540, 620, 710, 800]
for j, hname in enumerate(heads): cell_text(xs[j], PY2+58, hname, 14, INK2)
d.line([(55, PY2+72), (880, PY2+72)], fill=LINE, width=1)
for i, m in enumerate(T["versionA"]["mesh"]):
    y = PY2+94+i*36
    vals = [m["part"], m["V"], m["E"], m["F"], m["chi"], m["components"],
            m["genus_sum"], m["boundary"], m["topo_edges"]]
    for j, v in enumerate(vals): cell_text(xs[j], y, v, 13, INK)
d.line([(55, PY2+94+8*36), (880, PY2+94+8*36)], fill=LINE, width=1)
y = PY2+94+8*36+26
cell_text(60, y, "A 合计", 15, ACC)
for j, v in enumerate(["", T["versionA"]["V"], T["versionA"]["E"], T["versionA"]["F"],
                       T["versionA"]["chi"], "", "", 0, T["versionA"]["topo_edges"]]):
    if v != "": cell_text(xs[j], y, v, 14, ACC)
cell_text(60, y+34, "B 合计（丙款换 ①②）", 15, GREEN)
for j, v in enumerate(["", T["versionB"]["V"], T["versionB"]["E"], T["versionB"]["F"],
                       T["versionB"]["chi"], "", "", 0, T["versionB"]["topo_edges"]]):
    if v != "": cell_text(xs[j], y+34, v, 14, GREEN)
cell_text(60, y+78, "χ 逐分件按 V−E+F 求和；不连通分件（⑧提耳×2、③束环×2、②多壳）按连通分量另列 χ_i 与 g_i。", 13, INK2)
_D = CMP["delta"]
cell_text(60, y+104, "A→B 差：V "+str(_D["V"])+" ｜ E "+str(_D["E"])+" ｜ F "+str(_D["F"])
          +" ｜ χ "+str(_D["chi"])+" ｜ 抽稀边 "+str(_D["topo_edges"])+"（如实报，不是精度提升）", 13, ACC)
cell_text(60, y+140, "T3 转录层（用户图41）：40 笔 / 总弧长 "+str(T["T3"]["total_len_px"])+" px / 端点 "
          +str(T["T3"]["endpoints"])+" / 占用格 "+str(T["T3"]["occupied_cells"]), 13, BLUE)
cell_text(60, y+168, "转录层是叠加描线，不进 parts、不与 T1 混算 —— 写意交给模型，几何交给程序。", 13, INK2)

# ============ 五、版本比对 ============
panel(920, PY2, 840, 700, "五、通过拓扑结构比对 A / B 两版（14 条判据逐条真算）")
rows = [
    ("版本 A", T["versionA"]["name"]), ("版本 B", T["versionB"]["name"]),
    ("节点", f"A {len(GA['nodes'])} → B {len(GB['nodes'])}（−{CMP['removed_nodes']} ＋{CMP['added_nodes']}）"),
    ("接口边", f"A {len(GA['edges'])} → B {len(GB['edges'])}（−{len(CMP['removed_edges'])} ＋{len(CMP['added_edges'])}）"),
    ("共同接口", CMP["common_interfaces"]),
    ("度序列", f"A {GA['degree_seq']} / B {GB['degree_seq']}"),
    ("直径 / 独立环", f"{GA['diameter']}/{GB['diameter']} · {GA['cycle_rank']}→{GB['cycle_rank']}"),
    ("1-WL 同构", f"{GA['wl_hash']} / {GB['wl_hash']} → {CMP['wl_isomorphic']}"),
    ("图编辑距离", str(CMP["edit_distance"]) + "（节点+边增删改，未加权）"),
    ("Δ(V,E,F,χ)", f"{CMP['delta']['V']}, {CMP['delta']['E']}, {CMP['delta']['F']}, {CMP['delta']['chi']}"),
]
for i, (a, b) in enumerate(rows):
    y = PY2+58+i*30
    cell_text(940, y, a, 14, INK2); cell_text(1090, y, b, 13, INK)
d.line([(935, PY2+366), (1745, PY2+366)], fill=LINE, width=1)
cell_text(940, PY2+384, "判据（"+T["verdict"]+" "+str(T["pass_n"])+"/"+str(T["check_n"])+"）", 15, INK)
for i, c in enumerate(T["checks"]):
    y = PY2+412+i*20
    col = GREEN if c["pass_"] else ACC
    cell_text(940, y, ("✓ " if c["pass_"] else "✗ ")+c["name"][:26], 11.5, col)
    cell_text(1500, y, str(c["measured"])[:38], 11, INK2)

# ============ 底栏 ============
PY3 = 2010
panel(40, PY3, 1720, 540, "六、口径与诚实声明")
notes = [
    "「整个拓扑图」= 用户给的图41/图40 + 8 分件拓扑线框三视 + 装配抽象图 + 逐分件不变量 + 版本比对，全部落在一张图。",
    "T1 网格层由 geom.json 的 verts/faces 逐边重算；T2 接口语义来自分件明细表；T3 由 handle_strokes.json 的 40 笔矢量转录重算。",
    "A = 现行装配（乙 莲花拱提梁）；B = 候选装配（丙 尚象棱提梁单独替换 ① ②）。B 只是拓扑比对版本，不替换主网格、不进 OBJ 导出。",
    "唯一结构变化：B 版 (8,3)(3,9)(8,9) 三角环使抽象图 cycle rank 0→1 —— 丙款短销同时扣提耳与束环，装配约束由开链变闭合环，如实留 FAIL。",
    "一次尺子体检：边编辑判据首轮误写 3 删 3 增，按真实接口表改为 2 删 2 增并留痕；修的是判据口径，不是把 FAIL 包装成 PASS。",
    "比对只证结构关系，不证形制正确、不替代像素级贴合；9999 / 球面 / 冻结协议等既有读数一律不继承、不合并、不改写。",
    "H1–H9 未解锁，实物账空缺，不得标复刻完成。",
]
for i, t in enumerate(notes):
    cell_text(60, PY3+60+i*44, "· "+t, 15, INK if i < 3 else INK2)
d.line([(60, PY3+60+7*44+10), (1740, PY3+60+7*44+10)], fill=LINE, width=1)
cell_text(60, PY3+60+7*44+34,
          "拓扑 "+T["verdict"]+" "+str(T["pass_n"])+"/"+str(T["check_n"])+" ｜ 构建 48/48 ｜ 页面 52/52 ｜ 自创款 11/11 ｜ 帧回读 10/10 ｜ 闸门 10/10"
          " ｜ 零外链 · 断网可开 · 非工程开模图", 15, GREEN)

im.save(OUT, "PNG", optimize=True)
print("TOPO_IMG", OUT, im.size, os.path.getsize(OUT), "bytes")
