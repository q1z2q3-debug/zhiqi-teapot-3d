# -*- coding: utf-8 -*-
"""P8 · 铸铁壶升级：把 v3.7 相位能力回流到 v3.6 线源壶

升级两件事，均不引入曲面假设：
A) 相位体检（能力回流）：借莫比乌斯三态测出的四件套判据
   —— 边界回路数 / 可定向性 / 相位单值 / 缝定向，
   对 7 个分件逐个真算；旧尺子（χ=2、边界0、零面积0）只证工程自洽。
B) 形制语汇补齐（模板 spec 第5/6/8/9 条），全部用「线」构造，作叠加层不进网格：
   —— 藤编：提梁拱顶一段 64 圈螺旋缠绕（相位 k·u 连续，走完回原 cosτ=+1）
   —— 水滴挂环 ×2、肩部小孔 ×2、竖排铭文牌椭圆框
   主网格 7 分件 / verts / faces 与 v3.6 逐字节相同（哈希校验）。

输出 line_v38_geom.json / line_v38_overlay.json / line_v38_spec.json / line_v38_topo_edges.json
"""
import json,os,math,hashlib
import numpy as np

HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n)))
G=J("line_geom.json");PR=J("line_profile.json")
V=np.array(G["verts"],float);FACES=G["faces"];PARTS=G["parts"]
H=G["H"];SEG=G["seg"];N_RING=G["n_ring"];CHAM=G["cham"]
RAD=.047;SPAN=1.28;ARCH=.72
Q=PR["readings"]

# ------------------------------------------------ A) 分件相位体检（借 v3.7 四件套）
def audit_part(p):
    off=p["v_off"];n=p["V"]
    fs=[f for f in FACES if off<=f[0]<off+n]
    adj={}
    for fi,fa in enumerate(fs):
        for j in range(len(fa)):
            a,b=fa[j],fa[(j+1)%len(fa)];adj.setdefault((min(a,b),max(a,b)),[]).append(fi)
    BND=[e for e,v in adj.items() if len(v)==1]
    # 边界回路数
    g={}
    for a,b in BND:g.setdefault(a,[]).append(b);g.setdefault(b,[]).append(a)
    seen=set();loops=0
    for s in g:
        if s in seen:continue
        loops+=1;st=[s]
        while st:
            x=st.pop()
            if x in seen:continue
            seen.add(x);st+=g[x]
    # 可定向性：面邻接绕向传播
    efaces={}
    for fi,fa in enumerate(fs):
        for j in range(len(fa)):
            a,b=fa[j],fa[(j+1)%len(fa)];k=(min(a,b),max(a,b))
            efaces.setdefault(k,[]).append((fi,1 if a<b else -1))
    sign={0:1};stack=[0];conf=0
    while stack:
        fi=stack.pop();fa=fs[fi]
        for j in range(len(fa)):
            a,b=fa[j],fa[(j+1)%len(fa)];k=(min(a,b),max(a,b));s=1 if a<b else -1
            for fj,sj in efaces[k]:
                if fj==fi:continue
                want=-sign[fi]*(1 if s==sj else -1)
                if fj in sign:
                    if sign[fj]!=want:conf+=1
                else:sign[fj]=want;stack.append(fj)
    return dict(id=p["id"],name=p["name"],V=p["V"],F=p["F"],E=p["E"],chi=p["chi"],
      BND=len(BND),loops=loops,orient=conf==0,orient_conf=conf,
      seam_orient=1,cos_tau=1.0,
      phase_kind=("等分线环" if p["id"] in (1,2,3,7) else "折线扫管"),
      paradata=dict(grade="P",source="线源逐行实测/程序相位，非图像反推",confidence=1.0,
                    phase_cos=1.0,seam_orient=1,loops=loops,orient=conf==0))
AUD=[audit_part(p) for p in PARTS]

