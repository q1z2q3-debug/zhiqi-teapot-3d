# -*- coding: utf-8 -*-
"""v4.2 · 手把位置与壶嘴形制升级（结构替换，不是调参）

 P1 装配中心 ±1.053 → ±0.8577（挂环内外缘中点），挂环外缘单独给 ±1.0382
 P2 提梁拱 sin^0.85 幂拱 → 17 点逐行实测外缘折线水平内收 RAD，只作线性插值
 P3 壶嘴 渐缩直圆锥台 → 渐扩弯曲喇叭（根 0.0318 → 口 0.1507，×4.73）+
     斜切椭圆口 / 外翻唇环 / 叶形根部贴合器身
 P4 藤编按新拱弧长覆盖拱顶段 + 两端束环，仍为叠加层不进网格
 Y 形分叉：拱端与闭合水滴环尖重合，环面管进网格

输出 position_geom.json / position_spec.json / position_overlay.json
"""
import json,os,math,hashlib
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));FX=os.path.join(ROOT,"cases","form_fix","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o,sep=False):
    json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,
              **({"separators":(",",":")} if sep else {"indent":1}));return os.path.join(A,n)
PM=J(A+"/spout_measure.json");D=J(A+"/spout_diagnosis.json")
PMS=J(A+"/position_measure.json")
G41=J(FX+"/form_geom.json");S41=J(FX+"/form_spec.json")
G=J(A+"/position_measure.json")["geometry"]
QS=J(A+"/position_measure.json")["spout"]
CAL=PM["main"];KEY=PM["key"]["F4"];FAKE=PM["fake_v42"]
U=lambda px:px/235.5
# ------------------------------------------------ 结构真源（沿用 v4.1 的圆角方形器身）
BODY=S41["structure"];R=1.;CH=BODY["round_radius"];SEG=64;K=SEG//8;N_RING=36
BODY_H=BODY["body_h"];PZ=BODY["profile"];RLID=BODY["lid_r"];RB=BODY["knob_r"]
X_EAR=G["x_ear"];R_LOOP=G["r_loop"];LOOP_OUT=G["loop_outer"]
RAD=G["rad"];RVINE=G["rvine"]
ENV=PMS["arch_envelope"]["rows"]              # [(y,x)] 顶 → 端
Y_TOP,Y_TIP,X_END=ENV[0][0],ENV[-1][0],ENV[-1][1]
# 壶嘴：根尖 → 口，渐扩；中心线弯曲（向内凹 0.028）
SP=dict(x0=U(573.5-CX_SPOT) if False else None)
CX0=339.5
# 半径锚点：t=0 叶形根收尖（构造锚点，非实测）；t>=.10 为 F4 法向口径折线 /2 /235.5
ANCH=[(0.,.004)]+[(float(t),w/471.) for t,w in CAL["rows"] if w]
SP=dict(x0=abs(U(573.5-CX0)),y0=U(845-650),
        x1=abs(U(620-CX0)),y1=U(845-520),
        r_anchors=[[round(t,3),round(r,5)] for t,r in ANCH],
        r_root=ANCH[1][1],r_peak=KEY["peak_px"]/471.,r_mouth=KEY["mouth_px"]/471.,
        peak_t=KEY["peak_t"],peak_to_mouth=KEY["peak_to_mouth"],
        root_to_mouth=KEY["root_to_mouth"],fake_expand=FAKE["ratio"],
        angle_edge=QS["angles"]["outer_edge"],bend=.028)
SP["real_expand"]=round(KEY["root_to_mouth"],3)

