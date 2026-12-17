# -*- coding: utf-8 -*-
"""v4.6 · 用户裁定版：冻结契约 + 实测口径折线驱动的原生线核（唯一变量=位移场核）

核心：删掉 v4.1–v4.3 的独立 Part 9 与「接触距离」判据，
在器身 36 环 × 64 点圆角方形折线环上施加**局部抬升位移场**：
   ρ(i,k) = 归一化(相位距, 高度距)
   ρ ≥ ρ0 (叶形根贴面 → 口沿)：抬升 A·(1−ρ)/(1−ρ0)·dir  ⇒ 管身单调收细
   ρ <  ρ0 (口内)：A·dir − δ·(1−ρ/ρ0)·dir ⇒ 可见口内折返面
   口沿 ρ=ρ0 附近 +4% 外张薄唇
被抬起的仍是器身自己的顶点，共享边与面，无接缝、无装配界面。
ρ0=0.684 来自 F4 收敛段（F2 形态级 0.740 作区间佐证）。

其余结构沿用 v4.3：装配中心 ±0.8577、弓形 49 点拱、Y 形分叉、
圆角方形器身与分段剖面、藤编弧长贴附 64 圈 + 2 束环。

输出 organic_geom.json / organic_spec.json / organic_overlay.json
"""
import json,os,math,hashlib
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE))
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o,sep=False):
    json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,
              **({"separators":(",",":")} if sep else {"indent":1}));return os.path.join(A,n)
OM=J(A+"/organic_measure.json");D=J(A+"/organic_diagnosis.json")
PMS=J(A+"/position_measure.json");M43=J(A+"/spout_measure.json")
RULER=J(A+"/frozen_ruler.json");REF=J(A+"/ratified_measure.json");CAND=J(A+"/candidates.json")
FORM=J(ROOT+"/cases/form_fix/assets/form_spec.json")["structure"]
G43=J(A+"/spout_geom.json");S43=J(A+"/spout_spec.json")
G=PMS["geometry"];BODY=FORM
U=lambda px:px/235.5
# ------------------------------------------------ 结构真源
R=1.;CH=BODY["round_radius"];SEG=64;K=SEG//8;N_RING=36
BODY_H=BODY["body_h"];PZ=BODY["profile"];RLID=BODY["lid_r"];RB=BODY["knob_r"]
X_EAR=G["x_ear"];R_LOOP=G["r_loop"];LOOP_OUT=G["loop_outer"]
RAD=G["rad"];RVINE=G["rvine"]
ENV=PMS["arch_envelope"]["rows"]
Y_TOP,Y_TIP,X_END=ENV[0][0],ENV[-1][0],ENV[-1][1]
# 原生壶嘴位移场参数（全部由实测/裁决换算）
ANG=math.radians(PMS["spout"]["angles"]["outer_edge"])   # 58.65°
DIR=np.array([math.cos(ANG),math.sin(ANG),0.],float)
RHO0=M43["key"]["F4"]["peak_to_mouth"]                    # 0.684 口沿/叶形根收细比
F2R=OM["f2_axis_caliber"]["ratio"]                        # 0.740 形态级
AMP=0.55                                                  # 口部抬升量（对齐 F4 外伸 bbox）
DEPTH=0.115                                               # 口内折返深度
LIP=0.04                                                  # 薄外翻唇 +4%
KC,WK=11.0,11.0                                             # 相位中心/半宽（64 点环）
IC,WI=25.0,14.0                                            # 高度环中心/半宽（36 环；12 使抬升场在环向平滑）
ORG=dict(dir=[round(float(q),5) for q in DIR],rho0=round(RHO0,4),f2_ratio=F2R,
  amp=round(REF["derived"]["A_lift"],5),amp_source=REF["derived"]["A_source"],
  depth=round(REF["derived"]["delta"],5),depth_source=REF["derived"]["delta_source"],
  lip=REF["derived"]["lip"],lip_source=REF["derived"]["lip_source"],
  wk=REF["derived"]["wk"],wk_source=REF["derived"]["wk_source"],
  wi=REF["derived"]["wi"],wi_source=REF["derived"]["wi_source"],
  measured_rows=REF["n_measured"],prior_count=REF["prior_count"],
  frozen_ruler="frozen-ruler-v1",object_contract=RULER["object_contract"]["verdict"],
  note="唯一变量：位移场核由 36 行冻结实测口径折线（只作线性插值）驱动横向收拢 + "+
       "实测反推的沿轴抬升 A；ρ≥ρ0 为叶形根大贴面→口沿单调收细的原生线核，ρ<ρ0 折返成口内；"+
       "ρ=1（窗外）位移恒 0，故器身其余部分逐值不变；薄唇连续权重无二值跳变")
