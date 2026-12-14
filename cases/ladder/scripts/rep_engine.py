# -*- coding: utf-8 -*-
"""铸铁壶自主复刻 · 核心闭环（第 2 部分：参数化几何引擎 + silhouette 评分）

build(P) 与 P1 的 build_tea75_prism 同构但参数外置；评分对象为真实网格正交投影的
最大外轮廓填充，与参考同类。优化目标只作搜索方向，达标仍按冻结协议 9 条独立 PASS。
"""
import json, os, sys, math, hashlib
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
from _paths import REF_IMG

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
SPEC = json.load(open(os.path.join(A, "rep_spec.json")))
REFD = json.load(open(os.path.join(A, "rep_ref.json")))
MASKS = np.load(os.path.join(A, "rep_ref_masks.npz"))
CELLS = {k: tuple(v["roi"]) for k, v in SPEC["cells"].items()}
CAL = REFD["cal"]
RINGS_RAW = json.load(open(os.path.join(A, "tea75_uv_measure.json")))["prism"]["rings"]

# 参数基线（P1 成品） + 可搜索区间
P0 = dict(cham=0.33728, body_h=1.58621, arc_h=1.30, arc_p=0.82, span=0.661,
          tube_r=0.047, cone_ang=28.0, cone_reach=0.40, cone_r0=0.250, cone_r1=0.045,
          lid_r=0.94, knob_h=0.11, ring_gain=1.0, leg_h=0.62)
SPACE = dict(
    cham=(0.15, 0.48), body_h=(1.30, 1.90), arc_h=(0.85, 1.70), arc_p=(0.50, 1.30),
    span=(0.55, 0.90), tube_r=(0.030, 0.075), cone_ang=(15.0, 45.0), cone_reach=(0.20, 0.65),
    cone_r0=(0.16, 0.34), cone_r1=(0.030, 0.080), lid_r=(0.80, 1.08), knob_h=(0.06, 0.18),
    ring_gain=(0.90, 1.10), leg_h=(0.20, 1.20))
SEARCH = ["cham", "body_h", "arc_h", "arc_p", "span", "tube_r", "cone_ang", "cone_reach", "cone_r0", "lid_r", "leg_h"]
SEG, K, N_RING = 64, 8, 24

def r_ring(t, gain=1.0):
    return float(np.interp(max(0., min(1., t)), [q[0] for q in RINGS_RAW],
                           [q[1]*gain for q in RINGS_RAW]))

def prism_ring(r, c):
    co = [(r,r*(1-c)),(r*(1-c),r),(-r*(1-c),r),(-r,r*(1-c)),
          (-r,-r*(1-c)),(-r*(1-c),-r),(r*(1-c),-r),(r,-r*(1-c))]
    out=[]
    for i in range(8):
        a,b=co[i],co[(i+1)%8]
        for j in range(K):
            u=j/K; out.append([a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u])
    return out

class Part:
    def __init__(s,pid,name,note): s.id,s.name,s.note,s.V,s.F=pid,name,note,[],[]
    def ring(s,p): o=len(s.V);s.V.extend(p);return o
    def br(s,a,b,N=SEG):
        for k in range(N):s.F.append([a+k,a+(k+1)%N,b+(k+1)%N,b+k])
    def cap(s,o,c,flip=False,N=SEG):
        q=len(s.V);s.V.append(c)
        for k in range(N):
            t=[q,o+k,o+(k+1)%N];s.F.append(t[::-1] if flip else t)
    def fin(s):
        adj={}
        for fi,fa in enumerate(s.F):
            for j in range(len(fa)):
                a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
        s.E=len(adj);s.BND=sum(1 for v in adj.values() if len(v)==1)
        s.chi=len(s.V)-s.E+len(s.F);s.edges=sorted(adj);return s

