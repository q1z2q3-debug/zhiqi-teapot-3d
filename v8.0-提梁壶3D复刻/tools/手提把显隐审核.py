"""T33 手提把显隐 + 斜纹升级审核 · v5.2。判据事前写死；几何+交互+像素真值。

用户：「整个手提把可以点击隐藏。同时针对手把进行升级」。
审核两件事：① 整组显隐功能（4 入口 / 2 反例 / W 态 / 回归）；
② 按图74 正视藤编顶的斜纹编织升级是否落地且没有破坏既有口径。
不 import 生成侧；只读页面暴露的 AETHER 与截图。
"""
import json, io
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

# 判据事前写死（相对基线与绝对阈值并列；基线来自 v5.1 归档与轮1实拍）
CRIT={
 # v5.4 口径变更（用户「手提把隐藏，壶耳朵不隐藏」）：
 # 隐藏组从 108 拆成 72（提梁拱+藤编带+挂环），耳部 36 件独立保留组。
 # v5.7 删繁就简：隐藏组 72→4（素杆 + 2 闭环 + sideEye）；
 # 斜纹/内芯/外衬/翻边/经线/光杆网格全部删除，旧「倾角 ±.088 交替」「T31 环缝天空」
 # 判据的度量对象消失，整体作废，换成装饰叠件=0 与素杆唯一的更严反向约束。
 '隐藏组部件数':11,'插销数':2,'莲花件数':8,'保留组部件数':36,'保留组默认可见':14,'保留组线稿可见':36,
 '隐藏态耳区深色下限':150,
 '藤环数':0,'内芯数':0,'外衬数':0,'翻边数':0,'经线数':0,
 '光杆环线数':0,'光杆经线数':0,'闭环数':0,'拱段数':1,
 '装饰叠件数':0,'倾角数':0,'素杆半径':.050,'素杆半径容差':1e-6,
 '内芯半径':0,'外衬半径':0,
 '侧视挂环深色基线':1022,'侧视挂环深色上限':30,
 '恢复逐像素回归上限':.05,'控制台错误上限':0,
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
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);window.AETHER.setAngle(0,1.5708,16.5);}")
    pg.wait_for_timeout(250);pg.screenshot();pg.wait_for_timeout(100)

    # 几何真值：分组 + 斜纹
    d=pg.evaluate("""()=>{var A=window.AETHER,out={cnt:{},ecnt:{},tilts:[],coreR:0,sheathR:0,sideEye:false,
                                      n:A.handleParts.length,en:A.earParts.length};
      A.earParts.forEach(function(o){var u=o.userData||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.ecnt[k]=(out.ecnt[k]||0)+1;});});
      A.handleParts.forEach(function(o){
        var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.weaveTilt!==undefined)out.tilts.push(u.weaveTilt);
        if(u.isVineCore)out.coreR=P.radius;
        if(u.isVineSheath)out.sheathR=P.radius;
        if(u.isArch)out.archR=P.radius;
        // sideEye：无 userData 标记，按位置与几何类型识别
        if(o.geometry.type==='TorusGeometry'&&Math.abs(o.position.x-1.82094)<.01&&Math.abs(o.position.y-3.1)<.01)
          out.sideEye=true;
      });return out;}""")
    base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(O/'v52审核_默认.png')

    # 入口 A：AETHER.setHandle
    pg.evaluate("window.AETHER.setHandle(false)")
    visA=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visEar=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    off=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(O/'v52审核_隐藏.png')
    r=off[530:610,560:620];g=r.mean(2)
    earDark=int((g<120).sum())
    hidTxt=pg.evaluate("document.getElementById('handleChip').textContent")
    # 入口 B：按钮
    pg.evaluate("document.getElementById('handleChip').click()")
    okB=bool(pg.evaluate('window.AETHER.getHandle()'))
    txt=pg.evaluate("document.getElementById('handleChip').textContent")
    # 入口 C：K 键
    pg.keyboard.press('k');okC=(pg.evaluate('window.AETHER.getHandle()')==False)
    # 入口 D：画布点击（先恢复）
    pg.evaluate("window.AETHER.setHandle(true)")
    hit=None
    # v5.7 量纲修正：素杆半径 .050 在 720 宽下仅 2~3px，旧固定候选点（为粗藤带设的）
    # 打不中杆。改由【素杆曲线真值 + camera.project】反算屏幕坐标，判据"必须点中素杆"不放宽。
    cand=pg.evaluate("""()=>{var A=window.AETHER,m=null;
      A.handleParts.forEach(function(o){if(o.userData&&o.userData.isArch)m=o;});
      var c=m.geometry.parameters.path,out=[];
      [.30,.38,.45,.50,.55,.62,.70].forEach(function(t){
        var v=c.getPoint(t).clone().project(A.camera);
        out.push([Math.round((v.x+1)/2*innerWidth),Math.round((1-v.y)/2*innerHeight)]);});
      return out;}""")
    for xy in cand+[(360,300),(360,340),(360,380),(360,420),(300,360),(420,360),(250,400),(470,400)]:
        pg.mouse.click(*xy);pg.wait_for_timeout(45)
        if not pg.evaluate('window.AETHER.getHandle()'):hit=xy;break
    okD=(hit is not None)
    # 反例 1：点空白不隐藏；反例 2：拖拽旋转不隐藏
    pg.evaluate("window.AETHER.setHandle(true)")
    for xy in [(100,200),(650,200),(360,1100)]:
        pg.mouse.click(*xy);pg.wait_for_timeout(35)
    noBlank=bool(pg.evaluate('window.AETHER.getHandle()'))
    pg.mouse.move(360,300);pg.mouse.down();pg.mouse.move(400,340,steps=6);pg.mouse.up();pg.wait_for_timeout(50)
    noDrag=bool(pg.evaluate('window.AETHER.getHandle()'))
    # W 态不覆盖
    pg.evaluate("window.AETHER.setHandle(false);window.AETHER.setWire(1)")
    visW=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    pg.evaluate("window.AETHER.setWire(0);window.AETHER.setHandle(true);window.AETHER.setAngle(0,1.5708,16.5)")
    back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    regress=float(np.abs(base-back).mean())
    # 斜纹近距
    pg.evaluate("window.AETHER.setFocus(0,4.8,0,.15,1.35,5.0)")
    Image.open(io.BytesIO(pg.screenshot())).convert('RGB').save(O/'v52审核_斜纹近距.png')
    b.close()