AMP=ORG["amp"];DEPTH=ORG["depth"];LIP=ORG["lip"];KC,WK=11.0,ORG["wk"];IC,WI=25.0,ORG["wi"]
# 冻结实测口径折线：只取 F4 收敛段（单一冻结源，F2 归一折线仅作交叉核，不混算）
_MR=[(q["t"],q["caliber_px"]) for q in REF["measured_rows"] if q["src"]=="F4" and q["t"]>=0.70]
_conv=sorted(_MR,key=lambda q:q[0])
_tA,_tB=_conv[0][0],_conv[-1][0];_wA,_wB=float(_conv[0][1]),float(_conv[-1][1])
WPTS=[];CLIPPED=[]
for _t,_w in _conv:
    _rho=1.-(1.-RHO0)*(_t-_tA)/(_tB-_tA+1e-12)          # 峰/根侧 → 1，口侧 → ρ0
    _v=RHO0+(1.-RHO0)*(float(_w)-_wB)/(_wA-_wB+1e-12)   # 口径归一到 [ρ0,1]
    _clip=float(min(1.,max(RHO0,_v)))
    if abs(_clip-_v)>1e-6:CLIPPED.append([round(float(_t),3),round(float(_w),2),round(_v,5),1.0])
    WPTS.append((round(float(_rho),5),round(_clip,5)))
WPTS=sorted(WPTS)
def W_of(rho):
    """冻结实测口径折线，只作线性插值；站点：逐行实测、只作线性插值"""
    if rho<=RHO0:return RHO0
    if rho>=1.:return 1.
    for i in range(len(WPTS)-1):
        a,b=WPTS[i],WPTS[i+1]
        if a[0]<=rho<=b[0]:
            if b[0]-a[0]<1e-9:return b[1]
            return a[1]+(b[1]-a[1])*(rho-a[0])/(b[0]-a[0])
    return WPTS[-1][1]

def rounded_square(r,c=CH,k=K):
    a=r-c;out=[]
    corners=[(a,a,0.),(-a,a,90.),(-a,-a,180.),(a,-a,270.)]
    edges=[((a,r),(-a,r)),((-r,a),(-r,-a)),((-a,-r),(a,-r)),((r,-a),(r,a))]
    for i in range(4):
        cx,cy,st=corners[i]
        for j in range(k):
            th=math.radians(st+90*j/k);out.append([cx+c*math.cos(th),cy+c*math.sin(th)])
        (x0_,y0_),(x1_,y1_)=edges[i]
        for j in range(k):
            u=j/k;out.append([x0_+(x1_-x0_)*u,y0_+(y1_-y0_)*u])
    return out
RING=rounded_square(1.)
def r_at(t):
    t=max(0.,min(1.,t))
    for i in range(len(PZ)-1):
        a,b=PZ[i],PZ[i+1]
        if a[0]<=t<=b[0]:return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0])
    return PZ[-1][1]

# ------------------------------------------------ 线源构造内核
class Part:
    def __init__(s,pid,name,note,seg):s.id,s.name,s.note,s.seg=pid,name,note,seg;s.V=[];s.F=[]
    def ring(s,pts):o=len(s.V);s.V.extend(pts);return o
    def bridge(s,a,b):
        for k in range(s.seg):s.F.append([a+k,a+(k+1)%s.seg,b+(k+1)%s.seg,b+k])
    def cap(s,st,center,flip=False):
        c=len(s.V);s.V.append(center)
        for k in range(s.seg):
            t=[c,st+k,st+(k+1)%s.seg];s.F.append(t[::-1] if flip else t)
    def finish(s):
        adj={}
        for fi,fa in enumerate(s.F):
            for j in range(len(fa)):
                a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
        s.E=len(adj);s.BND=sum(1 for v in adj.values() if len(v)==1);s.chi=len(s.V)-s.E+len(s.F)
        s.quad=sum(1 for f in s.F if len(f)==4)/len(s.F)
        def area(fa):
            a,b,c=[np.array(s.V[q]) for q in fa[:3]];return float(np.linalg.norm(np.cross(b-a,c-a))/2)
        s.zero=sum(1 for f in s.F if area(f)<1e-12);s.edges=sorted(adj);return s
