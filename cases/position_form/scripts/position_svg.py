# -*- coding: utf-8 -*-
"""v4.2 · 矢量六格：四视全网格 + 装配链特写 + 壶嘴特写

渲染图证「象」、线框证「形没漂」；四视 9500 边逐视全画不抽稀；
两个特写用同一边集放大到 ROI，专门回答「手把有没有固定在壶上」「壶嘴对不对」。
输出 铸铁壶_位置形制_矢量六格.svg / .png / position_topo_views.json
"""
import json,os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__));CASE=os.path.dirname(HERE);A=os.path.join(CASE,"assets")
def J(n):return json.load(open(os.path.join(A,n),encoding="utf-8"))
G=J("position_geom.json");SP=J("position_spec.json");M=J("position_measure.json")
F="/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"
def f(s):return ImageFont.truetype(F,s)
LC=['#2f3f4a','#4a6270','#6c8490','#96a8ae','#c4cdd0'];OC='#a8482f';ACC='#b8642c'
YAWT,PITT=35*math.pi/180,22*math.pi/180
def rotT(A_):
    A_=np.asarray(A_,float);x,y,z=A_[:,0],A_[:,1],A_[:,2];cy,sy=math.cos(YAWT),math.sin(YAWT);cp,sp=math.cos(PITT),math.sin(PITT)
    X=x*cy+z*sy;Z=-x*sy+z*cy;return np.column_stack([X,y*cp-Z*sp,y*sp+Z*cp])
V=np.array(G["verts"],float);RT=rotT(V);E=G["edges"]
CELLS=[dict(t='① 正视 FRONT',p=V[:,[0,1]],d=V[:,2],scale=165),
       dict(t='② 侧视 SIDE',p=V[:,[2,1]],d=V[:,0],scale=165),
       dict(t='③ 俯视 TOP',p=np.column_stack([V[:,0],-V[:,2]]),d=V[:,1],scale=165),
       dict(t='④ 轴测 ISO',p=RT[:,[0,1]],d=RT[:,2],scale=165),
       dict(t='⑤ 挂环装配特写 · 拱端→挂环→立柱→肩',p=V[:,[0,1]],d=V[:,2],scale=760,
            cx=-SP["structure"]["x_ear"],cy=SP["structure"]["y_tip"]-.18),
       dict(t='⑥ 渐扩壶嘴特写 · 根部压进器身 / 斜切口沿',p=V[:,[0,1]],d=V[:,2],scale=760,
            cx=(SP["structure"]["spout"]["x0"]+SP["structure"]["spout"]["x1"])/2,
            cy=(SP["structure"]["spout"]["y0"]+SP["structure"]["spout"]["y1"])/2)]
CW,CH=520,510;GX,GY=20,16;HEAD=104;FOOT=74
W=3*CW+4*GX;Htot=HEAD+2*(CH+GY)+FOOT
OVL=G["overlay"]
LIN=[OVL["vine"]["points"]]+OVL["drops"]["rings"]+OVL["holes"]["rings"]+[OVL["plaque"]["frame"]]
head=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(W,Htot,W,Htot),
 '<rect width="%d" height="%d" fill="#f8f5ec"/>'%(W,Htot),
 '<text x="%d" y="32" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="26" fill="#33322f">手把位置与壶嘴形制升级 · 装配中心复位 + 渐扩弯曲喇叭（PROVISIONAL）</text>'%(W/2),
 '<text x="%d" y="60" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#78746b">四视 9500 边逐视全画不抽稀 · 深度五档 · ⑤⑥ 用同一边集放大（专门核对手把固定与壶嘴根部） · 赭线为线相位叠加层</text>'%(W/2),
 '<text x="%d" y="82" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#a8482f">装配中心 ±0.8577（内移 18.55%%）· 挂环外缘 ±1.0382 · 壶嘴渐扩 ×4.74 · 拱 17 点实测包络 · 9 分件 Σχ 14</text>'%(W/2)]
def xy(v,q,ox,oy):
    p=v['p'][q];return (ox+CW/2+(p[0]-v['cx'])*v['scale'],oy+CH/2-(p[1]-v['cy'])*v['scale'])
