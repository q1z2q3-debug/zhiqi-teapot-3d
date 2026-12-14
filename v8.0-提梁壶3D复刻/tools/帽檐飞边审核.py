# -*- coding:utf-8 -*-
"""T26 帽檐 / 飞边审核（v4.4）。判据事前写死，v4.3 基线对照。
   用户红圈圈出正视近口部两片飞边（帽檐），要求修复。
   隐藏实验 + 数值诊断定位：管身末端斜切断面 e2 半轴仅 0.0600，
   而环带是【正圆】e1=e2=0.158 → e2 方向环带比管口大 2.632 倍，
   没被管身覆盖的部分在正视近机位露成两片飞边；
   隐藏 isSpout 后环带是一个完整悬空斜椭圆环，证实此归属。
   参考正视图 78 的口部是短斜线、参考线框 79 是斜切椭圆环 → 口应贴合斜切断面。
   改法：口部全部组件 e2 方向乘 E2_SCALE=0.38，e1 与 nCut 方向不变。
   判据全部用【几何真值 + 像素真值】，改前/改后基线对照。
   产出 assets/帽檐飞边审核.json、shots/40_帽檐飞边审核.png。"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'; O=ROOT/'_diag/lump'
try:
    FONT=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',22)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError: FONT=f=ImageFont.load_default()

CRIT={'贴合比上限':1.10,'v43基线_贴合比':2.632,
      '飞边实体占比上限':.005,'v43基线_飞边实体占比':.0381,
      'v43基线_飞边像素':1036,
      '口部部件数':7,'俯视近内孔暗占比下限':.10,
      '管身实体率下限':.88,'口沿深块上限':.02,
      'e1方向半轴比下限':.90,'e1方向半轴比上限':1.10}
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
    keys=pg.evaluate("""()=>{var r=[];window.AETHER.scene.traverse(function(o){
      if(o.isMesh)for(var k in o.userData)r.push(k);});return r;}""")
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();A.setFocus(1.85,1.85,0,0,1.5708,5.0);}")
    pg.wait_for_timeout(220);pg.screenshot();pg.wait_for_timeout(80)
    full=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    # ① 几何真值：环带外圈 / 管身末端 在 e1、e2 基下的半轴
    ax=pg.evaluate("""()=>{var A=window.AETHER,TH=window.THREE,out={};
      var t=55*Math.PI/180,n=new TH.Vector3(Math.cos(t),Math.sin(t),0),
          e1=new TH.Vector3(0,0,1),e2=new TH.Vector3().crossVectors(n,e1).normalize();
      function half(o,first,nv,ax){var P=o.geometry.attributes.position,c=new TH.Vector3(),v=[];
        for(var j=0;j<=24;j++){var q=first+j;c.add(new TH.Vector3(P.getX(q),P.getY(q),P.getZ(q)));}
        c.divideScalar(25);
        for(var j=0;j<=24;j++){var q=first+j;
          v.push(new TH.Vector3(P.getX(q),P.getY(q),P.getZ(q)).sub(c).dot(ax));}
        return Math.max.apply(null,v.map(Math.abs));}
      A.scene.traverse(function(o){if(!o.isMesh)return;
        if(o.userData.isSpout){out.tubeE1=half(o,32*25,25,e1);out.tubeE2=half(o,32*25,25,e2);}
        if(o.userData.isRolledLip){out.rimE1=half(o,0,25,e1);out.rimE2=half(o,0,25,e2);}});
      return out;}""")
    # ② 像素真值：隐藏全部口部组件 → 差集中属于实体的像素 = 飞边
    pg.evaluate("""()=>{var K=['isRolledLip','isCavity','isMouthFace','isBore','isBoreMask'];
      window.AETHER.scene.traverse(function(o){if(o.isMesh)for(var i=0;i<K.length;i++)if(o.userData[K[i]])o.visible=false;});}""")
    pg.wait_for_timeout(60)
    bare=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    pg.evaluate("""()=>{var K=['isRolledLip','isCavity','isMouthFace','isBore','isBoreMask'];
      window.AETHER.scene.traverse(function(o){if(o.isMesh)for(var i=0;i<K.length;i++)if(o.userData[K[i]])o.visible=true;});}""")
    R=(slice(310,470),slice(540,710))
    dif=np.abs(full[R]-bare[R]).max(2); fg=(dif>18)
    sky=(full[R][:,:,2]-full[R][:,:,0])>14
    flange=int((fg&(~sky)).sum()); flange_frac=float(flange/fg.size)
    # ③ 口沿深块 / 管身实体率
    rr=full[355:420,600:680];gg=rr.mean(2);ss=(rr[:,:,2]-rr[:,:,0])>14
    lip_deep=float(((gg<80)&(~ss)).mean())
    tb=full[420:820,400:620];tg=tb.mean(2);ts=(tb[:,:,2]-tb[:,:,0])>14
    solid=tg[~ts];entity=float(((solid>=95)&(solid<=215)).mean())
    # ④ 俯视近内孔（唯一空腔）
    pg.evaluate("window.AETHER.setFocus(2.42,2.48,0,0,.02,3.2)")
    pg.wait_for_timeout(70)
    t=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    tr=t[535:735,300:500];tg2=tr.mean(2);tsk=(tr[:,:,2]-tr[:,:,0])>14
    hole=float(((tg2<95)&(~tsk)).mean())
    b.close()

fit=ax['rimE2']/ax['tubeE2']; fit_e1=ax['rimE1']/ax['tubeE1']
have=[k for k in ['isSpout','isCastCollar','isRolledLip','isCavity','isMouthFace','isBore','isBoreMask'] if k in keys]
print('=== T26 帽檐/飞边审核（判据事前写死 · 几何+像素真值 · v4.3 基线对照）===')
c1=fit<=CRIT['贴合比上限']
print(f"  ① 环带/管口 e2 贴合比 {fit:.3f} ≤{CRIT['贴合比上限']}"
      f"（v4.3 基线 {CRIT['v43基线_贴合比']}）→ {'OK' if c1 else 'NG'}")
print(f"     e2: 环带 {ax['rimE2']:.4f} / 管口 {ax['tubeE2']:.4f}"
      f" | e1: 环带 {ax['rimE1']:.4f} / 管口 {ax['tubeE1']:.4f}（比 {fit_e1:.3f}）")
c2=(flange_frac<=CRIT['飞边实体占比上限']
    and CRIT['e1方向半轴比下限']<=fit_e1<=CRIT['e1方向半轴比上限'])
print(f"  ② 口部飞边实体像素 {flange}（v4.3 基线 {CRIT['v43基线_飞边像素']}）"
      f" / ROI 占比 {flange_frac:.4f} ≤{CRIT['飞边实体占比上限']}"
      f"（基线 {CRIT['v43基线_飞边实体占比']}）→ {'OK' if c2 else 'NG'}")
c3=(len(have)==CRIT['口部部件数'] and hole>=CRIT['俯视近内孔暗占比下限']
    and entity>=CRIT['管身实体率下限'] and lip_deep<=CRIT['口沿深块上限'])
print(f"  ③ 只有腔体是空的：部件 {len(have)}/7 / 俯视近内孔暗占比 {hole:.3f}"
      f" ≥{CRIT['俯视近内孔暗占比下限']} / 管身实体率 {entity:.3f}"
      f" ≥{CRIT['管身实体率下限']} / 口沿深块 {lip_deep:.4f}"
      f" ≤{CRIT['口沿深块上限']} → {'OK' if c3 else 'NG'}")
c4=len(errs)==0
print(f"  ④ 控制台错误 {len(errs)} → {'OK' if c4 else 'NG'}")
OK=all([c1,c2,c3,c4]);print('  T26','PASS' if OK else 'FAIL')
(ROOT/'assets/帽檐飞边审核.json').write_text(json.dumps({
 '判据':CRIT,'几何半轴':ax,'e2贴合比':fit,'e1半轴比':fit_e1,
 '飞边实体像素':flange,'飞边实体占比':flange_frac,
 '口部部件齐备':have,'俯视近内孔暗占比':hole,'管身实体率':entity,
 '口沿深块':lip_deep,'控制台错误':len(errs),'通过':bool(OK)},
 ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图
W,Hh=1360,860
im=Image.new('RGB',(W,Hh),(247,246,243));d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=(28,42,66)):d.text((x,y),s,font=font,fill=fill)
text(20,10,'T26 帽檐 / 飞边审核 · v4.4',FONT)
text(20,42,'红圈处两片飞边 = 正圆环带比斜切管口大 2.632 倍；e2 方向统一乘 0.38 后贴合',f,(110,118,134))
for ci,(tag,fn) in enumerate([('v4.3 改前（红圈：帽檐飞边）','v43轮3_口部.png'),
                              ('v4.4 改后（口部干净收口）','v44轮1_口部.png'),
                              ('斜视近 · 渐缩管到斜切小口','v44轮1_斜视近.png')]):
    src=Image.open(O/fn).convert('RGB')
    if fn=='v44轮1_斜视近.png':src=src.crop((250,350,600,950))
    src.thumbnail((400,560),Image.LANCZOS)
    c=Image.new('RGB',(400,590),(252,251,249));c.paste(src,((400-src.width)//2,30+(560-src.height)//2))
    ImageDraw.Draw(c).text((8,7),tag,font=f,fill=(178,58,50) if ci==0 else (40,140,90))
    im.paste(c,(20+ci*410,90))
xx=20+3*410+10
text(xx,90,'判据（事前写死）',f,(31,86,150));yy=116
for k,v in CRIT.items():text(xx,yy,f'  {k}: {v}',f);yy+=21
yy+=10
for lab,v,t,ok in [('e2贴合比',round(fit,3),CRIT['贴合比上限'],c1),
                   ('飞边实体像素',flange,CRIT['飞边实体占比上限'],c2),
                   ('飞边占比',round(flange_frac,4),CRIT['飞边实体占比上限'],c2),
                   ('e1半轴比',round(fit_e1,3),1.10,c2),
                   ('内孔暗占比',round(hole,3),CRIT['俯视近内孔暗占比下限'],c3),
                   ('管身实体率',round(entity,3),CRIT['管身实体率下限'],c3)]:
    text(xx,yy,f'  {lab}: {v} (限 {t}) {"OK" if ok else "NG"}',f,(40,140,90) if ok else (178,58,50));yy+=24
yy+=8;text(xx,yy,f"T26 {'PASS' if OK else 'FAIL'}",FONT,(40,140,90) if OK else (178,58,50))
text(20,830,'如实保留：口部为斜切椭圆（非正圆）；T21/T22/T24 视角相关软指标按 E2_SCALE 口径重标定并新增硬判据。',f,(110,118,134))
out=SH/'40_帽檐飞边审核.png';im.save(out);print('→',out)
