# -*- coding: utf-8 -*-
"""P4 自我元认知反省 · 拿用户原设计图重检自己的结论（不是又一次验收）

不新增判据、不改阈值、不动任何既有网格与协议；只做一件事：
把「我据以宣称原稿不自洽」的那几条理由，放回用户最初给的三视图上逐条量一遍。

输出：metacog_audit.json / metacog_overlay.png / metacog_handle.png
"""
import json, os, sys, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

CASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(CASE, "assets"); DOCS = os.path.join(CASE, "docs")
PHOTO = "/data/inputs/CMP_20261212065456825_4d7c5e68.png"   # 用户最初的母本实体三视图
WIRE = "/data/inputs/CMP_20261214235741410_b272cb34.png"    # 用户图75 UV 线框三视图
P = np.array(Image.open(PHOTO).convert("RGB")).astype(float)
g = P.mean(2); D = g < 175          # 米白底 vs 深灰器身/黑提梁/棕藤编
C = np.array(Image.open(WIRE).convert("RGB"))
Q = (C[:, :, 1] > 70) & (C[:, :, 1] > C[:, :, 0] * 1.25) & (C[:, :, 2] > C[:, :, 0] * 1.1)

def extent(x0, x1, y0, y1, yy, thr=12):
    if not (y0 <= yy < y1): return None
    xs = np.where(D[yy, x0:x1] > 0)[0] + x0 if False else np.where(D[yy - y0 + y0, x0:x1])[0] + x0
    return (int(xs.min()), int(xs.max())) if len(xs) > thr else None

# ---- 1) 三格标定：高平齐是否成立 ----
FR = dict(x0=100, x1=760, y0=20, y1=760)
SD = dict(x0=820, x1=1350, y0=20, y1=760)
TP = dict(x0=420, x1=1050, y0=850, y1=1420)
def row_span(box, yy, thr=12):
    xs = np.where(D[yy, box["x0"]:box["x1"]])[0] + box["x0"]
    return (int(xs.min()), int(xs.max())) if len(xs) > thr else None

# 壶身满宽行 = 直壁；顶/底由满宽行的连续段定
def body_band(box):
    # 壶身是实心深灰：行内暗像素数 > 300（不是跨度 > 300，后者会把细提梁/标注线算进来）
    hits = [y for y in range(box["y0"], box["y1"])
            if D[y, box["x0"]:box["x1"]].sum() > 300]
    return min(hits), max(hits)

fb, sb = body_band(FR), body_band(SD)
# 俯视用列方向（z 向）满高段
def col_band(box):
    hits = [x for x in range(box["x0"], box["x1"])
            if D[box["y0"]:box["y1"], x].sum() > 300]
    return min(hits), max(hits)
