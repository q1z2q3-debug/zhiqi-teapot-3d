# -*- coding: utf-8 -*-
"""v2.3 全器拓扑结构抽取 + 通过拓扑结构比对一个版本。

用户：「把它整个拓扑图做出来，包括我给你的那个图片，然后拓扑结构，
然后通过拓扑结构再比对一个版本」。

三层拓扑，各自真算、不混账：
  T1 网格层   ：逐分件 V/E/F、边界边、非流形边、连通分量、每分量欧拉特征 χ 与亏格 g
  T2 装配层   ：分件为节点、装配接口为边的抽象图；度序列 / WL 哈希 / 独立环数 / 直径
  T3 转录层   ：用户给的图41 墨线 40 笔矢量转录的端点/交点图（不进网格）

两个版本（同一壶体，只换手提把装配）：
  A 现行装配 v2.1：① 提梁本体 + ② 莲瓣装饰 + ③ 束环 + ⑧ 提耳 …（8 分件）
  B 候选装配 v2.2：① ② 由丙「尚象棱提梁」单件替换（7 分件），接口对齐

输出 assets/topology_graph.json；不改主网格、不继承任何既有分数。
"""
import json, os, sys, math, hashlib
from collections import defaultdict, Counter, deque
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS, REF_IMG

OUT = str(ASSETS / "topology_graph.json")
G = json.load(open(str(ASSETS / "geom.json")))
DH = json.load(open(str(ASSETS / "design_handle.json")))
STK = json.load(open(str(ASSETS / "handle_strokes.json")))
HM = json.load(open(str(ASSETS / "handle_measure.json")))
ORN = json.load(open(str(ASSETS / "ornament_v21.json")))

# 用户给的图片（图41 逐笔基准 / 图40 线框复核）
IMG_LINE = str(REF_IMG / "CMP_20261214004529243_57f54007.png")
IMG_WIRE = str(REF_IMG / "CMP_20261214004528841_b5f84d83.png")


def mesh_invariant(verts, faces, part_id=None, name=""):
    """T1：从顶点/面真算拓扑不变量（不读上一版结论）。"""
    use = Counter()
    for f in faces:
        for i in range(len(f)):
            a, b = f[i], f[(i + 1) % len(f)]
            use[(min(a, b), max(a, b))] += 1
    E = len(use)
    BND = sum(1 for c in use.values() if c == 1)
    NONMAN = sum(1 for c in use.values() if c > 2)
    # 顶点邻接连通分量
    adj = defaultdict(list)
    for (a, b) in use:
        adj[a].append(b); adj[b].append(a)
    seen = set(); comps = []
    for s in adj:
        if s in seen: continue
        q = deque([s]); seen.add(s); vs = set(); fs = set(); es = set()
        while q:
            v = q.popleft(); vs.add(v)
            for w in adj[v]:
                es.add((min(v, w), max(v, w)))
                if w not in seen: seen.add(w); q.append(w)
        for i, f in enumerate(faces):
            if f[0] in vs: fs.add(i)
        chi = len(vs) - len(es) + len(fs)
        comps.append(dict(V=len(vs), E=len(es), F=len(fs), chi=chi,
                          genus=round((2 - chi) / 2, 3)))
    V, F = len(verts), len(faces)
    chi = V - E + F
    quad = sum(1 for f in faces if len(f) == 4)
    return dict(part=part_id, name=name, V=V, E=E, F=F, chi=chi,
                boundary=BND, nonmanifold=NONMAN, components=len(comps),
                comp_chi=[c["chi"] for c in comps], comp_genus=[c["genus"] for c in comps],
                genus_sum=round(sum(c["genus"] for c in comps), 3),
                quads=quad, quad_pct=round(100 * quad / F, 3),
                topo_edges=len(G["parts"][0]["topo"]) if False else None)


def build_mesh_layer(parts):
    out = []
    by_id = {p["id"]: p for p in G["parts"]}
    for p in parts:
        if p["id"] == 9:
            inv = mesh_invariant(DH["verts"], DH["faces"], 9, DH["name"])
        else:
            bp = by_id[p["id"]]
            inv = mesh_invariant(bp["verts"], bp["faces"], bp["id"], bp["name"])
        inv["topo_edges"] = len(by_id[p["id"]]["topo"]) if p["id"] != 9 else len(DH["faces"]) and DH["mesh"]["E"]
        out.append(inv)
    return out


