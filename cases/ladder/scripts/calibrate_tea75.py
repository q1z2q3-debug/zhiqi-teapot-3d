# -*- coding: utf-8 -*-
"""进阶阶梯 P0 · 铸铁壶母本「标注一致性判别 + 三格标定」。

对象：拱门方形铸铁壶 三视图（曲面 UV 线框 + 带名尺寸标注），与原母本深色实体三视图
同器形、同 1440×1486 画布，属**新增证据层**（UV 网格 + 标注体系），不是新器型。

借上游口径：先做标注一致性判别，不闭合不得往上立判据；逐行实测；推断与实测分开标注；
被否稿不销毁。不产出开模值，尺寸一律 I/A 级。

输出：assets/tea75_calib.json、assets/铸铁壶_标注重检图.png
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG, font_path

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
A = os.path.join(CASE, "assets")
WIRE = os.path.join(REF_IMG, "CMP_20261214235741410_b272cb34.png")
PHOTO = os.path.join(REF_IMG, "CMP_20261212065456825_4d7c5e68.png")
FONT = font_path()
def f(sz): return ImageFont.truetype(FONT, sz)

a = np.asarray(Image.open(WIRE).convert("RGB")).astype(int)
g = a.mean(2); lit = g > 90
H_IMG, W_IMG = lit.shape

def hspan(y, x0, x1):
    """y±1 带内亮线的 x 覆盖（跨格引线/箭头断续也计入）"""
    r = lit[max(0, y-1):y+2, x0:x1].any(0); xx = np.where(r)[0]
    return (int(xx.min()+x0), int(xx.max()+x0), int(xx.max()-xx.min())) if len(xx) > 30 else None

def vspan(x, y0, y1):
    r = lit[y0:y1, max(0, x-1):x+2].any(1); yy = np.where(r)[0]
    return (int(yy.min()+y0), int(yy.max()+y0), int(yy.max()-yy.min())) if len(yy) > 30 else None

# ---- 1) 逐条尺寸线实测（ROI 限定，避免跨格线污染）----
# 三格视口（青色细线框），由列/行亮线密度峰与目视裁切联合定界
CELLS = dict(L=(62, 525, 310, 1185), M=(605, 912, 365, 1185), R=(960, 1415, 365, 1185))
# 带名尺寸标注：名称 / 所在格 / 方向 / 所在行(列) / 应指物理量
LINES = [
    dict(name="壶宽", cell="L", axis="h", at=317, roi=(40, 560), q="W"),
    dict(name="壶宽", cell="R", axis="h", at=475, roi=(940, 1430), q="W"),
    dict(name="通高", cell="L", axis="v", at=26,  roi=(300, 1150), q="H"),
    dict(name="通高", cell="M", axis="v", at=912, roi=(300, 1150), q="H"),
    dict(name="壶深", cell="M", axis="h", at=1123, roi=(580, 930), q="D"),
    dict(name="壶深", cell="R", axis="v", at=1410, roi=(450, 1150), q="D"),
    dict(name="口径", cell="M", axis="h", at=0,   roi=(0, 0), q="K", skip=True),   # 局部短引线，不做跨格锚点
    dict(name="提梁高", cell="M", axis="v", at=0, roi=(0, 0), q="B", skip=True),
    dict(name="耳厚",   cell="M", axis="h", at=0, roi=(0, 0), q="E", skip=True),
]
out_lines = []
for q in LINES:
    if q.get("skip"):
        out_lines.append(dict(name=q["name"], cell=q["cell"], q=q["q"], grade="I",
                              note="局部短引线，仅登记标注项，不作跨格标定锚点"))
        continue
    s = hspan(q["at"], *q["roi"]) if q["axis"] == "h" else vspan(q["at"], *q["roi"])
    out_lines.append(dict(name=q["name"], cell=q["cell"], axis=q["axis"], q=q["q"],
                          at=q["at"], span=list(s[:2]), px=s[2], grade="R",
                          note="逐行/逐列实测尺寸线跨度（含箭头端点）"))
ANCH = [q for q in out_lines if q.get("px")]
def pick(name, cell): return [q for q in ANCH if q["name"] == name and q["cell"] == cell][0]

# ---- 2) 标注一致性判别（同名同物理量跨格应为同一 s 比）----
# s_X = 该格 px / 模型单位；同名标注给出 s 比值
r_W = pick("壶宽", "R")["px"]/pick("壶宽", "L")["px"]        # s_R/s_L
r_H = pick("通高", "M")["px"]/pick("通高", "L")["px"]        # s_M/s_L
r_D = pick("壶深", "R")["px"]/pick("壶深", "M")["px"]        # s_R/s_M
r_D_pred = r_W/r_H                                            # 由前两组独立推出的 s_R/s_M
CONFLICT = abs(r_D-r_D_pred)/max(r_D, r_D_pred)
# 三格标定：以 L 为基准 s_L=1，标定残差取闭环 (s_R/s_L) / ((s_M/s_L)(s_R/s_M))
CLOSED_LOOP = abs(r_W-r_H*r_D)/r_W

# ---- 3) 与深色实体母本的关系（同画布、不同证据层）----
p = np.asarray(Image.open(PHOTO).convert("RGB")).astype(int)
SAME_CANVAS = (p.shape[1], p.shape[0]) == (W_IMG, H_IMG)
# 母本三格中心（由深色实体轮廓粗略定位，仅供证据层对照，不进标定）
CYAN = ((a[:, :, 1] > 110) & (a[:, :, 2] > 110) & (a[:, :, 0] < a[:, :, 1]-25))
DARK = p.mean(2) < 120
GRID_CYAN = int((CYAN[310:1185, 62:525]).sum())
GRID_DARK = int((DARK[310:1185, 62:525]).sum())

READ = [
    dict(name="画布", px=[W_IMG, H_IMG], grade="R"),
    dict(name="UV 网格青线像素（左格）", px=GRID_CYAN, grade="R"),
    dict(name="母本深色像素（左格同 ROI）", px=GRID_DARK, grade="R"),
    dict(name="带名尺寸标注项", px=len(LINES), grade="R"),
    dict(name="可用跨格锚点", px=len(ANCH), grade="R"),
    dict(name="壶宽 左/右 跨度", px=[pick("壶宽","L")["px"], pick("壶宽","R")["px"]], grade="R"),
    dict(name="通高 左/中 跨度", px=[pick("通高","L")["px"], pick("通高","M")["px"]], grade="R"),
    dict(name="壶深 中/右 跨度", px=[pick("壶深","M")["px"], pick("壶深","R")["px"]], grade="R"),
    dict(name="s_R/s_L（壶宽）", px=round(r_W, 5), grade="A"),
    dict(name="s_M/s_L（通高）", px=round(r_H, 5), grade="A"),
    dict(name="s_R/s_M（壶深）", px=round(r_D, 5), grade="A"),
    dict(name="s_R/s_M 独立推值", px=round(r_D_pred, 5), grade="A"),
    dict(name="锚点冲突度", px=round(CONFLICT, 5), grade="A"),
    dict(name="三格闭环残差", px=round(CLOSED_LOOP, 5), grade="A"),
]
# 端点归属诊断：右格「壶深」竖线下端是否落在器物底，还是三格公共底延长线
# 右格俯视器物（八角）y 范围由青线密度逐行定界；公共底线取三格共用 y
R_CYAN = CYAN[365:1185, 960:1415].sum(1)
rbody = [365+i for i, v in enumerate(R_CYAN) if v > 40]
R_BODY_TOP, R_BODY_BOT = min(rbody), max(rbody)
COMMON_BASE = pick("通高", "L")["span"][1]        # 左格通高下端＝公共底延长线
ENDPOINT_OFF = pick("壶深", "R")["span"][1]-R_BODY_BOT
# 若按器物底重取，冲突是否消失
r_D_body = (R_BODY_BOT-R_BODY_TOP)/pick("壶深", "M")["px"]
CONFLICT_BODY = abs(r_D_body-r_D_pred)/max(r_D_body, r_D_pred)

VERDICT = dict(
    consistency="FAIL" if CONFLICT > .02 else "PASS",
    conflict=round(CONFLICT, 5), loop_residual=round(CLOSED_LOOP, 5),
    endpoint=dict(right_view_body_y=[R_BODY_TOP, R_BODY_BOT], common_base_y=COMMON_BASE,
                  rim_line_overshoot_px=ENDPOINT_OFF,
                  s_R_s_M_if_body_bottom=round(r_D_body, 5),
                  conflict_if_body_bottom=round(CONFLICT_BODY, 5),
                  note="右格『壶深』竖线下端落在三格公共底延长线而非俯视器物底；"
                       "即便按器物底重取，冲突仍在 → 不是单点误读，是三格非等比。" ),
    reason="同名『壶深』在中格与右格给出的格间比例，与『壶宽/通高』独立推出的比例不相容；"
           "右格竖线端点还串到公共底延长线，原稿三格非等比且标注归属存疑，不替它圆成精确解。",
    rule="判别 FAIL → 不得用这组标注作公鸡 P0 的标定真值；尺寸一律 I/A 级，不作开模值。",
    grade="R（像素实测）/ A（格间比例推定）/ I（局部标注项）",
    note="这正是上游 docs/11『全绿陷阱』的入口：把矛盾数字混进判据再全绿，图还是错的。"
         "先立尺子、先报 FAIL，再决定要不要往上走。",
)

OUT = dict(project="zhiqi-teapot-3d / cases/ladder", stage="P0", version="v3.0-ladder-p0",
           title="进阶阶梯 P0 · 铸铁壶母本标注一致性判别与三格标定",
           sources=dict(wire=os.path.basename(WIRE), photo=os.path.basename(PHOTO),
                        relation="同器形、同画布、不同证据层（UV 网格+标注体系 vs 深色实体+视图名）"),
           same_canvas=bool(SAME_CANVAS), cells={k: list(v) for k, v in CELLS.items()},
           lines=out_lines, readings=READ, n=len(READ), verdict=VERDICT,
           next="P1 方形分段棱线网格（借 V13『分段轮廓近似棱线』口径）→ P2 分件生物形装配（公鸡）",
           honest="读数来自 AI 生成图，非实物取样；标注名无数值，仅符号层；不宣称开模尺寸，不得标复刻完成")
json.dump(OUT, open(os.path.join(A, "tea75_calib.json"), "w"), ensure_ascii=False, indent=1)

# ---- 重检图：把实测尺寸线画回原图供目检 ----
im = Image.open(WIRE).convert("RGB"); d = ImageDraw.Draw(im)
for q in ANCH:
    col = (255, 96, 72) if q["q"] == "D" else ((255, 196, 72) if q["q"] == "H" else (120, 220, 255))
    x0, x1 = q["span"]
    if q["axis"] == "h": d.line([x0, q["at"], x1, q["at"]], fill=col, width=3)
    else: d.line([q["at"], x0, q["at"], x1], fill=col, width=3)
    lab = "%s %s %dpx" % (q["name"], q["cell"], q["px"])
    tx = (x0+x1)/2-60 if q["axis"] == "h" else q["at"]+8
    ty = q["at"]-22 if q["axis"] == "h" else (x0+x1)/2
    d.text((tx, ty), lab, font=f(17), fill=col)
d.text((40, 1210), "P0 标注一致性判别 FAIL ｜ 锚点冲突度 %.3f ｜ 三格闭环残差 %.3f ｜ 尺寸 I/A 级，不作开模值"
       % (CONFLICT, CLOSED_LOOP), font=f(21), fill=(255, 120, 96))
im.save(os.path.join(A, "铸铁壶_标注重检图.png"), "PNG", optimize=True)
print("CALIB_TEA75 · 读数", len(READ), "项 · 锚点", len(ANCH), "条")
print("  s_R/s_L", round(r_W,5), "s_M/s_L", round(r_H,5), "s_R/s_M", round(r_D,5), "推值", round(r_D_pred,5))
print("  VERDICT", VERDICT["consistency"], "冲突", VERDICT["conflict"], "闭环残差", VERDICT["loop_residual"])