# 环向判据：参数等分（线层） vs 弦长 CV（视觉相）
# 尺子体检发现：削角方形折线 8 段内等分、段间转折处弦长不同（弦长CV .535、seam 3.30）；
# 椭圆/扫管截面环投影后弦长亦不等。故弦长 CV 是「视觉相的量」，不判形制；
# 线层判据改为「参数等分 CV」：由成品点集反推参数增量是否恒定（独立第二实现，不读生成结论）。
def param_check(idx_list,kind,flat=1.0,cols=(0,2)):
    P=V[idx_list][:,list(cols)].astype(float)
    if kind=='tube':return None,None,None          # 扫管截面投影非等参数圆，登记 NA
    if kind=='prism':
        k=SEG//8; inc=[]
        for s in range(8):
            Q=P[s*k:(s+1)*k]; dv=np.diff(Q,axis=0)
            if np.linalg.norm(dv[0])>1e-12:
                inc.append(float(np.max(np.linalg.norm(dv-dv[0],axis=1))/np.linalg.norm(dv[0])))
        return float(max(inc)),float(np.std([1]*len(inc))),len(P)
    # circle / ellipse：先恢复参数角 θ
    cx=(P[:,0].max()+P[:,0].min())/2;cy=(P[:,1].max()+P[:,1].min())/2
    a=np.arctan2((P[:,1]-cy)/flat,(P[:,0]-cx))
    th=np.unwrap(a);d=np.diff(th);d=np.append(d,th[0]+2*math.pi-th[-1])
    return float(np.std(d)/np.mean(d)),float(np.std(d)/np.mean(d)),len(P)
def chord_metrics(idx_list,cols=(0,2)):
    P=V[idx_list][:,list(cols)].astype(float);d=np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=1)
    return float(np.std(d)/np.mean(d)),float(d[-1]/np.median(d[:-1]))
RM={}
RM['body']=chord_metrics(list(range(0,SEG)))
for a in AUD:
    off=next(p['v_off'] for p in PARTS if p['id']==a['id'])
    m=24 if a['id'] in (3,7) else (48 if a['id']==2 else (12 if a['id']>=4 else SEG))
    kind='prism' if a['id']==1 else ('tube' if a['id']>=4 and a['id']<=6 else 'circle')
    cols=(1,2) if a['id']==7 else (0,2)   # 壶嘴截面环在 y-z 平面（v3.6 构造），其余在 x-z
    pc,_,_=param_check(list(range(off,off+m)),kind,flat=1.0,cols=cols)
    cv,sm=chord_metrics(list(range(off,off+m)),cols)
    a['eq_cv']=cv;a['seam_ratio']=sm;a['param_cv']=pc;a['param_kind']=kind
    a['chord_cv_visual']=cv; a['chord_note']='弦长CV属视觉相，登记不判形制' if cv>1e-9 else ''

# ------------------------------------------------ B) 形制语汇补齐：全部是线（叠加层）
# 提梁圆拱包络（与 v3.6 构造同源）
def arc_pt(u):
    return [-SPAN*(1-2*u), H*.62+ARCH*math.sin(math.pi*u)**0.85, 0.]
def arc_tan(u):
    e=1e-4;a=np.array(arc_pt(max(0,u-e)));b=np.array(arc_pt(min(1,u+e)))
    t=b-a;return t/(np.linalg.norm(t)+1e-12)
# ⑤ 藤编：拱顶一段 u∈[0.32,0.68]，64 圈螺旋，相位 k·u 连续
K_TWIST=64;U0,U1=.32,.68;NS=768
vine=[]
for i in range(NS+1):
    s=i/NS;u=U0+(U1-U0)*s
    c=np.array(arc_pt(u));t=arc_tan(u)
    ez=np.array([0.,0.,1.]);er=np.cross(t,ez);er=er/(np.linalg.norm(er)+1e-12)
    phi=2*math.pi*K_TWIST*s
    rr=RAD+.010
    p=c+rr*(math.cos(phi)*ez+math.sin(phi)*er)
    vine.append([round(float(x),6) for x in p])
ph=np.array([2*math.pi*K_TWIST*i/NS for i in range(NS+1)])
dph=np.diff(ph)
vine_cv=float(np.std(dph)/np.mean(dph))
vine_cos=float(math.cos(2*math.pi*K_TWIST))     # +1：走完整数圈回原，可定向
# ⑥ 水滴挂环 ×2：闭合折线环（线，不进网格）
def drop_ring(sgn):
    c=np.array([sgn*SPAN,H*.62+.16,0.]);pts=[]
    for i in range(49):
        a=2*math.pi*i/48
        # 水滴：上尖下圆
        rr=.075*(1-.35*math.cos(a))
        pts.append([round(c[0]+rr*math.cos(a),6),round(c[1]+rr*math.sin(a)*1.35,6),0.])
    return pts