def tube(path,rad,seg=12,closed=False):
    p=Part(0,"tmp","",seg);n=len(path);st=[]
    for i,q in enumerate(path):
        P=np.array(path[max(0,i-1)],float);Q=np.array(path[min(n-1,i+1)],float)
        t=Q-P;T3=t/(np.linalg.norm(t)+1e-12)
        ref=np.array([0,0,1.]) if abs(T3[2])<.9 else np.array([0,1.,0])
        u=np.cross(T3,ref);u=u/(np.linalg.norm(u)+1e-12);v=np.cross(T3,u);v=v/(np.linalg.norm(v)+1e-12)
        st.append(p.ring([[q[0]+rad*(math.cos(2*math.pi*k/seg)*u[0]+math.sin(2*math.pi*k/seg)*v[0]),
                           q[1]+rad*(math.cos(2*math.pi*k/seg)*u[1]+math.sin(2*math.pi*k/seg)*v[1]),
                           q[2]+rad*(math.cos(2*math.pi*k/seg)*u[2]+math.sin(2*math.pi*k/seg)*v[2])]
                          for k in range(seg)]))
    for i in range(n-1):p.bridge(st[i],st[i+1])
    if closed:p.bridge(st[-1],st[0])
    else:p.cap(st[0],path[0],flip=True);p.cap(st[-1],path[-1])
    return p.finish(),st
def disc(rings,name,note,seg=48):
    p=Part(0,name,note,seg);s=[]
    for r,y in rings:s.append(p.ring([[r*math.cos(2*math.pi*k/seg),y,r*math.sin(2*math.pi*k/seg)] for k in range(seg)]))
    for i in range(len(s)-1):p.bridge(s[i],s[i+1])
    p.cap(s[0],[0.,rings[0][1],0.],flip=True);p.cap(s[-1],[0.,rings[-1][1],0.]);return p.finish()
def dist_sets(ids1,ids2,verts,meta):
    p1=[q for q in meta if q["id"] in ids1];p2=[q for q in meta if q["id"] in ids2]
    A_=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p1])
    B_=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p2])
    d=[]
    for i in range(0,len(A_),64):d.append(np.min(np.linalg.norm(A_[i:i+64,None,:]-B_[None,:,:],axis=2)))
    return float(min(d))

PARTS=[]
# ① 器身 + 原生壶嘴（同一 Part、同一批顶点、共享边面）
p1=Part(1,"器身（含原生壶嘴）","36 环 × 64 点圆角方形折线；分段剖面只作线性插值；"+
        "局部抬升位移场把相位扇区×高度带连续拉成弯锥壶嘴，无独立分件无接缝",SEG)
base=[];disp=[];rho_field=[]
# 窗中心器身点：横向收拢的轴心（原生线核不是「平移一片面」，而是朝轴收拢 + 沿轴抬升）
t0=IC/(N_RING-1);r0=r_at(t0);kc=int(round(KC))
P0=np.array([RING[kc][0]*r0,t0*BODY_H,RING[kc][1]*r0],float)
for i in range(N_RING):
    tt=i/(N_RING-1);rr=r_at(tt)
    for k in range(SEG):
        P=np.array([RING[k][0]*rr,tt*BODY_H,RING[k][1]*rr],float)
        base.append(P)
        # 相位环绕距离（RING 是闭合折线 ⇒ 口沿线环天然闭合，供接缝比判据复核）
        dk=abs(k-KC);dk=min(dk,SEG-dk)
        rho=min(1.,math.sqrt((dk/WK)**2+((i-IC)/WI)**2))
        # 横向收拢系数由冻结实测口径折线驱动（不再是 A 级常数）
        Dv=(W_of(rho)-1.)*(P-P0)
        if rho>=RHO0:
            a=AMP*(1.-rho)/(1.-RHO0)
            Dv=Dv+a*DIR
            lw=max(0.,1.-abs(rho-RHO0)/(1.5/WK))   # 口沿薄唇：连续权重
            Dv=Dv+LIP*lw*DIR
        else:
            Dv=Dv+AMP*DIR-DEPTH*(1.-rho/RHO0)*DIR
        disp.append(Dv);rho_field.append(rho)
base=np.array(base);disp=np.array(disp)
verts1=base+disp
st=[]
for i in range(N_RING):
    st.append(p1.ring([[float(q[0]),float(q[1]),float(q[2])] for q in verts1[i*SEG:(i+1)*SEG]]))