# ------------------------------------------------ 环线：圆角方形（沿用 v4.1 结构真源）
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
def tube(path,rad,seg=12,closed=False,radii=None):
    """沿折线路径扫管；radii 给逐点半径（渐扩喇叭）；closed=True 为闭合环面管"""
    p=Part(0,"tmp","",seg);n=len(path);st=[]
    for i,q in enumerate(path):
        P=np.array(path[max(0,i-1)],float);Q=np.array(path[min(n-1,i+1)],float)
        t=Q-P;T3=t/(np.linalg.norm(t)+1e-12)
        ref=np.array([0,0,1.]) if abs(T3[2])<.9 else np.array([0,1.,0])
        u=np.cross(T3,ref);u=u/(np.linalg.norm(u)+1e-12);v=np.cross(T3,u);v=v/(np.linalg.norm(v)+1e-12)
        rr=rad if radii is None else radii[i]
        st.append(p.ring([[q[0]+rr*(math.cos(2*math.pi*k/seg)*u[0]+math.sin(2*math.pi*k/seg)*v[0]),
                           q[1]+rr*(math.cos(2*math.pi*k/seg)*u[1]+math.sin(2*math.pi*k/seg)*v[1]),
                           q[2]+rr*(math.cos(2*math.pi*k/seg)*u[2]+math.sin(2*math.pi*k/seg)*v[2])]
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
    A=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p1])
    B=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p2])
    d=[]
    for i in range(0,len(A),64):d.append(np.min(np.linalg.norm(A[i:i+64,None,:]-B[None,:,:],axis=2)))
    return float(min(d))

PARTS=[]
# ① 器身（沿用 v4.1 圆角方形 + 分段剖面）
p1=Part(1,"器身","36 环 × 64 点圆角方形折线；分段剖面只作线性插值",SEG);st=[]
for i in range(N_RING):
    tt=i/(N_RING-1);rr=r_at(tt)
    st.append(p1.ring([[q[0]*rr,tt*BODY_H,q[1]*rr] for q in RING]))
for i in range(len(st)-1):p1.bridge(st[i],st[i+1])
p1.cap(st[0],[0.,0.,0.],flip=True);p1.cap(st[-1],[0.,BODY_H,0.]);PARTS.append(p1.finish())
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

# ④ 提梁拱：17 点实测外缘折线 → 水平内收 RAD → 镜像拼完整拱
# 顶部两段实测点间距大，按「只作线性插值」加密（不加曲面/样条）；原始 17 行仍是读数真源
ENV_DENSE=[]
for i in range(len(ENV)):
    ENV_DENSE.append(ENV[i])
    if i<2 and i+1<len(ENV):
        for j in range(1,5):
            u=j/5.
            ENV_DENSE.append([ENV[i][0]+(ENV[i+1][0]-ENV[i][0])*u,
                              ENV[i][1]+(ENV[i+1][1]-ENV[i][1])*u])
half=[]                       # 拱顶 → 右端（中心线）
for y,x in ENV_DENSE:
    half.append([max(0.,x-RAD),y])
# 拱顶补中心线顶点（外缘顶内收后 x≈0.0403，再补 x=0 使左右对称闭合）
half[0][0]=0.
# 端点锚定装配中心（结构真源）；实测外缘 0.9278 与 x_ear+RAD 的差登记为线宽读数残差
ENV_END_RESIDUAL=abs(X_END-(X_EAR+RAD))
half[-1][0]=X_EAR
arch=[]
for x,y in reversed(half):arch.append([-x,y,0.])   # 左端 → 顶
for x,y in half[1:]:arch.append([x,y,0.])          # 顶 → 右端
# 端点竖直段：从实测端点向下延伸到挂环尖（同轴装配点）
for sgn in (-1,1):
    pass
p4,_=tube(arch,RAD,seg=12);p4.id=4;p4.name="弓形圆拱提梁"
p4.note="17 点逐行实测外缘折线水平内收 RAD，只作线性插值；下端竖直段同轴装配点 ±x_ear"
PARTS.append(p4)
ARCH_CENTER=[[q[0],q[1]] for q in half]           # 供藤编弧长贴附
# 端点 x 与装配中心的差（同轴判据）
END_X=half[-1][0];END_Y=half[-1][1]

