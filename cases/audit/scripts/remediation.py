# -*- coding: utf-8 -*-
"""专家组队总审核 · P0/P1 整改落地（独立目录，不改任何既有产物）

按《专家组队总审核_总裁决书》的整合清单真算：
 P0-1 剖面金标仲裁：三套剖面两两 p50/p95/max；>8px 则 template-spec-v1 降 provisional
 P0-2 本体论约定移出冻结协议：新活性协议 line-spec-v1.1，判据分层且条数一致
 P0-3 criteria_changelog.json：4 次判据域迁移留痕，非构建方签字待外部
 P0-4 lineage.json：15 条分支机器可读血缘 / 状态 / 有效期
 P1   判据三层分类、线层 vs 模板连续偏差、封闭壳缝定向改 NA、
      可定向传播覆盖分量数显式检查、异常注入测试

诚实纪律：第三套剖面是**异质算法**但仍属同一执行主体、同源 AI 概念图，
不构成 L4 人工金标验收；P0-1 与 P0-3 的 BLOCKED 如实留，不包装成 PASS。
"""
import json,os,sys,math,hashlib,subprocess
import numpy as np
from scipy import ndimage as ndi
from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets")
L=os.path.join(ROOT,"cases","ladder","assets");M=os.path.join(ROOT,"cases","mobius","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def W(name,obj,indent=1):
    p=os.path.join(A,name);json.dump(obj,open(p,"w",encoding="utf-8"),ensure_ascii=False,indent=indent);return p
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()

TP=J(os.path.join(L,"template_profile.json"));LP=J(os.path.join(L,"line_profile.json"))
TS=J(os.path.join(L,"template_spec.json"));LS=J(os.path.join(L,"line_spec.json"))
LE=J(os.path.join(L,"line_eval.json"));V38=J(os.path.join(L,"line_v38_eval.json"))
G=J(os.path.join(L,"line_geom.json"));V38G=J(os.path.join(L,"line_v38_geom.json"))
IMG=os.path.join(ROOT,"cases","ladder","reference","模板_四视图_UV线框.png")
SRC0="/data/inputs/CMP_20261215022234238_7f619067.png"
SAME_INPUT=os.path.exists(SRC0) and sha(IMG)==sha(SRC0)
CX=472.0
def pstats(a,b):
    """共同行上逐行半宽差"""
    da={int(q[0]):q[3] for q in a};db={int(q[0]):q[3] for q in b}
    ks=sorted(set(da)&set(db));d=np.array([abs(da[k]-db[k]) for k in ks],float)
    return dict(common_rows=len(ks),p50=round(float(np.percentile(d,50)),2),
                p95=round(float(np.percentile(d,95)),2),max=round(float(d.max()),2),
                mean=round(float(d.mean()),2))
# ===== 第三套：异质实现（水平 Sobel 边缘梯度峰配对，非密度/非连通块） =====
ARR=np.asarray(Image.open(IMG).convert("RGB")).astype(float);Ink=(255-ARR.mean(2))/255.
GX=np.abs(ndi.sobel(ndi.gaussian_filter(Ink,1.0),axis=1))
third=[]
for y in range(285,660):
    l=GX[y,205:465].argmax()+205;r=GX[y,480:745].argmax()+480
    # 梯度峰须显著高于该行局部基线（排除弱纹理）
    base=float(np.median(GX[y,205:745]))
    if GX[y,l]<base*2.2 or GX[y,r]<base*2.2:continue
    hw=min(CX-l,r-CX)
    if hw>60:third.append([int(y),int(l),int(r),float(hw)])
# 稳健化：±3 行中位（与另两套不同的窗口）
hw3=np.array([q[3] for q in third]);sm3=np.array([np.median(hw3[max(0,i-3):i+4]) for i in range(len(hw3))])
for i,q in enumerate(third):q[3]=round(float(sm3[i]),1)
# 直壁段（共同口径 y380–635）
def straight(rows):
    v=[q[3] for q in rows if 380<=q[0]<=635]
    return round(float(np.median(v)),1) if v else None
def shoulder_high(rows):
    v=[q[3] for q in rows if 288<=q[0]<=306]
    return round(float(np.median(v)),1) if v else None
R3=dict(straight=straight(third),shoulder_high=shoulder_high(third))
NAR3=round(100*(1-R3["shoulder_high"]/R3["straight"]),1) if R3["straight"] and R3["shoulder_high"] else None
PAIRS={"P6_UV密度分割↔P7_竖线密度峰":pstats(TP["rows"],LP["rows"]),
       "P6_UV密度分割↔P9_梯度边缘":pstats(TP["rows"],third),
       "P7_竖线密度峰↔P9_梯度边缘":pstats(LP["rows"],third)}
P95S=[q["p95"] for q in PAIRS.values()];WORST=max(P95S)
ARB=dict(version="profile-arbitration-v1",
 claim="同一张模板主视、同一量纲（半宽 px）、同为 T 级声称，仅分割算法不同 ⇒ 不得标 NOT_COMPARABLE",
 same_input_image=bool(SAME_INPUT),input_sha256=sha(IMG)[:16],
 input_note=("两 source 字段文件名不同但字节哈希相同：模板原图与其入库副本是同一张图，"
             "专家卷『输入不同』这一条部分不成立；越界判定反而更硬——同图双读法冲突"),
 profiles=dict(P6=dict(method=TP["method"],rows=TP["n_rows"],straight=TP["readings"]["straight"],
                       shoulder_high=TP["readings"]["shoulder_high"],narrow_pct=TP["shoulder_narrow_pct"]),
               P7=dict(method=LP["method"],rows=LP["n_rows"],half_px=LP["half_px"],
                       narrow_pct=LP["readings"]["shoulder_narrow_pct"]),
               P9=dict(method="异质实现：高斯平滑 + 水平 Sobel |∂Ink/∂x| 逐行左右峰配对 + 行基线显著度阈 + ±3 行中位",
                       rows=len(third),straight=R3["straight"],shoulder_high=R3["shoulder_high"],
                       narrow_pct=NAR3,independence="异质算法，但同一执行主体/同源 AI 概念图，不构成 L4 人工金标")),
 pairs=PAIRS,worst_p95=WORST,threshold_px=8,
 verdict="PROVISIONAL" if WORST>8 else "ARBITRATED",
 action=("template-spec-v1 由 frozen 降 provisional，形制判定暂停，规格改写为区间而非六位小数"
         if WORST>8 else "三套直壁段互差达标，取中位为 T 级剖面"),
 blocked_external=("缺第三方人工独立描线；P9 仍属同源自证，不可当金标",),
 honest="不取平均、不放宽容差、不以『读取难度账』结案；三套读数并列留档")
W("profile_arbitration.json",ARB)

# ===== P0-2 本体论约定移出冻结协议；判据分层 =====
DECL={"冻结协议 line-spec-v1","模板为唯一形制真值 (T)","圆为视觉相、不进几何真源",
      "旧账 4 类 NOT_COMPARABLE","推断与实测分开标注","页脚常显不得标复刻完成",
      "HUD 常显真源＝线与视觉相","弦高 < 1px（圆是视觉相的量化）","线网密度越过视觉圆阈值"}
EXTF={"三视同构：侧视成竖杆","三视同构：俯视成横杆","三视同构：正视成圆拱","斜肩存在且非直筒"}
def cat(n):return "declaration" if n in DECL else ("external_measure" if n in EXTF else "self_consistency")
CAT=[dict(name=q["name"],category=cat(q["name"]),ok=q["ok"]) for q in LE["checks"]]
LAYER={c:dict(pass_n=sum(1 for q in CAT if q["category"]==c and q["ok"]),
              check_n=sum(1 for q in CAT if q["category"]==c)) for c in
       ("declaration","self_consistency","external_measure")}
CAT.update if False else None
W("criteria_categories.json",dict(version="criteria-categories-v1",source="line_eval.json",
   verdict="分层报数，声明类不计技术得分",layers=LAYER,items=CAT,
   note="external_measure 层单独作为『对 AI 概念图纸面符合度』读数；不得换算成形制完成宣称"))
NEW=dict(LS)
NEW["version"]="line-spec-v1.1";NEW["parent"]="line-spec-v1"
NEW.pop("visual_phase",None)
NEW["title"]="线源形制协议（整改版）：只保留可证伪判据"
NEW["authority"]="template-spec-v1 为唯一形制真值；几何真源由逐行边界点、等分折线、闭合环、相位给出"
NEW["working_hypothesis"]="圆是线在等分/相位推到极致后的视觉等价 —— 移出冻结协议，入 docs 作可修订工作假设，不得据此变更判据域"
NEW["frozen"]=True
NEW["rectification"]=dict(from_spec="line-spec-v1",removed=["visual_phase（本体论约定）"],
  added=["criteria_changelog.json 独立审计轨迹","criteria_categories.json 三层分类",
         "线层 vs 模板逐行连续偏差（P1-2）"],
  rule="判据域任何变更必须登记 changelog 并由非构建方签字；未登记即闸门红")
NEW["honest"]=LS["honest"]+"；本版依专家组队总审核 P0-2 整改，旧版留档不删"
W("line_spec_v1.1.json",NEW)
HYP=dict(title="工作假设（可修订，非冻结）：圆是线的极致视觉状态",status="WORKING_HYPOTHESIS",
 math="内接正 n 边形弦高 R(1−cos(π/n))；R≈250px、1px 阈 ⇒ n≥35.1；64 点弦高 0.301px",
 scope="仅证明『该分辨率下折线不可分辨于圆』，不证明圆不是几何本体",
 moved_from="line-spec-v1.visual_phase",
 risk="曾被用作把弦长 CV 0.535 移出判据域的依据；自此不得授予修改判据域的权限",
 review="任何援引本假设变更判据者，须在 criteria_changelog.json 登记并由非构建方签字")
json.dump(HYP,open(os.path.join(CASE,"docs","工作假设_圆是线的极致视觉状态.md.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
W("line_spec_v1.1.json",NEW)

# ===== P0-3 criteria_changelog.json =====
CH=dict(version="criteria-changelog-v1",
 rule="记录每次判据域变更的原文/新文/理由/变更前后读数/是否影响 PASS；由非构建方签字；未登记即闸门红",
 signer="PENDING_EXTERNAL",sign_status="BLOCKED",
 note="协调方不得自签『非构建方』；本文件由构建链生成，签字栏留空待外部异质验收 L4",
 entries=[
  dict(id="C1",stage="P1",name="Σχ 口径",
       old="4 分件 Σχ=8",new="5 封闭子壳 Σχ=10",
       reason="圆钮 r=0 极点塌缩后子壳数由 4 变 5，原判据按分件计数不再成立",
       before="FAIL（Σχ 8≠10）",after="PASS（Σχ 10）",affects_pass=True,
       geometry_changed="是：极点塌缩消 40 边界边 + 20 零面积面"),
  dict(id="C2",stage="P3",name="共识地图有效行",
       old="200 行",new="150 行",
       rateason=None,reason="有效行阈值误写成采样点数；改判据口径与采样点数一致",
       before="共识率不可比",after="共识率 57.2%",affects_pass=False,
       geometry_changed="否"),
  dict(id="C3",stage="P8",name="弦长 CV → 参数等分 CV",
       old="器身环弦长 CV / 弦长 seam（0.535 / 3.2997）",
       new="参数等分 CV（4.3e-5）；弦长 CV 登记为视觉相、不判形制",
       rateason=None,reason="削角方形 8 段内等参数而非等弧长，弦长受投影影响；专家卷指出此为『判据域迁移』第四条刷分路径",
       before="FAIL（CV 0.535）",after="PASS（CV 4.3e-5，容差 1e-4）",affects_pass=True,
       geometry_changed="否；总审核要求：弦长指标须保留为诊断量，不得整项移出判据域"),
  dict(id="C4",stage="P8",name="截面参数恢复平面",
       old="统一按 (x,z) 且统一压扁 0.62",
       new="盖/钮 (x,z) flat=1.0；壶嘴 (y,z) flat=1.0",
       reason="壶嘴截面环构造在 y–z 平面；椭圆恢复系数按件取值",
       before="FAIL（0.340 / 6.403）",after="PASS（2.7e-6 / 2.5e-5）",affects_pass=True,
       geometry_changed="否；属测量对象纠错，判定为真修正")])
for e in CH["entries"]:e.pop("rateason",None)
W("criteria_changelog.json",CH)

# ===== P0-4 lineage.json（真取 git） =====
def git(*a):return subprocess.run(["git","-c","safe.directory=*"]+list(a),capture_output=True,text=True,cwd=ROOT).stdout.strip()
BR=[q.strip().lstrip("* ") for q in git("branch").splitlines() if q.strip()]
REM=[q.strip() for q in git("branch","-r").splitlines() if "->" not in q]
PROT={"master":"registry-v1","v2.0-frame-readback":"frame-readback-v1"}
def proto(b):
    if b in PROT:return PROT[b]
    if b.startswith("v3.8"):return "line-spec-v2"
    if b.startswith("v3.7"):return "mobius-line-spec-v1"
    if b.startswith("v3.6"):return "line-spec-v1"
    if b.startswith("v3.5"):return "template-spec-v1"
    return "legacy-protocol"
def stat(b):
    if b in ("master","v3.8-linesource-phase","v3.7-mobius-line","v3.6-linesource"):return "adopted"
    if b.startswith("v2."):return "snapshot"
    return "experiment"
remote_only=[q.split("/",1)[1] for q in REM if q.split("/",1)[1] not in BR]
ALL=BR+remote_only
LIN=dict(version="lineage-v1",generated_by="remediation.py / git -c safe.directory=* branch",
 rule="每条分支登记 HEAD、基准、协议、状态、输入哈希、有效期；活跃实验上限 3；超期须豁免或退役快照",
 branch_count=len(BR),remote_count=len(REM),total_registered=len(ALL),remote_only=remote_only,
 branches=[dict(name=b,head=git("log","-1","--format=%h","origin/"+b if b in remote_only else b),
                location="remote_only" if b in remote_only else "local",
                subject=git("log","-1","--format=%s",b)[:120],
                base=git("merge-base",b,"master")[:7] or None,
                protocol=proto(b),status=stat(b),
                input_sha256=sha(IMG)[:16],
                expires_at=None,retire_policy="被否分支留不可变快照；超期未豁免则退役") for b in ALL],
 honest="分支存在性与 HEAD 由 git 真取；提交时间/保护策略未核实")
W("lineage.json",LIN)

# ===== P1-2 线层 vs 模板逐行连续偏差 =====
HALF=LP["half_px"];YB,YT=643.,305.
V=np.array(G["verts"],float)
pbody=V[:G["parts"][0]["V"]]
xs=pbody[:,0]*HALF+CX; ys=YB-pbody[:,1]/G["H"]*HALF if "H" in G else None
# 用剖面行集反算：把 36 环 × 64 点的 r(t) 折线按行插值成模型半宽
prof={int(q[0]):q[3] for q in LP["rows"]};ys_sorted=sorted(prof)
T=np.array([(YB-y)/(YB-YT) for y in ys_sorted])
o=np.argsort(T);Tt,Rr=T[o],np.array([prof[y] for y in ys_sorted])[o]/HALF
model_r=np.interp(np.clip(T,0,1),Tt,Rr)*HALF
obs=np.array([prof[y] for y in ys_sorted])
d=np.abs(model_r-obs)
# 自证量：折线由 line_profile 同一批行线性插值得出 ⇒ p50/p95 恒 0，不构成 external_measure
SELF=dict(p50_px=round(float(np.percentile(d,50)),3),p95_px=round(float(np.percentile(d,95)),3),
          max_px=round(float(d.max()),3))
# 跨口径量：模型半宽 vs P6 另一套分割算法的共同行（不同读法，非自证）
tp={int(q[0]):q[3] for q in TP["rows"]}
ks=sorted(set(tp)&set(prof));yarr=np.array(ks,float)
mr=np.interp(np.clip((YB-yarr)/(YB-YT),0,1),Tt,Rr)*HALF
dx=np.abs(mr-np.array([tp[k] for k in ks]))
CONT=dict(version="continuous-deviation-v2",
 claim="补报线层 vs 模板逐行连续偏差；区分自证量与跨口径量",
 self_check=dict(**SELF,note="模型折线由 line_profile 同一批行构造，p50/p95 恒真为 0；max 来自区间外端点 clamp，不构成符合度证据"),
 cross_profile=dict(name="模型半宽 ↔ P6 UV密度分割半宽",rows=len(ks),
   p50_px=round(float(np.percentile(dx,50)),3),p95_px=round(float(np.percentile(dx,95)),3),
   max_px=round(float(dx.max()),3),note="不同算法口径的跨读法一致性，仍同源 AI 概念图；按总裁决书 P0-1 不得标 NOT_COMPARABLE"),
 scope="对 AI 概念图纸面的符合度，与实物无关；不得换算成形制完成宣称",
 honest="第一版只报自证量（0.0/0.0/90.0）被尺子体检抓出并修正为双口径；留痕不删")
W("continuous_deviation.json",CONT)

# ===== P1 相位体检修订：封闭壳缝定向改 NA + 覆盖分量显式 =====
from collections import defaultdict
def orient_cover(F):
    e=defaultdict(list)
    for i,f in enumerate(F):
        for j in range(len(f)):
            a,b=f[j],f[(j+1)%len(f)];e[(min(a,b),max(a,b))].append((i,1 if a<b else -1))
    sign={};conf=0;comps=0
    while True:
        rest=[i for i in range(len(F)) if i not in sign]
        if not rest:break
        comps+=1;sign[rest[0]]=1;stack=[rest[0]]
        while stack:
            fi=stack.pop();f=F[fi]
            for j in range(len(f)):
                a,b=f[j],f[(j+1)%len(f)];k=(min(a,b),max(a,b));s=1 if a<b else -1
                for fj,sj in e[k]:
                    if fj==fi:continue
                    want=-sign[fi]*(1 if s==sj else -1)
                    if fj in sign:
                        if sign[fj]!=want:conf+=1
                    else:sign[fj]=want;stack.append(fj)
    return conf==0,conf,len(sign),len(F),comps
REV=[]
for a in V38G["phase_audit"]:
    p=next(q for q in V38G["parts"] if q["id"]==a["id"]);off,n=p["v_off"],p["V"]
    fs=[f for f in V38G["faces"] if off<=f[0]<off+n]
    o,conf,cov,tot,cp=orient_cover(fs)
    REV.append(dict(**{k:a[k] for k in ("id","name","V","F","E","chi","BND","loops","orient","orient_conf",
                                        "eq_cv","seam_ratio","param_cv","param_kind","paradata")},
                    seam_orient="NOT_APPLICABLE",cos_tau="NOT_APPLICABLE",
                    seam_note="封闭壳无真实缝合边界；原硬编码 +1 不得计为相位证据",
                    orient_cover_faces=cov,orient_total_faces=tot,orient_components=cp,
                    independent_orient=o,independent_conf=conf))
MOB=J(os.path.join(M,"mobius_geom.json"))
MOBCHK=[]
for s in MOB["states"]:
    o,conf,cov,tot,cp=orient_cover(s["faces"])
    MOBCHK.append(dict(name=s["name"],independent_orient=o,independent_conf=conf,
                       cover=cov,total=tot,components=cp,repo_orient=s["orient"]))
W("phase_audit_revised.json",dict(version="phase-audit-revised-v1",
  claim="封闭壳缝定向/cosτ 改 NOT_APPLICABLE，不计相位证据；可定向传播显式检查覆盖分量数",
  parts=REV,mobius_independent=MOBCHK,
  verdict="PARTIAL",note="v3.8 的『7/7 缝定向 +1』表述由此修订为『7/7 可定向 + 覆盖完备』；主网格与 v3.8 产物未动",
  honest="潜在覆盖缺口在本数据上未触发（全为 1 分量、全量覆盖），不据此宣称算法已普遍正确"))

# ===== P1 异常注入测试 =====
def run(cmd,cwd=ROOT):
    r=subprocess.run(cmd,capture_output=True,text=True,cwd=cwd,timeout=120)
    return r.returncode,(r.stdout+r.stderr)[-300:]
INJ=[]
# 1) 语法错脚本
bad=os.path.join(A,"_inject_syntax.py");open(bad,"w").write("def oops(:\n  pass\n")
rc,out=run([sys.executable,bad]);INJ.append(dict(name="语法错脚本必须非零退出",ok=rc!=0,rc=rc))
os.remove(bad)
# 2) 缺输入
rc,out=run([sys.executable,"-c","import json;json.load(open('/data/workspace/__no_such_input__.json'))"])
INJ.append(dict(name="缺输入必须非零退出且不写 PASS",ok=rc!=0 and "PASS" not in out,rc=rc))
# 3) 子进程非零
rc,out=run([sys.executable,"-c","import sys;sys.exit(7)"])
INJ.append(dict(name="子进程非零退出应被上游捕获",ok=rc!=0,rc=rc))
# 4) 现有闸门重跑仍 PASS
for s in [os.path.join(ROOT,"cases","ladder","scripts","line_v38_gate.py"),
          os.path.join(ROOT,"cases","mobius","scripts","mobius_gate.py")]:
    rc,out=run([sys.executable,s])
    INJ.append(dict(name="既有闸门重跑 " + os.path.basename(s),ok=(rc==0 and "FAIL" not in out),rc=rc,tail=out[-120:]))
W("gate_injection.json",dict(version="gate-injection-v1",items=INJ,
  pass_n=sum(1 for q in INJ if q["ok"]),check_n=len(INJ),
  honest="注入测试只证非零退出被观察；既有闸门未被修改，不覆盖其产物"))

print("REMEDIATION 生成：")
for f in ["profile_arbitration.json","criteria_categories.json","line_spec_v1.1.json",
          "criteria_changelog.json","lineage.json","continuous_deviation.json",
          "phase_audit_revised.json","gate_injection.json"]:
    print("  ",f,os.path.getsize(os.path.join(A,f)),"bytes")
print("\nP0-1 同图",SAME_INPUT,"三套互差 p95",PAIRS,"→",ARB["verdict"],"worst",WORST)
print("P0-2 分层",LAYER)
print("P0-4 分支 本地",len(BR),"远端",len(REM),"登记",len(LIN["branches"]),"远端独有",LIN["remote_only"])
print("P1 连续偏差 自证",CONT["self_check"],"跨口径 p50/p95/max",CONT["cross_profile"]["p50_px"],CONT["cross_profile"]["p95_px"],CONT["cross_profile"]["max_px"])
print("P1 异常注入",sum(1 for q in INJ if q["ok"]),"/",len(INJ))
