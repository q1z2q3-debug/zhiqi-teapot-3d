# -*- coding: utf-8 -*-
"""v4.4 · 「壶体原生出来的壶嘴」实测与诊断

用户指令「壶嘴不对，另外要是壶体原生出来的壶嘴」。
F2 轴测放大给出决定性证据：器身经纬网格线**连续弯折进入壶嘴**，
根部叶形/水滴形边界是器身线网自身的一条轮廓，没有独立部件的接缝。
因此 v4.1–v4.3 全把壶嘴当独立分件（Part 9）+ 接触距离判据，是结构层错。

同时 F2 管身口径沿轴单调收敛（根段 349.5 → 口段 258.5，×0.74，绝对值受器身网格线
混入只作形态级佐证），与 F4 收敛段 ×0.684 同向 ⇒ v4.3「根收尖→中段鼓」的梭形上升段
应删除，改为「根部大贴面 → 单调收细到口」。

输出 organic_measure.json / organic_diagnosis.json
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
S=(255-np.asarray(Image.open(A+"/参考_F2轴测壶嘴放大.png").convert("RGB")).astype(float).mean(2))/255.
r=np.array([168.,445.]);m=np.array([468.,118.])
T=(m-r)/np.linalg.norm(m-r);N=np.array([-T[1],T[0]])
ss=np.arange(-180,181,1.);out=[]
for t in np.arange(.08,.97,.05):
    P=r+t*(m-r);vals=[]
    for a in ss:
        q=P+a*N;v=[]
        for d in (-2,-1,0,1,2):
            xx,yy=int(round(q[0]+d*T[0])),int(round(q[1]+d*T[1]))
            v.append(S[yy,xx] if 0<=xx<S.shape[1] and 0<=yy<S.shape[0] else 0)
        vals.append(np.median(v))
    sm=ndi.uniform_filter1d(np.array(vals),5)
    ix=np.where(sm>.13)[0]
    w=float(ss[ix.max()]-ss[ix.min()]) if len(ix)>2 else None
    out.append([round(float(t),2),round(w,1) if w else None])
root=float(np.median([q[1] for q in out if q[0]<.35 and q[1]]))
mouth=float(np.median([q[1] for q in out if q[0]>.65 and q[1]]))
F2=dict(axis_T=[round(float(q),4) for q in T],axis_len_px=round(float(np.linalg.norm(m-r)),1),
  rows=out,root_px=root,mouth_px=mouth,ratio=round(mouth/root,3),
  caliber="形态级佐证：法向跨度 ±180 会扫进器身网格线，绝对值不作口径真值，只用收敛比与单调性",
  monotone=False)
_w=[q[1] for q in out if q[1]]
_t=[q[0] for q in out if q[1]]
F2["slope_px_per_t"]=round(float(np.polyfit(_t,_w,1)[0]),2)
F2["down_steps"]=sum(1 for i in range(len(out)-1) if out[i][1] and out[i+1][1] and out[i+1][1]<=out[i][1])
F2["step_n"]=sum(1 for i in range(len(out)-1) if out[i][1] and out[i+1][1])
F2["down_ratio"]=round(F2["down_steps"]/F2["step_n"],3)
F2["strictly_monotone"]=F2["down_steps"]==F2["step_n"]
F2["monotone_note"]="局部网格线噪使个别步回升；用斜率与下降步比描述趋势，不宣称严格单调"
# 原生性证据：叶形根边界与器身网格线方向连续性（定性 + 行采样）
edge=[]
for y in range(140,521,40):
    row=S[y,80:300];ix=np.where(row>.28)[0]
    edge.append([y,int(ix.min()+80) if len(ix) else None])
G43=J(A+"/spout_geom.json");S43=J(A+"/spout_spec.json")
M43=J(A+"/spout_measure.json")
M=dict(version="organic-measure-v1",
 sources={q:dict(sha256=sha(os.path.join(A,q))) for q in
   ["参考_F2轴测壶嘴放大.png","参考_F4挂环与壶嘴放大.png","参考_F1壶嘴放大.png"]},
 method="F2 轴测放大定管轴 → 沿法向扫口径（形态级）；叶形根边界逐行采样；"+
        "与 v4.3 网格/规格交叉核分件结构。不跨图取绝对尺寸",
 f2_axis_caliber=F2,leaf_root_edge=edge,
 organic=dict(claim="器身经纬网格线连续弯折进入壶嘴，根部叶形轮廓是器身线网自身的边界，无接缝",
   consequence="壶嘴不应是独立分件；应属器身同一 Part、共享顶点与边，接触距离判据不适用",
   f2_visible="叶形根大贴面 → 管身向口渐细 → 斜切椭圆口可见口内网格 → 薄外翻唇"),
 v43=dict(parts=len(G43["parts"]),spout_part_ids=[q["id"] for q in G43["parts"] if q["id"]==9],
   chain_distances=S43["chain"]["distances"],
   r_root=S43["structure"]["spout"]["r_root"],
   r_peak=S43["structure"]["spout"]["r_peak"],
   r_mouth=S43["structure"]["spout"]["r_mouth"],
   peak_t=S43["structure"]["spout"]["peak_t"],
   caliber_rows=len(M43["main"]["rows"])),
 caliber_ruling=dict(f4_converge=M43["key"]["F4"]["peak_to_mouth"],f2_converge=F2["ratio"],
   interval=[0.684,0.740],
   note="F4 收敛段 ×0.684 与 F2 形态级 ×0.740 同向；v4.3 的『根→峰』上升段属叶形根贴面误读，撤出"),
 caveat="三图均 AI 生成线框及放大，非实物取样；F2 口径绝对值受器身网格线混入，只作形态级佐证；"+
        "不宣称通水开口或开模尺寸")
W("organic_measure.json",M)
D=dict(version="organic-diagnosis-v1",verdict="独立分件与梭形上升段两处结构错均成立",
 findings=[
  dict(id="O1",claim="壶嘴不是壶体原生的（独立分件装配）",verdict="成立",
    quant=dict(v43_parts=M["v43"]["parts"],v43_spout_id=9,
      spout_to_body=M["v43"]["chain_distances"]["spout_to_body"]),
    root="v4.1–v4.3 壶嘴恒为独立 Part 9，靠『接触距离 < 阈值』判压进器身；"+
         "F2 轴测放大里器身网格线连续弯入壶嘴，根部叶形轮廓就是器身线网自身边界，没有接缝",
    fix="删独立 Part 9；在器身 36 环 × 64 点线网上施加局部位移场，把一块相位扇区×高度带"+
        "连续拉成弯锥，口沿由同一批顶点张成 ⇒ 同一 Part、共享顶点与边、无接触距离"),
  dict(id="O2",claim="v4.3 梭形『根收尖→中段鼓』仍不对",verdict="成立",
    quant=dict(v43=[M["v43"]["r_root"],M["v43"]["r_peak"],M["v43"]["r_mouth"]],
      peak_t=M["v43"]["peak_t"],f2_ratio=F2["ratio"],f4_ratio=M43["key"]["F4"]["peak_to_mouth"]),
    root="F2 放大显示根部是大的叶形贴面、管身向口单调渐细；F4 口径折线的上升段把"+
         "叶形斜边的扫掠宽度误读成管截面增长，于是造出 t=.75 的假峰",
    fix="半径序列改单调收敛：根部大贴面 0.1459 → 口 0.0998（×0.684），"+
        "F2 ×0.740 作形态级区间，口沿薄外翻唇 +4/+8%；删峰参数"),
  dict(id="O3",claim="原生开口的拓扑账要重写",verdict="成立",
    quant=dict(v43_chi=G43["chi"],v43_bnd=G43["BND"],v43_parts=len(G43["parts"])),
    root="旧纪律用『边界边=0 / 分件 9 / 接触距离』判封闭与装配；原生壶嘴是同一张曲面被拉出，"+
         "没有独立分件也没有装配界面，旧尺子不再有判别力",
    fix="改用原生性判据：分件 8、无 id=9、窗外器身顶点哈希与 v4.3 逐值相同、"+
        "位移场相邻差有界、口沿与器身共边、χ 与边界边按成品重算")],
 retained="装配中心 ±0.8577、挂环外缘 ±1.0382、17 点实测外缘弓形拱（49 点中心线）、"+
          "Y 形分叉、藤编弧长贴附 64 圈 + 2 束环、圆角方形器身与分段剖面、切向正交基、薄外翻唇",
 honest="三图均 AI 生成线框，非实物取样；口内为折返内壁 + 封口面，不宣称通水开口；不得标复刻完成")
W("organic_diagnosis.json",D)
print("ORGANIC_MEASURE 完成")
print(" F2 管身口径 根 %.1f → 口 %.1f ｜ ×%.3f ｜ 斜率 %.2f px/t ｜ 下降步 %d/%d"%(
 root,mouth,F2["ratio"],F2["slope_px_per_t"],F2["down_steps"],F2["step_n"]))
print(" F4 收敛段 ×%.3f ｜ 区间 [0.684, 0.740]"%M43["key"]["F4"]["peak_to_mouth"])
print(" v4.3：%d 分件（含独立 Part 9）· χ %d · 边界 %d · 假峰 t=%.2f"%(
 M["v43"]["parts"],G43["chi"],G43["BND"],M["v43"]["peak_t"]))
for q in D["findings"]:print(" 诊断",q["id"],q["claim"],"→",q["verdict"])