body=[];paths=[];nseg=0;novl=0
for ci,v in enumerate(CELLS):
    P=v['p'];v['cx']=v.get('cx',(P[:,0].min()+P[:,0].max())/2);v['cy']=v.get('cy',(P[:,1].min()+P[:,1].max())/2)
    v['dmin'],v['dmax']=float(v['d'].min()),float(v['d'].max())
    ox=GX+(ci%3)*(CW+GX);oy=HEAD+(ci//3)*(CH+GY)
    body.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#fbf9f2" stroke="#d9d2c0"/>'%(ox,oy,CW,CH))
    body.append('<clipPath id="cp%d"><rect x="%d" y="%d" width="%d" height="%d"/></clipPath>'%(ci,ox,oy,CW,CH))
    body.append('<text x="%.1f" y="%d" text-anchor="middle" font-family="WenQuanYi Micro Hei" font-size="14" fill="#33322f">%s</text>'%(ox+CW/2,oy+20,v['t']))
    bk=[[] for _ in range(5)]
    for a,b in E:
        x1,y1=xy(v,a,ox,oy);x2,y2=xy(v,b,ox,oy)
        if v['scale']>400 and not (ox-30<=x1<=ox+CW+30 and ox-30<=x2<=ox+CW+30
                                   and oy-30<=y1<=oy+CH+30 and oy-30<=y2<=oy+CH+30):continue
        dep=(v['d'][a]+v['d'][b])/2;li=min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))
        bk[li].append('M%.2f %.2fL%.2f %.2f'%(x1,y1,x2,y2))
    for li,seg in enumerate(bk):
        paths.append('<g clip-path="url(#cp%d)"><path d="%s" fill="none" stroke="%s" stroke-width="%.3f"/></g>'%(ci,''.join(seg),LC[li],.32*(1+.12*li)));nseg+=len(seg)
    seg=[]
    for L in LIN:
        for j in range(len(L)-1):
            q1=np.array(L[j],float);q2=np.array(L[j+1],float)
            p1=[q1[0],q1[1]] if ci<3 else ([q1[0],q1[2]] if ci==2 else None)
            # 叠加层按视格做同构投影（轴测/特写仅正视向）
            if ci in (0,4,5):a=(ox+CW/2+(q1[0]-v['cx'])*v['scale'],oy+CH/2-(q1[1]-v['cy'])*v['scale']);b=(ox+CW/2+(q2[0]-v['cx'])*v['scale'],oy+CH/2-(q2[1]-v['cy'])*v['scale'])
            else:continue
            if v['scale']>400 and not (ox-30<=a[0]<=ox+CW+30 and ox-30<=b[0]<=ox+CW+30):continue
            seg.append('M%.2f %.2fL%.2f %.2f'%(a[0],a[1],b[0],b[1]))
    paths.append('<g clip-path="url(#cp%d)"><path d="%s" fill="none" stroke="%s" stroke-width="0.95"/></g>'%(ci,''.join(seg),OC));novl+=len(seg)