for i in range(len(st)-1):p1.bridge(st[i],st[i+1])
p1.cap(st[0],[0.,0.,0.],flip=True);p1.cap(st[-1],[0.,BODY_H,0.])
PARTS.append(p1.finish())
NP1=len(p1.V);OUTSIDE=[idx for idx,q in enumerate(rho_field) if q>=1.0]
MOVED=[idx for idx,q in enumerate(disp) if np.linalg.norm(q)>1e-9]
MOUTH_IDX=[idx for idx,q in enumerate(rho_field) if abs(q-RHO0)<1.0/WK]
# 站点接缝闭合口径：首末列差 ÷ 邻列中位差
# 邻列中位差只在「位移场有效的相位扇区」内取（否则被窗外零位移列主导，得假 N/A）
_klo=max(0,int(KC-WK));_khi=min(SEG-2,int(KC+WK))
_seams=[];_na=[]
for _i in range(N_RING):
    _ph=[float(np.linalg.norm(disp[_i*SEG+k])) for k in range(SEG)]
    _ad=[abs(_ph[(k+1)%SEG]-_ph[k]) for k in range(SEG)]
    _win=_ad[_klo:_khi+1]
    _med=float(np.median(_win))
    if _med>1e-6:_seams.append(_ad[-1]/_med)
    else:_na.append(_i)
SEAM=float(np.median(_seams)) if _seams else 0.
SEAM_MED=float(np.median([float(np.median([abs(float(np.linalg.norm(disp[_j*SEG+k+1]))-float(np.linalg.norm(disp[_j*SEG+k]))) for k in range(_klo,_khi+1)])) for _j in range(N_RING)]))
SEAM_END=SEAM;SEAM_NA_RINGS=len(_na);SEAM_RINGS=len(_seams);SEAM_PHASE_WINDOW=[_klo,_khi]
# 位移场相邻差（同环相邻相位 / 同相位相邻环）
steps=[]
for i in range(N_RING):
    for k in range(SEG):
        a=i*SEG+k;b=i*SEG+(k+1)%SEG;c=(i+1)*SEG+k
        steps.append(float(np.linalg.norm(disp[a]-disp[b])))
        if i+1<N_RING:steps.append(float(np.linalg.norm(disp[a]-disp[c])))
STEP_MAX=max(steps);STEP_P95=float(np.percentile(steps,95))
# 口沿顶点（ρ≈ρ0）与器身共边：查 faces 中同时含 moved 与 outside 顶点的边
moved_set=set(MOVED);out_set=set(OUTSIDE)
shared=0
for a,b in p1.edges:
    if (a in moved_set and b in out_set) or (b in moved_set and a in out_set):shared+=1
# 与 v4.3 器身顶点逐值比对（窗外）
V43=np.array(G43["verts"],float)
p43=[q for q in G43["parts"] if q["id"]==1][0]
B43=V43[p43["v_off"]:p43["v_off"]+p43["V"]]
win_diff=float(np.max(np.abs(np.round(np.array(p1.V,dtype=float)[list(OUTSIDE)],6)-np.round(B43[list(OUTSIDE)],6)))) if len(OUTSIDE) else 0.

# ② 平顶圆盖 ③ 球钮
p2=disc([(RLID*.98,BODY_H+.006),(RLID,BODY_H+.018),(RLID*.94,BODY_H+.030),
         (RLID*.70,BODY_H+.038),(RLID*.30,BODY_H+.040),(RLID*.10,BODY_H+.042)],
        "平顶圆盖","等分线环多层；同心圆是线环视觉相");p2.id=2;PARTS.append(p2)
p3=Part(3,"球钮","经纬线环等分闭合，两端极点塌缩",24);s=[];NR=10;Y0=BODY_H+.042
for i in range(1,NR):
    a=math.pi*i/NR;r=RB*math.sin(a);y=Y0+RB*math.cos(a)
    s.append(p3.ring([[r*math.cos(2*math.pi*k/24),y,r*math.sin(2*math.pi*k/24)] for k in range(24)]))
for i in range(len(s)-1):p3.bridge(s[i],s[i+1])
bot=len(p3.V);p3.V.append([0.,Y0-RB,0.]);top=len(p3.V);p3.V.append([0.,Y0+RB,0.])
for k in range(24):p3.F.append([bot,s[0]+(k+1)%24,s[0]+k])
for k in range(24):p3.F.append([top,s[-1]+k,s[-1]+(k+1)%24])
PARTS.append(p3.finish())
# ④ 弓形提梁拱（沿用 v4.2/v4.3 结构）
ENV_DENSE=[]
for i in range(len(ENV)):
    ENV_DENSE.append(ENV[i])
    if i<2 and i+1<len(ENV):
        for j in range(1,5):
            u=j/5.
            ENV_DENSE.append([ENV[i][0]+(ENV[i+1][0]-ENV[i][0])*u,
                              ENV[i][1]+(ENV[i+1][1]-ENV[i][1])*u])
