# -*- coding: utf-8 -*-
"""发布前总闸门：借上游 scripts/gate.py 的「一条命令跑完所有能不能推的判据」口径。

十道闸：静态校验 / 清单一致 / 登记册 / 页面零外链 / 协议冻结 / 洁净沙箱逐字节复现 /
判据徽标 / 观测通道 / 体积预算 / 凭证扫描。任何一道不过，gate_v20.json 记 FAIL 且退出码 1。
本仓与上游两仓并排，不覆盖不合并；凭证只在调用时使用，不写入任何产物。
输出 assets/gate_v20.json。
"""
import json, os, sys, shutil, subprocess, tempfile, hashlib, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, ROOT

OUT = str(ASSETS / "gate_v20.json")
TREE_MAX_MB, GIT_MAX_MB = 60.0, 60.0
rows = []


def add(name, ok, detail=""):
    rows.append(dict(name=name, pass_=bool(ok), detail=str(detail)))
    print("  %s %-12s %s" % ("✓" if ok else "✗", name, detail))


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def du_mb(p, skip_git=False):
    # v2.4 尺子体检：体积预算本意是「工作树净内容」与「.git 历史」各不超过阈值；
    # 旧口径 tree=du_mb(ROOT) 含 .git，与 gitd 双重计数。改为分列，两个阈值不变、不删产物。
    return sum(os.path.getsize(os.path.join(b, f))
               for b, _, fs in os.walk(p) for f in fs
               if (not skip_git or ".git" not in b.split(os.sep))
               and os.path.isfile(os.path.join(b, f)))/1e6


def run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd or str(ROOT), env=env,
                          capture_output=True, text=True, timeout=900)


