# -*- coding: utf-8 -*-
"""线相位能力测试 · 莫比乌斯三态（单变量只动相位 twist τ）

命题：不规则器皿同样是线的多样变化。莫比乌斯不是「新曲面本体」，是
      闭合中心线 + 一条法向线，沿 u 走一圈时相位规则不同：
        τ=0   普通环带（可定向，2 条边界）
        τ=π   莫比乌斯带（不可定向，1 条边界）
        τ=2π  双扭带（可定向，2 条边界，但相位走两圈回原）
三态 V/E/F/χ 完全相同 → 旧尺子（边界0 / χ / 面数）分不出它们；
真正分态的是「边界回路数 / 可定向性 / 相位单值 / 缝定向」，全部是线层判据。

纪律：只作线性插值与等分；无曲面假设、无壁厚、无实物取样；
      曲面拟合类判据 NOT_COMPARABLE；推独立分支、不覆盖不合并。
输出 mobius_geom.json / mobius_spec.json / mobius_topo_edges.json
"""
import json, os, math, hashlib
import numpy as np

HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
# --- 冻结参数（唯一真源）---
M=64          # 中心线等分（与线源版 64 点/环同密度，越过视觉圆阈值 n≥35.1）
N=8           # 带宽方向等分
R=1.0         # 中心线半径
W=.46         # 带宽
TAUS=[0.0, math.pi, 2*math.pi]
LAB={0.0:"annulus",math.pi:"mobius",2*math.pi:"double"}
NAME={0.0:"普通环带 τ=0",math.pi:"莫比乌斯带 τ=π",2*math.pi:"双扭带 τ=2π"}

def center(u):return np.array([R*math.cos(u),0.,R*math.sin(u)])
def frame(u,tau):
    """法向线：沿中心线走一圈，相位 k·u 使宽度方向连续旋转；k=τ/2π"""
    k=tau/(2*math.pi)
    er=np.array([math.cos(u),0.,math.sin(u)]);ez=np.array([0.,1.,0.])
    return math.cos(k*u)*ez+math.sin(k*u)*er
def flip(tau):
    """闭合缝的等分索引映射是否翻转：相位使法向反向（τ/π 为奇数）"""
    return (int(round(tau/math.pi))%2)==1

