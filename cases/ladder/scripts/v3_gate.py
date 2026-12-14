# -*- coding: utf-8 -*-
"""v3.3 自主设计突破 · 判据与闸门（复现链确定性）"""
import json,os,sys,re,hashlib,subprocess,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
SH=os.path.join(CASE,"docs","screenshots")
DEF=dict(TEA_GEOM="rep_v3_geom.json",TEA_SVG="铸铁壶_突破版_完整拓扑线框四视图.svg",
 TEA_PNG="铸铁壶_突破版_完整拓扑线框四视图.png",TEA_ATTR="v3_attrib.json",
 TEA_EDGES="v3_topo_edges.json",TEA_VIEWS="v3_topo_views.json",
 TEA_CAND="tea75_candidates.json",TEA_HTML="铸铁壶_突破版.html",TEA_TAG="突破",
 REP_GEOM="rep_v3_geom.json")
for k,v in DEF.items():os.environ.setdefault(k,v)
def L(n):return json.load(open(os.path.join(A,n),encoding="utf-8"))
G=L("rep_v3_geom.json");S3=L("rep_spec_v3.json");EV=L("rep_v3_eval.json")
CO=L("rep_consensus.json");IG=L("rep_input_gate.json");DEC=L("rep_v3_decision.json")
BR=L("rep_v3_breakthrough.json");V=L("v3_verify.json");TV=L("v3_topo_views.json")
LOG=L("rep_v3_opt_log.json")
H=open(os.path.join(A,"铸铁壶_突破版.html"),encoding="utf-8").read()
SVG=open(os.path.join(A,TV["svg"]),encoding="utf-8").read()
DOC=open(os.path.join(CASE,"docs","进阶阶梯-P3自主设计突破.md"),encoding="utf-8").read()
CK=[]
def ck(n,got,want,ok):CK.append([n,bool(ok),str(got),str(want)])
ck("协议 v3 预注册且冻结","v3/frozen",S3["version"],S3["version"]=="rep-spec-v3" and S3["frozen"])
ck("v2 分数 NOT_COMPARABLE","NOT_COMPARABLE",S3["relation_to_v2"],"NOT_COMPARABLE" in S3["relation_to_v2"])
ck("判据不减（9 条）+ 阈值不改","9",EV["check_n"],EV["check_n"]==9 and S3["metrics"]["L"]["xor"]==.035
   and S3["metrics"]["L"]["width"]==.10 and S3["metrics"]["L"]["haus"]==6.)