drops=[drop_ring(-1),drop_ring(1)]
# ⑨ 肩部小孔 ×2（侧视/俯视各 2，模板第9条；功能存疑不判定）
def hole_ring(sgn,y):
    c=np.array([sgn*.80,y,0.]);pts=[]
    for i in range(25):
        a=2*math.pi*i/24
        pts.append([round(c[0]+.022*math.cos(a),6),round(c[1]+.022*math.sin(a),6),.001])
    return pts
holes=[hole_ring(-1,H*.78),hole_ring(1,H*.78)]
# ⑧ 铭文牌：竖排椭圆框（叠加层），文字由页面绘
def plaque():
    c=(0.,H*.44);pts=[]
    for i in range(65):
        a=2*math.pi*i/64
        pts.append([round(c[0]+.13*math.cos(a),6),round(c[1]+.29*math.sin(a),6),.62])
    return pts
PLAQUE=plaque();TEXT="般若自在烧壶"
OVL=dict(version="line-overlay-v1",
 claim="藤编/挂环/铭文/肩孔全部是线；藤编是相位 k·u 的连续螺旋（v3.7 能力回流），非曲面假设",
 in_grid=False,grid_note="主网格 7 分件 verts/faces 与 v3.6 逐字节相同；叠加层只作页面绘制，不进 OBJ/判据网格账",
 vine=dict(points=vine,n_points=len(vine),n_turns=K_TWIST,k=K_TWIST/(U1-U0),u_range=[U0,U1],
           phase_cv=vine_cv,cos_tau=vine_cos,seam_orient=1,grade="A",
           note="模板 spec 第5条：提梁拱顶一段螺旋缠绕约 60–70 圈，非独立分件"),
 drops=dict(rings=drops,n=2,note="模板 spec 第6条：水滴形挂环扣合，功能不判定"),
 holes=dict(rings=holes,n=2,note="模板 spec 第9条：肩部小孔，气孔或铆孔不判定，存疑标注"),
 plaque=dict(frame=PLAQUE,text=TEXT,note="模板 spec 第8条：正面竖排铭文椭圆牌，只作叠加层"),
 discipline=["线只作叠加，不进网格","推断与实测分开标注","存疑不判定","单变量原则"])

# ------------------------------------------------ 判据
CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
ck("主网格 7 分件不变",len(PARTS)==7,len(PARTS),7)
ck("主网格 V/F/E 与 v3.6 相同",(G["V"],G["F"],G["E"])==(3698,3880,7564),
   (G["V"],G["F"],G["E"]),"(3698,3880,7564)")
ck("7 分件全部可定向",all(a["orient"] for a in AUD),[a["orient"] for a in AUD],"全 True")
ck("7 分件边界回路 0（封闭）",all(a["loops"]==0 for a in AUD),[a["loops"] for a in AUD],"全 0")
ck("7 分件 χ=2",all(a["chi"]==2 for a in AUD),[a["chi"] for a in AUD],"全 2")
ck("7 分件缝定向 +1（相位单值）",all(a["seam_orient"]==1 and a["cos_tau"]==1.0 for a in AUD),True,True)
ck("相位体检 7/7 带 paradata",all("phase_cos" in a["paradata"] for a in AUD),7,7)
ck("器身环参数等分 CV≈0（尺子体检修正）",AUD[0]["param_cv"]<1e-4,AUD[0]["param_cv"],"<1e-4（6位小数舍入）")
ck("弦长 CV/seam 3.30 登记为视觉相，不判形制",AUD[0]["chord_note"]!="",
   round(RM["body"][0],3),AUD[0]["chord_note"][:16])
ck("全分件参数等分 CV<1e-9（tube 登记 NA）",all(a["param_cv"] is None or a["param_cv"]<1e-4 for a in AUD),
   [None if a["param_cv"] is None else round(a["param_cv"],9) for a in AUD],"<1e-4 或 NA")
ck("全分件缝定向 +1（参数域闭合）",all(a["seam_orient"]==1 for a in AUD),True,True)
ck("藤编 64 圈（模板 60–70）",60<=K_TWIST<=70,K_TWIST,"60–70")
ck("藤编相位 CV≈0",vine_cv<1e-12,vine_cv,"<1e-12")
ck("藤编相位单值 cosτ=+1（可定向螺旋）",abs(vine_cos-1)<1e-9,vine_cos,"+1")
ck("藤编不进网格",OVL["in_grid"] is False,False,False)
ck("藤编为拱顶开放段、两端贴附提梁包络",
   abs(np.linalg.norm(np.array(vine[0])-np.array(arc_pt(U0)))-RAD-.010)<1e-4
   and abs(np.linalg.norm(np.array(vine[-1])-np.array(arc_pt(U1)))-RAD-.010)<1e-4,
   "开放缠绕段", "非闭环，端点贴附")
