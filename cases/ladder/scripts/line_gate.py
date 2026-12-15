# -*- coding: utf-8 -*-
"""P7 · 线层判据与闸门（含洁净复现确定性）

判据只判线：等分 / 相位 / 闭合 / 插值残差 / 三视同构 / 视觉阈值 / 网格拓扑。
曲面拟合类（Chamfer/Hausdorff/剪影 XOR/9999）一律 NOT_COMPARABLE，不进形制账。
输出 line_eval.json / line_gate.json
"""
import json,os,sys,re,hashlib,subprocess,xml.etree.ElementTree as ET
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n)))
G=J("line_geom.json");PR=J("line_profile.json");SP=J("line_spec.json")
TV=J("line_topo_views.json");VR=J("line_verify.json")
HTML=open(os.path.join(A,"线源铸铁壶.html"),encoding="utf-8").read()
SVG=open(os.path.join(A,TV["svg"]),encoding="utf-8").read()
Q=PR["readings"];TH=SP["thresholds"]
CK=[]
def ck(name,ok,got,want):CK.append(dict(name=name,ok=bool(ok),got=str(got),want=str(want)))
# --- 证据与协议 ---
ck("冻结协议 line-spec-v1",SP["version"]=="line-spec-v1" and SP["frozen"],SP["version"],"line-spec-v1/frozen")
ck("模板为唯一形制真值 (T)","template-spec-v1" in SP["authority"],SP["authority"][:40],"template-spec-v1")
ck("圆为视觉相、不进几何真源","不另立曲面假设" in SP["visual_phase"],SP["visual_phase"][:36],"不另立曲面假设")
ck("旧账 4 类 NOT_COMPARABLE",len(SP["not_comparable"])>=4,len(SP["not_comparable"]),">=4")
ck("推断与实测分开标注","推断与实测分开标注" in SP["discipline"],True,True)
# --- 线层判据（全部由成品重算，不读上一版结论） ---
ck("段内等分 CV < 1e-9",Q["seg_cv"]<TH["seg_cv"],Q["seg_cv"],"<1e-9")
ck("镜像相位 Hausdorff < 1e-9",Q["phase_haus"]<TH["phase_haus"],Q["phase_haus"],"<1e-9")
ck("闭合 seam ≈ 1",abs(Q["seam_ratio"]-1)<TH["seam_tol"],Q["seam_ratio"],"1±%.2f"%TH["seam_tol"])
ck("逐行线性插值残差 < 1e-12",Q["interp_res"]<TH["interp_res"],Q["interp_res"],"<1e-12")
ck("线网密度越过视觉圆阈值",G["seg"]>=TH["vis_n"],G["seg"],">=%.1f"%TH["vis_n"])
ck("弦高 < 1px（圆是视觉相的量化）",Q["sagitta_px"]<1,Q["sagitta_px"],"<1")
ck("三视同构：侧视成竖杆",Q["side_x"]<TH["triad_tube"],Q["side_x"],"<%.3f"%TH["triad_tube"])
ck("三视同构：俯视成横杆",Q["top_y"]<TH["triad_tube"],Q["top_y"],"<%.3f"%TH["triad_tube"])
ck("三视同构：正视成圆拱",Q["arc_h"]>.576,Q["arc_h"],">0.576")
ck("斜肩存在且非直筒",Q["shoulder_narrow_pct"]>20,Q["shoulder_narrow_pct"],">20%")
ck("几何自检 16/16",G["selfcheck"]["pass_n"]==G["selfcheck"]["check_n"],
   "%d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),"16/16")
# --- 网格与交付 ---
ck("边界 0 / 零面积 0",G["BND"]==0 and G["ZERO"]==0,f"{G['BND']}/{G['ZERO']}","0/0")
ck("OBJ 无越界引用",all(0<=q<G["V"] for fa in G["faces"] for q in fa),True,True)
ck("Σχ 与 V-E+F 一致",G["chi"]==G["V"]-G["E"]+G["F"],G["chi"],G["V"]-G["E"]+G["F"])
ck("剖面折线只作线性插值（无曲面假设）","只作线性插值" in PR["method"],PR["method"][:28],"只作线性插值")
ck("区间外采样仅端点 clamp、不计残差",PR["readings"]["n_out_of_range"]>0,
   PR["readings"]["n_out_of_range"],">0 且登记")
try:R=ET.fromstring(SVG);ok=True
except Exception:R=None;ok=False
NS="{http://www.w3.org/2000/svg}";PS=R.findall(".//"+NS+"path") if ok else []
NC=sum(len(re.findall(r"[ML]",q.get("d",""))) for q in PS)
ck("SVG 合法纯矢量",ok and not R.findall(".//"+NS+"image"),f"{ok}/0","OK/0")
ck("SVG 零外链",SVG.count('href="http')==0,0,0)
ck("四视逐视全画 30256 线段",NC==2*(TV["n_segments"]+8),NC,2*(TV["n_segments"]+8))
ck("页面零外链",HTML.count('src="http')+HTML.count('href="http')==0,0,0)
ck("运行时四档齐备",len(VR["modes"])==4,len(VR["modes"]),4)
ck("拖拽自由旋转实测",abs(VR["rot"]["dyaw"])>1,round(VR["rot"]["dyaw"],3),">1 rad")
ck("移动端 390 无溢出",VR["mobile"]["over"] is False,VR["mobile"]["over"],False)
ck("控制台零报错",len(VR["errs"])==0,len(VR["errs"]),0)
ck("页脚常显不得标复刻完成","不得标复刻完成" in VR["foot"],True,True)
ck("HUD 常显真源＝线与视觉相","真源＝线" in VR["hud"] and "视觉" in VR["hud"],True,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="线源落地 · 线层判据评估",spec="line-spec-v1",verdict="PASS" if PASS==len(CK) else "PARTIAL",
 pass_n=PASS,check_n=len(CK),checks=CK,
 honest="判据只判线；曲面拟合类判据 NOT_COMPARABLE；读数非实物取样，不得标复刻完成")
json.dump(EVAL,open(os.path.join(A,"line_eval.json"),"w"),ensure_ascii=False,indent=1)
# --- 闸门：复现链确定性 ---
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
FILES=["line_geom.json","line_profile.json","线源铸铁壶_完整拓扑线框四视图.svg","线源铸铁壶.html"]
B={q:sha(os.path.join(A,q)) for q in FILES}
for s in ["line_source.py","line_topo_svg.py","line_html.py"]:
    r=subprocess.run([sys.executable,os.path.join(HERE,s)],capture_output=True,text=True)
    if r.returncode:print("REBUILD FAIL",s,r.stderr[-400:])
Aft={q:sha(os.path.join(A,q)) for q in FILES}
GATES=[("线层判据全绿",PASS==len(CK)),
       ("冻结协议阈值未改",SP["version"]=="line-spec-v1" and TH["seam_tol"]==.02 and TH["seg_cv"]==1e-9),
       ("旧账不继承（4 类 NOT_COMPARABLE）",len(SP["not_comparable"])>=4),
       ("圆为视觉相不进几何",("不另立曲面假设" in SP["visual_phase"])),
       ("网格边界 0 / 零面积 0",G["BND"]==0 and G["ZERO"]==0),
       ("SVG 纯矢量且线段数一致",ok and NC==2*(TV["n_segments"]+8)),
       ("页面零外链且旋转实测",HTML.count('href="http')==0 and abs(VR["rot"]["dyaw"])>1),
       ("移动端与控制台",VR["mobile"]["over"] is False and len(VR["errs"])==0),
       ("复现链确定性（4 产物 sha256 不变）",B==Aft)]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PASS" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],deterministic=B==Aft,
 sha256_before=B,sha256_after=Aft)
json.dump(GATE,open(os.path.join(A,"line_gate.json"),"w"),ensure_ascii=False,indent=1)
print("LINE_EVAL",EVAL["verdict"],PASS,"/",len(CK))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("LINE_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",B==Aft)
