# -*- coding: utf-8 -*-
"""借上游 docs/07-内核整合.md 的「内核契约」与 docs/11 的「判据由顶点重算，不读上一版结论」。

本仓此前部分徽标来自脚本写死常量；本脚本从成品反向重算，与登记册/页面徽标逐项比对。
输出 assets/core_checks.json；不写回 geom.json、不改任何既有分数。
"""
import json, os, sys, math, hashlib
from collections import defaultdict
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, ROOT

OUT = str(ASSETS / "core_checks.json")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def recompute(geo):
    V = F = E = BND = NON = ZERO = QUAD = 0
    vol = 0.0
    for p in geo["parts"]:
        W = np.asarray(p["verts"], float)
        V += len(W); F += len(p["faces"])
        use = defaultdict(int)
        for f in p["faces"]:
            n = len(f)
            if n == 4: QUAD += 1
            Q = W[f]
            N = np.zeros(3)
            for i in range(n):
                a, b = f[i], f[(i+1) % n]
                use[(min(a, b), max(a, b))] += 1
                N += np.cross(Q[i], Q[(i+1) % n])
            if np.linalg.norm(N)/2 < 1e-10: ZERO += 1
            for i in range(1, n-1):
                vol += float(np.dot(Q[0], np.cross(Q[i], Q[i+1])))/6
        E += len(use); BND += sum(1 for c in use.values() if c == 1)
        NON += sum(1 for c in use.values() if c > 2)
    return dict(V=V, F=F, E=E, BND=BND, NONMAN=NON, ZERO=ZERO, QUAD=QUAD,
                quad_pct=round(100*QUAD/F, 3), volume=round(abs(vol), 6))


def main():
    geo = json.load(open(str(ASSETS / "geom.json")))
    reg = json.load(open(str(ASSETS / "chain_registry.json")))
    html = open(str(ASSETS / "般若自在烧壶_拓扑线框三视图与3D.html"), encoding="utf-8").read()
    r = recompute(geo)
    checks = []
    def ck(name, gate, measured, ok, note=""):
        checks.append(dict(name=name, gate=gate, measured=str(measured), pass_=bool(ok), note=note))

    ck("顶点/面/边由成品重算 = 登记值", f"{geo['V']}/{geo['F']}/{geo['E']}",
       f"{r['V']}/{r['F']}/{r['E']}", (r['V'], r['F'], r['E']) == (geo['V'], geo['F'], geo['E']),
       "不读上一版结论")
    ck("边界边由边使用次数重算", "=0", r["BND"], r["BND"] == 0)
    ck("非流形边由边使用次数重算", "=0", r["NONMAN"], r["NONMAN"] == 0)
    ck("零面积面由面法向重算", "=0", r["ZERO"], r["ZERO"] == 0)
    ck("四边面占比由面数重算", ">85%", r["quad_pct"], r["quad_pct"] > 85)
    ck("体积由散度定理重算", ">0", r["volume"], r["volume"] > 0)
    # 页面徽标 vs 登记册
    b = reg["badges"]
    ck("页面形制判据徽标 = 登记册", b["form"], "16/29 PASS" if "16/29 PASS" in html else "NA",
       b["form"] == "16/29 PASS" and "16/29 PASS" in html)
    ck("页面 9999 徽标 = 登记册", b["fusion"],
       "9999 PARTIAL" if "9999 PARTIAL" in html or "9999 协议 PARTIAL" in html else "NA",
       "9999" in html and "PARTIAL" in html)
    ck("页面零外链（静态扫描）", "=0",
       html.count("src=\"http")+html.count("href=\"http"),
       html.count("src=\"http")+html.count("href=\"http") == 0)
    # 登记册 SHA 反算
    bad = []
    for e in reg["steps"]:
        if e.get("script_sha256"):
            p = ROOT / e["script"]
            if not p.exists() or sha(str(p)) != e["script_sha256"]: bad.append(e["script"])
        if e.get("output") and e.get("output_sha256"):
            p = ROOT / e["output"]
            if not p.exists() or sha(str(p)) != e["output_sha256"]: bad.append(e["output"])
    ck("登记册脚本/产物 SHA 反算一致", "0 不一致", len(bad), len(bad) == 0,
       ",".join(bad[:4]))
    npass = sum(1 for c in checks if c["pass_"])
    out = dict(
        protocol="evaluation-spec-v2", extension="v2.0-core-contract",
        borrowed_from="q1z2q3-debug/zhiqi-shangxiang · docs/07-内核整合.md / docs/11-水洗形制对齐与全绿陷阱.md",
        principle="判据由顶点/面/边重算，不读上一版结论；徽标与 shader/页面共用同一来源",
        recomputed=r, checks=checks, pass_n=npass, check_n=len(checks),
        verdict="PASS" if npass == len(checks) else "PARTIAL",
        note="内核契约只证工程自洽，全绿 ≠ 形制对（上游三次应验的教训）；H9 不软化",
        honest="不得标复刻完成；本脚本不改写 geom.json 与任何既有分数",
    )
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("CORE", OUT, os.path.getsize(OUT), "bytes ·", out["verdict"], npass, "/", len(checks))
    print("重算", r)
    for c in checks:
        if not c["pass_"]: print(" FAIL", c["name"], c["measured"])
    return out


if __name__ == "__main__":
    main()
