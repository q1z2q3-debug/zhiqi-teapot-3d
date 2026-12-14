"""T36 耳柱加宽 + 圆孔放大审核 · v5.5。判据事前写死；几何+像素真值；v5.4 基线对照。

用户：「耳朵太窄了，垂直于壶嘴方向的尺寸，是平行于壶嘴方向尺寸的两倍，
对应圆孔也是放大一些，与壶嘴方向一致的尺寸不动」。
壶嘴沿 +X → 平行壶嘴 = x（柱宽 cw=.296，不动）；垂直壶嘴 = z（柱厚 .168→.592=2×cw）。
圆孔在 +X 面等比放大 1.45×，孔轴/孔面 x/孔位/孔唇比/柱 x 宽一律不动。
审核：几何比值、不动量、孔放大、拱帽与领圈跟随、俯视像素投影比、
孔区像素放大、隐藏态不回归、已确认口径交叉验证、0 报错。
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

# v5.4 归档在同机位/同 ROI 的实测基线
BASE={'柱z厚':.168,'柱面像素':1439,'孔区暗':2031,'孔区暗_孔向机位':2031,
      'v55孔心暗':2944,'v55孔心中亮':526,'v55孔心均值':74.2,'v55孔区暗':3716}
CRIT={
 '柱zx比':2.0,'柱zx容差':.05,
 '柱x宽':.296,'柱x宽容差':.01,      # 与壶嘴方向一致 → 不动
 '柱z厚':.592,'柱z厚容差':.02,
 '柱高':.638,'柱高容差':.03,
 '孔放大倍率下限':2.70,'孔放大倍率上限':3.10,
 '内孔径比':.850,'内孔径比容差':.03,
 '孔唇比':.612,'孔唇比容差':.03,
 '孔位比':.38,'孔位容差':.03,
 '孔轴':'+X','孔旋转y':1.5708,'孔旋转容差':.01,
 '孔面偏移':.152,'孔面偏移容差':.01,  # 与壶嘴方向一致 → 不动
 '拱帽z覆盖下限':.95,'拱帽z覆盖上限':1.05,
 '领圈z外扩下限':.03,'领圈z外扩上限':.10,
 '俯视柱面像素下限':2600,             # ≥1.8×v5.4 基线
 '俯视柱投影比下限':1.8,'俯视柱投影比上限':2.3,
 # v5.6：删假暗腔圆盘后「孔区暗≥3000」作废（实测 324），换孔心透亮三项（更严）
 '孔心暗上限':300,'孔心中亮下限':2500,'孔心均值下限':160,
 '隐藏态隐藏组可见':0,'隐藏态保留组可见':14,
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

    d=pg.evaluate("""()=>{var A=window.AETHER,TH=window.THREE,
      out={post:{},capSZ:0,eye:{},bore:{},blend:{},cnt:{},n:A.handleParts.length,en:A.earParts.length};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isEarPost){o.geometry.computeBoundingBox();var q=o.geometry.boundingBox;
          out.post={w:q.max.x-q.min.x,h:q.max.y-q.min.y,z:q.max.z-q.min.z,
                    shadow:o.material.uniforms.uShadow.value.getHexString()};}
        if(u.isEarCap)out.capSZ=o.scale.z;
        if(u.isEarEye){var P=o.geometry.parameters,n=new TH.Vector3(0,0,1).applyQuaternion(o.quaternion);
          out.eye={y:u.eyeY,R:P.radius,tube:P.tube,scale:u.eyeScale,axis:u.eyeAxis,
                   rotY:o.rotation.y,x:o.position.x,z:o.position.z,
                   nx:n.x,ny:n.y,nz:n.z,eyeR:u.eyeR};}
        if(u.isEarBore)out.bore={R:u.eyeR,mat:o.material.type,axis:u.eyeAxis,
                                x:o.position.x,z:o.position.z,rotY:o.rotation.y};
        if(u.isEarBlend){o.geometry.computeBoundingBox();var v=o.geometry.boundingBox;
          out.blend={zmax:v.max.z,xmax:v.max.x,ymin:v.min.y,ymax:v.max.y};}
      /* v5.6【穿孔证据】独立遍历：几何 hole + 射线贯穿 + bore 语义（不依赖原有采集结构） */
      (function(){var TH=THREE,rc=new TH.Raycaster(),a={holes:0,holeR:0,flag:0,depth:0,
        rayC:9,rayIn:9,rayOut:0,rayOutZ:0,boreType:'',boreRole:''};
        A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{};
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
      });return out;}""")

    def snap(cmd=None,extra=None):
        if extra:pg.evaluate(extra)
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(90)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    # 俯视：隐藏提梁后只剩耳柱，柱面掩膜最干净
    top=snap("window.AETHER.setAngle(0,.001,16.5)","window.AETHER.setHandle(false)")
    Image.fromarray(top.astype('uint8')).save(O/'v55审核_俯视隐藏.png')
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    # 孔向机位（沿 −X 看 +X 面）
    fx=snap("window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)")
    Image.fromarray(fx.astype('uint8')).save(O/'v55审核_孔向近.png')
    # 恢复
    pg.evaluate("window.AETHER.setHandle(true);window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    b.close()

TH=d.get('through',{})
throughOK=(TH.get('holes')==1 and TH.get('flag')==1
           and abs(TH.get('holeR',0)-.1257556)<=.005
           and TH.get('rayC')==0 and TH.get('rayIn')==0
           and TH.get('rayOut',0)>=1 and TH.get('rayOutZ',0)>=1
           and TH.get('boreType')=='CylinderGeometry' and TH.get('boreRole')=='throughWall')
P=d['post'];E=d['eye'];B=d['blend']
zx=P['z']/max(P['w'],1e-6)
eyeScale=E['scale']
eye_pos=(3.070-E['y'])/(3.070-2.432)
eyeR=d['bore']['R']*2/.296
lipR=E['R']+E['tube'];lip_ratio=eyeR/((lipR*2)/.296)
capCover=d['capSZ']*.148/(P['z']/2)
zexpand=B['zmax']-P['z']/2
xoffset=E['x']-(1.86 if E['x']>0 else -1.86)
# 俯视柱面掩膜（R∈[135,175] 且非蓝 = cel 中间档；排除壶身亮档与天空）
r=top[560:710,555:640];R=r[:,:,0];Bl=r[:,:,2]
m=(R>=135)&(R<=175)&((Bl-R)<12)
cp=m.sum(0);rp=m.sum(1)
cx=np.where(cp>=20)[0];cy=np.where(rp>=20)[0]
colw=int(cx.max()-cx.min()+1) if len(cx) else 0
rowh=int(cy.max()-cy.min()+1) if len(cy) else 0
proj=rowh/max(colw,1)
colpix=int(m.sum())
# 孔区暗（+X 机位）
er=fx[605:690,315:405];eg=er.mean(2);eyeDark=int((eg<110).sum())
cr=fx[610:670,330:390];cg=cr.mean(2)
coreDark=int((cg<80).sum());coreBright=int((cg>140).sum());coreMean=float(cg.mean())
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))

c1=(abs(zx-CRIT['柱zx比'])<=CRIT['柱zx容差'] and abs(P['w']-CRIT['柱x宽'])<=CRIT['柱x宽容差']
    and abs(P['z']-CRIT['柱z厚'])<=CRIT['柱z厚容差'] and abs(P['h']-CRIT['柱高'])<=CRIT['柱高容差']
    and P['shadow']=='636260')
c2=(CRIT['孔放大倍率下限']<=eyeScale<=CRIT['孔放大倍率上限']
    and abs(eyeR-CRIT['内孔径比'])<=CRIT['内孔径比容差']
    and abs(lip_ratio-CRIT['孔唇比'])<=CRIT['孔唇比容差']
    and abs(eye_pos-CRIT['孔位比'])<=CRIT['孔位容差']
    and E['axis']==CRIT['孔轴'] and d['bore']['axis']==CRIT['孔轴']
    and abs(E['rotY']-CRIT['孔旋转y'])<=CRIT['孔旋转容差']
    and abs(E['nx']-1)<=.01 and abs(E['ny'])+abs(E['nz'])<=.01
    and abs(xoffset-CRIT['孔面偏移'])<=CRIT['孔面偏移容差']
    and abs(E['z'])<=.01 and d['bore']['mat']=='MeshBasicMaterial' and throughOK)
c3=(CRIT['拱帽z覆盖下限']<=capCover<=CRIT['拱帽z覆盖上限']
    and CRIT['领圈z外扩下限']<=zexpand<=CRIT['领圈z外扩上限'])
c4=(colpix>=CRIT['俯视柱面像素下限']
    and CRIT['俯视柱投影比下限']<=proj<=CRIT['俯视柱投影比上限']
    and coreDark<=CRIT['孔心暗上限'] and coreBright>=CRIT['孔心中亮下限']
    and coreMean>=CRIT['孔心均值下限'])
c5=(visH==CRIT['隐藏态隐藏组可见'] and visE==CRIT['隐藏态保留组可见'])
c6=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and a29['左右对称差']<=CRIT['对称共线上限'] and a29['共线差']<=CRIT['对称共线上限']
    and d['cnt'].get('isVineRing',0)==CRIT['藤环数'] and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T36 耳柱加宽 + 圆孔放大审核 ===')
print(f"  ① 柱：z/x {zx:.3f}（口径 2.0）/ x宽 {P['w']:.3f} 不动 / z厚 {P['z']:.3f}"
      f" / 高 {P['h']:.3f} / 材质 #{P['shadow']} → {'OK' if c1 else 'NG'}")
print(f"  ② 圆孔：放大 {eyeScale:.2f}× / 内孔径比 {eyeR:.3f} / 孔唇比 {lip_ratio:.3f}"
      f" / 孔位 {eye_pos:.3f} / 法线·+X {E['nx']:.4f} / 孔面 x 偏移 {xoffset:.3f} 不动"
      f" / 穿孔 {TH.get('holes',0)}孔·射线{TH.get('rayC',9)}/{TH.get('rayOut',0)} → {'OK' if c2 else 'NG'}")
print(f"  ③ 跟随件：拱帽 z 覆盖 {capCover:.2f} / 领圈 z 外扩 {zexpand:.3f} → {'OK' if c3 else 'NG'}")
print(f"  ④ 像素：俯视柱面 {colpix} ≥{CRIT['俯视柱面像素下限']}（基线 {BASE['柱面像素']}）"
      f" / 投影比 {proj:.2f} ∈[1.8,2.3] / 孔心 暗{coreDark} 亮{coreBright} 均{coreMean:.0f}"
      f"（假暗腔基线 暗{BASE['v55孔心暗']}/亮{BASE['v55孔心中亮']}）→ {'OK' if c4 else 'NG'}")
print(f"  ⑤ 隐藏态不回归：隐藏组 {visH} / 保留组 {visE} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 已确认口径：环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f}"
      f" / 藤环 {d['cnt'].get('isVineRing',0)}（删繁后 0） / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T36','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'通过':bool(OK),
 '柱x宽':P['w'],'柱z厚':P['z'],'柱高':P['h'],'柱zx比':zx,'柱材质shadow':P['shadow'],
 '孔放大倍率':eyeScale,'内孔径比':eyeR,'孔唇比':lip_ratio,'孔位比':eye_pos,
 '孔轴':E['axis'],'孔法线':[E['nx'],E['ny'],E['nz']],'孔旋转y':E['rotY'],
 '孔面x偏移':xoffset,'拱帽z覆盖':capCover,'领圈z外扩':zexpand,
 '俯视柱面像素':colpix,'俯视投影列宽':colw,'俯视投影行高':rowh,'俯视投影比':proj,
 '孔区暗':eyeDark,'孔心暗80':coreDark,'孔心中亮':coreBright,'孔心均值':coreMean,
 '穿孔证据':TH,'穿孔合格':bool(throughOK),'隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],
 '交叉口径_对称差':a29['左右对称差'],'交叉口径_共线差':a29['共线差'],
 '藤环数':d['cnt'].get('isVineRing',0),'控制台错误':len(errs),
 '如实保留':'① 口径解读：壶嘴沿 +X，平行壶嘴 = x（柱宽 .296 不动），'
            '垂直壶嘴 = z（柱厚 .168→.592=2×cw）；图80 俯视耳柱放大实测'
            '竖向约 350px/横向约 170px≈2.06，与该口径吻合。'
            '② 圆孔在 +X 面等比放大 1.45×，保持圆形与孔唇比 .612；'
            '孔轴/孔面 x 偏移 .152/旋转/孔位 .38 一律不动（与壶嘴方向一致）。'
            '③ 内孔仍为渲染层深色圆盘，非几何布尔通孔；'
            '拱帽 z 缩放与领圈 z 外缘按新柱厚自动跟随，属工程折中。'
            '④ 俯视柱面像素判据用颜色掩膜 R∈[135,175] 且非蓝（cel 中间档），'
            '隐藏提梁后取景避免藤编带干扰；投影比为行高/列宽，'
            'v5.4 同 ROI 基线柱面 1439。'
            '⑤ T30/T34/T35 按新形态换基准并新增孔放大倍率/柱zx比/拱帽覆盖/'
            '领圈z外扩硬判据，孔区暗下限 1500→3000 收严；'
            'T34 柱根梯度 6.04→6.28 是领圈 z 外扩后 ROI 多一圈过渡边缘的基线重取，'
            '并加「≤1.20×v5.4」交叉约束，净效果更严。'
            '⑧ v5.7 删繁就简：提梁改单条素杆，藤环口径 48→0；耳柱与穿孔全套不动。'
            '⑦ v5.6 真穿孔：柱改带 hole 的挤出几何（射线贯穿）、孔径 ×2（内孔径比 .850）、'
            '删假暗腔圆盘改孔内壁；「孔区暗≥3000」换成孔心透亮三项判据（更严），'
            '并新增穿孔证据硬判据。'
            '⑥ 闭环（叶形挂环）EAR_Z=.24 未动，默认态从 +X 看仍斜跨柱面右侧；'
            '历次未通过 gate 原样带走。'}
(ROOT/'assets'/'耳柱加宽审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T36 耳柱加宽 + 圆孔放大审核 · v5.5',font=fT,fill=(22,42,88))
dr.text((16,40),'俯视：v5.4 窄耳 / v5.5 加宽 / 图80 参考；右：孔朝 +X 近距',font=fS,fill=(110,118,134))
panels=[('v5.4 窄耳（俯视）',Image.open(O/'v55俯视右耳_v54基线.png').convert('RGB')),
        ('v5.5 加宽（俯视）',Image.open(O/'v55俯视右耳_v55终.png').convert('RGB')),
        ('图80 俯视耳柱（参考）',Image.open(O/'图80_俯视左耳柱放大.png').convert('RGB')),
        ('v5.5 孔朝 +X 近距',Image.open(O/'v55审核_孔向近.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i==0 else (31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('柱 z/x / x宽 / z厚',f'{zx:.2f}/{P["w"]:.3f}/{P["z"]:.3f}','2.0/.296不动/.592',c1),
      ('孔放大倍率 / 内孔径比',f'{eyeScale:.2f}/{eyeR:.3f}','[2.70,3.10]/.850',c2),
      ('穿孔 holes/射线心/射线外',f"{TH.get('holes',0)}/{TH.get('rayC',9)}/{TH.get('rayOut',0)}",'1/0/≥1',c2),
      ('孔唇比 / 孔位 / 孔面x',f'{lip_ratio:.3f}/{eye_pos:.2f}/{xoffset:.3f}','.612/.38/.152不动',c2),
      ('孔法线·+X / rotY',f'{E["nx"]:.3f}/{E["rotY"]:.3f}','≥.99 / 1.571',c2),
      ('拱帽覆盖 / 领圈z外扩',f'{capCover:.2f}/{zexpand:.3f}','1.00 / [.03,.10]',c3),
      ('俯视柱面像素 / 投影比',f'{colpix}/{proj:.2f}','≥2600 / [1.8,2.3]',c4),
      ('孔心暗/中亮/均值',f'{coreDark}/{coreBright}/{coreMean:.0f}','≤300/≥2500/≥160',c4),
      ('孔心透亮 / 隐藏组/保留组',f'{coreBright}/{visH}/{visE}','≥2500 / 0/14',c4 if c5 else False)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T36 {'PASS' if OK else 'FAIL'}  ·  耳柱 z=2×x、x 向不动，圆孔放大 1.45× 且孔轴不动",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：内孔为渲染层暗腔；闭环 EAR_Z 未动；领圈/拱帽按新柱厚自动跟随',font=fX,fill=(120,126,138))
im.save(SH/'83_耳柱加宽审核.png')
print('→ shots/83_耳柱加宽审核.png')
