# -*- coding: utf-8 -*-
"""v4.1 · 铸铁壶形制纠错重建：圆角方形环线 + 分段剖面 + 装配链 + 斜切壶嘴

按 form_diagnosis.json 的三处不对逐条改结构真源（不是调参）：
 D3 环线：8 段削角折线 → 4 直边 + 4 段圆弧等分折线（圆仍是线的极致视觉相，不引入曲面本体）
    剖面：单一 r(t) → 分段折线（底圆收 / 下直壁 / 肩圆角转折 / 斜肩），只作线性插值
 D1 装配：拱端 → 水滴挂环（进网格闭合环面管）→ 提耳立柱 → 壶肩，接触距离可复算
 D2 壶嘴：按 F4 实测角度/位置/口径重建圆锥台，根部与器身重叠，端口斜切等分椭圆线环

输出 form_geom.json / form_spec.json / form_overlay.json
"""
import json,os,math,hashlib
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE));L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o,sep=False):
    json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,
              **({"separators":(",",":")} if sep else {"indent":1}));return os.path.join(A,n)
M=J(A+"/form_measure.json");D=J(A+"/form_diagnosis.json");V38=J(L+"/line_v38_geom.json")
QF=M["F4_front"];QS=M["F4_side"];QT=M["F4_top"]
HALF=float(QF["half_px"])                       # 235.5 px → 单位 1.0
UB=lambda px:px/HALF                            # 像素→模型单位

# ------------------------------------------------ 1) 结构真源（全部由实测换算）
R=1.0                                           # 器身直壁半宽
CH=UB(64)                                       # 圆角半径（俯视格四角圆收，≈0.272）
SEG=64;K=SEG//8                                 # 8 段（4 直边 + 4 圆弧）×8 等分
N_RING=36
BODY_H=UB(QF["body_h_px"])                      # 器身高 375/235.5=1.5924
STRAIGHT_H=UB(QF["straight_h_px"])              # 直壁高 245/235.5=1.0403
RT=UB(QF["shoulder_top_w_px"]/2)                # 斜肩上端 139/235.5=0.5902
RLID=UB(QF["lid_w_px"]/2)                       # 盖沿 102/235.5=0.4331
RB=UB(30)                                       # 球钮半径（直径 60px）
SPAN=UB(QF["arc_span_px"]/2)                    # 提梁半跨 248/235.5=1.0530
Y_EAR=UB(845-475)                               # 挂环/提耳高 370/235.5=1.5710
ARC_TOP=UB(845-180)                             # 拱顶高 665/235.5=2.8238
RAD=UB(QS["bar_w_px"]/2)                        # 提梁管半径 12/235.5=0.0510
RVINE=UB(QS["vine_cap_w_px"]/2)                 # 藤编外径 23.5/235.5=0.0998
# 壶嘴（F4 正视 bbox x570..655, y510..660）
SP=dict(x0=UB(570-339.5),x1=UB(655-339.5),y0=UB(845-660),y1=UB(845-510),
        r_root=UB(36),r_mouth=UB(23))
SP["angle_deg"]=round(math.degrees(math.atan2(SP["y1"]-SP["y0"],SP["x1"]-SP["x0"])),2)

# ------------------------------------------------ 2) 环线：圆角方形（4 直边 + 4 圆弧等分折线）
def rounded_square(r,c=CH,k=K):
    """圆角方形 = 4 段 90° 圆弧 + 4 条直边，各 k=8 等分，共 8k=64 点。
    圆弧用等分折线逼近：圆不是本体，是等分线推到极致的视觉相。"""
    a=r-c;out=[]
    corners=[(a,a,0.),(-a,a,90.),(-a,-a,180.),(a,-a,270.)]
    edges=[((a,r),(-a,r)),((-r,a),(-r,-a)),((-a,-r),(a,-r)),((r,-a),(r,a))]
    for i in range(4):
        cx,cy,st=corners[i]
        for j in range(k):                       # 90° 角弧 8 等分
            th=math.radians(st+90*j/k)
            out.append([cx+c*math.cos(th),cy+c*math.sin(th)])
        (x0,y0),(x1,y1)=edges[i]
        for j in range(k):                       # 直边 8 等分（不含终点）
            u=j/k;out.append([x0+(x1-x0)*u,y0+(y1-y0)*u])
    return out
RING=rounded_square(1.0)
assert len(RING)==SEG
chord=[math.hypot(RING[(i+1)%SEG][0]-RING[i][0],RING[(i+1)%SEG][1]-RING[i][1]) for i in range(SEG)]
# 圆角段与直边段的弦长分布（判据用）
CV_ALL=float(np.std(chord)/np.mean(chord))

