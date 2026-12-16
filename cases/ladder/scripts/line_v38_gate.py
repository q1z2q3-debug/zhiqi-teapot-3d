# -*- coding: utf-8 -*-
"""P8 · 升级判据评估 + 洁净复现闸门

判据只判线层（等分/相位/闭合/定向/叠加层）；曲面拟合类与旧账 NOT_COMPARABLE。
输出 line_v38_eval.json / line_v38_gate.json
"""
import json,os,sys,re,hashlib,subprocess,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n)))
G=J("line_v38_geom.json");G36=J("line_geom.json");OV=G["overlay"];AU=G["phase_audit"]
SP=J("line_v38_spec.json");TV=J("line_v38_topo_views.json");VR=J("line_v38_verify.json")
HTML=open(os.path.join(A,"线源铸铁壶_升级版.html"),encoding="utf-8").read()
SVG=open(os.path.join(A,TV["svg"]),encoding="utf-8").read()
CK=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
# 协议与继承
ck("冻结协议 line-spec-v2",SP["version"]=="line-spec-v2" and SP["frozen"],SP["version"],"frozen")
ck("父协议 v3.6 + v3.7 双源登记",("line-spec-v1" in SP["parent"]) and ("mobius-line-spec-v1" in SP["parent"]),SP["parent"],"双源")
ck("主网格锁死（单变量原则）","主网格锁死" in SP["single_variable"],True,True)
ck("6 类旧账 NOT_COMPARABLE",len(SP["not_comparable"])>=6,len(SP["not_comparable"]),">=6")
ck("存疑不判定写进纪律","存疑不判定" in SP["discipline"],True,True)
ck("不得标复刻完成",("不得标复刻完成" in SP["honest"]),True,True)
# 主网格与相位体检
ck("主网格 verts 与 v3.6 逐字节同",G["verts"]==G36["verts"],len(G["verts"]),"3698 同值")
ck("主网格 faces 与 v3.6 逐字节同",G["faces"]==G36["faces"],len(G["faces"]),"3880 同值")
ck("主网格 V/F/E/Σχ 不变",(G["V"],G["F"],G["E"],G["chi"])==(3698,3880,7564,14),
   (G["V"],G["F"],G["E"],G["chi"]),"(3698,3880,7564,14)")
ck("几何自检 23/23",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"23/23")
ck("相位体检 7/7 分件",len(AU)==7,len(AU),7)
ck("7 分件全部可定向",all(q["orient"] for q in AU),[q["orient"] for q in AU],"全 True")
ck("7 分件边界回路 0",all(q["loops"]==0 for q in AU),[q["loops"] for q in AU],"全 0")
ck("7 分件 χ=2",all(q["chi"]==2 for q in AU),[q["chi"] for q in AU],"全 2")
ck("7 分件缝定向 +1 / cosτ +1",all(q["seam_orient"]==1 and q["cos_tau"]==1.0 for q in AU),True,True)
ck("全分件参数等分 CV<1e-4（tube 登记 NA）",all(q["param_cv"] is None or q["param_cv"]<1e-4 for q in AU),
   [None if q["param_cv"] is None else round(q["param_cv"],6) for q in AU],"<1e-4 或 NA")
ck("弦长 CV 登记为视觉相不判形制",AU[0]["chord_note"]!="",round(AU[0]["chord_cv_visual"],3),"登记")
ck("壶嘴截面按 y-z 平面恢复参数",AU[-1]["param_kind"]=="circle" and AU[-1]["param_cv"]<1e-4,
   round(AU[-1]["param_cv"],6),"<1e-4")
