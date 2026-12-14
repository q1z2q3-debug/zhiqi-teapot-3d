# -*- coding: utf-8 -*-
"""P6 · 用户模板入库与形制真值量测

用户指令「这个是模板」→ 本图取代此前所有派生证据层，成为**唯一形制真值（T 级）**。
只量测与登记，不重建网格、不改阈值、不追改历史分数。

输出：template_measure.json / template_spec.json / template_profile.json /
      template_annotated.png / template_views.png
"""
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

SRC = "/data/inputs/CMP_20261215022234238_7f619067.png"
CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(CASE, "assets")
F = "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def fnt(s): return ImageFont.truetype(F, s)

im = Image.open(SRC).convert("RGB")
ARR = np.array(im).astype(float)
Ink = (255 - ARR.mean(2)) / 255.0
W, H = im.size

# ---------------------------------------------------------------- 1) 四格与标签一致性
CELLS = dict(
    main=dict(roi=[180, 840, 0, 700], label="右视图", content="铭文椭圆牌 + 圆拱提梁展开 + 壶嘴 + 盖钮",
              judged="主视（x–y）"),
    side=dict(roi=[1050, 1700, 0, 700], label="背视图", content="提梁成竖杆、顶端藤编段、肩部两小孔 + 居中环",
              judged="侧视（z–y）"),
    top=dict(roi=[150, 880, 730, 1328], label="仰视图", content="盖顶大同心圆 + 中央球钮 + 藤编横杆 + 壶嘴 + 两侧挂环",
             judged="俯视（x–z）"),
    axo=dict(roi=[1050, 1776, 730, 1328], label="轴测图", content="立体佐证：圆角方身、斜肩、圆盖球钮、圆拱提梁、短圆锥嘴",
             judged="轴测（仅作立体佐证，不作像素量测真值）"))
LABEL = dict(verdict="标签与几何方向不一致（3/4）",
             note="按内容判方向，不盲信标签：左上『右视图』实为主视、右上『背视图』实为侧视、"
                  "左下『仰视图』实为俯视（能看到盖顶同心圆与球钮）。"
                  "与用户此前图80 标签错位同类，登记为标签层存疑，不进形制判据。",
             consistent=["轴测图"])

# ---------------------------------------------------------------- 2) 器身剖面（UV 网格密度分割）
den = ndi.uniform_filter(Ink, size=13)
M = ndi.binary_closing(den > 0.045, structure=np.ones((5, 5)))
sub = M[270:670, 190:830]
lab, n = ndi.label(sub); sz = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
B = np.zeros_like(M); B[270:670, 190:830] = lab == int(np.argmax(sz)) + 1
CX = 472.0
prof = []
for y in range(285, 660):
    xs = np.where(B[y, 200:760])[0] + 200
    if len(xs) < 60: continue
    segs = np.split(xs, np.where(np.diff(xs) > 6)[0] + 1)
    seg = [s for s in segs if s.min() <= CX <= s.max()]
    if not seg: continue
    s = max(seg, key=len)
    hw = min(CX - float(s.min()), float(s.max()) - CX)
    if hw > 60: prof.append((y, float(s.min()), float(s.max()), hw))
ys = np.array([q[0] for q in prof], float)
hw = np.array([q[3] for q in prof], float)
# 分区（避开提梁/壶嘴/尺寸线混入行 y309–325、x>730）
def rng(a, b, q):
    s = (ys >= a) & (ys <= b)
    return float(np.median(q[s])) if s.sum() > 3 else None
R = dict(
    straight=rng(380, 635, hw), shoulder_low=rng(330, 350, hw),
    shoulder_high=rng(288, 306, hw), bottom=rng(636, 650, hw))