C=d['cnt'];EC=d['ecnt'];T=d['tilts']
alt=all(T[i]*T[i+1]<0 for i in range(len(T)-1)) if len(T)>1 else False
maxT=max([abs(x) for x in T],default=0)
a31=json.loads((ROOT/'assets'/'手把优化审核.json').read_text(encoding='utf-8'))
sky=a31['环缝天空像素']

earNeed={'isEarPost':2,'isEarCap':2,'isEarEye':2,'isEarBore':2,'isEyeHalo':4,
         'isEarBlend':2,'isBlendRing':6,'isBlendRay':16}
need={'isVineRing':CRIT['藤环数'],'isVineCore':CRIT['内芯数'],'isVineSheath':CRIT['外衬数'],
      'isVineCuff':CRIT['翻边数'],'isVineWarp':CRIT['经线数'],'isArchRung':CRIT['光杆环线数'],
      'isArchWarp':CRIT['光杆经线数'],'isClosedLoop':CRIT['闭环数'],'isArch':CRIT['拱段数']}
c1=(d['n']==CRIT['隐藏组部件数'] and all(C.get(k,0)==v for k,v in need.items()) and not d['sideEye']
    and d['en']==CRIT['保留组部件数'] and all(EC.get(k,0)==v for k,v in earNeed.items())
    and C.get('isEarPin',0)==CRIT['插销数'] and C.get('isHandlePin',0)==CRIT['插销数']
    and C.get('isLotus',0)==CRIT['莲花件数'])
