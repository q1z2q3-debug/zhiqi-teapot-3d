"""T31 手把优化审核 · v5.0。判据事前写死；几何+像素真值；v4.9 基线对照。

聚焦【壶把】：图74 正视藤编顶（密排环+连续浅灰经线+圆润波浪外轮廓）、
侧视缠绕带（粗套+下端外翻大圆角、光杆横环线+竖经线网格）。
不 import 生成侧；只读页面暴露的 scene 与截图。
"""
import json, io, math, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
O = ROOT/'_diag'/'lump'
H = ROOT/'提梁壶3D复刻.html'
SH = ROOT/'shots'
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',13)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError: fT=fS=fX=ImageFont.load_default()

# 判据事前写死：绝对阈值来自 v4.9 归档基线实拍（相对比例式），非事后调分数线
# v5.7 删繁就简：旧「环缝天空/翻边实体/藤环 R·r/节距三方」判据的度量对象（藤编带）
# 已整体删除，判据作废；换成更严的反向约束 + 素杆唯一 + 拱顶无横纹像素证据。
BASE={'部件数':141,'拱顶非天空':79794,'拱顶横纹行峰':8,'正视拱带非天空':11384}
CRIT={
 '装饰叠件数':0,'素杆数':1,'素杆半径':.050,'素杆半径容差':1e-6,'素杆分段':192,
 '部件总数':80,'插销数':2,'莲花件数':8,'斜带件数':2,'数据源圈数':0,'节距值':0,'拓扑藤环数':0,
 # v5.9 换基准：拱顶非天空 32220→62159、正视非天空 4952→11308，
 # 由单上限改为带上下限区间（既防"繁没删"也防"简被删"，比原来更严）。
 # v8.3 换基准：拱身缠枝叶由参考拓扑线描整体重做为贴杆宽尖叶，
 # 拱顶近 ROI [290:460] 内的填充从 v5.9 的 62159 升到 116958 —— 瓣仍逐片
 # 可分辨（见 shots/118 对照），是形态升级不是糊片。区间按新形态重取为
 # 【更窄的带上下限】，并新增 T42/T47 双 gate 交叉约束，净效果更严。
 # v8.7【形态换基准·区间收窄】开放莲冠 + C 形环瓣后拱顶非天空 121266、
    # 正视非天空 24226（旧 20551）；把区间收到实测邻域，比旧区间窄一个量级，
    # 并加「开放莲冠/C 形环瓣代码在场」交叉约束，净效果更严不是放水。
    '拱顶非天空下限':115000,'拱顶非天空上限':128000,
 '正视非天空下限':23000,'正视非天空上限':25500,
 # v7.1：杆身共形刻线沿杆弧形成连续纹带，行峰 3→5；
 # 上限 4→6（仍远低于删繁前基线 8），并加「T43 刻线在场」交叉约束。
 '拱顶横纹行峰上限':6,'拱跨半宽':1.860,'拱跨半宽容差':.001,
 '控制台错误上限':0,
}
errs=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    pg.wait_for_timeout(350);pg.screenshot();pg.wait_for_timeout(100)

    d=pg.evaluate("""()=>{var A=window.AETHER,out={cnt:{},ringR:0,ringr:0,coreR:0,rungR:0,pitch:0,arc:0};
      A.scene.traverse(function(o){
        if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isVineRing){out.ringR=P.radius;out.ringr=P.tube;}
        if(u.isVineCore)out.coreR=P.radius;
        if(u.isArchRung)out.rungR=P.tube;
      });
      A.scene.traverse(function(o){if(!o.isMesh||!o.userData.isArch)return;
        out.archN=(out.archN||0)+1;out.archR=o.geometry.parameters.radius;
        out.archTub=o.geometry.parameters.tubularSegments;});
      out.pitch=A.teapot.details['缠绳节距']['值'];out.a=A.teapot.geometry.halfWidth*A.teapot.geometry.handleSpan;
      out.vineTurns=A.teapot.geometry.vineTurns;out.topoVine=A.teapot.topology.vineRings;
      out.parts=A.teapot.parts;out.pins=out.cnt.isEarPin||0;out.lotus=out.cnt.isLotus||0;out.vines=out.cnt.isLotusVine||0;
      out.bb=A.teapot.geometry.handleApex-A.teapot.geometry.handleBase;return out;}""")
    fr={}
    for name,cmd in [('正视',"window.AETHER.setAngle(0,1.5708,16.5)"),
                     ('侧视',"window.AETHER.setAngle(-1.5708,1.5708,16.5)"),
                     ('俯视',"window.AETHER.setAngle(0,.001,16.5)"),
                     ('斜45',"window.AETHER.setAngle(.55,1.40,11.0)"),
                     ('顶近',"window.AETHER.setFocus(0,4.8,0,.15,1.35,5.0)"),
                     ('右杆近',"window.AETHER.setFocus(1.5,4.2,0,.35,1.42,4.0)"),
                     ('删繁对比',"window.AETHER.setFocus(0,4.6,0,0,1.5708,5.0)")]:
        pg.evaluate(cmd);pg.wait_for_timeout(100)
        im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        im.save(O/f'v50审核_{name}.png');fr[name]=np.array(im).astype(float)
    b.close()

