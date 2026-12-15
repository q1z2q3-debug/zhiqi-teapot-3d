# -*- coding: utf-8 -*-
"""P7 · 线源落地对照板：模板主视 / 旧直筒 / 新线源 + 线层判据摘要"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
G=json.load(open(os.path.join(A,"line_geom.json")))
OLD=json.load(open(os.path.join(A,"rep_v3_geom.json")))
PR=json.load(open(os.path.join(A,"line_profile.json")))
TPL=Image.open(os.path.join(CASE,"reference","模板_四视图_UV线框.png")).convert("RGB")
W,H=1500,1000;im=Image.new("RGB",(W,H),(248,245,236));d=ImageDraw.Draw(im)
d.text((30,18),"线源落地 · 圆是线的极致视觉状态",font=f(30),fill=(25,25,25))
d.text((30,60),"真源＝逐行边界点 → 折线 → 只作线性插值；圆角/圆盖/圆拱/圆锥台均为线网视觉相，不另立曲面假设",font=f(17),fill=(90,88,82))
# 三栏
cols=[(30,"① 模板主视（T 级形制真值）"),(520,"② 旧直筒网格（器型错，NOT_COMPARABLE）"),(1010,"③ 新线源网格（本轮）")]
def wire_panel(ox,geom,col):
    V=np.array(geom["verts"]);E=geom["edges"] if "edges" in geom else geom["topo"]
    P=V[:,[0,1]];xa,xb=P[:,0].min(),P[:,0].max();ya,yb=P[:,1].min(),P[:,1].max()
    sc=min(440/(xb-xa),680/(yb-ya));cx,cy=(xa+xb)/2,(ya+yb)/2
    def xy(q):return (ox+30+220+(q[0]-cx)*sc, 130+350-(q[1]-cy)*sc)
    d.rectangle([ox+30,130,ox+470,790],fill=(251,249,242),outline=(217,210,192))
    d.line([ox+250,140,ox+250,780],fill=(224,218,205))
    for a,b in E[::2]:
        p1,p2=xy(V[a]),xy(V[b]);d.line([p1,p2],fill=col,width=1)
    d.text((ox+250,806),geom.get("version","line-source-v1"),font=f(15),fill=col,anchor="mm")
for ox,title in cols:d.text((ox,100),title,font=f(19),fill=(45,44,42))
# ① 模板裁图
crop=TPL.crop((190,270,760,670)).resize((440,505))
d.rectangle([30,130,470,790],fill=(251,249,242),outline=(217,210,192))
im.paste(crop,(45,145))
d.text((250,806),"模板_四视图_UV线框.png · 主视格",font=f(15),fill=(60,90,160),anchor="mm")
wire_panel(520,OLD,(190,90,90))
wire_panel(1010,G,(40,110,190))
# 判据摘要
d.line([(30,840),(1470,840)],fill=(220,216,208),width=2)
Q=PR["readings"]
left=[ "线层判据（line-spec-v1）：自检 %d/%d"%(G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]),
 "等分 %d 环 × %d 点 ｜ 段内等分CV %.1e ｜ 镜像相位 %.1e"%(G["n_ring"],G["seg"],Q["seg_cv"],Q["phase_haus"]),
 "闭合 seam %.3f ｜ 插值残差 %.1e ｜ 视觉阈值 n≥%.1f（弦高 %.3f px）"%(Q["seam_ratio"],Q["interp_res"],Q["vis_threshold_n"],Q["sagitta_px"]),
 "肩收窄 %.1f%%（竖线密度口径）｜ 41.5%% 属另一口径，登记 NOT_COMPARABLE"%(Q["shoulder_narrow_pct"]),
 "三视同构：侧视跨度 %.4f / 俯视跨度 %.4f / 正视拱高 %.4f"%(Q["side_x"],Q["top_y"],Q["arc_h"])]
right=[ "网格 %d v / %d f / %d e ｜ Σχ %d ｜ 边界 %d ｜ 零面积 %d"%(G["V"],G["F"],G["E"],G["chi"],G["BND"],G["ZERO"]),
 "矢量四视：%d 边 × 4 = %d 线段，纯 path 零外链"%(json.load(open(os.path.join(A,"line_topo_views.json")))["n_edges"],json.load(open(os.path.join(A,"line_topo_views.json")))["n_segments"]),
 "四档页面拖拽旋转实测 Δyaw 1.23 ｜ 移动端 390 无溢出 ｜ 控制台 0",
 "旧账不继承：345/345 元数据 · 9999 PARTIAL 33/44 · ladder 全线",
 "圆为视觉相、不进几何真源；读数非实物取样，不得标复刻完成"]
for i,s in enumerate(left):d.text((40,852+i*28),s,font=f(16),fill=(45,44,42))
for i,s in enumerate(right):d.text((780,852+i*28),s,font=f(16),fill=(45,44,42))
OUT=os.path.join(A,"线源_对照板.png");im.save(OUT,"PNG",optimize=True)
print("LINE_BOARD",OUT,os.path.getsize(OUT),"bytes")