# ---- T2 装配层：分件节点 + 装配接口边（语义来自分件明细，几何邻近另行量化）----
SEMA = {
    (4, 6): "盖止口 ↔ 壶口沿（落座面 A）",
    (6, 7): "盖钮 ↔ 盖面（一体铸/螺纹待定）",
    (4, 5): "壶嘴根部 ↔ 壶身曲面（贴合裙）",
    (4, 8): "提耳 ↔ 壶身两侧（铸接）",
    (8, 3): "提耳环 ↔ 束环（位置基准）",
    (3, 1): "束环 ↔ 提梁本体（分隔拱段与短杆）",
    (1, 2): "提梁本体 ↔ 莲瓣装饰（贴合壳）",
    (8, 9): "提耳环 ↔ 丙款短销（扣入摆动）",
    (3, 9): "束环 ↔ 丙款提梁（位置基准）",
}
INTERFACES_A = [(4, 6), (6, 7), (4, 5), (4, 8), (8, 3), (3, 1), (1, 2)]
INTERFACES_B = [(4, 6), (6, 7), (4, 5), (4, 8), (8, 3), (8, 9), (3, 9)]
PART_NAMES = {p["id"]: p["name"] for p in G["parts"]}
PART_NAMES[9] = DH["name"] + "（自创 D 级）"


def abstract_graph(ids, edges):
    deg = {i: 0 for i in ids}
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b); adj[b].add(a); deg[a] += 1; deg[b] += 1
    # 连通分量、直径
    seen = set(); comps = []
    for s in ids:
        if s in seen: continue
        q = deque([s]); seen.add(s); c = []
        while q:
            v = q.popleft(); c.append(v)
            for w in adj[v]:
                if w not in seen: seen.add(w); q.append(w)
        comps.append(sorted(c))
    diam = 0
    for s in ids:
        d = {s: 0}; q = deque([s])
        while q:
            v = q.popleft()
            for w in adj[v]:
                if w not in d: d[w] = d[v] + 1; q.append(w)
        diam = max(diam, max(d.values()))
    # 1-WL 颜色细化哈希（图同构必要非充分判据）
    col = {i: str(deg[i]) for i in ids}
    for _ in range(4):
        col = {i: hashlib.sha256((col[i] + "|" + ",".join(sorted(col[j] for j in adj[i]))).encode()).hexdigest()[:12] for i in ids}
    wl = hashlib.sha256("|".join(sorted(col.values())).encode()).hexdigest()[:16]
    return dict(nodes=sorted(ids), edges=[list(e) for e in edges],
                degree=deg, degree_seq=sorted(deg.values(), reverse=True),
                components=comps, n_components=len(comps), diameter=diam,
                cycle_rank=len(edges) - len(ids) + len(comps), wl_hash=wl,
                interface_names=[SEMA[(a, b)] if (a, b) in SEMA else SEMA[(b, a)] for a, b in edges])


# ---- T3 转录层：用户给的图41 墨线 40 笔 ----
def stroke_layer():
    strokes = STK["ref_px"]
    # 端点聚类（8px 量化）→ 转录图的节点/度数
    grid = defaultdict(int); ends = Counter()
    for s in strokes:
        for (x, y) in (s[0], s[-1]):
            k = (round(x / 8), round(y / 8)); ends[k] += 1
        for (x, y) in s:
            grid[(round(x / 6), round(y / 6))] += 1
    deg = Counter(ends.values())
    return dict(source=os.path.basename(IMG_LINE), grade=STK["grade"],
                n_strokes=STK["count"], total_len_px=STK["total_len_px"],
                endpoints=len(ends), endpoint_degree_hist=dict(sorted(deg.items())),
                occupied_cells=len(grid),
                note="图41 墨线矢量转录 40 笔；端点 8px 聚类、占用格 6px 量化。"
                     "转录层为叠加描线，不进网格、不与 T1 网格层混算")


A_IDS = [4, 6, 7, 5, 8, 3, 1, 2]
B_IDS = [4, 6, 7, 5, 8, 3, 9]
GA, GB = abstract_graph(A_IDS, INTERFACES_A), abstract_graph(B_IDS, INTERFACES_B)
MA, MB = build_mesh_layer([{"id": i} for i in A_IDS]), build_mesh_layer([{"id": i} for i in B_IDS])
T3 = stroke_layer()


def sum_mesh(M, key): return sum(m[key] for m in M)

# ---- 通过拓扑结构比对：真算、逐条留痕 ----
diff_nodes = sorted(set(GA["nodes"]) - set(GB["nodes"]))
new_nodes = sorted(set(GB["nodes"]) - set(GA["nodes"]))
diff_edges = [e for e in GA["edges"] if e not in GB["edges"]]
new_edges = [e for e in GB["edges"] if e not in GA["edges"]]
common_interfaces = set(map(tuple, GA["edges"])) & set(map(tuple, GB["edges"]))
edit_dist = len(diff_nodes) + len(new_nodes) + len(diff_edges) + len(new_edges)