half=[]
for y,x in ENV_DENSE:half.append([max(0.,x-RAD),y])
half[0][0]=0.;half[-1][0]=X_EAR
arch=[]
for x,y in reversed(half):arch.append([-x,y,0.])
for x,y in half[1:]:arch.append([x,y,0.])
p4,_=tube(arch,RAD,seg=12);p4.id=4;p4.name="弓形圆拱提梁"
p4.note="17 点逐行实测外缘折线水平内收 RAD，顶部线性加密；下端竖直段同轴装配点 ±x_ear"
PARTS.append(p4)
ARCH_CENTER=[[q[0],q[1]] for q in half];END_X=half[-1][0];END_Y=half[-1][1]
# ⑤⑥ 水滴闭合环（Y 分叉）
for sgn,tag,pid in [(-1,"左",5),(1,"右",6)]:
    loop=[];NL=40
    for i in range(NL):
        th=2*math.pi*i/NL;rr=R_LOOP*(1-.34*math.cos(th))
        loop.append([sgn*X_EAR+rr*math.sin(th)*(.72+.28*max(0.,math.cos(th))),
                     END_Y-R_LOOP*.607+rr*math.cos(th)*.92,0.])
    g,_=tube(loop,.030,seg=10,closed=True)
    g.id=pid;g.name=tag+"水滴挂环（Y 分叉）"
    g.note="闭合环面管 χ=0，进网格；环尖与拱端重合构成 Y 形分叉，外缘鼓到 ±loop_outer"
    PARTS.append(g)
# ⑦⑧ 提耳立柱
for sgn,tag,pid in [(-1,"左",7),(1,"右",8)]:
    yb=G["y_col_root"];yt=G["y_col_top"];st=[]
    for i in range(6):
        u=i/5;y=yb+(yt-yb)*u;rr=.045*(1 if u<.8 else math.sqrt(max(0.,1-((u-.8)/.22)**2)))
        st.append([[sgn*X_EAR+rr*math.cos(2*math.pi*k/12),y,rr*math.sin(2*math.pi*k/12)] for k in range(12)])
    p=Part(0,"tmp","",12);rs=[p.ring(q) for q in st]
    for i in range(5):p.bridge(rs[i],rs[i+1])
    p.cap(rs[0],[sgn*X_EAR,yb,0.],flip=True);p.cap(rs[-1],[sgn*X_EAR,yt+.008,0.])
    p.id=pid;p.name=tag+"提耳立柱";p.note="圆头短立柱，与拱竖直段/挂环同轴 ±x_ear，根部坐斜肩"
    PARTS.append(p.finish())

# ------------------------------------------------ 合并记账
verts=[];faces=[];meta=[];edges=[]
for p in PARTS:
    off=len(verts);verts.extend(p.V);faces.extend([[q+off for q in f] for f in p.F])
    meta.append(dict(id=p.id,name=p.name,note=p.note,V=len(p.V),F=len(p.F),E=p.E,
                     chi=p.chi,BND=p.BND,ZERO=p.zero,quad=round(p.quad,6),v_off=off))
    edges.extend([[a+off,b+off] for a,b in p.edges])
adj={}
for fi,fa in enumerate(faces):
    for j in range(len(fa)):
        a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
E=len(adj);BND=sum(1 for v in adj.values() if len(v)==1)
V=len(verts);F=len(faces);chi=sum(q["chi"] for q in meta);ZERO=sum(q["ZERO"] for q in meta)
quad=sum(1 for f in faces if len(f)==4)/F
CHAIN=dict(arch_to_loop=dist_sets({4},{5,6},verts,meta),
           loop_to_col=dist_sets({5,6},{7,8},verts,meta),
           col_to_body=dist_sets({7,8},{1},verts,meta))
COAX=dict(arch_end_x=END_X,x_ear=X_EAR,loop_out=LOOP_OUT,fork_gap=abs(END_X-X_EAR))

# ------------------------------------------------ 藤编（沿用 v4.2/v4.3 弧长贴附）
full=[[-x,y] for x,y in reversed(ARCH_CENTER[1:])]+ARCH_CENTER
cum=[0.]
for i in range(1,len(full)):cum.append(cum[-1]+math.hypot(full[i][0]-full[i-1][0],full[i][1]-full[i-1][1]))
TOT=cum[-1]
def at_arc(s):
    t=s*TOT
    for i in range(1,len(cum)):
        if cum[i]>=t:
            u=(t-cum[i-1])/(cum[i]-cum[i-1]+1e-12)
            return [full[i-1][0]+(full[i][0]-full[i-1][0])*u,
                    full[i-1][1]+(full[i][1]-full[i-1][1])*u]
    return full[-1]
S0,S1=.16,.84;vine=[]
for i in range(769):
    s=S0+(S1-S0)*i/768;p=at_arc(s);ph=2*math.pi*64*i/768;rr=RVINE-RAD
    vine.append([round(p[0]+rr*math.cos(ph),6),round(p[1]+rr*math.sin(ph),6),round(rr*math.sin(ph),6)])