def build(P, full=True):
    H=P["body_h"];ch=P["cham"]
    # ① 壶身
    p1=Part(1,"壶身本体","分段轮廓近似棱线 24 环 × 64 点");st=[]
    for t,r in [(i/(N_RING-1), r_ring(i/(N_RING-1),P["ring_gain"])) for i in range(N_RING)]:
        st.append(p1.ring([[q[0],t*H,q[1]] for q in prism_ring(r,ch)]))
    for i in range(len(st)-1):p1.br(st[i],st[i+1])
    p1.cap(st[0],[0.,0.,0.],True);p1.cap(st[-1],[0.,H,0.]);p1.fin()
    # ② 盖 + 钮（两封闭子壳）
    p2=Part(2,"壶盖","削角方形薄盖 + 圆钮，两子壳各封闭；盖口圆为俯视叠加层")
    LR=r_ring(1.0,P["ring_gain"])*P["lid_r"];cs=[]
    for yy,rr in [(H,LR*.97),(H+.045,LR),(H+.075,LR*.96)]:
        cs.append(p2.ring([[q[0],yy,q[1]] for q in prism_ring(rr,ch)]))
    for i in range(2):p2.br(cs[i],cs[i+1])
    p2.cap(cs[0],[0.,H,0.],True);p2.cap(cs[-1],[0.,H+.075,0.])
    NB,NY=20,8;bs=[]
    for j in range(NY):
        ph=math.pi*j/(NY-1);rr=.075*math.sin(ph);yy=H+.075+P["knob_h"]*math.cos(ph)
        if rr<1e-9:bs.append(("pole",len(p2.V)));p2.V.append([0.,yy,0.])
        else:
            o=len(p2.V);p2.V.extend([[rr*math.sin(2*math.pi*k/NB),yy,rr*math.cos(2*math.pi*k/NB)] for k in range(NB)]);bs.append(("ring",o))
    for j in range(NY-1):
        a,b=bs[j],bs[j+1]
        for k in range(NB):
            if a[0]=="pole":p2.F.append([a[1],b[1]+(k+1)%NB,b[1]+k])
            elif b[0]=="pole":p2.F.append([a[1]+k,a[1]+(k+1)%NB,b[1]])
            else:p2.F.append([a[1]+k,a[1]+(k+1)%NB,b[1]+(k+1)%NB,b[1]+k])
    p2.fin()
    # ③ 圆锥台壶嘴
    p3=Part(3,"壶嘴","圆锥台；内孔不进网格，仅叠加线")
    NB2,NR=24,7
    ax=np.array([math.cos(math.radians(P["cone_ang"])),math.sin(math.radians(P["cone_ang"])),0.])
    nr=np.array([-ax[1],ax[0],0.]);up=np.array([0.,0.,1.])
    ROOT=np.array([r_ring(.72,P["ring_gain"])*.94,.72*H,0.]);ss=[]
    for j in range(NR):
        u=j/(NR-1);rr=P["cone_r0"]+(P["cone_r1"]-P["cone_r0"])*u;c=ROOT+ax*(P["cone_reach"]*u);o=len(p3.V)
        p3.V.extend([(c+rr*(math.cos(2*math.pi*k/NB2)*nr+math.sin(2*math.pi*k/NB2)*up)).tolist() for k in range(NB2)]);ss.append(o)
    for j in range(NR-1):
        for k in range(NB2):p3.F.append([ss[j]+k,ss[j]+(k+1)%NB2,ss[j+1]+(k+1)%NB2,ss[j+1]+k])
    for j,fl in [(0,True),(NR-1,False)]:
        o=len(p3.V);p3.V.append((ROOT+ax*(P["cone_reach"]*j/(NR-1))).tolist())
        for k in range(NB2):
            t=[o,ss[j]+k,ss[j]+(k+1)%NB2];p3.F.append(t[::-1] if fl else t)
    p3.fin()
    # ④ 拱门提梁
    p4=Part(4,"拱门提梁","高拱管 + 两端圆封口；藤编横向缠绕纹为叠加层，不进网格")
    NT,NP=64,12;SPAN=P["span"];AH=P["arc_h"];AP=P["arc_p"];TR=P["tube_r"]
    LEG=P["leg_h"];BASE=H+.075
    def arch(u):
        """拱门形：右立柱 → 顶弧 → 左立柱（图名『拱门方形铸铁壶』的形制本义）。
        旧版椭圆拱 x=SPAN*cos(πu) 使投影填充成尖顶三角，三格轮廓均不相容。"""
        if u<.25: return np.array([SPAN, BASE+LEG*(u/.25), 0.])
        if u>.75: return np.array([-SPAN, BASE+LEG*((1-u)/.25), 0.])
        th=math.pi*(u-.25)/.5
        return np.array([SPAN*math.cos(th), BASE+LEG+AH*math.sin(th)**AP, 0.])
    ts=[]
    for j in range(NT):
        u=j/(NT-1);c=arch(u)
        dc=arch(min(1.,u+1e-4))-arch(max(0.,u-1e-4));dc/=(np.linalg.norm(dc) or 1)
        e1=np.array([0.,0.,1.]);e2=np.cross(dc,e1);e2/=(np.linalg.norm(e2) or 1);o=len(p4.V)
        p4.V.extend([(c+TR*(math.cos(2*math.pi*k/NP)*e1+math.sin(2*math.pi*k/NP)*e2)).tolist() for k in range(NP)]);ts.append(o)
    for j in range(NT-1):
        for k in range(NP):p4.F.append([ts[j]+k,ts[j]+(k+1)%NP,ts[j+1]+(k+1)%NP,ts[j+1]+k])
    for j,fl in [(0,True),(NT-1,False)]:
        o=len(p4.V);p4.V.append(arch(j/(NT-1)).tolist())
        for k in range(NP):
            t=[o,ts[j]+k,ts[j]+(k+1)%NP];p4.F.append(t[::-1] if fl else t)
    p4.fin()
    PS=[p1,p2,p3,p4];V,F,ED,meta,offs=[],[],[],[],[]
    for p in PS:
        o=len(V);offs.append(o);V.extend(p.V);F.extend([[q+o for q in fa] for fa in p.F])
        ED.extend([[a+o,b+o] for a,b in p.edges])
        meta.append(dict(id=p.id,name=p.name,note=p.note,V=len(p.V),F=len(p.F),E=p.E,
                         chi=p.chi,BND=p.BND,g=(2-p.chi)/2,v_off=o))
    adj={}
    for fi,fa in enumerate(F):
        for j in range(len(fa)):
            a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
    def area(fa):
        a,b,c=[np.array(V[q]) for q in fa[:3]];return float(np.linalg.norm(np.cross(b-a,c-a))/2)
    return dict(V=len(V),F=len(F),E=len(adj),chi=len(V)-len(adj)+len(F),
                BND=sum(1 for v in adj.values() if len(v)==1),
                ZERO=sum(1 for fa in F if area(fa)<1e-12),
                quad=sum(1 for fa in F if len(fa)==4)/len(F),
                verts=V,faces=F,edges=ED,topo=ED[::3],parts=meta,H=H,cham=ch,
                seg=SEG,n_ring=N_RING,rings=RINGS_RAW,
                ring_sha16=hashlib.sha256(json.dumps(RINGS_RAW).encode()).hexdigest()[:16])

