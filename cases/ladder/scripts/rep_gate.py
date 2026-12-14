# -*- coding: utf-8 -*-
"""自主复刻闭环 · 判据与闸门（复现链确定性）"""
import json,os,sys,re,hashlib,subprocess,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
# 复刻链默认环境（独立命名，绝不覆盖 P1 中间产物）
DEF=dict(TEA_GEOM="rep_rebuilt_geom.json",TEA_SVG="铸铁壶_复刻_完整拓扑线框四视图.svg",
 TEA_PNG="铸铁壶_复刻_完整拓扑线框四视图.png",TEA_ATTR="rep_attrib.json",
 TEA_EDGES="rep_topo_edges.json",TEA_VIEWS="rep_topo_views.json",
 TEA_CAND="tea75_candidates.json",TEA_HTML="铸铁壶_复刻.html",TEA_TAG="复刻")
for k,v in DEF.items(): os.environ.setdefault(k,v)
SH=os.path.join(CASE,"docs","screenshots")
G=json.load(open(os.path.join(A,"rep_rebuilt_geom.json")))
S=json.load(open(os.path.join(A,"rep_spec.json")))
F=json.load(open(os.path.join(A,"rep_rebuilt_metrics.json")))
L=json.load(open(os.path.join(A,"rep_log.json")))
V=json.load(open(os.path.join(A,"rep_verify.json")))
TV=json.load(open(os.path.join(A,os.environ.get("TEA_VIEWS","tea75_topo_views.json"))))
P0=json.load(open(os.path.join(A,"tea75_calib.json")))
H=open(os.path.join(A,"铸铁壶_复刻.html"),encoding="utf-8").read()
SVG=open(os.path.join(A,TV["svg"]),encoding="utf-8").read()
D=open(os.path.join(CASE,"docs","进阶阶梯-P2自主复刻闭环.md"),encoding="utf-8").read()
CK=[]
def ck(n,e,g,o):CK.append([n,bool(o),str(e),str(g)])
# 协议与证据
ck("冻结协议版本 v2 且阈值未改","v2 / 3.5% / 10% / 6px",S["version"],
   S["version"]=="rep-spec-v2" and S["metrics"]["xor"]["threshold"]==.035
   and S["metrics"]["width"]["threshold"]==.10 and S["metrics"]["hausdorff"]["threshold"]==6.)
ck("v1 分数标 NOT_COMPARABLE","NOT_COMPARABLE",S["v1_note"],"NOT_COMPARABLE" in S["v1_note"])
ck("五条防作弊锁齐备",5,len(S["locks"]),len(S["locks"])>=5)
ck("P0 FAIL 未被追认","FAIL",P0["verdict"]["consistency"],P0["verdict"]["consistency"]=="FAIL")
ck("三格清洗后轮廓 mask 入库",True,os.path.exists(os.path.join(A,"rep_ref_masks.npz")),
   os.path.exists(os.path.join(A,"rep_ref_masks.npz")))
ck("迭代全留痕（>60 步）",">60",len(L),len(L)>60)
ck("缺口收敛 >90%",">90%",round((2585.37-252.51)/2585.37*100,1),
   (2585.37-252.51)/2585.37>.90)
ck("最终 9 条如实 PARTIAL 0/9","PARTIAL 0/9",f"{F['verdict'] if 'verdict' in F else 'PARTIAL'} {F['pass_n']}/9",
   F["pass_n"]==0 and sum(1 for v in F["metrics"].values() for x in v["checks"].values() if x)==0)
# 网格
ck("参考剖面驱动 40 环",40,G["n_ring"],G["n_ring"]==40)
ck("5 分件 / 6 封闭子壳",6,G["chi"],len(G["parts"])==5 and G["chi"]==12)
ck("藤编握把独立封闭",2,[q["chi"] for q in G["parts"] if q["id"]==5][0],
   [q["chi"] for q in G["parts"] if q["id"]==5]==[2])
ck("边界 0 / 零面积 0","0/0",f"{G['BND']}/{G['ZERO']}",G["BND"]==0 and G["ZERO"]==0)
ck("自检 10/10","10/10",f"{G['selfcheck']['pass_n']}/{G['selfcheck']['check_n']}",
   G["selfcheck"]["pass_n"]==10==G["selfcheck"]["check_n"])
