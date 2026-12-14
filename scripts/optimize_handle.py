# -*- coding: utf-8 -*-
"""v1.4 迭代优化器：坐标下降 + 随机扰动，最大化「几何网格贴合度」。

每轮：写 handle_params.json -> build_geom --geom-only -> score_handle -> 取 grid_score_pct。
逐笔复刻度由描线层保证（恒 100），不进目标；守住网格自检 48/48 与边界边 0。
历史写 assets/handle_opt_log.json，best 参数回写 handle_params.json，支持分批续跑。
"""
import json, os, sys, subprocess, random, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS

P = str(ASSETS / "handle_params.json")
LOG = str(ASSETS / "handle_opt_log.json")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KEYS = [
    ("leaf_radial", 0.035, 0.180),
    ("leaf_bulge",  0.000, 0.220),
    ("leaf_tang",   0.50, 2.80),
    ("leaf_gap",    0.000, 0.030),
    ("lotus_K",     1.50, 3.30),
    ("bud_scale",   0.55, 1.70),
    ("arc_p",       0.35, 1.00),
    ("arc_q",       0.75, 1.35),
]
# 列表型参数：(路径, 索引, 下界, 上界, 相对缩放？)
LIST_KEYS = [
    ("petal_Lp", 0, 0.08, 0.45, False),
    ("petal_Lp", 1, 0.08, 0.45, False),
    ("petal_Wp", 0, 0.020, 0.20, False),
    ("petal_Wp", 1, 0.020, 0.20, False),
    ("petal_alpha", 0, 0.05, 1.30, False),
    ("petal_alpha", 1, 0.05, 1.30, False),
]


def getv(d, name, idx=None):
    return d[name][idx] if idx is not None else d[name]


def setv(d, name, idx, v, lo, hi):
    v = round(max(lo, min(hi, v)), 5)
    if idx is not None: d[name][idx] = v
    else: d[name] = v


def evaluate():
    """跑一次构建 + 评分，返回 (grid_score, ok)。"""
    r = subprocess.run([sys.executable, "scripts/build_geom.py", "--geom-only"],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        return -1, False
    r2 = subprocess.run([sys.executable, "scripts/score_handle.py"],
                        cwd=ROOT, capture_output=True, text=True)
    if r2.returncode != 0:
        return -1, False
    try:
        sc = json.load(open(str(ASSETS / "handle_score.json")))
        ge = json.load(open(str(ASSETS / "geom.json")))
        return sc["grid_score_pct"], (ge["BND"] == 0 and ge["selfcheck"].split("/")[0] == ge["selfcheck"].split("/")[1])
    except Exception:
        return -1, False


def save(d):
    json.dump(d, open(P, "w"), ensure_ascii=False, indent=1)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    random.seed(seed)
    d = json.load(open(P))
    log = json.load(open(LOG)) if os.path.exists(LOG) else {"rounds": [], "best": -1}
    best = log["best"]
    cur, ok = evaluate()
    if not ok:
        print("初始构建失败，退出"); return
    if cur > best: best = cur
    print(f"START grid_score={cur:.3f} best={best:.3f} rounds_done={len(log['rounds'])}", flush=True)
    t0 = time.time()
    for r in range(n):
        # 坐标下降：随机挑一个参数，试 ±step（步长随轮次衰减）
        if random.random() < 0.75:
            k, lo, hi = random.choice(KEYS)
            idx = None
        else:
            k, idx, lo, hi, _ = random.choice(LIST_KEYS)
        old = getv(d, k, idx)
        frac = 0.28*(0.90**(r//12)) + 0.04
        step = (hi-lo)*frac*random.choice([-1, 1])*random.uniform(0.5, 1.4)
        new = max(lo, min(hi, old+step))
        setv(d, k, idx, new, lo, hi)
        save(d)
        val, ok = evaluate()
        if ok and val > cur + 1e-6:
            cur = val
            if val > best: best = val
            action = "ACCEPT"
        else:
            setv(d, k, idx, old, lo, hi)
            save(d)
            cur, _ = evaluate() if not ok else (cur, True)
            action = "reject"
        log["rounds"].append(dict(r=len(log["rounds"])+1, key=k, idx=idx,
                                 old=round(old, 5), new=round(new, 5),
                                 score=round(val, 3), cur=round(cur, 3), action=action))
        log["best"] = best
        json.dump(log, open(LOG, "w"), ensure_ascii=False, separators=(",", ":"))
        if r % 5 == 0 or action == "ACCEPT":
            print(f"r{len(log['rounds']):3d} {k}[{idx}] {old:.4f}->{new:.4f} "
                  f"score={val:.3f} cur={cur:.3f} best={best:.3f} {action} "
                  f"t={time.time()-t0:.0f}s", flush=True)
    # 收尾：用最优参数再跑一次确保落盘
    save(d)
    print(f"DONE best={best:.3f} cur={cur:.3f} rounds={len(log['rounds'])}", flush=True)


if __name__ == "__main__":
    main()