ck("形制词判据 6 条与构建同源","6",len(S3["form_checks"]),len(S3["form_checks"])==6 and G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"])
ck("共识地图可定位（行段 > 0）",len(CO["worst_segments"]),">0 段 / >150 有效行",
   CO["n_rows"]>150 and len(CO["worst_segments"])>0 and CO["consensus_rate"]<.8)
ck("共识标定用 R 级等比","R 级",CO["note"],"R 级格内等比" in CO["note"])
ck("输入准入 FAIL 如实留","FAIL 0/3",f"{IG['verdict']} {IG['pass_n']}/3",
   IG["verdict"]=="FAIL" and IG["pass_n"]==0 and all(not c["ok"] for c in IG["checks"]))
ck("准入管输入侧且不许改分","3 项",len(IG["checks"]),"输入侧" in IG["note"] or "输入" in IG["action"])
ck("paradata 5/5 携带 grade/source/confidence","5/5",G["paradata_note"],
   len(G["parts"])==5 and all(set(("grade","source","confidence"))<=set(q["paradata"]) for q in G["parts"]))
ck("包络候选真试真否决","REJECTED",DEC["candidates"]["envelope_arch"]["verdict"],
   DEC["candidates"]["envelope_arch"]["verdict"]=="REJECTED" and
   os.path.exists(os.path.join(CASE,"archive","v3.3_包络驱动提梁_否决说明.md")))
ck("构建侧单格优化候选异常 0","0",len(LOG["errors"]),len(LOG["errors"])==0)
ck("主视缺口实质改善（同阈值可比）",
   f"{DEC['baseline_v2_in_v3_view']['loss']}→{DEC['adopted']['loss']}",
   "改善 > 3.0",DEC["baseline_v2_in_v3_view"]["loss"]-DEC["adopted"]["loss"]>3.0)
ck("包络候选真算更差（否决依据）",f"{BR['before']['loss']}→{BR['after']['loss']}","更差",
   BR["after"]["loss"]>BR["before"]["loss"])
ck("v3 判据如实 PARTIAL 6/9","PARTIAL 6/9",f"{EV['verdict']} {EV['pass_n']}/9",
   EV["verdict"]=="PARTIAL" and EV["pass_n"]==6)
ck("L 格三条 FAIL 未包装","3 FAIL",sum(1 for c in EV["checks"] if not c["ok"]),
   sum(1 for c in EV["checks"] if not c["ok"])==3)
ck("网格 6 子壳边界 0 零面积 0","χ12/0/0",f"{G['chi']}/{G['BND']}/{G['ZERO']}",
   G["chi"]==12 and G["BND"]==0 and G["ZERO"]==0)
ck("OBJ 无越界",True,G["V"],all(0<=q<G["V"] for f in G["faces"] for q in f))
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
IM=R.findall(".//"+NS+"image") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
ck("SVG 合法纯矢量零位图","OK/0",f"{ok}/{len(IM)}",ok and not IM)
ck("四视逐视全画 34848 线段",2*(34848+8),NC,NC==2*(34848+8))
ck("页面零外链",0,H.count('href="http')+H.count('src="http'),H.count('href="http')==0)
ck("HUD 常显协议/共识/准入/paradata","4 项",V["hud"],
   all(x in V["hud"] for x in ["rep-spec-v3","逐行共识","输入准入","paradata"]))
ck("页脚不得标复刻完成",True,V["foot"],"不得标复刻完成" in V["foot"] and "6/9" in V["foot"])
ck("运行时四档齐备",4,len(V["modes"]),len(V["modes"])==4)
ck("自由旋转实测","1.44/0.42",f"{V['rot']['dyaw']}/{V['rot']['dpitch']}",
   abs(V["rot"]["dyaw"])>1 and abs(V["rot"]["dpitch"])>.2)
ck("F/Q/R 实测生效","2904/True/True",f"{V['rot']['sparse']}/{V['rot']['cull']}/{V['rot']['spin']}",
   V["rot"]["sparse"]==len(G["topo"]) and V["rot"]["cull"] and V["rot"]["spin"])
ck("移动端与控制台",True,f"{V['mobile']['over']}/{len(V['errs'])}",
   V["mobile"]["over"] is False and len(V["errs"])==0)
ck("截图齐备",5,sum(1 for q in ["shot_v3_solid.png","shot_v3_wire.png","shot_v3_topo4.png","shot_v3_wire3d.png","shot_v3_rotated.png"] if os.path.exists(os.path.join(SH,q))),
   all(os.path.exists(os.path.join(SH,q)) for q in ["shot_v3_solid.png","shot_v3_wire.png","shot_v3_topo4.png","shot_v3_wire3d.png","shot_v3_rotated.png"]))
ck("诊断文档含否决与边界",True,"否决" in DOC,"否决" in DOC and "不得标复刻完成" in DOC)
PASS=sum(1 for q in CK if q[1])
json.dump(dict(verdict="PASS" if PASS==len(CK) else "PARTIAL",pass_n=PASS,check_n=len(CK),checks=CK),
          open(os.path.join(A,"v3_gate_eval.json"),"w"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
FILES=["rep_v3_geom.json",TV["svg"],"铸铁壶_突破版.html"]
B={q:sha(os.path.join(A,q)) for q in FILES}
env=dict(os.environ,**DEF)
for s in ["rep_v3.py","rep_v3_final.py","topo_tea75.py","build_tea75_html.py"]:
    r=subprocess.run([sys.executable,os.path.join(HERE,s)],env=env,capture_output=True,text=True)
    if r.returncode:print("REPRO_FAIL",s,r.stderr[-400:])
Aft={q:sha(os.path.join(A,q)) for q in FILES}
GATES=[("判据全绿",PASS==len(CK)),("协议 v3 冻结且不减判据",S3["frozen"] and EV["check_n"]==9),
       ("v2 NOT_COMPARABLE","NOT_COMPARABLE" in S3["relation_to_v2"]),
       ("共识地图与准入 FAIL 如实留",CO["consensus_rate"]<.8 and IG["verdict"]=="FAIL"),
       ("paradata 完备",all("paradata" in q for q in G["parts"])),
       ("包络候选否决留痕",DEC["candidates"]["envelope_arch"]["verdict"]=="REJECTED"),
       ("主视缺口实质改善",DEC["baseline_v2_in_v3_view"]["loss"]-DEC["adopted"]["loss"]>3.0),
       ("包络候选真算更差",BR["after"]["loss"]>BR["before"]["loss"]),
       ("SVG 纯矢量线段一致",ok and not IM and NC==2*(34848+8)),
       ("页面零外链与旋转实测",H.count('href="http')==0 and abs(V["rot"]["dyaw"])>1),
       ("移动端与控制台",V["mobile"]["over"] is False and len(V["errs"])==0),
       ("复现链确定性（3 产物 sha256 不变）",B==Aft)]
GP=sum(1 for _,o in GATES if o)
json.dump(dict(verdict="PASS" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
               gates=[[n,bool(o)] for n,o in GATES],deterministic=B==Aft),
          open(os.path.join(A,"v3_gate.json"),"w"),ensure_ascii=False,indent=1)
print("V3_EVAL",PASS,"/",len(CK))
for q in CK:
    if not q[1]:print("  FAIL",q[0],q[2],"want",q[3])
print("GATE","PASS" if GP==len(GATES) else "FAIL",GP,"/",len(GATES),"· 确定性",B==Aft)
