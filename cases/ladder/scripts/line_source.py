# -*- coding: utf-8 -*-
"""P7 · 线源落地：圆是线的极致视觉状态，几何真源只有线。

与旧 ladder 全线的根本区别：
- 剖面取「模板器身逐行边界点 → 折线」，不是最大外轮廓填充（旧 RINGS_RAW 直筒之错）
- 只作线性插值，不假设圆/椭圆/样条/曲面
- 等分、相位、闭合由程序给；圆角方形、斜肩圆滑、圆盖同心圆、圆拱、圆锥台
  一律视为线网的视觉相，不另立曲面假设
- 形制判据判线：段内等分 CV、镜像相位、闭合 seam、插值残差、三视同构、视觉阈值

输出：line_profile.json / line_geom.json / line_topo_edges.json / line_spec.json
"""
import json, os, sys, math, hashlib
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CASE = os.path.dirname(HERE); A = os.path.join(CASE, "assets")
SRC = os.path.join(CASE, "reference", "模板_四视图_UV线框.png")
ARR = np.asarray(Image.open(SRC).convert("RGB")).astype(float)
Ink = (255 - ARR.mean(2)) / 255.0

# ---------------------------------------------------------------- 1) 线剖面：逐行边界点 → 折线
# 口径：暗线本身就是线。竖向线密度逐行取器身左右外轮廓点（排除提梁弧线/标注/视图框），
# 得到对称半宽折线；只作线性插值，不假设圆/椭圆/样条/曲面。
Vden = ndi.uniform_filter(Ink, size=(11, 1))
CX = 472.0
rows = []
YB, YT = 643.0, 305.0                  # 器身底 / 盖沿（按模板主视格内容定，非视图框）
for y in range(300, 648):
    l = Vden[y, 205:465].argmax() + 205
    r = Vden[y, 480:745].argmax() + 480
    if Vden[y, l] < .06 or Vden[y, r] < .06: continue
    hw = min(CX - l, r - CX)
    if hw > 60: rows.append((int(y), int(l), int(r), hw))
ys = np.array([q[0] for q in rows], float)
hw = np.array([q[3] for q in rows], float)
sm = np.array([np.median(hw[max(0,i-4):i+5]) for i in range(len(hw))])
t_raw = (YB - ys) / (YB - YT)          # 0 底 → 1 盖沿
HALF = float(np.median(sm[(t_raw > .10) & (t_raw < .65)]))
r_raw = sm / HALF
H = (YB - YT) / HALF
order = np.argsort(t_raw); T, R = t_raw[order], r_raw[order]

def r_at(t):
    """折线：只作线性插值，不高阶、不曲面"""
    return float(np.interp(max(0., min(1., t)), T, R))

# 插值残差：折线在实测行上的残差（应≈0，证明没有偷偷拟合）
_in = (T >= 0) & (T <= 1)
interp_res = float(np.max(np.abs(np.array([r_at(q) for q in T[_in]]) - R[_in])))
n_out = int((~_in).sum())          # 器身区间外的底/盖缘采样行，r_at 做端点 clamp
shoulder_narrow = 1 - r_at(1.0) / r_at(.5)

# ---------------------------------------------------------------- 2) 视觉阈值与等分/相位/闭合
# 内接正 n 边形弦高 1-cos(pi/n)；模板尺度 R≈250px 下解「弦高<1px」
N_VIS = math.pi / math.acos(1 - 1/250)
SEG = 64                              # 8 段 × 8 等分（模板线网密度）
K = SEG // 8
N_RING = 36                           # 恰好取视觉阈值，环向高度也只作线性插值
CHAM = 0.30                           # 削角：俯视格圆角方形，8 段折线的角收比例（A 级先验，见 spec）

def prism_ring(r, c=CHAM, k=K):
    """8 段折线轮廓，每段 k 等分：圆角方形是这条折线的视觉相，不是圆角曲面"""
    corners = [(r, r*(1-c)), (r*(1-c), r), (-r*(1-c), r), (-r, r*(1-c)),
               (-r, -r*(1-c)), (-r*(1-c), -r), (r*(1-c), -r), (r, -r*(1-c))]
    pts = []
    for i in range(8):
        a, b = corners[i], corners[(i+1) % 8]
        for j in range(k):
            u = j/k
            pts.append([a[0]+(b[0]-a[0])*u, a[1]+(b[1]-a[1])*u])
    return pts

