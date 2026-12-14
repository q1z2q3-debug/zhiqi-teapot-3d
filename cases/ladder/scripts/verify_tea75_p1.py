# -*- coding: utf-8 -*-
"""进阶阶梯 P1 · 判据与闸门（复现链确定性）。输出 tea75_p1_eval.json / tea75_p1_gate.json"""
import json, os, sys, re, hashlib, subprocess, xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
SHOTS = os.path.join(CASE, "docs", "screenshots")
G = json.load(open(os.path.join(A, "tea75_prism_geom.json")))
M = json.load(open(os.path.join(A, "tea75_uv_measure.json")))
P0 = json.load(open(os.path.join(A, "tea75_calib.json")))
AT = json.load(open(os.path.join(A, "tea75_attrib.json")))
CD = json.load(open(os.path.join(A, "tea75_candidates.json")))
TE = json.load(open(os.path.join(A, "tea75_topo_edges.json")))
TV = json.load(open(os.path.join(A, "tea75_topo_views.json")))
VF = json.load(open(os.path.join(A, "tea75_verify.json")))
H = open(os.path.join(A, "铸铁壶_分段棱线.html"), encoding="utf-8").read()
SVG = open(os.path.join(A, TV["svg"]), encoding="utf-8").read()
DOC = open(os.path.join(CASE, "docs", "进阶阶梯-P1铸铁壶.md"), encoding="utf-8").read() if os.path.exists(os.path.join(CASE, "docs", "进阶阶梯-P1铸铁壶.md")) else ""

CK = []
def ck(n, e, g, ok): CK.append([n, bool(ok), str(e), str(g)])

# --- 证据与口径 ---
ck("P0 标注一致性仍 FAIL（不追认）", "FAIL", P0["verdict"]["consistency"], P0["verdict"]["consistency"] == "FAIL")
ck("P0 判据/闸门仍全绿", "19/19 6/6",
   json.load(open(os.path.join(A, "ladder_p0_eval.json")))["pass_n"],
   json.load(open(os.path.join(A, "ladder_p0_eval.json")))["pass_n"] == 19)
ck("双证据层 NOT_COMPARABLE（不混算）", "NOT_COMPARABLE",
   [q["px"] for q in M["readings"] if q["name"] == "双证据层直壁相对差"][0],
   [q["px"] for q in M["readings"] if q["name"] == "双证据层直壁相对差"][0] == "NOT_COMPARABLE")
ck("撤出账本留痕（首版假读数 1.78776）", True, M["evidence_layers"]["withdrawn"]["first_value"],
   M["evidence_layers"]["withdrawn"]["first_value"] == 1.78776)
ck("逐行实测 14 项", 14, M["n"], M["n"] == 14)
ck("稳健窗口 10 行 + 离群登记", 10, M["prism"]["robust_window"],
   M["prism"]["robust_window"] == 10 and len(M["prism"]["outliers"]) >= 2)
ck("离群环由遮挡行引起（幅度 > .15）", True,
   max(abs(q["r"]-q["raw"]) for q in M["prism"]["outliers"]),
   max(abs(q["r"]-q["raw"]) for q in M["prism"]["outliers"]) > .15)

# --- 网格 ---
ck("自检 11/11", "11/11", f"{G['selfcheck']['pass_n']}/{G['selfcheck']['check_n']}",
   G["selfcheck"]["pass_n"] == 11 == G["selfcheck"]["check_n"])
ck("24 环 × 64 点分段轮廓", "24×64", f"{G['n_ring']}×{G['seg']}",
   G["n_ring"] == 24 and G["seg"] == 64)
ck("削角比例来自逐行实测", M["prism"]["cham_frac"], G["cham"], G["cham"] == M["prism"]["cham_frac"])
ck("环半宽哈希一致", G["ring_sha16"], hashlib.sha256(json.dumps(M["prism"]["rings"]).encode()).hexdigest()[:16],
   G["ring_sha16"] == hashlib.sha256(json.dumps(M["prism"]["rings"]).encode()).hexdigest()[:16])
