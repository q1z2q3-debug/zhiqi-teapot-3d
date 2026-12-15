# -*- coding: utf-8 -*-
"""P7 · 线源版矢量完整拓扑线框四视图（纯 path，无位图无外链）

四视：正 / 侧 / 俯 / 轴测；同一份线源网格同一比例，全部唯一面边逐视全画；
深度五档色阶只作可视化分层，不改几何。
输出 线源铸铁壶_完整拓扑线框四视图.svg / .png / line_topo_views.json
"""
import json, os, math, html
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
G=json.load(open(os.path.join(A,"line_geom.json")))
TE=json.load(open(os.path.join(A,"line_topo_edges.json")))
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
V=np.array(G["verts"]);EDGES=TE["edges"];E=TE["E"]
LEVEL_COL=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
YAW=35*math.pi/180;PIT=22*math.pi/180
def rotT(q):
    x,y,z=q;cy,sy=math.cos(YAW),math.sin(YAW);cp,sp=math.cos(PIT),math.sin(PIT)
    X=x*cy+z*sy;Z=-x*sy+z*cy;return [X,y*cp-Z*sp,y*sp+Z*cp]
RT=np.array([rotT(q) for q in V])
VIEWS=[dict(key='front',title='① 正视 FRONT',p=V[:,[0,1]],d=V[:,2]),
       dict(key='side', title='② 侧视 SIDE', p=V[:,[2,1]],d=V[:,0]),
       dict(key='top',  title='③ 俯视 TOP',  p=np.column_stack([V[:,0],-V[:,2]]),d=V[:,1]),
       dict(key='iso',  title='④ 轴测立体 ISO',p=RT[:,[0,1]],d=RT[:,2])]
CELL_W,CELL_H=700,760;ORIGIN=[[40,96],[740,96],[40,856],[740,856]]
SCALE=200;Wi,Hi=1480,1686
for v in VIEWS:
    P=v['p'];v['cx']=(P[:,0].min()+P[:,0].max())/2;v['cy']=(P[:,1].min()+P[:,1].max())/2
    v['dmin'],v['dmax']=float(v['d'].min()),float(v['d'].max())
def to_sv(v,i,q):
    o=ORIGIN[i];p=v['p'][q]
    return (o[0]+CELL_W/2+(p[0]-v['cx'])*SCALE, o[1]+CELL_H/2-(p[1]-v['cy'])*SCALE)
# ---- SVG ----
paths=[]
for i,v in enumerate(VIEWS):
    bk=[[] for _ in range(5)]
    for a,b in EDGES:
        dep=(v['d'][a]+v['d'][b])/2
        li=min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))
        x1,y1=to_sv(v,i,a);x2,y2=to_sv(v,i,b)
        bk[li].append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
    for li,seg in enumerate(bk):
        paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.3f"/>'%(''.join(seg),LEVEL_COL[li],.34*(1+.12*li)))
head=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(Wi,Hi,Wi,Hi),
 '<rect width="%d" height="%d" fill="#f8f5ec"/>'%(Wi,Hi),
 '<text x="740" y="42" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="28" fill="#33322f">线源铸铁壶 · 圆是线的极致视觉状态 · 矢量完整拓扑四视图</text>',
 '<text x="740" y="70" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="15" fill="#78746b">同一份线源网格正交派生 ｜ %d 环 × %d 点折线 ｜ 全部 %d 条唯一面边，不抽稀</text>'%(G['n_ring'],G['seg'],E)]
body=[]
for i,v in enumerate(VIEWS):
    o=ORIGIN[i]
    body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fbf9f2" stroke="#d9d2c0"/>'%(o[0],o[1],CELL_W,CELL_H))
    body.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="17" fill="#33322f">%s</text>'%(o[0]+CELL_W/2,o[1]+26,v['title']))
    body.append('<path d="M%.1f %dL%.1f %dM%d %.1fL%d %.1f" fill="none" stroke="#c9b9a4" stroke-dasharray="7,5,2,5"/>'%(
        o[0]+CELL_W/2,o[1]+40,o[0]+CELL_W/2,o[1]+CELL_H-30,o[0]+30,o[1]+CELL_H/2,o[0]+CELL_W-30,o[1]+CELL_H/2))