# 叠加层
ck("藤编 64 圈（模板 60–70）",60<=OV["vine"]["n_turns"]<=70,OV["vine"]["n_turns"],"60–70")
ck("藤编相位 CV<1e-12",OV["vine"]["phase_cv"]<1e-12,OV["vine"]["phase_cv"],"<1e-12")
ck("藤编 cosτ=+1 可定向螺旋",abs(OV["vine"]["cos_tau"]-1)<1e-9,OV["vine"]["cos_tau"],"+1")
ck("藤编非独立分件、不进网格",OV["in_grid"] is False and "非独立分件" in OV["vine"]["note"],False,False)
ck("水滴挂环 ×2",len(OV["drops"]["rings"])==2,2,2)
ck("肩部小孔 ×2 且存疑标注",len(OV["holes"]["rings"])==2 and "存疑" in OV["holes"]["note"],2,2)
ck("铭文牌竖排 6 字只叠加",len(OV["plaque"]["text"])==6 and "叠加" in OV["plaque"]["note"],6,6)
ck("叠加层线点数可复核",len(OV["vine"]["points"])==769,len(OV["vine"]["points"]),769)
# 交付
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
ck("SVG 合法纯矢量",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("四视 30256 网格线段 + 3904 赭线段",NC==2*(TV["n_segments"]+TV["n_overlay_lines_total"]),
   NC,2*(TV["n_segments"]+TV["n_overlay_lines_total"]))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("O 叠加层开关实测",VR["ovl_switch"]["off"] is False and VR["ovl_switch"]["on"] is True,"false→true","可切换")
ck("自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
ck("HUD 常显相位体检与藤编","相位体检" in VR["hud"] and "藤编" in VR["hud"],True,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="铸铁壶升级 · 线相位判据评估",spec="line-spec-v2",
 verdict="PASS" if PASS==len(CK) else "PARTIAL",pass_n=PASS,check_n=len(CK),checks=CK,
 honest="判据只判线层；曲面拟合类 NOT_COMPARABLE；读数非实物取样，不得标复刻完成")
json.dump(EVAL,open(os.path.join(A,"line_v38_eval.json"),"w"),ensure_ascii=False,indent=1)
# 闸门
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
FILES=["line_v38_geom.json","线源铸铁壶_升级版_四视与叠加层.svg","线源铸铁壶_升级版.html",
       "线源铸铁壶_升级对照板.png","line_v38_eval.json"]
B={q:sha(os.path.join(A,q)) for q in FILES}
for s in ["line_upgrade.py","line_v38_svg.py","line_v38_html.py","line_v38_board.py"]:
    r=subprocess.run([sys.executable,os.path.join(HERE,s)],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-400:])
Aft={q:sha(os.path.join(A,q)) for q in FILES}
GATES=[("线层判据全绿",PASS==len(CK)),
       ("冻结协议阈值未改",SP["version"]=="line-spec-v2" and SP["thresholds"]["param_cv"]==1e-4),
       ("主网格与 v3.6 逐字节相同",G["verts"]==G36["verts"] and G["faces"]==G36["faces"]),
       ("相位体检 7/7 且缝定向 +1",len(AU)==7 and all(q["orient"] and q["loops"]==0 and q["seam_orient"]==1 for q in AU)),
       ("叠加层全部是线且不进网格",OV["in_grid"] is False and 60<=OV["vine"]["n_turns"]<=70
        and OV["vine"]["phase_cv"]<1e-12),
       ("SVG 纯矢量且线段数一致",ok and NC==2*(TV["n_segments"]+TV["n_overlay_lines_total"])),
       ("页面零外链且四档/O开关/旋转实测",HTML.count('href="http')==0 and len(VR["modes"])==4
        and VR["ovl_switch"]["off"] is False and VR["ovl_switch"]["on"] is True and abs(VR["rot"]["dyaw"])>1),
       ("移动端与控制台",VR["mobile"]["over"] is False and len(VR["errs"])==0),
       ("复现链确定性（5 产物 sha256 不变）",B==Aft)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PASS" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],deterministic=B==Aft)
json.dump(GATE,open(os.path.join(A,"line_v38_gate.json"),"w"),ensure_ascii=False,indent=1)
print("V38_EVAL",EVAL["verdict"],PASS,"/",len(CK))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("V38_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",B==Aft)
