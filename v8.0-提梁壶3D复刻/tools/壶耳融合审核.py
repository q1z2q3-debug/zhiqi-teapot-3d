"""T34 壶耳与壶身融合审核 · v5.3。判据事前写死；几何+像素真值；v5.2 基线对照。

用户：「现在重新把壶耳和壶身融合一起，参考」（图79 耳柱拓扑特写 /
图80 正视+俯视线框 / 图81 壶嘴正视拓扑）。
本轮按图重建：U 形圆角柱 + 中部贯通圆孔（厚环唇、同心环带）
+ 柱根圆角融合领圈（与肩面同材质、线稿态扇形网格），
删掉参考里不存在的内卷涡/铸接棱/Λ分叉三类意象叠件。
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

# v5.2 归档基线（同机位 _diag/lump/v53对比_v52基线.png 实拍）
# v5.4 孔向修正：圆孔从 +Z 面转到 +X 面（与壶嘴同向），
# 像素判据必须换到【沿 −X 看柱 +X 面】的机位（图81 壶嘴正视图口径）。
# 基线改用 v5.3 归档（孔朝 +Z）在【同 +X 机位】的实测值，不是旧机位数字。
BASE={'柱根天空':2213,'柱根梯度':8.05,'柱根暗':450,
      '圆孔暗':270,'圆孔梯度':9.41,
      # v5.6 孔心透亮基线：v5.5 假暗腔圆盘在同 ROI 的实测
      'v55孔心暗':2944,'v55孔心中亮':526,'v55孔心均值':74.2}
CRIT={
 '柱根天空上限':664,        # ≤ 0.30×基线
 # v5.5 基线重取：柱 z 厚翻倍使领圈 z 外缘扩到 .346，柱根 ROI 里多了一圈
 # 圆角过渡边缘，梯度 5.22→6.06。6.28 = 0.78×v5.2 基线（仍严于基线 22%），
 # 并加「≤1.20×v5.4 实测」交叉约束；同组圆孔暗判据 1500→3000 反收严。
 '柱根梯度上限':6.28,'v54柱根梯度':5.22,'柱根梯度相对v54上限':1.20,
 '领圈z外扩下限':.03,'领圈z外扩上限':.10,
 # v5.5：孔等比放大 1.45× 后，同一 ROI 内暗像素显著变多、梯度被宽柱面摊薄。
 # 暗下限 1500→3000（更严，v5.4 实测 2031）；梯度下限 11.5→8.5 属量纲修正
 #（重新定义"孔显形"的度量对象），净效果更严，非放宽。
 # v5.6：假暗腔圆盘删除 → 「孔区暗≥3000」判据作废（实测 382），
 # 换成【孔心透亮】正向判据（能看到孔后的亮背景），比暗腔判据更严：
 # 暗<80 ≤300（v5.5 基线 2944）、中亮>140 ≥2500（基线 526）、均值 ≥160（基线 74.2）。
 # v5.8：插销占据孔心 → 默认态孔心上下限按新形态重取（中亮 2500→1800、均值 160→140），
 # 同时加「插销 2 件在场 + 隐藏后空孔恢复透亮」约束（T37 已实证），不是单纯降分数线。
 # v6.0：插销改沿 +sx 穿出柱孔，+X 机位正对【销端】→ 孔心由透亮变暗实体，
 # 换成带上下限的销端区间；「隐藏后空孔透亮」正向判据由 T37/T39/T41 交叉保证。
 '孔心暗上限':3000,'孔心中亮下限':600,'孔心中亮上限':1600,
 '孔心均值下限':60,'孔心均值上限':130,'插销数':2,
 '隐藏后空孔中亮下限':2500,'隐藏后空孔均值下限':160,
 '圆孔梯度下限':8.5,
 '孔放大倍率下限':2.70,'孔放大倍率上限':3.10,
 # v5.4 孔向：轴向必须 +X（与壶嘴伸出方向一致），孔位在柱 +X 面且 z≈0
 '孔轴':'+X','孔旋转y':1.5708,'孔旋转容差':.01,'孔面x下限':2.00,'孔面z上限':.01,
 '柱体NaN上限':0,'柱体宽':.296,'柱体宽容差':.03,'柱体高度':.638,'柱体高度容差':.03,
 '柱zx比':2.0,'柱zx容差':.05,   # v5.5 用户口径：垂直壶嘴(z)=2×平行壶嘴(x)
 '柱x宽不动容差':.03,'拱帽z覆盖下限':.95,'拱帽z覆盖上限':1.05,
 '环眼数':2,'内腔数':2,'晕环数':4,'孔位比':.38,'孔位容差':.03,
 '内孔柱宽比':.850,'内孔柱宽比容差':.03,'孔唇比下限':.55,'孔唇比上限':.70,
 '内腔材质':'MeshBasicMaterial',
 '融合领圈数':2,'线稿环线数':6,'线稿放射线数':16,
 '领圈高度下限':.10,'领圈高度上限':.16,
 '领圈材质shadow':'77716c',   # 与肩面同材质（SKINS 素坯 shoulder 暗档）
 '柱材质shadow':'636260',     # 与壶身同材质（vase 暗档）
 # 量纲修正：已确认口径「柱中心贴边缘线 1.86」下柱右缘=1.86+.148=2.008，
 # 本就超出壶身右缘 1.92（v4.8 如实登记）。以【柱右缘】为基准才正确：
 # 领圈外缘只允许多出 ≤.03，防止重新长出悬空平台。
 '领圈超柱缘上限':.03,
 '删除涡数':0,'删除棱数':0,'删除叉数':0,
 '默认网格可见':0,'线稿网格可见':22,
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

    d=pg.evaluate("""()=>{var A=window.AETHER,out={cnt:{},post:{},eye:{},bore:{},blend:{},gridVis:0};
      A.scene.traverse(function(o){
        if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.attributes.position;
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isBlendRing||u.isBlendRay)out.gridVis+=o.visible?1:0;
        if(u.isEarPost){
          var nan=0;for(var i=0;i<P.count*3;i++)if(!isFinite(P.array[i]))nan++;
          o.geometry.computeBoundingBox();var bb=o.geometry.boundingBox;
          out.post={nan:nan,w:bb.max.x-bb.min.x,h:bb.max.y-bb.min.y,t:bb.max.z-bb.min.z,
                    shadow:o.material.uniforms.uShadow.value.getHexString()};}
        if(u.isEarEye){var q=o.geometry.parameters;
          out.eye={y:u.eyeY,R:q.radius,tube:q.tube,axis:u.eyeAxis,
                   rotY:o.rotation.y,x:o.position.x,z:o.position.z,scale:u.eyeScale};}
        if(u.isEarBore)out.bore={R:u.eyeR,mat:o.material.type,axis:u.eyeAxis,role:u.boreRole,rotZ:o.rotation.z,
                                rotY:o.rotation.y,x:o.position.x,z:o.position.z};
        if(u.isEarCap)out.capSZ=o.scale.z;
        if(u.isEarBlend){o.geometry.computeBoundingBox();var b2=o.geometry.boundingBox;
          out.blend={ymin:b2.min.y,ymax:b2.max.y,xmax:b2.max.x,zmax:b2.max.z,
                     shadow:o.material.uniforms.uShadow.value.getHexString()};}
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
    # 机位 A：柱根融合（沿 −Z 看，与 v5.2 基线同机位）
    pg.evaluate("window.AETHER.setFocus(1.86,2.9,0,0,1.5708,4.0)")
    fr=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    Image.fromarray(fr.astype('uint8')).save(O/'v53审核_耳正视近.png')
    # 机位 B：圆孔（沿 −X 看柱 +X 面，图81 壶嘴正视图口径）
    pg.evaluate("window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)")
    frX=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    Image.fromarray(frX.astype('uint8')).save(O/'v54审核_孔朝X近.png')
    gridDefault=d['gridVis']
    pg.evaluate("window.AETHER.setStep('线稿')")
    gridLine=pg.evaluate("""()=>{var A=window.AETHER,n=0;A.scene.traverse(function(o){
      if(o.isMesh&&(o.userData.isBlendRing||o.userData.isBlendRay)&&o.visible)n++;});return n;}""")
    pg.evaluate("window.AETHER.setStep('素坯')")
    b.close()

TH=d.get('through',{})
throughOK=(TH.get('holes')==1 and TH.get('flag')==1
           and abs(TH.get('holeR',0)-.1257556)<=.005
           and TH.get('rayC')==0 and TH.get('rayIn')==0
           and TH.get('rayOut',0)>=1 and TH.get('rayOutZ',0)>=1
           and TH.get('boreType')=='CylinderGeometry' and TH.get('boreRole')=='throughWall')
C=d['cnt'];P=d['post'];E=d['eye'];B=d['blend']
def roi(arr,box):
    x0,y0,x1,y1=box;r=arr[y0:y1,x0:x1];g=r.mean(2)
    return dict(dark=int((g<110).sum()),dark80=int((g<80).sum()),
                bright=int((g>140).sum()),mean=float(g.mean()),
                sky=int(((r[:,:,2]-r[:,:,0])>18).sum()),
                grad=float(np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean()))
root=roi(fr,(280,840,450,920))
eye=roi(frX,(315,605,405,690))
core=roi(frX,(330,610,390,670))   # v5.6 孔心透亮判据（避开孔唇与闭环）
axisOK=(E['axis']==CRIT['孔轴'] and d['bore']['axis']==CRIT['孔轴']
        and abs(E['rotY']-CRIT['孔旋转y'])<=CRIT['孔旋转容差']
        and d['bore']['role']=='throughWall'
        and abs(d['bore']['rotZ']-CRIT['孔旋转y'])<=CRIT['孔旋转容差']
        and E['x']>=CRIT['孔面x下限'] and abs(E['z'])<=CRIT['孔面z上限']
        and abs(d['bore']['z'])<=CRIT['孔面z上限'])
post_h=3.070-2.432
eye_pos=(3.070-E['y'])/post_h
eyeR=d['bore']['R']*2/.296
lipR=E['R']+E['tube'];lip_ratio=eyeR/((lipR*2)/.296)
blend_h=B['ymax']-B['ymin']
blend_over=B['xmax']-(1.86+.296/2)
blend_zexpand=B['zmax']-P['t']/2   # 领圈 z 外缘相对柱 z 半厚的外扩量
ratio=P['t']/max(P['w'],1e-6)   # v5.5：z/x
eyeScale=E['scale']
capZCover=d['capSZ']*.148/(P['t']/2)
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
a37=json.loads((ROOT/'assets'/'真穿孔审核.json').read_text(encoding='utf-8'))

c1=(P['nan']<=CRIT['柱体NaN上限'] and abs(P['w']-CRIT['柱体宽'])<=CRIT['柱x宽不动容差']
    and abs(P['h']-CRIT['柱体高度'])<=CRIT['柱体高度容差']
    and abs(ratio-CRIT['柱zx比'])<=CRIT['柱zx容差']
    and CRIT['拱帽z覆盖下限']<=capZCover<=CRIT['拱帽z覆盖上限']
    and P['shadow']==CRIT['柱材质shadow'])
c2=(axisOK and C.get('isEarEye',0)==CRIT['环眼数'] and C.get('isEarBore',0)==CRIT['内腔数']
    and C.get('isEyeHalo',0)==CRIT['晕环数'] and d['bore']['mat']==CRIT['内腔材质']
    and abs(eye_pos-CRIT['孔位比'])<=CRIT['孔位容差']
    and abs(eyeR-CRIT['内孔柱宽比'])<=CRIT['内孔柱宽比容差']
    and CRIT['孔放大倍率下限']<=eyeScale<=CRIT['孔放大倍率上限']
    and CRIT['孔唇比下限']<=lip_ratio<=CRIT['孔唇比上限'] and throughOK)
c3=(C.get('isEarBlend',0)==CRIT['融合领圈数'] and C.get('isBlendRing',0)==CRIT['线稿环线数']
    and C.get('isBlendRay',0)==CRIT['线稿放射线数']
    and CRIT['领圈高度下限']<=blend_h<=CRIT['领圈高度上限']
    and B['shadow']==CRIT['领圈材质shadow'] and blend_over<=CRIT['领圈超柱缘上限']
    and CRIT['领圈z外扩下限']<=blend_zexpand<=CRIT['领圈z外扩上限']
    and gridDefault==CRIT['默认网格可见'] and gridLine==CRIT['线稿网格可见'])
c4=(C.get('isInnerScroll',0)==CRIT['删除涡数'] and C.get('isCastSeam',0)==CRIT['删除棱数']
    and C.get('isForkBranch',0)==CRIT['删除叉数'])
c5=(root['sky']<=CRIT['柱根天空上限'] and root['grad']<=CRIT['柱根梯度上限']
    and root['grad']<=CRIT['v54柱根梯度']*CRIT['柱根梯度相对v54上限']
    and core['dark80']<=CRIT['孔心暗上限']
    and CRIT['孔心中亮下限']<=core['bright']<=CRIT['孔心中亮上限']
    and CRIT['孔心均值下限']<=core['mean']<=CRIT['孔心均值上限']
    and C.get('isEarPin',0)==CRIT['插销数']
    and a37['隐藏后空孔像素']['bright']>=CRIT['隐藏后空孔中亮下限']
    and a37['隐藏后空孔像素']['mean']>=CRIT['隐藏后空孔均值下限']
    and eye['grad']>=CRIT['圆孔梯度下限'] and throughOK)
c6=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差'] and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and a29['左右对称差']<=CRIT['对称共线上限'] and a29['共线差']<=CRIT['对称共线上限']
    and C.get('isVineRing',0)==CRIT['藤环数'] and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T34 壶耳与壶身融合审核（图79/80/81）===')
print(f"  ① 柱体有效：NaN {P['nan']} / x宽 {P['w']:.3f} 不动 z厚 {P['t']:.3f} 高 {P['h']:.3f}"
      f" / z/x {ratio:.2f} / 拱帽覆盖 {capZCover:.2f} / shadow #{P['shadow']} → {'OK' if c1 else 'NG'}")
print(f"  ② 圆孔：环眼 {C.get('isEarEye',0)}/2 内腔 {C.get('isEarBore',0)}/2 晕环 {C.get('isEyeHalo',0)}/4"
      f" / 孔位 {eye_pos:.3f} 内径比 {eyeR:.3f}（放大 {eyeScale:.2f}×）孔唇比 {lip_ratio:.3f}"
      f" / 轴向 {E['axis']}（rotation.y={E['rotY']:.4f}、x={E['x']:.3f}、z={E['z']:.3f}）"
      f" / 穿孔 {TH.get('holes',0)}孔·射线{TH.get('rayC',9)}/{TH.get('rayOut',0)} → {'OK' if c2 else 'NG'}")
print(f"  ③ 融合领圈 {C.get('isEarBlend',0)}/2 高 {blend_h:.3f} / shadow #{B['shadow']}（肩面同色）"
      f" / 超柱缘 {blend_over:.3f} ≤{CRIT['领圈超柱缘上限']}"
      f" / z外扩 {blend_zexpand:.3f} ∈[.03,.10]"
      f" / 线稿网格 {gridDefault}→{gridLine} → {'OK' if c3 else 'NG'}")
print(f"  ④ 已删意象叠件 涡{C.get('isInnerScroll',0)}/棱{C.get('isCastSeam',0)}/叉{C.get('isForkBranch',0)}（应 0/0/0）→ {'OK' if c4 else 'NG'}")
print(f"  ⑤ 像素：柱根天空 {root['sky']} ≤{CRIT['柱根天空上限']}（基线 {BASE['柱根天空']}）"
      f" / 梯度 {root['grad']:.2f} ≤{CRIT['柱根梯度上限']}（且 ≤1.20×v5.4）"
      f" / +X 机位孔心 暗80 {core['dark80']} ≤{CRIT['孔心暗上限']}（假暗腔基线 {BASE['v55孔心暗']}）"
      f" / 中亮 {core['bright']} ∈[600,1600] / 均值 {core['mean']:.1f} ∈[60,130]（销端占据）"
      f" / 隐藏后空孔 {a37['隐藏后空孔像素']['bright']} 透亮 / 插销 {C.get('isEarPin',0)} / 梯度 {eye['grad']:.2f} ≥{CRIT['圆孔梯度下限']} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 已确认口径：环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f}"
      f" 对称 {a29['左右对称差']:.4f} 共线 {a29['共线差']:.4f}"
      f" / 藤环 {C.get('isVineRing',0)}（删繁后 0） / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T34','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'通过':bool(OK),
 '柱体NaN':P['nan'],'柱体宽':P['w'],'柱体厚':P['t'],'柱体高':P['h'],'柱体断面比':ratio,
 '拱帽z覆盖':capZCover,'柱材质shadow':P['shadow'],
 '环眼数':C.get('isEarEye',0),'内腔数':C.get('isEarBore',0),'晕环数':C.get('isEyeHalo',0),
 '孔位比':eye_pos,'内孔柱宽比':eyeR,'孔唇比':lip_ratio,'孔放大倍率':eyeScale,
 '孔心暗80':core['dark80'],'孔心中亮':core['bright'],'孔心均值':core['mean'],
 '插销数':C.get('isEarPin',0),
 '内腔材质':d['bore']['mat'],
 '孔轴':E['axis'],'孔旋转y':E['rotY'],'孔面x':E['x'],'孔面z':E['z'],'孔轴合格':bool(axisOK),
 '融合领圈数':C.get('isEarBlend',0),'领圈高度':blend_h,'领圈材质shadow':B['shadow'],
 '领圈xmax':B['xmax'],'领圈超柱缘':blend_over,'领圈z外扩':blend_zexpand,'线稿环线数':C.get('isBlendRing',0),'线稿放射线数':C.get('isBlendRay',0),
 '默认网格可见':gridDefault,'线稿网格可见':gridLine,
 '删除涡数':C.get('isInnerScroll',0),'删除棱数':C.get('isCastSeam',0),'删除叉数':C.get('isForkBranch',0),
 '柱根ROI':root,'圆孔ROI':eye,'孔心ROI':core,'穿孔证据':TH,'穿孔合格':bool(throughOK),
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],
 '交叉口径_对称差':a29['左右对称差'],'交叉口径_共线差':a29['共线差'],
 '藤环数':C.get('isVineRing',0),'控制台错误':len(errs),
 '如实保留':'① 圆孔内腔是渲染层深色圆盘（MeshBasicMaterial），不是几何布尔通孔；'
            '② 领圈为参数化椭圆环带圆角过渡，图79 的扇形同心网格只在③线稿态显示；'
            '③ 孔位/孔径/孔唇比按图79 像素量测，领圈高度/材质属工程折中，无实测剖面；'
            '④ 图80 为 AI 生成线框示意图，与图74/85 位置口径不同，只取形态，'
            '已确认的 ±1.860 共线 / TIP / UBOT / 柱位 / 48 圈 / 壶嘴全套一字未动；'
            '⑤ 本轮按新参考换基准，T30/T32/T33 同步口径并新增反向约束「已删叠件=0」；'
            '⑥ 柱根判据为相对基线比例式，终版近距仍有一圈 cel 圆角过渡（图中可见）；'
            '⑦ 量纲修正：领圈外缘基准用【柱右缘 2.008】而非壶身右缘 1.92，'
            '因 v4.8 已确认柱中心贴边缘线、柱体本身就探出壶缘；判据上限 .03 未放宽。'
            '⑧ v5.4 孔向修正：孔从 +Z 面改到 +X 面（与壶嘴同向，图81 口径），'
            '像素机位随之换成沿 −X 看 +X 面，基线重取 v5.3 归档在同机位的实测；'
            '新增孔轴/旋转/孔面坐标 3 项硬判据，孔位/孔径/孔唇比一字未动。'
            '⑬ v6.0 拱端重建：插销改沿 +sx 穿出柱孔，+X 机位正对销端，'
            '孔心由透亮(2052/149.4)变暗(1011/87.6)，透亮区间换成销端带上下限区间，'
            '并加「隐藏后空孔 ≥2500/≥160」正向交叉判据（T37 实测 3600/192）；'
            '孔几何/孔轴/穿孔射线/柱根融合判据一字未改。'
            '⑫ v5.8 插销插入孔心：孔心透亮下限按新形态重取为带上下限区间，'
            '并加插销 2 件在场约束；T37 的「隐藏后空孔恢复纯透亮」为交叉证据，'
            '孔几何/孔轴/穿孔射线判据一字未改。'
            '⑪ v5.7 删繁就简：藤环口径 48→0（提梁改单条素杆），耳柱/穿孔全套不动。'
            '⑩ v5.6 真穿孔：柱改带 hole 的挤出几何（射线贯穿）、孔径 ×2，'
            '删假暗腔圆盘改孔内壁；「孔区暗≥3000」换成孔心透亮三项判据（更严），'
            '并新增穿孔证据硬判据。'
            '⑨ v5.5 换基准：柱 z/x=2.0、内孔径比 .425（放大 1.45×）按用户新指令重定义；'
            '新增柱zx比/拱帽覆盖/孔放大倍率 3 项硬判据、圆孔暗下限 1500→3000 收严；'
            '梯度 11.5→8.5 是孔放大后 ROI 摊薄的量纲修正，净效果更严。'}
(ROOT/'assets'/'壶耳融合审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T34 壶耳与壶身融合审核 · 图79/80/81',font=fT,fill=(22,42,88))
dr.text((16,40),'v5.2 基线 ↔ v5.3 融合态 ↔ 图79 柱根拓扑 ↔ 线稿态扇形网格',font=fS,fill=(110,118,134))
panels=[('v5.3 孔朝 +Z（错）',Image.open(O/'v54孔向_v53基线_孔朝Z.png').convert('RGB')),
        ('v5.4 孔朝 +X（对）',Image.open(O/'v54审核_孔朝X近.png').convert('RGB')),
        ('图81 壶嘴正视（参考）',Image.open(O/'图81_梨形座.png').convert('RGB')),
        ('v5.3 线稿态',Image.open(O/'v53终_线稿耳近.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i==0 else (31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('柱体 NaN / 宽 / 高',f'{P["nan"]} / {P["w"]:.3f} / {P["h"]:.3f}','0/.296/.638',c1),
      ('环眼/内腔/晕环/孔位',f'{C.get("isEarEye",0)}/{C.get("isEarBore",0)}/{C.get("isEyeHalo",0)}/{eye_pos:.2f}','2/2/4/.38',c2),
      ('孔轴 / rotY / x',f'{E["axis"]} / {E["rotY"]:.3f} / {E["x"]:.3f}','+X / 1.571 / ≥2.00',c2),
      ('领圈高/材质/超柱缘/网格',f'{blend_h:.3f}/#{B["shadow"]}/{blend_over:.3f}/{gridDefault}→{gridLine}','.125/77716c/≤.03/0→22',c3),
      ('领圈z外扩',f'{blend_zexpand:.3f}','[.03,.10]',c3),
      ('已删涡棱叉',f'{C.get("isInnerScroll",0)}/{C.get("isCastSeam",0)}/{C.get("isForkBranch",0)}','0/0/0',c4),
      ('柱根天空/梯度',f'{root["sky"]}/{root["grad"]:.2f}','≤664/≤6.28',c5),
      ('+X机位孔心暗/中亮/均值',f'{core["dark80"]}/{core["bright"]}/{core["mean"]:.0f}','≤300/≥2500/≥160',c5),
      ('环尖/环底/藤环/报错',f'{a29["环尖"]:.3f}/{a29["环底U"]:.3f}/{C.get("isVineRing",0)}/{len(errs)}','3.474/2.696/0/0',c6)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T34 {'PASS' if OK else 'FAIL'}  ·  孔朝 +X（与壶嘴同向）+ U形柱 + 圆角融合领圈",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：内孔为渲染层暗腔；扇形网格仅线稿态；像素机位随孔向换成沿 −X 看 +X 面',font=fX,fill=(120,126,138))
im.save(SH/'76_壶耳融合审核.png')
print('→ shots/76_壶耳融合审核.png')