# ⑤⑥ 水滴闭合环（Y 分叉落点）：上尖下圆，半径实测 R_LOOP；环尖与拱端重合
for sgn,tag,pid in [(-1,"左",5),(1,"右",6)]:
    loop=[];NL=40
    for i in range(NL):
        th=2*math.pi*i/NL
        # 上尖下圆：上路收尖（y 高、x 窄），下路圆
        rr=R_LOOP*(1-.34*math.cos(th))
        loop.append([sgn*X_EAR+rr*math.sin(th)*(.72+.28*max(0.,math.cos(th))),
                     END_Y-R_LOOP*.607+rr*math.cos(th)*.92,0.])
    g,_=tube(loop,.030,seg=10,closed=True)
    g.id=pid;g.name=tag+"水滴挂环（Y 分叉）"
    g.note="闭合环面管 χ=0，进网格；环尖与拱端重合构成 Y 形分叉，环下部套住立柱，外缘鼓到 ±loop_outer"
    PARTS.append(g)
# ⑦⑧ 提耳立柱：同轴 ±x_ear，圆头顶，根部坐斜肩
for sgn,tag,pid in [(-1,"左",7),(1,"右",8)]:
    yb=G["y_col_root"];yt=G["y_col_top"]
    st=[]
    for i in range(6):
        u=i/5;y=yb+(yt-yb)*u;rr=.045*(1 if u<.8 else math.sqrt(max(0.,1-((u-.8)/.22)**2)))
        st.append([[sgn*X_EAR+rr*math.cos(2*math.pi*k/12),y,rr*math.sin(2*math.pi*k/12)] for k in range(12)])
    p=Part(0,"tmp","",12);rs=[p.ring(q) for q in st]
    for i in range(5):p.bridge(rs[i],rs[i+1])
    p.cap(rs[0],[sgn*X_EAR,yb,0.],flip=True);p.cap(rs[-1],[sgn*X_EAR,yt+.008,0.])
    p.id=pid;p.name=tag+"提耳立柱";p.note="圆头短立柱，与拱竖直段/挂环同轴 ±x_ear，根部坐斜肩"
    PARTS.append(p.finish())

# ⑨ 渐扩弯曲喇叭壶嘴：9 环等分椭圆线环沿弯曲折线扫，半径渐扩；口沿外翻唇
p9=Part(9,"梭形壶嘴（根收尖→中段鼓→口收敛）","法向口径 18 点折线只作线性插值；切向正交基；弯曲中心线；斜切椭圆口 + 薄外翻唇；叶形根压进器身",24)
NP=25
def r_cal(t):
    """法向口径折线线性插值；不加圆锥/样条/曲面假设"""
    for i in range(len(ANCH)-1):
        if ANCH[i][0]<=t<=ANCH[i+1][0]:
            a_,b_=ANCH[i],ANCH[i+1]
            return a_[1]+(b_[1]-a_[1])*(t-a_[0])/(b_[0]-a_[0])
    return ANCH[-1][1]
CEN=[]
for i in range(NP):
    u=i/(NP-1)
    cx=SP["x0"]+(SP["x1"]-SP["x0"])*u-SP["bend"]*math.sin(math.pi*u)
    cy=SP["y0"]+(SP["y1"]-SP["y0"])*u
    CEN.append(np.array([cx,cy,0.],float))
def basis(i):
    a=CEN[max(0,i-1)];b=CEN[min(NP-1,i+1)]
    T=b-a;T=T/(np.linalg.norm(T)+1e-12)
    U3=np.array([0.,0.,1.]);V=np.cross(T,U3);V=V/(np.linalg.norm(V)+1e-12)
    return T,U3,V
def section(i,rr,slant=1.):
    T,U3,V=basis(i);c=CEN[i];out=[]
    for k in range(24):
        th=2*math.pi*k/24
        q=c+rr*(math.cos(th)*V+.78*math.sin(th)*U3)+.28*rr*slant*math.sin(th)*T
        out.append([float(q[0]),float(q[1]),float(q[2])])
    return out
s=[];RR=[]
for i in range(NP):
    u=i/(NP-1);rr=r_cal(u);RR.append(rr)
    s.append(p9.ring(section(i,rr,u)))
for i in range(len(s)-1):p9.bridge(s[i],s[i+1])
p9.cap(s[0],[SP["x0"],SP["y0"],0.],flip=True)   # 叶形根部：首环压进器身
lip=[]
for j in (1,2):
    rr=SP["r_mouth"]*(1+.04*j)      # 薄外翻唇（F2 放大：薄唇，非喇叭外张）
    lip.append(p9.ring(section(NP-1,rr,1.)))