ck("4 分件 / 5 封闭子壳 Σχ 10", "10", G["chi"], G["chi"] == 10 and len(G["parts"]) == 4)
ck("② 壶盖含两子壳 χ4", 4, [q["chi"] for q in G["parts"] if q["id"] == 2][0],
   [q["chi"] for q in G["parts"] if q["id"] == 2][0] == 4)
ck("边界 0 / 零面积 0（各分件）", "0/0", f"{G['BND']}/{G['ZERO']}",
   G["BND"] == 0 and G["ZERO"] == 0 and all(q["BND"] == 0 and q["ZERO"] == 0 for q in G["parts"]))
ck("完整边集 = E", G["E"], len(TE["edges"]), len(TE["edges"]) == G["E"])
ck("藤绕纹/盖口圆为叠加层不进网格", True, "叠加层" in G["parts"][1]["note"] and "叠加层" in G["parts"][3]["note"],
   "叠加层" in G["parts"][1]["note"] and "叠加层" in G["parts"][3]["note"])

# --- 归因与候选 ---
ck("分区归因 PARTIAL 0/4（FAIL 如实留）", "PARTIAL 0/4", f"{AT['verdict']} {AT['pass_n']}/{AT['check_n']}",
   AT["verdict"] == "PARTIAL" and AT["pass_n"] == 0 and AT["check_n"] == 4)
ck("归因阈值 12 px 预注册", 12, "12 px" in AT["rule"], "12 px" in AT["rule"])
ck("四区逐项 p95 真算", 4, sum(1 for q in AT["regions"].values() if "p95" in q),
   all("p95" in q for q in AT["regions"].values()))
ck("单变量候选 24 个", 24, CD["n"], CD["n"] == 24)
ck("候选基线 = 归因提梁拱 p95（同源尺子）", AT["regions"]["提梁拱"]["p95"], CD["decision"]["baseline"]["p95"],
   abs(CD["decision"]["baseline"]["p95"]-AT["regions"]["提梁拱"]["p95"]) < .01)
ck("最优候选改善但超阈值 → 否决替换", "replace=False", f"{CD['decision']['best']['p95']}/{CD['decision']['replace']}",
   CD["decision"]["best"]["p95"] > 12 and CD["decision"]["replace"] is False)
ck("成品网格不因候选改动", True, "不替换" in CD["decision"]["reason"] or "不进成品" in CD["honest"],
   "不替换" in CD["decision"]["reason"] or "不进成品" in CD["honest"])

# --- 矢量与页面 ---
try: R = ET.fromstring(SVG); PARSE = True
except Exception: R = None; PARSE = False
NS = "{http://www.w3.org/2000/svg}"
PATHS = R.findall(".//"+NS+"path") if PARSE else []
IMGS = R.findall(".//"+NS+"image") if PARSE else []
NCMD = sum(len(re.findall(r"[ML]", q.get("d", ""))) for q in PATHS)
EXP_CMD = 2*(TV["n_segments"]+8)
ck("SVG 合法 XML 且纯矢量", "OK / image 0", f"{PARSE}/{len(IMGS)}", PARSE and not IMGS)
ck("SVG 零外链", 0, SVG.count('href="http')+SVG.count('src="http'), SVG.count('href="http')+SVG.count('src="http') == 0)
ck("四视图逐视全画 23008 线段", EXP_CMD, NCMD, TV["n_segments"] == 4*G["E"] and NCMD == EXP_CMD)
ck("深度五档同一比例", "5/200", f"{TV['n_levels']}/{TV['scale']}", TV["n_levels"] == 5 and TV["scale"] == 200)
ck("页面四档齐备", 4, sum(1 for q in ("drawSolid","drawWire","drawTopo4","drawWire3D") if q in H),
   all(q in H for q in ("drawSolid","drawWire","drawTopo4","drawWire3D")))
ck("页面零外链", 0, H.count('src="http')+H.count('href="http'), H.count('src="http')+H.count('href="http') == 0)
ck("运行时四档截图齐备", 4, len(VF["modes"]), len(VF["modes"]) == 4)
ck("自由旋转实测", "|Δ|>0.5", f"{VF['rot']['dyaw']}/{VF['rot']['dpitch']}",
   abs(VF["rot"]["dyaw"]) > .5 and abs(VF["rot"]["dpitch"]) > .1)
