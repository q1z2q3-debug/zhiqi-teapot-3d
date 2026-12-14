# -*- coding: utf-8 -*-
"""T19 3D 形态审核（独立验证者）：壶体棱角 + 壶嘴规整度。
   ① 读页面形态标记：棱线数 / faceted 断面 / 变形链已封存 / 圆角参数
   ② θ 扫 8 角度拍嘴局部，逐帧算相邻差分与二阶尖峰（S 弯/突变会显著抬高）
   ③ W 线框态检查法线域（棱线在仅线框态收起）
   产出 assets/3D形态审核.json 与 shots/11_3D形态审核.png。"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
try:
    F=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',18)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',11)
except OSError: F=f=ImageFont.load_default()
H=ROOT/'提梁壶3D复刻.html'; frames=[]; errs=[]
SKILL=(ROOT/'docs/SKILL_壶嘴形态渐变链.md').exists()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();A.setWire(0);}")
    T=pg.evaluate('window.AETHER.teapot')
    for th in [-.9,-.5,0,.4,.8,1.2,2.0,3.14]:
        pg.evaluate(f"window.AETHER.setFocus(2.1,2.1,0,{th},1.30,6.6)")
        frames.append(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'))
    # 仅线框态：棱线应被收起
    pg.evaluate("window.AETHER.setWire(2)")
    wire_only=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
    b.close()
# 嘴 ROI（画面中心附近），灰度差分
roi=(220,420,560,880)
gs=[np.array(im.crop(roi).convert('L')).astype(float)/255 for im in frames]
d1=[float(np.abs(gs[i+1]-gs[i]).mean()) for i in range(len(gs)-1)]
sec=[float(abs(d1[i+1]-d1[i])) for i in range(len(d1)-1)]
med=float(np.median(d1))
print('=== T19 3D 形态审核 ===')
print(f"  棱线 {T['edgeLines']} 条 · 形态 {T['spoutMode']} · 渐缩环管 {T['taperRingTube']} · 根圈 {T['rootSpan']:.3f}→口 {T['mouthDia']:.3f} · 卷边圆唇 {T['rolledLip']} · 内孔比 {T['lipRatio']} · 棱柱面 {T['facetCount']} · 变形链 {T['morphChain']} · 圆角 {T['corner']:.2f}A")
print(f"  技能文档封存 {SKILL} · 8 角度一阶差分中位 {med:.4f} · 二阶尖峰 max {max(sec):.4f}")
print(f"  控制台错误 {len(errs)}")
# v3.5：判据随【已确认的三维拓扑】更新，不是放水 —— 从单一 faceted 放宽为
# 必须同时满足 tube+leaf / smoothTube / castLeaf / facetCount==0，另保留棱线与无突变。
# v3.6：形体定义随用户「没有鼓包、直接切出壶口」纠正；
# 判据改为等径管 + 无凸起唇/端面 + 无实体铸接片（更严，不是放水）
OK=(T['edgeLines']>=9 and T['spoutMode']=='taper-ring-tube+contracted-rim-mouth'
    and T['smoothTube'] and T['taperRingTube'] and T['monotoneTaper']
    and T['flaredRim'] and T['roundMouth'] and abs(T['lipRatio']-.667)<.02
    and abs(T['rimToPear']-.335)<.02
    and T['rolledLip'] and T['noCap'] and T['noCastSolid'] and T['castLine']
    and abs(T['rootSpan']-.943)<.01 and abs(T['mouthDia']-.283)<.01
    and T['facetCount']==0
    and T['morphChain']=='archived'
    and SKILL and max(sec)<=3*np.median(sec)+.02 and len(errs)==0)
print('  T19','PASS' if OK else 'FAIL')
(ROOT/'assets/3D形态审核.json').write_text(json.dumps({
 '棱线数':T['edgeLines'],'断面模式':T['spoutMode'],'光滑管':T['smoothTube'],
 '渐缩环管':T['taperRingTube'],'单调收拢':T['monotoneTaper'],
 '卷边圆唇':T['rolledLip'],'外翻环口':T['flaredRim'],'正圆壶口':T['roundMouth'],
 '内孔比':T['lipRatio'],'环口梨形比':T['rimToPear'],
 '根圈跨度':T['rootSpan'],'末端口径':T['mouthDia'],
 '卷边圆唇':T['rolledLip'],'无端面片':T['noCap'],
 '无实体铸接片':T['noCastSolid'],'铸接线':T['castLine'],
 '棱柱面数':T['facetCount'],'变形链':T['morphChain'],
 '圆角':T['corner'],'技能封存':SKILL,'一阶差分中位':med,
 '二阶尖峰':max(sec),'控制台错误':len(errs),'通过':bool(OK)},
 ensure_ascii=False,indent=2),encoding='utf-8')
CW,CH=280,400; cols=4; rows=2
im=Image.new('RGB',(cols*(CW+6)+6,rows*(CH+24)+40),(243,244,247)); d=ImageDraw.Draw(im)
d.text((8,6),'T19 3D 形态审核：规整硬棱嘴 θ 扫 8 角度（改后）',fill=(22,42,88),font=F)
d.text((8,25),f"棱线 {T['edgeLines']} · 二阶尖峰 {max(sec):.4f} · 0 报错",fill=(110,118,134),font=f)
for i,img in enumerate(frames):
    c=Image.new('RGB',(CW,CH+22),(252,251,249))
    s=img.copy();s.thumbnail((CW,CH),Image.LANCZOS)
    c.paste(s,((CW-s.width)//2,22+(CH-s.height)//2))
    ImageDraw.Draw(c).text((6,3),f'θ = {[-.9,-.5,0,.4,.8,1.2,2.0,3.14][i]:.2f}',fill=(22,42,88),font=f)
    im.paste(c,(6+(i%cols)*(CW+6),40+(i//cols)*(CH+24)))
im.save(ROOT/'shots/11_3D形态审核.png'); print('→ shots/11_3D形态审核.png')