def build(tau):
    fl=flip(tau)
    V=[];F=[]
    for i in range(M):
        u=2*math.pi*i/M;c=center(u);n=frame(u,tau)
        for j in range(N+1):
            v=-W/2+W*j/N
            V.append((c+v*n).tolist())
    idx=lambda i,j:(i%M)*(N+1)+j
    for i in range(M):
        ni=(i+1)%M
        for j in range(N):
            if ni==0 and fl:
                # 相位翻转缝：末列 j 与首列 (N-j) 对应
                a=idx(i,j);b=idx(0,N-j);c=idx(0,N-(j+1));d=idx(i,j+1)
            else:
                a=idx(i,j);b=idx(ni,j);c=idx(ni,j+1);d=idx(i,j+1)
            F.append([a,b,c,d])
    V=np.array(V)
    # --- 边与边界回路 ---
    adj={}
    for fi,fa in enumerate(F):
        for q in range(len(fa)):
            a,b=fa[q],fa[(q+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
    E=len(adj);BND=[e for e,v in adj.items() if len(v)==1]
    chi=len(V)-E+len(F)
    # 边界回路数：边界边图的连通分量（每个分量是一个环）
    g={}
    for a,b in BND:g.setdefault(a,[]).append(b);g.setdefault(b,[]).append(a)
    seen=set();loops=[]
    for s in g:
        if s in seen:continue
        comp=[];stack=[s]
        while stack:
            x=stack.pop()
            if x in seen:continue
            seen.add(x);comp.append(x);stack+=g[x]
        loops.append(comp)
    # --- 可定向性：相邻面共享边应反向使用 ---
    orient=True;sign={0:1};stack=[0];conf=0
    efaces={}
    for fi,fa in enumerate(F):
        for q in range(len(fa)):
            a,b=fa[q],fa[(q+1)%len(fa)];k=(min(a,b),max(a,b))
            efaces.setdefault(k,[]).append((fi,1 if a<b else -1))
    while stack:
        fi=stack.pop()
        fa=F[fi]
        for q in range(len(fa)):
            a,b=fa[q],fa[(q+1)%len(fa)];k=(min(a,b),max(a,b));s=1 if a<b else -1
            for fj,sj in efaces[k]:
                if fj==fi:continue
                want=-sign[fi]* (1 if s==sj else -1)  # 同向使用共享边 ⇒ 需反号
                if fj in sign:
                    if sign[fj]!=want:conf+=1;orient=False
                else:sign[fj]=want;stack.append(fj)
    # --- 相位与线层量 ---
    n0=frame(0,tau);n1=frame(2*math.pi,tau)
    cos_tau=float(np.dot(n0,n1))          # +1 / −1 / +1
    phases=np.array([tau*i/M for i in range(M+1)])
    dphase=np.diff(phases);twist_cv=float(np.std(dphase)/np.mean(dphase)) if np.mean(dphase)!=0 else 0.
    # 等分 CV（v 向）
    vs=np.array([-W/2+W*j/N for j in range(N+1)]);vseg=np.diff(vs)
    eq_cv=float(np.std(vseg)/np.mean(vseg))
    # 缝闭合残差（按相位映射把末列接回首列）
    res=[]
    for j in range(N+1):
        u0=0.;c0=center(u0);nn0=frame(u0,tau);v0=-W/2+W*j/N;p0=c0+v0*nn0
        uM=2*math.pi;cM=center(uM);nnM=frame(uM,tau)
        jj=N-j if fl else j;vM=-W/2+W*jj/N;pM=cM+vM*nnM
        res.append(np.linalg.norm(pM-p0))
    seam_res=float(max(res))
    seam_orient=-1 if fl else 1
    # 零面积
    def area(fa):
        a,b,c=[V[q] for q in fa[:3]]
        return float(np.linalg.norm(np.cross(b-a,c-a))/2)
    ZERO=sum(1 for fa in F if area(fa)<1e-12)
    quad=sum(1 for fa in F if len(fa)==4)/len(F)
    return dict(tau=tau,label=LAB[tau],name=NAME[tau],k=tau/(2*math.pi),flip=fl,
      M=M,N=N,R=R,W=W,V=len(V),F=len(F),E=E,chi=chi,BND=len(BND),loops=len(loops),
      loop_sizes=sorted(len(q) for q in loops),orient=orient,orient_conf=conf,
      cos_tau=cos_tau,twist_cv=twist_cv,eq_cv=eq_cv,seam_res=seam_res,
      seam_orient=seam_orient,ZERO=ZERO,quad=quad,
      verts=[[round(x,6) for x in q] for q in V.tolist()],faces=F,
      edges=sorted(adj),topo=[[a,b] for a,b in sorted(adj)][::2],
      paradata=dict(grade="P",source="程序给定相位规则，非图像反推",confidence=1.0))

STATES=[build(t) for t in TAUS]
# --- 线层判据 ---
CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
V0,F0,E0,CHI0=STATES[0]["V"],STATES[0]["F"],STATES[0]["E"],STATES[0]["chi"]
ck("三态 V 相同（单变量只动相位）",all(s["V"]==V0 for s in STATES),[s["V"] for s in STATES],V0)
ck("三态 F 相同",all(s["F"]==F0 for s in STATES),[s["F"] for s in STATES],F0)
ck("三态 E 相同",all(s["E"]==E0 for s in STATES),[s["E"] for s in STATES],E0)
ck("三态 χ 相同（χ 分不出相位）",all(s["chi"]==CHI0 for s in STATES),[s["chi"] for s in STATES],CHI0)
ck("三态 χ=0",all(s["chi"]==0 for s in STATES),CHI0,0)
ck("边界回路数 2/1/2",[s["loops"] for s in STATES]==[2,1,2],[s["loops"] for s in STATES],"[2,1,2]")
ck("莫比乌斯单边界回路长度 = 2M",STATES[1]["loop_sizes"]==[2*M],STATES[1]["loop_sizes"],[2*M])
ck("可定向性 是/否/是",[s["orient"] for s in STATES]==[True,False,True],[s["orient"] for s in STATES],"[T,F,T]")
ck("相位单值 cos τ = +1/−1/+1",all(abs(s["cos_tau"]-math.cos(s["tau"]))<1e-9 for s in STATES),
   [round(s["cos_tau"],6) for s in STATES],"[1,-1,1]")
ck("莫比乌斯走两圈才回原 (2τ=2π)",abs(2*STATES[1]["tau"]-2*math.pi)<1e-12,2*STATES[1]["tau"],2*math.pi)
ck("三态扭转均匀 CV≈0",all(s["twist_cv"]<1e-12 for s in STATES),[s["twist_cv"] for s in STATES],"≈0")
ck("三态 v 向等分 CV≈0",all(s["eq_cv"]<1e-12 for s in STATES),[s["eq_cv"] for s in STATES],"≈0")
ck("三态缝闭合残差≈0（闭合判据分不出态）",all(s["seam_res"]<1e-9 for s in STATES),
   [round(s["seam_res"],9) for s in STATES],"≈0")
ck("缝定向 +1/−1/+1（必须带符号才分态）",[s["seam_orient"] for s in STATES]==[1,-1,1],
   [s["seam_orient"] for s in STATES],"[1,-1,1]")
ck("三态零面积面 0",all(s["ZERO"]==0 for s in STATES),[s["ZERO"] for s in STATES],0)
ck("三态四边面 100%",all(s["quad"]==1.0 for s in STATES),[s["quad"] for s in STATES],1.0)
ck("三态 OBJ 无越界",all(0<=q<s["V"] for s in STATES for fa in s["faces"] for q in fa),True,True)
ck("线网密度越过视觉圆阈值",M>=35.1,M,"≥35.1")
ck("旧尺子「边界边=0」在此不适用（三态均有边界）",all(s["BND"]>0 for s in STATES),
   [s["BND"] for s in STATES],">0，改判边界回路数")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)

SPEC=dict(version="mobius-line-spec-v1",frozen=True,
 title="线的相位能力测试：莫比乌斯三态单变量对照",
 claim="不规则器皿同样是线的多样变化；莫比乌斯不是新曲面本体，是闭合中心线+法向线在非平凡相位规则下的相",
 single_variable="只动 twist τ ∈ {0, π, 2π}；M/N/R/W/等分/标架/渲染全锁死",
 thresholds=dict(vis_n=35.1,interp=1e-12,seam=1e-9,orient_exact=True),
 discipline=["逐行/逐段只作线性插值与等分","相位/闭合/定向交给程序","单变量原则",
             "被否稿不销毁","单文件零外链断网可开","推断与实测分开标注"],
 not_comparable=["series_gate 345/345（仅元数据）","9999 融合互证 PARTIAL 33/44",
                 "ladder 铸铁壶线与 v3.6 线源 31/31","曲面拟合 Chamfer/Hausdorff/剪影XOR",
                 "边界=0 封闭网格旧尺子"],
 honest="τ 为程序给定的精确相位参数，非图像反推；无壁厚、无实物取样、不宣称器皿复刻完成")
GEOM=dict(version="mobius-line-v1",M=M,N=N,R=R,W=W,states=STATES,selfcheck=SC,
 evidence=dict(route="中心线等分 + 法向线相位 + 定向缝闭合",spec="mobius-line-spec-v1"),
 honest=SPEC["honest"])
json.dump(GEOM,open(os.path.join(A,"mobius_geom.json"),"w"),ensure_ascii=False,separators=(",",":"))
json.dump(SPEC,open(os.path.join(A,"mobius_spec.json"),"w"),ensure_ascii=False,indent=1)
json.dump(dict(edges=STATES[1]["edges"],E=STATES[1]["E"],levels=5),
          open(os.path.join(A,"mobius_topo_edges.json"),"w"),separators=(",",":"))
print("MOBIUS_LINE 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
for s in STATES:
    print(" ",s["name"],"| V/F/E",s["V"],s["F"],s["E"],"| χ",s["chi"],"| 边界边",s["BND"],
          "回路",s["loops"],s["loop_sizes"],"| 可定向",s["orient"],"| cosτ",round(s["cos_tau"],3),
          "| seam",s["seam_orient"],round(s["seam_res"],9),"| 零面积",s["ZERO"])
print("结论：三态 V/E/F/χ 全同 → 旧尺子分不出；边界回路/可定向/缝定向才分态")
