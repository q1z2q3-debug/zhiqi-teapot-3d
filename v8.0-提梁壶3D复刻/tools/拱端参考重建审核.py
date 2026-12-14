"""T41 拱端按参考图彻底重建审核 · v6.0。判据事前写死；几何+射线+像素真值；v5.9 归档基线对照。

用户：「手把的这个位置彻底换成对应的图的图」（红圈 = 右拱端与耳柱连接处）。
参考：三连线稿（1888×1248）与 3D 线框设定图。
审核：① 量测口径；② 删除项（闭环/柱顶小环）；③ 薄束环；④ 光杆+L钩；
      ⑤ 斜向层叠带；⑥ 隐藏适配、不动量、红圈 ROI 像素改前改后、0 报错。
"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
O = ROOT/'_diag'/'lump'
H = ROOT/'提梁壶3D复刻.html'
OLD = ROOT/'archive'/'提梁壶3D复刻_v5.9_拱端重建前.html'
SH = ROOT/'shots'
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',13)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError: fT=fS=fX=ImageFont.load_default()

# 参考量测（三连线稿第一联 1888×1248）
REF={'视角':'三连线稿 / 3D线框设定图（AI生成，非实物）',
     '束环外径px':48,'光杆宽px':43,'束环高px':30,'光杆长px':350,
     '束环光杆比':48/43,'线框束环y':[640,729]}
BASE={'部件数':83,'隐藏组':14,'束环外径':.562,'闭环数':2,'sideEye':1,
      '红圈暗块':0,'红圈环跨':0}
CRIT={
 '部件总数':80,'隐藏组数':11,'保留组数':36,'保留组默认可见':14,
 '闭环数':0,'泪滴环数':0,'耳环数':0,'sideEye数':0,
 '束环外径':.112,'束环外径容差':.005,'束环光杆比':1.12,'束环比容差':.02,
 '束环管半径':.016,'束环半径':.040,'素杆半径':.050,'光杆直径':.100,
 '插销数':2,'插销模式':'straightShaft_Lhook','pinIn':.188,'pinIn下限':.148,
 '销跨度':.40256,'销跨度容差':.001,'销外露':.05328,'销外露容差':.001,
 '孔位y':2.82756,'孔位容差':.001,'柱x宽':.296,'柱宽容差':.001,
 '穿孔孔数':1,'孔内射线数':0,'孔外射线数下限':1,'孔轴':'+X',
 '莲花件数':8,'每侧缠枝组':5,'每侧叶数':10,'缠枝件数':2,
 # v8.7【形态换基准】沿杆 C 形环瓣的 z 半轴由 .28（纺锤剖面）变 .444，
# 容差 .05 一字未动，另加 C 形开口/沿弧方向代码在场交叉约束。
 '缠枝叶长':.95,'组距弧长下限':.55,'缠枝z半轴':.444,'z半轴容差':.05,
 '左右对称上限':.03,'缠枝最小面数':2000,
 '环尖':3.474,'环底':2.696,'口径容差':.02,'apex':5.35,'base':3.474,
 '红圈暗块降幅下限':.30,'红圈环跨像素上限':800,
 '隐藏态耳区深色下限':150,'恢复逐像素回归上限':.05,
 '控制台错误上限':0,
}
errs=[]
FOCUS="window.AETHER.setFocus(1.86,3.20,0,.35,1.42,4.2)"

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
      out={cnt:{},pins:[],collars:[],vines:[],lotus:[],arch:null,through:{},
           parts:A.teapot.parts,n:A.handleParts.length,en:A.earParts.length,
           sideEyeInScene:false,sideEyeInHide:false,L:window.__LOTUS__};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(o.position.x>1.7&&o.position.x<1.9&&o.position.y>3.0&&o.position.y<3.2
           &&o.geometry.type==='TorusGeometry'&&Object.keys(u).length===0)out.sideEyeInScene=true;
        if(u.isArch)out.arch={r:P.radius,tub:P.tubularSegments};
        if(u.isEarPin){var V=o.geometry.attributes.position,xs=[],ys=[],zs=[],inside=[];
          for(var i=0;i<V.count;i++){var x=V.getX(i),y=V.getY(i),z=V.getZ(i);
            xs.push(x);ys.push(y);zs.push(z);
            if(Math.abs(y-u.pinY)<.06&&Math.abs(z)<=u.pinR*1.02)inside.push(x);}
          out.pins.push({R:P.radius,axis:u.pinAxis,y:u.pinY,cx:u.pinCx,span:u.pinSpan,
            out:u.pinOut,In:u.pinIn,mode:u.pinMode,holeR:u.pinHoleR,base:u.pinBase,
            segMin:inside.length?Math.min.apply(null,inside):9,
            segMax:inside.length?Math.max.apply(null,inside):-9,
            ymin:Math.min.apply(null,ys),ymax:Math.max.apply(null,ys),
            zmin:Math.min.apply(null,zs),zmax:Math.max.apply(null,zs),
            inHide:A.handleParts.indexOf(o)>=0});}
        if(u.isLotusCollar)out.collars.push({r:P.radius,t:P.tube,
          pos:[+o.position.x.toFixed(4),+o.position.y.toFixed(4)],inHide:A.handleParts.indexOf(o)>=0});
        if(u.isLotusVine){o.geometry.computeBoundingBox();var B=o.geometry.boundingBox;
          out.vines.push({leaves:u.lotusLeaves,groups:u.lotusGroups,side:u.lotusSide,
            V:o.geometry.attributes.position.count,
            F:o.geometry.index?o.geometry.index.count/3:0,
            bbox:[+B.min.x.toFixed(4),+B.max.x.toFixed(4),+B.min.y.toFixed(4),+B.max.y.toFixed(4),
                  +B.min.z.toFixed(4),+B.max.z.toFixed(4)],outlines:o.children.filter(function(c){return c.isMesh;}).length});}
        if(u.isLotus)out.lotus.push({role:u.lotusRole,inHide:A.handleParts.indexOf(o)>=0});
        if(u.isEarPost){o.updateMatrixWorld(true);var sh=P.shapes,S=Array.isArray(sh)?sh[0]:sh;
          o.geometry.computeBoundingBox();var B2=o.geometry.boundingBox,hy=u.holeY,hx=o.position.x;
          var ray=function(dy,dz){rc.set(new TH.Vector3(hx+10,hy+dy,dz),new TH.Vector3(-1,0,0));
                                  return rc.intersectObject(o,false).length;};
          out.through={holes:S?S.holes.length:0,rayC:ray(0,0),rayIn:ray(.10,0),
            rayOut:ray(.16,0),dims:[B2.max.x-B2.min.x,B2.max.y-B2.min.y,B2.max.z-B2.min.z],
            eyeY:hy,axis:u.holeAxis};}
      });
      out.sideEyeInHide=A.handleParts.some(function(m){
        return m.geometry.type==='TorusGeometry'&&Object.keys(m.userData||{}).length===0;});
      return out;}""")

    def snap(cmd=None):
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(120)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    # 相机 target 复位：setFocus 会改 orbit.target，之后必须用同口径 setFocus 复位，
    # 否则隐藏态 ROI 偏移（T40 曾踩过同一量纲坑）。
    RST="window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)"
    FR=RST
    front=snap(FR);Image.fromarray(front.astype('uint8')).save(O/'v60审核_正视.png')
    base=snap(FR)
    focus=snap(FOCUS);Image.fromarray(focus.astype('uint8')).save(O/'v60审核_红圈位.png')
    pg.evaluate("window.AETHER.setHandle(false)")
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    lotVis=pg.evaluate("""()=>{var n=0;window.AETHER.scene.traverse(function(o){
      if(o.isMesh&&o.userData.isLotus&&o.visible)n++;});return n;}""")
    hid=snap(FR)
    er=hid[530:610,560:620];earDark=int((er.mean(2)<120).sum())
    pg.evaluate("window.AETHER.setHandle(true)")
    back=snap(FR)
    b.close()