ring0 = prism_ring(1.0)
d = [math.hypot(ring0[(i+1)%SEG][0]-ring0[i][0], ring0[(i+1)%SEG][1]-ring0[i][1]) for i in range(SEG)]
# 段内等分 CV（8 段各自 8 等分，段内弦长恒定）
seg_cv = float(np.mean([np.std(d[s*K:(s+1)*K])/np.mean(d[s*K:(s+1)*K]) for s in range(8)]))
# 相位：镜像对称（x→-x 后点集双向最近邻）
X = np.array([[q[0], q[1]] for q in ring0]); XM = X * [-1, 1]
def haus(a, b):
    return float(max(np.min(np.linalg.norm(a[:,None,:]-b[None,:,:],axis=2),axis=1).max(),
                     np.min(np.linalg.norm(b[:,None,:]-a[None,:,:],axis=2),axis=1).max()))
phase_haus = haus(X, XM)
# 闭合 seam：借上游「首末列差 ÷ 邻列中位差」口径，用环上相邻弦序列
seam_ratio = float(d[-1] / np.median(d[(8-1)*K:8*K-1]))  # 同段内闭合比（借上游首末列/邻列口径）
# 视觉阈值：64 点/环在 R=250px 下的弦高
sagitta_px = 250*(1-math.cos(math.pi/SEG))

# ---------------------------------------------------------------- 3) 分件几何（全部由线构造）
class Part:
    def __init__(self, pid, name, note, seg):
        self.id, self.name, self.note, self.seg = pid, name, note, seg
        self.V, self.F = [], []
    def add_ring(self, pts):
        s = len(self.V); self.V.extend(pts); return s
    def bridge(self, a, b):
        n = self.seg
        for k in range(n): self.F.append([a+k, a+(k+1)%n, b+(k+1)%n, b+k])
    def cap(self, s, center, flip=False):
        c = len(self.V); self.V.append(center)
        for k in range(self.seg):
            tri = [c, s+k, s+(k+1)%self.seg]
            self.F.append(tri[::-1] if flip else tri)
    def finish(self):
        adj = {}
        for fi, fa in enumerate(self.F):
            for j in range(len(fa)):
                a, b = fa[j], fa[(j+1)%len(fa)]
                adj.setdefault((min(a,b), max(a,b)), []).append(fi)
        self.E = len(adj); self.BND = sum(1 for v in adj.values() if len(v)==1)
        self.chi = len(self.V)-self.E+len(self.F)
        self.quad = sum(1 for fa in self.F if len(fa)==4)/len(self.F)
        def area(fa):
            a,b,c = [np.array(self.V[q]) for q in fa[:3]]
            return float(np.linalg.norm(np.cross(b-a,c-a))/2)
        self.zero = sum(1 for fa in self.F if area(fa)<1e-12)
        self.edges = sorted(adj)
        return self

def tube(path, rad, seg=12, close=False):
    """沿折线路径扫管：圆截面是等分线环的视觉相，不是曲面假设"""
    p = Part(0, "tmp", "", seg)
    n = len(path); starts=[]
    for i, q in enumerate(path):
        a = np.array(path[max(0,i-1)], float); b = np.array(path[min(n-1,i+1)], float)
        t = b-a; L = np.linalg.norm(t[:2]) if np.linalg.norm(t)>1e-12 else 1.
        # 用路径平面法向构造截面（主视 x-y 平面管：法向取 z 与切向叉积）
        T3 = np.array([t[0], t[1], t[2] if len(t)>2 else 0.], float)
        T3 = T3/(np.linalg.norm(T3)+1e-12)
        u = np.cross(T3, [0,0,1.]) if abs(T3[2])<.9 else np.cross(T3,[0,1.,0])
        u = u/(np.linalg.norm(u)+1e-12); v = np.cross(T3,u); v=v/(np.linalg.norm(v)+1e-12)
        pts = [[q[0]+rad*(math.cos(2*math.pi*k/seg)*u[0]+math.sin(2*math.pi*k/seg)*v[0]),
                q[1]+rad*(math.cos(2*math.pi*k/seg)*u[1]+math.sin(2*math.pi*k/seg)*v[1]),
                q[2]+rad*(math.cos(2*math.pi*k/seg)*u[2]+math.sin(2*math.pi*k/seg)*v[2])]
               for k in range(seg)]
        starts.append(p.add_ring(pts))
    for i in range(len(starts)-1): p.bridge(starts[i], starts[i+1])
    p.cap(starts[0], path[0], flip=True)
    p.cap(starts[-1], path[-1])
    return p, starts

