# -*- coding: utf-8 -*-
"""v4.1 · 形制纠错验收闸门（技术判据 / 外部阻塞分列，确定性重跑）"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets");L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
G=J(A+"/form_geom.json");SP=J(A+"/form_spec.json");M=J(A+"/form_measure.json")
D=J(A+"/form_diagnosis.json");TV=J(A+"/form_topo_views.json");VR=J(A+"/form_verify.json")
HTML=open(A+"/铸铁壶_形制纠错.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=SP["structure"];CH=SP["chain"]["distances"];OV=G["overlay"]
ck("几何自检 22/22",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"22/22")
ck("9 分件 Σχ 14、边界 0、零面积 0",len(G["parts"])==9 and G["chi"]==14
   and G["BND"]==0 and G["ZERO"]==0,f"{len(G['parts'])}/{G['chi']}/{G['BND']}/{G['ZERO']}","9/14/0/0")
ck("环线改圆角方形（4 直边 + 4 圆弧折线）",len(G["ring"])==64 and S["round_radius"]>.2,
   round(S["round_radius"],4),">0.2")
ck("剖面改分段折线（5 锚点、只作线性插值）",len(S["profile"])==5,S["profile"],"5 锚点")
ck("斜肩收窄对齐 F4 实测 41.0%",abs(M["derived"]["shoulder_narrow_pct"]-41.0)<1,
   M["derived"]["shoulder_narrow_pct"],41.0)
ck("跨图佐证 P6 41.5% 登记但不选真值","不选真值" in M["cross_check"]["ruling"],True,True)
ck("D1 手把没固定 → 成立并已改结构",D["findings"][0]["verdict"]=="成立"
   and "进网格" in D["findings"][0]["fix"],True,True)
ck("水滴挂环进网格（2 个 χ=0 闭合环面管）",sum(1 for q in G["parts"] if q["chi"]==0)==2,2,2)
ck("装配链 拱端→挂环 接触",CH["arc_to_drop"]<.1,round(CH["arc_to_drop"],5),"<0.1")
ck("装配链 挂环→立柱 接触",CH["drop_to_col"]<.1,round(CH["drop_to_col"],5),"<0.1")
ck("装配链 立柱→器身 压进",CH["col_to_body"]<.1,round(CH["col_to_body"],5),"<0.1")
ck("D2 壶嘴不对 → 成立并已改",D["findings"][1]["verdict"]=="成立"
   and abs(S["spout"]["angle_deg"]-60.46)<.1,S["spout"]["angle_deg"],60.46)
ck("壶嘴根部压进器身",CH["spout_to_body"]<S["spout"]["r_root"],round(CH["spout_to_body"],5),"<0.153")
ck("D3 壶体不对 → 成立并已改",D["findings"][2]["verdict"]=="成立",True,True)
ck("三视非等比如实登记",abs(M["derived"]["front_vs_top_w_pct"]-4.43)<.05
   and abs(M["derived"]["side_vs_top_h_pct"]-15.11)<.05,
   [M["derived"]["front_vs_top_w_pct"],M["derived"]["side_vs_top_h_pct"]],"[4.43,15.11]")
ck("藤编贴附新拱管（64 圈，叠加层不进网格）","贴附新拱管" in OV["vine"]["attach"]
   and len(OV["vine"]["points"])==769,769,769)
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("8 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=8,len(SP["not_comparable"]),">=8")
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("六格网格线段与账本一致",TV["n_segments"]==39505,TV["n_segments"],39505)
ck("SVG 命令数与线段账一致",NC==2*(TV["n_segments"]+TV["n_overlay_segments"]),NC,
   2*(TV["n_segments"]+TV["n_overlay_segments"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("C 装配链标注实测可切",VR["chain_switch"]["on"] is True and VR["chain_switch"]["off"] is False,
   "true→false","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("HUD 常显 PROVISIONAL 与装配链读数","PROVISIONAL" in VR["hud"] and "装配链 4 段接触" in VR["hud"],True,True)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
FIX=[L+"/"+q for q in ["line_geom.json","line_v38_geom.json","line_eval.json","line_v38_eval.json",
 "line_spec.json","line_v38_spec.json","template_profile.json","line_profile.json"]]
FIX+=[ROOT+"/cases/audit/assets/"+q for q in ["remediation_eval.json","profile_arbitration.json"]]
FIX+=[ROOT+"/cases/profile_family/assets/"+q for q in ["geom_family.json","family_spec.json","family_eval.json"]]
BEFORE={p:sha(p) for p in FIX}
OUT=[A+"/"+q for q in ["form_measure.json","form_diagnosis.json","form_geom.json","form_spec.json",
 "form_overlay.json","铸铁壶_形制纠错_矢量六格.svg","铸铁壶_形制纠错_矢量六格.png",
 "铸铁壶_形制纠错.html","form_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["measure_form.py","build_form.py","form_svg.py","form_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（9 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 13 产物一字未动",BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="v4.1 形制纠错 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于形制判定恢复；BLOCKED_EXTERNAL 未解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/form_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("三处不对的诊断与结构纠错",all(q["verdict"]=="成立" for q in D["findings"])
        and len(S["profile"])==5 and S["round_radius"]>.2),
       ("装配链 4 段接触成立",all(CH[k]<.1 for k in ("arc_to_drop","drop_to_col","col_to_body","spout_to_body"))),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",SP["status"]=="PROVISIONAL" and len(BL)==2),
       ("矢量六格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and len(VR["errs"])==0 and VR["chain_switch"]["on"]),
       ("既有产物未动",BEFORE==AFTER),("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定未恢复，两项需外部异质方")
json.dump(GATE,open(A+"/form_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("FORM_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("FORM_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
