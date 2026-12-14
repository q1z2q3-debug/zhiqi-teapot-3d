# -*- coding: utf-8 -*-
"""壶嘴结构比对（确认前的第一步）：6 张参考图 ↔ 当前 v3.4 3D 实拍，逐项核对结构。
   只出比对图与 JSON，不改 3D、不下结论式评分。
   产出 shots/13_壶嘴结构比对.png、assets/壶嘴结构比对.json。"""
import json, io
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; IN=Path('/data/inputs'); SH=ROOT/'shots'
FONT='/usr/share/fonts/truetype/wqy/wqy-microhei.ttc'
def F(s):return ImageFont.truetype(FONT,s)
fT,fS,fM,fX=F(32),F(20),F(16),F(13)
FILES={
 '55_线框三视图':'CMP_20261212191655028_c5d184c5.png',
 '56_灰陶渲染':'CMP_20261213094330290_855b2449.png',
 '57_立体线框A':'CMP_20261212162757216_858719cb.png',
 '58_立体线框B':'CMP_20261212155717814_254d1a71.png',
 '59_白描三视图':'CMP_20261212161328470_f2689243.png',
 '60_工程标注':'CMP_20261212110757187_75c49cbd.png'}

# ---------------------------------------------------------------- 当前 3D 实拍
H=ROOT/'提梁壶3D复刻.html'; cur={}; errs=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();A.setWire(0);}")
    # 局部特写：焦点在嘴中心
    for tag,th,ph,wire in [('正视',0,1.5708,0),('俯视',0,.001,0),
                            ('斜视',.62,1.30,0),('斜视·线框',.62,1.30,1),
                            ('斜视·仅线框',.62,1.30,2)]:
        pg.evaluate(f"window.AETHER.setWire({wire});window.AETHER.setFocus(2.15,2.05,0,{th},{ph},6.4)")
        cur[tag]=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
    T=pg.evaluate('window.AETHER.teapot')
    b.close()

# ---------------------------------------------------------------- 逐项判读
ITEMS=[
 ('A 管身断面','参考 57/58 立体线框：等分经纬网格、上下母线为直线 → 【光滑圆柱】',
  '当前：八边形 faceted 楔块，顶点重复造硬棱','不一致：断面气质'),
 ('B 根部铸接片','参考 58 立体线框 / 60 工程标注「⑤壶嘴↔⑥壶身 铸接贯通、内孔连续」：叶形 U 形片，正视内凹弧、俯视宽根',
  '当前：无独立铸接片，靠断面埋入壶身形成交线','不一致：缺部件'),
 ('C 末端开口','参考 56 灰陶俯视 / 59 白描：近正圆口 + 圆唇 + 内孔；正视压扁椭圆',
  '当前：压扁椭圆端面 + 压扁圆唇 + 压扁内孔','部分一致：轮廓近，形体缺斜切平面'),
 ('D 正视上缘','参考 56/55：折线尖顶（铸接片与管交线投影）',
  '当前：spoutUp 折线，尖顶 x=2.2838 / y=2.6850','一致（数值 Δ=0.0000，T18）'),
 ('E 正视下缘','参考 56/55：陡斜直线，斜率 1.6527',
  '当前：spoutDn 直线，斜率 1.6527','一致（数值 Δ=0.0000，T18）'),
 ('F 俯视根宽','参考 56 俯视：宽根三角楔，根 z 跨度 0.943',
  '当前：rz0=0.470 → 0.940','一致（Δ=0.0029，T18）'),
 ('G 侧视遮挡','参考 56 侧视：嘴不突出壶身轮廓',
  '当前：几何遮挡判据成立、泄漏 0.0004','一致（T18）'),
 ('H 斜切平面','参考 57/58 立体线框：末端由固定平面斜切，口面朝上可见',
  '当前：固定斜切平面 + 固定法线（v3.4 已引入）','一致（结构），角度属工程折中'),
]
(ROOT/'assets/壶嘴结构比对.json').write_text(json.dumps({
 '参考图':list(FILES.values()),'当前版本':'verified-teapot-v3.4',
 '当前形态':T['spoutMode'],'当前棱线':T['edgeLines'],
 '逐项判读':[{'项':a,'参考':b,'当前':c,'结论':d} for a,b,c,d in ITEMS],
 '一致项':[a for a,b,c,d in ITEMS if d.startswith('一致') or d.startswith('部分一致')],
 '不一致项':[a for a,b,c,d in ITEMS if d.startswith('不一致')],
 '控制台错误':len(errs),'状态':'比对完成，未改 3D，等待三维拓扑示意图确认'},
 ensure_ascii=False,indent=2),encoding='utf-8')

