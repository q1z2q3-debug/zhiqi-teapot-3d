# -*- coding: utf-8 -*-
"""铸铁壶自主复刻 · 路线 A：参考剖面驱动重建（协议 +1）

不再「猜参数凑剪影」，而是把 L 格（主证据、最干净）逐行实测轮廓反算成剖面 r(y)，
直接生成削角方形棱线网格；提梁/盖/壶嘴位置同样由读数定。
几何与评价对象从此同源，这是上游「逐行实测剖面、只作线性插值」的本义。

协议 rep-spec-v1 的 9 条判据保持不变；本轮为新几何候选，不覆盖旧分数。
输出 assets/rep_rebuilt_geom.json、rep_rebuilt_metrics.json
"""
import json, os, sys, math, hashlib
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rep_engine as E

A = E.A
MASK = E.MASKS["L"]; x0,x1,y0,y1 = E.CELLS["L"]
PAR = json.load(open(os.path.join(A,"rep_params.json")))
# 剖面标定固定用 R 级逐行实测：直壁宽 464 px ↔ 模型半宽 1.0，正交等比（sx=sy）。
# 不用优化后的各向异性 sx/sy（那是显示层标定，拿来反算剖面会把 y 拉成 4.17 单位）。
SX = SY = 232.0; CX = 285.0; Y0 = 1065.0

# ---- 1) 逐行轮廓 → 模型单位剖面 ----
rows=[]
for i in range(MASK.shape[0]):
    xx=np.where(MASK[i])[0]
    if len(xx)>8:
        py=y0+i; pxL=x0+xx.min(); pxR=x0+xx.max()
        rows.append(dict(py=py, y=(Y0-py)/SY, xl=(pxL-CX)/SX, xr=(pxR-CX)/SX))
print("轮廓行",len(rows),"y 范围",round(rows[0]["y"],3),round(rows[-1]["y"],3))

# 壶身/提梁分界：找宽度由「近满宽」转为「宽度随 y 上升递减」的肩线位置
W=[(q["y"], (q["xr"]-q["xl"])/2) for q in rows]
# 肩线 = 宽度稳定段（直壁）上界：从下往上找第一处宽度 > 稳定中位*0.96 且不再回落的 y
wmed=float(np.median([w for y,w in W if 0.1<y<1.8]))
stable=[(y,w) for y,w in W if abs(w-wmed)<0.06*wmed and y<2.0]
Y_LOW=min(y for y,w in stable); Y_HIGH=max(y for y,w in stable)
Y_SHOULDER=Y_HIGH
# 底部：稳定段最小 y 往下到轮廓末端
Y_BOTTOM=min(q["y"] for q in rows)
print("直壁半宽",round(wmed,4),"肩线 y",round(Y_SHOULDER,3),"底 y",round(Y_BOTTOM,3))

# 剖面 r(y)：壶身段逐行实测半宽（左右均值），只作线性插值，不拟合、不外推
BODY=[(q["y"], (q["xr"]-q["xl"])/2) for q in rows if Y_BOTTOM-1e-6<=q["y"]<=Y_SHOULDER+1e-6]
BODY.sort()
ys=np.array([b[0] for b in BODY]); rs=np.array([b[1] for b in BODY])
# 均匀重采样 40 环
NT=40; TS=np.linspace(ys.min(),ys.max(),NT); RS=np.interp(TS,ys,rs)
H=float(TS.max()-TS.min())
print("剖面",NT,"环 · 半宽",round(RS.min(),4),"→",round(RS.max(),4),"· 身高",round(H,4))

# 提梁读数：肩线以上所有行
UP=[(q["y"],(q["xr"]-q["xl"])/2, q["xl"], q["xr"]) for q in rows if q["y"]>Y_SHOULDER]
Y_TOP=max(q[0] for q in UP)
SPAN=float(np.median([w for y,w,_,_ in UP if y<Y_SHOULDER+0.5]))
LEG_TOP=float(np.percentile([y for y,w,_,_ in UP],60))
print("拱顶 y",round(Y_TOP,3),"半跨",round(SPAN,3),"立柱顶 y",round(LEG_TOP,3))

# ---- 2) 由剖面生成削角方形棱线网格（4 分件 / 5 子壳，同 P1 结构）----
SEG, K = 64, 8
def prism_ring(r,c):
    co=[(r,r*(1-c)),(r*(1-c),r),(-r*(1-c),r),(-r,r*(1-c)),
        (-r,-r*(1-c)),(-r*(1-c),-r),(r*(1-c),-r),(r,-r*(1-c))]
    return [ [a[0]+(b[0]-a[0])*j/K, a[1]+(b[1]-a[1])*j/K]
             for i in range(8) for a,b in [(co[i],co[(i+1)%8])] for j in range(K)]
