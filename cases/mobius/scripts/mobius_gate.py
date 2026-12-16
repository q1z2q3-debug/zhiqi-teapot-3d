# -*- coding: utf-8 -*-
"""莫比乌斯三态 · 判据评估 + 洁净复现闸门

判据只判线层相位；曲面拟合类、边界=0 旧尺子、其他账本 NOT_COMPARABLE。
输出 mobius_eval.json / mobius_gate.json
"""
import json,os,sys,re,hashlib,subprocess,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n)))
G=J("mobius_geom.json");SP=J("mobius_spec.json");TV=J("mobius_topo_views.json")
VR=J("mobius_verify.json");MX=J("mobius_matrix.json")
ST=G["states"]
HTML=open(os.path.join(A,"莫比乌斯三态.html"),encoding="utf-8").read()
SVG=open(os.path.join(A,TV["svg"]),encoding="utf-8").read()
CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
# --- 证据与协议 ---
ck("冻结协议 mobius-line-spec-v1",SP["version"]=="mobius-line-spec-v1" and SP["frozen"],SP["version"],"frozen")
ck("单变量只动 τ","只动 twist τ" in SP["single_variable"],SP["single_variable"][:26],"只动 twist τ")
ck("不规则同为线的多样变化","线的多样变化" in SP["claim"],True,True)
ck("5 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=5,len(SP["not_comparable"]),">=5")
ck("τ 为程序给定、非图像反推","非图像反推" in SP["honest"],True,True)
# --- 线层判据 ---
ck("几何自检 19/19",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"19/19")
ck("三态 V/E/F/χ 全同",len({(s["V"],s["F"],s["E"],s["chi"]) for s in ST})==1,
   [(s["V"],s["F"],s["E"],s["chi"]) for s in ST],"1 组")
ck("三态边界边数全同（旧尺子分不出）",len({s["BND"] for s in ST})==1,[s["BND"] for s in ST],"同值")
ck("边界回路 2/1/2",[s["loops"] for s in ST]==[2,1,2],[s["loops"] for s in ST],"[2,1,2]")
ck("莫比乌斯单回路长 2M",ST[1]["loop_sizes"]==[2*G["M"]],ST[1]["loop_sizes"],[2*G["M"]])
ck("可定向性 是/否/是",[s["orient"] for s in ST]==[True,False,True],[s["orient"] for s in ST],"[T,F,T]")
ck("相位单值 +1/−1/+1",[round(s["cos_tau"]) for s in ST]==[1,-1,1],[round(s["cos_tau"]) for s in ST],"[1,-1,1]")
ck("缝定向 +1/−1/+1",[s["seam_orient"] for s in ST]==[1,-1,1],[s["seam_orient"] for s in ST],"[1,-1,1]")
ck("三态缝闭合残差≈0（闭合判据分不出态）",all(s["seam_res"]<SP["thresholds"]["seam"] for s in ST),
   [s["seam_res"] for s in ST],"≈0")
ck("三态扭转均匀 CV≈0",all(s["twist_cv"]<1e-12 for s in ST),[s["twist_cv"] for s in ST],"≈0")
ck("三态等分 CV≈0",all(s["eq_cv"]<1e-12 for s in ST),[s["eq_cv"] for s in ST],"≈0")
ck("三态零面积 0 / 四边面 100%",all(s["ZERO"]==0 and s["quad"]==1.0 for s in ST),True,True)
ck("三态 OBJ 无越界",all(0<=q<s["V"] for s in ST for fa in s["faces"] for q in fa),True,True)
ck("线网密度越过视觉圆阈值",G["M"]>=SP["thresholds"]["vis_n"],G["M"],">=35.1")
ck("裁决矩阵：6 项全同 / 5 项分态",
   sum(1 for q in MX["matrix"] if not q["discriminates"])==6 and sum(1 for q in MX["matrix"] if q["discriminates"])==5,
   "%d/%d"%(sum(1 for q in MX["matrix"] if not q["discriminates"]),sum(1 for q in MX["matrix"] if q["discriminates"])),
   "6/5")
# --- 交付 ---
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
ck("SVG 合法纯矢量十二格",ok and not R.findall(".//"+NS+"image") and len(PS)==60,f"{ok}/{len(PS)}","OK/60")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("十二格 13056 线段",NC==2*TV["n_segments"],NC,2*TV["n_segments"])
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("T 键三态实测",len(VR["tstates"])==3,[q["name"] for q in VR["tstates"]],3)
ck("拖拽自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
ck("HUD 常显真源＝线与分态判据","真源＝线" in VR["hud"] and "边界回路" in VR["hud"],True,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="线的相位能力测试 · 判据评估",spec="mobius-line-spec-v1",
 verdict="PASS" if PASS==len(CK) else "PARTIAL",pass_n=PASS,check_n=len(CK),checks=CK,
 honest="判据只判线层相位；曲面拟合类 NOT_COMPARABLE；τ 为程序给定，非图像反推，不得标复刻完成")
json.dump(EVAL,open(os.path.join(A,"mobius_eval.json"),"w"),ensure_ascii=False,indent=1)
# --- 闸门：洁净复现确定性 ---
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
FILES=["mobius_geom.json","莫比乌斯三态_矢量拓扑十二格.svg","莫比乌斯三态.html",
       "莫比乌斯三态_裁决板.png","mobius_matrix.json"]
B={q:sha(os.path.join(A,q)) for q in FILES}
for s in ["mobius_line.py","mobius_topo_svg.py","mobius_html.py","mobius_board.py"]:
    r=subprocess.run([sys.executable,os.path.join(HERE,s)],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-400:])
Aft={q:sha(os.path.join(A,q)) for q in FILES}
GATES=[("线层判据全绿",PASS==len(CK)),
       ("冻结协议阈值未改",SP["version"]=="mobius-line-spec-v1" and SP["thresholds"]["seam"]==1e-9),
       ("单变量只动 τ","只动 twist τ" in SP["single_variable"]),
       ("旧尺子三态全同（尺子体检成立）",len({(s["V"],s["F"],s["E"],s["chi"],s["BND"]) for s in ST})==1),
       ("分态判据 4 类齐备",[s["loops"] for s in ST]==[2,1,2] and [s["orient"] for s in ST]==[True,False,True]
        and [s["seam_orient"] for s in ST]==[1,-1,1]),
       ("SVG 纯矢量且线段一致",ok and NC==2*TV["n_segments"]),
       ("页面零外链且三态旋转实测",HTML.count('href="http')==0 and len(VR["tstates"])==3 and abs(VR["rot"]["dyaw"])>1),
       ("移动端与控制台",VR["mobile"]["over"] is False and len(VR["errs"])==0),
       ("复现链确定性（5 产物 sha256 不变）",B==Aft)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PASS" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],deterministic=B==Aft)
json.dump(GATE,open(os.path.join(A,"mobius_gate.json"),"w"),ensure_ascii=False,indent=1)
print("MOBIUS_EVAL",EVAL["verdict"],PASS,"/",len(CK))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("MOBIUS_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",B==Aft)
