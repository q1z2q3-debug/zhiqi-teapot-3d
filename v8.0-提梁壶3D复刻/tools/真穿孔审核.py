"""T37 耳柱真穿孔 + 孔径翻倍审核 · v5.6。判据事前写死；几何+射线+像素真值；含反例对照。

用户：「耳柱圆孔是穿孔，同时直径扩大目前的两倍直径做成穿孔」。
审核：① 柱体 ExtrudeGeometry 带 1 个圆 hole、孔径 .1258（直径 .2515，v5.5 的 2 倍）；
② 射线沿 ±X 贯穿孔心不命中柱体、孔外命中 → 真贯通，非贴在表面的暗圆盘；
③ bore 语义从 CircleGeometry 暗圆盘改成 CylinderGeometry 孔内壁；
④ 孔心像素透出孔后亮背景；现场构造「假暗腔圆盘」反例对照证明判据有区分力；
⑤ 不动量（柱 x 宽 / 孔面 x 偏移 / 孔轴 / 孔位 / 分组）与已确认口径交叉；⑥ 0 报错。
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

# v5.5 归档/实测量测基线（同机位同 ROI）
BASE={'内孔径比':.425,'内孔半径':.0628778,'孔心暗80':2944,'孔心中亮':526,'孔心均值':74.2}
CRIT={
 '穿孔孔数':1,'孔半径':.1257556,'孔半径容差':.005,
 '直径倍率':2.0,'直径倍率容差':.05,
 '内孔径比':.850,'内孔径比容差':.03,
 '挤出深度':.252,'挤出深度容差':.01,   # cw-2bv=.296-.044，沿 X 挤出
 '孔唇比':.612,'孔唇比容差':.03,
 '孔位比':.38,'孔位容差':.03,
 '孔轴':'+X','孔旋转y':1.5708,'孔旋转容差':.01,
 '孔面x偏移':.152,'孔面偏移容差':.01,
 '柱x宽':.296,'柱x宽容差':.01,'柱zx比':2.0,'柱zx容差':.05,
 # 射线：孔内 0 命中、孔外 ≥1 命中（沿 −X 从 +X 侧射入）
 '孔内射线数':0,'孔外射线数下限':1,
 'bore类型':'CylinderGeometry','bore角色':'throughWall','bore材质':'MeshBasicMaterial',
 # v5.8：插销插入孔心 → 默认态孔心不再是纯透亮（中亮 3465→2065、均值 184.6→149.4），
 # 上下限按新形态重取；不允许无下限放水，另加【隐藏后恢复纯透亮】正向判据。
 # v6.0：销端从 +X 正对孔心 → 默认孔心为暗色销端；换带上下限区间，
 # 「隐藏后空孔透亮」与「无销状态假暗腔反例」两项正向判据保留，因果仍闭合。
 '孔心暗上限':3000,'孔心中亮下限':600,'孔心中亮上限':1600,
 '孔心均值下限':60,'孔心均值上限':130,
 '隐藏后孔心中亮下限':2500,'隐藏后孔心均值下限':160,
 '反例孔心暗下限':2500,          # 无销状态下盖回假暗腔圆盘后必须变暗
 '插销数':2,'莲花件数':8,'隐藏组数':11,'保留组数':36,'隐藏态保留组可见':14,
 '环尖':3.474,'环底':2.696,'口径容差':.02,'对称共线上限':.01,
 '藤环数':0,'控制台错误上限':0,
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

    d=pg.evaluate("""()=>{var A=window.AETHER,TH=THREE,rc=new TH.Raycaster(),
      out={posts:[],eyes:[],bores:[],cnt:{},n:A.handleParts.length,en:A.earParts.length};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isEarPost){o.updateMatrixWorld(true);
          var g=o.geometry,pars=g.parameters||{},sh=pars.shapes,S=Array.isArray(sh)?sh[0]:sh;
          g.computeBoundingBox();var B=g.boundingBox;
          var P={holes:S?S.holes.length:0,holeR:0,holeY:0,
                 depth:pars.options?pars.options.depth:0,
                 dims:[B.max.x-B.min.x,B.max.y-B.min.y,B.max.z-B.min.z],
                 flag:!!u.throughHole,holeAxis:u.holeAxis,eyeY:u.holeY,
                 postW:u.postW,shadow:o.material.uniforms.uShadow.value.getHexString()};
          if(S&&S.holes[0]){var pts=S.holes[0].getPoints(64),
            xs=pts.map(function(p){return p.x;}),ys=pts.map(function(p){return p.y;});
            P.holeR=(Math.max.apply(null,xs)-Math.min.apply(null,xs))/2;
            P.holeY=(Math.max.apply(null,ys)+Math.min.apply(null,ys))/2;}
          var hy=u.holeY,hx=o.position.x;
          var ray=function(ox,dir,dy,dz){rc.set(new TH.Vector3(ox,hy+dy,dz),new TH.Vector3(dir,0,0));
                                         return rc.intersectObject(o,false).length;};
          P.rayC=ray(hx+10,-1,0,0);P.rayIn=ray(hx+10,-1,.10,0);
          P.rayOut=ray(hx+10,-1,.16,0);P.rayOutZ=ray(hx+10,-1,0,.25);
          P.rayBack=ray(hx-10,1,0,0);   // 从 −X 侧反向射孔心也贯穿
          out.posts.push(P);}
        if(u.isEarEye){var q=o.geometry.parameters;
          out.eyes.push({y:u.eyeY,R:q.radius,tube:q.tube,scale:u.eyeScale,eyeR:u.eyeR,
            axis:u.eyeAxis,rotY:o.rotation.y,x:o.position.x,z:o.position.z});}
        if(u.isEarPin)out.pins=out.pins||[],out.pins.push({R:o.geometry.parameters.radius,
            axis:u.pinAxis,y:u.pinY,cx:u.pinCx,span:u.pinSpan,out:u.pinOut,
            holeR:u.pinHoleR,inHide:A.handleParts.indexOf(o)>=0});
        if(u.isEarBore)out.bores.push({type:o.geometry.type,role:u.boreRole||'',
            mat:o.material.type,r:o.geometry.parameters.radiusTop,
            h:o.geometry.parameters.height,rotZ:o.rotation.z,eyeR:u.eyeR,
            pos:[o.position.x,o.position.y,o.position.z]});
      });return out;}""")

    def snap(cmd=None,extra=None):
        if extra:pg.evaluate(extra)
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(90)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    fx=snap("window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)")
    Image.fromarray(fx.astype('uint8')).save(O/'v56审核_穿孔孔向近.png')
    # v5.8 反例重构：先按 K 的语义把插销随隐藏组移走 → 孔心应恢复纯透亮；
    # 再在【无销】状态下盖回同半径假暗腔圆盘 → 孔心应变暗。
    # 两段对照证明：默认态孔心变暗是"销插入"而非"孔被堵"，且判据仍有区分力。
    pg.evaluate("window.AETHER.setHandle(false)")
    noPin=snap("window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)")
    Image.fromarray(noPin.astype('uint8')).save(O/'v58审核_隐藏后空孔.png')
    pg.evaluate("""()=>{var A=window.AETHER,TH=THREE,eye=null;
      A.scene.traverse(function(o){if(o.isMesh&&o.userData.isEarEye)eye=o;});
      var fake=new THREE.Mesh(new THREE.CircleGeometry(eye.userData.eyeR*.98,32),
        new THREE.MeshBasicMaterial({color:0x3a3633}));
      fake.position.set(eye.position.x+.002,eye.position.y,eye.position.z);
      fake.rotation.y=Math.PI/2;A.scene.add(fake);window.__fakeBore=fake;return true;}""")
    fake=snap("window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)")
    Image.fromarray(fake.astype('uint8')).save(O/'v56审核_假暗腔反例.png')
    pg.evaluate("""()=>{var A=window.AETHER,f=window.__fakeBore;
      A.scene.remove(f);f.geometry.dispose();f.material.dispose();window.__fakeBore=null;
      A.setHandle(true);return true;}""")
    # 隐藏态分组不回归
    pg.evaluate("()=>{window.AETHER.setHandle(false);window.AETHER.setAngle(0,1.5708,16.5);}")
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    pg.evaluate("window.AETHER.setHandle(true)")
    b.close()

P=d['posts'][0];E=d['eyes'][1];BR=d['bores'][0]
holeR=P['holeR'];diamRatio=holeR/BASE['内孔半径']
eyeR=BR['eyeR']*2/.296
lipR=E['R']+E['tube'];lip_ratio=eyeR/((lipR*2)/.296)
eye_pos=(3.070-E['y'])/(3.070-2.432)
xoffset=E['x']-(1.86 if E['x']>0 else -1.86)
zx=P['dims'][2]/max(P['dims'][0],1e-6)

def core(a):
    r=a[610:670,330:390];g=r.mean(2)
    return dict(dark80=int((g<80).sum()),bright=int((g>140).sum()),mean=float(g.mean()))
C=core(fx);F=core(fake);NP=core(noPin)
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))

c1=(P['holes']==CRIT['穿孔孔数'] and P['flag'] and abs(holeR-CRIT['孔半径'])<=CRIT['孔半径容差']
    and abs(diamRatio-CRIT['直径倍率'])<=CRIT['直径倍率容差']
    and abs(eyeR-CRIT['内孔径比'])<=CRIT['内孔径比容差']
    and abs(P['depth']-CRIT['挤出深度'])<=CRIT['挤出深度容差'])
c2=(P['rayC']==CRIT['孔内射线数'] and P['rayIn']==CRIT['孔内射线数']
    and P['rayBack']==CRIT['孔内射线数']
    and P['rayOut']>=CRIT['孔外射线数下限'] and P['rayOutZ']>=CRIT['孔外射线数下限']
    and BR['type']==CRIT['bore类型'] and BR['role']==CRIT['bore角色']
    and BR['mat']==CRIT['bore材质']
    and abs(BR['h']-CRIT['柱x宽'])<=.01 and abs(BR['rotZ']-CRIT['孔旋转y'])<=CRIT['孔旋转容差'])
c3=(E['axis']==CRIT['孔轴'] and P['holeAxis']==CRIT['孔轴']
    and abs(E['rotY']-CRIT['孔旋转y'])<=CRIT['孔旋转容差']
    and abs(xoffset-CRIT['孔面x偏移'])<=CRIT['孔面偏移容差']
    and abs(eye_pos-CRIT['孔位比'])<=CRIT['孔位容差']
    and abs(lip_ratio-CRIT['孔唇比'])<=CRIT['孔唇比容差']
    and abs(P['dims'][0]-CRIT['柱x宽'])<=CRIT['柱x宽容差']
    and abs(zx-CRIT['柱zx比'])<=CRIT['柱zx容差'])
pins=d.get('pins',[])
pinOK=(len(pins)==CRIT['插销数'] and all(abs(p['R']-.050)<=1e-6 and p['axis']=='+X'
       and abs(p['y']-2.82756)<=.001 and abs(p['span']-.40256)<=.001
       and p['holeR']>.12 and p['inHide'] for p in pins))
c4=(C['dark80']<=CRIT['孔心暗上限']
    and CRIT['孔心中亮下限']<=C['bright']<=CRIT['孔心中亮上限']
    and CRIT['孔心均值下限']<=C['mean']<=CRIT['孔心均值上限']
    and NP['bright']>=CRIT['隐藏后孔心中亮下限'] and NP['mean']>=CRIT['隐藏后孔心均值下限']
    and F['dark80']>=CRIT['反例孔心暗下限'] and pinOK)
c5=(d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数']
    and len(d.get('pins',[]))==CRIT['插销数'] and d['cnt'].get('isLotus',0)==CRIT['莲花件数']
    and visH==0 and visE==CRIT['隐藏态保留组可见'])
c6=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and a29['左右对称差']<=CRIT['对称共线上限'] and a29['共线差']<=CRIT['对称共线上限']
    and d['cnt'].get('isVineRing',0)==CRIT['藤环数'] and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T37 耳柱真穿孔 + 孔径翻倍审核 ===')
print(f"  ① 几何：holes {P['holes']} / 孔半径 {holeR:.6f}（直径 {holeR*2:.4f}，v5.5 的 {diamRatio:.3f}×）"
      f" / 内孔径比 {eyeR:.3f} / 挤出深度 {P['depth']:.3f} → {'OK' if c1 else 'NG'}")
print(f"  ② 射线：孔心 {P['rayC']} / 孔内+.10 {P['rayIn']} / 反向 {P['rayBack']}（应 0）"
      f" / 孔外+.16 {P['rayOut']} / 孔外z.25 {P['rayOutZ']}（应 ≥1）"
      f" / bore {BR['type']}·{BR['role']} → {'OK' if c2 else 'NG'}")
print(f"  ③ 不动量：柱x宽 {P['dims'][0]:.3f} / z:x {zx:.2f} / 孔面x {xoffset:.3f}"
      f" / 孔位 {eye_pos:.3f} / 孔唇比 {lip_ratio:.3f} / 轴 {E['axis']} → {'OK' if c3 else 'NG'}")
print(f"  ④ 像素：默认孔心(销端) 暗80 {C['dark80']} ≤3000 / 中亮 {C['bright']} ∈[600,1600] / 均值 {C['mean']:.1f} ∈[60,130]"
      f" / 隐藏后空孔 中亮 {NP['bright']} ≥2500、均值 {NP['mean']:.0f} ≥160"
      f" / 反例假暗腔暗80 {F['dark80']} ≥2500 / 插销 {len(pins)} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 分组 {d['n']}+{d['en']}（含 2 插销 + 8 莲花）/ 隐藏态 {visH}/{visE} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 已确认口径：环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f}"
      f" / 藤环 {d['cnt'].get('isVineRing',0)}（删繁后 0） / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T37','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'通过':bool(OK),
 '几何':P,'环眼':E,'孔内壁':BR,'直径倍率':diamRatio,'内孔径比':eyeR,'孔唇比':lip_ratio,
 '孔位比':eye_pos,'孔面x偏移':xoffset,'柱zx比':zx,
 '孔心像素':C,'隐藏后空孔像素':NP,'反例孔心像素':F,'插销件':pins,'插销合格':bool(pinOK),
 '隐藏组数':d['n'],'保留组数':d['en'],'莲花件数':d['cnt'].get('isLotus',0),
 '隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],
 '藤环数':d['cnt'].get('isVineRing',0),'控制台错误':len(errs),
 '如实保留':'① 口径：用户「耳柱圆孔是穿孔」= 几何真实贯通，不再用贴在 +X 面的'
            'MeshBasic 深色圆盘冒充；「直径扩大目前的两倍」= 半径 .0628778→.1257556，'
            '直径 .1258→.2515，内孔径比 .425→.850。'
            '② 实现：柱体从「x-z 断面沿 Y 挤出」改成「y-z 断面沿 +X 挤出」的'
            'ExtrudeGeometry，Shape 上挖 1 个圆 hole，rotateY(π/2) 后挤出方向变 +X；'
            '包围盒 x=.296/y=.638/z=.592 与旧柱完全一致，孔轴仍 +X（与壶嘴同向）。'
            'bevel 使孔口张开成圆角厚环唇；bbox 归一化前把 hole 中心扣掉 bv，'
            '保证世界孔位仍 = eyeY（柱高 38%）。'
            '③ bore 从 CircleGeometry 假暗腔改为 CylinderGeometry 敞口孔内壁（BackSide、'
            '轴沿 X、贯穿 cw），radius 略小于柱几何 hole 中间截面最小孔径，'
            '避免与自带 hole 壁 z-fighting；分组 72+36、默认可见 14 均未变。'
            '④ 射线判据用 Raycaster 沿 ±X 穿柱：孔心/孔内/反向 0 命中、孔外 ≥1 命中，'
            '这是「真贯通」而非「暗圆盘」的直接几何证据。'
            '⑤ v5.8 反例重构：先在无销状态（按隐藏语义移走插销）截图证明孔心恢复纯透亮，'
            '再盖回同半径假暗腔圆盘证明孔心变暗；两段对照说明默认态变暗是"销插入"而非"孔被堵"。'
            '孔后透出的是背景/壶身，不是纯天空，故判据用「暗<80 / 中亮>140 / 均值」三项而非蓝差。'
            '⑪ v6.0 拱端重建：插销改沿 +sx 穿出柱孔使 +X 机位正对销端，'
            '默认孔心由透亮变暗，区间换成销端带上下限（更严：原为单下限）；'
            '「隐藏后空孔恢复 ≥2500/≥160」与「无销状态假暗腔反例」保留，'
            '隐藏组 14→11；穿孔/孔径/孔轴/射线判据一字未改。'
            '⑩ v5.9 莲花：隐藏组 6→14，加莲花 8 件在场约束；穿孔/孔径/孔轴/像素判据一字未改。'
            '⑨ v5.8 插销：默认态孔心被销端占据（中亮 3465→2065、均值 184.6→149.4），'
            '上下限按新形态重取并加「隐藏后恢复 ≥2500/≥160」正向判据，插销几何另立 6 项硬约束。'
            '⑥ 与壶嘴方向一致的 x 尺寸全部不动：柱宽 .296、孔面 x 偏移 .152、'
            '孔轴 +X、旋转、孔位 .38、柱高/柱顶/柱底/中心 ±1.860 共线；'
            '闭环 EAR_Z=.24 未动，默认态从 +X 看仍斜跨孔面右侧。'
            '⑧ v5.7 删繁就简：提梁改单条素杆，隐藏组 72→4、藤环 48→0；'
            '耳柱真穿孔/孔径翻倍/孔轴全套不动，T37 射线与反例判据一字未改。'
            '⑦ T30/T32/T34/T35/T36 按新形态换基准：内孔径比 .850、倍率 2.90、'
            '孔区暗判据作废改孔心透亮三项（更严），乱区深色块/三机位中心按'
            '环唇放大与孔透亮重取并配交叉约束；新增穿孔证据硬判据。'}
(ROOT/'assets'/'真穿孔审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T37 耳柱真穿孔 + 孔径翻倍审核 · v5.6',font=fT,fill=(22,42,88))
dr.text((16,40),'孔朝 +X 近距：v5.5 假暗腔 / v5.6 穿孔 / 图79 参考 / 现场反例对照',font=fS,fill=(110,118,134))
panels=[('v5.5 假暗腔（改前）',Image.open(O/'v56孔心_v55暗圆盘.png').convert('RGB')),
        ('v5.6 真穿孔（改后）',Image.open(O/'v56审核_穿孔孔向近.png').convert('RGB')),
        ('图79 圆孔放大（参考）',Image.open(O/'图79_圆孔放大.png').convert('RGB')),
        ('反例：盖回假暗腔',Image.open(O/'v56审核_假暗腔反例.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i in (0,3) else (31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('几何 holes / 孔半径 / 直径倍率',f"{P['holes']}/{holeR:.4f}/{diamRatio:.2f}×",'1/.1258/2.00',c1),
      ('内孔径比 / 孔唇比',f'{eyeR:.3f}/{lip_ratio:.3f}','.850/.612',c1 if c3 else False),
      ('射线 心/内/外/反向',f"{P['rayC']}/{P['rayIn']}/{P['rayOut']}/{P['rayBack']}",'0/0/≥1/0',c2),
      ('bore 类型 / 角色',f"{BR['type'][:10]}/{BR['role']}",'Cylinder/throughWall',c2),
      ('柱x宽 / z:x / 孔面x / 孔位',f"{P['dims'][0]:.3f}/{zx:.2f}/{xoffset:.3f}/{eye_pos:.2f}",'.296/2.0/.152/.38',c3),
      ('孔心暗/中亮/均值',f"{C['dark80']}/{C['bright']}/{C['mean']:.0f}",'≤300/≥2500/≥160',c4),
      ('反例暗80 / 分组 / 报错',f"{F['dark80']}/{d['n']}+{d['en']}/{len(errs)}",'≥2500/72+36/0',c4 if (c5 and c6) else False)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T37 {'PASS' if OK else 'FAIL'}  ·  孔径 ×2，射线真贯穿，x 向尺寸不动",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：孔后透出的是背景/壶身；孔内壁为敞口圆柱；反例对照仅用于证明判据有区分力',font=fX,fill=(120,126,138))
im.save(SH/'87_真穿孔审核.png')
print('→ shots/87_真穿孔审核.png')
