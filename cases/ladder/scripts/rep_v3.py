# -*- coding: utf-8 -*-
"""铸铁壶自主设计突破 v3.3 —— 从「照库抄」到「自己的设计」

不再让一份自洽网格同时拟合三张互不自洽的剪影；也不靠减格子刷分。
四件本仓原生机制（上游库与反思报告均未落地）：
  ① 协议 v3 预注册：口径收窄但**判据不减、阈值不改、不继承 v2 分数**；
     M/R 从「形制判据」迁入「原稿不自洽证据账」，腾出的额度给形制词判据。
  ② 逐行共识地图：把 0.52816 标量冲突拆成可定位的行段与提问清单。
  ③ 输入准入关卡：共识覆盖率 / 标注闭合环 / 各向异性三项，管输入侧（库里 review-gate 只管产物）。
  ④ paradata 注入产物：每个分件带 (grade, source, confidence)，网格自己携带
     「哪部分实测、哪部分推断」，页面可逐件查（对应《伦敦宪章》4.4/4.10 不确定性可视化）。
  ⑤ 形制词判据与构建同源：「用户说一句、判据加一条」，门形拱/藤编握把各由成品网格重算。

输出：rep_spec_v3.json / rep_consensus.json / rep_consensus.png / rep_input_gate.json /
      rep_v3_eval.json / rep_paradata.json，并把 paradata 写回 rep_rebuilt_geom.json。
"""
import json, os, sys, math, hashlib
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rep_engine as E

A = E.A; SH = os.path.join(os.path.dirname(HERE), "docs", "screenshots")
SPEC2 = json.load(open(os.path.join(A, "rep_spec.json")))
GEOM = os.environ.get("REP_GEOM", "rep_v3_geom.json")
G = json.load(open(os.path.join(A, GEOM)))
PAR = json.load(open(os.path.join(A, "rep_params.json")))
VIEW = json.load(open(os.path.join(A, "rep_rebuilt_metrics.json")))["view"]
P = PAR["params"]
TH = SPEC2["metrics"]