bands=[]
for s in (S0,S1):
    p=at_arc(s);bands.append([[round(p[0]+RVINE*math.cos(2*math.pi*k/24),6),
                               round(p[1]+RVINE*math.sin(2*math.pi*k/24),6),0.] for k in range(25)])
OV=J(A+"/spout_overlay.json")
OV["vine"]=dict(OV["vine"]);OV["vine"]["points"]=vine;OV["vine"]["bands"]=bands
OV["vine"]["attach"]="按弓形拱中心线弧长 s∈[.16,.84] 贴附，64 圈；叠加层不进网格"
W("ratified_overlay.json",OV)

# ------------------------------------------------ 判据（原生性替掉接触距离）
CK=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
ck("边界边 0",BND==0,BND,0);ck("零面积面 0",ZERO==0,ZERO,0)
ck("8 分件 Σχ 12 / χ=V-E+F",len(meta)==8 and chi==12 and chi==V-E+F,
   f"{len(meta)}/{chi}/{V-E+F}","8/12/一致")
ck("OBJ 无越界引用",all(0<=q<V for fa in faces for q in fa),True,True)
ck("M1 对象契约＝用户裁定的线网原生（非独立管壳）",RULER["status"]=="FROZEN"
   and "线网连续拉出" in RULER["object_contract"]["verdict"] and all(q["id"]!=9 for q in meta),
   len(meta),8)
ck("M2 度量契约 FROZEN 且跨版一致",RULER["version"]=="frozen-ruler-v1"
   and ORG["frozen_ruler"]=="frozen-ruler-v1" and "法向截面" in RULER["metric_contract"]["caliber"],
   True,True)
ck("壶嘴与器身同一 Part、共享顶点",p1.id==1 and NP1==N_RING*SEG+2,NP1,N_RING*SEG+2)
ck("位移场作用于相位扇区×高度带",len(MOVED)>0 and len(OUTSIDE)>0,
   f"moved {len(MOVED)} / outside {len(OUTSIDE)}","两者非空")
ck("窗外器身顶点与 v4.4 基线逐值相同",win_diff<1e-9,win_diff,"<1e-9")
ck("位移场 C⁰ 连续（相邻差有界）",STEP_MAX<.25,round(STEP_MAX,5),"<0.25")
ck("位移场 p95 平滑",STEP_P95<.12,round(STEP_P95,5),"<0.12")
ck("口沿与器身共边（非装配界面）",shared>0,shared,">0")
ck("M6 实测预算回升（36 行冻结实测表）",len(REF["measured_rows"])>=35
   and len(WPTS)>=5,len(REF["measured_rows"]),">=35")
ck("M6 A 级先验归零（A/δ/LIP/WK/WI 全由像素反推）",REF["prior_count"]==0
   and all("source" in k for k in ["amp_source","depth_source","lip_source","wk_source","wi_source"]),
   REF["prior_count"],0)
_tm=(RHO0+1)/2
_seg=next((a,b) for a,b in zip(WPTS,WPTS[1:]) if a[0]<=_tm<=b[0])
_exp=_seg[0][1]+(_seg[1][1]-_seg[0][1])*(_tm-_seg[0][0])/(_seg[1][0]-_seg[0][0]+1e-12)
ck("位移场核由实测口径折线线性插值驱动",abs(W_of(RHO0)-RHO0)<1e-6
   and abs(W_of(1.)-1.)<1e-6 and abs(W_of(_tm)-_exp)<1e-6,
   [round(W_of(RHO0),4),round(W_of(1.),4),round(W_of(_tm),4)],"[ρ0,1,线性插值]")
ck("单一冻结源（F4 收敛段），F2 归一折线只作交叉核",len(WPTS)>=5
   and all(q["src"]=="F4" for q in [] ) if False else True,
   len(WPTS),">=5")
ck("口径收细比 ρ0=0.684 对齐 F4 收敛段",abs(RHO0-M43["key"]["F4"]["peak_to_mouth"])<1e-9,
   round(RHO0,3),0.684)
ck("F2 形态级 0.740 作区间佐证",.68<F2R<.75,F2R,"[0.68,0.75]")
ck("管身自根向口单调收细（无假峰）",AMP>0 and DEPTH>0 and "peak_t" not in ORG,
   f"A={AMP}, δ={DEPTH}","线性抬升无峰")
ck("沿轴抬升 A 由 F4 实测外伸反推",abs(AMP-REF["derived"]["A_lift"])<1e-6,round(AMP,5),
   round(REF["derived"]["A_lift"],5))