# ---- 正交投影 → 逐行最大外轮廓填充 ----
# 格内标定 (s,cx,y0/cy) 为**显式可搜索的标定量**，不是形制量：
# P0 已证 AI 三格非等比，标定吸收缩放/平移，形制参数另由闭环优化。
# 双轴标定：AI 三视图各格非等比且各向异性（P0 已证），sx/sy 独立吸收，
# 不进形制参数、不改判据阈值。
BASE_VIEW = {k: dict(sx=CAL[k]["s"], sy=CAL[k]["s"], cx=CAL[k]["cx"],
                     y0=CAL[k]["y0"] if k!="R" else None,
                     cy=776.0 if k=="R" else None) for k in CELLS}
def project(q,key,view):
    c=view[key];sx=c["sx"];sy=c["sy"];cx=c["cx"]
    if key=="L":return (cx+q[0]*sx, c["y0"]-q[1]*sy)
    if key=="M":return (cx+q[2]*sx, c["y0"]-q[1]*sy)
    return (cx+q[0]*sx, c["cy"]-q[2]*sy)

def silhouette(G,key,view=None):
    """边集栅格化 → 逐行最大外轮廓填充（全向量化，与网格同源）"""
    view=view or BASE_VIEW
    x0,x1,y0,y1=CELLS[key];m=np.zeros((y1-y0,x1-x0),bool)
    PP=np.array([project(q,key,view) for q in G["verts"]],float)
    E=np.array(G["edges"],int)
    A0,B0=PP[E[:,0]],PP[E[:,1]]
    U=np.linspace(0,1,12,float)[None,:,None]
    S=A0[:,None,:]+(B0-A0)[:,None,:]*U           # (ne,12,2)
    PX=S[:,:,0].ravel();PY=np.rint(S[:,:,1]).ravel().astype(int)
    ok=(PY>=y0)&(PY<y1);PY=PY[ok]-y0;PX=PX[ok]
    lo=np.full(y1-y0,1e9);hi=np.full(y1-y0,-1e9)
    np.minimum.at(lo,PY,PX);np.maximum.at(hi,PY,PX)
    rows=np.where(hi>=lo)[0]
    for r in rows:
        a=max(0,int(lo[r])-x0);b=min(x1-x0,int(hi[r])-x0+1)
        if b>a:m[r,a:b]=True
    return m