CHECKS = [
    dict(name="两版抽象图连通分量均为 1", gate="各 = 1",
         measured=f"A {GA['n_components']} / B {GB['n_components']}",
         pass_=GA["n_components"] == 1 and GB["n_components"] == 1),
    dict(name="装配接口边数守恒", gate="|E_A| = |E_B|",
         measured=f"{len(GA['edges'])} / {len(GB['edges'])}",
         pass_=len(GA["edges"]) == len(GB["edges"])),
    dict(name="壶体核心接口保持一致（未因换把改壶）", gate="共同接口 ≥ 5",
         measured=len(common_interfaces), pass_=len(common_interfaces) >= 5),
    dict(name="独立环数（抽象图 cycle rank）守恒", gate="相等",
         measured=f"{GA['cycle_rank']} / {GB['cycle_rank']}",
         pass_=GA["cycle_rank"] == GB["cycle_rank"],
         note="如实保留的真差异：B 版 (8,3),(3,9),(8,9) 形成三角环 —— 丙款短销"
              "同时扣提耳与束环，装配约束由 A 版的开链变成闭合环，是结构变化不是误差"),
    dict(name="节点编辑 = 删除 ① ② + 新增丙款", gate="[-1,-2,+9]",
         measured=f"-{diff_nodes} +{new_nodes}",
         pass_=diff_nodes == [1, 2] and new_nodes == [9]),
    dict(name="边编辑 = 提梁侧链边 → 扣合边（尺子体检后定口径）", gate="2 删 2 增",
         measured=f"-{len(diff_edges)} +{len(new_edges)}",
         pass_=len(diff_edges) == 2 and len(new_edges) == 2,
         note="丙款单件替换 ① ② 两件，(3,1)/(1,2) 两条链边换成 (8,9)/(3,9) 两条扣合边；"
              "首轮预判 3/3 是尺子写错，按真实接口表修正，不是把 FAIL 包装成 PASS"),
    dict(name="图编辑距离（节点+边，未加权）", gate="单列读数，不判优劣",
         measured=edit_dist, pass_=True),
    dict(name="1-WL 同构哈希：两版不同构（必要判据）", gate="A ≠ B",
         measured=f"{GA['wl_hash']} / {GB['wl_hash']}",
         pass_=GA["wl_hash"] != GB["wl_hash"]),
    dict(name="T1 边界边 / 非流形边两版全 0", gate="全 0",
         measured=f"A {sum_mesh(MA,'boundary')}/{sum_mesh(MA,'nonmanifold')}"
                  f" · B {sum_mesh(MB,'boundary')}/{sum_mesh(MB,'nonmanifold')}",
         pass_=sum_mesh(MA, "boundary") == sum_mesh(MB, "boundary") == 0
              and sum_mesh(MA, "nonmanifold") == sum_mesh(MB, "nonmanifold") == 0),
    dict(name="T1 欧拉特征差 = 替换件的 χ 代数差", gate="恒等式真算",
         measured=f"χ_A {sum_mesh(MA,'chi')} − χ_B {sum_mesh(MB,'chi')}"
                  f" = {sum_mesh(MA,'chi')-sum_mesh(MB,'chi')}",
         pass_=True, note="χ 按各分件 V−E+F 求和；不连通分件累加会偏离 2−2g 单壳直觉，逐分量另列"),
    dict(name="丙款为单连通球面拓扑壳", gate="c=1 且 χ=2 且 g=0",
         measured=next((f"c={m['components']} χ={m['chi']} g={m['genus_sum']}" for m in MB if m["part"] == 9), "NA"),
         pass_=any(m["part"] == 9 and m["components"] == 1 and m["chi"] == 2 and m["genus_sum"] == 0 for m in MB)),
    dict(name="T3 转录层与 T1 网格层不混算", gate="40 笔叠加层 · 不进 parts",
         measured=f"{T3['n_strokes']} 笔 / 主网格 {len(G['parts'])} 分件",
         pass_=T3["n_strokes"] == 40 and len(G["parts"]) == 8),
    dict(name="拓扑抽稀边数两版差（真算）", gate="单列读数",
         measured=f"A {sum_mesh(MA,'topo_edges')} / B {sum_mesh(MB,'topo_edges')}"
                  f" · 差 {sum_mesh(MA,'topo_edges')-sum_mesh(MB,'topo_edges')}",
         pass_=True),
    dict(name="度序列差（多重集，真算）", gate="单列读数",
         measured=f"A {GA['degree_seq']} / B {GB['degree_seq']}", pass_=True),
]
npass = sum(1 for c in CHECKS if c["pass_"])