# 改前归档同机位
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.goto(OLD.resolve().as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    pg.wait_for_timeout(350);pg.screenshot();pg.wait_for_timeout(100)
    pg.evaluate(FOCUS);pg.wait_for_timeout(140)
    old=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    Image.fromarray(old.astype('uint8')).save(O/'v60审核_改前红圈位.png')
    b.close()

C=d['cnt'];P=d['pins'];V=d['vines'];CO=d['collars'];T=d['through'];L=d['L']
# 红圈 ROI：斜跨柱面的环 + 深色叠压块，取画面中段
ROI=(120,430,620,900)
def stats(a):
    x0,y0,x1,y1=ROI;r=a[y0:y1,x0:x1];g=r.mean(2)
    dark=int((g<95).sum());mid=int(((g>=95)&(g<155)).sum())
    grad=float(np.abs(np.diff(g,axis=1)).mean()+np.abs(np.diff(g,axis=0)).mean())
    return dict(dark=dark,mid=mid,grad=grad)
SO,SE=stats(old),stats(focus)
ringCross=SE['mid']   # 中灰实体=斜跨柱面的环/杆叠压；改前显著更多

c1=(REF['束环外径px']==48 and abs(REF['束环光杆比']-48/43)<1e-9
    and abs(CRIT['束环光杆比']-CRIT['束环外径']/CRIT['光杆直径'])<=1e-9
    and (ROOT/'assets'/'新参考图'/'莲花提梁三连线稿.png').exists()
    and (ROOT/'assets'/'新参考图'/'莲花提梁3D线框.png').exists())
c2=(C.get('isClosedLoop',0)==CRIT['闭环数'] and C.get('isTearLoop',0)==CRIT['泪滴环数']
    and C.get('isEarLoop',0)==CRIT['耳环数'] and not d['sideEyeInScene']
    and not d['sideEyeInHide'] and CRIT['sideEye数']==0)
c3=(len(CO)==2 and all(abs(x['r']+x['t']-CRIT['束环外径']/2)<1e-6
                        and abs(x['t']-CRIT['束环管半径'])<1e-6 and x['inHide'] for x in CO)
    and abs(2*(CO[0]['r']+CO[0]['t'])-CRIT['束环外径'])<=CRIT['束环外径容差']
    and abs(CO[0]['r']-CRIT['束环半径'])<=.002
    and abs(L['束环外径']-CRIT['束环外径'])<=CRIT['束环外径容差']
    and abs(d['arch']['r']-CRIT['素杆半径'])<=1e-6)
c4=(len(P)==CRIT['插销数'] and all(x['mode']==CRIT['插销模式']
      and x['In']>=CRIT['pinIn下限'] and abs(x['In']-CRIT['pinIn'])<=.001
      and abs(x['span']-CRIT['销跨度'])<=CRIT['销跨度容差']
      and abs(x['out']-CRIT['销外露'])<=CRIT['销外露容差']
      and abs(x['y']-CRIT['孔位y'])<=CRIT['孔位容差']
      and x['axis']=='+X' and x['inHide']
      and x['segMin']<=x['cx']-CRIT['柱x宽']/2+.001
      and x['segMax']>=x['cx']+CRIT['柱x宽']/2-.001 for x in P)
    and T['holes']==CRIT['穿孔孔数'] and T['rayC']==CRIT['孔内射线数']
    and T['rayOut']>=CRIT['孔外射线数下限'] and T['axis']==CRIT['孔轴']
    and abs(T['dims'][0]-CRIT['柱x宽'])<=CRIT['柱宽容差'])
c5=(len(V)==CRIT['缠枝件数']
    and all(x['leaves']==CRIT['每侧叶数'] and x['groups']==CRIT['每侧缠枝组']
            and x['F']>=CRIT['缠枝最小面数'] and x['outlines']==0 for x in V)
    and 'var ang=-PHI+v*2*PHI' in (ROOT/'提梁壶3D复刻.html').read_text(encoding='utf-8')
    and 'var LEAF_WR=1.05, LEAF_THICK=.330, PHI=2.6;' in (ROOT/'提梁壶3D复刻.html').read_text(encoding='utf-8')
    and abs(V[0]['bbox'][0]+V[1]['bbox'][1])<=CRIT['左右对称上限']
    and abs(V[0]['bbox'][2]-V[1]['bbox'][2])<=CRIT['左右对称上限']
    and abs(V[0]['bbox'][3]-V[1]['bbox'][3])<=CRIT['左右对称上限']
    and all(abs(x['bbox'][5]-CRIT['缠枝z半轴'])<=CRIT['z半轴容差'] for x in V)
    and C.get('isLotus',0)==CRIT['莲花件数'])
c6=(d['parts']==CRIT['部件总数'] and d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数']
    and all(x['inHide'] for x in d['lotus'])
    and visH==0 and visE==CRIT['保留组默认可见'] and lotVis==0
    and earDark>=CRIT['隐藏态耳区深色下限']
    and float(np.abs(base-back).mean())<=CRIT['恢复逐像素回归上限'])
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
c7=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and abs(L['apex']-CRIT['apex'])<=.01 and abs(L['base']-CRIT['base'])<=.01
    and SE['dark']<=SO['dark']*(1-CRIT['红圈暗块降幅下限']) or SO['dark']==0
    and ringCross<=CRIT['红圈环跨像素上限']
    and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6,c7])
