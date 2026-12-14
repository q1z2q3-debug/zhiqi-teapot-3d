# -*- coding: utf-8 -*-
"""v3 突破的实质一刀：口径收窄后，**构建侧也只依主视 L 格优化**。

v2 用「三格缺口和」作优化目标，等于让一份自洽网格向三张互不自洽剪影折中，
L 格（主证据）被 M/R 拖偏——这是 v2 里评价口径与构建口径不一致造成的结构性损耗。
v3 预注册「L 为形制真值」后，优化目标同步改为 L 格同源三项缺口和，
标定固定不动、阈值不变、判据与优化同源；单变量坐标下降，每候选真重建网格、真投影、真算 3 指标。

不改 v2 任何脚本或资产：用 exec 复用 rep_rebuild.py 的几何生成段（只替换参数注入），
最优参数另存 rep_v3_params.json，v2 账本原样留。
"""
import json, os, sys, time, copy
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rep_engine as E

A = E.A; TH = E.SPEC["metrics"]
BASE = json.load(open(os.path.join(A, "rep_params.json")))
VIEW = json.load(open(os.path.join(A, "rep_rebuilt_metrics.json")))["view"]
G0 = json.load(open(os.path.join(A, "rep_rebuilt_geom.json")))

SRC = open(os.path.join(HERE, "rep_rebuild.py"), encoding="utf-8").read()
# 截到契约字段之前；参数注入改为外部传入
CUT = SRC.index('CK=[("参考剖面驱动 40 环"')
BODY = SRC[:CUT].replace('PAR = json.load(open(os.path.join(A,"rep_params.json")))',
                         'PAR = dict(params=_P, view=VIEW3)')
BODY = BODY.replace('print("轮廓行"', '#print("轮廓行"').replace('print("直壁半宽"', '#print("直壁半宽"')
BODY = BODY.replace('print("剖面",NT', '#print("剖面",NT').replace('print("拱顶 y"', '#print("拱顶 y"')

def make(P):
    ns = dict(_P=P, VIEW3=VIEW, A=A, E=E, MASK=E.MASKS["L"],
              os=os, json=json, math=__import__("math"), np=np,
              hashlib=__import__("hashlib"), sys=sys,
              __file__=os.path.join(HERE, "rep_rebuild.py"), __name__="rep_rebuild.geometry")
    exec(compile(BODY, "rep_rebuild.geometry", "exec"), ns)
    return ns["G"]

def cell_loss(G):
    """L 格三项归一化缺口和（与冻结判据同源，只作搜索方向）"""
    k = "L"; R = E.MASKS[k]; M = E.silhouette(G, k, VIEW); x0,x1,y0,y1 = E.CELLS[k]
    xor = float((M ^ R).sum() / max(1, (M | R).sum()))
    wr, wm = R.sum(1), M.sum(1); sel = (wr > 8) & (wm > 8)
    wp = float(np.percentile(np.abs(wm[sel] - wr[sel]) / np.maximum(wr[sel], 1), 95)) if sel.sum() > 10 else 9.99
    def bp(m):
        p = []
        for i in range(m.shape[0]):
            xx = np.where(m[i])[0]
            if len(xx) > 8: p += [[x0 + xx.min(), y0 + i], [x0 + xx.max(), y0 + i]]
        return np.array(p, float)
    X, Y = bp(R), bp(M)
    hp = float(np.percentile(np.concatenate([cKDTree(Y).query(X)[0], cKDTree(X).query(Y)[0]]), 95))
    return (max(0., xor / TH["xor"]["threshold"] - 1) ** 2
            + max(0., wp / TH["width"]["threshold"] - 1) ** 2
            + max(0., hp / TH["hausdorff"]["threshold"] - 1) ** 2), dict(xor=xor, width=wp, haus=hp)

def main():
    t0 = time.time(); P = dict(BASE["params"]); best, bm = cell_loss(G0)
    print("v2 成品在 v3 主视口径下：loss %.4f" % best, {k: round(v, 4) for k, v in bm.items()})
    ERR = []
    LOG = [dict(round=0, loss=round(best, 4), metrics={k: round(v, 5) for k, v in bm.items()}, params=dict(P))]
    for rd in range(1, 4):
        changed = 0
        for name in E.SEARCH:
            lo, hi = E.SPACE[name]; cur = P[name]; b = (best, cur, bm)
            for frac in [0., .15, .3, .5, .7, .85, 1.]:
                for sign in ([-1, 1] if frac else [0]):
                    q = dict(P); q[name] = max(lo, min(hi, cur + sign * frac * (hi - lo) * .4))
                    try: v, m = cell_loss(make(q))
                    except Exception as ex:
                        ERR.append("%s@%s: %s" % (name, frac, ex)); continue
                    if v < b[0] - 1e-7: b = (v, q[name], m)
            if b[1] != cur:
                P[name] = b[1]; best, bm = b[0], b[2]; changed += 1
                print("  %-10s %.5f → %.5f · loss %.3f · L %s" %
                      (name, cur, b[1], best, {k: round(v, 4) for k, v in bm.items()}))
            LOG.append(dict(round=rd, param=name, loss=round(best, 4),
                            metrics={k: round(v, 5) for k, v in bm.items()}, params=dict(P)))
        if changed == 0: break
    if ERR: print("候选异常 %d（不得静默吞）：%s" % (len(ERR), ERR[:3]))
    print("\n最优 loss %.4f · %.1fs · 候选异常 %d" % (best, time.time() - t0, len(ERR)))
    print("L 格：", {k: round(v, 5) for k, v in bm.items()},
          "· 阈值", TH["xor"]["threshold"], TH["width"]["threshold"], TH["hausdorff"]["threshold"])
    json.dump(dict(params=P, view=VIEW, note="v3 构建侧单格优化结果；v2 参数原样保存在 rep_params.json"),
              open(os.path.join(A, "rep_v3_params.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(dict(log=LOG, errors=ERR, errors_must_be_zero=True),
              open(os.path.join(A, "rep_v3_opt_log.json"), "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__": main()
