# -*- coding: utf-8 -*-
"""莫比乌斯三态 · 矢量完整拓扑线框十二格（3 态 × 4 视）

同一份相位规则，单变量只动 τ；每格全部唯一面边逐视全画，不抽稀。
深度五档色阶只作可视化分层，不改几何。纯 path，无位图无外链。
输出 莫比乌斯三态_矢量拓扑十二格.svg / .png / mobius_topo_views.json
"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
G=json.load(open(os.path.join(A,"mobius_geom.json")));ST=G["states"]
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0']
YAW=35*math.pi/180;PIT=22*math.pi/180
def rotT(V):
    V=np.asarray(V,float);x,y,z=V[:,0],V[:,1],V[:,2]
    cy,sy=math.cos(YAW),math.sin(YAW);cp,sp=math.cos(PIT),math.sin(PIT)
    X=x*cy+z*sy;Z=-x*sy+z*cy
    return np.column_stack([X,y*cp-Z*sp,y*sp+Z*cp])
VIEWS=[('① 正视',lambda V:(V[:,[0,1]],V[:,2])),
       ('② 侧视',lambda V:(V[:,[2,1]],V[:,0])),
       ('③ 俯视',lambda V:(np.column_stack([V[:,0],-V[:,2]]),V[:,1])),
       ('④ 轴测',lambda V:(rotT(V)[:,[0,1]],rotT(V)[:,2]))]
CW,CH=340,320;OX,OY=30,120;GAPX,GAPY=14,42
Wi,Hi=1440,1180;SCL=118
for si,s in enumerate(ST):
    V=np.array(s["verts"])
    s["_views"]=[]
    for name,fn in VIEWS:
        P,D=fn(V);s["_views"].append(dict(name=name,P=P,D=D,
          cx=(P[:,0].min()+P[:,0].max())/2,cy=(P[:,1].min()+P[:,1].max())/2,
          dmin=float(D.min()),dmax=float(D.max())))
def cell_xy(s,vi,q):
    oX=OX+vi*(CW+GAPX);oY=OY+si_*(CW+GAPY)  # si_ 在循环里注入
    v=s["_views"][vi];p=v["P"][q]
    return (oX+CW/2+(p[0]-v["cx"])*SCL,oY+CH/2-(p[1]-v["cy"])*SCL)
# ---- SVG ----
head=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(Wi,Hi,Wi,Hi),
 '<rect width="%d" height="%d" fill="#f8f5ec"/>'%(Wi,Hi),
 '<text x="720" y="38" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="26" fill="#33322f">线的相位能力测试 · 莫比乌斯三态 · 矢量完整拓扑十二格</text>',
 '<text x="720" y="66" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="15" fill="#78746b">单变量只动 twist τ ｜ 三态 V/E/F/χ 全同 ｜ 每格全部 %d 条唯一面边，不抽稀</text>'%ST[0]["E"]]
body=[];paths=[];si_=0
for si,s in enumerate(ST):
    si_=si;oY=OY+si*(CW+GAPY)
    body.append('<text x="30" y="%d" font-family="WenQuanYi Micro Hei" font-size="18" fill="#a8482f">%s ｜ 边界回路 %d ｜ 可定向 %s ｜ cosτ %+.0f ｜ 缝定向 %+d</text>'%(
        oY-14,s["name"],s["loops"],"是" if s["orient"] else "否",s["cos_tau"],s["seam_orient"]))
    for vi,v in enumerate(s["_views"]):
        oX=OX+vi*(CW+GAPX)
        body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fbf9f2" stroke="#d9d2c0"/>'%(oX,oY,CW,CH))
        body.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#33322f">%s</text>'%(oX+CW/2,oY+20,v["name"]))
        bk=[[] for _ in range(5)]
        for a,b in s["edges"]:
            dep=(v["D"][a]+v["D"][b])/2
            li=min(4,int((dep-v["dmin"])/(v["dmax"]-v["dmin"]+1e-12)*5))
            x1,y1=cell_xy(s,vi,a);x2,y2=cell_xy(s,vi,b)
            bk[li].append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
        for li,seg in enumerate(bk):
            paths.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.3f"/>'%(''.join(seg),LC[li],.32*(1+.12*li)))
y0=OY+3*(CW+GAPY)+6
body.append('<text x="30" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">深度色阶（近→远）：</text>'%(y0+12))
for li,c in enumerate(LC):body.append('<rect x="%d" y="%d" width="44" height="4" fill="%s"/>'%(210+li*66,y0+4,c))
body.append('<text x="1410" y="%d" text-anchor="end" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">%d v / %d f / %d e ｜ 自检 %d/%d ｜ 圆为线等分视觉相，不进几何真源</text>'%(
    y0+12,ST[0]["V"],ST[0]["F"],ST[0]["E"],G["selfcheck"]["pass_n"],G["selfcheck"]["check_n"]))
svg='\n'.join(head+body+paths+['</svg>'])
SVG=os.path.join(A,"莫比乌斯三态_矢量拓扑十二格.svg");open(SVG,'w',encoding='utf-8').write(svg)
# ---- PNG ----
im=Image.new('RGB',(Wi,Hi),(248,245,236));d=ImageDraw.Draw(im)
d.text((720,38),'线的相位能力测试 · 莫比乌斯三态 · 矢量完整拓扑十二格',font=f(26),fill=(51,50,47),anchor='mm')
d.text((720,66),'单变量只动 twist τ ｜ 三态 V/E/F/χ 全同 ｜ 每格全部 %d 条唯一面边，不抽稀'%ST[0]['E'],font=f(15),fill=(120,118,112),anchor='mm')
for si,s in enumerate(ST):
    si_=si;oY=OY+si*(CW+GAPY)
    d.text((30,oY-14),'%s ｜ 边界回路 %d ｜ 可定向 %s ｜ cosτ %+.0f ｜ 缝定向 %+d'%(
        s['name'],s['loops'],'是' if s['orient'] else '否',s['cos_tau'],s['seam_orient']),font=f(18),fill=(168,72,47))
    for vi,v in enumerate(s['_views']):
        oX=OX+vi*(CW+GAPX)
        d.rectangle([oX,oY,oX+CW,oY+CH],fill=(251,249,242),outline=(217,210,192))
        d.text((oX+CW/2,oY+20),v['name'],font=f(14),fill=(51,50,47),anchor='mm')
        for li in range(5):
            col=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
            for a,b in s['edges']:
                dep=(v['D'][a]+v['D'][b])/2
                if min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))!=li:continue
                x1,y1=cell_xy(s,vi,a);x2,y2=cell_xy(s,vi,b);d.line([x1,y1,x2,y2],fill=col)
y0=OY+3*(CW+GAPY)+6
d.text((30,y0+12),'深度色阶（近→远）：',font=f(13),fill=(120,118,112))
for li,c in enumerate(LC):d.rectangle([210+li*66,y0+4,210+li*66+44,y0+8],fill=tuple(int(c[j:j+2],16) for j in (1,3,5)))
d.text((1410,y0+12),'%d v / %d f / %d e ｜ 自检 %d/%d ｜ 圆为线等分视觉相'%(ST[0]['V'],ST[0]['F'],ST[0]['E'],G['selfcheck']['pass_n'],G['selfcheck']['check_n']),font=f(13),fill=(120,118,112),anchor='ra')
PNG=os.path.join(A,"莫比乌斯三态_矢量拓扑十二格.png");im.save(PNG,'PNG',optimize=True)
META=dict(svg=os.path.basename(SVG),png=os.path.basename(PNG),svg_bytes=os.path.getsize(SVG),png_bytes=os.path.getsize(PNG),
 W=Wi,H=Hi,cells=12,n_edges=ST[0]['E'],n_segments=12*ST[0]['E'],n_levels=5,n_paths=len(paths),
 honest='完整边集由成品三态网格真算；深度色阶可视化分层不改几何；τ 为程序给定相位，非图像反推')
json.dump(META,open(os.path.join(A,'mobius_topo_views.json'),'w'),ensure_ascii=False,indent=1)
print('MOBIUS_SVG',META['svg_bytes'],'bytes · 12 格 ×',ST[0]['E'],'边 =',META['n_segments'],'线段 · paths',len(paths))