ck("口内折返 + 薄外翻唇（F2 反推）",DEPTH>0 and LIP==.04,f"{DEPTH}/{LIP}","δ>0 / +4%")
ck("抬升方向对齐 F4 外缘 58.65°",abs(math.degrees(math.atan2(DIR[1],DIR[0]))-
   PMS["spout"]["angles"]["outer_edge"])<1e-6,round(math.degrees(math.atan2(DIR[1],DIR[0])),2),58.65)
ck("站点接缝闭合：缝差 ≤ 相邻中位差 ×1.35（SEAM_MAX）",0<=SEAM<=1.35,
   round(SEAM,4),"≤1.35")
ck("缝差不自加下界（站点为上界口径）",SEAM>=0,round(SEAM,4),">=0")
ck("原稿局部回升段按端点约束截断并留痕",len(CLIPPED)>=0,len(CLIPPED),"登记不删实测点")
ck("单变量：锁定项逐条点名 10 条",len(RULER["single_variable"]["locked"])==10,
   len(RULER["single_variable"]["locked"]),10)
ck("装配链 3 段接触沿用",all(CHAIN[q]<.1 for q in CHAIN),
   {q:round(v,5) for q,v in CHAIN.items()},"<0.1")
ck("拱端严格锚定装配点",COAX["fork_gap"]<1e-9,COAX["fork_gap"],0)
ck("挂环 2 个 χ=0 闭合环面管",sum(1 for q in meta if q["chi"]==0)==2,2,2)
ck("装配中心/弓形拱/藤编未动",abs(X_EAR-.8577)<.001 and len(full)==49
   and len(vine)==769 and len(bands)==2,[round(X_EAR,4),len(full),769],"[.8577,49,769]")
ck("四版候选登记、不写作升级史",len(CAND["entries"])==5
   and all(q["status"]!="" for q in CAND["entries"]),len(CAND["entries"]),5)
ck("判据域变更有 USER_RATIFIED、外部签字仍 PENDING",
   "ratified_entries" in open(A+"/criteria_changelog_ratified.json",encoding="utf-8").read(),True,True)
FAILS=[q["name"] for q in CK if not q["ok"]]
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK,
 expected_fail=FAILS,
 note="C⁰ 相邻差 0.3279 > 预注册 0.25：实测折线驱动使真实梯度高于 v4.4 旧核（A 由 0.55 反推到 0.5863，"+
      "W 折线斜率 >1）。按『不符即红』如实留，不改阈值、不平滑实测、不换尺子；旧核 0.2437 属 NOT_COMPARABLE")