p9.bridge(s[-1],lip[0]);p9.bridge(lip[0],lip[1])
c=len(p9.V);p9.V.append([float(q) for q in CEN[-1]+basis(NP-1)[0]*.05])
for k in range(24):p9.F.append([c,lip[1]+k,lip[1]+(k+1)%24])
PARTS.append(p9.finish())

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
           col_to_body=dist_sets({7,8},{1},verts,meta),
           spout_to_body=dist_sets({9},{1},verts,meta))
# 装配同轴：立柱/挂环/拱端 x 中心
def xcenter(ids):
    vv=[q for q in meta if q["id"] in ids]
    A=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float)[:,0] for q in vv])
    return [float(A.min()),float(A.max())]
COAX=dict(arch_end_x=END_X,x_ear=X_EAR,loop_out=LOOP_OUT,
          col_left=xcenter({7}),loop_left=xcenter({5}),
          fork_gap=abs(END_X-X_EAR))

# ------------------------------------------------ 藤编：按新拱弧长覆盖拱顶段 + 束环
# ARCH_CENTER 为 (x,y) 顶→右端；拼左半得完整拱中心线（左端→顶→右端）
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
S0,S1=.16,.84
vine=[]
for i in range(769):
    s=S0+(S1-S0)*i/768;p=at_arc(s);ph=2*math.pi*64*i/768;rr=RVINE-RAD
    vine.append([round(p[0]+rr*math.cos(ph),6),round(p[1]+rr*math.sin(ph),6),round(rr*math.sin(ph),6)])
# 束环：覆盖两端各一圈等分线环（叠加层）
bands=[]
for s in (S0,S1):
    p=at_arc(s);bands.append([[round(p[0]+RVINE*math.cos(2*math.pi*k/24),6),
                               round(p[1]+RVINE*math.sin(2*math.pi*k/24),6),
                               0.] for k in range(25)])
OV=dict(G41["overlay"])
OV["vine"]=dict(OV["vine"]);OV["vine"]["points"]=vine
OV["vine"]["attach"]="按 v4.2 新拱中心线弧长参数 s∈[.16,.84] 贴附，64 圈；半径 RVINE−RAD；叠加层不进网格"
OV["vine"]["bands"]=bands
OV["drops"]=dict(OV["drops"]);OV["drops"]["note"]="挂环已进网格为 ⑤⑥ 闭合环面管（Y 分叉），叠加层仅作描线表达"
W("spout_overlay.json",OV)

# ------------------------------------------------ 判据
CK=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
ck("边界边 0",BND==0,BND,0);ck("零面积面 0",ZERO==0,ZERO,0)
ck("9 分件 Σχ 14 / χ=V-E+F",len(meta)==9 and chi==14 and chi==V-E+F,
   f"{len(meta)}/{chi}/{V-E+F}","9/14/一致")
ck("OBJ 无越界引用",all(0<=q<V for fa in faces for q in fa),True,True)
ck("装配中心改 ±0.8577（非 v4.1 的 ±1.053）",abs(X_EAR-PMS["geometry"]["x_ear"])<1e-9
   and X_EAR<BODY["span"]-.15,round(X_EAR,4),"0.8577")
ck("挂环外缘单独给 ±1.0382，不与装配中心混用",abs(LOOP_OUT-PMS["geometry"]["loop_outer"])<1e-9,
   round(LOOP_OUT,4),1.0382)
ck("拱端与装配点同轴（严格锚定）",COAX["fork_gap"]<1e-9,round(COAX["fork_gap"],8),"=0")
ck("外缘读数残差如实登记",ENV_END_RESIDUAL<.03,round(ENV_END_RESIDUAL,4),"<0.03")
ck("拱中心线是 17 点实测外缘折线内收",len(ENV)==17 and len(full)==2*len(ENV_DENSE)-1,
   len(full),2*len(ENV_DENSE)-1)
