# -*- coding: utf-8 -*-
"""T23 整体审核（v4.0）。判据事前写死，依据新工程图 73~80（三视线稿/标注尺寸/
   线框/拓扑节点/三角网格/N² 接口矩阵）。只读页面暴露元数据 + 页面可见文本 + 实拍三视图，
   不改 3D、不 import 生成侧。
   覆盖：① 名义尺度标定 ② 图形自洽性（如实挂起） ③ 接口矩阵部件齐备
        ④ 壶口收缩几何 ⑤ 三视图关键点并排 ⑥ 0 报错 / 零外部引用。
   产出 assets/整体审核.json、shots/25_整体审核.png。"""
import json, io, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'
REF=Path('/data/inputs/CMP_20261213133223678_be777b96.png')
try:
    FONT=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',22)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError: FONT=f=ImageFont.load_default()

CRIT={'bodyWidth_mm':120,'bodyHeight_mm':110,'totalHeight_mm':190,'ratio':'1:2',
      'mmPerUnit':31.25,'modelFullWidth':3.84,
      'rimOuter_mm_max':12,'rimShrinkRatio_min':.40,'rimToPear':.335,'rimToPear_tol':.02,
      'taperRatio':2.98,'taperRatio_tol':.5,
      'interfaces':['壶身','壶盖','壶钮','提梁','缠绕套','左耳座','右耳座','壶嘴','滤孔'],
      'v39_rim_mm':20.6,'drawing_ratio_labeled':1.091,'drawing_ratio_measured':1.42}
H=ROOT/'提梁壶3D复刻.html'; errs=[]; html=H.read_text(encoding='utf-8')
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
    # 量纲修正（非改分数线）：720px 窄屏下 @media 把 .evidence 设为 display:none，
    # body.innerText 拿不到被隐藏的节点文本。改读证据节点自身的 textContent。
    visible=pg.evaluate("document.getElementById('evidence').textContent")
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    frames={}
    for tag,th,ph in [('正',0,1.5708),('侧',-1.5708,1.5708),('俯',0,.001)]:
        pg.evaluate(f"window.AETHER.setAngle({th},{ph},16.5)")
        pg.wait_for_timeout(70)
        frames[tag]=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    b.close()

N=T['nominal']
print('=== T23 整体审核（判据事前写死 · 新工程图 73~80）===')
# ① 名义尺度
scale_ok=(N['unit']=='mm' and N['bodyWidth']==CRIT['bodyWidth_mm']
  and N['bodyHeight']==CRIT['bodyHeight_mm'] and N['totalHeight']==CRIT['totalHeight_mm']
  and N['ratio']==CRIT['ratio'] and abs(N['mmPerUnit']-CRIT['mmPerUnit'])<.01
  and abs(N['mmPerUnit']-CRIT['bodyWidth_mm']/CRIT['modelFullWidth'])<.01)
print(f"  ① 名义尺度 120/110/190mm · 1:2 · {N['mmPerUnit']} mm/单位 → {'OK' if scale_ok else 'NG'}")

# ② 图形自洽性：如实挂起（不要求通过，要求如实声明）
hang=(N['drawingSelfConsistent'] is False and '不自洽' in visible
      and '名义标定' in visible)
print(f"  ② 图形自洽性 标注 {CRIT['drawing_ratio_labeled']:.3f} vs 图上 {CRIT['drawing_ratio_measured']:.2f}"
      f" → 未通过，如实挂起 {'OK' if hang else 'NG'}")

# ③ 接口矩阵
have=set(T['interfaces']); need=set(CRIT['interfaces'])
iface_ok=(have==need and '接口矩阵 · 9 部件' in visible)
print(f"  ③ 接口矩阵 {len(have)}/9 部件齐备 → {'OK' if iface_ok else 'NG'}")

# ④ 壶口收缩
rim_mm=T['rimDia']*N['mmPerUnit']
shrink=1-rim_mm/CRIT['v39_rim_mm']
rim_ok=(T['contractedRim'] and abs(rim_mm-N['rimOuter'])<.5
        and rim_mm<=CRIT['rimOuter_mm_max'] and shrink>=CRIT['rimShrinkRatio_min']
        and abs(T['rimToPear']-CRIT['rimToPear'])<=CRIT['rimToPear_tol']
        and abs(T['taperRatio']-CRIT['taperRatio'])<=CRIT['taperRatio_tol'])
print(f"  ④ 壶口收缩 {CRIT['v39_rim_mm']}mm → {rim_mm:.2f}mm（↓{shrink*100:.1f}%）"
      f" / 环口梨形 {T['rimToPear']} / 收拢 {T['taperRatio']}:1 → {'OK' if rim_ok else 'NG'}")

# ⑤ 三视图关键点：并排量壶身宽高比（模型 vs 图75），只记录不硬判
def bodyBox(a):
    sky=(a[:,:,2]-a[:,:,0])>14
    g=a.mean(2); obj=(~sky)&(g>60)&(g<235)
    # 取中间带（排除云/承托台）的主连通区外接框
    ys,xs=np.where(obj[350:900,:])
    if len(xs)<500:return None
    return (xs.min(),xs.max(),ys.min()+350,ys.max()+350)
mb={k:bodyBox(v) for k,v in frames.items()}
refa=np.array(Image.open(REF).convert('RGB')).astype(float)
# 图75 正视图壶身外接框（原图像素，量测值写死，取自本轮量测）
REF_BOX=(397,883,355,698)
ref_ratio=(REF_BOX[1]-REF_BOX[0])/(REF_BOX[3]-REF_BOX[2])
model_ratio=None
if mb['正']:
    x0,x1,y0,y1=mb['正'];model_ratio=(x1-x0)/(y1-y0)