y0=96+760*2+16
body.append('<text x="40" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">深度色阶（近→远）：</text>'%(y0+12))
for li,c in enumerate(LEVEL_COL):
    body.append('<rect x="%d" y="%d" width="44" height="4" fill="%s"/>'%(210+li*66,y0+4,c))
body.append('<text x="1440" y="%d" text-anchor="end" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">完整边 %d ｜ %d v / %d f ｜ Σχ %d · 边界 %d · 线层自检 %d/%d</text>'%(
    y0+12,E,G['V'],G['F'],G['chi'],G['BND'],G['selfcheck']['pass_n'],G['selfcheck']['check_n']))
body.append('<text x="40" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">等分 %d 环 × %d 点 ｜ 段内等分 / 镜像相位 / 闭合 seam / 插值残差 全由线层判据复核 ｜ 圆为视觉相，不进几何真源</text>'%(y0+38,G['n_ring'],G['seg']))
svg='\n'.join(head+body+paths+['</svg>'])
SVG=os.path.join(A,"线源铸铁壶_完整拓扑线框四视图.svg");open(SVG,'w',encoding='utf-8').write(svg)
# ---- PNG ----
im=Image.new('RGB',(Wi,Hi),(248,245,236));d=ImageDraw.Draw(im)
d.text((740,42),'线源铸铁壶 · 圆是线的极致视觉状态 · 矢量完整拓扑四视图',font=f(28),fill=(51,50,47),anchor='mm')
d.text((740,70),'同一份线源网格正交派生 ｜ %d 环 × %d 点折线 ｜ 全部 %d 条唯一面边，不抽稀'%(G['n_ring'],G['seg'],E),font=f(15),fill=(120,118,112),anchor='mm')
for i,v in enumerate(VIEWS):
    o=ORIGIN[i];d.rectangle([o[0],o[1],o[0]+CELL_W,o[1]+CELL_H],fill=(251,249,242),outline=(217,210,192))
    d.text((o[0]+CELL_W/2,o[1]+26),v['title'],font=f(17),fill=(51,50,47),anchor='mm')
    cx,cy=o[0]+CELL_W/2,o[1]+CELL_H/2
    d.line([cx,o[1]+40,cx,o[1]+CELL_H-30],fill=(201,185,164));d.line([o[0]+30,cy,o[0]+CELL_W-30,cy],fill=(201,185,164))
    for li in range(5):
        col=tuple(int(LEVEL_COL[li][j:j+2],16) for j in (1,3,5))
        for a,b in EDGES:
            dep=(v['d'][a]+v['d'][b])/2
            if min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))!=li:continue
            x1,y1=to_sv(v,i,a);x2,y2=to_sv(v,i,b);d.line([x1,y1,x2,y2],fill=col)
d.text((40,y0+12),'深度色阶（近→远）：',font=f(13),fill=(120,118,112))
for li,c in enumerate(LEVEL_COL):d.rectangle([210+li*66,y0+4,210+li*66+44,y0+8],fill=tuple(int(c[j:j+2],16) for j in (1,3,5)))
d.text((1440,y0+12),'完整边 %d ｜ %d v / %d f ｜ Σχ %d · 边界 %d · 线层自检 %d/%d'%(E,G['V'],G['F'],G['chi'],G['BND'],G['selfcheck']['pass_n'],G['selfcheck']['check_n']),font=f(13),fill=(120,118,112),anchor='ra')
d.text((40,y0+38),'等分 %d 环 × %d 点 ｜ 线层判据复核 ｜ 圆为视觉相，不进几何真源'%(G['n_ring'],G['seg']),font=f(13),fill=(120,118,112))
PNG=os.path.join(A,"线源铸铁壶_完整拓扑线框四视图.png");im.save(PNG,'PNG',optimize=True)
META=dict(svg=os.path.basename(SVG),png=os.path.basename(PNG),svg_bytes=os.path.getsize(SVG),png_bytes=os.path.getsize(PNG),
 W=Wi,H=Hi,scale=SCALE,views=[v['title'] for v in VIEWS],n_edges=E,n_segments=4*E,n_levels=5,n_paths=len(paths),
 honest='完整边集由成品线源网格真算；深度色阶为可视化分层，不改几何；读数非实物取样')
json.dump(META,open(os.path.join(A,'line_topo_views.json'),'w'),ensure_ascii=False,indent=1)
print('LINE_SVG',META['svg_bytes'],'bytes ·',E,'边 × 4 =',META['n_segments'],'线段 · paths',len(paths))
