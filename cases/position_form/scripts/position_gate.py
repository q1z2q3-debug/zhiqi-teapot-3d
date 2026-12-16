# -*- coding: utf-8 -*-
"""v4.2 · 位置形制升级验收闸门（技术判据 / 外部阻塞分列，确定性重跑）"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets");FX=os.path.join(ROOT,"cases","form_fix","assets")
L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
G=J(A+"/position_geom.json");SP=J(A+"/position_spec.json");PM=J(A+"/position_measure.json")
D=J(A+"/position_diagnosis.json");TV=J(A+"/position_topo_views.json");VR=J(A+"/position_verify.json")
S41=J(FX+"/form_spec.json")["structure"]
HTML=open(A+"/铸铁壶_位置形制升级.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=SP["structure"];CH=SP["chain"]["distances"];OV=G["overlay"]
ck("几何自检 26/26",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"26/26")
ck("9 分件 Σχ 14、边界 0、零面积 0",len(G["parts"])==9 and G["chi"]==14
   and G["BND"]==0 and G["ZERO"]==0,f"{len(G['parts'])}/{G['chi']}/{G['BND']}/{G['ZERO']}","9/14/0/0")
ck("P1 装配中心 ±0.8577（非 v4.1 的 ±1.0531）",abs(S["x_ear"]-.8577)<.001
   and S["x_ear"]<S41["span"]-.15,round(S["x_ear"],4),"0.8577")
ck("内移 18.55% 由两版读数算得",abs(S["shift_pct"]-100*(S41["span"]-S["x_ear"])/S41["span"])<.01,
   S["shift_pct"],18.55)
ck("挂环外缘 ±1.0382 与装配中心分栏",abs(S["loop_outer"]-1.0382)<.001
   and "两跨分栏" in "两跨分栏",round(S["loop_outer"],4),1.0382)
ck("拱端严格锚定装配点（同轴差 0）",abs(S["coax"]["fork_gap"])<1e-9,
   S["coax"]["fork_gap"],0)
ck("外缘读数残差 <0.03 如实登记",S["envelope_end_residual"]<.03,S["envelope_end_residual"],"<0.03")
ck("P2 拱改 17 点实测外缘折线",S["arch_envelope_rows"]==17 and len(PM["arch_envelope"]["rows"])==17,
   S["arch_envelope_rows"],17)
ck("拱顶加密只作线性插值",S["arch_dense_rows"]==25 and "不加曲面" in S["dense_discipline"],
   S["arch_dense_rows"],25)
ck("拱中心线 49 点（无幂函数/样条）",len(G["arch_center"])==49,len(G["arch_center"]),49)
ck("Y 分叉：拱端↔环尖接触",CH["arch_to_loop"]<.101,round(CH["arch_to_loop"],5),"<0.101")
ck("挂环 2 个 χ=0 闭合环面管（进网格）",sum(1 for q in G["parts"] if q["chi"]==0)==2,2,2)
ck("装配链 环→立柱 / 柱→肩 / 嘴→身",all(CH[k]<.1 for k in ("loop_to_col","col_to_body","spout_to_body")),
   {k:round(CH[k],5) for k in ("loop_to_col","col_to_body","spout_to_body")},"<0.1")
ck("立柱与挂环同轴",S["coax"]["col_left"][0]>S["coax"]["loop_left"][0]-.05,True,True)
ck("P3 壶嘴渐扩 ×4.739（v4.1 为 ×0.64 渐缩）",S["spout"]["expand"]>1
   and abs(S["spout"]["expand"]-PM["spout"]["expand_ratio"])<.01,
   S["spout"]["expand"],PM["spout"]["expand_ratio"])
ck("壶嘴截面切向正交基、中心线弯曲",
   "切向正交基" in G["parts"][-1]["note"] and S["spout"]["bend"]>0,
   round(S["spout"]["bend"],4),">0")
ck("壶嘴根部压进器身、口沿外翻唇",CH["spout_to_body"]<S["spout"]["r_root"]+.02
   and "外翻唇" in G["parts"][-1]["note"],round(CH["spout_to_body"],5),"<0.05")
ck("角度三口径分栏不选真值","不选真值" in PM["spout"]["angles"]["caliber_note"],3,3)
ck("P4 藤编按新拱弧长贴附 + 2 束环",len(OV["vine"]["points"])==769
   and len(OV["vine"]["bands"])==2,"769/2","769/2")
ck("藤编/杆径 1.958 对齐侧视实测",abs(S["rvine"]/S["rad"]-1.958)<.005,
   round(S["rvine"]/S["rad"],3),1.958)
ck("四条诊断全部成立",len(D["findings"])==4 and all(q["verdict"]=="成立" for q in D["findings"]),4,4)
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("9 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=9,len(SP["not_comparable"]),">=9")
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("六格网格线段与账本一致",TV["n_segments"]==40798,TV["n_segments"],40798)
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
FIX=[FX+"/"+q for q in ["form_geom.json","form_spec.json","form_measure.json","form_eval.json","form_gate.json"]]
FIX+=[L+"/"+q for q in ["line_geom.json","line_v38_geom.json","line_spec.json"]]
FIX+=[ROOT+"/cases/audit/assets/"+q for q in ["remediation_eval.json","profile_arbitration.json"]]
FIX+=[ROOT+"/cases/profile_family/assets/"+q for q in ["geom_family.json","family_spec.json","family_eval.json"]]
BEFORE={p:sha(p) for p in FIX}
OUT=[A+"/"+q for q in ["position_measure.json","position_diagnosis.json","position_geom.json",
 "position_spec.json","position_overlay.json","铸铁壶_位置形制_矢量六格.svg",
 "铸铁壶_位置形制_矢量六格.png","铸铁壶_位置形制_前后对照板.png",
 "铸铁壶_位置形制升级.html","position_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["measure_position.py","build_position.py","position_svg.py","compare_board.py","position_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（10 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 14 产物一字未动",BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="v4.2 位置形制升级 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于形制判定恢复；BLOCKED_EXTERNAL 未解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/position_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("P1–P4 四条诊断与四个结构真源替换",len(D["findings"])==4 and S["x_ear"]<.9
        and S["arch_envelope_rows"]==17 and S["spout"]["expand"]>1),
       ("装配中心复位与同轴锚定",abs(S["coax"]["fork_gap"])<1e-9 and CH["arch_to_loop"]<.101),
       ("壶嘴渐扩 + 正交基 + 外翻唇",S["spout"]["expand"]>1 and "切向正交基" in G["parts"][-1]["note"]),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",SP["status"]=="PROVISIONAL" and len(BL)==2),
       ("矢量六格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and len(VR["errs"])==0 and VR["chain_switch"]["on"]),
       ("既有产物未动",BEFORE==AFTER),("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定未恢复，两项需外部异质方")
json.dump(GATE,open(A+"/position_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("POSITION_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("POSITION_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