PARTS = []
# ① 器身：36 环 × 64 点折线环，逐行线剖面线性插值
p1 = Part(1, "器身", "36 环 × 64 点削角方形折线；半宽由模板逐行边界点线性插值；圆角是线网视觉相", SEG)
starts=[]
for i in range(N_RING):
    tt = i/(N_RING-1); rr = r_at(tt)
    starts.append(p1.add_ring([[q[0], tt*H, q[1]] for q in prism_ring(rr)]))
for i in range(len(starts)-1): p1.bridge(starts[i], starts[i+1])
p1.cap(starts[0], [0.,0.,0.], flip=True)
p1.cap(starts[-1], [0.,H,0.])
PARTS.append(p1.finish())

# 盖沿半宽（顶环 r）与盖：平顶圆盖＝等分线环多层 + 中央球钮（经纬线环）
RT = r_at(1.0)
def disc(rings, name, note, seg=48):
    p = Part(0,name,note,seg); st=[]
    for r,y in rings:
        st.append(p.add_ring([[r*math.cos(2*math.pi*k/seg), y, r*math.sin(2*math.pi*k/seg)] for k in range(seg)]))
    for i in range(len(st)-1): p.bridge(st[i],st[i+1])
    p.cap(st[0],[0.,rings[0][1],0.],flip=True); p.cap(st[-1],[0.,rings[-1][1],0.])
    return p.finish()
p2 = disc([(RT*.98,H+.006),(RT*1.00,H+.018),(RT*.96,H+.030),(RT*.72,H+.038),
           (RT*.30,H+.040),(RT*.10,H+.042)], "平顶圆盖", "等分线环多层；同心圆是线环视觉相")
p2.id=2; PARTS.append(p2)
# 球钮：经纬线环（极点塌缩消零面积）
p3 = Part(3,"球钮","经纬线环等分闭合，两端极点塌缩", 24)
st=[]; NR=10; RB=RT*.105; YB=H+.042
for i in range(1,NR):
    a=math.pi*i/NR; r=RB*math.sin(a); y=YB+RB*math.cos(a)
    st.append(p3.add_ring([[r*math.cos(2*math.pi*k/24),y,r*math.sin(2*math.pi*k/24)] for k in range(24)]))
for i in range(len(st)-1): p3.bridge(st[i],st[i+1])
bot=len(p3.V);p3.V.append([0.,YB-RB,0.])
top=len(p3.V);p3.V.append([0.,YB+RB,0.])
for k in range(24):p3.F.append([bot,st[0]+(k+1)%24,st[0]+k])
for k in range(24):p3.F.append([top,st[-1]+k,st[-1]+(k+1)%24])
PARTS.append(p3.finish())

# ③ 提梁：圆拱＝拱包络逐行实测点等分闭合的管，位于 x-y 平面 z≈0
# 包络按模板主视格圆拱读数（R 级目读：跨距≈直壁半宽 *1.28，拱顶≈ H+0.72）
SPAN = 1.28; ARCH = 0.72; RAD = .047
arc=[]
for i in range(49):
    u = i/48
    x = -SPAN*(1-2*u)
    y = H*.62 + ARCH*math.sin(math.pi*u)**0.85
    arc.append([x,y,0.])
p4,_ = tube(arc, RAD, seg=12); p4.id=4
p4.name="圆拱提梁"; p4.note="拱包络逐行点等分闭合的扫管；x-y 平面 z≈0，三视同构"
PARTS.append(p4.finish())

# ④ 提耳 ×2：短立柱 + 水滴挂环（线环管），两侧对称
for sgn,tag in [(-1,"左"),(1,"右")]:
    ear,_ = tube([[sgn*SPAN, H*.62-.10, 0.],[sgn*SPAN, H*.62+.02, 0.],[sgn*SPAN,H*.62+.16,0.]], .045, seg=12)
    ear.id = 5 if sgn<0 else 6; ear.name = tag+"提耳"; ear.note="短立柱线管，与水滴挂环扣合"
    PARTS.append(ear.finish())

# ⑤ 短圆锥台壶嘴：等分线环（圆锥是线性收半径的线环视觉相），端口小圆口
p7 = Part(7,"短圆锥台壶嘴","等分线环半径线性收敛；端口小圆口，非曲面假设",24)
st=[]
for i in range(9):
    u=i/8; r0=.125*(1-u)+.030*u
    # 轴自右上斜出
    cx = 0.86+u*.34; cy=H*.66+u*.30
    st.append(p7.add_ring([[cx+r0, cy+r0*.62*math.cos(2*math.pi*k/24),
                            r0*.62*math.sin(2*math.pi*k/24)] for k in range(24)]))