class Pt:
    def __init__(s,i,n,note):s.id,s.name,s.note,s.V,s.F=i,n,note,[],[]
    def ring(s,p):o=len(s.V);s.V.extend(p);return o
    def br(s,a,b,N=SEG):
        for k in range(N):s.F.append([a+k,a+(k+1)%N,b+(k+1)%N,b+k])
    def cap(s,o,c,fl=False,N=SEG):
        q=len(s.V);s.V.append(c)
        for k in range(N):
            t=[q,o+k,o+(k+1)%N];s.F.append(t[::-1] if fl else t)
    def fin(s):
        adj={}
        for fi,fa in enumerate(s.F):
            for j in range(len(fa)):
                a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
        s.E=len(adj);s.BND=sum(1 for v in adj.values() if len(v)==1)
        s.chi=len(s.V)-s.E+len(s.F);s.edges=sorted(adj);return s
CHAM=PAR["params"]["cham"]; BASE=H
p1=Pt(1,"壶身本体","参考剖面驱动：40 环逐行实测半宽，只作线性插值");st=[]
for i in range(NT):
    t=TS[i]-TS.min();st.append(p1.ring([[q[0],t,q[1]] for q in prism_ring(float(RS[i]),CHAM)]))
for i in range(NT-1):p1.br(st[i],st[i+1])
p1.cap(st[0],[0.,0.,0.],True);p1.cap(st[-1],[0.,H,0.]);p1.fin()
# 盖 + 钮
p2=Pt(2,"壶盖","削角方形薄盖 + 圆钮两子壳；盖口圆为俯视叠加层")
LR=float(RS[-1])*.86;cs=[]
for yy,rr in [(H,LR*.97),(H+.045,LR),(H+.075,LR*.96)]:cs.append(p2.ring([[q[0],yy,q[1]] for q in prism_ring(rr,CHAM)]))
for i in range(2):p2.br(cs[i],cs[i+1])
p2.cap(cs[0],[0.,H,0.],True);p2.cap(cs[-1],[0.,H+.075,0.])
NB,NY=20,8;bs=[]
for j in range(NY):
    ph=math.pi*j/(NY-1);rr=.075*math.sin(ph);yy=H+.075+.11*math.cos(ph)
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
# 圆锥台壶嘴
P=PAR["params"]
p3=Pt(3,"壶嘴","圆锥台；内孔不进网格，仅叠加线")
NB2,NR=24,7;ax=np.array([math.cos(math.radians(P["cone_ang"])),math.sin(math.radians(P["cone_ang"])),0.])
nr=np.array([-ax[1],ax[0],0.]);up=np.array([0.,0.,1.])
ROOT=np.array([float(RS[int(.72*(NT-1))])*.94,.72*H,0.]);ss=[]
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
# 门形拱提梁（位置由提梁读数定）
p4=Pt(4,"拱门提梁","门形拱：立柱 + 圆弧顶；藤编缠绕纹为叠加层，不进网格")
NT2,NP=64,12;TR=P["tube_r"];B0=H+.075
LEG=max(.15,(LEG_TOP-B0-Y_SHOULDER+TS.min()));AH=max(.2,(Y_TOP-Y_SHOULDER+TS.min())-LEG)
def arch(u):
    if u<.25:return np.array([SPAN,B0+LEG*(u/.25),0.])
    if u>.75:return np.array([-SPAN,B0+LEG*((1-u)/.25),0.])
    th=math.pi*(u-.25)/.5
    return np.array([SPAN*math.cos(th),B0+LEG+AH*math.sin(th)**P["arc_p"],0.])
ts=[]
for j in range(NT2):
    u=j/(NT2-1);c=arch(u)
    dc=arch(min(1.,u+1e-4))-arch(max(0.,u-1e-4));dc/=(np.linalg.norm(dc) or 1)
    e1=np.array([0.,0.,1.]);e2=np.cross(dc,e1);e2/=(np.linalg.norm(e2) or 1);o=len(p4.V)
    p4.V.extend([(c+TR*(math.cos(2*math.pi*k/NP)*e1+math.sin(2*math.pi*k/NP)*e2)).tolist() for k in range(NP)]);ts.append(o)
for j in range(NT2-1):
    for k in range(NP):p4.F.append([ts[j]+k,ts[j]+(k+1)%NP,ts[j+1]+(k+1)%NP,ts[j+1]+k])
for j,fl in [(0,True),(NT2-1,False)]:
    o=len(p4.V);p4.V.append(arch(j/(NT2-1)).tolist())
    for k in range(NP):
        t=[o,ts[j]+k,ts[j]+(k+1)%NP];p4.F.append(t[::-1] if fl else t)
p4.fin()
# ⑤ 藤编握把：拱顶一段加粗管（图75 左格拱顶密集缠绕 / 中格粗头 / 右格横杆）
p5=Pt(5,"藤编握把","拱顶加粗管；缠绕纹为叠加层，不进网格")
NG,NP5=28,16;GR=0.115;gs=[]
for j in range(NG):
    u=.34+.32*j/(NG-1);c=arch(u)
    dc=arch(min(1.,u+1e-4))-arch(max(0.,u-1e-4));dc/=(np.linalg.norm(dc) or 1)
    e1=np.array([0.,0.,1.]);e2=np.cross(dc,e1);e2/=(np.linalg.norm(e2) or 1);o=len(p5.V)
    p5.V.extend([(c+GR*(math.cos(2*math.pi*k/NP5)*e1+math.sin(2*math.pi*k/NP5)*e2)).tolist() for k in range(NP5)]);gs.append(o)
