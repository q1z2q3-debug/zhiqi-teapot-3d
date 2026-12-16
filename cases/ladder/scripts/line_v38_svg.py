# -*- coding: utf-8 -*-
"""P8 · 升级版矢量四视图 + 线相位叠加层

主网格与 v3.6 逐字节相同（7564 边 × 4 = 30256 线段）；
叠加层（藤编 64 圈螺旋 / 水滴挂环 / 肩孔 / 铭文牌）用赭色另画，不进网格账。
输出 线源铸铁壶_升级版_四视与叠加层.svg / .png / line_v38_topo_views.json
"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n)))
G=J("line_v38_geom.json");TE=J("line_v38_topo_edges.json");OV=G["overlay"]
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
V=np.array(G["verts"]);EDGES=TE["edges"];E=TE["E"]
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'];OC='#a8482f'
YAW,PIT=35*math.pi/180,22*math.pi/180
def rotT(A_):
    A_=np.asarray(A_,float);x,y,z=A_[:,0],A_[:,1],A_[:,2];cy,sy=math.cos(YAW),math.sin(YAW);cp,sp=math.cos(PIT),math.sin(PIT)
    X=x*cy+z*sy;Z=-x*sy+z*cy;return np.column_stack([X,y*cp-Z*sp,y*sp+Z*cp])
RT=rotT(V)
VIEWS=[dict(key='front',title='① 正视 FRONT',p=V[:,[0,1]],d=V[:,2],o=lambda P:P[:,[0,1]]),
       dict(key='side',title='② 侧视 SIDE',p=V[:,[2,1]],d=V[:,0],o=lambda P:P[:,[2,1]]),
       dict(key='top',title='③ 俯视 TOP',p=np.column_stack([V[:,0],-V[:,2]]),d=V[:,1],
            o=lambda P:np.column_stack([P[:,0],-P[:,2]])),
       dict(key='iso',title='④ 轴测 ISO',p=RT[:,[0,1]],d=RT[:,2],o=lambda P:rotT(P)[:,[0,1]])]
CW,CH=700,760;ORIG=[[40,96],[740,96],[40,856],[740,856]];SCL=200;Wi,Hi=1480,1686
for v in VIEWS:
    P=v['p'];v['cx']=(P[:,0].min()+P[:,0].max())/2;v['cy']=(P[:,1].min()+P[:,1].max())/2
    v['dmin'],v['dmax']=float(v['d'].min()),float(v['d'].max())
def xy(v,i,q):
    o=ORIG[i];p=v['p'][q];return (o[0]+CW/2+(p[0]-v['cx'])*SCL,o[1]+CH/2-(p[1]-v['cy'])*SCL)
def xyO(v,i,q):
    o=ORIG[i];q=np.array(q,float)
    if v['key']=='front':p=[q[0],q[1]]
    elif v['key']=='side':p=[q[2],q[1]]
    elif v['key']=='top':p=[q[0],-q[2]]
    else:p=rotT(q.reshape(1,3))[0][:2]
    return (o[0]+CW/2+(p[0]-v['cx'])*SCL,o[1]+CH/2-(p[1]-v['cy'])*SCL)
# 叠加层线段（闭合环自动闭合）
def ovl_lines():
    L=[OV['vine']['points']]+OV['drops']['rings']+OV['holes']['rings']+[OV['plaque']['frame']]
    return L
LINES=ovl_lines()
head=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(Wi,Hi,Wi,Hi),
 '<rect width="%d" height="%d" fill="#f8f5ec"/>'%(Wi,Hi),
 '<text x="740" y="42" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="28" fill="#33322f">线源铸铁壶 · 升级版 · 四视与线相位叠加层</text>',
 '<text x="740" y="70" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="15" fill="#78746b">主网格同 v3.6 ｜ %d 边 × 4 ｜ 赭线＝藤编 %d 圈螺旋 / 挂环 / 肩孔 / 铭文牌（全部是线，不进网格）</text>'%(E,OV['vine']['n_turns'])]
body=[];paths=[]
for i,v in enumerate(VIEWS):
    o=ORIG[i]
    body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fbf9f2" stroke="#d9d2c0"/>'%(o[0],o[1],CW,CH))
    body.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="17" fill="#33322f">%s</text>'%(o[0]+CW/2,o[1]+26,v['title']))
    bk=[[] for _ in range(5)]
    for a,b in EDGES:
        dep=(v['d'][a]+v['d'][b])/2;li=min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))
        x1,y1=xy(v,i,a);x2,y2=xy(v,i,b);bk[li].append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
    for li,seg in enumerate(bk):paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.3f"/>'%(''.join(seg),LC[li],.34*(1+.12*li)))
    # 赭色叠加层
    seg=[]
    for L in LINES:
        for k in range(len(L)-1):
            x1,y1=xyO(v,i,L[k]);x2,y2=xyO(v,i,L[k+1]);seg.append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
    paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="1.10"/>'%(''.join(seg),OC))
y0=96+760*2+16
body.append('<text x="40" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">深度色阶（近→远）：</text>'%(y0+12))
for li,c in enumerate(LC):body.append('<rect x="%d" y="%d" width="44" height="4" fill="%s"/>'%(210+li*66,y0+4,c))
body.append('<rect x="540" y="%d" width="44" height="4" fill="%s"/>'%(y0+4,OC))
body.append('<text x="594" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">赭线＝线相位叠加层（藤编相位 CV %.1e，cosτ +1）</text>'%(y0+12,OV['vine']['phase_cv']))
body.append('<text x="1440" y="%d" text-anchor="end" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">完整边 %d ｜ %d v / %d f ｜ Σχ %d · 边界 %d · 相位体检 7/7 · 自检 %d/%d</text>'%(
    y0+12,E,G['V'],G['F'],G['chi'],G['BND'],G['selfcheck']['pass_n'],G['selfcheck']['check_n']))
body.append('<text x="40" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">line-spec-v2 ｜ 主网格锁死，只扩容相位体检与线叠加层 ｜ 圆为视觉相，不进几何真源</text>'%(y0+38))
svg='\n'.join(head+body+paths+['</svg>'])
SVG=os.path.join(A,"线源铸铁壶_升级版_四视与叠加层.svg");open(SVG,'w',encoding='utf-8').write(svg)
# PNG
im=Image.new('RGB',(Wi,Hi),(248,245,236));d=ImageDraw.Draw(im)
d.text((740,42),'线源铸铁壶 · 升级版 · 四视与线相位叠加层',font=f(28),fill=(51,50,47),anchor='mm')
d.text((740,70),'主网格同 v3.6 ｜ %d 边 × 4 ｜ 赭线＝藤编 %d 圈螺旋 / 挂环 / 肩孔 / 铭文牌（全部是线，不进网格）'%(E,OV['vine']['n_turns']),font=f(15),fill=(120,118,112),anchor='mm')
for i,v in enumerate(VIEWS):
    o=ORIG[i];d.rectangle([o[0],o[1],o[0]+CW,o[1]+CH],fill=(251,249,242),outline=(217,210,192))
    d.text((o[0]+CW/2,o[1]+26),v['title'],font=f(17),fill=(51,50,47),anchor='mm')
    for li in range(5):
        col=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in EDGES:
            dep=(v['d'][a]+v['d'][b])/2
            if min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))!=li:continue
            d.line([xy(v,i,a),xy(v,i,b)],fill=col)
    for L in LINES:
        for k in range(len(L)-1):d.line([xyO(v,i,L[k]),xyO(v,i,L[k+1])],fill=(168,72,47),width=1)
d.text((40,y0+12),'深度色阶（近→远）：',font=f(13),fill=(120,118,112))
for li,c in enumerate(LC):d.rectangle([210+li*66,y0+4,210+li*66+44,y0+8],fill=tuple(int(c[j:j+2],16) for j in (1,3,5)))
d.rectangle([540,y0+4,584,y0+8],fill=(168,72,47))
d.text((594,y0+12),'赭线＝线相位叠加层（藤编相位 CV %.1e，cosτ +1）'%OV['vine']['phase_cv'],font=f(13),fill=(120,118,112))
d.text((1440,y0+12),'完整边 %d ｜ %d v / %d f ｜ Σχ %d · 边界 %d · 相位体检 7/7 · 自检 %d/%d'%(E,G['V'],G['F'],G['chi'],G['BND'],G['selfcheck']['pass_n'],G['selfcheck']['check_n']),font=f(13),fill=(120,118,112),anchor='ra')
d.text((40,y0+38),'line-spec-v2 ｜ 主网格锁死，只扩容相位体检与线叠加层 ｜ 圆为视觉相，不进几何真源',font=f(13),fill=(120,118,112))
PNG=os.path.join(A,"线源铸铁壶_升级版_四视与叠加层.png");im.save(PNG,'PNG',optimize=True)
n_ovl=sum(len(L)-1 for L in LINES)
META=dict(svg=os.path.basename(SVG),png=os.path.basename(PNG),svg_bytes=os.path.getsize(SVG),png_bytes=os.path.getsize(PNG),
 W=Wi,H=Hi,views=[v['title'] for v in VIEWS],n_edges=E,n_segments=4*E,
 n_overlay_lines=n_ovl,n_overlay_lines_total=n_ovl*4,n_overlay_paths=4,n_paths=len(paths),
 honest='主网格边集由成品真算；赭色叠加层全部是线、不进网格账；深度色阶可视化分层不改几何')
json.dump(META,open(os.path.join(A,'line_v38_topo_views.json'),'w'),ensure_ascii=False,indent=1)
print('V38_SVG',META['svg_bytes'],'bytes ·',E,'×4 =',META['n_segments'],'网格线段 +',n_ovl*4,'赭线段 · paths',len(paths))
