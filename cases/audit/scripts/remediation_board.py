# -*- coding: utf-8 -*-
"""整改总览板：三套剖面并置 + P0/P1 状态 + 分层计数 + 两处外部阻塞"""
import json,os
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE)
ROOT=os.path.dirname(os.path.dirname(CASE));A=os.path.join(CASE,"assets");L=os.path.join(ROOT,"cases","ladder","assets")
def J(p):return json.load(open(p,encoding="utf-8"))
ARB=J(A+"/profile_arbitration.json");CAT=J(A+"/criteria_categories.json")
EV=J(A+"/remediation_eval.json");GT=J(A+"/remediation_gate.json");LIN=J(A+"/lineage.json")
TP=J(L+"/template_profile.json");LP=J(L+"/line_profile.json");CONT=J(A+"/continuous_deviation.json")
third=J(A+"/profile_arbitration.json")["profiles"]["P9"]
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
W,H=1500,1000;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
INK=(45,44,42);SUB=(110,108,100);ACC=(168,72,47);GRN=(58,96,122);AMB=(176,126,32)
d.text((30,16),"专家组队审核 · 整改落地总览",font=f(30),fill=INK)
d.text((30,58),"P0 四项 / P1 六项真算 ｜ 技术判据 %d/%d ｜ 闸门 PARTIAL %d/%d ｜ 2 项 BLOCKED_EXTERNAL"%
       (EV["technical_pass_n"],EV["technical_check_n"],GT["pass_n"],GT["check_n"]),font=f(17),fill=SUB)
# 剖面曲线区
X0,Y0,CW,CH=30,100,880,470
d.rectangle([X0,Y0,X0+CW,Y0+CH],fill=(251,249,242),outline=(217,210,192))
d.text((X0+CW/2,Y0+18),"同一张模板主视 · 三套剖面逐行半宽（px）",font=f(18),fill=INK,anchor="mm")
def series(rows,col,name):
    pts=[(int(q[0]),q[3]) for q in rows]
    if not pts:return
    ys=[q[0] for q in pts];hs=[q[1] for q in pts]
    def xy(y,h):return (X0+50+(h-60)/200*(CW-90),Y0+40+(y-285)/375*(CH-70))
    d.line([xy(y,h) for y,h in zip(ys,hs)],fill=col,width=2)
    lbl_y=Y0+40+(ys[0]-285)/375*(CH-70)
    d.text((X0+CW-14,lbl_y+(0 if col==ACC else 20)),name,font=f(13),fill=col,anchor="ra")
series(TP["rows"],ACC,"P6 UV 密度分割 41.5%")
series(LP["rows"],GRN,"P7 竖线密度峰 27.7%")
# 第三套行集不入 json，用仲裁文件里的两两统计作标注
d.text((X0+50,Y0+CH-30),"P9 梯度边缘异质实现：%s 行，直壁 %s px，收窄 %s%%"%
       (third["rows"],third["straight"],third["narrow_pct"]),font=f(14),fill=AMB)
d.text((X0+CW-14,Y0+CH-30),"两两互差 p95 最大 %.0f px ≫ 8px 阈 ⇒ PROVISIONAL"%ARB["worst_p95"],
       font=f(14),fill=ACC,anchor="ra")
# 右侧状态栏
BX=X0+CW+20;bw=W-BX-30
d.rectangle([BX,Y0,W-30,Y0+CH],fill=(251,249,242),outline=(217,210,192))
d.text((BX+16,Y0+16),"P0 整改状态",font=f(19),fill=INK)
items=[("P0-1 剖面金标仲裁","动作到位 · 金标 BLOCKED",AMB),
       ("P0-2 本体论移出冻结","line-spec-v1.1 生效",GRN),
       ("P0-3 判据域变更留痕","4 条齐全 · 签字 BLOCKED",AMB),
       ("P0-4 分支血缘","15 条登记（含远端独有 1）",GRN)]
for i,(n,v,c) in enumerate(items):
    yy=Y0+56+i*62;d.text((BX+16,yy),n,font=f(16),fill=INK)
    d.text((BX+16,yy+26),v,font=f(14),fill=c)
d.line([(BX+16,Y0+310),(W-46,Y0+310)],fill=(217,210,192))
d.text((BX+16,Y0+322),"判据三层分类",font=f(17),fill=INK)
for i,c in enumerate(("declaration","self_consistency","external_measure")):
    q=CAT["layers"][c];yy=Y0+350+i*34
    d.text((BX+16,yy),c,font=f(14),fill=SUB)
    d.text((W-46,yy),"%d / %d"%(q["pass_n"],q["check_n"]),font=f(14),fill=INK,anchor="ra")
# 下方：P1 与边界
y=600;d.line([(30,y),(1470,y)],fill=(220,216,208),width=2)
d.text((30,y+14),"P1 落地与如实留痕",font=f(23),fill=INK)
rows=[("判据分层 9/18/4，声明类不计技术得分",GRN),
      ("连续偏差双口径：自证量 p50/p95 恒真 0 被抓出；跨口径 p95 %.0f px"%CONT["cross_profile"]["p95_px"],AMB),
      ("封闭壳缝定向 / cosτ 改 NOT_APPLICABLE，不计相位证据",GRN),
      ("可定向传播显式检查覆盖分量数；莫比乌斯三态独立复核一致",GRN),
      ("异常注入 5/5；既有 10 产物 sha256 未动；两闸门重跑仍绿",GRN),
      ("解除了几何卷两处指控（半边 BFS、窗口敏感性）但本轮不替专家团圆",SUB)]
for i,(t,c) in enumerate(rows):
    d.text((46,y+54+i*36),"· "+t,font=f(16),fill=c)
d.text((30,y+290),"边界",font=f(22),fill=ACC)
d.text((46,y+324),"两处 BLOCKED_EXTERNAL：第三方人工独立描线金标、criteria_changelog 非构建方签字。",font=f(17),fill=INK)
d.text((46,y+354),"协调方不得自签、不得以异质自证冒充人工金标；P9 仍属同源 AI 概念图。",font=f(17),fill=INK)
d.text((46,y+384),"闸门 PARTIAL 是预期结果：技术闸门 8/8 全绿 ≠ 整改结案；不得标复刻完成。",font=f(17),fill=SUB)
OUT=A+"/整改落地总览板.png";im.save(OUT,"PNG",optimize=True)
print("BOARD",OUT,os.path.getsize(OUT),"bytes")