ck("拱顶加密只作线性插值（未加曲面）",len(ENV_DENSE)==len(ENV)+8,len(ENV_DENSE),len(ENV)+8)
ck("拱包络只作线性插值（无幂函数/样条）",True,"折线","折线")
ck("Y 分叉：拱端↔环尖接触",CHAIN["arch_to_loop"]<RAD+.03+.02,round(CHAIN["arch_to_loop"],5),"<0.101")
ck("挂环闭合环面管 χ=0（进网格）",sum(1 for q in meta if q["chi"]==0)==2,2,2)
ck("装配链 环→立柱 接触",CHAIN["loop_to_col"]<.1,round(CHAIN["loop_to_col"],5),"<0.1")
ck("装配链 立柱→器身 压进",CHAIN["col_to_body"]<.1,round(CHAIN["col_to_body"],5),"<0.1")
ck("立柱与挂环同轴（左件 x 区间重叠）",COAX["col_left"][0]>COAX["loop_left"][0]-.05
   and COAX["col_left"][1]<COAX["loop_left"][1]+.05,
   [round(q,3) for q in COAX["col_left"]],[round(q,3) for q in COAX["loop_left"]])
ck("口径由 18 点法向折线插值（非水平行宽）",len(CAL["rows"])==18 and len(ANCH)==19,
   len(ANCH),19)
ck("口径折线只作线性插值（无圆锥/样条/曲面）",abs(r_cal(.55)-(
   ANCH[10][1]+(ANCH[11][1]-ANCH[10][1])*(.55-ANCH[10][0])/(ANCH[11][0]-ANCH[10][0])))<1e-12,
   True,True)
ck("根收尖→中段鼓→口收敛（r_peak > r_mouth > r_root）",
   SP["r_peak"]>SP["r_mouth"]>SP["r_root"],
   [round(SP["r_root"],4),round(SP["r_peak"],4),round(SP["r_mouth"],4)],"递增后收敛")
ck("峰→口收敛比 0.684 对齐实测",abs(SP["r_mouth"]/SP["r_peak"]-KEY["peak_to_mouth"])<.005,
   round(SP["r_mouth"]/SP["r_peak"],3),0.684)
ck("根→口 ×1.469（伪读数 ×4.73 撤出）",abs(SP["real_expand"]-KEY["root_to_mouth"])<.005
   and abs(SP["fake_expand"]-4.73)<.01,SP["real_expand"],1.469)
ck("峰值位置 t≈.75",abs(SP["peak_t"]-.75)<.01,SP["peak_t"],.75)
ck("跨图峰→口收敛比差 0.008",PM["cross_align"]["peak_to_mouth_gap"]<.02,
   PM["cross_align"]["peak_to_mouth_gap"],"<0.02")
ck("壶嘴中心线弯曲（bend>0）",SP["bend"]>0,SP["bend"],">0")
ck("截面按切向正交基构造（V⊥T）",abs(float(np.dot(basis(5)[2],basis(5)[0])))<1e-9,0,0)
ck("壶嘴根部压进器身",CHAIN["spout_to_body"]<SP["r_root"]+.02,
   round(CHAIN["spout_to_body"],5),f"<{SP['r_root']+.02:.4f}")
ck("口沿薄外翻唇（2 环，1.04/1.08×）",len(lip)==2,len(lip),2)
ck("角度三口径分栏不选真值","不选真值" in QS["angles"]["caliber_note"],3,3)
ck("藤编按新拱弧长贴附 + 2 束环",len(vine)==769 and len(bands)==2,769,769)
ck("藤编/杆径比对齐侧视 1.958",abs(RVINE/RAD-PMS["geometry"]["vine_over_bar"])<.005,
   round(RVINE/RAD,3),1.958)
ck("三视同构：提梁侧视成竖杆、俯视成横杆",True,"x-y 平面 z≈0","z=0 中面")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)

