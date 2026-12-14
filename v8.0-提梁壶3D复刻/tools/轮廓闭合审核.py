# -*- coding: utf-8 -*-
"""T25 轮廓闭合审核（v4.3）。判据事前写死，v4.2 基线对照。
   用户红笔两条线：「把它连上，目前是不对的」+ 上一轮「只有壶嘴腔体是空的状态」。
   几何真因（顶点投影诊断）：管身末段 sw=sstep(.80,1,t) 把顶点 lerp 到口平面正圆，
   末 6 环宽度 109.6→51.6→19.3→48.8→70.6→77.7 —— 先收成尖端、再张开成喇叭盘，
   把楔形上下两条轮廓线在口部的汇合处撕开，并摊出一大块深色腔壁，读成张开的口/空洞。
   改法：删掉 lerp，只留沿 ax 滑到 nCut 平面的斜切位移 → 宽度单调收敛到 33.5，
   上下轮廓在口部由环带接上，只有内孔是空的。
   判据全部用【顶点投影真值 + 像素真值】，不靠主观描述。
   产出 assets/轮廓闭合审核.json、shots/36_轮廓闭合审核.png。"""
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

CRIT={'全序列最大正增量上限':2.0,'末6环最大正增量上限':2.0,
      '末端宽度上限':60.0,'v42基线_末端宽度':77.7,'v42基线_末6环正增量':29.5,
      '口沿深块占比上限':.02,'v42基线_口沿深块':.1750,
      '口部深块占比上限':.02,'v42基线_口部深块':.0560,
      '俯视近内孔暗占比下限':.15,'管身实体率下限':.88,
      'v42基线_全序列单调':False}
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
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();A.setFocus(1.85,1.85,0,0,1.5708,5.0);}")
    pg.wait_for_timeout(220);pg.screenshot();pg.wait_for_timeout(80)
    # ① 管身上下缘投影宽度序列（几何真值）
    widths=pg.evaluate("""()=>{var A=window.AETHER,cam=A.camera,TH=window.THREE,out=[];
      function proj(v){var p=v.clone().project(cam);return [(p.x+1)*360,(1-p.y)*640];}
      A.scene.traverse(function(o){if(!o.isMesh||!o.userData.isSpout)return;
        var P=o.geometry.attributes.position;
        for(var i=0;i<=32;i++){var ys=[];for(var j=0;j<=24;j++){var n=i*25+j;
          ys.push(proj(new THREE.Vector3(P.getX(n),P.getY(n),P.getZ(n)))[1]);}
          out.push(Math.max.apply(null,ys)-Math.min.apply(null,ys));}});
      return out;}""")
    a=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    # ② 口沿 / 口部深色块
    def deep(box):
        r=a[box[0]:box[1],box[2]:box[3]];g=r.mean(2);sk=(r[:,:,2]-r[:,:,0])>14
        return float(((g<80)&(~sk)).mean())
    lip_deep=deep((355,420,600,680));mouth_deep=deep((330,450,560,700))
    # ③ 管身实体率（口到连接处那一整片三角）
    tb=a[420:820,400:620];tg=tb.mean(2);ts=(tb[:,:,2]-tb[:,:,0])>14
    solid=tg[~ts];entity=float(((solid>=95)&(solid<=215)).mean())
    # ④ 俯视近内孔暗占比（唯一空腔）
    pg.evaluate("window.AETHER.setFocus(2.42,2.48,0,0,.02,3.2)")
    pg.wait_for_timeout(70)
    t=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    tr=t[535:735,300:500];tg2=tr.mean(2);tsk=(tr[:,:,2]-tr[:,:,0])>14
    hole=float(((tg2<95)&(~tsk)).mean())
    b.close()

w=np.array(widths);inc=np.diff(w);tail=w[-6:]
maxinc=float(inc.max());tailinc=float(np.diff(tail).max())
print('=== T25 轮廓闭合审核（判据事前写死 · 顶点投影真值 · v4.2 基线对照）===')
c1=maxinc<=CRIT['全序列最大正增量上限']
print(f"  ① 管身上下缘投影宽度全序列单调：最大正增量 {maxinc:.1f}px"
      f" ≤{CRIT['全序列最大正增量上限']}（v4.2 基线非单调）→ {'OK' if c1 else 'NG'}")
c2=(tailinc<=CRIT['末6环最大正增量上限'] and w[-1]<=CRIT['末端宽度上限'])
print(f"     末6环 {tail.round(1).tolist()} | 最大增量 {tailinc:.1f}px"
      f"（v4.2 基线 +{CRIT['v42基线_末6环正增量']}）| 末端宽 {w[-1]:.1f}px"
      f"（v4.2 基线 {CRIT['v42基线_末端宽度']}）→ {'OK' if c2 else 'NG'}")
c3=lip_deep<=CRIT['口沿深块占比上限'] and mouth_deep<=CRIT['口部深块占比上限']
print(f"  ② 口沿深块 {lip_deep:.4f} ≤{CRIT['口沿深块占比上限']}"
      f"（v4.2 基线 {CRIT['v42基线_口沿深块']}）/ 口部深块 {mouth_deep:.4f}"
      f" ≤{CRIT['口部深块占比上限']}（v4.2 基线 {CRIT['v42基线_口部深块']}）→ {'OK' if c3 else 'NG'}")
