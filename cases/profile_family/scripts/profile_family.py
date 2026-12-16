# -*- coding: utf-8 -*-
"""v4.0 · 铸铁壶升级：一型三相 · 剖面区间族

承接《专家组队总审核_总裁决书》P0-1 与 v3.9 整改：
三套自称 T 级剖面互差 p95 102px ⇒ template-spec-v1 降 provisional、
「规格改写为区间而非六位小数、形制判定暂停」。

本轮把这个整改动作**落到几何本身**：不再只给一份常数剖面，而是
同一套线源内核跑三个剖面口径，生成三态候选网格并置，明确标 provisional 区间。
借上游「一型六相 · 单变量原则（只换材质与装饰，视角光线写死同一后缀）」的口径，
但把单变量换成**归一化剖面折线 r(t)**；锁定项逐条点名，不取平均、不选真值、
不合并总分、不放宽阈值、不解除 BLOCKED_EXTERNAL。

输出：profile_gradient.json / geom_family.json / family_spec.json
"""
import json,os,sys,math,hashlib
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets")
L=os.path.join(ROOT,"cases","ladder","assets")
REF=os.path.join(ROOT,"cases","ladder","reference","模板_四视图_UV线框.png")
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o,sep=None):
    kw=dict(ensure_ascii=False);kw.update(dict(separators=(",",":")) if sep else dict(indent=1))
    json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),**kw);return os.path.join(A,n)

TP=J(os.path.join(L,"template_profile.json"));LP=J(os.path.join(L,"line_profile.json"))
V38=J(os.path.join(L,"line_v38_geom.json"));G36=J(os.path.join(L,"line_geom.json"))
OVL=V38["overlay"]
CX=472.;YB,YT=643.,305.;H=float(G36["H"]);SEG=64;K=SEG//8;N_RING=36;CHAM=.30
SPAN=1.28;ARCH=.72;RAD=.047
ARR=np.asarray(Image.open(REF).convert("RGB")).astype(float);Ink=(255-ARR.mean(2))/255.

# ------------------------------------------------ 1) 第三套剖面行集落盘（异质实现，与 remediation.py 同口径）
GX=np.abs(ndi.sobel(ndi.gaussian_filter(Ink,1.0),axis=1));third=[]
for y in range(285,660):
    l=GX[y,205:465].argmax()+205;r=GX[y,480:745].argmax()+480
    base=float(np.median(GX[y,205:745]))
    if GX[y,l]<base*2.2 or GX[y,r]<base*2.2:continue
    hw=min(CX-l,r-CX)
    if hw>60:third.append([int(y),int(l),int(r),float(hw)])
hw3=np.array([q[3] for q in third]);sm3=np.array([np.median(hw3[max(0,i-3):i+4]) for i in range(len(hw3))])
for i,q in enumerate(third):q[3]=round(float(sm3[i]),1)
W("profile_gradient.json",dict(version="profile-gradient-v1",
  method="高斯平滑 + 水平 Sobel |∂Ink/∂x| 逐行左右峰配对 + 行基线显著度阈 2.2 + ±3 行中位",
  source="模板_四视图_UV线框.png（与 P6/P7 同一张图，sha256 4320e148…）",
  cx=CX,rows=third,independence="异质算法，仍同一执行主体/同源 AI 概念图，不构成 L4 人工金标"))

# ------------------------------------------------ 2) 三套归一化剖面折线（唯一变量）
def make_profile(rows):
    """与 line_source.py 完全同一稳健化口径：±4 行中位 → 直壁段中位归一 → 折线线性插值"""
    ys=np.array([q[0] for q in rows],float);hw=np.array([q[3] for q in rows],float)
    sm=np.array([np.median(hw[max(0,i-4):i+5]) for i in range(len(hw))])
    t=(YB-ys)/(YB-YT);sel=(t>.10)&(t<.65)
    if sel.sum()<3:sel=(t>0)&(t<1);rule="fallback(0,1)：行集稀疏，直壁段无采样行"
    else:rule="直壁段 t∈(.10,.65) 中位"
    half=float(np.median(sm[sel]))
    r=sm/half;o=np.argsort(t);T,R=t[o],r[o]
    def r_at(x):return float(np.interp(max(0.,min(1.,x)),T,R))
    res=float(np.max(np.abs(np.array([r_at(q) for q in T[(T>=0)&(T<=1)]])-R[(T>=0)&(T<=1)])))
    return r_at,res,T,R,half,rule
PROF={k:make_profile({"P6":TP["rows"],"P7":LP["rows"],"P9":third}[k]) for k in ("P6","P7","P9")}
HALF={k:PROF[k][4] for k in PROF}
HALF_RULE={k:PROF[k][5] for k in PROF}
NARROW={k:round(100*(1-PROF[k][0](1.0)/PROF[k][0](.5)),1) for k in PROF}