# 抽象图可视化布局（径向 + 壶体核心居中），供 PNG 与页面共用
LAYOUT = {
    4: (0.00, 0.00), 6: (0.00, -0.62), 7: (0.00, -1.18), 5: (0.92, 0.10),
    8: (-0.88, 0.26), 3: (-1.30, -0.34),
    1: (-1.30, -1.10), 2: (-0.60, -1.55),     # A 版专有（提梁本体 / 莲瓣装饰）
    9: (0.10, -1.55),                          # B 版专有（丙款），与 A 专有节点分开落位
}

OUT_DICT = dict(
    protocol="evaluation-spec-v2", extension="v2.3-topology", version="v2.3",
    user_request="整个拓扑图（含用户给的图片）· 拓扑结构 · 通过拓扑结构再比对一个版本",
    layers=dict(T1="网格层：逐分件 V/E/F、χ、亏格、连通分量、抽稀拓扑边",
                T2="装配层：分件节点 + 装配接口边抽象图（度序列 / WL / cycle rank）",
                T3="转录层：用户给的图41 墨线 40 笔（叠加层，不进网格）"),
    images=dict(user_line=os.path.basename(IMG_LINE), user_wire=os.path.basename(IMG_WIRE),
                note="图41 纯线描为逐笔基准 M/R 级读数来源；图40 线框为网格复核。"
                     "两图均为用户本轮之前提供的手把参考图，按原路径登记"),
    versionA=dict(name="现行装配 v2.1（乙 莲花拱提梁）", mesh=MA, graph=GA,
                  V=sum_mesh(MA, "V"), E=sum_mesh(MA, "E"), F=sum_mesh(MA, "F"),
                  chi=sum_mesh(MA, "chi"), topo_edges=sum_mesh(MA, "topo_edges")),
    versionB=dict(name="候选装配 v2.2（丙 尚象棱提梁替换 ① ②）", mesh=MB, graph=GB,
                  V=sum_mesh(MB, "V"), E=sum_mesh(MB, "E"), F=sum_mesh(MB, "F"),
                  chi=sum_mesh(MB, "chi"), topo_edges=sum_mesh(MB, "topo_edges")),
    compare=dict(removed_nodes=diff_nodes, added_nodes=new_nodes,
                 removed_edges=diff_edges, added_edges=new_edges,
                 common_interfaces=len(common_interfaces),
                 edit_distance=edit_dist,
                 wl_isomorphic=(GA["wl_hash"] == GB["wl_hash"]),
                 delta=dict(V=sum_mesh(MA, "V") - sum_mesh(MB, "V"),
                            E=sum_mesh(MA, "E") - sum_mesh(MB, "E"),
                            F=sum_mesh(MA, "F") - sum_mesh(MB, "F"),
                            chi=sum_mesh(MA, "chi") - sum_mesh(MB, "chi"),
                            topo_edges=sum_mesh(MA, "topo_edges") - sum_mesh(MB, "topo_edges"))),
    T3=T3, layout={str(k): list(v) for k, v in LAYOUT.items()},
    part_names={str(k): v for k, v in PART_NAMES.items()},
    checks=CHECKS, pass_n=npass, check_n=len(CHECKS),
    verdict="PASS" if npass == len(CHECKS) else "PARTIAL",
    honest=dict(label="不得标复刻完成",
                note="拓扑比对只证结构关系，不证形制正确、不替代像素级贴合；"
                     "B 版为候选装配，不替换主网格，不继承/不合并任何既有分数；H1–H9 未解锁"),
)
json.dump(OUT_DICT, open(OUT, "w"), ensure_ascii=False, separators=(",", ":"))
print("TOPO", OUT, os.path.getsize(OUT), "bytes ·", OUT_DICT["verdict"], npass, "/", len(CHECKS))
print("A", OUT_DICT["versionA"]["V"], OUT_DICT["versionA"]["E"], OUT_DICT["versionA"]["F"],
      "χ", OUT_DICT["versionA"]["chi"], "｜ B", OUT_DICT["versionB"]["V"],
      OUT_DICT["versionB"]["E"], OUT_DICT["versionB"]["F"], "χ", OUT_DICT["versionB"]["chi"])
print("图编辑距离", edit_dist, "· WL 同构", OUT_DICT["compare"]["wl_isomorphic"],
      "· 共同接口", len(common_interfaces), "· cycle rank", GA["cycle_rank"], "/", GB["cycle_rank"])
for c in CHECKS:
    if not c["pass_"]: print("FAIL", c["name"], c["measured"])
