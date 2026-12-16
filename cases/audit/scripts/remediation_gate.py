# -*- coding: utf-8 -*-
"""专家组队总审核整改 · 验收闸门

技术判据与外部阻塞项分开记：BLOCKED_EXTERNAL 不计 PASS、也不计 FAIL 掩盖。
输出 remediation_eval.json / remediation_gate.json
"""
import json,os,sys,hashlib,subprocess
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets")
L=os.path.join(ROOT,"cases","ladder","assets");M=os.path.join(ROOT,"cases","mobius","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
def sha(p):return hashlib.sha256(open(p,"rb").read()).hexdigest()
ARB=J(A+"/profile_arbitration.json");CAT=J(A+"/criteria_categories.json")
NEW=J(A+"/line_spec_v1.1.json");CH=J(A+"/criteria_changelog.json")
LIN=J(A+"/lineage.json");CONT=J(A+"/continuous_deviation.json")
PA=J(A+"/phase_audit_revised.json");INJ=J(A+"/gate_injection.json")
CK=[];BL=[]
def ck(n,ok,got,want):CK.append(dict(name=n,ok=bool(ok),got=str(got),want=str(want)))
def blocked(n,why):BL.append(dict(name=n,reason=why))
# --- P0-1 ---
ck("P0-1 两 source 确为同一张图（sha256 相同）",ARB["same_input_image"] is True,True,True)
ck("P0-1 三套剖面两两报 p50/p95/max",len(ARB["pairs"])==3 and all(
   {"common_rows","p50","p95","max","mean"}<=set(q) for q in ARB["pairs"].values()),3,3)
ck("P0-1 最坏 p95 超 8px 触发 provisional",ARB["worst_p95"]>ARB["threshold_px"] and ARB["verdict"]=="PROVISIONAL",
   ARB["worst_p95"],">8 → PROVISIONAL")
ck("P0-1 形制判定暂停写入 action","形制判定暂停" in ARB["action"],True,True)
ck("P0-1 不取平均/不放宽容差/不以读取难度账结案","不取平均" in ARB["honest"],True,True)
blocked("P0-1 第三方人工独立描线金标",ARB["blocked_external"][0])
# --- P0-2 ---
ck("P0-2 新活性协议 line-spec-v1.1",NEW["version"]=="line-spec-v1.1" and NEW["frozen"],NEW["version"],"frozen")
ck("P0-2 本体论断言已移出冻结条目","visual_phase" not in NEW,False,False)
ck("P0-2 工作假设标可修订、不得变判据域","不得据此变更判据域" in NEW["working_hypothesis"],True,True)
ck("P0-2 判据分层数与 spec 引用一致",sum(q["check_n"] for q in CAT["layers"].values())==len(CAT["items"]),
   sum(q["check_n"] for q in CAT["layers"].values()),len(CAT["items"]))
# --- P0-3 ---
REQ={"id","stage","name","old","new","reason","before","after","affects_pass","geometry_changed"}
ck("P0-3 changelog 4 次判据域迁移齐全",len(CH["entries"])==4,len(CH["entries"]),4)
ck("P0-3 每条含原文/新文/理由/前后读数/PASS影响/几何说明",all(REQ<=set(e) for e in CH["entries"]),True,True)
ck("P0-3 FAIL→PASS 三条均附几何是否改动",sum(1 for e in CH["entries"] if e["affects_pass"])==3,3,3)
ck("P0-3 C3 明确要求保留弦长诊断量","须保留为诊断量" in CH["entries"][2]["geometry_changed"],True,True)
blocked("P0-3 非构建方签字（协调方不得自签）",CH["note"])
# --- P0-4 ---
ck("P0-4 15 条分支逐条登记",LIN["total_registered"]==15,LIN["total_registered"],15)
ck("P0-4 远端独有分支补登",LIN["remote_only"]==["v2.0-frame-readback"],LIN["remote_only"],"v2.0-frame-readback")
need={"name","head","base","protocol","status","input_sha256","expires_at","retire_policy"}
ck("P0-4 每条含 HEAD/基准/协议/状态/输入哈希/有效期/退役",all(need<=set(b) for b in LIN["branches"]),True,True)
ck("P0-4 HEAD 非空",all(b["head"] for b in LIN["branches"]),15,15)
# --- P1 ---
ck("P1 判据三层分类 9/18/4",[CAT["layers"][c]["check_n"] for c in
   ("declaration","self_consistency","external_measure")]==[9,18,4],
   [CAT["layers"][c]["check_n"] for c in ("declaration","self_consistency","external_measure")],"[9,18,4]")
ck("P1 声明类不计技术得分","声明类不计技术得分" in CAT["verdict"],True,True)
ck("P1 连续偏差双口径且自证量显式标恒真",CONT["version"]=="continuous-deviation-v2" and
   "恒真" in CONT["self_check"]["note"],True,True)
ck("P1 跨口径连续偏差已报",CONT["cross_profile"]["p95_px"]>0,CONT["cross_profile"]["p95_px"],">0")
ck("P1 封闭壳缝定向改 NOT_APPLICABLE",all(q["seam_orient"]=="NOT_APPLICABLE" and
   q["cos_tau"]=="NOT_APPLICABLE" for q in PA["parts"]),7,7)
ck("P1 可定向传播覆盖分量显式且全量覆盖",all(q["orient_components"]==1 and
   q["orient_cover_faces"]==q["orient_total_faces"] for q in PA["parts"]),True,True)
ck("P1 莫比乌斯三态独立复核与仓库一致",all(q["independent_orient"]==q["repo_orient"] for q in PA["mobius_independent"]),3,3)
ck("P1 异常注入 5/5",INJ["pass_n"]==INJ["check_n"],INJ["pass_n"],INJ["check_n"])
# --- 不越界 ---
FIX=[L+"/line_geom.json",L+"/line_v38_geom.json",L+"/line_eval.json",L+"/line_v38_eval.json",
     L+"/template_profile.json",L+"/line_profile.json",L+"/line_spec.json",L+"/line_v38_spec.json",
     M+"/mobius_geom.json",M+"/mobius_eval.json"]
BEFORE={p:sha(p) for p in FIX}
# --- 复现确定性 ---
OUT=[A+"/"+q for q in ["profile_arbitration.json","criteria_categories.json","line_spec_v1.1.json",
 "criteria_changelog.json","lineage.json","continuous_deviation.json","phase_audit_revised.json","gate_injection.json"]]
HB={p:sha(p) for p in OUT}
r=subprocess.run([sys.executable,HERE+"/remediation.py"],capture_output=True,text=True)
HA={p:sha(p) for p in OUT};AFTER={p:sha(p) for p in FIX}
ck("复现链确定性（8 产物 sha256 不变）",r.returncode==0 and HB==HA,r.returncode,0)
ck("既有产物一字未动（10 文件 sha256 不变）",BEFORE==AFTER,BEFORE==AFTER,True)
ck("既有闸门未被修改且重跑仍绿",all(q["ok"] for q in INJ["items"] if q["name"].startswith("既有闸门")),True,True)
PASS=sum(1 for q in CK if q["ok"])
EVAL=dict(title="专家组队审核整改 · 验收评估",verdict="PARTIAL" if BL else ("PASS" if PASS==len(CK) else "FAIL"),
 technical_pass_n=PASS,technical_check_n=len(CK),blocked=BL,
 note="技术判据全绿不等于整改完成；BLOCKED_EXTERNAL 需异质第三方方能解除",checks=CK,
 honest="本轮未改任何既有产物、网格、阈值与分数；不得标复刻完成")
json.dump(EVAL,open(A+"/remediation_eval.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
GATES=[("P0-1 剖面仲裁动作到位",ARB["verdict"]=="PROVISIONAL" and "形制判定暂停" in ARB["action"]),
       ("P0-2 本体论约定移出冻结协议","visual_phase" not in NEW and NEW["frozen"]),
       ("P0-3 changelog 4 条齐全且字段完备",len(CH["entries"])==4 and all(REQ<=set(e) for e in CH["entries"])),
       ("P0-4 lineage 15 条血缘可机器读取",LIN["total_registered"]==15),
       ("P1 分层/连续量/缝定向/覆盖/注入全绿",PASS==len(CK)),
       ("既有产物与闸门未动",BEFORE==AFTER),
       ("复现确定性",r.returncode==0 and HB==HA),
       ("外部阻塞项如实留（不自签、不冒充人工金标）",len(BL)==2 and CH["sign_status"]=="BLOCKED")]
GP=sum(1 for _,o in GATES if o)
GATE=dict(verdict="PARTIAL" if GP==len(GATES) else "FAIL",pass_n=GP,check_n=len(GATES),
 gates=[[n,bool(o)] for n,o in GATES],blocked_external=[q["name"] for q in BL],deterministic=HB==HA,
 honest="闸门 PARTIAL 是预期结果：两项需非构建方签字/人工金标，不得由协调方自行解除")
json.dump(GATE,open(A+"/remediation_gate.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("REMEDIATION_EVAL",EVAL["verdict"],"技术",PASS,"/",len(CK),"· BLOCKED",len(BL))
for q in CK:
    if not q["ok"]:print("  FAIL",q["name"],q["got"],"want",q["want"])
print("REMEDIATION_GATE",GATE["verdict"],GP,"/",len(GATES),"· 确定性",HB==HA)