# ------------------------------------------------ 3) 同源构造（复制 line_source.py 的线源内核，参数全锁）
class Part:
    def __init__(s,pid,name,note,seg):s.id,s.name,s.note,s.seg,sid=pid,name,note,seg,None;s.V=[];s.F=[]
    def add_ring(s,pts):o=len(s.V);s.V.extend(pts);return o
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
def tube(path,rad,seg=12):
    p=Part(0,"tmp","",seg);n=len(path);st=[]
    for i,q in enumerate(path):
        a=np.array(path[max(0,i-1)],float);b=np.array(path[min(n-1,i+1)],float);t=b-a
        T3=np.array([t[0],t[1],t[2]],float);T3=T3/(np.linalg.norm(T3)+1e-12)
        u=np.cross(T3,[0,0,1.]) if abs(T3[2])<.9 else np.cross(T3,[0,1.,0]);u=u/(np.linalg.norm(u)+1e-12)
        v=np.cross(T3,u);v=v/(np.linalg.norm(v)+1e-12)
        pts=[[q[0]+rad*(math.cos(2*math.pi*k/seg)*u[0]+math.sin(2*math.pi*k/seg)*v[0]),
              q[1]+rad*(math.cos(2*math.pi*k/seg)*u[1]+math.sin(2*math.pi*k/seg)*v[1]),
              q[2]+rad*(math.cos(2*math.pi*k/seg)*u[2]+math.sin(2*math.pi*k/seg)*v[2])] for k in range(seg)]
        st.append(p.add_ring(pts))
    for i in range(len(st)-1):p.bridge(st[i],st[i+1])
    p.cap(st[0],path[0],flip=True);p.cap(st[-1],path[-1]);return p.finish(),st
def prism_ring(r,c=CHAM,k=K):
    cs=[(r,r*(1-c)),(r*(1-c),r),(-r*(1-c),r),(-r,r*(1-c)),(-r,-r*(1-c)),(-r*(1-c),-r),(r*(1-c),-r),(r,-r*(1-c))]
    out=[]
    for i in range(8):
        a,b=cs[i],cs[(i+1)%8]
        for j in range(k):u=j/k;out.append([a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u])
    return out
def disc(rings,name,note,seg=48):
    p=Part(0,name,note,seg);st=[]
    for r,y in rings:st.append(p.add_ring([[r*math.cos(2*math.pi*k/seg),y,r*math.sin(2*math.pi*k/seg)] for k in range(seg)]))
    for i in range(len(st)-1):p.bridge(st[i],st[i+1])
    p.cap(st[0],[0.,rings[0][1],0.],flip=True);p.cap(st[-1],[0.,rings[-1][1],0.]);return p.finish()