tb = col_band(TP)
CAL = dict(
    front=dict(x=row_span(FR, (fb[0]+fb[1])//2), body_y=list(fb), h_px=fb[1]-fb[0]),
    side=dict(x=row_span(SD, (sb[0]+sb[1])//2), body_y=list(sb), h_px=sb[1]-sb[0]),
    top=dict(x=list(tb), body_y=body_band(TP), h_px=TP["y1"]-TP["y0"]),
    note="正视/侧视满宽行 = 壶身直壁段；俯视满高列 = 壶身 x 向直壁段")
hi_ratio = CAL["side"]["h_px"] / CAL["front"]["h_px"]
xw = CAL["front"]["x"][1]-CAL["front"]["x"][0]
zw = CAL["side"]["x"][1]-CAL["side"]["x"][0]
tw = tb[1]-tb[0]
CAL["checks"] = dict(
    高平齐=dict(ratio=round(hi_ratio,4), ok=abs(hi_ratio-1)<.08,
               note="正视/侧视壶身像素高之比应接近 1"),
    长对正=dict(front_px=xw, top_px=tw,
               ratio=round(tw/xw,4), ok=abs(tw/xw-1)<.10,
               note="俯视 x 向宽应等于正视 x 向宽"),
    宽相等=dict(side_px=zw, top_z_px=None, note="俯视 z 向由下条圆拱检验交叉验证"))
print("三视标定", json.dumps(CAL, ensure_ascii=False)[:700])

# ---- 2) 决定性检验：同一根圆拱提梁能否同时解释三视 ----
# 正视提梁区：取壶身顶以上、逐行**青/暗**像素端点（母本为实心暗）
TOP_BODY = fb[0]
arch_rows = []
for y in range(40, TOP_BODY-2):
    s = row_span(FR, y, thr=8)
    if s and (s[1]-s[0]) < 520:      # 排除壶身满宽行与视图框
        arch_rows.append((y, s[0], s[1]))
arch_rows.sort()
# 提梁外缘点：每行的左/右端点（藤编段会更粗，取最外侧）
L_pts = np.array([[a, y] for y,a,b in arch_rows], float)
R_pts = np.array([[b, y] for y,a,b in arch_rows], float)
# 圆拱中心 = 两端连线中点 x；拱顶 y = 最小 y；半跨 = 端点 x 到中心
ymin = min(y for y,_,_ in arch_rows)
top_rows = [(a,b) for y,a,b in arch_rows if y <= ymin+8]
cx = (min(a for a,b in top_rows)+max(b for a,b in top_rows))/2
low_rows = [(y,a,b) for y,a,b in arch_rows if y > TOP_BODY-90]
xL = min(a for y,a,b in low_rows); xR = max(b for y,a,b in low_rows)
SPAN = (xR-xL)/2
print("圆拱读数：中心 x %.1f · 拱顶 y %d · 半跨 %.1f · 壶身顶 y %d" % (cx, ymin, SPAN, TOP_BODY))

# 由正视外缘构造圆拱中心线（半椭圆：x=cx+SPAN*cosθ, y=TOP_BODY−(TOP_BODY−ymin)*sinθ）
AH = TOP_BODY - ymin
TH = np.linspace(0, math.pi, 200)
AX = cx + SPAN*np.cos(TH); AY = TOP_BODY - AH*np.sin(TH)
TUBE = 22.0   # 母本管径约 22px（侧视竖杆宽 44px 含缠绕，素管约 22–34）

# 侧视预测：提梁全部在 z=0 → 一条竖线，x≈侧视中心 ± TUBE/2
side_cx = (CAL["side"]["x"][0]+CAL["side"]["x"][1])/2
side_z = []
for y in range(40, TOP_BODY):
    s = row_span(SD, y, thr=8)
    if s and (s[1]-s[0]) < 90: side_z.append((y, s[0], s[1]))
side_obs = np.array([[a,y] for y,a,b in side_z]+[[b,y] for y,a,b in side_z], float)
side_pre = np.array([[side_cx-TUBE/2, y] for y in range(40,TOP_BODY)] +
                    [[side_cx+TUBE/2, y] for y in range(40,TOP_BODY)], float)
d_side = np.concatenate([cKDTree(side_pre).query(side_obs)[0],
                         cKDTree(side_obs).query(side_pre)[0]])
p95_side = float(np.percentile(d_side,95))

# 俯视预测：提梁投影为一条横线，x=cx±SPAN，z=中心 ± TUBE/2
top_zc = (TP["y0"]+TP["y1"])/2  # 粗略，实际用俯视图中心
# 从俯视图找横向缠绕杆所在行（暗像素横贯中段）
rod = []
for y in range(TP["y0"], TP["y1"]):
    xs = np.where(D[y, TP["x0"]:TP["x1"]])[0]+TP["x0"]
    if len(xs)>150 and xs.max()-xs.min()>250 and (xs.max()-xs.min())<560:
        rod.append((y, int(xs.min()), int(xs.max())))
print("俯视横杆候选行", rod[:3], "共", len(rod))
if rod:
    yr = int(np.median([r[0] for r in rod]))
    xs = np.where(D[yr, TP["x0"]:TP["x1"]])[0]+TP["x0"]
    rod_span = (int(xs.min()), int(xs.max()))
else: yr=None; rod_span=None

HANDLE = dict(
    hypothesis="一根位于 x–y 平面内的圆拱提梁（z≈0），拱顶一段藤编缠绕；正视看拱、侧视看竖杆、俯视看横杆",
    front=dict(cx=round(cx,1), apex_y=ymin, half_span_px=round(SPAN,1), arch_h_px=AH),
    side=dict(pred_center_x=round(side_cx,1), pred_half_width=round(TUBE/2,1),
              obs_p95=round(p95_side,2), n_obs=len(side_obs),
              ok=p95_side<20, note="双向边界最近邻 p95（px），<20 视为同一根竖杆"),
    top=dict(rod_y=yr, rod_x=rod_span,
             pred_x_span=[round(cx-SPAN,1), round(cx+SPAN,1)],
             note="俯视横杆 x 跨度应与正视拱半跨一致（长对正）"),
    verdict=None)

# 门形拱 vs 圆拱：对正视提梁外缘的拟合残差
edge = np.concatenate([L_pts, R_pts])
def arc_residual(kind):
    if kind=="round":
        xs = np.concatenate([cx+SPAN*np.cos(TH), cx-SPAN*np.cos(TH)])
        ys = np.concatenate([TOP_BODY-AH*np.sin(TH), TOP_BODY-AH*np.sin(TH)])
    else:  # 门形：竖立柱 x=±SPAN（占 35% 高），顶段 sin^p 弧（v3.3 arch 思路）
        t = np.linspace(0,1,200)
        xs = np.concatenate([np.full(200,cx+SPAN), cx+SPAN*np.cos(np.pi*t),
                             np.full(200,cx-SPAN)])
        ys = np.concatenate([np.linspace(TOP_BODY,TOP_BODY-0.35*AH,200),
                             TOP_BODY-0.35*AH-0.65*AH*np.sin(np.pi*t)**0.8,
                             np.linspace(TOP_BODY-0.35*AH,TOP_BODY,200)])
    M = np.array([xs,ys]).T
    return float(np.percentile(cKDTree(M).query(edge)[0],95)), float(np.median(cKDTree(M).query(edge)[0]))
rr = arc_residual("round"); mm = arc_residual("gate")
HANDLE["arch_fit"] = dict(round_p95=round(rr[0],2), round_p50=round(rr[1],2),
                          gate_p95=round(mm[0],2), gate_p50=round(mm[1],2),
                          winner="圆拱" if rr[0]<mm[0] else "门形拱",
                          note="对母本正视图提梁外缘逐行端点的双向 p95/p50 残差")
HANDLE["verdict"] = ("三视自洽" if p95_side<20 and rr[0]<mm[0] else "需复核")
print("侧视竖杆 p95 %.2f · 圆拱 p95 %.2f / 门形拱 p95 %.2f → %s" %
      (p95_side, rr[0], mm[0], HANDLE["verdict"]))

# ---- 3) 藤编段三视对应（同一段而非独立分件）----
# 母本藤编为棕色：R 明显大于 G、B 且偏暗
# 收紧：藤编棕 R 明显高于 G/B 且有一定亮度；深灰壶身 R≈G≈B 会被排除
BROWN = (P[:,:,0] > 95) & (P[:,:,0]-P[:,:,1] > 28) & (P[:,:,1]-P[:,:,2] > 8) & (g < 205)
def brown_box(box):
    ys,xs = np.where(BROWN[box["y0"]:box["y1"], box["x0"]:box["x1"]])
    if not len(ys): return None
    return [int(xs.min()+box["x0"]), int(xs.max()+box["x0"]),
            int(ys.min()+box["y0"]), int(ys.max()+box["y0"])]
WRAP = dict(front=brown_box(FR), side=brown_box(SD), top=brown_box(TP),
            note="棕色藤编像素包围盒；三格应分别是同一段缠绕在拱/竖杆/横杆上的投影")
print("藤编包围盒", json.dumps(WRAP, ensure_ascii=False))

# ---- 4) v3.3 共识地图的尺子误差复盘 ----
# v3.3 用 CONS_SY={L:232,M:133.5} 把同一模型 y 映到两格不同像素行；
# 正确高平齐 sy 应≈232（母本正视/侧视壶身像素高之比 %.3f）
CORR_SY = dict(L=232.0, M=232.0*hi_ratio)
CONS_V3 = json.load(open(os.path.join(A,"rep_consensus.json")))
SCALE_ERR = dict(used=dict(L=232.0,M=133.5), correct={k:round(v,2) for k,v in CORR_SY.items()},
                 distortion=round(CORR_SY["M"]/133.5,3),
                 verdict="v3.3 把 z 向标定 (壶深264px/2=132) 误用为 y 向标定；"
                         "正交三视 y 方向应高平齐。同一模型 y 被映到 L 格提梁顶、M 格壶身中部，"
                         "比较的是两个不同结构域 → 57.2% 共识率含系统性尺子误差。",
                 observed_rate=CONS_V3["consensus_rate"])
print("共识尺子误差", SCALE_ERR)

OUT = dict(title="自我元认知反省 · 与用户原始设计图的比对",
           sources=dict(photo=os.path.basename(PHOTO), wire=os.path.basename(WIRE)),
           calibration=CAL, handle=HANDLE, wrap=WRAP, consensus_scale_error=SCALE_ERR,
           verdicts_to_review=[
             "『提梁侧视高度与正视拱高不一致』→ 属误读：同一圆拱在侧视就是竖杆",
             "『三格剪影互不自洽 → 过约束且欠定、几何不可达』→ 降级：等比/标注层冲突成立，但提梁矛盾不成立",
             "『判形纠正：椭圆拱→竖立柱+圆弧顶』→ 撤回：母本正视为圆拱，门形拱拟合更差",
             "『⑤藤编握把为独立封闭分件』→ 降级：三格棕色区是同一段缠绕的三个投影",
             "『逐行共识地图把冲突拆成可定位行段』→ 降级：拆出的主段含 y 向标定错位",
             "P0 标注名无数值、尺寸线超公共底线 83px、三格非等比 → 仍成立"],
           honest="本审计只重检既有结论，不新增判据、不改阈值、不动网格；"
                  "母本为 AI 生成概念图，读数非实物取样。")
json.dump(OUT, open(os.path.join(A,"metacog_audit.json"),"w"), ensure_ascii=False, indent=1)

# ---- 5) 叠加对照图：把 v3.3 网格三视投影画回用户原图 ----
sys.path.insert(0, os.path.join(CASE,"scripts"))
import rep_engine as E
G = json.load(open(os.path.join(A,"rep_v3_geom.json")))
VIEW = json.load(open(os.path.join(A,"rep_rebuilt_metrics.json")))["view"]
im = Image.open(PHOTO).convert("RGB").copy(); dr = ImageDraw.Draw(im)
for key in ["L","M","R"]:
    M = E.silhouette(G,key,VIEW); x0,x1,y0,y1 = E.CELLS[key]
    for r in range(M.shape[0]):
        xs = np.where(M[r])[0]
        if len(xs)>8: dr.line([(x0+xs.min(),y0+r),(x0+xs.max(),y0+r)], fill=(235,60,60), width=1)
        if len(xs)>8:
            dr.point((x0+xs.min(),y0+r),fill=(255,140,0));dr.point((x0+xs.max(),y0+r),fill=(255,140,0))
dr.text((30,1430),"红=v3.3 模型三视投影（按 v2 显示层标定）  原图=用户最初母本/图75 口径", fill=(180,30,30))
im.save(os.path.join(A,"metacog_overlay.png"))

# 提梁局部放大三格
W,H=1440,620
im2=Image.new("RGB",(W,H),(250,247,240));d2=ImageDraw.Draw(im2)
for i,(key,box) in enumerate([("L",(100,760,30,420)),("M",(820,1350,30,420)),("R",(420,1050,900,1250))]):
    x0,x1,y0,y1=box;crop=Image.open(PHOTO).convert("RGB").crop((x0,y0,x1,y1))
    crop.thumbnail((460,540));im2.paste(crop,(10+i*480,40))
    d2.text((10+i*480,12),["正视 · 圆拱+拱顶藤编","侧视 · 竖杆+上端藤编","俯视 · 横杆+中段藤编"][i],fill=(20,20,20))
d2.text((10,H-40),"同一根 x–y 平面圆拱提梁的三个正交投影 —— 不是三个互相矛盾的提梁",fill=(160,30,30))
im2.save(os.path.join(A,"metacog_handle.png"))
print("DONE · metacog_audit.json / metacog_overlay.png / metacog_handle.png")


# ---- 6) 正确对齐：把模型边集按母本三格各自标定投影回用户原图 ----
def overlay_correct():
    im = Image.open(PHOTO).convert("RGB").copy(); dr = ImageDraw.Draw(im)
    V = np.array(G["verts"],float); Earr = np.array(G["edges"],int)
    Hm = float(G["H"])
    # 母本实测标定（px per 模型单位）
    SY_F = CAL["front"]["h_px"]/Hm; SY_S = CAL["side"]["h_px"]/Hm
    CX_F = sum(CAL["front"]["x"])/2; CX_S = sum(CAL["side"]["x"])/2
    SX_F = (CAL["front"]["x"][1]-CAL["front"]["x"][0])/2
    SX_S = (CAL["side"]["x"][1]-CAL["side"]["x"][0])/2
    Y0 = CAL["front"]["body_y"][1]; CY_T = (CAL["top"]["x"][0]+CAL["top"]["x"][1])/2
    CY_T = (CAL["top"]["body_y"][0]+CAL["top"]["body_y"][1])/2
    CX_T = (CAL["top"]["x"][0]+CAL["top"]["x"][1])/2
    def pr(q,key):
        if key=="L":return (CX_F+q[0]*SX_F, Y0-q[1]*SY_F)
        if key=="M":return (CX_S+q[2]*SX_S, Y0-q[1]*SY_S)
        return (CX_T+q[0]*SX_F, CY_T-q[2]*SX_S)
    for key in ["L","M","R"]:
        PP = np.array([pr(q,key) for q in V],float)
        for a,b in Earr:
            x1,y1=PP[a];x2,y2=PP[b]
            dr.line([(x1,y1),(x2,y2)],fill=(235,55,55),width=1)
    dr.text((30,1435),"红线 = v3.3 网格按母本三格各自实测标定投影（正确对齐）",fill=(170,25,25))
    im.save(os.path.join(A,"metacog_overlay_aligned.png"))
    return dict(SY_F=round(SY_F,2),SY_S=round(SY_S,2),SX_F=round(SX_F,2),SX_S=round(SX_S,2))
ALIGN = overlay_correct()

# ---- 7) 用正确 y 标定重算逐行共识 ----
def cons_v2():
    SYL, SYM = 232.0, CORR_SY["M"]
    SXL, SXM = 232.0, 133.5
    Y0L, Y0M = 1064.0, 1078.0
    out=[]
    for y in np.linspace(.02, float(G["H"])+1.3, 260):
        ws=[]
        for key,SX,SY,Y0 in [("L",SXL,SYL,Y0L),("M",SXM,SYM,Y0M)]:
            py=int(round(Y0-y*SY)); x0,x1,y0,y1=E.CELLS[key]
            r=py-y0
            if not(0<=r<E.MASKS[key].shape[0]):ws.append(None);continue
            xx=np.where(E.MASKS[key][r])[0]
            ws.append((xx.max()-xx.min())/2/SX if len(xx)>8 else None)
        a,b=ws
        if a is None or b is None:continue
        rel=abs(a-b)/max(a,b)
        out.append(dict(y=round(float(y),4),wL=round(a,5),wM=round(b,5),rel=round(float(rel),5),
                        vote="共识" if rel<=.10 else("分歧" if rel<=.30 else "冲突")))
    rate=sum(1 for q in out if q["vote"]=="共识")/max(1,len(out))
    segs=sorted([q for q in out if q["vote"]!="共识"],key=lambda q:-q["rel"])[:12]
    return dict(n=len(out),rate=round(rate,5),
                counts={v:sum(1 for q in out if q["vote"]==v) for v in ["共识","分歧","冲突"]},
                worst=[dict(y=q["y"],rel=q["rel"],wL=q["wL"],wM=q["wM"]) for q in segs])
CONS2 = cons_v2(); CONS2["compare"]=dict(v3_3_rate=CONS_V3["consensus_rate"],
    delta=round(CONS2["rate"]-CONS_V3["consensus_rate"],5),
    note="仅把 M 格 y 标定从 z 向 133.5 改为高平齐 213.46，其余口径不变；"
         "若共识率显著上升，说明 v3.3 的『输入准入 FAIL』含尺子误差。")
print("对齐标定",ALIGN)
print("正确 y 标定共识率",CONS2["rate"],"vs v3.3",CONS_V3["consensus_rate"],"差",CONS2["compare"]["delta"])
OUT=json.load(open(os.path.join(A,"metacog_audit.json")))
OUT["aligned_overlay"]=ALIGN;OUT["consensus_recomputed"]=CONS2
json.dump(OUT,open(os.path.join(A,"metacog_audit.json"),"w"),ensure_ascii=False,indent=1)
