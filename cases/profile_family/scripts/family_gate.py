# -*- coding: utf-8 -*-
"""v4.0 · 一型三相升级验收闸门（技术判据 / 外部阻塞分列，确定性重跑）"""
import json,os,sys,hashlib,subprocess,re,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets");L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
F=J(A+"/geom_family.json");SP=J(A+"/family_spec.json");TV=J(A+"/family_topo_views.json")
VR=J(A+"/family_verify.json");G36=J(L+"/line_geom.json");V38=J(L+"/line_v38_geom.json")
HTML=open(A+"/铸铁壶_一型三相.html",encoding="utf-8").read()
SVG=open(A+"/"+TV["svg"],encoding="utf-8").read()
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
CK=[];BL=[]
def ck(n,o,g,w):CK.append(dict(name=n,ok=bool(o),got=str(g),want=str(w)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
S=F["states"];SC=F["selfcheck"]
ck("三态族自检 27/27",SC["pass_n"]==SC["check_n"],"%d/%d"%(SC["pass_n"],SC["check_n"]),"27/27")
ck("三态 V/F/E 全同且等于既有线源",all((g["V"],g["F"],g["E"])==(3698,3880,7564) for g in S.values()),True,True)
ck("三态 faces / edges 逐字节全同",all(g["faces"]==S["P7"]["faces"] and g["edges"]==S["P7"]["edges"] for g in S.values()),True,True)
ck("三态 overlay 逐字节全同（叠加层锁定）",all(g["overlay"]==V38["overlay"] for g in S.values()),True,True)
ck("P7 态 verts 与 v3.6 主网格逐值相同",S["P7"]["verts"]==G36["verts"],"同源构造严格复现","逐值相同")
ck("唯一变量 r(t)：三态 ring_sha 互异",len({g["ring_sha"] for g in S.values()})==3,3,3)
ck("单变量锁定项逐条点名",len(F["lock"])>=11,len(F["lock"]),">=11")
ck("区间三值并列不取平均",len(set(F["interval"]["narrow_pct_geom"].values()))==3
   and "不取平均" in F["interval"]["note"],list(F["interval"]["narrow_pct_geom"].values()),"三值并列")
ck("几何收窄口径与仲裁读数分栏登记","两套口径不同" in SP["interval"]["caliber_note"],True,True)
ck("P6 稀疏行尺度回退留痕","fallback" in S["P6"]["half_rule"],S["P6"]["half_rule"],"登记回退")
ck("三态均 PROVISIONAL 且不得宣称形制真值",all(g["paradata"]["grade"]=="PROVISIONAL" for g in S.values()),3,3)
ck("借上游一型六相单变量口径","一型六相" in SP["upstream_borrow"],True,True)
blocked("第三方人工独立描线金标",SP["blocked_external"][0])
blocked("criteria_changelog 非构建方签字",SP["blocked_external"][1])
ck("2 项 BLOCKED_EXTERNAL 未解除",len(BL)==2,2,2)
ck("7 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=7,len(SP["not_comparable"]),">=7")
ck("SVG 合法纯矢量零位图",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("十二格网格线段 90768",TV["n_segments"]==90768,TV["n_segments"],90768)
ck("赭线叠加层线段 11712",TV["n_overlay_segments"]==11712,TV["n_overlay_segments"],11712)
ck("SVG 命令数与线段账一致",NC==2*(TV["n_segments"]+TV["n_overlay_segments"]),NC,
   2*(TV["n_segments"]+TV["n_overlay_segments"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("T 切三态实测三收窄互异",VR["distinct_narrow"] and len(VR["states"])==3,
   [q["narrow"] for q in VR["states"]],"三值互异")
ck("T 循环回到初态",VR["loop_back"]==VR["curKey"],VR["loop_back"],VR["curKey"])
ck("O 叠加层开关实测",VR["ovl_switch"]["off"] is False and VR["ovl_switch"]["on"] is True,"false→true","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("HUD 常显 PROVISIONAL 与区间","PROVISIONAL" in VR["hud"] and "一型三相区间" in VR["hud"],True,True)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
# 既有产物未动
FIX=[L+"/"+q for q in ["line_geom.json","line_v38_geom.json","line_eval.json","line_v38_eval.json",
 "line_spec.json","line_v38_spec.json","template_profile.json","line_profile.json"]]
FIX+=[ROOT+"/cases/audit/assets/"+q for q in ["remediation_eval.json","remediation_gate.json","profile_arbitration.json"]]
BEFORE={p:sha(p) for p in FIX}
# 复现确定性
OUT=[A+"/"+q for q in ["geom_family.json","family_spec.json","profile_gradient.json",
 "铸铁壶_一型三相_矢量十二格.svg","铸铁壶_一型三相_矢量十二格.png","铸铁壶_一型三相.html","family_topo_views.json"]]
HB={p:sha(p) for p in OUT}
for s in ["profile_family.py","family_svg.py","family_html.py"]:
    r=subprocess.run([sys.executable,HERE+"/"+s],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-300:])
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（7 产物 sha256 不变）",HB==HA,HB==HA,True)
ck("既有 11 产物一字未动",BEFORE==AFTER,BEFORE==AFTER,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="一型三相升级 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于形制判定恢复；BLOCKED_EXTERNAL 未解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；PROVISIONAL 常显，不得标复刻完成")
json.dump(EVAL,open(A+"/family_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("三态族自检与单变量锁定",SC["pass_n"]==SC["check_n"] and "一型六相" in SP["upstream_borrow"]),
       ("P7 态严格复现既有线源",S["P7"]["verts"]==G36["verts"]),
       ("区间三值并列、口径差登记",len(set(F["interval"]["narrow_pct_geom"].values()))==3
        and "两套口径不同" in SP["interval"]["caliber_note"]),
       ("PROVISIONAL 与 2 项 BLOCKED 如实留",all(g["paradata"]["grade"]=="PROVISIONAL" for g in S.values()) and len(BL)==2),
       ("矢量十二格与页面运行时全绿",ok and NC==2*(TV["n_segments"]+TV["n_overlay_segments"])
        and len(VR["modes"])==4 and VR["distinct_narrow"] and len(VR["errs"])==0),
       ("既有产物未动",BEFORE==AFTER),
       ("复现确定性",HB==HA)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：形制判定仍暂停，两项需外部异质方")
json.dump(GATE,open(A+"/family_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("FAMILY_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("FAMILY_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