ck("F 抽稀 / Q 剔背面 / R 自转", "1918/True/True",
   f"{VF['rot']['sparse_n']}/{VF['rot']['cull']}/{VF['rot']['spin']}",
   VF["rot"]["sparse_n"] == len(G["topo"]) and VF["rot"]["cull"] and VF["rot"]["spin"])
ck("旋转/剔背面/衬底截图齐备", 3,
   sum(1 for q in ("shot_rotated.png","shot_cull.png","shot_ref.png") if os.path.exists(os.path.join(SHOTS, q))),
   all(os.path.exists(os.path.join(SHOTS, q)) for q in ("shot_rotated.png","shot_cull.png","shot_ref.png")))
ck("HUD 常显 PARTIAL 与不得标复刻完成", True,
   "分区归因 PARTIAL" in VF["hud"] and "不得标复刻完成" in VF["foot"],
   "分区归因 PARTIAL" in VF["hud"] and "不得标复刻完成" in VF["foot"])
ck("移动端 390 宽无溢出", False, VF["mobile"]["overflow"], VF["mobile"]["overflow"] is False)
ck("控制台零报错", 0, len(VF["errs"]), len(VF["errs"]) == 0)
ck("P1 文档三级跳与边界齐备", True, "P1" in DOC and "不得标复刻完成" in DOC,
   "P1" in DOC and "不得标复刻完成" in DOC)

PASS = sum(1 for q in CK if q[1])
json.dump(dict(verdict="PASS" if PASS == len(CK) else "PARTIAL", pass_n=PASS, check_n=len(CK), checks=CK),
          open(os.path.join(A, "tea75_p1_eval.json"), "w"), ensure_ascii=False, indent=1)

# ---- 闸门：全链重跑确定性 ----
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
FILES = ("tea75_uv_measure.json", "tea75_prism_geom.json", "tea75_attrib.json",
         "tea75_candidates.json", TV["svg"], "铸铁壶_分段棱线.html")
BEFORE = {q: sha(os.path.join(A, q)) for q in FILES}
for s in ("measure_tea75_uv", "build_tea75_prism", "topo_tea75", "candidates_tea75", "build_tea75_html"):
    subprocess.run([sys.executable, os.path.join(HERE, s+".py")], capture_output=True, check=True)
AFTER = {q: sha(os.path.join(A, q)) for q in FILES}
GATES = [
    ("判据全绿", PASS == len(CK)),
    ("P0 FAIL 未被追认", P0["verdict"]["consistency"] == "FAIL"),
    ("双证据层不混算", "NOT_COMPARABLE" in json.dumps(M["readings"])),
    ("网格自检与 5 子壳", G["selfcheck"]["pass_n"] == 11 and G["chi"] == 10 and G["BND"] == 0),
    ("分区归因 PARTIAL 0/4 未包装", AT["verdict"] == "PARTIAL" and AT["pass_n"] == 0),
    ("候选否决替换且成品不动", CD["decision"]["replace"] is False),
    ("SVG 纯矢量线段数一致", PARSE and not IMGS and NCMD == EXP_CMD),
    ("页面零外链且旋转实测", H.count('href="http') == 0 and abs(VF["rot"]["dyaw"]) > .5),
    ("移动端与控制台", VF["mobile"]["overflow"] is False and len(VF["errs"]) == 0),
    ("复现链确定性（6 产物 md5 不变）", BEFORE == AFTER),
]
GP = sum(1 for _, ok in GATES if ok)
json.dump(dict(verdict="PASS" if GP == len(GATES) else "FAIL", pass_n=GP, check_n=len(GATES),
               gates=[[n, bool(o)] for n, o in GATES], deterministic=BEFORE == AFTER),
          open(os.path.join(A, "tea75_p1_gate.json"), "w"), ensure_ascii=False, indent=1)
print("EVAL_TEA75_P1", "PASS" if PASS == len(CK) else "PARTIAL", PASS, "/", len(CK))
for q in CK:
    if not q[1]: print("  FAIL", q[0], q[3])
print("GATE", "PASS" if GP == len(GATES) else "FAIL", GP, "/", len(GATES), "· 确定性", BEFORE == AFTER)