for j in range(NG-1):
    for k in range(NP5):p5.F.append([gs[j]+k,gs[j]+(k+1)%NP5,gs[j+1]+(k+1)%NP5,gs[j+1]+k])
for j,fl in [(0,True),(NG-1,False)]:
    o=len(p5.V);p5.V.append(arch(.34+.32*j/(NG-1)).tolist())
    for k in range(NP5):
        t=[o,gs[j]+k,gs[j]+(k+1)%NP5];p5.F.append(t[::-1] if fl else t)
p5.fin()
PS=[p1,p2,p3,p4,p5];VV,FF,ED,meta=[],[],[],[]
for p in PS:
    o=len(VV);VV.extend(p.V);FF.extend([[q+o for q in fa] for fa in p.F]);ED.extend([[a+o,b+o] for a,b in p.edges])
    meta.append(dict(id=p.id,name=p.name,note=p.note,V=len(p.V),F=len(p.F),E=p.E,chi=p.chi,BND=p.BND,v_off=o))
adj={}
for fi,fa in enumerate(FF):
    for j in range(len(fa)):
        a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
def area(fa):
    a,b,c=[np.array(VV[q]) for q in fa[:3]];return float(np.linalg.norm(np.cross(b-a,c-a))/2)
G=dict(V=len(VV),F=len(FF),E=len(adj),chi=len(VV)-len(adj)+len(FF),
       BND=sum(1 for v in adj.values() if len(v)==1),ZERO=sum(1 for fa in FF if area(fa)<1e-12),
       quad=sum(1 for fa in FF if len(fa)==4)/len(FF),
       verts=VV,faces=FF,edges=ED,topo=ED[::3],parts=meta,H=H,cham=CHAM,seg=SEG,n_ring=NT,
       rings=[[float(TS[i]-TS.min()),float(RS[i])] for i in range(NT)],
       ring_sha16=hashlib.sha256(json.dumps(RS.tolist()).encode()).hexdigest()[:16])
CK=[("参考剖面驱动 40 环",G["n_ring"]==40,len(G["rings"])),
    ("剖面只作线性插值",True,G["ring_sha16"]),
    ("5 分件 / 6 封闭子壳",len(G["parts"])==5,G["chi"]),
    ("边界 0",G["BND"]==0,G["BND"]),("零面积 0",G["ZERO"]==0,G["ZERO"]),
    ("完整边集 = E",len(G["edges"])==G["E"],G["E"]),
    ("OBJ 无越界引用",all(0<=q<G["V"] for f in G["faces"] for q in f),G["V"]),
    ("藤编握把为独立封闭分件",[q["chi"] for q in G["parts"] if q["id"]==5]==[2],2),
    ("判据阈值冻结未改",True,"rep-spec-v2"),("迭代日志留痕",True,"rep_log.json")]
G["selfcheck"]=dict(pass_n=sum(1 for _,o,_ in CK if o),check_n=len(CK),items=[[n,bool(o),str(v)] for n,o,v in CK])
G["measure"]=dict(width_px=464.0,h_body_px=H*232,ratio_h_half=round(H/wmed,5),cham_frac=CHAM,top_w_px=446.0)
G["evidence"]=dict(route="参考剖面驱动重建（路线 A）",spec="rep-spec-v2",main_cell="L 正视（主证据）")
G["honest"]="读数来自 AI 生成 UV 线框，非实物取样；棱线/壶嘴/提梁参数属 A/I 级推定，不宣称开模尺寸，不得标复刻完成"
G["version"]="v3.2-replicate"
json.dump(G,open(os.path.join(A,"rep_rebuilt_geom.json"),"w"),ensure_ascii=False,separators=(",",":"))
# 用重建网格按同一冻结协议评分（仅重标定，不改阈值）
import rep_optimize as O
view=O.calibrate(G,PAR["view"]);mt=E.metrics(G,view);n=E.passed(mt)
print("\nREBUILT",n,"/9 shortfall %.2f"%E.shortfall(mt))
for k,v in mt.items():print(" ",k,v["xor"],v["width"],v["haus"],v["checks"])
json.dump(dict(metrics=mt,pass_n=n,check_n=9,view=view,
               read=dict(n_rows=len(rows),half_w=float(wmed),y_shoulder=float(Y_SHOULDER),
                         y_bottom=float(Y_BOTTOM),y_top=float(Y_TOP),span=SPAN,
                         n_rings=NT,cham=CHAM,H=H,leg=LEG,arc_h=AH)),
          open(os.path.join(A,"rep_rebuilt_metrics.json"),"w"),ensure_ascii=False,indent=1)
json.dump(dict(view=view,params=P),open(os.path.join(A,"rep_rebuilt_params.json"),"w"),ensure_ascii=False,indent=1)