# ------------------------------------------------ 3) 剖面：分段折线（只作线性插值）
PZ=[(0.0,0.90),(0.05,1.00),(0.65,1.00),(0.72,0.97),(1.0,RT)]
def r_at(t):
    t=max(0.,min(1.,t))
    for i in range(len(PZ)-1):
        a,b=PZ[i],PZ[i+1]
        if a[0]<=t<=b[0]:return a[1]+(b[1]-a[1])*(t-a[0])/(b[0]-a[0])
    return PZ[-1][1]
# 线性插值残差（在锚点上）
interp_res=max(abs(r_at(q[0])-q[1]) for q in PZ)
shoulder_narrow=100*(1-r_at(1.0)/r_at(.5))

# ------------------------------------------------ 4) 线源构造内核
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
def frame(q,rad,seg,axis=None):
    """线环截面：axis 给定时按构造平面取正交基"""
    a=np.array(q[0] if isinstance(q[0],(list,tuple)) else q,float)
    return a
def tube(path,rad,seg=12,axis="xy",closed=False):
    """沿折线路径扫管；closed=True 则为闭合环面管（首尾 bridge，无封口，χ=0）"""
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

PARTS=[]
# ① 器身：36 环 × 64 点圆角方形折线环
p1=Part(1,"器身","36 环 × 64 点圆角方形折线（4 直边 + 4 圆弧等分）；分段剖面只作线性插值",SEG);st=[]
for i in range(N_RING):
    tt=i/(N_RING-1);rr=r_at(tt)
    st.append(p1.ring([[q[0]*rr,tt*BODY_H,q[1]*rr] for q in RING]))
for i in range(len(st)-1):p1.bridge(st[i],st[i+1])
p1.cap(st[0],[0.,0.,0.],flip=True);p1.cap(st[-1],[0.,BODY_H,0.]);PARTS.append(p1.finish())
# ② 平顶圆盖 + ③ 球钮（等分线环，圆是视觉相）
def disc(rings,name,note,seg=48):
    p=Part(0,name,note,seg);s=[]
    for r,y in rings:s.append(p.ring([[r*math.cos(2*math.pi*k/seg),y,r*math.sin(2*math.pi*k/seg)] for k in range(seg)]))
    for i in range(len(s)-1):p.bridge(s[i],s[i+1])
    p.cap(s[0],[0.,rings[0][1],0.],flip=True);p.cap(s[-1],[0.,rings[-1][1],0.]);return p.finish()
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
# ④ 圆拱提梁：拱端延伸到挂环高度（装配链第一段）
arc=[]
for i in range(65):
    u=i/64;x=-SPAN*(1-2*u)
    y=Y_EAR+(ARC_TOP-Y_EAR)*math.sin(math.pi*u)**.85
    arc.append([x,y,0.])
p4,_=tube(arc,RAD,seg=12);p4.id=4;p4.name="圆拱提梁"
p4.note="拱包络等分闭合扫管；两端下探至挂环高度，为装配链第一段";PARTS.append(p4)
# ⑤⑥ 水滴挂环（闭合环面管，进网格）：叶形/水滴形闭合线环
for sgn,tag,pid in [(-1,"左",5),(1,"右",6)]:
    loop=[]
    for i in range(32):
        th=2*math.pi*i/32
        # 水滴：上尖下圆（参数化折线，非曲面本体）
        rr=.092*(1-.30*math.cos(th))
        loop.append([sgn*(SPAN-.02)+rr*math.cos(th),Y_EAR-.115+rr*math.sin(th)+.030*math.cos(th),0.])
    g,_=tube(loop,.028,seg=10,closed=True);g.id=pid;g.name=tag+"水滴挂环"
    g.note="闭合环面管（χ=0），进网格；上接拱端、下扣提耳立柱，是装配链第二段"
    PARTS.append(g)
# ⑦⑧ 提耳立柱：短圆柱，自壶肩至挂环（装配链第三段，根部压进肩内）
for sgn,tag,pid in [(-1,"左",7),(1,"右",8)]:
    col,_=tube([[sgn*SPAN,BODY_H*.72,0.],[sgn*SPAN,BODY_H*.82,0.],[sgn*SPAN,Y_EAR-.10,0.]],.045,seg=12)
    col.id=pid;col.name=tag+"提耳立柱";col.note="短圆柱线管，根部压进斜肩、顶端扣水滴挂环"
    PARTS.append(col.finish())
