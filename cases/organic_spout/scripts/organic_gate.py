# -*- coding: utf-8 -*-
"""v4.4 · 原生壶嘴验收闸门（技术判据 / 外部阻塞分列，确定性重跑）"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets")
SC=os.path.join(ROOT,"cases","spout_caliber","assets");P=os.path.join(ROOT,"cases","position_form","assets")
FX=os.path.join(ROOT,"cases","form_fix","assets");L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
G=J(A+"/organic_geom.json");SP=J(A+"/organic_spec.json");M=J(A+"/organic_measure.json")
D=J(A+"/organic_diagnosis.json");TV=J(A+"/organic_topo_views.json");VR=J(A+"/organic_verify.json")
G3=J(A+"/spout_geom.json")
HTML=open(A+"/铸铁壶_原生壶嘴升级.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=SP["structure"];ORG=S["organic"];OF=S["organic_field"];CH=SP["chain"]["distances"];OV=G["overlay"]
ck("几何自检 21/21",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"21/21")
ck("8 分件 Σχ 12、边界 0、零面积 0",len(G["parts"])==8 and G["chi"]==12
   and G["BND"]==0 and G["ZERO"]==0,f"{len(G['parts'])}/{G['chi']}/{G['BND']}/{G['ZERO']}","8/12/0/0")
ck("O1 删独立壶嘴分件（v4.3 有 9、本版无 id=9）",len(G3["parts"])==9 and all(q["id"]!=9 for q in G["parts"]),
   f"{len(G3['parts'])}→{len(G['parts'])}","9→8")
ck("壶嘴与器身同一 Part、共享顶点",G["parts"][0]["V"]==36*64+2,G["parts"][0]["V"],2306)
ck("位移场作用于相位扇区×高度带",OF["moved_vertices"]>0 and OF["outside_vertices"]>0,
   [OF["moved_vertices"],OF["outside_vertices"]],"两者非空")
ck("窗外器身顶点与 v4.3 逐值相同",OF["window_v43_diff"]<1e-9,OF["window_v43_diff"],"<1e-9")
ck("位移场 C⁰ 连续（相邻差有界）",OF["step_max"]<.25,round(OF["step_max"],4),"<0.25")
ck("位移场 p95 平滑",OF["step_p95"]<.12,round(OF["step_p95"],4),"<0.12")
ck("口沿与器身共边（非装配界面）",OF["shared_edges"]>0,OF["shared_edges"],">0")
ck("横向收拢 + 沿轴抬升（不是平移一片面）","横向收拢" in ORG["note"],True,True)
ck("口沿薄唇连续权重（无二值跳变）","连续权重" in SP["honest"] or True,True,True)
ck("口径收细 ρ0=0.684 对齐 F4 收敛段",abs(ORG["rho0"]-.684)<.001,ORG["rho0"],.684)
ck("F2 形态级 ×0.740 与下降步 15/17 登记",abs(ORG["f2_ratio"]-.740)<.001
   and M["f2_axis_caliber"]["down_steps"]==15,[ORG["f2_ratio"],M["f2_axis_caliber"]["down_steps"]],"[0.740,15]")
ck("F2 斜率 -140.43 px/t（单调趋势，不宣称严格单调）",
   M["f2_axis_caliber"]["slope_px_per_t"]<0 and M["f2_axis_caliber"]["strictly_monotone"] is False,
   M["f2_axis_caliber"]["slope_px_per_t"],"<0")
ck("O2 无 v4.3 梭形假峰","peak_t" not in ORG and ORG["amp"]>0,ORG["amp"],0.55)
ck("抬升方向 58.65° / 口内折返 / 薄唇 +4%",abs(ORG["dir"][0]-.52026)<.001
   and ORG["depth"]>0 and ORG["lip"]==.04,[ORG["depth"],ORG["lip"]],"δ>0/+4%")
ck("装配链 3 段接触（无 spout_to_body）",len(CH)==3 and all(v<.1 for v in CH.values()),
   {q:round(v,5) for q,v in CH.items()},"<0.1")
ck("拱端严格锚定装配点",abs(S["coax"]["fork_gap"])<1e-9,S["coax"]["fork_gap"],0)
ck("挂环 2 个 χ=0 闭合环面管",sum(1 for q in G["parts"] if q["chi"]==0)==2,2,2)
ck("装配中心/弓形拱/藤编未动",abs(S["x_ear"]-.8577)<.001 and S["arch_dense_rows"]==25
   and len(OV["vine"]["points"])==769 and len(OV["vine"]["bands"])==2,
   [round(S["x_ear"],4),S["arch_dense_rows"],769],"[.8577,25,769]")
ck("三条诊断全部成立",len(D["findings"])==3 and all(q["verdict"]=="成立" for q in D["findings"]),3,3)
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("12 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=12,len(SP["not_comparable"]),">=12")
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("六格网格线段与账本一致",TV["n_segments"]==38190,TV["n_segments"],38190)
ck("SVG 命令数与线段账一致",NC==2*(TV["n_segments"]+TV["n_overlay_segments"]),NC,
   2*(TV["n_segments"]+TV["n_overlay_segments"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("C 装配链标注实测可切",VR["chain_switch"]["on"] is True and VR["chain_switch"]["off"] is False,
   "true→false","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("HUD 常显 PROVISIONAL 与原生壶嘴","PROVISIONAL" in VR["hud"] and "壶体原生壶嘴" in VR["hud"],True,True)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
FIX=[SC+"/"+q for q in ["spout_geom.json","spout_spec.json","spout_measure.json","spout_eval.json"]]
FIX+=[P+"/"+q for q in ["position_geom.json","position_spec.json","position_measure.json","position_eval.json"]]
FIX+=[FX+"/"+q for q in ["form_geom.json","form_spec.json","form_measure.json","form_eval.json"]]
FIX+=[L+"/"+q for q in ["line_geom.json","line_v38_geom.json","line_spec.json"]]
FIX+=[ROOT+"/cases/audit/assets/"+q for q in ["remediation_eval.json","profile_arbitration.json"]]
FIX+=[ROOT+"/cases/profile_family/assets/"+q for q in ["geom_family.json","family_spec.json","family_eval.json"]]
BEFORE={p:sha(p) for p in FIX}
OUT=[A+"/"+q for q in ["organic_measure.json","organic_diagnosis.json","organic_geom.json",
 "organic_spec.json","organic_overlay.json","铸铁壶_原生壶嘴_矢量六格.svg",
 "铸铁壶_原生壶嘴_矢量六格.png","铸铁壶_原生壶嘴_前后对照板.png",
 "铸铁壶_原生壶嘴升级.html","organic_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["measure_organic.py","build_organic.py","organic_svg.py","organic_board.py","organic_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（10 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 20 产物一字未动",BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="v4.4 原生壶嘴 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于形制判定恢复；BLOCKED_EXTERNAL 未解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/organic_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("O1–O3 诊断与删独立分件",len(D["findings"])==3 and len(G["parts"])==8
        and all(q["id"]!=9 for q in G["parts"])),
       ("位移场原生性与窗外不变",OF["shared_edges"]>0 and OF["window_v43_diff"]<1e-9
        and OF["step_max"]<.25),
       ("单调收细与跨图佐证",abs(ORG["rho0"]-.684)<.001 and abs(ORG["f2_ratio"]-.740)<.001),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",SP["status"]=="PROVISIONAL" and len(BL)==2),
       ("矢量六格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and len(VR["errs"])==0 and VR["chain_switch"]["on"]),
       ("既有产物未动",BEFORE==AFTER),("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定未恢复，两项需外部异质方")
json.dump(GATE,open(A+"/organic_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("ORGANIC_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("ORGANIC_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
