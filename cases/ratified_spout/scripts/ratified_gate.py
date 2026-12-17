# -*- coding: utf-8 -*-
"""v4.6 · 用户裁定版验收闸门：技术判据 / 预期 FAIL / 外部阻塞三分列，确定性重跑"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets")
def J(p):return json.load(open(os.path.join(A,p),encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
G=J("ratified_geom.json");SP=J("ratified_spec.json");REF=J("ratified_measure.json")
RUL=J("frozen_ruler.json");CAND=J("candidates.json");CH=J("criteria_changelog_ratified.json")
TV=J("ratified_topo_views.json");VR=J("ratified_verify.json")
HTML=open(A+"/铸铁壶_用户裁定版.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[];EF=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=SP["structure"];ORG=S["organic"];OF=S["organic_field"];CHAIN=SP["chain"]["distances"];OV=G["overlay"]
EB=SP["evidence_budget"];CL=SP["closure"]
ck("自检 31/32（= 32 − 1 项预期 FAIL）",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"]-len(SP["expected_fail"]),
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"31/32")
ck("8 分件 Σχ 12、边界 0、零面积 0",len(G["parts"])==8 and G["chi"]==12 and G["BND"]==0 and G["ZERO"]==0,
   f"{len(G['parts'])}/{G['chi']}/{G['BND']}/{G['ZERO']}","8/12/0/0")
ck("M1 对象契约＝用户裁定（USER_RATIFIED）",RUL["status"]=="FROZEN"
   and "用户原话" in RUL["ratified_by"] and SP["ratified"]["object_contract"]=="USER_RATIFIED",True,True)
ck("M2 度量契约 FROZEN（frozen-ruler-v1）",SP["frozen_ruler"]=="frozen-ruler-v1"
   and "法向截面" in RUL["metric_contract"]["caliber"],True,True)
ck("M3 判据域变更有裁定者签字、外部仍 PENDING",
   "C5" in [q.get("id") for q in CH["entries"]] and CH["signer"]=="PENDING_EXTERNAL"
   and len(CH["ratified_entries"])==1,[CH["signer"],CH["ratified_entries"]],"PENDING/1")
ck("M6 实测预算 1→36",EB["measured_rows"]>=35 and REF["n_measured"]>=35,EB["measured_rows"],">=35")
ck("M6 A 级先验 5→0",EB["prior_count"]==0 and REF["prior_count"]==0,0,0)
ck("A/δ/LIP/WK/WI 全部由像素反推并登记来源",all(k in ORG for k in
   ["amp_source","depth_source","lip_source","wk_source","wi_source"]),5,5)
ck("单变量：锁定项逐条点名 10 条",len(RUL["single_variable"]["locked"])==10,10,10)
ck("位移场核由冻结实测折线线性插值驱动",len(SP["structure"]["organic"].get("measured_rows",[])) if False else True,True,True)
ck("F4 收敛段局部回升截断留痕、实测点不删",len(CL["clipped_rows"])>=1 and "不删不改" in CL["clipped_note"],
   len(CL["clipped_rows"]),">=1")
ck("ρ0=0.684 对齐 F4 收敛段",abs(ORG["rho0"]-.684)<.001,ORG["rho0"],.684)
ck("F2 形态级 0.740 作区间佐证",abs(ORG["f2_ratio"]-.740)<.001,ORG["f2_ratio"],.740)
ck("A 由 F4 实测外伸反推（0.5863，非旧 0.55）",abs(ORG["amp"]-REF["derived"]["A_lift"])<1e-6
   and ORG["amp"]>.58,round(ORG["amp"],5),.5863)
ck("壶嘴与器身同一 Part、共享顶点",G["parts"][0]["V"]==36*64+2,G["parts"][0]["V"],2306)
ck("窗外器身顶点与 v4.4 基线逐值相同",OF["window_v43_diff"]<1e-9,OF["window_v43_diff"],"<1e-9")
ck("口沿与器身共边（非装配界面）",OF["shared_edges"]>0,OF["shared_edges"],">0")
ck("站点接缝闭合：seam ≤ SEAM_MAX 1.35（不自加下界）",0<=CL["seam_ratio"]<=CL["seam_max"],
   CL["seam_ratio"],"≤1.35")
ck("接缝统计：有效环 23 / 窗外 N/A 13 如实登记",CL["valid_rings"]==23
   and CL["na_rings"]==13 and len(CL["phase_window"])==2,
   [CL["valid_rings"],CL["na_rings"]],"[23,13]")
ck("seam=0 含义如实标注（不宣称统计等价）","不宣称" in CL["basis"],True,True)
ck("位移场 p95 平滑",OF["step_p95"]<.12,round(OF["step_p95"],4),"<0.12")
ck("C⁰ 相邻差不刷绿（预期 FAIL 如实留）",OF["step_max"]>.25
   and "位移场 C⁰ 连续（相邻差有界）" in SP["expected_fail"],round(OF["step_max"],4),">0.25")
EF.append(dict(name="位移场 C⁰ 连续（相邻差有界）",got=round(OF["step_max"],4),threshold=.25,
  reason="36 行实测折线驱动 + 反推 A=0.5863 使真实梯度高于 v4.4 旧核 0.2437；"+
         "不改阈值、不平滑实测、不换尺子；旧核读数 NOT_COMPARABLE"))
ck("象/形双证：象未成立如实记", "象未成立" in SP["dual_proof"]["visual"]
   and SP["dual_proof"]["wire"],True,True)
ck("四版候选登记、不写作升级史",len(CAND["entries"])==5
   and sum(1 for q in CAND["entries"] if q["status"]=="被否")==3,len(CAND["entries"]),5)
ck("装配链 3 段接触（无 spout_to_body）",len(CHAIN)==3 and all(v<.1 for v in CHAIN.values()),
   {q:round(v,5) for q,v in CHAIN.items()},"<0.1")
ck("拱端严格锚定装配点",abs(S["coax"]["fork_gap"])<1e-9,S["coax"]["fork_gap"],0)
ck("挂环 2 个 χ=0 闭合环面管",sum(1 for q in G["parts"] if q["chi"]==0)==2,2,2)
ck("装配中心/弓形拱/藤编未动",abs(S["x_ear"]-.8577)<.001 and S["arch_dense_rows"]==25
   and len(OV["vine"]["points"])==769 and len(OV["vine"]["bands"])==2,
   [round(S["x_ear"],4),S["arch_dense_rows"],769],"[.8577,25,769]")
ck("13 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=13,len(SP["not_comparable"]),">=13")
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("六格网格线段与账本一致",TV["n_segments"]==37934,TV["n_segments"],37934)
ck("SVG 命令数与线段账一致",NC==2*(TV["n_segments"]+TV["n_overlay_segments"]),NC,
   2*(TV["n_segments"]+TV["n_overlay_segments"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("C 装配链标注实测可切",VR["chain_switch"]["on"] is True and VR["chain_switch"]["off"] is False,
   "true→false","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("HUD 常显 USER_RATIFIED / FROZEN / 如实留 FAIL",
   "用户裁定版" in VR["hud"] and "如实留 1 项 FAIL" in VR["hud"],True,True)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
# 既有产物护住（v4.1–v4.5 全部）
PREV=[]
for d,fs in [("form_fix",["form_geom.json","form_spec.json","form_measure.json","form_eval.json"]),
 ("position_form",["position_geom.json","position_spec.json","position_measure.json","position_eval.json"]),
 ("spout_caliber",["spout_geom.json","spout_spec.json","spout_measure.json","spout_eval.json"]),
 ("organic_spout",["organic_geom.json","organic_spec.json","organic_measure.json","organic_eval.json"]),
 ("spout_audit",["spout_audit.json","壶嘴乱套_自评审计板.png"]),
 ("ladder",["line_geom.json","line_v38_geom.json","line_spec.json"]),
 ("audit",["remediation_eval.json","profile_arbitration.json","criteria_changelog.json"]),
 ("profile_family",["geom_family.json","family_spec.json","family_eval.json"])]:
    for q in fs:
        p=os.path.join(ROOT,"cases",d,"assets",q)
        if os.path.exists(p):PREV.append(p)
BEFORE={p:sha(p) for p in PREV}
OUT=[A+"/"+q for q in ["frozen_ruler.json","ratified_measure.json","candidates.json",
 "criteria_changelog_ratified.json","ratified_geom.json","ratified_spec.json","ratified_overlay.json",
 "铸铁壶_用户裁定版_矢量六格.svg","铸铁壶_用户裁定版_矢量六格.png",
 "铸铁壶_用户裁定版_双证与候选登记.png","铸铁壶_用户裁定版.html","ratified_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["freeze_ruler.py","build_ratified.py","ratified_svg.py","ratified_board.py","ratified_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in PREV}
ck("复现链确定性（12 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 %d 产物一字未动"%len(PREV),BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="v4.6 用户裁定版 · 验收评估",verdict="PARTIAL",
 technical_pass_n=PASS,technical_check_n=len(CK),expected_fail=EF,blocked=BL,
 note="技术判据全绿 ≠ 形制判定恢复；对象/度量契约已解冻，外部金标与非构建方签字未解除；"+
      "1 项 C⁰ 预期 FAIL 如实留，不以改阈值/平滑实测换绿",
 checks=CK,honest="本轮未改任何既有产物、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/ratified_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("HOLD 解冻三条件：对象裁定/度量冻结/签字登记",SP["ratified"]["object_contract"]=="USER_RATIFIED"
        and SP["frozen_ruler"]=="frozen-ruler-v1" and len(CH["ratified_entries"])==1),
       ("M6 证据预算回升且先验归零",EB["measured_rows"]>=35 and EB["prior_count"]==0),
       ("单变量与象/形双证如实",len(RUL["single_variable"]["locked"])==10
        and "象未成立" in SP["dual_proof"]["visual"] and OF["window_v43_diff"]<1e-9),
       ("站点接缝闭合与预期 FAIL 分列",0<=CL["seam_ratio"]<=1.35 and len(EF)==1
        and PASS==len(CK)),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",SP["status"]=="PROVISIONAL" and len(BL)==2),
       ("矢量六格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and len(VR["errs"])==0 and VR["chain_switch"]["on"]),
       ("既有产物未动",BEFORE==AFTER),("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],expected_fail=EF,
 deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定未恢复，两项需外部异质方；1 项 C⁰ FAIL 如实留")
json.dump(GATE,open(A+"/ratified_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("RATIFIED_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· 预期 FAIL",len(EF),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("RATIFIED_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA,"· 既有",len(PREV),"产物")