# v5.4：隐藏态【壶耳必须仍在】。原「挂环 ROI 深色=0」判据作废（耳柱本来就该占像素），
# 改为正向约束：保留组可见 14、耳区深色 ≥150、按钮文案注明「壶耳保留」。
c2=(visA==0 and visW==0 and visEar==CRIT['保留组默认可见']
    and earDark>=CRIT['隐藏态耳区深色下限'] and '壶耳保留' in hidTxt)
c3=(okB and okC and okD and noBlank and noDrag and 'ON' in txt)
c4=(regress<=CRIT['恢复逐像素回归上限'])
DECOR=['isVineRing','isVineCore','isVineSheath','isVineWarp','isArchRung','isArchWarp','isVineCuff']
decor=sum(C.get(k,0) for k in DECOR)
c5=(len(T)==CRIT['倾角数'] and decor==CRIT['装饰叠件数']
    and C.get('isArch',0)==CRIT['拱段数']
    and abs(d.get('archR',0)-CRIT['素杆半径'])<=CRIT['素杆半径容差'])
c6=(len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T33 手提把显隐 + 斜纹升级审核 ===')
print(f"  ① 隐藏组 {d['n']}（含 2 插销 + 8 莲花件）/ {len(need)} 类标记齐备 / sideEye 已按参考删除"
      f" / 保留组 {d['en']} 件 8 类齐备 → {'OK' if c1 else 'NG'}")
print(f"  ② 隐藏组可见 {visA} / W态 {visW} / 【保留组可见 {visEar}】"
      f" / 耳区深色 {earDark} ≥{CRIT['隐藏态耳区深色下限']} / 文案含「壶耳保留」 → {'OK' if c2 else 'NG'}")
print(f"  ③ 4 入口：按钮 {okB} / K键 {okC} / 画布点击 {okD} @{hit}；"
      f"2 反例：空白 {noBlank} / 拖拽 {noDrag}；文案「{txt}」→ {'OK' if c3 else 'NG'}")
print(f"  ④ 恢复逐像素回归 {regress:.4f} ≤{CRIT['恢复逐像素回归上限']} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 删繁就简：斜纹 {len(T)} 环（应 0）/ 装饰叠件 {decor}（应 0）"
      f" / 素杆 {C.get('isArch',0)} 条 R={d.get('archR',0):.3f} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 控制台错误 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T33','PASS' if OK else 'FAIL')

out={'判据':CRIT,'通过':bool(OK),'分组部件数':d['n'],'插销数':C.get('isEarPin',0),'莲花件数':C.get('isLotus',0),'标记':C,
 '侧视挂环在场':d['sideEye'],'隐藏后可见':visA,'W态可见':visW,'隐藏态耳区深色':earDark,
 '保留组部件数':d['en'],'保留组标记':EC,'隐藏态保留组可见':visEar,'隐藏态耳区深色':earDark,
 '隐藏态按钮文案':hidTxt,
 '按钮':okB,'K键':okC,'画布点击':okD,'命中点':hit,'点空白不隐藏':noBlank,'拖拽不隐藏':noDrag,
 '按钮文案':txt,'恢复回归':regress,'倾角数':len(T),'倾角交替':alt,'倾角最大':maxT,
 '内芯半径':d['coreR'],'外衬半径':d['sheathR'],'T31环缝天空':sky,'控制台错误':len(errs),
 '如实保留':'⑩ v6.0 拱端按参考重建：删闭环 2 件与 sideEye，隐藏组 14→11、'
            '闭环数 2→0、sideEye 在场→不在场（反向约束）；'
            '保留组 36/14、4 入口 2 反例、恢复回归判据一字未改。'
            '⑨ v5.9 莲花提梁：隐藏组 6→14（+8 莲花件），随 K/按钮/画布点击一并隐藏；'
            '保留组 36/14、4 入口 2 反例、恢复回归判据一字未改。'
            '⑧ v5.8 插销：隐藏组 4→6（+2 插销），随 K/按钮/画布点击一并隐藏，'
            '保留组 36/14 与 4 入口 2 反例判据一字未改。'
            '⑦ v5.7 删繁就简：隐藏组 72→4（素杆+2 闭环+sideEye），保留组 36 件不变；'
            '68 件藤编装饰删除，旧斜纹交替/T31 环缝天空判据作废，换装饰叠件=0 与素杆唯一；'
            '画布点击改由素杆曲线 + camera.project 反算屏幕点（量纲修正，判据不放宽）。'
            '① v5.4 分组拆分：隐藏组 72 件（提梁拱/藤编带/挂环），保留组 36 件（耳柱/圆孔/领圈/线稿网格）；'
            '描边是子对象，隐藏父 mesh 自动连带。'
            '② 隐藏态靠按钮 / K 恢复；画布点击只在 handle=true 时生效，避免误触复原。'
            '③ 斜纹倾角 ±.088rad(5.04°) 属设计性表达，T28 夹角 ≤8° 口径内；'
            '外衬 R=.124 是为斜纹开缝补的连续底衬，非实测藤编剖面。'
            '④ 恢复回归 0.05 阈值含一帧合成噪声，非 0.0000 硬等值。'
            '⑤ T11 耳环穿孔等既有 gate 在默认态运行，不受显隐影响。'
            '⑥ v5.3 融合新件先入组（108 件），v5.4 按用户要求拆出 36 件壶耳保留组；'
            '关键标记改 9 类 + 保留组 8 类，并把「隐藏态耳区深色=0」换成正向约束 ≥150。'}
(ROOT/'assets'/'手提把显隐审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T33 手提把显隐 · v5.7 删繁就简',font=fT,fill=(22,42,88))
dr.text((16,40),'默认 / 隐藏 / 素杆近距；4 入口 2 反例、W 态与回归均实测',font=fS,fill=(110,118,134))
panels=[('默认态（手提把 ON）',Image.open(O/'v52审核_默认.png').convert('RGB')),
        ('隐藏态（整组消失）',Image.open(O/'v52审核_隐藏.png').convert('RGB')),
        ('斜纹编织近距',Image.open(O/'v52审核_斜纹近距.png').convert('RGB')),
        ('图74 正视藤编顶（参考）',Image.open(O/'图74_正视藤编顶.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    s=src.copy();s.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(s,((230-s.width)//2,28+(430-s.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('隐藏组 / 标记 / 保留组',f"{d['n']} / {len(need)}类 / {d['en']}",f'=11（含 2 插销 + 8 莲花）/ 齐备 / 36',c1),
      ('隐藏可见 / W态 / 耳可见',f'{visA} / {visW} / {visEar}','0 / 0 / 14',c2),
      ('隐藏态耳区深色',f'{earDark}',f'≥{CRIT["隐藏态耳区深色下限"]}',c2),
      ('4入口 / 2反例',f'{sum([okB,okC,okD])}/3 · {sum([noBlank,noDrag])}/2','3/3 · 2/2',c3),
      ('恢复逐像素回归',f'{regress:.4f}',f'≤{CRIT["恢复逐像素回归上限"]}',c4),
      ('斜纹/装饰叠件/素杆',f'{len(T)}/{decor}/{C.get("isArch",0)}','0/0/1',c5),
      ('控制台错误',f'{len(errs)}','0',c6)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((600,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+12),f"T33 {'PASS' if OK else 'FAIL'}  ·  隐藏组精简到 4 件，素杆仍可点击隐藏、壶耳保留",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+40),'如实：旧斜纹/外衬判据随叠件删除作废；隐藏态靠按钮或 K 恢复；画布点击按素杆真值定位',font=fX,fill=(120,126,138))
im.save(SH/'73_手提把显隐审核.png')
print('→ shots/73_手提把显隐审核.png')