def metrics(G,view=None):
    view=view or BASE_VIEW
    out={}
    for key in CELLS:
        R=MASKS[key];M=silhouette(G,key,view)
        inter=(M&R).sum();uni=(M|R).sum()
        xor=float((M^R).sum()/max(1,uni))
        # 逐行宽度误差
        wr=R.sum(1);wm=M.sum(1);sel=(wr>8)&(wm>8)
        wp=float(np.percentile(np.abs(wm[sel]-wr[sel])/np.maximum(wr[sel],1),95)) if sel.sum()>10 else 9.99
        # 边界点双向最近邻 p95（左右端点）
        def bpts(mask):
            x0,x1,y0,y1=CELLS[key];pts=[]
            for i in range(mask.shape[0]):
                xx=np.where(mask[i])[0]
                if len(xx)>8:pts+=[[x0+xx.min(),y0+i],[x0+xx.max(),y0+i]]
            return np.array(pts,float)
        RP,MP=bpts(R),bpts(M)
        d1=cKDTree(MP).query(RP)[0];d2=cKDTree(RP).query(MP)[0]
        hp=float(np.percentile(np.concatenate([d1,d2]),95))
        th=SPEC["metrics"]
        out[key]=dict(xor=round(xor,5),width=round(wp,5),haus=round(hp,2),
                      checks=dict(xor=xor<=th["xor"]["threshold"],
                                  width=wp<=th["width"]["threshold"],
                                  haus=hp<=th["hausdorff"]["threshold"]))
    return out

def shortfall(mt):
    """仅作搜索方向：各格各指标相对阈值的归一化缺口和（不作达标宣称）"""
    th=SPEC["metrics"];s=0.
    for k,v in mt.items():
        s+=max(0.,v["xor"]/th["xor"]["threshold"]-1)**2
        s+=max(0.,v["width"]/th["width"]["threshold"]-1)**2
        s+=max(0.,v["haus"]/th["hausdorff"]["threshold"]-1)**2
    return s

def passed(mt): return sum(1 for v in mt.values() for x in v["checks"].values() if x)