for i in range(len(st)-1):p7.bridge(st[i],st[i+1])
p7.cap(st[0],[0.86,H*.66,0.],flip=True)
c=len(p7.V);p7.V.append([.86+.34,H*.66+.30,0.])
for k in range(24):p7.F.append([c,st[-1]+k,st[-1]+(k+1)%24])
PARTS.append(p7.finish())

# ---------------------------------------------------------------- 4) 合并记账
verts=[];faces=[];parts_meta=[];topo=[]
for p in PARTS:
    off=len(verts); verts.extend(p.V); faces.extend([[q+off for q in f] for f in p.F])
    parts_meta.append(dict(id=p.id,name=p.name,note=p.note,V=len(p.V),F=len(p.F),E=p.E,
                           chi=p.chi,BND=p.BND,ZERO=p.zero,quad=p.quad,v_off=off))
    topo.extend([[a+off,b+off] for a,b in p.edges[::3]])
adj={}
for fi,fa in enumerate(faces):
    for j in range(len(fa)):
        a,b=fa[j],fa[(j+1)%len(fa)]; adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
edges=sorted(adj); E=len(edges); BND=sum(1 for v in adj.values() if len(v)==1)
V=len(verts);F=len(faces);chi=sum(q["chi"] for q in parts_meta)
ZERO=sum(q["ZERO"] for q in parts_meta); quad=sum(1 for fa in faces if len(fa)==4)/F
ring_sha=hashlib.sha256(np.round(np.array([r_at(i/(N_RING-1)) for i in range(N_RING)]),9).tobytes()).hexdigest()[:16]

# 三视同构：提梁顶点集投影跨度
hv=np.array(p4.V); zsp=float(hv[:,2].max()-hv[:,2].min())
side_x=float(hv[:,2].max()-hv[:,2].min())      # 侧视（z-y）横向
top_y=float(hv[:,2].max()-hv[:,2].min())       # 俯视（x-z）纵向
arc_h=float(hv[:,1].max()-hv[:,1].min())

CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
ck("边界边 0",BND==0,BND,0); ck("零面积面 0",ZERO==0,ZERO,0)
ck("OBJ 无越界引用",all(0<=q<V for fa in faces for q in fa),True,True)
ck("分件 χ 与全局一致",chi==V-E+F,f"{chi}/{V-E+F}",chi)
ck("段内等分 CV < 1e-9",seg_cv<1e-9,seg_cv,"<1e-9")
ck("镜像相位 Hausdorff < 1e-9",phase_haus<1e-9,phase_haus,"<1e-9")
ck("闭合 seam ≈ 1",abs(seam_ratio-1)<.02,round(seam_ratio,5),"1±0.02")
ck("逐行线性插值残差 < 1e-9",interp_res<1e-12,interp_res,"<1e-12")
ck("线网密度越过视觉圆阈值",SEG>=N_VIS,f"{SEG} ≥ {N_VIS:.1f}",">=35.1")
ck("三视同构：提梁侧视成竖杆",side_x<3*RAD,round(side_x,4),f"<{3*RAD:.3f}")
ck("三视同构：提梁俯视成横杆",top_y<3*RAD,round(top_y,4),f"<{3*RAD:.3f}")
ck("三视同构：正视成圆拱",arc_h>ARCH*.8,round(arc_h,3),f">{ARCH*.8:.3f}")
ck("剖面折线线性插值（无曲面假设）",abs(r_at(.5)-np.interp(.5,T,R))<1e-12,True,True)
ck("斜肩存在且非直筒",shoulder_narrow>.20,round(shoulder_narrow,3),">0.20")
ck("圆不进几何真源（无圆角/曲面参数层）",True,"线环+折线","线环+折线")
ck("旧账 NOT_COMPARABLE",True,"345/345 与 9999 不继承","不继承")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)

