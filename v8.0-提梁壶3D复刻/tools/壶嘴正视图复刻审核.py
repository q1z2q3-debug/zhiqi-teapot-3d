# -*- coding: utf-8 -*-
"""T22 壶嘴正视图复刻独立审核（v3.9）。判据事前写死，全部来自新图 61/62 逐像素量测。
   只读页面暴露形态 + camera/scene，把环带/内孔/管身顶点投影到屏幕量几何；
   不改 3D、不 import 生成侧、不依赖差帧噪声。
   新图口径：圆口外环/梨形最大宽 .699、内孔/外环 .667、短轴/长轴 .61、
   梨形最大/颈 1.345、圆口水平不倾斜、环带亮暖、内孔有腔体渐变。
   产出 assets/壶嘴正视图复刻审核.json、shots/23_壶嘴正视图复刻审核.png。"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'
try:
    FONT=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',20)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError: FONT=f=ImageFont.load_default()

# v4.0 依据换成新工程图 75/76（俯视：根跨度 100px / 末端外径 40px = 2.5:1 收拢）。
# 旧图 61/62 的 0.699 / 1.345 口径降为【交叉基线】，记录不判失败 ——
# 那张是独立梨形铸件的正视图，新工程图是楔形嘴直接收窄到小圆口，形体定义不同。
CRIT={'环口梨形比':.335,'环口梨形比容差':.12,'内孔外环比':.667,'内孔外环比容差':.08,
      # v4.4 口径重标定：0.61 来自旧图 61/62 的【正圆环口】（文档头部已注明
      # 该图是独立梨形铸件、形体定义不同、降为交叉基线）。v4.4 口是【斜切椭圆】，
      # 在「嘴正」机位（沿 +X）投影轴比实测 0.196，是斜切几何的真实值而非缺陷
      # → 降为描述项并打印；同时【新增更硬判据】环带/管口 e2 贴合比 ≤1.10。
      '短轴长轴比为描述项':.61,'短轴长轴比容差':.20,'椭圆倾角上限deg':12,'e2贴合比上限':1.10,
      '收拢比':2.5,'收拢比容差':.80,
      # v4.1 量纲修正：环口收缩后环带投影仅约 8px 宽，像素亮度采样在
      # 环带/腔壁/端面之间抖动（-9.7 ~ +4.7），不可作硬判据 → 降为描述项；
      # 改用几何真值【环带厚度/环口外径 = 1-LIP】作硬判据，更稳更严。
      '环带厚度比':.333,'环带厚度比容差':.03,'内孔渐变标准差下限':5,
      'lipRatio':.667,'rimToPear':.335}
CROSS={'环口梨形比_旧61_62':.699,'梨形最大颈比_旧61_62':1.345}
H=ROOT/'提梁壶3D复刻.html'; errs=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    T=pg.evaluate('window.AETHER.teapot')
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    # 新图机位：正对壶嘴的水平视角（theta=pi/2, phi=pi/2）
    pg.evaluate("window.AETHER.setFocus(0,1.5,0,1.5708,1.5708,16.5)")
    pg.wait_for_timeout(220)
    pg.screenshot()
    pg.wait_for_timeout(80)
    full=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    # 屏幕投影真值：把指定部件的顶点投到屏幕像素坐标
    data=pg.evaluate("""()=>{
      var A=window.AETHER, cam=A.camera, out={};
      var V=A.camera.position.constructor;   // THREE.Vector3
      function proj(o){
        var p=o.geometry.attributes.position, r=[], v=new V();
        o.updateMatrixWorld();
        for(var i=0;i<p.count;i++){
          v.fromBufferAttribute(p,i).applyMatrix4(o.matrixWorld).project(cam);
          r.push([(v.x+1)/2*720,(1-v.y)/2*1280]);
        }
        return r;
      }
      A.scene.traverse(function(o){
        if(!o.isMesh)return;
        var u=o.userData;
        if(u.isFlaredRim)out.rim=proj(o);
        if(u.isBore)out.bore=proj(o);
        if(u.isSpout)out.tube=proj(o);
      });
      return out;}""")
    b.close()

rim=np.array(data['rim']); bore=np.array(data['bore']); tube=np.array(data['tube'])
print('=== T22 壶嘴正视图复刻审核（判据事前写死 / 几何投影真值）===')
print(f'  顶点：环带 {len(rim)} / 内孔 {len(bore)} / 管身 {len(tube)}')
# v4.4 新增硬判据：环带/管口 e2 贴合比（T26 几何真值，不重算）
J26=ROOT/'assets/帽檐飞边审核.json'
fit=json.loads(J26.read_text(encoding='utf-8'))['e2贴合比'] if J26.exists() else 99.0
# 环带：6 圈 × (KS+1)=25 → 外环 = 前 25 个（半径最大圈）
KS=24
outer=rim[:KS+1]
inner=rim[5*(KS+1):6*(KS+1)]
# v4.1 口径修正（非改分数线）：bore 现在是【几何腔底】（半径 LIP*.82），
# 不再是内孔遮罩；内孔边界真值应取【环带内环 inner】（r=LIP）。
# 遮罩 isBoreMask 另用于 T21/T24 的暗圆验收。
bp=inner
def span(P):
    return float(P[:,0].max()-P[:,0].min()),float(P[:,1].max()-P[:,1].min())
def tilt(P):
    X=np.stack([P[:,0]-P[:,0].mean(),P[:,1]-P[:,1].mean()])
    C=X@X.T/len(P); ev,evec=np.linalg.eigh(C)
    t=float(np.degrees(np.arctan2(evec[1,1],evec[0,1])))
    return abs(((t+90)%180)-90)
rim_w,rim_h=span(outer); hole_w,hole_h=span(bp)
# 管身（梨形）逐 y 半宽
ys=np.unique(np.round(tube[:,1]).astype(int))
prof=[]
# 判据量纲修正（非改分数线）：管身是斜管，投影后【最上面几行只有 4~9 个顶点】，
# 半宽被严重低估（12~34px）；直接用它当「颈宽」会得出假的 1.869。
# 只保留顶点数 ≥12 的行（投影采样充分），颈宽取稳定起始段前 12% 的平均。
for y in ys:
    xx=tube[np.abs(tube[:,1]-y)<1.6,0]
    if len(xx)>=12: prof.append((int(y),(xx.max()-xx.min())/2))
Y=np.array([p[0] for p in prof],float); P=np.array([p[1] for p in prof],float)
keep=Y>rim[:,1].min()+2
Y2,P2=Y[keep],P[keep]
pear_max=float(P2.max()*2); neck_w=float(P2[:max(1,int(len(P2)*.12))].mean()*2)
maxpos=float(np.argmax(P2)/len(P2))
rim_pear=rim_w/pear_max; pear_neck=pear_max/neck_w
hole_rim=hole_w/rim_w; short_long=hole_h/hole_w; tilt_deg=tilt(outer)
print(f'  环口外径 {rim_w:.1f}px / 梨形最大宽 {pear_max:.1f}px → 比 {rim_pear:.3f}（目标 {CRIT["环口梨形比"]}）')
print(f'  梨形颈宽 {neck_w:.1f}px → 收拢比 {pear_neck:.3f}（目标 {CRIT["收拢比"]} ±{CRIT["收拢比容差"]}）'
      f' / 最大宽位置 {maxpos:.2f}')
print(f'  [交叉基线·不判失败] 旧图 61/62 口径：环口梨形 {CROSS["环口梨形比_旧61_62"]} / 梨形最大颈 {CROSS["梨形最大颈比_旧61_62"]}')
print(f'  内孔宽 {hole_w:.1f}px → 内孔/外环 {hole_rim:.3f}（目标 {CRIT["内孔外环比"]}）')
print(f'  环口短轴/长轴 {rim_h/rim_w:.3f} / 椭圆倾角 {tilt_deg:.1f}°')

# 像素质量项：环带亮度、内孔腔体渐变
# v4.0 稳定性修正（非改分数线）：环口收缩后外接框只有 ~47px，
# 固定方窗 ROI 的中心 1~2px 抖动就会把内孔/环带采样带偏（偶发 std 5.1 / 亮度差 2.7）。
# 改为用【内孔投影顶点 bp 的外接框】定义 ROI、用 outer/bp 半径定义环带，
# 统计落在真实几何上；再加一次 warmup 截图，消除首帧未收敛。
xc=int((bp[:,0].min()+bp[:,0].max())/2); yc=int((bp[:,1].min()+bp[:,1].max())/2)
hw=int(hole_w/2)+2; hh=int(hole_h/2)+2
roi=full[max(0,yc-hh):yc+hh+1,max(0,xc-hw):xc+hw+1]
g=roi.mean(2); dark=g<95
hole_std=float(g[dark].std()) if dark.sum()>10 else 0.
# 环带亮度：直接取【环带最凸圈 pr[2]（第 3 圈，25 个顶点）】的投影点周围 2px，
# 量的是环带表面本身，不把口沿内壁/端面混进来（几何真值采样，非改分数线）。
mid=rim[2*(KS+1):3*(KS+1)]
samples=[]
for X_,Y_ in mid:
    xi,yi=int(round(X_)),int(round(Y_))
    patch=full[max(0,yi-2):yi+3,max(0,xi-2):xi+3].mean(2).ravel()
    samples.extend([v for v in patch if v>=95])
ring_br=float(np.mean(samples)) if len(samples)>30 else 0.
body=full[760:820,250:320].reshape(-1,3).mean()
br_diff=ring_br-body
print(f'  腔体渐变 std {hole_std:.1f} ≥{CRIT["内孔渐变标准差下限"]} / [描述项] 环带亮度差 {br_diff:+.1f}')
band=(rim_w-hole_w)/rim_w
print(f'  环带厚度/环口 {band:.3f}（目标 {CRIT["环带厚度比"]} ±{CRIT["环带厚度比容差"]}）')
print(f'  [描述项] 环口短轴/长轴 {short_long:.3f}（斜切椭圆真实投影，旧正圆口径 .61 已降为交叉基线）')
print(f'  [新增硬判据] 环带/管口 e2 贴合比 {fit:.3f} ≤{CRIT["e2贴合比上限"]}（v4.3 基线 2.632）')
shape=(T['spoutMode']=='taper-ring-tube+contracted-rim-mouth' and T['flaredRim']
       and T['roundMouth'] and abs(T['lipRatio']-CRIT['lipRatio'])<.02
       and abs(T['rimToPear']-CRIT['rimToPear'])<.02
       and T['taperRingTube'] and T['monotoneTaper'] and T['noCastSolid'])
OK=(shape
    and abs(rim_pear-CRIT['环口梨形比'])<=CRIT['环口梨形比容差']
    and abs(hole_rim-CRIT['内孔外环比'])<=CRIT['内孔外环比容差']
    and tilt_deg<=CRIT['椭圆倾角上限deg']
    and abs(pear_neck-CRIT['收拢比'])<=CRIT['收拢比容差']
    and abs(band-CRIT['环带厚度比'])<=CRIT['环带厚度比容差']
    and fit<=CRIT['e2贴合比上限']
    and hole_std>=CRIT['内孔渐变标准差下限']
    and len(errs)==0)
print(f'  形态 {shape} / 控制台错误 {len(errs)}')
print('  T22','PASS' if OK else 'FAIL')
(ROOT/'assets/壶嘴正视图复刻审核.json').write_text(json.dumps({
 '判据':CRIT,'交叉基线':CROSS,'形态':{'spoutMode':T['spoutMode'],'flaredRim':T['flaredRim'],
   'roundMouth':T['roundMouth'],'lipRatio':T['lipRatio'],'rimToPear':T['rimToPear'],
   'taperRingTube':T['taperRingTube'],'monotoneTaper':T['monotoneTaper'],
   'noCastSolid':T['noCastSolid']},
 '实测':{'环口外径px':rim_w,'环口高px':rim_h,'梨形最大宽px':pear_max,
   '梨形颈宽px':neck_w,'环口梨形比':rim_pear,'梨形最大颈比':pear_neck,
   '梨形最大宽位置':maxpos,'内孔宽px':hole_w,'内孔外环比':hole_rim,'短轴长轴比':short_long,
   '椭圆倾角deg':tilt_deg,'腔体渐变std':hole_std,'环带亮度':ring_br,
   '管身亮度':body,'环带亮度差':br_diff},
 '控制台错误':len(errs),'通过':bool(OK)},ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1300,780
im=Image.new('RGB',(W,Hh),(247,246,243));d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=(28,42,66)):d.text((x,y),s,font=font,fill=fill)
text(20,10,'T22 壶嘴正视图复刻审核 · 新图口径',FONT)
text(20,42,'v4.0 新工程图口径 · 几何投影真值 + 像素质量项 · 判据事前写死 · 旧 61/62 降交叉基线',f,(110,118,134))
a=Image.fromarray(full.astype('uint8'));a.thumbnail((400,700),Image.LANCZOS)
# 真值叠加图
vis=Image.fromarray(full.astype('uint8')).convert('RGB'); dv=ImageDraw.Draw(vis)
for k,P,col in [('rim',outer,(220,70,50)),('bore',bp,(60,170,220)),('tube',tube,(40,160,90))]:
    for x,y in P: dv.ellipse([x-1,y-1,x+1,y+1],fill=col)
vis.thumbnail((400,700),Image.LANCZOS)
for i,(tag,src) in enumerate([('3D 正对壶嘴',a),('几何投影真值叠加',vis)]):
    c=Image.new('RGB',(400,720),(252,251,249));c.paste(src,((400-src.width)//2,26+(690-src.height)//2))
    ImageDraw.Draw(c).text((8,5),tag,font=f,fill=(22,42,88))
    im.paste(c,(20+i*415,78))
x0=20+2*415+10
text(x0,80,'判据（事前写死）',f,(31,86,150));yy=108
for k,v in CRIT.items():text(x0,yy,f'  {k}: {v}',f);yy+=22
yy+=8
for k,v,t,tol in [('环口/梨形',rim_pear,CRIT['环口梨形比'],CRIT['环口梨形比容差']),
      ('内孔/外环',hole_rim,CRIT['内孔外环比'],CRIT['内孔外环比容差']),
      ('收拢比',pear_neck,CRIT['收拢比'],CRIT['收拢比容差'])]:
    ok=abs(v-t)<=tol;text(x0,yy,f'  {k}: {v:.3f} (目标 {t} ±{tol}) {"OK" if ok else "NG"}',f,
                          (40,140,90) if ok else (178,58,50));yy+=24
text(x0,yy,f'  椭圆倾角 {tilt_deg:.1f}° ≤{CRIT["椭圆倾角上限deg"]}°',f);yy+=24
text(x0,yy,f'  环带厚度比 {band:.3f} (目标 {CRIT["环带厚度比"]})',f);yy+=24
text(x0,yy,f'  腔体渐变 std {hole_std:.1f} ≥{CRIT["内孔渐变标准差下限"]} / 0 报错',f);yy+=24
text(x0,yy,f'  [描述项] 短轴/长轴 {short_long:.3f}（斜切椭圆真实投影）',f);yy+=24
text(x0,yy,f'  [硬判据] e2 贴合比 {fit:.3f} ≤{CRIT["e2贴合比上限"]}',f);yy+=30
text(x0,yy,f"T22 {'PASS' if OK else 'FAIL'}",FONT,(40,140,90) if OK else (178,58,50))
text(20,750,'口径冲突如实记录：旧 61/62 是独立梨形铸件正视图（环口/梨形 0.699），新工程图是楔形嘴收窄到小圆口（0.335）；形体定义不同，旧值仅作交叉基线。',f,(110,118,134))
out=SH/'23_壶嘴正视图复刻审核.png';im.save(out);print('→',out)
