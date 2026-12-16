# -*- coding: utf-8 -*-
"""v4.0 · 一型三相矢量十二格：3 态 × 4 视，同比例、深度五档、赭线叠加层分画

渲染图证「象」、线框证「形没漂」；每态 7564 边 × 4 视全画，不抽稀。
输出 铸铁壶_一型三相_矢量十二格.svg / .png / family_topo_views.json
"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n),encoding="utf-8"))
FAM=J("geom_family.json");S=FAM["states"];SP=J("family_spec.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'];OC='#a8482f'
KEYS=["P6","P7","P9"]
NAMES={"P6":"UV 密度分割 41.5%","P7":"竖线密度峰 27.7%","P9":"梯度边缘异质 32.6%"}
YAWT,PITT=35*math.pi/180,22*math.pi/180
def rotT(A_):
    A_=np.asarray(A_,float);x,y,z=A_[:,0],A_[:,1],A_[:,2];cy,sy=math.cos(YAWT),math.sin(YAWT);cp,sp=math.cos(PITT),math.sin(PITT)
    X=x*cy+z*sy;Z=-x*sy+z*cy;return np.column_stack([X,y*cp-Z*sp,y*sp+Z*cp])
CW,CH=440,470;GX,GY=24,18;HEAD=96;FOOT=74
W=4*CW+5*GX;Htot=HEAD+3*(CH+GY)+FOOT;SCL=118.
def views(g):
    V=np.array(g["verts"],float);RT=rotT(V)
    return [dict(t='① 正视 FRONT',p=V[:,[0,1]],d=V[:,2],o=lambda q:[q[0],q[1]],key='front'),
            dict(t='② 侧视 SIDE',p=V[:,[2,1]],d=V[:,0],o=lambda q:[q[2],q[1]],key='side'),
            dict(t='③ 俯视 TOP',p=np.column_stack([V[:,0],-V[:,2]]),d=V[:,1],o=lambda q:[q[0],-q[2]],key='top'),
            dict(t='④ 轴测 ISO',p=RT[:,[0,1]],d=RT[:,2],o=lambda q:rotT(np.array([q],float))[0][:2],key='iso')]
def xy(v,i,q,ox,oy):
    p=v['p'][q];return (ox+CW/2+(p[0]-v['cx'])*SCL,oy+CH/2-(p[1]-v['cy'])*SCL)
def xyO(v,q,ox,oy):
    p=np.array(v['o'](q),float);return (ox+CW/2+(p[0]-v['cx'])*SCL,oy+CH/2-(p[1]-v['cy'])*SCL)
def ovl(g):
    o=g["overlay"];return [o["vine"]["points"]]+o["drops"]["rings"]+o["holes"]["rings"]+[o["plaque"]["frame"]]
head=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(W,Htot,W,Htot),
 '<rect width="%d" height="%d" fill="#f8f5ec"/>'%(W,Htot),
 '<text x="%d" y="34" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="26" fill="#33322f">铸铁壶升级 · 一型三相 · 剖面区间族（PROVISIONAL）</text>'%(W/2),
 '<text x="%d" y="64" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#78746b">借上游「一型六相 · 单变量原则」口径：唯一变量＝归一化剖面折线 r(t)；同比例 SCL=118 · 深度五档 · 赭线为线相位叠加层（不进网格）</text>'%(W/2),
 '<text x="%d" y="86" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#a8482f">三态 V/F/E 全同 3698/3880/7564 · Σχ 14 · 边界 0 · 区间 [27.7%%, 35.9%%] · 不取平均、不选真值、形制判定暂停</text>'%(W/2)]
body=[];paths=[];nseg=0;novl=0
for ri,k in enumerate(KEYS):
    g=S[k];VS=views(g);E=g["edges"];LINES=ovl(g);oy=HEAD+ri*(CH+GY)
    for v in VS:
        P=v['p'];v['cx']=(P[:,0].min()+P[:,0].max())/2;v['cy']=(P[:,1].min()+P[:,1].max())/2
        v['dmin'],v['dmax']=float(v['d'].min()),float(v['d'].max())
    for ci,v in enumerate(VS):
        ox=GX+ci*(CW+GX)
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fbf9f2" stroke="#d9d2c0"/>'%(ox,oy,CW,CH))
        body.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#33322f">%s · %s</text>'%(ox+CW/2,oy+20,v['t'],k))
        bk=[[] for _ in range(5)]
        for a,b in E:
            dep=(v['d'][a]+v['d'][b])/2;li=min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))
            x1,y1=xy(v,ci,a,ox,oy);x2,y2=xy(v,ci,b,ox,oy);bk[li].append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
        for li,seg in enumerate(bk):
            paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.3f"/>'%(''.join(seg),LC[li],.30*(1+.12*li)));nseg+=len(seg)
        seg=[]
        for L in LINES:
            for j in range(len(L)-1):
                x1,y1=xyO(v,L[j],ox,oy);x2,y2=xyO(v,L[j+1],ox,oy);seg.append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
        paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.95"/>'%(''.join(seg),OC));novl+=len(seg)
    body.append('<text x="%d" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#a8482f">%s ｜ %s ｜ HALF %.1fpx · 几何收窄 %.1f%% · ring_sha %s</text>'%(
        GX,oy+CH+13,k,NAMES[k],g["half_px"],g["narrow_pct"],g["ring_sha"]))
y0=HEAD+3*(CH+GY)
body.append('<text x="%d" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">线框证「形没漂」：三态 faces/edges 逐字节全同，仅 verts 随 r(t) 变；P7 态与既有 v3.6 主网格逐值相同。</text>'%(GX,y0+18))
body.append('<text x="%d" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">profile-family-spec-v1 ｜ 三套剖面同源 AI 概念图、P9 非人工金标 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成</text>'%(GX,y0+42))
svg='\n'.join(head+body+paths+['</svg>'])
SVG=os.path.join(A,"铸铁壶_一型三相_矢量十二格.svg");open(SVG,'w',encoding='utf-8').write(svg)
# PNG
im=Image.new('RGB',(W,Htot),(248,245,236));d=ImageDraw.Draw(im)
d.text((W/2,34),'铸铁壶升级 · 一型三相 · 剖面区间族（PROVISIONAL）',font=f(26),fill=(51,50,47),anchor='mm')
d.text((W/2,64),'唯一变量＝归一化剖面折线 r(t)；同比例 SCL=118 · 深度五档 · 赭线为线相位叠加层',font=f(14),fill=(120,118,112),anchor='mm')
d.text((W/2,86),'三态 V/F/E 全同 3698/3880/7564 · 区间 [27.7%%, 35.9%%] · 不取平均、不选真值、形制判定暂停',font=f(14),fill=(168,72,47),anchor='mm')
for ri,k in enumerate(KEYS):
    g=S[k];VS=views(g);oy=HEAD+ri*(CH+GY)
    for v in VS:
        P=v['p'];v['cx']=(P[:,0].min()+P[:,0].max())/2;v['cy']=(P[:,1].min()+P[:,1].max())/2
        v['dmin'],v['dmax']=float(v['d'].min()),float(v['d'].max())
    for ci,v in enumerate(VS):
        ox=GX+ci*(CW+GX);d.rectangle([ox,oy,ox+CW,oy+CH],fill=(251,249,242),outline=(217,210,192))
        d.text((ox+CW/2,oy+20),v['t']+' · '+k,font=f(14),fill=(51,50,47),anchor='mm')
        for li in range(5):
            col=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
            for a,b in g["edges"]:
                dep=(v['d'][a]+v['d'][b])/2
                if min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))!=li:continue
                d.line([xy(v,ci,a,ox,oy),xy(v,ci,b,ox,oy)],fill=col)
        for L in ovl(g):
            for j in range(len(L)-1):d.line([xyO(v,L[j],ox,oy),xyO(v,L[j+1],ox,oy)],fill=(168,72,47))
    d.text((GX,oy+CH+13),'%s ｜ %s ｜ HALF %.1fpx · 几何收窄 %.1f%% · ring_sha %s'%(k,NAMES[k],g["half_px"],g["narrow_pct"],g["ring_sha"]),font=f(13),fill=(168,72,47))
d.text((GX,y0+18),'线框证「形没漂」：三态 faces/edges 逐字节全同，仅 verts 随 r(t) 变；P7 态与 v3.6 主网格逐值相同。',font=f(13),fill=(120,118,112))
d.text((GX,y0+42),'profile-family-spec-v1 ｜ 三套剖面同源 AI 概念图、P9 非人工金标 ｜ 2 项 BLOCKED_EXTERNAL 未解除 ｜ 不得标复刻完成',font=f(13),fill=(120,118,112))
PNG=os.path.join(A,"铸铁壶_一型三相_矢量十二格.png");im.save(PNG,'PNG',optimize=True)
META=dict(svg=os.path.basename(SVG),png=os.path.basename(PNG),svg_bytes=os.path.getsize(SVG),png_bytes=os.path.getsize(PNG),
 W=W,H=Htot,views=12,states=KEYS,scale=SCL,n_edges=7564,
 n_segments=nseg,n_overlay_segments=novl,n_paths=len(paths),
 honest='每态 7564 边×4 视全画不抽稀；赭线叠加层不进网格账；深度五档为可视化分层不改几何')
json.dump(META,open(os.path.join(A,'family_topo_views.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('FAMILY_SVG',META['svg_bytes'],'bytes · paths',len(paths),'· 网格线段',nseg,'· 赭线段',novl)