def main():
    reg = json.load(open(str(ASSETS / "chain_registry.json")))
    core = json.load(open(str(ASSETS / "core_checks.json")))
    fr = json.load(open(str(ASSETS / "frame_readback.json")))
    spec2 = json.load(open(str(ASSETS / "evaluation-spec-v2.json")))

    # 1 静态校验
    p = run([sys.executable, "scripts/core_checks.py"])
    add("静态校验", p.returncode == 0 and core["verdict"] == "PASS",
        core["verdict"]+" "+str(core["pass_n"])+"/"+str(core["check_n"]))

    # 2 清单一致：SYNC_MANIFEST.md 登记的文件集合 vs 工作树集合
    # 自指文件与闸门自身产物除外（清单生成早于闸门，避免自指循环），口径明写
    mani = open(str(ROOT / "SYNC_MANIFEST.md"), encoding="utf-8").read()
    listed = set(re.findall(r"^\| `([^`]+)` \|", mani, re.M))
    SELF = {"SYNC_MANIFEST.md", "assets/sync_manifest.json", "assets/gate_v20.json"}
    listed -= SELF
    actual = set()
    for base, dirs, files in os.walk(str(ROOT)):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules")]
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), str(ROOT)).replace(os.sep, "/")
            if rel not in SELF: actual.add(rel)
    diff = sorted(actual ^ listed)
    add("清单一致", not diff, f"登记 {len(listed)} / 实际 {len(actual)} · 差 {len(diff)}"
        + ("："+",".join(diff[:3]) if diff else ""))

    # 3 登记册
    miss, bad = [], []
    deferred = 0
    for e in reg["steps"]:
        sp = ROOT / e["script"]
        if not sp.exists(): miss.append(e["script"])
        if e.get("output") and not e.get("deferred"):
            op = ROOT / e["output"]
            if not op.exists(): miss.append(e["output"])
            elif e.get("output_sha256") and hashlib.sha256(op.read_bytes()).hexdigest() != e["output_sha256"]:
                bad.append(e["output"])
        if e.get("deferred"): deferred += 1
    add("案例登记", not miss and not bad,
        f"{len(reg['steps'])} 步 · 缺失 {len(miss)} · SHA 不符 {len(bad)} · deferred {deferred}")

    # 4 页面零外链
    h = open(str(ASSETS / "般若自在烧壶_拓扑线框三视图与3D.html"), encoding="utf-8").read()
    ext = h.count('src="http')+h.count("href=\"http")
    add("页面零外链", ext == 0, f"{ext} 个外部引用")

    # 5 协议冻结：v2 inputs 的 SHA 与工作树一致
    bad2 = []
    for k, v in spec2["inputs"]["sha256"].items():
        # 名称到文件的映射按冻结脚本的 files 字典复原
        m = dict(geom="geom.json", handle_strokes="handle_strokes.json", handle_params="handle_params.json",
                 handle_measure="handle_measure.json", calibration="calibration.json", audit="audit.json",
                 eval_v1="eval_v1.json", geom_decomp="geom_decomp.json", skeleton_audit="skeleton_audit.json",
                 stroke_ledger="stroke_ledger.json", spec_v1="evaluation-spec-v1.json")
        p2 = ASSETS / m[k]
        if not p2.exists() or hashlib.sha256(p2.read_bytes()).hexdigest() != v: bad2.append(k)
    add("协议冻结", len(bad2) == 0, f"{len(spec2['inputs']['sha256'])} 份 SHA · 漂移 {len(bad2)}")

    # 6 洁净沙箱逐字节复现：复制 scripts + assets，重跑出图与页面生成，比 md5
    repro = dict()
    with tempfile.TemporaryDirectory(prefix="zhiqi-clean-") as td:
        shutil.copytree(str(ROOT / "scripts"), os.path.join(td, "scripts"),
                        ignore=shutil.ignore_patterns("__pycache__", "_check.js"))
        shutil.copytree(str(ASSETS), os.path.join(td, "assets"))
        # build_html.py 从 reference/参考图 内嵌三格底图，洁净沙箱须带齐依赖（借上游「洁净可复现」口径）
        shutil.copytree(str(ROOT / "reference"), os.path.join(td, "reference"))
        for script, product in [("make_fusion_image.py", "般若自在烧壶_融合互证360环带.png"),
                                ("build_html.py", "般若自在烧壶_拓扑线框三视图与3D.html")]:
            r = run([sys.executable, os.path.join(td, "scripts", script)], cwd=td)
            a = str(ASSETS / product); b = os.path.join(td, "assets", product)
            repro[product] = dict(run_ok=r.returncode == 0,
                                  same=(os.path.exists(b) and md5(a) == md5(b)),
                                  md5=md5(a) if os.path.exists(a) else None)
    ok6 = all(v["run_ok"] and v["same"] for v in repro.values())
    add("洁净沙箱复现", ok6, " / ".join(
        f"{k.split('_')[0]} 跑{'OK' if v['run_ok'] else '失败'}·md5{'同' if v['same'] else '异'}"
        for k, v in repro.items()))

    # 7 判据徽标一致
    b = reg["badges"]
    ok7 = ("16/29 PASS" in h and "9999" in h and "球面" in h
           and b["mesh"].startswith(str(json.load(open(str(ASSETS / "geom.json")))["V"])+" v"))
    add("判据徽标", ok7, b["form"]+" ｜ "+b["mesh"])

    # 8 观测通道（帧回读）
    add("观测通道", fr["verdict"] == "PASS" and fr["ruler_fitness"]["replay_stability"] == "稳定",
        fr["verdict"]+" "+str(fr["pass_n"])+"/"+str(fr["check_n"])+" · 盲区明写")

    # 9 体积预算
    tree = du_mb(str(ROOT), skip_git=True); gitd = du_mb(str(ROOT / ".git")) if (ROOT / ".git").exists() else 0.0
    add("体积预算", tree <= TREE_MAX_MB and gitd <= GIT_MAX_MB,
        f"工作树 {tree:.1f} MB / {TREE_MAX_MB} · .git {gitd:.1f} MB / {GIT_MAX_MB}")

    # 10 凭证扫描（工作树 + 全历史 diff）
    toks = []
    src = "/data/inputs/pypi.txt"
    if os.path.exists(src):
        tx = open(src, encoding="utf-8").read()
        toks = re.findall(r"ghp_[A-Za-z0-9]+", tx)+[l.strip() for l in tx.splitlines() if l.strip().startswith("pypi-")]
    hits = 0
    for base, dirs, files in os.walk(str(ROOT)):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            try: c = open(os.path.join(base, f), "rb").read()
            except Exception: continue
            if any(t.encode() in c for t in toks): hits += 1
    hist = run(["git", "-c", "safe.directory=*", "log", "--all", "-p"]).stdout
    hhits = sum(1 for t in toks if t in hist)
    add("凭证扫描", hits == 0 and hhits == 0, f"工作树 {hits} · 全历史 {hhits}")

    npass = sum(1 for r in rows if r["pass_"])
    out = dict(protocol="evaluation-spec-v2", extension="v2.0-gate", version="v2.0",
               borrowed_from="q1z2q3-debug/zhiqi-shangxiang · scripts/gate.py（发布前总闸门 / 洁净沙箱 md5 逐字节复现 / 清单一致 / 体积预算）",
               gates=rows, pass_n=npass, check_n=len(rows),
               verdict="PASS" if npass == len(rows) else "FAIL",
               clean_repro=repro,
               note="闸门只证「能不能推」，不证形制正确；H1–H9 未解锁，不得标复刻完成",
               honest="上游十二道闸按本仓体量裁为十道；两仓并排不合并")
    json.dump(out, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
    print("GATE", OUT, os.path.getsize(OUT), "bytes ·", out["verdict"], npass, "/", len(rows))
    if npass != len(rows): raise SystemExit(1)
    return out


if __name__ == "__main__":
    main()