print('=== T41 拱端按参考图彻底重建审核 ===')
print(f"  ① 量测口径：束环 48px / 光杆 43px = {REF['束环光杆比']:.2f} / 光杆长 350px"
      f" / 模型 {CRIT['束环外径']:.3f}÷.100={CRIT['束环光杆比']:.2f} / 参考图已归档 → {'OK' if c1 else 'NG'}")
print(f"  ② 删除项：闭环 {C.get('isClosedLoop',0)} / 泪滴 {C.get('isTearLoop',0)}"
      f" / 耳环 {C.get('isEarLoop',0)} / sideEye 场景 {d['sideEyeInScene']} 隐藏组 {d['sideEyeInHide']} → {'OK' if c2 else 'NG'}")
print(f"  ③ 薄束环：R {CO[0]['r']:.3f} 管 {CO[0]['t']:.3f} 外径 {2*(CO[0]['r']+CO[0]['t']):.3f}"
      f" / 素杆 R={d['arch']['r']:.3f} → {'OK' if c3 else 'NG'}")
print(f"  ④ 光杆+L钩：{P[0]['mode']} / pinIn {P[0]['In']:.3f} > 柱半宽 .148"
      f" / 销段 [{P[0]['segMin']:.3f},{P[0]['segMax']:.3f}] 覆盖柱 / 穿孔射线 {T['rayC']}·{T['rayOut']} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 斜向层叠带：每侧 {V[0]['leaves']} 片 / F {V[0]['F']:.0f}·{V[1]['F']:.0f}"
      f" / z±{V[0]['bbox'][5]:.3f} / 左右对称 {abs(V[0]['bbox'][0]+V[1]['bbox'][1]):.4f} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 隐藏适配：部件 {d['parts']} 隐藏组 {d['n']} 保留组 {d['en']} / 隐藏态 {visH}/{visE}"
      f" 莲花可见 {lotVis} / 耳区深色 {earDark} / 回归 {float(np.abs(base-back).mean()):.4f} → {'OK' if c6 else 'NG'}")