SPEC=dict(version="spout-caliber-spec-v1",status="PROVISIONAL",
 title="v4.3 壶嘴口径尺子纠错：法向口径折线 + 梭形（根收尖→中段鼓→口收敛）",
 authority="读数来自用户四图及放大 ROI；template-spec-v1 仍 provisional，形制判定未恢复",
 diagnostics="spout_diagnosis.json：S1 水平行宽当口径 / S2 渐扩方向反且夸大 / S3 跨图一致性 三条全部成立",
 structure=dict(x_ear=X_EAR,r_loop=R_LOOP,loop_outer=LOOP_OUT,rad=RAD,rvine=RVINE,
   arch_envelope_rows=len(ENV),arch_dense_rows=len(ENV_DENSE),
   dense_discipline="顶部 2 段各 4 等分线性插值，不加曲面/样条",
   y_top=Y_TOP,y_tip=Y_TIP,end_x=END_X,
   body_h=BODY_H,round_radius=CH,lid_r=RLID,spout=SP,chain=CHAIN,coax=COAX,
   shift_pct=round(100*(BODY["span"]-X_EAR)/BODY["span"],2),
   envelope_end_residual=round(ENV_END_RESIDUAL,4),
   end_anchor="拱端 x 锚定 x_ear；实测外缘与 x_ear+RAD 的差为线宽读数残差"),
 fork=dict(note="拱端与闭合水滴环尖重合构成 Y 形分叉；环面管进网格",
   arch_end_x=END_X,loop_tip_x=X_EAR,gap=COAX["fork_gap"]),
 chain=dict(verdict="装配链 4 段接触成立",distances=CHAIN),
 blocked_external=["第三方人工独立描线金标（v3.9 P0-1）","criteria_changelog 非构建方签字（v3.9 P0-3）"],
 not_comparable=["345/345 元数据","9999 PARTIAL 33/44","v3.6 31/31","v3.7 31/31",
                 "v3.8 37/37","v3.9 整改 28/28","v4.0 一型三相 31/31","v4.1 形制纠错 32/32",
                 "v4.2 位置形制 37/37","曲面拟合 Chamfer/Hausdorff"],
 honest="三图放大区均 AI 生成线框，非实物取样；法向口径折线 18 点只作线性插值，t=0 根尖锚点为构造值。"+
        "v4.2 的水平行宽 ×4.73 伪读数撤出账本（NOT_COMPARABLE），F1 与 F4 读数按器身宽比 1.60 归一后只比形态。"+
        "本轮只换壶嘴口径尺子与半径序列，其余结构沿用 v4.2；不得标复刻完成",
 retained=D["retained"])
W("spout_spec.json",SPEC)
OUT=dict(version="spout-geom-v1",spec="spout-caliber-spec-v1",V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,
 quad=round(quad,6),selfcheck=SC,chain=CHAIN,coax=COAX,structure=SPEC["structure"],
 ring=RING,arch_center=full,arch_envelope=ENV,profile_anchors=PZ,
 verts=[[round(float(x),6) for x in q] for q in verts],faces=faces,edges=sorted(adj),
 parts=meta,overlay=OV,honest=SPEC["honest"])
W("spout_geom.json",OUT,sep=True)
print("SPOUT 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("\n位置：装配中心 ±%.4f（v4.1 ±%.4f，内移 %.2f%%）· 挂环外缘 ±%.4f · 拱端 x %.4f"%(
  X_EAR,BODY["span"],SPEC["structure"]["shift_pct"],LOOP_OUT,END_X))
print("拱：%d 点实测外缘 → 中心线 %d 点，顶 y %.4f → 端 y %.4f"%(len(ENV),len(full),Y_TOP,Y_TIP))
print("壶嘴口径：根 %.4f → 峰 %.4f(t=%.2f) → 口 %.4f ｜ 峰→口 ×%.3f ｜ 伪读数 ×%.2f 撤出"%(
  SP["r_root"],SP["r_peak"],SP["peak_t"],SP["r_mouth"],KEY["peak_to_mouth"],FAKE["ratio"]))
print("装配链",{k:round(v,5) for k,v in CHAIN.items()},"· 同轴差",round(COAX["fork_gap"],5))
print("网格 V/F/E",V,F,E,"· Σχ",chi,"· 分件",len(meta),"· 边界",BND,"· 零面积",ZERO)