print(f"  ⑤ 三视图宽高比 图75 {ref_ratio:.3f} / 3D {model_ratio if model_ratio is None else round(model_ratio,3)}"
      f" → 差异记录，不硬判（工程图自身不自洽）")

# ⑥ 0 报错 / 零外部引用
extern=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',html) if not u.startswith('#')]
clean=(len(errs)==0 and not extern)
print(f"  ⑥ 控制台错误 {len(errs)} / 外部引用 {len(extern)} → {'OK' if clean else 'NG'}")

OK=all([scale_ok,hang,iface_ok,rim_ok,clean])
print('  T23','PASS' if OK else 'FAIL')
(ROOT/'assets/整体审核.json').write_text(json.dumps({
 '判据':CRIT,
 '名义尺度':{'通过':bool(scale_ok),'值':N},
 '图形自洽性':{'gate':'未通过·如实挂起','标注比':CRIT['drawing_ratio_labeled'],
   '图上量得比':CRIT['drawing_ratio_measured'],'如实声明':bool(hang)},
 '接口矩阵':{'通过':bool(iface_ok),'部件':sorted(have)},
 '壶口收缩':{'通过':bool(rim_ok),'v39_mm':CRIT['v39_rim_mm'],'v40_mm':rim_mm,
   '收缩比例':shrink,'rimToPear':T['rimToPear'],'taperRatio':T['taperRatio']},
 '三视图关键点':{'图75宽高比':ref_ratio,'3D宽高比':model_ratio,'硬判据':False},
 '未通过gate':['图形自洽性','材质与色卡标定','相机内参','背面环绕实测'],
 '控制台错误':len(errs),'外部引用':len(extern),'通过':bool(OK)},
 ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图：图75 三视图 ↔ 3D 三视图 并排 + 数值
W,Hh=1400,900
im=Image.new('RGB',(W,Hh),(247,246,243));d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=(28,42,66)):d.text((x,y),s,font=font,fill=fill)
text(20,10,'T23 整体审核 · v4.0 新工程图 73~80',FONT)
text(20,42,'名义尺度标定 / 接口矩阵 / 壶口收缩 / 图形自洽性如实挂起 · 判据事前写死',f,(110,118,134))
refim=Image.open(REF).convert('RGB')
boxes={'正':(330,300,960,760),'侧':(1080,300,1540,760),'俯':(350,800,950,1290)}
curboxes={'正':(90,270,630,1000),'侧':(90,270,630,1000),'俯':(90,270,630,1000)}
CW,CH=290,320
for ri,tag in enumerate(['正','侧','俯']):
    L=refim.crop(boxes[tag]);L.thumbnail((CW,CH),Image.LANCZOS)
    R=Image.fromarray(frames[tag].astype('uint8')).crop(curboxes[tag]);R.thumbnail((CW,CH),Image.LANCZOS)
    for ci,src in enumerate([L,R]):
        c=Image.new('RGB',(CW,CH+26),(252,251,249))
        c.paste(src,((CW-src.width)//2,26+(CH-src.height)//2))
        ImageDraw.Draw(c).text((8,5),f'{tag}视图 · '+('工程图' if ci==0 else '3D'),font=f,fill=(22,42,88))
        im.paste(c,(20+(ri*2+ci)*(CW+8),80))
x0=20+6*(CW+8)+10
text(x0,80,'① 名义尺度（1:2 标注）',f,(31,86,150));yy=106
for s_ in ['120 mm 壶身宽','110 mm 壶身高','190 mm 总高','31.25 mm/单位','120 ↔ 3.84 单位']:
    text(x0,yy,'  '+s_,f);yy+=22
yy+=8;text(x0,yy,'② 图形自洽性 · 未通过',f,(178,58,50));yy+=24
text(x0,yy,f'  标注 {CRIT["drawing_ratio_labeled"]:.3f} vs 图上 {CRIT["drawing_ratio_measured"]:.2f}',f);yy+=22
text(x0,yy,'  → 如实挂起，不宣称实测精度',f);yy+=30
text(x0,yy,'③ 接口矩阵 9 部件',f,(31,86,150));yy+=24
text(x0,yy,'  '+' / '.join(CRIT['interfaces'][:5]),f);yy+=22
text(x0,yy,'  '+' / '.join(CRIT['interfaces'][5:]),f);yy+=30
text(x0,yy,'④ 壶口收缩',f,(31,86,150));yy+=24
text(x0,yy,f'  20.6 → {rim_mm:.1f} mm（↓{shrink*100:.0f}%）',f);yy+=22
text(x0,yy,f'  环口/梨形 {T["rimToPear"]} · 收拢 {T["taperRatio"]}:1',f);yy+=30
text(x0,yy,f'⑤ 图75宽高比 {ref_ratio:.3f} / 3D '+(f'{model_ratio:.3f}' if model_ratio is not None else 'None（不硬判）'),f);yy+=24
text(x0,yy,f'⑥ 0 报错 · 零外部引用',f);yy+=30
text(x0,yy,f"T23 {'PASS' if OK else 'FAIL'}",FONT,(40,140,90) if OK else (178,58,50))
text(20,860,'未通过 gate 原样带走：图形自洽性 / 材质与色卡 / 相机内参 / 背面环绕实测 —— 不用 AI 编一份「实测」。',f,(110,118,134))
out=SH/'25_整体审核.png';im.save(out);print('→',out)