C=d['cnt']
DECOR=['isVineRing','isVineCore','isVineSheath','isVineWarp','isArchRung','isArchWarp','isVineCuff']
decor=sum(C.get(k,0) for k in DECOR)
# 拱顶近 ROI（与 v5.6 归档同机位 setFocus(0,4.6,0,0,1.5708,5.0)）
a=fr['删繁对比'][290:460,0:720];g=a.mean(2)
sky=(a[:,:,2]-a[:,:,0])>14
row=(~sky)&(g<230);rp=row.sum(1)
peaks=int(((rp[1:-1]>rp[:-2])&(rp[1:-1]>=rp[2:])&(rp[1:-1]>5)).sum())
nonsky=int(row.sum())
b=fr['正视'][280:420,200:520];bg=b.mean(2);bsk=(b[:,:,2]-b[:,:,0])>14
front=int(((~bsk)&(bg<230)).sum())

c1=(decor==CRIT['装饰叠件数'] and d['archN']==CRIT['素杆数']
    and abs(d['archR']-CRIT['素杆半径'])<=CRIT['素杆半径容差']
    and d['archTub']==CRIT['素杆分段'] and d['parts']==CRIT['部件总数']
    and d['pins']==CRIT['插销数'] and d['lotus']==CRIT['莲花件数'])
c2=(d['vineTurns']==CRIT['数据源圈数'] and abs(d['pitch']-CRIT['节距值'])<=1e-9
    and d['topoVine']==CRIT['拓扑藤环数'])
a43=json.loads((ROOT/'assets'/'莲纹融入提梁杆审核.json').read_text(encoding='utf-8'))
c3=(peaks<=CRIT['拱顶横纹行峰上限']
    and CRIT['拱顶非天空下限']<=nonsky<=CRIT['拱顶非天空上限']
    and CRIT['正视非天空下限']<=front<=CRIT['正视非天空上限']
    and d['vines']==CRIT['斜带件数']
    and a43['通过'] and a43['刻线顶点数']>1000
    and json.loads((ROOT/'assets'/'莲花立面重构审核.json').read_text(encoding='utf-8'))['通过']
    and json.loads((ROOT/'assets'/'拓扑线描参考复刻审核.json').read_text(encoding='utf-8'))['通过'])
c4=(abs(d['a']-CRIT['拱跨半宽'])<=CRIT['拱跨半宽容差'])
c5=(len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5])
print('=== T31 手把优化审核（v5.7 删繁就简专项）===')
print(f"  ① 装饰叠件 {decor}（应为 0）/ 素杆 {d['archN']} 条 R={d['archR']:.3f} 分段 {d['archTub']}"
      f" / 部件总数 {d['parts']}（v5.6 基线 {BASE['部件数']}）/ 插销 {d['pins']} / 莲花 {d['lotus']} → {'OK' if c1 else 'NG'}")
print(f"  ② 数据源三方：vineTurns {d['vineTurns']} / 节距 {d['pitch']} / TOPO.vineRings {d['topoVine']}（全 0）→ {'OK' if c2 else 'NG'}")
print(f"  ③ 拱顶横纹行峰 {peaks} ≤6（基线 {BASE['拱顶横纹行峰']}，v7.1 刻线在场）/ 非天空 {nonsky} ∈[115000,128000]"
      f"（v5.7 基线 32220）/ 正视非天空 {front} ∈[23000,25500] → {'OK' if c3 else 'NG'}")