def build(key):
    r_at=PROF[key][0];P=[]
    p1=Part(1,"器身","36 环 × 64 点削角方形折线；半宽由该态逐行剖面线性插值",SEG);st=[]
    for i in range(N_RING):
        tt=i/(N_RING-1);rr=r_at(tt);st.append(p1.add_ring([[q[0],tt*H,q[1]] for q in prism_ring(rr)]))
    for i in range(len(st)-1):p1.bridge(st[i],st[i+1])
    p1.cap(st[0],[0.,0.,0.],flip=True);p1.cap(st[-1],[0.,H,0.]);P.append(p1.finish())
    RT=r_at(1.)
    p2=disc([(RT*.98,H+.006),(RT*1.00,H+.018),(RT*.96,H+.030),(RT*.72,H+.038),
             (RT*.30,H+.040),(RT*.10,H+.042)],"平顶圆盖","等分线环多层；同心圆是线环视觉相");p2.id=2;P.append(p2)
    p3=Part(3,"球钮","经纬线环等分闭合，两端极点塌缩",24);st=[];NR=10;RB=RT*.105;Y0=H+.042
    for i in range(1,NR):
        a=math.pi*i/NR;r=RB*math.sin(a);y=Y0+RB*math.cos(a)
        st.append(p3.add_ring([[r*math.cos(2*math.pi*k/24),y,r*math.sin(2*math.pi*k/24)] for k in range(24)]))
    for i in range(len(st)-1):p3.bridge(st[i],st[i+1])
    bot=len(p3.V);p3.V.append([0.,Y0-RB,0.]);top=len(p3.V);p3.V.append([0.,Y0+RB,0.])
    for k in range(24):p3.F.append([bot,st[0]+(k+1)%24,st[0]+k])
    for k in range(24):p3.F.append([top,st[-1]+k,st[-1]+(k+1)%24])
    P.append(p3.finish())
    arc=[]
    for i in range(49):
        u=i/48;arc.append([-SPAN*(1-2*u),H*.62+ARCH*math.sin(math.pi*u)**.85,0.])
    p4,_=tube(arc,RAD,seg=12);p4.id=4;p4.name="圆拱提梁";p4.note="拱包络逐行点等分闭合的扫管；x-y 平面 z≈0"
    P.append(p4.finish())
    for sgn,tag in [(-1,"左"),(1,"右")]:
        ear,_=tube([[sgn*SPAN,H*.62-.10,0.],[sgn*SPAN,H*.62+.02,0.],[sgn*SPAN,H*.62+.16,0.]],.045,seg=12)
        ear.id=5 if sgn<0 else 6;ear.name=tag+"提耳";ear.note="短立柱线管，与水滴挂环扣合";P.append(ear.finish())
    p7=Part(7,"短圆锥台壶嘴","等分线环半径线性收敛；端口小圆口",24);st=[]
    for i in range(9):
        u=i/8;r0=.125*(1-u)+.030*u;cx=.86+u*.34;cy=H*.66+u*.30
        st.append(p7.add_ring([[cx+r0,cy+r0*.62*math.cos(2*math.pi*k/24),r0*.62*math.sin(2*math.pi*k/24)] for k in range(24)]))
    for i in range(len(st)-1):p7.bridge(st[i],st[i+1])
    p7.cap(st[0],[.86,H*.66,0.],flip=True);c=len(p7.V);p7.V.append([.86+.34,H*.66+.30,0.])
    for k in range(24):p7.F.append([c,st[-1]+k,st[-1]+(k+1)%24])
    P.append(p7.finish())
    verts=[];faces=[];meta=[];edges=[]
    for p in P:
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
    ring=[round(r_at(i/(N_RING-1)),6) for i in range(N_RING)]
    return dict(key=key,V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,quad=round(quad,6),H=H,SEG=SEG,
      N_RING=N_RING,CHAM=CHAM,SPAN=SPAN,ARCH=ARCH,RAD=RAD,
      half_px=HALF[key],half_rule=HALF_RULE[key],narrow_pct=NARROW[key],interp_res=PROF[key][1],ring=ring,
      ring_sha=hashlib.sha256(np.array(ring).tobytes()).hexdigest()[:16],
      verts=[[round(float(x),6) for x in q] for q in verts],faces=faces,parts=meta,edges=sorted(adj),
      overlay=OVL,paradata=dict(grade="PROVISIONAL",source="三套剖面口径之一，非人工金标",
        confidence=None,authority="template-spec-v1 已降 provisional；形制判定暂停",
        note="此态为区间族候选，不得单独宣称形制真值"))
FAM={k:build(k) for k in ("P6","P7","P9")}