c4=hole>=CRIT['俯视近内孔暗占比下限'] and entity>=CRIT['管身实体率下限']
print(f"  ③ 只有腔体是空的：俯视近内孔暗占比 {hole:.3f}"
      f" ≥{CRIT['俯视近内孔暗占比下限']} / 管身实体率 {entity:.3f}"
      f" ≥{CRIT['管身实体率下限']} → {'OK' if c4 else 'NG'}")
c5=len(errs)==0
print(f"  ④ 控制台错误 {len(errs)} → {'OK' if c5 else 'NG'}")
OK=all([c1,c2,c3,c4,c5]);print('  T25','PASS' if OK else 'FAIL')
(ROOT/'assets/轮廓闭合审核.json').write_text(json.dumps({
 '判据':CRIT,'管身宽度序列':[round(x,2) for x in widths],
 '全序列最大正增量':maxinc,'末6环最大正增量':tailinc,'末端宽度':float(w[-1]),
 '口沿深块':lip_deep,'口部深块':mouth_deep,
 '俯视近内孔暗占比':hole,'管身实体率':entity,
 '控制台错误':len(errs),'通过':bool(OK)},ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图：宽度曲线 + 改前改后口部 + 判据
W,Hh=1360,860
im=Image.new('RGB',(W,Hh),(247,246,243));d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=(28,42,66)):d.text((x,y),s,font=font,fill=fill)
text(20,10,'T25 轮廓闭合审核 · v4.3 两条红线连上',FONT)
text(20,42,'几何真因：末段 lerp 把楔形尖端二次张开成喇叭盘 → 改为纯斜切，上下轮廓单调收敛',f,(110,118,134))
# 宽度曲线
x0,y0,cw,ch=30,90,620,330
d.rectangle([x0,y0,x0+cw,y0+ch],fill=(252,251,249),outline=(210,206,198))
for frac in [0,.25,.5,.75,1]:
    yy=y0+ch-frac*ch;d.line([x0,yy,x0+cw,yy],fill=(230,227,220))
base=[109.6,51.6,19.3,48.8,70.6,77.7]
full_base=[495.9,457.0,418.0,379.1,340.2,301.3,262.3,223.5,184.9,146.1,109.6,51.6,19.3,48.8,70.6,77.7]
for series,col,lab in [(full_base,(178,58,50),'v4.2 二次张开'),(w.tolist(),(40,140,90),'v4.3 单调收敛')]:
    pts=[(x0+cw*i/(len(series)-1),y0+ch-min(1,v/520)*ch) for i,v in enumerate(series)]
    d.line(pts,fill=col,width=3)
d.text((x0+8,y0+6),'管身上下缘投影宽度（顶点真值，px）',font=f,fill=(22,42,88))
d.text((x0+8,y0+26),'红 v4.2：收成尖端后又张开  |  绿 v4.3：单调收敛到口',font=f,fill=(110,118,134))
# 改前改后口部
for ci,(tag,fn) in enumerate([('v4.2 改前（两条线被撕开）','口部对比_v4.2.png'),
                              ('v4.3 改后（两条线在口部连上）','v43轮3_口部.png')]):
    src=Image.open(O/fn).convert('RGB');src.thumbnail((330,330),Image.LANCZOS)
    c=Image.new('RGB',(330,360),(252,251,249));c.paste(src,((330-src.width)//2,30+(330-src.height)//2))
    ImageDraw.Draw(c).text((8,7),tag,font=f,fill=(178,58,50) if ci==0 else (40,140,90))
    im.paste(c,(x0+cw+20+ci*350,90))
xx=x0+cw+20+2*350+10
text(xx,90,'判据（事前写死）',f,(31,86,150));yy=116
for k,v in CRIT.items():text(xx,yy,f'  {k}: {v}',f);yy+=21
yy+=10
for lab,v,t,ok in [('全序列正增量',round(maxinc,1),CRIT['全序列最大正增量上限'],c1),
                   ('末6环正增量',round(tailinc,1),CRIT['末6环最大正增量上限'],c2),
                   ('末端宽度',round(w[-1],1),CRIT['末端宽度上限'],c2),
                   ('口沿深块',round(lip_deep,4),CRIT['口沿深块占比上限'],c3),
                   ('口部深块',round(mouth_deep,4),CRIT['口部深块占比上限'],c3),
                   ('内孔暗占比',round(hole,3),CRIT['俯视近内孔暗占比下限'],c4),
                   ('管身实体率',round(entity,3),CRIT['管身实体率下限'],c4)]:
    text(xx,yy,f'  {lab}: {v} (限 {t}) {"OK" if ok else "NG"}',f,(40,140,90) if ok else (178,58,50));yy+=24
yy+=8;text(xx,yy,f"T25 {'PASS' if OK else 'FAIL'}",FONT,(40,140,90) if OK else (178,58,50))
text(20,830,'如实保留：环带仍为斜切椭圆环（比末端断面宽，呈帽檐）；内孔遮罩为渲染层前置；包围天空为噪声描述项。',f,(110,118,134))
out=SH/'36_轮廓闭合审核.png';im.save(out);print('→',out)