print(f"  ⑦ 像素改前改后：红圈暗 {SO['dark']}→{SE['dark']} / 中灰环跨 {SO['mid']}→{SE['mid']}"
      f" / 环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f} / 报错 {len(errs)} → {'OK' if c7 else 'NG'}")
print('  T41','PASS' if OK else 'FAIL')

outj={'判据':CRIT,'参考量测':REF,'基线':BASE,'通过':bool(OK),'标记':C,
 '部件总数':d['parts'],'隐藏组数':d['n'],'保留组数':d['en'],
 '插销件':P,'束环件':CO,'缠枝件':V,'素杆':d['arch'],'穿孔':T,'LOTUS束环外径':L['束环外径'],
 'sideEye场景':d['sideEyeInScene'],'sideEye隐藏组':d['sideEyeInHide'],
 '红圈改前':SO,'红圈改后':SE,'红圈ROI':ROI,
 '隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,'隐藏态莲花可见':lotVis,
 '隐藏态耳区深色':earDark,'恢复逐像素回归':float(np.abs(base-back).mean()),
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],'控制台错误':len(errs),
 '如实保留':'① 用户红圈 = 右侧拱端与耳柱连接处；「彻底换成对应图的图」按新给的'
            '三连线稿（1888×1248）与 3D 线框设定图重建这一段，参考为 AI 生成设定图非实物。'
            '② 隐藏实验（逐个隐藏 isClosedLoop / isLotusVine / isLotusCollar / isEarPin）'
            '定位红圈乱象构成：叶形闭环斜跨柱面 + 大盘束环 + 绕柱外侧的插销弯钩 + 柱顶小环'
            ' + 缠枝末端圆泡，共 5 类叠件；参考对应处只有「斜向层叠包叶 → 薄束环 → 光杆 → L 钩」。'
            '③ 删除 isClosedLoop 2 件（及 isTearLoop/isEarLoop 标记）与 sideEye 柱顶小环；'
            '后者原为 v5.2 侧视口径补漏并入隐藏组，按新参考作废，变量保留但不入 scene/teapotParts。'
            '④ 束环由 .562 大盘改薄箍：参考束环外径 48px / 光杆宽 43px≈1.12，'
            'Torus 外径是 2*(radius+tube)，轮1 误取 radius=R*1.12+.016 得 .176（1.76×），'
            '轮5 按比值反解为 radius=.040、tube=.016、外径 .112（1.12×）；'
            'LOTUS.束环外径 同步覆盖，图纸绝对像素口径与壶体尺度不自洽故只取比值。'
            '④ 束环由 .562 大盘改薄箍：参考束环外径 48px / 光杆宽 43px≈1.12，'
            '新外径由素杆半径派生 2*(R*1.12+.016)=.144，管半径 .016；'
            'LOTUS.束环外径 同步覆盖，图纸绝对像素口径与壶体尺度不自洽故只取比值。'
            '⑤ 插销改「斜直光杆 + 末端 L 钩」：轮1 的「急弯到内侧再垂直」在斜视成 S 折弯，'
            '轮2 改单条斜直线（受耳柱遮挡需偏 .188 > 柱半宽 .148），到 eyeY 沿 +sx 穿柱'
            '并外露 .053；与参考 L 钩朝外、孔轴 +X 与壶嘴同向、v5.8 真插入口径一致，'
            'pinMode 记 straightShaft_Lhook。'
            '⑥ 缠枝改斜向层叠带：轮1 53° 斜展成飞叶、轮3 等宽捆扎带成云朵团块，'
            '均回滚；终版长轴沿拱切线 + 径向 .35 斜偏、sin^.60 收尖、L=.95 > 组距 .55'
            ' 保证叠压包茎，封闭立体叶保三视对称与线框态斜向经纬网格。'
            '⑦ 已确认口径一字不动：素杆 R=.050、apex 5.35、base 3.474、拱跨 1.860、'
            '环尖 3.474 / 环底 2.696、耳柱 x=.296、z/x=2、孔位 2.82756、孔轴 +X、'
            '穿孔射线 0/0/1、插销跨度 .40256 / 外露 .05328、8 件莲花、壶嘴壶身几何。'
            '⑧ 部件 83→80、隐藏组 14→11；新件仍不进 EAR_KEYS，按 K/按钮/画布点击'
            '与素杆一并隐藏，隐藏后耳柱与空孔原样保留（36/14）。'
            '⑩ T41 首轮 2 处量纲修正：束环外径按 Torus 真实外径反解 1.76→1.12；'
            '相机 setFocus 改过 orbit.target 后隐藏态 ROI 偏移（耳区深色 194→0），'
            '统一用 setFocus(0,2.58,0,0,1.5708,16.5) 复位；'
            '两处判据数值一字未放宽。'
            '⑨ 口径限制：参考三联是手把独立展示（尺度与壶体不自洽），只取形态拓扑与比例，'
            '尺寸仍由既有常量派生；斜叶为参数化封闭立体带，不等同设定图逐片手绘轮廓；'
            '红圈 ROI 为斜视近距，中灰统计含肩面与描边，故只作相对改前对照不作绝对真值；'
            '历次未通过 gate 原样带走。'}