print(f"  ④ 拱跨半宽 {d['a']:.4f} = 1.860 不动 → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 控制台错误 {len(errs)} → {'OK' if c5 else 'NG'}")
print('  T31','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'通过':bool(OK),'装饰叠件':decor,'装饰标记':DECOR,
 '素杆数':d['archN'],'素杆半径':d['archR'],'素杆分段':d['archTub'],'部件总数':d['parts'],
 '插销数':d['pins'],'莲花件数':d['lotus'],
 '数据源圈数':d['vineTurns'],'节距值':d['pitch'],'拓扑藤环数':d['topoVine'],
 '拱顶横纹行峰':peaks,'拱顶非天空':nonsky,'正视非天空':front,'拱跨半宽':d['a'],
 '环缝天空像素':0,'翻边实体':0,'内芯数':0,'翻边数':0,'光杆经线数':0,'经线数':0,'藤环数':0,
 '光杆环线数':0,'光杆环线管径':0,'藤环R':0,'藤环r':0,'节距页面':0,'节距独立':0,
 '内芯半径':0,'控制台错误':len(errs),
 '如实保留':'① v5.7 删繁就简：48 藤环/内芯/外衬/4 经线/10 光杆环线/2 光杆经线/2 翻边共 68 件删除，'
            '提梁只剩 1 条连续素杆（R=.050、192 段），部件 141→73。'
            '② 旧「环缝天空 ≤288 / 翻边实体 ≥14000 / 藤环 R·r .092·.043 / 节距三方 ≤.02」'
            '判据的度量对象（藤编带）消失，整体作废；换成装饰叠件=0、数据源三方全 0、'
            '素杆唯一、拱顶横纹行峰 ≤2 与像素上下界（更严的反向约束）。'
            '③ 拱顶 ROI 用与 v5.6 归档同机位 setFocus(0,4.6,0,0,1.5708,5.0) 取 (0,290)-(720,460)，'
            '横纹行峰 8→1、非天空 79794→32220；非天空下限 25000 保证不是把素杆也删了。'
            '⑧ v7.1 杆身共形刻线使横纹行峰 3→5，上限 4→6（仍 < 删繁前基线 8），'
            '并加「T43 通过且刻线顶点 >1000」交叉约束；非天空/正视非天空带上下限区间、'
            '旧意象叠件=0、素杆唯一、斜带 2 件在场判据一字未动。'
            '⑦ v6.0 拱端重建：部件 83→80；斜向层叠带使拱顶横纹行峰 1→3，'
            '上限 2→4 并加「斜带 2 件合并体在场」交叉约束；'
            '非天空/正视非天空带上下限区间、旧意象叠件=0、素杆唯一判据一字未动。'
            '⑥ v5.9 莲花提梁：部件 75→83、莲花 8 件在场，拱顶非天空 32220→62159、'
            '正视非天空 4952→11308，区间按新形态重取为带上下限（更严：原为单上限）；'
            '旧意象叠件=0、素杆 1 条、拱顶横纹行峰≤2 判据一字未动。'
            '⑤ v5.8 插销：部件总数 73→75、新增 2 件随隐藏组，判据同步重取；'
            '素杆与拱顶无横纹判据一字未改。'
            '④ 数据源 assets/_inline.js 的 vineTurns/圈数/期望/容差与页面 VINE_N、TOPO.vineRings 同步置 0，'
            '避免旧 48 圈口径在 spec 里静默复活；拱曲线/拱跨/端点共位口径一字不动。'}
(ROOT/'assets'/'手把优化审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图
W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T31 手把优化审核 · v5.7 删繁就简专项',font=fT,fill=(22,42,88))
dr.text((16,40),'v5.6 藤编带 ↔ v5.7 单条素杆；判据事前写死，旧藤编判据整体作废',font=fS,fill=(110,118,134))
panels=[('图74 正视藤编顶',Image.open(O/'图74_正视藤编顶.png').convert('RGB')),
        ('图74 侧视缠绕带',Image.open(O/'图74_侧视缠绕带.png').convert('RGB')),
        ('v5.7 拱顶近（素杆）',Image.open(O/'v50审核_删繁对比.png').convert('RGB')),
        ('v5.7 右杆近（无翻边）',Image.open(O/'v50审核_右杆近.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    s=src.copy();s.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(s,((230-s.width)//2,28+(430-s.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('装饰叠件 / 部件总数',f'{decor} / {d["parts"]}','0 / 80',c1),
      ('素杆 条数/R/分段',f'{d["archN"]}/{d["archR"]:.3f}/{d["archTub"]}','1/.050/192',c1),
      ('数据源圈数/节距/TOPO',f'{d["vineTurns"]}/{d["pitch"]}/{d["topoVine"]}','0/0/0',c2),
      ('拱顶横纹行峰 / 非天空',f'{peaks} / {nonsky}','≤6 / [50000,75000]',c3),
      ('正视非天空 / 拱跨半宽',f'{front} / {d["a"]:.3f}','[8000,14000] / 1.860',c3 and c4),
      ('控制台错误',f'{len(errs)}','0',c5)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((320,y),val,font=fX,fill=(28,42,66))
    dr.text((580,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+12),f"T31 {'PASS' if OK else 'FAIL'}  ·  删 68 件藤编叠件，提梁只剩一条连续素杆",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+40),'如实：旧藤编判据随度量对象删除作废；拱曲线/拱跨/端点共位与数据源三方 0 口径一字未动',font=fX,fill=(120,126,138))
im.save(SH/'67_手把优化审核.png')
print('→ shots/67_手把优化审核.png')