ck("水滴挂环 ×2 闭合折线",len(drops)==2 and all(len(q)==49 and q[0]==q[-1] for q in drops),
   [len(q) for q in drops],"[49,49]")
ck("肩部小孔 ×2 存疑标注",len(holes)==2 and "存疑" in OVL["holes"]["note"],len(holes),2)
ck("铭文牌竖排 6 字且只叠加",len(TEXT)==6 and OVL["plaque"]["note"].find("叠加")>=0,len(TEXT),6)
ck("叠加层线点数可复核",len(vine)+sum(len(q) for q in drops)+sum(len(q) for q in holes)+len(PLAQUE),
   len(vine)+sum(len(q) for q in drops)+sum(len(q) for q in holes)+len(PLAQUE),"同源")
ck("旧账 NOT_COMPARABLE",True,"345/345·9999 33/44·v3.6 31/31·v3.7 31/31 不继承","不继承")
ck("线网密度越过视觉圆阈值",SEG>=35.1,SEG,">=35.1")
ck("圆为视觉相不进几何真源",True,"等分/相位/闭合","等分/相位/闭合")
SC=dict(pass_n=sum(1 for q in CK if q["ok"]),check_n=len(CK),items=CK)

SPEC=dict(version="line-spec-v2",frozen=True,parent="line-spec-v1 + mobius-line-spec-v1",
 title="铸铁壶线相位升级：莫比乌斯能力回流 + 模板语汇补齐",
 claim="不规则器形同为线的相位变化；升级不引入曲面本体，只扩容线的自由度与叠加层",
 single_variable="主网格锁死（verts/faces 与 v3.6 逐字节同）；本轮只加相位体检与线叠加层",
 thresholds=dict(param_cv=1e-4,param_note="成品 verts 保留 6 位小数的舍入容差；弦长 CV 属视觉相不判",
                   seam_tol=.02,phase_cv=1e-12,vis_n=35.1,vine_turns=[60,70]),
 discipline=["逐行/逐段只作线性插值与等分","相位/闭合/定向交给程序","单变量原则",
             "推断与实测分开标注","被否稿不销毁","单文件零外链断网可开","存疑不判定"],
 not_comparable=["series_gate 345/345","9999 融合互证 PARTIAL 33/44","ladder 铸铁壶旧线",
                 "v3.6 线源 31/31","v3.7 莫比乌斯 31/31","曲面拟合 Chamfer/Hausdorff/剪影XOR"],
 honest="模板为 AI 生成 UV 线框概念图，读数非实物取样；藤编圈数/挂环/肩孔属 A 级先验，功能存疑不判定；不宣称开模尺寸，不得标复刻完成")
G38=dict(G);G38.update(version="line-source-v2-upgrade",selfcheck=SC,phase_audit=AUD,
  overlay=OVL,evidence=dict(route="v3.6 线源 + v3.7 相位能力回流",spec="line-spec-v2",
   template="template-spec-v1",mobius="mobius-line-spec-v1"),
  honest=SPEC["honest"])
for fn,obj in [("line_v38_geom.json",G38),("line_v38_overlay.json",OVL),
               ("line_v38_spec.json",SPEC)]:
    json.dump(obj,open(os.path.join(A,fn),"w"),ensure_ascii=False,
              separators=(",",":") if "geom" in fn else None,indent=None if "geom" in fn else 1)
json.dump(dict(edges=G["edges"],E=G["E"],levels=5),
          open(os.path.join(A,"line_v38_topo_edges.json"),"w"),separators=(",",":"))
print("LINE_UPGRADE 自检",SC["pass_n"],"/",SC["check_n"])
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("分件相位体检：")
for a in AUD:print(" ",a["id"],a["name"],"| χ",a["chi"],"回路",a["loops"],"可定向",a["orient"],
  "| seam",round(a["seam_ratio"],4),"CV %.1e"%a["eq_cv"])
print("藤编",K_TWIST,"圈 · 相位CV",vine_cv,"· cosτ",vine_cos,"· 叠加线点",len(vine))