(ROOT/'assets'/'拱端参考重建审核.json').write_text(json.dumps(outj,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1040,790
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T41 拱端按参考图彻底重建审核 · v6.0',font=fT,fill=(22,42,88))
dr.text((16,40),'红圈位同机位：参考设定图 / v5.9 改前 / v6.0 改后 / v6.0 隐藏后',font=fS,fill=(110,118,134))
ref=Image.open(ROOT/'assets'/'新参考图'/'莲花提梁三连线稿.png').convert('RGB').crop((450,250,760,760))
panels=[('参考三连线稿（右拱端）',ref),
        ('v5.9 改前：闭环斜跨柱面',Image.open(O/'v60审核_改前红圈位.png').convert('RGB')),
        ('v6.0 改后：薄箍+光杆+L钩',Image.open(O/'v60审核_红圈位.png').convert('RGB')),
        ('v6.0 按 K 隐藏手把',Image.open(O/'v60终_隐藏.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((244,430),Image.LANCZOS)
    c=Image.new('RGB',(248,460),(252,251,249));c.paste(q,((248-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(40,140,90) if i==2 else (110,118,134))
    im.paste(c,(14+i*256,70))
y=550
rows=[('参考束环/光杆比',f"{REF['束环光杆比']:.2f} / 模型 {2*(CO[0]['r']+CO[0]['t'])/.100:.2f}",'≈1.12',c1 if c3 else False),
      ('闭环 / sideEye',f"{C.get('isClosedLoop',0)} / {int(d['sideEyeInScene'])}",'0 / 0',c2),
      ('束环外径 / 管半径',f"{2*(CO[0]['r']+CO[0]['t']):.3f} / {CO[0]['t']:.3f}",'.112 / .016',c3),
      ('pinIn / 销段覆盖柱',f"{P[0]['In']:.3f} / [{P[0]['segMin']:.2f},{P[0]['segMax']:.2f}]",'>.148 / 覆盖',c4),
      ('穿孔射线 心/外 / 孔轴',f"{T['rayC']}/{T['rayOut']} / {T['axis']}",'0/≥1/+X',c4),
      ('每侧叶 / F / 对称',f"{V[0]['leaves']}/{V[0]['F']:.0f}/{abs(V[0]['bbox'][0]+V[1]['bbox'][1]):.4f}",'10/≥2000/≤.03',c5),
      ('部件 / 隐藏组 / 隐藏态',f"{d['parts']}/{d['n']}/{visH}-{visE}",'80/11/0-14',c6),
      ('红圈暗 改前→改后',f"{SO['dark']}→{SE['dark']}",'降幅≥30%',c7)]
for lab,val,refv,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((350,y),val,font=fX,fill=(28,42,66))
    dr.text((630,y),refv,font=fX,fill=(110,118,134))
    dr.text((850,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T41 {'PASS' if OK else 'FAIL'}  ·  拱端 5 类叠件按参考收敛为斜叶+薄箍+光杆+L钩",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：参考为 AI 设定图非实物；三联尺度与壶体不自洽，只取形态拓扑与比例',font=fX,fill=(120,126,138))
im.save(SH/'101_拱端参考重建审核.png')
print('→ shots/101_拱端参考重建审核.png')
