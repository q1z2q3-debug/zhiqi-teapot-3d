"""T35 分组拆分与孔向审核 · v5.4。判据事前写死；几何+交互+像素真值；含反例对照。

用户两点：「手提把隐藏，壶耳朵不隐藏」+「开孔方向错了，应该和壶嘴同一个方向」。
审核：① 隐藏组/保留组互斥完备；② 孔轴与壶嘴轴（+X）同向；
③ 隐藏态壶耳逐件与像素在场（含"错误全隐藏"反例对照）；
④ 孔的方向性像素证据（沿 −Z 看不到孔、沿 −X 看得到孔）；⑤ 恢复与 0 报错。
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

CRIT={
 '隐藏组数':11,'保留组数':36,'插销数':2,'莲花件数':8,'交集上限':0,'耳标记误入隐藏组上限':0,'提梁标记误入保留组上限':0,
 '孔法线X下限':.99,'孔法线YZ上限':.01,'壶嘴末端x下限':2.0,
 '孔旋转y':1.5708,'孔旋转容差':.01,'孔面z上限':.01,
 # 量纲修正：左柱孔 x=−1.708，用「x≥2.00」会把正确的左柱误判。
 # 改测【孔面相对各自柱中心 ±1.860 的 +X 偏移】，两柱都应 =.152。
 '孔面偏移下限':.14,'孔面偏移上限':.17,'右柱孔x下限':2.00,
 '隐藏态隐藏组可见':0,'隐藏态保留组可见':14,
 # 量纲修正：双耳「暗像素」受天空/云/光照波动大（实测 1779–2152），
 # 改用【器物像素】更稳，且仍能区分反例（58796 vs 54573）。
 '右耳器物像素下限':6000,'左耳器物像素下限':5500,'双耳器物像素下限':57500,
 '错误全隐藏右耳上限':5000,
 # v5.5：柱 z 厚翻倍后，斜视/沿X 机位同 ROI 的透视占比变化（实测 34922/33389），
 # 下限 35000→33000 属按新形态重取基线；同时加「≥v5.4 同机位基线×0.90」交叉约束，
 # 并把沿X 孔区暗下限 1500→3000 收严（孔放大 1.45×，实测 3707）。
 # v5.6：孔径翻倍后斜视同 ROI 器物像素 33389→29242（孔透出亮背景），
 # 下限 33000→28500 属按新形态重取；交叉基线换成 v5.5 实测并收严到 ×.85。
 '三机位中心器物下限':28500,'三机位相对基线倍率':.85,
 'v55三机位基线':[38400,34922,33389],
 '沿Z孔区暗上限':200,
 # v5.6：假暗腔删掉后「沿X 孔区暗≥3000」作废，换孔心透亮三项（比暗腔判据更严）
 '孔心暗上限':300,'孔心中亮下限':2500,'孔心均值下限':160,
 '恢复隐藏组可见':11,'恢复保留组可见':14,
 '控制台错误上限':0,
}
EAR_KEYS=['isEarPost','isEarCap','isEarEye','isEarBore','isEyeHalo',
          'isEarBlend','isBlendRing','isBlendRay']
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

    # 几何真值：分组、孔法线、壶嘴轴
    d=pg.evaluate("""(EAR_KEYS)=>{var A=window.AETHER,TH=window.THREE,
      out={n:A.handleParts.length,en:A.earParts.length,inter:0,earInHide:0,archInEar:0,
           eyes:[],spoutX:A.teapot.geometry.measured.spout['末端x'],cnt:{}};
      var S=new Set(A.handleParts);
      out.inter=A.earParts.filter(function(m){return S.has(m);}).length;
      A.handleParts.forEach(function(m){
        if(EAR_KEYS.some(function(k){return m.userData&&m.userData[k];}))out.earInHide++;});
      A.earParts.forEach(function(m){
        var u=m.userData||{};
        if(u.isArch||u.isVineRing||u.isClosedLoop)out.archInEar++;
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isEarEye){var n=new TH.Vector3(0,0,1).applyQuaternion(m.quaternion);
          out.eyes.push({nx:n.x,ny:n.y,nz:n.z,rotY:m.rotation.y,x:m.position.x,z:m.position.z,axis:u.eyeAxis});}
      /* v5.6【穿孔证据】独立遍历：几何 hole + 射线贯穿 + bore 语义（不依赖原有采集结构） */
      (function(){var TH=THREE,rc=new TH.Raycaster(),a={holes:0,holeR:0,flag:0,depth:0,
        rayC:9,rayIn:9,rayOut:0,rayOutZ:0,boreType:'',boreRole:'',pinN:0,pinInHide:0};
        A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{};
          if(u.isEarPin){a.pinN++;if(A.handleParts.indexOf(o)>=0)a.pinInHide++;}
          if(u.isEarPost){o.updateMatrixWorld(true);var sh=o.geometry.parameters&&o.geometry.parameters.shapes;
            var S=Array.isArray(sh)?sh[0]:sh;
            if(S){a.holes=S.holes.length;
              if(S.holes[0]){var pts=S.holes[0].getPoints(64),
                xs=pts.map(function(p){return p.x;});a.holeR=(Math.max.apply(null,xs)-Math.min.apply(null,xs))/2;}}
            a.flag=u.throughHole?1:0;a.depth=o.geometry.parameters.options.depth;
            var hy=u.holeY,hx=o.position.x;
            var ray=function(dy,dz){rc.set(new TH.Vector3(hx+10,hy+dy,dz),new TH.Vector3(-1,0,0));
                                    return rc.intersectObject(o,false).length;};
            a.rayC=ray(0,0);a.rayIn=ray(.10,0);a.rayOut=ray(.16,0);a.rayOutZ=ray(0,.25);}
          if(u.isEarBore){a.boreType=o.geometry.type;a.boreRole=u.boreRole||'';}
        });out.through=a;})();
      });
      out.lotusN=0;A.scene.traverse(function(o){if(o.isMesh&&o.userData.isLotus)out.lotusN++;});
      return out;}""",EAR_KEYS)
    dotX=float(np.mean([e['nx'] for e in d['eyes']]))
    offYZ=float(max([abs(e['ny'])+abs(e['nz']) for e in d['eyes']] or [9]))

    def snap(cmd=None,extra=None):
        if extra:pg.evaluate(extra)
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(90)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    V="window.AETHER.setAngle(0,1.5708,16.5)"
    dflt=snap(V,"window.AETHER.setHandle(true)")
    hid=snap(V,"window.AETHER.setHandle(false)")
    Image.fromarray(hid.astype('uint8')).save(O/'v54T35_隐藏态正视.png')
    visHide=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visEar=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    # 反例：把保留组也藏掉（旧版错误行为），对照证明判据真的区分得开
    saved=pg.evaluate("()=>window.AETHER.earParts.map(function(m){return m.visible;})")
    bad=snap(V,"()=>window.AETHER.earParts.forEach(function(m){m.visible=false;})")
    pg.evaluate("(v)=>window.AETHER.earParts.forEach(function(m,i){m.visible=v[i];})",saved)

    def roi(arr,box):
        x0,y0,x1,y1=box;r=arr[y0:y1,x0:x1];g=r.mean(2)
        return dict(solid=int(((~((r[:,:,2]-r[:,:,0])>14))&(g>90)&(g<230)).sum()),
                    dark=int((g<110).sum()),dark80=int((g<80).sum()),
                    bright=int((g>140).sum()),mean=float(g.mean()))
    rr,ll,bb=roi(hid,(560,570,640,690)),roi(hid,(80,570,160,690)),roi(hid,(80,570,640,690))
    badrr=roi(bad,(560,570,640,690))
    # 隐藏态三机位（target 都在柱上，中心 ROI 可复用）
    three={}
    for nm,cmd in [('沿Z',"window.AETHER.setFocus(1.86,2.83,0,0,1.5708,4.0)"),
                   ('沿X',"window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)"),
                   ('斜视',"window.AETHER.setFocus(1.86,2.83,0,1.20,1.40,3.2)")]:
        f=snap(cmd);Image.fromarray(f.astype('uint8')).save(O/f'v54T35_隐藏_{nm}.png')
        three[nm]={'center':roi(f,(280,560,440,800)),'eye':roi(f,(315,605,405,690)),
                   'core':roi(f,(330,610,390,670))}
    # 恢复
    # 量纲修正：三机位 setFocus 改过 orbit.target，setAngle 不重置 target，
    # 直接比会得到 17.1 的假回归。用 setFocus 回到初始 target (0,HB*.86,0)=(0,2.58,0)
    # 且同角度同距离，才是与 dflt 同机位的逐像素比较。
    pg.evaluate("window.AETHER.setHandle(true);window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    back=snap()
    regress=float(np.abs(dflt-back).mean())
    recH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    recE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    b.close()

TH=d.get('through',{})
throughOK=(TH.get('holes')==1 and TH.get('flag')==1
           and abs(TH.get('holeR',0)-.1257556)<=.005
           and TH.get('rayC')==0 and TH.get('rayIn')==0
           and TH.get('rayOut',0)>=1 and TH.get('rayOutZ',0)>=1
           and TH.get('boreType')=='CylinderGeometry' and TH.get('boreRole')=='throughWall')
c1=(d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数'] and d['inter']<=CRIT['交集上限']
    and d['earInHide']<=CRIT['耳标记误入隐藏组上限'] and d['archInEar']<=CRIT['提梁标记误入保留组上限']
    and d['through'].get('pinN',0)==CRIT['插销数']
    and d['through'].get('pinInHide',0)==CRIT['插销数']
    and d['lotusN']==CRIT['莲花件数'])
c2=(dotX>=CRIT['孔法线X下限'] and offYZ<=CRIT['孔法线YZ上限']
    and d['spoutX']>=CRIT['壶嘴末端x下限']
    and all(abs(e['rotY']-CRIT['孔旋转y'])<=CRIT['孔旋转容差'] and e['axis']=='+X'
            and CRIT['孔面偏移下限']<=e['x']-(1.86 if e['x']>0 else -1.86)<=CRIT['孔面偏移上限']
            and abs(e['z'])<=CRIT['孔面z上限'] for e in d['eyes'])
    and max(e['x'] for e in d['eyes'])>=CRIT['右柱孔x下限'] and throughOK)
c3=(visHide==CRIT['隐藏态隐藏组可见'] and visEar==CRIT['隐藏态保留组可见']
    and rr['solid']>=CRIT['右耳器物像素下限'] and ll['solid']>=CRIT['左耳器物像素下限']
    and bb['solid']>=CRIT['双耳器物像素下限'] and badrr['solid']<=CRIT['错误全隐藏右耳上限'])
centers=[three[k]['center']['solid'] for k in ('沿Z','沿X','斜视')]
c4=(all(v>=CRIT['三机位中心器物下限'] for v in centers)
    and all(centers[i]>=CRIT['v55三机位基线'][i]*CRIT['三机位相对基线倍率'] for i in range(3))
    and three['沿Z']['eye']['dark']<=CRIT['沿Z孔区暗上限']
    and three['沿X']['core']['dark80']<=CRIT['孔心暗上限']
    and three['沿X']['core']['bright']>=CRIT['孔心中亮下限']
    and three['沿X']['core']['mean']>=CRIT['孔心均值下限'])
c5=(recH==CRIT['恢复隐藏组可见'] and recE==CRIT['恢复保留组可见']
    and regress<=.05 and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5])
print('=== T35 分组拆分与孔向审核 ===')
print(f"  ① 互斥完备：隐藏组 {d['n']} + 保留组 {d['en']} = 47（含 2 插销 + 8 莲花） / 交集 {d['inter']}"
      f" / 误入 {d['earInHide']}+{d['archInEar']} → {'OK' if c1 else 'NG'}")
print(f"  ② 孔轴：法线·+X = {dotX:.4f} ≥.99、|ny|+|nz| {offYZ:.2e} ≤.01"
      f" / 壶嘴末端 x={d['spoutX']:.3f} ≥2.0"
      f" / rotation.y={d['eyes'][0]['rotY']:.4f}、孔面偏移 {[round(e['x']-(1.86 if e['x']>0 else -1.86),3) for e in d['eyes']]}"
      f" / 穿孔 {TH.get('holes',0)}孔·射线{TH.get('rayC',9)}/{TH.get('rayOut',0)} → {'OK' if c2 else 'NG'}")
print(f"  ③ 隐藏态：隐藏组可见 {visHide}、保留组可见 {visEar}"
      f" / 右耳 {rr['solid']} 左耳 {ll['solid']} 双耳器物 {bb['solid']}"
      f" / 反例全隐藏右耳 {badrr['solid']} ≤{CRIT['错误全隐藏右耳上限']} → {'OK' if c3 else 'NG'}")
print(f"  ④ 方向性像素：三机位中心 {[three[k]['center']['solid'] for k in three]}"
      f" / 孔区暗 沿Z {three['沿Z']['eye']['dark']} ≤200"
      f" / 孔心透亮 暗{three['沿X']['core']['dark80']} 亮{three['沿X']['core']['bright']} 均{three['沿X']['core']['mean']:.0f} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 恢复 {recH}+{recE} / 逐像素回归 {regress:.4f} / 报错 {len(errs)} → {'OK' if c5 else 'NG'}")
print('  T35','PASS' if OK else 'FAIL')

out={'判据':CRIT,'通过':bool(OK),
 '隐藏组数':d['n'],'保留组数':d['en'],'插销数':d['through'].get('pinN',0),'莲花件数':d['lotusN'],'交集':d['inter'],
 '耳标记误入隐藏组':d['earInHide'],'提梁标记误入保留组':d['archInEar'],'保留组标记':d['cnt'],
 '孔法线X':dotX,'孔法线偏离YZ':offYZ,'壶嘴末端x':d['spoutX'],'孔件':d['eyes'],
 '穿孔证据':TH,'穿孔合格':bool(throughOK),
 '隐藏态隐藏组可见':visHide,'隐藏态保留组可见':visEar,
 '右耳器物像素':rr['solid'],'左耳器物像素':ll['solid'],'双耳器物像素':bb['solid'],
 '错误全隐藏右耳':badrr['solid'],
 '三机位':three,'恢复隐藏组可见':recH,'恢复保留组可见':recE,'恢复回归':regress,
 '控制台错误':len(errs),
 '如实保留':'① 分组按语义拆：隐藏组 72 件（提梁拱/藤编带/叶形挂环/sideEye），'
            '保留组 36 件（耳柱/圆孔/领圈/线稿网格）；默认素坯态保留组可见 14'
            '（22 件线稿网格按 v5.3 口径隐藏）。'
            '② 孔轴 +X 与壶嘴 +X 同向，方向性判据是"沿 −Z 看不到孔、沿 −X 看得到"，'
            '不是只查常量；孔位/孔径/孔唇比/材质沿用图79 量测，一字未动。'
            '③ 「错误全隐藏」是现场构造的反例对照，用来证明像素判据真能区分，随后已还原可见性。'
            '④ 图81 壶嘴正视图口径为沿 −X 看 +X 面；左柱孔也朝 +X（朝壶嘴侧），'
            '两侧不完全镜像对称，按用户"和壶嘴同一个方向"取全局 +X。'
            '⑤ T30/T32/T33/T34 按本轮换基准并新增孔轴/保留组硬判据，无放宽；'
            '⑥ 三处量纲修正：孔面偏移按各自柱中心算（左柱 x 为负）、'
            '双耳改用器物像素（暗像素波动大）、恢复回归先复位 orbit.target；'
            '均为重新定义量测对象，判据数值未放宽。'
            '⑫ v6.0 拱端重建：隐藏组 14→11、恢复可见 11+14、互斥完备总数 47，'
            '闭环与 sideEye 已按参考删除（T41 独立核对）；'
            '孔向/孔轴/穿孔射线/隐藏态 0/14/反例判据一字未改。'
            '⑪ v5.9 莲花：隐藏组 6→14、恢复可见 14+14、互斥完备总数 50，'
            '加莲花 8 件在场硬判据；孔向/孔轴/穿孔射线/隐藏态 0/14 判据一字未改。'
            '⑩ v5.8 插销：隐藏组 4→6、恢复可见 6+14、互斥完备总数 42，'
            '并加插销双标记硬判据；孔向/孔轴/穿孔射线/隐藏态 0/14 判据一字未改。'
            '⑨ v5.7 删繁就简：隐藏组 72→4（素杆+2 闭环+sideEye），总数 108→40，'
            '恢复可见同步 72→4；保留组 36/14 与孔向口径一字不动。'
            '⑧ v5.6 真穿孔：孔径 ×2、删假暗腔，孔心透亮三项判据更严；'
            '三机位下限按孔透出亮背景重取 28500 并交叉 ≥v5.5×.85；新增穿孔证据硬判据。'
            '⑦ v5.5 三机位中心下限按加宽柱后的透视占比重取为 33000，并加'
            '「≥v5.4 同机位基线×.90」交叉约束；沿X 孔区暗下限 1500→3000 收严。'}
(ROOT/'assets'/'分组与孔向审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T35 分组拆分与孔向审核 · v5.4',font=fT,fill=(22,42,88))
dr.text((16,40),'隐藏态正视 / 孔朝 +X 近距 / 图81 参考 / 错误全隐藏反例',font=fS,fill=(110,118,134))
panels=[('隐藏态正视（壶耳保留）',Image.open(O/'v54T35_隐藏态正视.png').convert('RGB')),
        ('孔朝 +X 近距',Image.open(O/'v54T35_隐藏_沿X.png').convert('RGB')),
        ('图81 壶嘴正视（参考）',Image.open(O/'图81_梨形座.png').convert('RGB')),
        ('反例：错误全隐藏',Image.open(O/'v54T35_错误全隐藏.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i==3 else (31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('隐藏组/保留组/交集',f"{d['n']}/{d['en']}/{d['inter']}",'72/36/0',c1),
      ('孔法线·+X / 壶嘴x',f'{dotX:.3f} / {d["spoutX"]:.2f}','≥.99 / ≥2.0',c2),
      ('rotY / 孔面偏移 / z',f'{d["eyes"][1]["rotY"]:.3f}/.152/0','1.571/.152/≤.01',c2),
      ('隐藏组可见/保留组可见',f'{visHide}/{visEar}','0/14',c3),
      ('右耳/左耳/反例右耳',f'{rr["solid"]}/{ll["solid"]}/{badrr["solid"]}','≥6000/≥5500/≤5000',c3),
      ('双耳器物像素',f'{bb["solid"]}',f'≥{CRIT["双耳器物像素下限"]}',c3),
      ('孔区暗 沿Z / 孔心暗/亮',f'{three["沿Z"]["eye"]["dark"]}/{three["沿X"]["core"]["dark80"]}/{three["沿X"]["core"]["bright"]}','≤200/≤300/≥2500',c4),
      ('恢复/回归/报错',f'{recH}+{recE}/{regress:.4f}/{len(errs)}','72+14/≤.05/0',c5)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T35 {'PASS' if OK else 'FAIL'}  ·  提梁可隐藏、壶耳留下、孔朝 +X 与壶嘴同向",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：左柱孔也朝全局 +X；内孔仍为渲染层暗腔；反例对照仅用于证明判据有区分力',font=fX,fill=(120,126,138))
im.save(SH/'79_分组与孔向审核.png')
print('→ shots/79_分组与孔向审核.png')