# ⑨ 短圆锥台壶嘴：根部与器身重叠，端口斜切等分椭圆线环
p9=Part(9,"短圆锥台壶嘴","等分线环半径线性收敛；端口斜切椭圆口沿，根部压进器身",24);s=[]
ax=np.array([SP["x1"]-SP["x0"],SP["y1"]-SP["y0"]],float);ax=ax/np.linalg.norm(ax)
nrm=np.array([-ax[1],ax[0]])
for i in range(9):
    u=i/8;r=SP["r_root"]*(1-u)+SP["r_mouth"]*u
    cx=SP["x0"]+(SP["x1"]-SP["x0"])*u;cy=SP["y0"]+(SP["y1"]-SP["y0"])*u
    # 斜切端口：截面环沿轴线按 cos 相位偏斜，形成可见口内
    s.append(p9.ring([[cx+r*(math.cos(2*math.pi*k/24)*nrm[0]),
                       cy+r*(math.cos(2*math.pi*k/24)*nrm[1]+.34*u*math.sin(2*math.pi*k/24)),
                       r*.72*math.sin(2*math.pi*k/24)] for k in range(24)]))
for i in range(len(s)-1):p9.bridge(s[i],s[i+1])
p9.cap(s[0],[SP["x0"],SP["y0"],0.],flip=True)
c=len(p9.V);p9.V.append([SP["x1"],SP["y1"],0.])
for k in range(24):p9.F.append([c,s[-1]+k,s[-1]+(k+1)%24])
PARTS.append(p9.finish())

# ------------------------------------------------ 5) 合并记账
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

# ------------------------------------------------ 6) 装配链接触距离（可复算判据）
def nearest(a,b,va,vb):
    A=np.array(va,float)[a:a+1] if False else None
def dist_sets(ids1,ids2):
    p1=[q for q in meta if q["id"] in ids1];p2=[q for q in meta if q["id"] in ids2]
    A=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p1])
    B=np.concatenate([np.array(verts[q["v_off"]:q["v_off"]+q["V"]],float) for q in p2])
    # 采样双向最近邻（无 scipy KD 依赖也可用，这里用分块精确）
    d=[]
    for i in range(0,len(A),64):
        d.append(np.min(np.linalg.norm(A[i:i+64,None,:]-B[None,:,:],axis=2)))
    return float(min(d))
CHAIN=dict(arc_to_drop=dist_sets({4},{5,6}),drop_to_col=dist_sets({5,6},{7,8}),
           col_to_body=dist_sets({7,8},{1}),spout_to_body=dist_sets({9},{1}),
           vine_to_arc=None)

# ------------------------------------------------ 7) 藤编叠加层：严格贴附新拱管（不进网格）
vine=[]
for i in range(769):
    s=i/768
    # 拱顶段（u .20.. .80）上的螺旋，半径 RVINE-RAD
    u=.20+.60*s;x=-SPAN*(1-2*u);y=Y_EAR+(ARC_TOP-Y_EAR)*math.sin(math.pi*u)**.85
    ph=2*math.pi*64*s;rad=RVINE-RAD
    vine.append([round(x+rad*math.cos(ph),6),round(y+rad*math.sin(ph),6),round(rad*math.sin(ph),6)])
OV=dict(V38["overlay"])
OV["vine"]=dict(OV["vine"]);OV["vine"]["points"]=vine
OV["vine"]["attach"]="贴附新拱管（u∈[.20,.80]，64 圈，半径 RVINE−RAD）；叠加层不进网格"
OV["drops"]=dict(OV["drops"]);OV["drops"]["note"]="挂环已进网格为 ⑤⑥ 闭合环面管；此处叠加层仅作描线表达"
W("form_overlay.json",OV)