shoulder_narrow = 100 * (1 - R["shoulder_high"] / R["straight"]) if R["shoulder_high"] else None
PROFILE = dict(method="UV 网格密度分割（不填孔）+ 最大连通块 + 含中心最长段；对称半宽排除壶嘴外伸",
               cx=CX, n_rows=len(prof), wmax=float(hw.max()),
               y_top=int(ys.min()), y_bottom=int(ys.max()),
               readings={k: (round(v, 1) if v else None) for k, v in R.items()},
               shoulder_narrow_pct=round(shoulder_narrow, 1) if shoulder_narrow else None,
               body_h_px=int(ys.max() - ys.min()),
               straight_w_px=round(2 * R["straight"], 1) if R["straight"] else None,
               width_over_height=round(2 * R["straight"] / (ys.max() - ys.min()), 3) if R["straight"] else None,
               caveat="y309–325 行受提梁挂环/尺寸线混入（故盖沿段取 y288–306）、x>730 受壶嘴外伸，"
                      "已按对称半宽与 ROI 排除；"
                      "剖面为 T 级模板读数，非开模尺寸")
json.dump(dict(source=os.path.basename(SRC), cell="左上（主视）",
               rows=[[int(y), round(l, 1), round(r, 1), round(h, 1)] for y, l, r, h in prof],
               **PROFILE),
          open(os.path.join(A, "template_profile.json"), "w"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- 3) 形制语汇（由模板给出，非推断）
VOCAB = [
    dict(id="V1", name="器身截面", value="圆角方形（四角大圆收），非尖角八棱", grade="T",
         evidence="俯视格外轮廓 + 轴测格 + 主视格底角圆收"),
    dict(id="V2", name="器身分段", value="下直壁 → 上斜肩明显收窄 → 平顶盖沿", grade="T",
         evidence="主视/侧视/轴测三格斜肩线 + 剖面实测收窄 %.1f%%" % (shoulder_narrow or 0)),
    dict(id="V3", name="盖", value="平顶圆盖，盖面同心圆；中央小球钮", grade="T",
         evidence="俯视格大同心圆 + 中央小圆 + 轴测格"),
    dict(id="V4", name="提梁", value="圆拱管（非门形），位于 x–y 平面 z≈0", grade="T",
         evidence="主视看拱 / 侧视看竖杆 / 俯视看横杆，三格同构"),
    dict(id="V5", name="藤编", value="提梁拱顶一段螺旋缠绕（约 60–70 圈），非独立分件", grade="T",
         evidence="主视拱顶、侧视杆顶、俯视横杆三处同一段"),
    dict(id="V6", name="提耳", value="壶肩两侧短立柱 + 水滴形挂环扣合", grade="T",
         evidence="主视格两端水滴环、俯视格两侧挂环小圆"),
    dict(id="V7", name="壶嘴", value="短圆锥台，自右上斜出，端口带小圆口", grade="T",
         evidence="主视格右侧锥台 + 俯视格右侧伸出口 + 轴测格"),
    dict(id="V8", name="铭文", value="正面竖排「般若自在烧壶」椭圆牌，只作叠加层", grade="T",
         evidence="主视格左腹部椭圆牌"),
    dict(id="V9", name="肩部小孔", value="侧视格 2 孔 / 俯视格 2 孔，功能存疑（气孔或铆孔不判定）", grade="T",
         evidence="侧视格盖沿下方、俯视格左侧"),
    dict(id="V10", name="UV 经纬网格", value="表达层（曲面参数网），不是器型、不作布线真值", grade="T",
         evidence="四格全覆盖，间距随曲率变化")]
TRIAD = dict(
    hypothesis="同一根 x–y 平面圆拱提梁（z≈0）",
    front="圆拱 + 拱顶藤编", side="竖杆 + 杆顶藤编", top="横杆 + 中段藤编",
    verdict="三视同构（模板直接证实 P4 的圆拱判断，证伪门形拱）",
    grade="T")

# ---------------------------------------------------------------- 4) 与旧网格对照
OLD = json.load(open(os.path.join(A, "tea75_uv_measure.json")))["prism"]["rings"]
o = np.array([q[1] for q in OLD])
COMPARE = dict(
    old_rings=dict(n=len(OLD), min=round(float(o.min()), 3), max=round(float(o.max()), 3),
                   range=round(float(o.max() - o.min()), 3), top_narrow_pct=round(100 * (1 - o[-1] / o.max()), 1)),
    template=dict(shoulder_narrow_pct=PROFILE["shoulder_narrow_pct"],
                  straight_r_norm=1.0, top_r_norm=round(R["shoulder_high"] / R["straight"], 3)
                  if R["shoulder_high"] and R["straight"] else None),
    verdict="旧 24 环几乎恒定 r（直筒）→ 与模板斜肩收窄 %.0f%% 直接冲突，ladder 全线性器型同错" %
            (shoulder_narrow or 0),
    affected=["P1 分段棱线网格", "v3.2 自主复刻", "v3.3 自主设计突破", "所有 XOR/Haus/缺口/共识率/协议 v3 分数"],
    disposition="全部标 NOT_COMPARABLE 到本模板；不继承、不折算、不据以宣称改善")

MEAS = dict(
    title="用户模板 · T 级形制真值量测", source=os.path.basename(SRC), canvas=[W, H],
    cells=CELLS, label_consistency=LABEL, profile=PROFILE, vocabulary=VOCAB,
    triad=TRIAD, compare_old=COMPARE,
    honest="模板为 AI 生成 UV 线框概念图，读数非实物取样；不宣称开模尺寸，不得标复刻完成")
json.dump(MEAS, open(os.path.join(A, "template_measure.json"), "w"), ensure_ascii=False, indent=1)

SPEC = dict(
    version="template-spec-v1", frozen=True, grade="T",
    title="制器尚象 · 铸铁壶形制模板（用户指定唯一形制真值）",
    source=os.path.basename(SRC),
    authority="本模板取代此前所有派生证据层（母本实体图、图75 UV 图、共识地图、显示层标定）成为形制判定的唯一真值。"
              "派生层只作佐证与读取难度账，不再裁形制。",
    direction_rule="视图方向按几何内容判定，不按图面标签（3/4 标签错位，见 template_measure.label_consistency）。",
    vocabulary=[q["name"] + "：" + q["value"] for q in VOCAB],
    method_discipline=["几何交给程序（等分、闭合、相位），写意交给模型",
                       "逐行实测只作线性插值，但取数对象必须是器身轮廓，不是最大外轮廓填充",
                       "推断与实测分开标注（T 模板 / R 参考图实测 / I 推定 / A 先验 / F 适配）",
                       "铭文、UV 网格、尺寸线只作叠加层或表达层，不进网格",
                       "被否的稿不销毁、偏差如实写在说明里",
                       "单文件零外链、断网可开"],
    old_accounts="NOT_COMPARABLE：此前所有冻结判据、协议 v2/v3、共识地图、闸门分数与缺口数字，"
                 "评价对象为错误直筒器型，全部不继承、不折算。",
    rebuild_steps=["按模板剖面重建圆角方环 + 斜肩段（收窄约 %.0f%%）+ 平顶圆盖球钮" % (shoulder_narrow or 0),
                   "提梁回圆拱管；藤编改回拱顶一段缠绕；提耳按短立柱 + 水滴挂环",
                   "壶嘴短圆锥台、端口小圆口；铭文与 UV 网格归叠加/表达层",
                   "三视自洽改由模板自身（主视拱 / 侧视竖杆 / 俯视横杆）背书",
                   "新判据由模板给，不由建模者推断给"],
    honest=MEAS["honest"])
json.dump(SPEC, open(os.path.join(A, "template_spec.json"), "w"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- 5) 标注图
ov = im.copy(); d = ImageDraw.Draw(ov)
COL = dict(main=(220, 60, 60), side=(40, 110, 190), top=(30, 150, 90), axo=(160, 90, 190))
for k, c in CELLS.items():
    x0, x1, y0, y1 = c["roi"]
    d.rectangle([x0 + 2, y0 + 2, x1 - 2, y1 - 2], outline=COL[k], width=3)
    d.text((x0 + 8, y1 - 34), "%s → 判为%s" % (c["label"], c["judged"]), font=fnt(19), fill=COL[k])
# 主视格读数标注
for yy, txt in [(295, "盖沿 · 平顶圆盖 + 球钮"), (330, "斜肩段（收窄 %.0f%%）" % (shoulder_narrow or 0)),
                (390, "直壁段 r≈%.0f px" % (R["straight"] or 0)), (641, "底 · 圆角收")]:
    d.line([(16, yy), (236, yy)], fill=(220, 60, 60), width=2)
    d.rectangle([16, yy - 26, 205, yy - 4], fill=(255, 252, 248))
    d.text((20, yy - 26), txt, font=fnt(17), fill=(220, 60, 60))
d.rectangle([16, 8, 950, 40], fill=(255, 252, 248))
d.text((24, 10), "用户模板 · T 级形制真值　四视方向按内容判定（3/4 标签错位）", font=fnt(22), fill=(25, 25, 25))
d.rectangle([900, 690, 1760, 722], fill=(255, 252, 248))
d.text((908, 694), "读数非实物取样 · UV 网格为表达层 · 不得标复刻完成", font=fnt(18), fill=(150, 30, 30))
ov.save(os.path.join(A, "template_annotated.png"))

# 剖面曲线小图
w, h = 900, 620
p = Image.new("RGB", (w, h), (250, 247, 241)); dp = ImageDraw.Draw(p)
dp.text((28, 18), "模板真实器身剖面 r(t)　—　斜肩收窄 %.0f%%" % (shoulder_narrow or 0), font=fnt(23), fill=(25, 25, 25))
ox, oy, sx, sy = 90, 70, 380, 460
for k in range(11):
    v = k / 10; X = ox + v * sx; Y = oy + (1 - v) * sy
    dp.line([(X, oy), (X, oy + sy)], fill=(232, 228, 220))
    dp.line([(ox, Y), (ox + sx, Y)], fill=(232, 228, 220))
    dp.text((X - 10, oy + sy + 8), "%.1f" % v, font=fnt(14), fill=(120, 120, 120))
    dp.text((ox - 36, Y - 8), "%.1f" % v, font=fnt(14), fill=(120, 120, 120))
dp.text((ox, 42), "横 = 半宽 r（归一）　纵 = 高度 t（底 0 → 顶 1）", font=fnt(17), fill=(60, 60, 60))
def XY(a, b): return (int(ox + b * sx), int(oy + (1 - a) * sy))
tt = (ys.max() - ys) / (ys.max() - ys.min()); rn = hw / hw.max()
idx = np.argsort(tt)
for i, j in zip(idx[:-1], idx[1:]):
    dp.line([XY(tt[i], rn[i]), XY(tt[j], rn[j])], fill=(35, 90, 160), width=3)
# 旧网格剖面（恒 r≈1）
for i in range(len(OLD) - 1):
    a, b = OLD[i][0], OLD[i + 1][0]; ra, rb = OLD[i][1] / o.max(), OLD[i + 1][1] / o.max()
    dp.line([XY(a, ra), XY(b, rb)], fill=(215, 55, 55), width=3)
dp.text((ox + 10, oy + sy + 34), "蓝 = 模板（斜肩明显收窄）　红 = 旧 24 环（恒 r≈1.0 直筒）", font=fnt(17), fill=(35, 90, 160))
dp.text((28, h - 42), "旧器型与模板直接冲突 → ladder 全线 NOT_COMPARABLE", font=fnt(18), fill=(150, 30, 30))
p.save(os.path.join(A, "template_views.png"))

print("模板入库完成")
print("画布", (W, H), "· 标签错位 3/4 · 按内容判方向")
print("剖面：直壁半宽 %.1f px · 盖沿 %.1f px · 肩收窄 %.1f%% · 身高 %d px · 宽/高 %.3f" %
      (R["straight"], R["shoulder_high"], shoulder_narrow, PROFILE["body_h_px"], PROFILE["width_over_height"]))
print("旧网格 24 环 r %.3f–%.3f（收窄 %.1f%%）→ NOT_COMPARABLE" %
      (o.min(), o.max(), 100 * (1 - o[-1] / o.max())))
for q in VOCAB: print(" ", q["id"], q["name"], ":", q["value"][:46])