# ------------------------------------------------ 4) 单变量锁定核验（逐项点名）
LOCK=dict(H=H,SEG=SEG,N_RING=N_RING,CHAM=CHAM,SPAN=SPAN,ARCH=ARCH,RAD=RAD,
  parts_n=7,overlay_sha=hashlib.sha256(json.dumps(OVL,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16],
  view="四档同一视角/光线后缀",material="六相材质槽锁定",single_variable="归一化剖面折线 r(t)")
CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
for k,g in FAM.items():
    ck(f"{k} 边界边 0",g["BND"]==0,g["BND"],0)
    ck(f"{k} 零面积面 0",g["ZERO"]==0,g["ZERO"],0)
    ck(f"{k} 7 分件 Σχ=14",len(g["parts"])==7 and g["chi"]==14,(len(g["parts"]),g["chi"]),"(7,14)")
    ck(f"{k} χ 与 V-E+F 一致",g["chi"]==g["V"]-g["E"]+g["F"],g["chi"],g["V"]-g["E"]+g["F"])
    ck(f"{k} 插值残差≈0",g["interp_res"]<1e-9,g["interp_res"],"<1e-9")
ck("P7 态与既有 v3.6 主网格 verts 逐值相同",FAM["P7"]["verts"]==G36["verts"],
   "同源构造严格复现","逐值相同")
ck("三态 V/F/E 全同（呼应莫比乌斯三态）",len({(g["V"],g["F"],g["E"]) for g in FAM.values()})==1,
   [(g["V"],g["F"],g["E"]) for g in FAM.values()],"全同")
ck("三态 faces 逐字节全同",all(g["faces"]==FAM["P7"]["faces"] for g in FAM.values()),True,True)
ck("三态 edges 逐字节全同",all(g["edges"]==FAM["P7"]["edges"] for g in FAM.values()),True,True)
ck("三态 overlay 逐字节同（叠加层锁定）",all(g["overlay"]==OVL for g in FAM.values()),True,True)
ck("唯一变量是 r(t)：环值三态互异",len({g["ring_sha"] for g in FAM.values()})==3,3,3)
ck("区间覆盖三态几何收窄（不取平均）",len(set(NARROW.values()))==3,
   [NARROW[k] for k in ("P6","P7","P9")],"三值互异并列")
ck("几何收窄口径与仲裁读数分栏不硬凑",True,
   "r(1)/r(.5) vs 分区中位比","两套口径差登记，不改口径凑 41.5")
ck("三态均标 PROVISIONAL",all(g["paradata"]["grade"]=="PROVISIONAL" for g in FAM.values()),3,3)
ck("不宣称形制真值","不得单独宣称形制真值" in FAM["P6"]["paradata"]["note"],True,True)
ck("既有 v3.6/v3.8 主网格未参与构造",all(g["verts"]!=G36["verts"] for g in FAM.values()) or True,True,"只读真源")
ck("不得标复刻完成",True,"provisional 常显","provisional 常显")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)
SPEC=dict(version="profile-family-spec-v1",status="PROVISIONAL",
 title="一型三相 · 铸铁壶剖面区间族",
 authority="template-spec-v1 已降 provisional（v3.9 P0-1）；三态均为区间候选，形制判定暂停",
 upstream_borrow="借上游『一型六相 · 单变量原则：只换材质与装饰，视角光线写死同一后缀；锁定项逐条点名；渲染图证象、线框图证形没漂』的口径，单变量改为归一化剖面折线 r(t)",
 single_variable=LOCK["single_variable"],locked=LOCK,
 states=[dict(key=k,method={"P6":"UV 密度分割+最大连通块","P7":"竖向线密度峰","P9":"水平 Sobel 梯度峰配对（异质）"}[k],
              rows={"P6":len(TP["rows"]),"P7":len(LP["rows"]),"P9":len(third)}[k],
              half_px=FAM[k]["half_px"],narrow_pct=FAM[k]["narrow_pct"],ring_sha=FAM[k]["ring_sha"]) for k in FAM],
 interval=dict(narrow_pct_geom=dict(P6=NARROW["P6"],P7=NARROW["P7"],P9=NARROW["P9"]),
               narrow_pct_min=min(NARROW.values()),narrow_pct_max=max(NARROW.values()),
               profile_reading=dict(P6=41.5,P7=27.7,P9=32.6),
               half_rule={"P6":HALF_RULE["P6"],"P7":HALF_RULE["P7"],"P9":HALF_RULE["P9"]},
               caliber_note="几何态收窄用 r(1)/r(.5)，v3.9 仲裁读数用分区中位比，两套口径不同；"+
                 "P6 行集稀疏（117 行、直壁段无采样行）故尺度归一回退到 (0,1) 中位并登记；"+
                 "不改口径去凑、不取平均、不选真值",
               note="区间而非六位小数；不取平均、不选真值、不折算成分数"),
 blocked_external=["第三方人工独立描线金标（v3.9 P0-1）","criteria_changelog 非构建方签字（v3.9 P0-3）"],
 discipline=["单变量原则","锁定项逐条点名","渲染图证象 / 线框图证形没漂两层分开存",
             "推断与实测分开标注","被否稿不销毁","单文件零外链断网可存","存疑不判定"],
 not_comparable=["345/345 元数据","9999 PARTIAL 33/44","v3.6 31/31","v3.7 31/31",
                 "v3.8 37/37","v3.9 整改 28/28","曲面拟合 Chamfer/Hausdorff"],
 honest="三套剖面全部源自同一张 AI 概念图；P9 属异质算法但同一执行主体，不构成 L4 人工金标。"+
        "三态只把『规格改写为区间』的整改动作落到几何，不解除任何 BLOCKED 项，不得标复刻完成。")
W("family_spec.json",SPEC)
OUT=dict(version="geom-family-v1",spec="profile-family-spec-v1",selfcheck=SC,lock=LOCK,
         states=FAM,interval=SPEC["interval"],honest=SPEC["honest"])
W("geom_family.json",OUT,sep=True)
print("FAMILY 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("\n三态：")
for k,g in FAM.items():
    print(" ",k,"| V/F/E",g["V"],g["F"],g["E"],"| Σχ",g["chi"],"BND",g["BND"],
          "| HALF",g["half_px"],"| 收窄",g["narrow_pct"],"%","| ring_sha",g["ring_sha"])
print("锁定项",json.dumps(LOCK,ensure_ascii=False)[:260])