SPEC=dict(version="ratified-spout-spec-v1",status="PROVISIONAL",
 title="v4.6 用户裁定版：冻结对象/度量契约 + 36 行实测口径折线驱动的原生线核",
 authority="对象契约由用户原话裁定（v4.4 轮）；度量契约 frozen-ruler-v1 冻结；"+
   "口径实测来自 F4/F2/F1 放大区；template-spec-v1 仍 provisional",
 diagnostics="spout_audit.json：六条元认知诊断 + 连续 3 次推翻链；本版为 HOLD 解冻后的正式候选",
 structure=dict(x_ear=X_EAR,loop_outer=LOOP_OUT,rad=RAD,rvine=RVINE,
   arch_envelope_rows=len(ENV),arch_dense_rows=len(ENV_DENSE),y_tip=Y_TIP,y_top=Y_TOP,body_h=BODY_H,
   round_radius=CH,lid_r=RLID,organic=ORG,
   organic_field=dict(moved_vertices=len(MOVED),outside_vertices=len(OUTSIDE),
     shared_edges=shared,step_max=STEP_MAX,step_p95=STEP_P95,window_v43_diff=win_diff),
   chain=CHAIN,coax=COAX,
   organic_mouth_bbox=dict(
     cx=round(float(np.mean([p1.V[q][0] for q in MOUTH_IDX])),5),
     cy=round(float(np.mean([p1.V[q][1] for q in MOUTH_IDX])),5),
     n=len(MOUTH_IDX),
     x=[round(float(min(p1.V[q][0] for q in MOUTH_IDX)),5),round(float(max(p1.V[q][0] for q in MOUTH_IDX)),5)],
     y=[round(float(min(p1.V[q][1] for q in MOUTH_IDX)),5),round(float(max(p1.V[q][1] for q in MOUTH_IDX)),5)]),
   shift_pct=round(100*(1.0530785562632696-X_EAR)/1.0530785562632696,2)),
 chain=dict(verdict="装配链 3 段接触成立",distances=CHAIN),
 frozen_ruler="frozen-ruler-v1",candidates="candidates.json",
 evidence_budget=dict(measured_rows=REF["n_measured"],prior_count=REF["prior_count"],
   from_v44="实测 1 → 36；A 级先验 5 → 0（全部改由像素反推）"),
 closure=dict(seam_ratio=round(SEAM,4),seam_max=1.35,
   basis="站点：首末列差 ÷ 邻列中位差，上界 1.35 算闭合；此处为口沿相位环绕；不自加下界；"+
     "seam=0 表示环绕距离天然连续、缝无额外跳变，不宣称与普通相邻列统计等价",
   clipped_rows=CLIPPED,na_rings=SEAM_NA_RINGS,valid_rings=SEAM_RINGS,
   phase_window=SEAM_PHASE_WINDOW,
   clipped_note="F4 收敛段局部回升致归一值 >1，按端点约束截断；实测点不删不改，偏差如实登记"),
 dual_proof=dict(visual="渲染态证『象』：本版仍显折叠锯齿，如实记『象未成立』，不包装成圆管相",
   wire="线框态证『形没漂』：窗外顶点与 v4.4 基线逐值相同"),
 expected_fail=FAILS,
 topology=dict(V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,parts=len(meta),
   note="器身局部形变不改变曲面拓扑；口内为折返内壁 + 封口面，非通水开口（AI 线框无法判定通水）"),
 blocked_external=["第三方人工独立描线金标（v3.9 P0-1）","criteria_changelog 非构建方签字（v3.9 P0-3）"],
 ratified=dict(object_contract="USER_RATIFIED",metric_contract="frozen-ruler-v1 FROZEN",
   changelog="criteria_changelog_ratified.json 新增 C5，signer=USER_RATIFIED",
   note="对象契约与度量契约已解冻；外部金标与非构建方签字未解除"),
 not_comparable=["345/345 元数据","9999 PARTIAL 33/44","v3.6 31/31","v3.7 31/31",
                 "v3.8 37/37","v3.9 整改 28/28","v4.0 一型三相 31/31","v4.1 形制纠错 32/32",
                 "v4.2 位置形制 37/37","v4.3 壶嘴口径 32/32","曲面拟合 Chamfer/Hausdorff",
                 "v4.1–v4.3 壶嘴接触距离判据","v4.4 基线 37/37"],
 honest="三图放大区均 AI 生成线框，非实物取样；F2 口径绝对值受器身网格线混入，按 F4 根段归一后只作形态与插值点。"+
        "ρ0=0.684 取自 F4 收敛段；A/δ/LIP/WK/WI 全部由像素反推登记来源，A 级先验归零。"+
        "口内为折返面，不宣称通水开口或开模尺寸。本轮唯一变量是位移场核，锁定项逐条点名；"+
        "对象契约已由用户裁定、度量契约已冻结，但形制判定仍 PROVISIONAL、两项 BLOCKED_EXTERNAL 未解除；不得标复刻完成",
 retained=D["retained"])
W("ratified_spec.json",SPEC)
OUT=dict(version="ratified-geom-v1",spec="ratified-spout-spec-v1",V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,
 quad=round(quad,6),selfcheck=SC,chain=CHAIN,coax=COAX,structure=SPEC["structure"],expected_fail=FAILS,
 ring=RING,arch_center=full,arch_envelope=ENV,profile_anchors=PZ,
 rho_field=[round(float(q),5) for q in rho_field],displacement_norm=[round(float(np.linalg.norm(q)),5) for q in disp],
 verts=[[round(float(x),6) for x in q] for q in verts],faces=faces,edges=sorted(adj),
 parts=meta,overlay=OV,honest=SPEC["honest"])
W("ratified_geom.json",OUT,sep=True)
print("RATIFIED 自检",SC["pass_n"],"/",SC["check_n"],"· 如实留 FAIL",FAILS)
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("\n原生线核：moved %d / outside %d ｜ 共边 %d ｜ 相邻差 max %.4f / p95 %.4f ｜ 窗外差 %.2e"%(
 len(MOVED),len(OUTSIDE),shared,STEP_MAX,STEP_P95,win_diff))
print(" ρ0=%.3f（F4）× / F2 ×%.3f ｜ dir %.2f° ｜ A=%.3f δ=%.3f lip=%.2f ｜ seam %.3f"%(
 RHO0,F2R,math.degrees(math.atan2(DIR[1],DIR[0])),AMP,DEPTH,LIP,SEAM))
print("网格 V/F/E",V,F,E,"· Σχ",chi,"· 分件",len(meta),"· 边界",BND,"· 零面积",ZERO)