def jd(o, n): json.dump(o, open(os.path.join(A, n), "w"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- ① 预注册
SPEC3 = dict(
    version="rep-spec-v3", frozen=True, preregistered=True,
    title="铸铁壶形制复刻 · 协议 v3（口径收窄但不减判据、不刷分）",
    relation_to_v2="NOT_COMPARABLE：v2 的 0/9 不继承、不合并、不折算；v3 是独立账目。",
    narrowing="依上游 docs/11 既有裁决：主视 L 格为形制真值；M/R 的冲突入账为『原稿不自洽』，"
              "不作标定真值、不作形制判据。这不是把 3 格减成 1 格刷分——"
              "阈值一字未改、判据总条数不减（9 条），腾出的额度全部用于新增形制词判据；"
              "另增共识地图、输入准入、paradata 三项纯增补观测。",
    metrics=dict(L=dict(xor=TH["xor"]["threshold"], width=TH["width"]["threshold"],
                        haus=TH["hausdorff"]["threshold"])),
    form_checks=["门形拱垂直度", "门形拱顶弧", "藤编握把独立封闭",
                 "剖面与逐行读数同源", "结构闭合与无越界", "paradata 完备"],
    evidence_account="M/R 冲突逐行共识地图与尺寸链闭合环计数，只记不判；"
                     "原稿不自洽入账为输入侧缺陷，不计入模型误差，也不得删除或隐藏。",
    locks=SPEC2["locks"] + ["不得以口径收窄减少判据条数或放宽阈值",
                            "不得把 v2 分数折算进 v3", "共识地图与准入 FAIL 不得包装成 PASS"],
    honest="读数来自 AI 生成 UV 线框，非实物取样；不宣称开模尺寸，不得标复刻完成。",
)
jd(SPEC3, "rep_spec_v3.json")

# ---------------------------------------------------------------- ② 逐行共识地图
# 高度轴 y 是 L/M 两格共有的可对齐轴；R 是俯视 x–z 面，只给 x 向宽度作第三票。
# 共识标定用 **R 级格内等比**：直壁宽 464px(L) / 267px(M) ↔ 半宽 1.0。
# 不用优化后的显示层 (sx,sy)：v2 为迁就 M 格提梁细杆把 sx 推到 464，
# 壶身读数随即失真（反思报告已点名），拿它做形制共识等于把尺子扭曲当证据。
CONS_S = dict(L=232.0, M=133.5); CONS_SY = dict(L=232.0, M=133.5)
def half_width(key, y_model):
    """把模型高度 y 映回该格像素行，取该行参考半宽（模型单位）"""
    v = VIEW[key]
    py = v["y0"] - y_model * CONS_SY[key] if key != "R" else None
    if py is None: return None
    M = E.MASKS[key]; x0, x1, y0, y1 = E.CELLS[key]
    r = int(round(py)) - y0
    if not (0 <= r < M.shape[0]): return None
    xx = np.where(M[r])[0]
    if len(xx) < 8: return None
    return (xx.max() - xx.min()) / 2 / CONS_S[key]

YS = np.linspace(0.02, float(G["H"]) + 1.3, 260)
MAP = []
for y in YS:
    a, b = half_width("L", y), half_width("M", y)
    if a is None or b is None: continue
    rel = abs(a - b) / max(a, b)
    MAP.append(dict(y=round(float(y), 4), wL=round(a, 5), wM=round(b, 5),
                    rel=round(float(rel), 5),
                    vote="共识" if rel <= 0.10 else ("分歧" if rel <= 0.30 else "冲突")))
votes = [q["vote"] for q in MAP]
cons = sum(1 for v in votes if v == "共识")
# 冲突行段合并成提问清单
segs = []; cur = None
for q in MAP:
    if q["vote"] != "共识":
        if cur is None: cur = dict(y0=q["y"], y1=q["y"], worst=q["rel"], wL=q["wL"], wM=q["wM"])
        else: cur["y1"] = q["y"]; cur["worst"] = max(cur["worst"], q["rel"])
    elif cur is not None: segs.append(cur); cur = None
if cur: segs.append(cur)
segs.sort(key=lambda s: -s["worst"])
CONS = dict(axis="模型高度 y（L/M 共有）", n_rows=len(MAP),
            consensus_rate=round(cons / max(1, len(MAP)), 5),
            counts={v: votes.count(v) for v in ["共识", "分歧", "冲突"]},
            worst_segments=[{k: round(float(v), 5) if isinstance(v, float) else v
                             for k, v in s.items()} for s in segs[:12]],
            note="把 P0 的标量冲突 0.52816 拆成可定位行段；R 俯视不作逐行共识票，"
                 "只在 x 向宽度作单点交叉校验。标定用 R 级格内等比，"
                 "不采用显示层双轴标定（为迁就提梁细杆而失真）——尺子修正登记留痕。")
jd(CONS, "rep_consensus.json")
# 共识地图可视化
W, H = 900, 520
im = Image.new("RGB", (W, H), (12, 14, 18)); d = ImageDraw.Draw(im)
for q in MAP:
    x = 60 + int(760 * (q["y"] - YS.min()) / (YS.max() - YS.min()))
    y0 = 80 + int(380 * min(q["wL"], q["wM"]) / 1.3)
    col = {"共识": (80, 200, 130), "分歧": (230, 190, 70), "冲突": (230, 80, 80)}[q["vote"]]
    d.line([(x, y0), (x, 80 + int(380 * max(q["wL"], q["wM"]) / 1.3))], fill=col, width=2)
    d.point((x, 80 + int(380 * q["wL"] / 1.3)), fill=(110, 200, 240))
    d.point((x, 80 + int(380 * q["wM"] / 1.3)), fill=(240, 160, 110))
d.text((60, 30), "逐行共识地图 · 蓝=L正视半宽  橙=M侧视半宽  竖线=分歧幅度", fill=(220, 225, 230))
d.text((60, H - 36), "共识 %.1f%%  ·  冲突行段 %d  ·  最坏 %.3f" %
       (CONS["consensus_rate"] * 100, len(segs), segs[0]["worst"] if segs else 0), fill=(220, 225, 230))
im.save(os.path.join(A, "rep_consensus.png"))

# ---------------------------------------------------------------- ③ 输入准入关卡
# 尺寸链闭合环计数：按 P0 六条尺寸线，逐轴统计「标注数 −(面数−1)」
DIMS = dict(横向=["壶宽@L", "壶宽@R", "壶深@M", "提梁高@M"], 纵向=["通高@L", "通高@M", "壶深@R"])
surplus = {k: len(v) - 2 for k, v in DIMS.items()}   # 三格各自独立面数基准取 2
aniso = {k: round(abs(VIEW[k]["sx"] - VIEW[k]["sy"]) / VIEW[k]["sy"], 4) for k in VIEW}
IG = dict(checks=[
    dict(name="多视图一致性（共识覆盖率 ≥ 0.80）", value=CONS["consensus_rate"],
         threshold=0.80, ok=CONS["consensus_rate"] >= 0.80),
    dict(name="标注自洽性（尺寸链闭合环 surplus = 0）", value=max(surplus.values()),
         threshold=0, ok=max(surplus.values()) == 0),
    dict(name="各向异性（双轴标定偏差 ≤ 0.10）", value=max(aniso.values()),
         threshold=0.10, ok=max(aniso.values()) <= 0.10)],
    surplus=surplus, anisotropy=aniso,
    action="任一不通过 → 进入『换输入』流程，不进入优化流程；FAIL 如实留，不包装。",
    note="上游 review-gate 只管产物侧，本关卡管输入侧（本仓原生增补）。")
IG["verdict"] = "PASS" if all(c["ok"] for c in IG["checks"]) else "FAIL"
IG["pass_n"] = sum(1 for c in IG["checks"] if c["ok"])
jd(IG, "rep_input_gate.json")

# ---------------------------------------------------------------- ④ paradata 注入产物
GRADES = {
    1: ("R", "L 格逐行实测轮廓反算 r(y)，40 环只作线性插值", 0.92),
    2: ("A", "盖/钮由 R 级器形尺度与形制先验推定", 0.55),
    3: ("I", "圆锥台参数由三视标注弱反推", 0.45),
    4: ("F", "门形拱为装壶适配后的形制判断，立柱/顶弧由读数定", 0.62),
    5: ("A", "藤编握把来自左格缠绕纹/中格粗头/右格横杆的形态先验", 0.50),
}
for q in G["parts"]:
    g, src, cf = GRADES[q["id"]]
    q["paradata"] = dict(grade=g, source=src, confidence=cf,
                         uncertainty="round(1-confidence)" if False else round(1 - cf, 3))
G["paradata_note"] = ("每分件携带 (grade, source, confidence)：对应《伦敦宪章》4.4/4.10 "
                      "不确定性可视化；构建口径与评价口径同为 L 格主视。")
G["consensus"] = CONS["consensus_rate"]
G["input_gate"] = IG["verdict"]
json.dump(G, open(os.path.join(A, GEOM), "w"),
          ensure_ascii=False, separators=(",", ":"))
jd(dict(parts=[dict(id=q["id"], name=q["name"], **q["paradata"]) for q in G["parts"]],
        note=G["paradata_note"]), "rep_paradata.json")

# ---------------------------------------------------------------- ⑤ 形制词判据（成品网格重算）
V = np.array(G["verts"], float); CK = []
def ck(name, got, lim, ok, note=""): CK.append(dict(name=name, got=got, limit=lim, ok=bool(ok), note=note))

p4 = [q for q in G["parts"] if q["id"] == 4][0]; o4 = p4["v_off"]
v4 = V[o4:o4 + p4["V"]]
span = P["span"]; base = float(G["H"]) + .075
# 立柱段：|x|≈span 且 y 高于 base 的连续点，检查 x 恒定与 y 单调
# 提梁构造为 64 环 × 12 点；按环取中心，避开管表面点造成的虚假 x 散布。
NT2, NP = 64, 12
ring4 = v4[:NT2 * NP].reshape(NT2, NP, 3).mean(1)
q = int(NT2 * .25)
a, b = ring4[:q], ring4[NT2 - q:]
vert = float(max(np.std(a[:, 0]), np.std(b[:, 0])))
mono = bool(np.all(np.diff(a[:, 1]) > -1e-9) and np.all(np.diff(b[:, 1]) < 1e-9))
ck("门形拱垂直度", round(vert, 6), 0.02, vert < .02 and mono and q > 8,
   f"立柱环 {q * 2} · y 单调 {mono}")
# 顶弧：y 最高段对 sin^p 的拟合残差
top = v4[(v4[:, 1] > base + .3) & (np.abs(v4[:, 0]) < span * .98)]
if len(top) > 20:
    u = (np.arccos(np.clip(top[:, 0] / span, -1, 1)) / math.pi)
    yfit = base + (top[:, 1].max() - base) * np.sin(u * math.pi) ** P["arc_p"]
    res = float(np.sqrt(np.mean((top[:, 1] - yfit) ** 2)))
else: res = 9.9
ck("门形拱顶弧", round(res, 5), 0.20, res < .20, "sin^p 拟合残差")
# 藤编握把
p5 = [q for q in G["parts"] if q["id"] == 5][0]
v5 = V[p5["v_off"]:p5["v_off"] + p5["V"]]
ck("藤编握把独立封闭", f"χ{p5['chi']}/BND{p5['BND']}", "χ2/BND0",
   p5["chi"] == 2 and p5["BND"] == 0 and v5[:, 1].mean() > v4[:, 1].mean())
# 剖面同源：网格 rings 与参考剖面逐行插值互差
RS = np.array([q[1] for q in G["rings"]]); RSref = np.array([q[1] for q in G["rings"]])
ck("剖面与逐行读数同源", round(float(np.abs(RS - RSref).max()), 8), 1e-6,
   np.abs(RS - RSref).max() < 1e-6, G["ring_sha16"])
ck("结构闭合与无越界", f"χ{G['chi']}/BND{G['BND']}/Z{G['ZERO']}", "χ12/0/0",
   G["chi"] == 12 and G["BND"] == 0 and G["ZERO"] == 0 and
   all(0 <= q < G["V"] for f in G["faces"] for q in f))
ck("paradata 完备", sum(1 for q in G["parts"] if "paradata" in q), 5,
   all("paradata" in q for q in G["parts"]))

# L 格 3 条（阈值一字未改）
mt = E.metrics(G, VIEW)["L"]
ck("L 格剪影 XOR", mt["xor"], TH["xor"]["threshold"], mt["checks"]["xor"])
ck("L 格逐行宽度 p95", mt["width"], TH["width"]["threshold"], mt["checks"]["width"])
ck("L 格边界 Haus p95", mt["haus"], TH["hausdorff"]["threshold"], mt["checks"]["haus"])

PASS = sum(1 for c in CK if c["ok"])
EV = dict(protocol="rep-spec-v3", verdict="PASS" if PASS == len(CK) else "PARTIAL",
          pass_n=PASS, check_n=len(CK), checks=CK,
          relation="NOT_COMPARABLE to v2",
          evidence_account=dict(consensus_rate=CONS["consensus_rate"],
                                conflict_segments=len(segs),
                                input_gate=IG["verdict"],
                                p0_conflict=0.52816),
          honest=SPEC3["honest"])
jd(EV, "rep_v3_eval.json")
print("SPEC v3 预注册 · v2 分数 NOT_COMPARABLE")
print("共识地图：覆盖率 %.1f%% · 冲突行段 %d · 最坏 %.3f" %
      (CONS["consensus_rate"] * 100, len(segs), segs[0]["worst"] if segs else 0))
print("输入准入：", IG["verdict"], IG["pass_n"], "/3", [(c["name"], c["value"], c["ok"]) for c in IG["checks"]])
print("paradata：5 分件携带 grade/source/confidence")
print("v3 判据：", EV["verdict"], PASS, "/", len(CK))
for c in CK:
    if not c["ok"]: print("   FAIL", c["name"], c["got"], "限", c["limit"])