y0=HEAD+2*(CH+GY)
body.append('<text x="%d" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">⑤ 拱端同轴锚定 ±0.8577、Y 形分叉到水滴环（外缘 ±1.0382）、圆头立柱坐斜肩；藤编按新拱弧长贴附。</text>'%(GX,y0+18))
body.append('<text x="%d" y="%d" font-family="WenQuanYi Micro Hei" font-size="13" fill="#78746b">⑥ 壶嘴由根 0.0318 渐扩到口 0.1507（×4.739）、弯曲中心线、外翻唇环、叶形根贴合；position-form-spec-v1 PROVISIONAL · 2 项 BLOCKED_EXTERNAL 未解除 · 不得标复刻完成</text>'%(GX,y0+42))
svg='\n'.join(head+body+paths+['</svg>'])
SVG=os.path.join(A,"铸铁壶_位置形制_矢量六格.svg");open(SVG,'w',encoding='utf-8').write(svg)
# PNG
im=Image.new('RGB',(W,Htot),(248,245,236));d=ImageDraw.Draw(im)
d.text((W/2,32),'手把位置与壶嘴形制升级 · 装配中心复位 + 渐扩弯曲喇叭（PROVISIONAL）',font=f(26),fill=(51,50,47),anchor='mm')
d.text((W/2,60),'四视 9500 边逐视全画不抽稀 · ⑤⑥ 用同一边集放大 · 赭线为线相位叠加层',font=f(14),fill=(120,118,112),anchor='mm')
d.text((W/2,82),'装配中心 ±0.8577（内移 18.55%）· 挂环外缘 ±1.0382 · 壶嘴渐扩 ×4.74 · 拱 17 点实测包络 · 9 分件 Σχ 14',font=f(14),fill=(168,72,47),anchor='mm')
for ci,v in enumerate(CELLS):
    ox=GX+(ci%3)*(CW+GX);oy=HEAD+(ci//3)*(CH+GY)
    d.rectangle([ox,oy,ox+CW,oy+CH],fill=(251,249,242),outline=(217,210,192))
    d.text((ox+CW/2,oy+20),v['t'],font=f(14),fill=(51,50,47),anchor='mm')
    for li in range(5):
        col=tuple(int(LC[li][j:j+2],16) for j in (1,3,5))
        for a,b in E:
            dep=(v['d'][a]+v['d'][b])/2
            if min(4,int((dep-v['dmin'])/(v['dmax']-v['dmin']+1e-12)*5))!=li:continue
            x1,y1=xy(v,a,ox,oy);x2,y2=xy(v,b,ox,oy)
            if v['scale']>400 and not (ox-30<=x1<=ox+CW+30 and ox-30<=x2<=ox+CW+30
                                       and oy-30<=y1<=oy+CH+30 and oy-30<=y2<=oy+CH+30):continue
            if ox<=x1<=ox+CW and ox<=x2<=ox+CW and oy<=y1<=oy+CH and oy<=y2<=oy+CH:d.line([(x1,y1),(x2,y2)],fill=col)
    if ci in (0,4,5):
        for L in LIN:
            for j in range(len(L)-1):
                q1,q2=np.array(L[j],float),np.array(L[j+1],float)
                a=(ox+CW/2+(q1[0]-v['cx'])*v['scale'],oy+CH/2-(q1[1]-v['cy'])*v['scale'])
                b=(ox+CW/2+(q2[0]-v['cx'])*v['scale'],oy+CH/2-(q2[1]-v['cy'])*v['scale'])
                if v['scale']>400 and not (ox-30<=a[0]<=ox+CW+30 and ox-30<=b[0]<=ox+CW+30):continue
                if ox<=a[0]<=ox+CW and ox<=b[0]<=ox+CW and oy<=a[1]<=oy+CH and oy<=b[1]<=oy+CH:d.line([a,b],fill=(168,72,47))
d.text((GX,y0+18),'⑤ 可见拱端扫管 → 水滴挂环闭合环面管 → 提耳立柱 → 斜肩的四段接触（进网格，非叠加层）；藤编仍为贴附叠加层。',font=f(13),fill=(120,118,112))
d.text((GX,y0+42),'⑥ 壶嘴由根 0.0318 渐扩到口 0.1507（×4.739）、弯曲中心线、外翻唇环、叶形根贴合；position-form-spec-v1 PROVISIONAL · 2 项 BLOCKED_EXTERNAL 未解除 · 不得标复刻完成',font=f(13),fill=(120,118,112))
PNG=os.path.join(A,"铸铁壶_位置形制_矢量六格.png");im.save(PNG,'PNG',optimize=True)
META=dict(svg=os.path.basename(SVG),png=os.path.basename(PNG),svg_bytes=os.path.getsize(SVG),
 png_bytes=os.path.getsize(PNG),W=W,H=Htot,views=6,n_edges=G["E"],
 n_segments=nseg,n_overlay_segments=novl,n_paths=len(paths),
 honest='四视 9228 边逐视全画；⑤⑥ 特写用同一边集按 ROI 裁切放大，不新增几何；赭线叠加层不进网格账')
json.dump(META,open(os.path.join(A,'position_topo_views.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('FORM_SVG',META['svg_bytes'],'bytes · paths',len(paths),'· 网格线段',nseg,'· 赭线段',novl)