# ---------------------------------------------------------------- 比对图
W,Hh=1600,2230
im=Image.new('RGB',(W,Hh),(247,246,243)); d=ImageDraw.Draw(im)
INK=(28,42,66); BLUE=(31,86,150); RED=(178,58,50); GREY=(120,126,138); LIGHT=(225,228,232)
def text(x,y,s,font=fM,fill=INK):d.text((x,y),s,font=font,fill=fill)
def box(x0,y0,x1,y1,fill=(255,255,254),stroke=LIGHT):
    d.rectangle([x0,y0,x1,y1],fill=fill,outline=stroke,width=2)
def fit(src,cw,ch):
    k=min(cw/src.width,ch/src.height)
    return src.resize((int(src.width*k),int(src.height*k)),Image.LANCZOS)

text(30,16,'壶嘴结构比对 · 6 张参考图 ↔ 当前 3D（v3.4）',fT)
text(30,58,'先比对、再确定；本轮只出比对与三维拓扑示意图，不改 3D',fS,GREY)
d.line([30,96,W-30,96],fill=INK,width=2)

text(30,108,'A / 参考图嘴部裁切（原图直取）',fS,BLUE)
crops=[
 ('55 线框三视图 · 正视',FILES['55_线框三视图'],(560,330,720,580)),
 ('56 灰陶渲染 · 正视',FILES['56_灰陶渲染'],(560,330,720,580)),
 ('56 灰陶渲染 · 俯视',FILES['56_灰陶渲染'],(850,1080,1120,1300)),
 ('59 白描三视图 · 俯视',FILES['59_白描三视图'],(850,1080,1120,1300)),
 ('57 立体线框 A · 3D',FILES['57_立体线框A'],(980,700,1350,1150)),
 ('58 立体线框 B · 3D',FILES['58_立体线框B'],(980,700,1350,1150)),
 ('60 工程标注 · 正视',FILES['60_工程标注'],(560,330,720,580)),
 ('60 工程标注 · 俯视',FILES['60_工程标注'],(850,1080,1120,1300)),
]
CW,CH=376,318
for i,(tag,fn,bx) in enumerate(crops):
    x0=30+(i%4)*(CW+10); y0=142+(i//4)*(CH+30)
    box(x0,y0,x0+CW,y0+CH); text(x0+8,y0+6,tag,fX,BLUE)
    src=fit(Image.open(IN/fn).convert('RGB').crop(bx),CW-10,CH-30)
    im.paste(src,(x0+(CW-src.width)//2,y0+26+(CH-30-src.height)//2))

Y=142+2*(CH+30)+6
text(30,Y,'B / 当前 3D 实拍（同一局部焦点，5 态；W 线框态用于看拓扑）',fS,BLUE)
Y+=34
CW2,CH2=296,324
for i,tag in enumerate(['正视','俯视','斜视','斜视·线框','斜视·仅线框']):
    x0=30+i*(CW2+10)
    box(x0,Y,x0+CW2,Y+CH2); text(x0+8,Y+6,tag,fX,BLUE)
    src=fit(cur[tag].crop((170,340,590,930)),CW2-10,CH2-30)
    im.paste(src,(x0+(CW2-src.width)//2,Y+26+(CH2-30-src.height)//2))
Y+=CH2+14

text(30,Y,'C / 逐项判读（数值口径与 T18/T17 同源，Δ=0 项不重复计分）',fS,BLUE); Y+=36
for a,b,c,res in ITEMS:
    ok=res.startswith('一致')
    col=(30,120,80) if ok else (RED if res.startswith('不一致') else (150,110,40))
    text(36,Y,f'{a}　【{res}】',fM,col)
    Y+=25
    text(56,Y,'参考：'+b,fX,GREY); Y+=21
    text(56,Y,'当前：'+c,fX,GREY); Y+=27
Y+=6
box(30,Y,W-30,Y+74,fill=(255,250,238),stroke=(214,178,110))
text(46,Y+10,'比对结论：数值层面（D/E/F/G/H）已一致；差异集中在【A 管身断面】与【B 缺叶形铸接片】',fM,RED)
text(46,Y+38,'即：要改的是形体拓扑（光滑圆管 + 独立铸接片），不再改已量测的折线与尺寸 → 下一步出三维拓扑示意图',fX,INK)

out=SH/'13_壶嘴结构比对.png'; im.save(out); print('→',out,im.size)
print('一致项',[a for a,b,c,r in ITEMS if r.startswith('一致') or r.startswith('部分一致')])
print('不一致项',[a for a,b,c,r in ITEMS if r.startswith('不一致')],'| 控制台错误',len(errs))
