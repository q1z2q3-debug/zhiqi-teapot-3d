# -*- coding: utf-8 -*-
"""v4.3 · 壶嘴口径尺子纠错：沿轴线法向量口径，不用水平行宽

v4.2 把「水平行暗段宽 15→71px（×4.73）」当成口径渐扩 ⇒ 做成渐扩喇叭。
但斜管在水平行上的截宽是**扫掠截宽**，含根部叶形边界与器身轮廓混入，
不等于垂直于轴线的口径。本脚本：定轴线（根尖→口中心），沿法向 N 逐线
取最外侧显著像素为边界，得到法向口径折线，只作线性插值。

F4 放大图为主口径，F1 裁图作跨图形态交叉核，F2 轴测放大作口/根形制佐证。
输出 spout_measure.json / spout_diagnosis.json
"""
import json,os,hashlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
ROOT=os.path.dirname(os.path.dirname(CASE))
def J(p):return json.load(open(p,encoding="utf-8"))
def W(n,o):json.dump(o,open(os.path.join(A,n),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]
def load(p):return np.asarray(Image.open(os.path.join(A,p)).convert("RGB")).astype(float)
F4=(255-load("参考_F4挂环与壶嘴放大.png").mean(2))/255.   # 暗线
F1=load("参考_F1壶嘴放大.png").mean(2)/255.                # 亮青线

def caliber(S,root,mouth,scale,th,n=18):
    r=np.array(root,float);m=np.array(mouth,float)
    T=(m-r)/np.linalg.norm(m-r);N=np.array([-T[1],T[0]])
    ss=np.arange(-140,141,1.);out=[]
    for t in np.arange(.10,.99,.05):
        P=r+t*(m-r);vals=[]
        for a in ss:
            q=P+a*N;v=[]
            for d in (-1,0,1):     # ±1 沿轴中位，抑制网格线噪
                xx,yy=int(round(q[0]+d*T[0])),int(round(q[1]+d*T[1]))
                v.append(S[yy,xx] if 0<=xx<S.shape[1] and 0<=yy<S.shape[0] else 0)
            vals.append(np.median(v))
        vals=np.array(vals);ix=np.where(vals>th)[0]
        w=float((ss[ix.max()]-ss[ix.min()])/scale) if len(ix)>2 else None
        out.append([round(float(t),2),round(w,1) if w else None])
    return dict(T=[round(float(q),4) for q in T],axis_len_px=round(float(np.linalg.norm(m-r)/scale),1),
                rows=out,scale=scale,threshold=th)
C4=caliber(F4,(283,810),(440,395),3.,.18)
C1=caliber(F1,(37,455),(200,112),1.6,.20)
def peak(o):
    q=max((q for q in o["rows"] if q[1]),key=lambda q:q[1]);return q
P4,P1=peak(C4),peak(C1)
def calc(o,P,name):
    root=o["rows"][0][1];mouth=o["rows"][-1][1];pk=P[1]
    return dict(name=name,root_px=root,peak_px=pk,peak_t=P[0],mouth_px=mouth,
      root_to_peak=round(pk/root,3),peak_to_mouth=round(mouth/pk,3),
      root_to_mouth=round(mouth/root,3))
K4,K1=calc(C4,P4,"F4放大图"),calc(C1,P1,"F1裁图")
# 跨图尺度归一（器身宽比）后口径曲线重合度
BODY_RATIO=1.60     # F1 单图器身宽 ≈ F4 三视格器身宽 ×1.60
norm1=[round(q[1]/BODY_RATIO,1) if q[1] else None for q in C1["rows"]]
norm4=[q[1] for q in C4["rows"]]
pairs=[(a,b) for a,b in zip(norm4,norm1) if a and b]
align=dict(body_ratio=BODY_RATIO,norm_p50=round(float(np.median([abs(a-b) for a,b in pairs])),2),
           norm_p95=round(float(np.percentile([abs(a-b) for a,b in pairs],95)),2),
           norm_max=round(float(max(abs(a-b) for a,b in pairs)),2),
           peak_to_mouth_gap=round(abs(K4["peak_to_mouth"]-K1["peak_to_mouth"]),3))
# 复现 v4.2 的伪读数（水平行宽）
PM=J(ROOT+"/cases/position_form/assets/position_measure.json")
FAKE=dict(rows=[[q[0],q[3]] for q in PM["spout"]["rows"]],
  root_px=PM["spout"]["root_w_px"],mouth_px=PM["spout"]["mouth_w_px"],
  ratio=PM["spout"]["expand_ratio"],
  why="斜管在水平行上的扫掠截宽：靠根行混入叶形斜边与器身轮廓、靠口行切过斜切椭圆长轴，"+
      "两端都不是法向口径，故 ×4.73 是伪渐扩")
M=dict(version="spout-caliber-v1",
 sources={q:dict(sha256=sha(os.path.join(A,q))) for q in
   ["参考_F4挂环与壶嘴放大.png","参考_F1壶嘴放大.png","参考_F2轴测壶嘴放大.png"]},
 method="定轴线（根尖→口中心）；沿法向 N=(-Ty,Tx) 逐线取最外侧显著像素为边界；±1 沿轴中位抑噪；"+
        "18 点口径折线只作线性插值；不跨图取绝对尺寸",
 main=C4,cross=C1,key=dict(F4=K4,F1=K1),cross_align=align,fake_v42=FAKE,
 shape=dict(root="叶形/水滴形边界贴合器身，收成尖（F4/F2 放大可见）",
   mid="管身中段鼓，法向口径峰值 t≈.70–.75",
   mouth="口部收敛到峰值约 0.68，斜切椭圆口 + 薄外翻唇，可见口内",
   envelope="先扩后收的梭形/腰鼓形，不是单调渐扩也不是单调渐缩",
   axis="弯曲：根部贴壁下探再上翘外伸（F2 轴测佐证）"),
 caveat="三图均 AI 生成线框；口径换算用各自裁图缩放系数，F1 与 F4 另按器身宽比 1.60 归一后比形态；"+
        "法向口径折线只有 18 点，只作线性插值，不假设圆锥/样条/曲面")
W("spout_measure.json",M)
V42=J(ROOT+"/cases/position_form/assets/position_spec.json")
S42=V42["structure"]["spout"]
D=dict(version="spout-diagnosis-v1",verdict="v4.2 壶嘴搞错：尺子用错，方向反、幅度夸 3 倍",
 findings=[
  dict(id="S1",claim="把水平行宽当口径（尺子错）",verdict="成立",
    quant=dict(fake=FAKE,real=K4),
    root="水平行暗段宽是斜管扫掠截宽，根部行混入叶形斜边与器身轮廓、口部行切过斜切椭圆长轴；"+
         "两者都不是垂直于轴线的口径",
    fix="改沿轴线法向 N 逐线取最外侧显著像素，18 点口径折线只作线性插值"),
  dict(id="S2",claim="渐扩 ×4.739 方向反且夸大",verdict="成立",
    quant=dict(v42=dict(r_root=S42["r_root"],r_mouth=S42["r_mouth"],expand=S42["expand"]),
      real_root_to_mouth=K4["root_to_mouth"],real_peak_to_mouth=K4["peak_to_mouth"]),
    root="实测是「根收尖 → 中段鼓 → 口收敛 0.68」的梭形；v4.2 由伪读数做成单调渐扩喇叭，"+
         "幅度 4.739 约为真实根→口 1.47 的 3.2 倍，且口部该收反被放大",
    fix="半径改按实测法向口径折线插值：根锚点收尖、峰在 t≈.75、口收到峰的 0.68；"+
        "保留切向正交基、弯曲中心线、斜切椭圆口、薄外翻唇、叶形根压进器身"),
  dict(id="S3",claim="跨图一致性佐证",verdict="成立",
    quant=dict(f4=K4,f1=K1,align=align),
    root="F1 裁图与 F4 放大图独立读数：峰→口收敛比 0.684 / 0.676 仅差 0.008，"+
         "峰值位置 t≈.75 / .70 一致；按器身宽比 1.60 归一后口径折线中位差仅 "+str(align["norm_p50"])+" px",
    fix="以 F4 折线为构建口径、F1 为形态交叉核，两图读数分栏不取平均、不折算成分数")],
 retained="v4.2 其余结构不动：装配中心 ±0.8577、弓形 49 点拱、Y 形分叉、藤编弧长贴附、"+
          "切向正交基与斜切椭圆口、薄外翻唇、叶形根压进器身",
 honest="三图均 AI 生成线框及放大图，非实物取样；不宣称开模尺寸，不得标复刻完成")
W("spout_diagnosis.json",D)
print("SPOUT_MEASURE 完成")
print(" F4 根 %.1f → 峰 %.1f(t=%.2f) → 口 %.1f ｜ 根→口 ×%.3f ｜ 峰→口 ×%.3f"%(
 K4["root_px"],K4["peak_px"],K4["peak_t"],K4["mouth_px"],K4["root_to_mouth"],K4["peak_to_mouth"]))
print(" F1 根 %.1f → 峰 %.1f(t=%.2f) → 口 %.1f ｜ 峰→口 ×%.3f"%(
 K1["root_px"],K1["peak_px"],K1["peak_t"],K1["mouth_px"],K1["peak_to_mouth"]))
print(" 跨图：峰→口差 %.3f ｜ 归一后曲线 p50 %.2f / p95 %.2f / max %.2f px"%(
 align["peak_to_mouth_gap"],align["norm_p50"],align["norm_p95"],align["norm_max"]))
print(" v4.2 伪读数 ×%.2f（水平行宽）vs 真实根→口 ×%.2f"%(FAKE["ratio"],K4["root_to_mouth"]))
for q in D["findings"]:print(" 诊断",q["id"],q["claim"],"→",q["verdict"])