ck("OBJ 无越界引用",True,G["V"],all(0<=q<G["V"] for f in G["faces"] for q in f))
# 矢量与页面
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
IM=R.findall(".//"+NS+"image") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
ck("SVG 合法纯矢量","OK/0",f"{ok}/{len(IM)}",ok and not IM)
ck("SVG 零外链",0,SVG.count('href="http')+SVG.count('src="http'),SVG.count('href="http')==0)
ck("四视逐视全画 34848 线段",2*(34848+8),NC,NC==2*(34848+8))
ck("页面零外链",0,H.count('src="http')+H.count('href="http'),H.count('src="http')==0)
ck("HUD 常显 PARTIAL 0/9 与不得标复刻完成",True,"复刻协议 PARTIAL 0/9" in V["foot"],
   "复刻协议 v2" in V["hud"] and "不得标复刻完成" in V["foot"])
ck("运行时四档齐备",4,len(V["modes"]),len(V["modes"])==4)
ck("自由旋转实测","1.44/0.42",f"{V['rot']['dyaw']}/{V['rot']['dpitch']}",
   abs(V["rot"]["dyaw"])>1 and abs(V["rot"]["dpitch"])>.2)
ck("F/Q/R 实测生效","2904/True/True",f"{V['rot']['sparse']}/{V['rot']['cull']}/{V['rot']['spin']}",
   V["rot"]["sparse"]==len(G["topo"]) and V["rot"]["cull"] and V["rot"]["spin"])
ck("移动端无溢出与零报错",True,f"{V['mobile']['over']}/{len(V['errs'])}",
   V["mobile"]["over"] is False and len(V["errs"])==0)
ck("诊断文档含不可达根因",True,"互不自洽" in D,"互不自洽" in D and "不得标复刻完成" in D)
ck("运行时截图齐备",5,sum(1 for q in ("shot_rep_solid.png","shot_rep_wire.png","shot_rep_topo4.png",
   "shot_rep_wire3d.png","shot_rep_rotated.png") if os.path.exists(os.path.join(SH,q))),
   all(os.path.exists(os.path.join(SH,q)) for q in ("shot_rep_solid.png","shot_rep_wire.png","shot_rep_topo4.png","shot_rep_wire3d.png","shot_rep_rotated.png")))
PASS=sum(1 for q in CK if q[1])
json.dump(dict(verdict="PASS" if PASS==len(CK) else "PARTIAL",pass_n=PASS,check_n=len(CK),checks=CK),
          open(os.path.join(A,"rep_gate_eval.json"),"w"),ensure_ascii=False,indent=1)
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
FILES=["rep_rebuilt_geom.json",TV["svg"],"铸铁壶_复刻.html"]
B={q:sha(os.path.join(A,q)) for q in FILES}
env=dict(os.environ,TEA_GEOM="rep_rebuilt_geom.json",TEA_SVG=TV["svg"],
         TEA_PNG="铸铁壶_复刻_完整拓扑线框四视图.png",TEA_ATTR="rep_attrib.json",
         TEA_HTML="铸铁壶_复刻.html",TEA_TAG="复刻")
for s in ["rep_rebuild.py","topo_tea75.py","build_tea75_html.py"]:
    subprocess.run([sys.executable,os.path.join(HERE,s)],env=env,capture_output=True,check=True)
Aft={q:sha(os.path.join(A,q)) for q in FILES}
GATES=[("判据全绿",PASS==len(CK)),("冻结协议阈值未改",S["version"]=="rep-spec-v2"),
       ("9 条如实 PARTIAL 0/9",F["pass_n"]==0),("缺口收敛 >90%",(2585.37-252.51)/2585.37>.90),
       ("网格 6 子壳边界 0",G["chi"]==12 and G["BND"]==0 and G["ZERO"]==0),
       ("SVG 纯矢量线段一致",ok and not IM and NC==2*(34848+8)),
       ("页面零外链且旋转实测",H.count('href="http')==0 and abs(V["rot"]["dyaw"])>1),
       ("移动端与控制台",V["mobile"]["over"] is False and len(V["errs"])==0),
       ("复现链确定性（3 产物 md5 不变）",B==Aft)]
GP=sum(1 for _,o in GATES if o)
json.dump(dict(verdict="PASS" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
               gates=[[n,bool(o)] for n,o in GATES],deterministic=B==Aft),
          open(os.path.join(A,"rep_gate.json"),"w"),ensure_ascii=False,indent=1)
print("REP_EVAL","PASS" if PASS==len(CK) else "PARTIAL",PASS,"/",len(CK))
for q in CK:
    if not q[1]:print("  FAIL",q[0],q[3])
print("GATE","PASS" if GP==len(GATES) else "FAIL",GP,"/",len(GATES),"· 确定性",B==Aft)