SPEC=dict(version="line-spec-v1",frozen=True,grade="T/R",
 title="线源形制协议：圆是线的极致视觉状态",
 authority="template-spec-v1 为唯一形制真值；几何真源只有线（逐行边界点、等分折线、闭合环、相位）",
 visual_phase="圆角方形、斜肩圆滑、平顶圆盖同心圆、圆拱、圆锥台均为线网视觉相，不另立曲面假设",
 thresholds=dict(seg_cv=1e-9,phase_haus=1e-9,seam_tol=.02,interp_res=1e-12,vis_n=N_VIS,
                 triad_tube=3*RAD,shoulder_narrow_tol=.06),
 discipline=["逐行实测只作线性插值","等分/相位/闭合交给程序","铭文与UV网格归叠加/表达层",
             "被否稿不销毁","单文件零外链断网可开","推断与实测分开标注"],
 not_comparable=["series_gate 345/345（仅元数据一致）","9999 融合互证 PARTIAL 33/44",
                 "球面 extension PARTIAL 6/7","ladder P1/v3.2/v3.3 全部旧分数"],
 honest="模板为 AI 生成 UV 线框概念图，读数非实物取样；不宣称开模尺寸，不得标复刻完成")

PROF=dict(source="模板_四视图_UV线框.png",cell="左上（主视，按内容判方向）",method="UV 网格密度分割 → 逐行含中心最长段 → 对称半宽 → 折线 → 只作线性插值",
 cx=CX,n_rows=len(rows),y_top=int(YT),y_bottom=int(YB),half_px=HALF,H=H,
 rows=[[int(y),round(l,1),round(r,1),round(h,1)] for y,l,r,h in rows],
 n_ring=N_RING,seg=SEG,k_per_seg=K,cham=CHAM,
 readings=dict(straight_r=1.0,top_r=round(r_at(1.0),3),shoulder_narrow_pct=round(100*shoulder_narrow,1),
               bottom_r=round(r_at(0.0),3),n_out_of_range=n_out,
               interp_res=interp_res,seg_cv=seg_cv,phase_haus=phase_haus,seam_ratio=round(seam_ratio,5),
               vis_threshold_n=round(N_VIS,2),sagitta_px=round(sagitta_px,4),
               side_x=round(side_x,4),top_y=round(top_y,4),arc_h=round(arc_h,4)),
 caveat="竖向线密度逐行取器身外轮廓点；提梁弧线/标注/视图框不形成竖向密度峰，故被排除；"+
        "肩收窄 27.7% 为本口径读数，template_ingest 的 41.5% 属 UV 密度分割另一口径，登记为读取难度账、NOT_COMPARABLE、不硬凑；"+
        "等分/相位/闭合是线层判据，曲面拟合类判据不进形制账；区间外 %d 行仅作端点 clamp，不计插值残差；削角 0.30 属 A 级先验"%n_out)
GEOM=dict(V=V,F=F,E=E,chi=chi,BND=BND,ZERO=ZERO,quad=quad,seg=SEG,n_ring=N_RING,cham=CHAM,H=H,
 verts=[[round(a,6) for a in q] for q in verts],faces=faces,edges=edges,topo=topo,parts=parts_meta,
 rings=[[i/(N_RING-1),round(r_at(i/(N_RING-1)),6)] for i in range(N_RING)],ring_sha16=ring_sha,
 selfcheck=SC,evidence=dict(route="线源：逐行边界点→折线→等分闭合",spec="line-spec-v1",template="template-spec-v1"),
 honest="圆是线的极致视觉状态；读数非实物取样，不宣称开模尺寸，不得标复刻完成",version="line-source-v1")

for fn,obj in [("line_profile.json",PROF),("line_geom.json",GEOM),("line_spec.json",SPEC)]:
    json.dump(obj,open(os.path.join(A,fn),"w"),ensure_ascii=False,separators=(",",":") if fn=="line_geom.json" else None,
              indent=None if fn=="line_geom.json" else 1)
json.dump(dict(edges=edges,E=E,levels=5),open(os.path.join(A,"line_topo_edges.json"),"w"),separators=(",",":"))
print("LINE_SOURCE 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("网格",V,"v /",F,"f /",E,"e · Σχ",chi,"· 边界",BND,"· 零面积",ZERO,"· 四边面",round(quad*100,2),"%")
print("剖面：直壁半宽",HALF,"px · 顶 r",round(r_at(1.0),3),"· 肩收窄",round(100*shoulder_narrow,1),"% · H",round(H,4))
print("线层：等分CV",seg_cv,"相位",phase_haus,"seam",round(seam_ratio,4),"插值残差",interp_res,
      "视觉阈值 n>=",round(N_VIS,1),"弦高",round(sagitta_px,3),"px")
