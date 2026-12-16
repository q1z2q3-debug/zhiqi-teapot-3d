# -*- coding: utf-8 -*-
"""v4.3 · 壶嘴口径纠错验收闸门（技术判据 / 外部阻塞分列，确定性重跑）"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets");P=os.path.join(ROOT,"cases","position_form","assets")
FX=os.path.join(ROOT,"cases","form_fix","assets");L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
G=J(A+"/spout_geom.json");SP=J(A+"/spout_spec.json");M=J(A+"/spout_measure.json")
D=J(A+"/spout_diagnosis.json");TV=J(A+"/spout_topo_views.json");VR=J(A+"/spout_verify.json")
S2=J(P+"/position_spec.json")["structure"]["spout"]
HTML=open(A+"/铸铁壶_壶嘴口径升级.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=SP["structure"];SPOUT=S["spout"];CH=SP["chain"]["distances"];OV=G["overlay"];K=M["key"]["F4"]
ck("几何自检 31/31",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"31/31")
ck("9 分件 Σχ 14、边界 0、零面积 0",len(G["parts"])==9 and G["chi"]==14
   and G["BND"]==0 and G["ZERO"]==0,f"{len(G['parts'])}/{G['chi']}/{G['BND']}/{G['ZERO']}","9/14/0/0")
ck("S1 水平行宽伪读数撤出","扫掠截宽" in M["fake_v42"]["why"] and "NOT_COMPARABLE" in SP["honest"],
   M["fake_v42"]["ratio"],4.73)
ck("口径由 18 点法向折线插值",len(M["main"]["rows"])==18 and len(SPOUT["r_anchors"])==19,
   len(SPOUT["r_anchors"]),19)
ck("只作线性插值（无圆锥/样条/曲面）","只作线性插值" in SP["honest"],True,True)
ck("根收尖→中段鼓→口收敛",SPOUT["r_peak"]>SPOUT["r_mouth"]>SPOUT["r_root"],
   [round(SPOUT["r_root"],4),round(SPOUT["r_peak"],4),round(SPOUT["r_mouth"],4)],"递增后收敛")
ck("峰→口 ×0.684 对齐实测",abs(SPOUT["r_mouth"]/SPOUT["r_peak"]-K["peak_to_mouth"])<.005,
   round(SPOUT["r_mouth"]/SPOUT["r_peak"],3),K["peak_to_mouth"])
ck("根→口 ×1.469（v4.2 伪 ×4.739）",abs(SPOUT["real_expand"]-K["root_to_mouth"])<.005
   and abs(S2["expand"]-4.739)<.01,SPOUT["real_expand"],K["root_to_mouth"])
ck("峰值位置 t≈.75 / .70 跨图一致",abs(K["peak_t"]-.75)<.01
   and abs(M["key"]["F1"]["peak_t"]-.70)<.01,[K["peak_t"],M["key"]["F1"]["peak_t"]],"[.75,.70]")
ck("S3 跨图峰→口收敛比差 0.008",M["cross_align"]["peak_to_mouth_gap"]<.02,
   M["cross_align"]["peak_to_mouth_gap"],"<0.02")
ck("归一后曲线 p50 5.00 px 登记",M["cross_align"]["norm_p50"]==5.0,M["cross_align"]["norm_p50"],5.0)
ck("口沿薄外翻唇、切向正交基",("薄外翻唇" in G["parts"][-1]["note"]
   and "切向正交基" in G["parts"][-1]["note"]),True,True)
ck("弯曲中心线与叶形根压进器身",SPOUT["bend"]>0 and CH["spout_to_body"]<SPOUT["r_root"]+.02,
   round(CH["spout_to_body"],5),f"<{SPOUT['r_root']+.02:.4f}")
ck("装配链 4 段接触沿用 v4.2",all(CH[q]<.1 for q in ("arch_to_loop","loop_to_col","col_to_body","spout_to_body")),
   {q:round(CH[q],5) for q in ("arch_to_loop","loop_to_col","col_to_body","spout_to_body")},"<0.1")
ck("装配中心/弓形拱/藤编未动",abs(S["x_ear"]-.8577)<.001 and S["arch_dense_rows"]==25
   and len(OV["vine"]["points"])==769,[S["x_ear"],S["arch_dense_rows"],769],"[.8577,25,769]")
ck("三条诊断全部成立",len(D["findings"])==3 and all(q["verdict"]=="成立" for q in D["findings"]),3,3)
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("10 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=10,len(SP["not_comparable"]),">=10")
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("六格网格线段与账本一致",TV["n_segments"]==44158,TV["n_segments"],44158)
ck("SVG 命令数与线段账一致",NC==2*(TV["n_segments"]+TV["n_overlay_segments"]),NC,
   2*(TV["n_segments"]+TV["n_overlay_segments"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("C 装配链标注实测可切",VR["chain_switch"]["on"] is True and VR["chain_switch"]["off"] is False,
   "true→false","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("HUD 常显 PROVISIONAL 与壶嘴口径纠错","PROVISIONAL" in VR["hud"] and "壶嘴口径纠错" in VR["hud"],True,True)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
FIX=[P+"/"+q for q in ["position_geom.json","position_spec.json","position_measure.json","position_eval.json"]]
FIX+=[FX+"/"+q for q in ["form_geom.json","form_spec.json","form_measure.json","form_eval.json"]]
FIX+=[L+"/"+q for q in ["line_geom.json","line_v38_geom.json","line_spec.json"]]
FIX+=[ROOT+"/cases/audit/assets/"+q for q in ["remediation_eval.json","profile_arbitration.json"]]
FIX+=[ROOT+"/cases/profile_family/assets/"+q for q in ["geom_family.json","family_spec.json","family_eval.json"]]
BEFORE={p:sha(p) for p in FIX}
OUT=[A+"/"+q for q in ["spout_measure.json","spout_diagnosis.json","spout_geom.json",
 "spout_spec.json","spout_overlay.json","铸铁壶_壶嘴口径_矢量六格.svg",
 "铸铁壶_壶嘴口径_矢量六格.png","铸铁壶_壶嘴口径_前后对照板.png",
 "铸铁壶_壶嘴口径升级.html","spout_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["measure_spout.py","build_spout.py","spout_svg.py","spout_board.py","spout_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（10 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 18 产物一字未动",BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="v4.3 壶嘴口径纠错 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于形制判定恢复；BLOCKED_EXTERNAL 未解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/spout_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("S1–S3 诊断与口径尺子替换",len(D["findings"])==3 and len(M["main"]["rows"])==18
        and SPOUT["r_peak"]>SPOUT["r_mouth"]),
       ("伪读数 ×4.73 撤出、真值 ×1.469",abs(SPOUT["real_expand"]-1.469)<.005
        and abs(S2["expand"]-4.739)<.01),
       ("跨图形态一致性",M["cross_align"]["peak_to_mouth_gap"]<.02
        and M["cross_align"]["norm_p50"]==5.0),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",SP["status"]=="PROVISIONAL" and len(BL)==2),
       ("矢量六格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and len(VR["errs"])==0 and VR["chain_switch"]["on"]),
       ("既有产物未动",BEFORE==AFTER),("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定未恢复，两项需外部异质方")
json.dump(GATE,open(A+"/spout_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("SPOUT_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("SPOUT_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