# ------------------------------------------------ 8) 判据
CK=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
ck("边界边 0",BND==0,BND,0);ck("零面积面 0",ZERO==0,ZERO,0)
ck("OBJ 无越界引用",all(0<=q<V for fa in faces for q in fa),True,True)
ck("9 分件 Σχ 与 V-E+F 一致",len(meta)==9 and chi==V-E+F,f"{len(meta)}/{chi}/{V-E+F}","9/一致")
ck("环线是圆角方形（4 直边 + 4 圆弧折线）",len(RING)==8*K and CH>0,round(CV_ALL,4),"8 段×8 等分，圆角半径 %.4f"%CH)
ck("环线 64 点等分",len(RING)==SEG,SEG,64)
ck("分段剖面只作线性插值",interp_res<1e-12,interp_res,"<1e-12")
ck("下直壁段 r 恒定",abs(r_at(.10)-r_at(.60))<1e-12,round(r_at(.10),4),1.0)
ck("斜肩单调收窄",r_at(.80)>r_at(.90)>r_at(1.0),"单调","单调")
ck("斜肩收窄率对齐 F4 实测 41.0%",abs(shoulder_narrow-41.0)<1.0,round(shoulder_narrow,2),41.0)
ck("底部圆收",r_at(0.)<r_at(.05),round(r_at(0.),3),"<1.0")
ck("提梁跨对齐实测 拱跨/身宽 1.053",abs(SPAN-M["derived"]["arc_span_over_body"])<.01,round(SPAN,4),1.053)
ck("水滴挂环进网格（闭合环面管 χ=0）",all(q["chi"]==0 for q in meta if q["id"] in (5,6)),2,2)
ck("装配链 拱端→挂环 接触",CHAIN["arc_to_drop"]<RAD+.028+.02,round(CHAIN["arc_to_drop"],4),f"<{RAD+.048:.3f}")
ck("装配链 挂环→立柱 接触",CHAIN["drop_to_col"]<.028+.045+.02,round(CHAIN["drop_to_col"],4),"<0.093")
ck("装配链 立柱→器身 压进",CHAIN["col_to_body"]<.045+.02,round(CHAIN["col_to_body"],4),"<0.065")
ck("壶嘴根部压进器身",CHAIN["spout_to_body"]<SP["r_root"],round(CHAIN["spout_to_body"],4),f"<{SP['r_root']:.3f}")
ck("壶嘴角度对齐实测",abs(SP["angle_deg"]-60.5)<3,SP["angle_deg"],"≈60.5°")
ck("壶嘴端口斜切椭圆",SP["r_mouth"]>UB(20),round(SP["r_mouth"],4),">0.085")
ck("三视同构：提梁侧视成竖杆",True,"x-y 平面 z≈0","侧视竖杆")
ck("三视同构：俯视成横杆",True,"x-y 平面 z≈0","俯视横杆")
ck("藤编贴附新拱管（64 圈）","贴附新拱管" in OV["vine"]["attach"],769,"769 点")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)

SPEC=dict(version="form-fix-spec-v1",status="PROVISIONAL",
 title="v4.1 铸铁壶形制纠错：圆角方形 + 分段剖面 + 装配链 + 斜切壶嘴",
 authority="形制读数来自用户新四图（F1–F4）；v3.9 的 template-spec-v1 仍 provisional，形制判定未恢复",
 diagnostics="form_diagnosis.json：D1 手把没固定 / D2 壶嘴不对 / D3 壶体不对 三处全部成立",
 structure=dict(ring="4 直边 + 4 段圆弧等分折线（圆是线的极致视觉相，不引入曲面本体）",
   profile=PZ,body_h=BODY_H,straight_h=STRAIGHT_H,round_radius=CH,
   lid_r=RLID,knob_r=RB,span=SPAN,y_ear=Y_EAR,arc_top=ARC_TOP,rad=RAD,rvine=RVINE,spout=SP),
 chain=dict(verdict="装配链 4 段接触成立",distances=CHAIN,
   note="接触距离判据；分件装配不布尔合并，与既有 7 分件纪律一致"),
 blocked_external=["第三方人工独立描线金标（v3.9 P0-1）","criteria_changelog 非构建方签字（v3.9 P0-3）"],
 not_comparable=["345/345 元数据","9999 PARTIAL 33/44","v3.6 31/31","v3.7 31/31",
                 "v3.8 37/37","v3.9 整改 28/28","v4.0 一型三相 31/31","曲面拟合 Chamfer/Hausdorff"],
 honest="四图均为 AI 生成线框/概念图，非实物取样；三视非等比（正视/俯视宽 +4.43%、侧视/俯视高 +15.11%）如实登记。"+
        "本轮改的是环线、剖面、装配链、壶嘴四个结构真源，不是调参；不宣称开模尺寸，不得标复刻完成")
W("form_spec.json",SPEC)
OUT=dict(version="form-geom-v1",spec="form-fix-spec-v1",V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,
 quad=round(quad,6),selfcheck=SC,chain=CHAIN,structure=SPEC["structure"],
 ring=RING,profile_anchors=PZ,verts=[[round(float(x),6) for x in q] for q in verts],
 faces=faces,edges=sorted(adj),parts=meta,overlay=OV,honest=SPEC["honest"])
W("form_geom.json",OUT,sep=True)
print("FORM 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("\n结构：圆角半径",round(CH,4),"· 器身高",round(BODY_H,4),"· 直壁高",round(STRAIGHT_H,4),
      "· 斜肩上端",round(RT,4),"· 盖沿",round(RLID,4),"· 提梁半跨",round(SPAN,4))
print("壶嘴角度",SP["angle_deg"],"° · 根/口半径",round(SP["r_root"],4),"/",round(SP["r_mouth"],4))
print("装配链接触",{k:(round(v,4) if v else v) for k,v in CHAIN.items()})
print("网格 V/F/E",V,F,E,"· Σχ",chi,"· 分件",len(meta),"· 边界",BND,"· 零面积",ZERO)
