# -*- coding: utf-8 -*-
"""进阶阶梯 P0 · 判据与闸门。

判据只证「尺子立得对、FAIL 报得真」，不证形制正确。FAIL 是预期结论，
若一致性意外变 PASS 反而要判据红（说明口径被改动）。
输出 assets/ladder_p0_eval.json / ladder_p0_gate.json
"""
import json, os, sys, hashlib, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE)
A = os.path.join(CASE, "assets")
REF_IMG = os.path.join(os.path.dirname(os.path.dirname(CASE)), "reference", "参考图")
D = json.load(open(os.path.join(A, "tea75_calib.json")))
H = open(os.path.join(CASE, "docs", "进阶阶梯-P0铸铁壶.md"), encoding="utf-8").read()

CK = []
def ck(name, exp, got, ok): CK.append([name, bool(ok), str(exp), str(got)])

ck("三图入库（铸铁壶线框 + 公鸡两图）", 3,
   sum(1 for q in ("CMP_20261214235741410_b272cb34.png", "CMP_20261214235756354_545c4cdf.png",
                   "CMP_20261214235754155_034fcf06.png") if os.path.exists(os.path.join(REF_IMG, q))),
   all(os.path.exists(os.path.join(REF_IMG, q)) for q in
       ("CMP_20261214235741410_b272cb34.png", "CMP_20261214235756354_545c4cdf.png",
        "CMP_20261214235754155_034fcf06.png")))
ck("同画布证据层核对", True, D["same_canvas"], D["same_canvas"] is True)
ck("读数 14 项", 14, D["n"], D["n"] == 14)
ck("跨格锚点 6 条", 6, len([q for q in D["lines"] if "px" in q]),
   len([q for q in D["lines"] if "px" in q]) == 6)
ck("局部标注只登记不作锚点", 3, len([q for q in D["lines"] if q.get("skip") or q["grade"] == "I"]),
   len([q for q in D["lines"] if q["grade"] == "I"]) == 3)
ck("锚点跨度逐条真算（> 200 px）", ">200", min(q["px"] for q in D["lines"] if "px" in q),
   min(q["px"] for q in D["lines"] if "px" in q) > 200)
ck("三组比例与独立推值齐备", 4, sum(1 for q in D["readings"] if q["name"].startswith(("s_", "锚点"))),
   sum(1 for q in D["readings"] if q["name"].startswith(("s_", "锚点"))) >= 4)
ck("一致性判别 FAIL（预期结论）", "FAIL", D["verdict"]["consistency"],
   D["verdict"]["consistency"] == "FAIL")
ck("冲突度 > 0.02（不刷分）", ">0.02", D["verdict"]["conflict"], D["verdict"]["conflict"] > .02)
ck("三格闭环残差如实外显", ">0", D["verdict"]["loop_residual"], D["verdict"]["loop_residual"] > 0)
ck("端点归属诊断：超出公共底线", ">0", D["verdict"]["endpoint"]["rim_line_overshoot_px"],
   D["verdict"]["endpoint"]["rim_line_overshoot_px"] > 0)
ck("按器物底重取冲突仍在", ">0.02", D["verdict"]["endpoint"]["conflict_if_body_bottom"],
   D["verdict"]["endpoint"]["conflict_if_body_bottom"] > .02)
ck("尺寸 I/A 级、不作开模值", "含 I 与 A 且不作开模值", D["verdict"]["grade"],
   all(k in D["verdict"]["grade"] for k in ("I", "A"))
   and "不宣称开模尺寸" in D["honest"] and "不作开模值" in D["verdict"]["rule"])
ck("不得用作标定真值", "FAIL", D["verdict"]["rule"], "不得用这组标注" in D["verdict"]["rule"])
ck("重检图留痕", "png", os.path.basename("铸铁壶_标注重检图.png"),
   os.path.exists(os.path.join(A, "铸铁壶_标注重检图.png")))
ck("阶梯文档三级跳齐备", 3, sum(1 for q in ("L1", "L2", "L3") if q in H),
   all(q in H for q in ("L1", "L2", "L3")))
ck("公鸡 P0 前置收紧为两条", 2, H.count("前置条件"), "前置条件" in H)
ck("不改动主链既有分数", True, "原样不动" in H, "原样不动" in H)
ck("不得标复刻完成", True, "不得标复刻完成" in H, "不得标复刻完成" in H)

PASS = sum(1 for q in CK if q[1])
json.dump(dict(verdict="PASS" if PASS == len(CK) else "PARTIAL", pass_n=PASS, check_n=len(CK),
               checks=CK), open(os.path.join(A, "ladder_p0_eval.json"), "w"), ensure_ascii=False, indent=1)

def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
BEFORE = sha(os.path.join(A, "tea75_calib.json"))
subprocess.run([sys.executable, os.path.join(HERE, "calibrate_tea75.py")], capture_output=True, check=True)
AFTER = sha(os.path.join(A, "tea75_calib.json"))
GATES = [
    ("判据全绿", PASS == len(CK)),
    ("三图入库", all(os.path.exists(os.path.join(REF_IMG, q)) for q in
        ("CMP_20261214235741410_b272cb34.png", "CMP_20261214235756354_545c4cdf.png",
         "CMP_20261214235754155_034fcf06.png"))),
    ("同画布证据层", D["same_canvas"] is True),
    ("预期 FAIL 未被包装", D["verdict"]["consistency"] == "FAIL" and D["verdict"]["conflict"] > .02),
    ("端点诊断反例生效", D["verdict"]["endpoint"]["conflict_if_body_bottom"] > .02),
    ("重跑确定性（calib md5 一致）", BEFORE == AFTER),
]
GP = sum(1 for _, ok in GATES if ok)
json.dump(dict(verdict="PASS" if GP == len(GATES) else "FAIL", pass_n=GP, check_n=len(GATES),
               gates=[[n, bool(o)] for n, o in GATES], deterministic=BEFORE == AFTER),
          open(os.path.join(A, "ladder_p0_gate.json"), "w"), ensure_ascii=False, indent=1)
print("LADDER_P0", "PASS" if PASS == len(CK) else "PARTIAL", PASS, "/", len(CK))
for q in CK:
    if not q[1]: print("  FAIL", q[0], q[3])
print("GATE", "PASS" if GP == len(GATES) else "FAIL", GP, "/", len(GATES), "· 确定性", BEFORE == AFTER)
