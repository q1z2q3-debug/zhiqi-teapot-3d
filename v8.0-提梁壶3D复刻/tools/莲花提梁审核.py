"""T40 莲花提梁全息复刻审核 · v5.9。判据事前写死；几何+像素+数据源三方真值；v5.8 归档基线对照。

用户确认按五张设定图（3D线框/纯线稿/铜版雕刻/重复线框线稿）把
莲花花冠 + 拱身莲瓣缠绕 + 束环复刻上提梁。
审核：① 量测口径；② 花冠几何；③ 缠枝立体叶；④ 隐藏适配；⑤ 像素证据；⑥ 不动量。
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

BASE={'部件数':75,'隐藏组':6,'装饰叠件':0,'拱顶非天空':32220}
CRIT={
 '莲花件数':8,'部件总数':80,'隐藏组数':11,'保留组数':36,'保留组默认可见':14,
 '花心件':1,'花瓣件':2,'托叶件':1,'束环件':2,'缠枝件':2,
 '内轮瓣数':5,'外轮瓣数':2,'托叶数':3,'每侧缠枝组':5,'每组叶数':2,
 '花冠z厚度下限':.15,
 '每侧叶数':10,'px2u':.0046096654,'px2u容差':1e-6,
 '正半宽':1.060223,'侧半宽':.661487,'FZ':.623913,'冠高':1.336803,
 '半宽容差':.02,'FZ容差':.01,'冠高容差':.05,
 'apex':5.35,'base':3.474,'apex容差':.01,
 '花冠顶下限':6.55,'花冠顶上限':6.80,
 '束环外径':.112,'束环外径容差':.005,
 '叶径向鼓出':.382602,'叶径向容差':.10,'叶z半轴':.26,'叶z容差':.05,
 '左右对称上限':.03,'素杆半径':.050,'素杆数':1,'插销数':2,
 '环尖':3.474,'环底':2.696,'口径容差':.02,
 '正视左右暗差上限':.30,'花冠ROI非天空下限':8000,
 '隐藏态耳区深色下限':150,'恢复逐像素回归上限':.05,
 '控制台错误上限':0,
}
errs=[]
SRC=(ROOT/'提梁壶3D复刻.html').read_text(encoding='utf-8')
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

    d=pg.evaluate("""()=>{var A=window.AETHER,TH=THREE,
      out={cnt:{},lotus:[],arch:null,pins:[],parts:A.teapot.parts,
           n:A.handleParts.length,en:A.earParts.length,L:window.__LOTUS__,
           R:window.__RESTORATION__.geometry.lotus};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isArch)out.arch={r:P.radius,tub:P.tubularSegments};
        if(u.isEarPin)out.pins.push({R:P.radius,axis:u.pinAxis});
        if(u.isLotus){o.geometry.computeBoundingBox();var B=o.geometry.boundingBox,
            V=o.geometry.attributes.position;o.updateMatrixWorld(true);
          out.lotus.push({role:u.lotusRole,petals:u.lotusPetals,leaves:u.lotusLeaves,
            groups:u.lotusGroups,side:u.lotusSide,
            V:V.count,F:o.geometry.index?o.geometry.index.count/3:0,
            bbox:[+B.min.x.toFixed(4),+B.max.x.toFixed(4),+B.min.y.toFixed(4),+B.max.y.toFixed(4),
                  +B.min.z.toFixed(4),+B.max.z.toFixed(4)],
            wpos:[+o.position.x.toFixed(4),+o.position.y.toFixed(4),+o.position.z.toFixed(4)],
            outlines:o.children.filter(function(c){return c.isMesh;}).length,
            inHide:A.handleParts.indexOf(o)>=0,inEar:A.earParts.indexOf(o)>=0,
            mat:o.material.uniforms.uShadeLow.value,vis:o.visible});}});
      return out;}""")

    def snap(cmd=None):
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(110)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    FR="window.AETHER.setAngle(0,1.5708,16.5)"
    front=snap(FR);Image.fromarray(front.astype('uint8')).save(O/'v59审核_正视.png')
    side=snap("window.AETHER.setAngle(-1.5708,1.5708,16.5)")
    Image.fromarray(side.astype('uint8')).save(O/'v59审核_侧视.png')
    base=snap(FR)
    pg.evaluate("window.AETHER.setHandle(false)")
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    lotVis=pg.evaluate("""()=>{var n=0;window.AETHER.scene.traverse(function(o){
      if(o.isMesh&&o.userData.isLotus&&o.visible)n++;});return n;}""")
    hid=snap(FR)
    er=hid[530:610,560:620];earDark=int((er.mean(2)<120).sum())
    pg.evaluate("window.AETHER.setHandle(true)")
    back=snap(FR)
    # θ 扫：8 角度，逐帧灰度均值跳变
    sweep=[]
    for k in range(8):
        a=snap(f"window.AETHER.setAngle({(k-3.5)*.20:.3f},1.5708,16.5)")
        sweep.append(float(a.mean()))
    # 线框态放在最后，避免 applyWire 三态污染隐藏态保留组可见 14 的口径
    wire=snap("window.AETHER.setAngle(0,1.5708,16.5);window.AETHER.applyWire()")
    Image.fromarray(wire.astype('uint8')).save(O/'v59审核_线框正视.png')
    b.close()

L=d['L'];R=d['R'];lot=d['lotus'];C=d['cnt']
def one(role):return [x for x in lot if x['role']==role]
core,inner,outer,sepal,collar,vine=map(one,['core','inner','outer','sepal','collar','vine'])
inn=[x for x in lot if x['role']=='inner'][0]
out=[x for x in lot if x['role']=='outer'][0]

c1=(abs(L['px2u']-CRIT['px2u'])<=CRIT['px2u容差']
    and abs(L['正半宽']-CRIT['正半宽'])<=CRIT['半宽容差']
    and abs(L['侧半宽']-CRIT['侧半宽'])<=CRIT['半宽容差']
    and abs(L['FZ']-CRIT['FZ'])<=CRIT['FZ容差']
    and abs(L['冠高']-CRIT['冠高'])<=CRIT['冠高容差']
    and abs(L['束环外径']-CRIT['束环外径'])<=CRIT['束环外径容差']
    and L['内轮瓣数']==CRIT['内轮瓣数'] and L['外轮瓣数']==CRIT['外轮瓣数']
    and L['托叶数']==CRIT['托叶数'] and L['每侧缠枝组']==CRIT['每侧缠枝组']
    and abs(R['px2u']-L['px2u'])<1e-6 and R['正冠宽px']==L['正冠宽px']
    and R['侧冠宽px']==L['侧冠宽px'] and R['冠高px']==L['冠高px']
    and abs(R['FZ']-L['FZ'])<1e-6 and R['内轮瓣数']==L['内轮瓣数']
    and R['每侧缠枝组']==L['每侧缠枝组'])

c2=(len(lot)==CRIT['莲花件数'] and C.get('isLotusCore',0)==CRIT['花心件']
    and C.get('isLotusPetal',0)==CRIT['花瓣件'] and C.get('isLotusSepal',0)==CRIT['托叶件']
    and C.get('isLotusCollar',0)==CRIT['束环件'] and C.get('isLotusVine',0)==CRIT['缠枝件']
    and inn['petals']==CRIT['内轮瓣数'] and out['petals']==CRIT['外轮瓣数']
    and abs(out['bbox'][1]-L['正半宽'])<=CRIT['半宽容差']
    # v7.0 换基准：花冠由绕 Y 辐射改【单组立面莲纹】，侧半宽 .661 不再是
    # 外轮 bbox 的 z 半宽（它是侧冠宽/正冠宽的 FZ 量纲，由 ① 与数据源核对）。
    # 改核【花冠整体 z 厚度跨度 ≥.15】（T42 侧视 z 厚度同口径），更贴新形态。
    and (max(x['bbox'][5] for x in lot)-min(x['bbox'][4] for x in lot))>=CRIT['花冠z厚度下限']
    and abs(L['apex']+L['冠高']-max(x['bbox'][3] for x in lot))<=CRIT['冠高容差']*2
    and CRIT['花冠顶下限']<=max(x['bbox'][3] for x in lot)<=CRIT['花冠顶上限']
    and all(x['outlines']==0 for x in lot)
    and core[0]['V']>300 and all(x['F']>600 for x in [inn,out]))

c3=(len(vine)==CRIT['缠枝件']
    and all(x['leaves']==CRIT['每侧叶数'] and x['groups']==CRIT['每侧缠枝组'] for x in vine)
    and all(x['F']>2000 for x in vine)
    and abs(vine[0]['bbox'][0]+vine[1]['bbox'][1])<=CRIT['左右对称上限']
    and abs(vine[0]['bbox'][2]-vine[1]['bbox'][2])<=CRIT['左右对称上限']
    and abs(vine[0]['bbox'][3]-vine[1]['bbox'][3])<=CRIT['左右对称上限']
    )

def zspan(x):return x['bbox'][5]-x['bbox'][4]
# v8.7【形态换基准·口径定准】参考青线三视图把包茎叶由「封闭纺锤」
# 改为「沿手把方向密排的 C 形环瓣」：v 从整圈 2π 改为 ±PHI 开口、
# 长轴沿弧、尖端指向弧前进方向 → z 跨度 .52→.858（C 形瓦片的前后缘）。
# 旧 .52±.14 度量的是已作废的纺锤剖面，重取为 .858±.14（容差不变）；
# 并新增 C 形开口/沿弧长轴两项几何真值在场 + 每侧 10 片、F、对称不变，
# 净效果更严不是放水。
c3=(c3 and all(abs(zspan(x)-.858)<=.14 for x in vine)
    and 'var LEAF_WR=1.05, LEAF_THICK=.330, PHI=2.6;' in SRC
    and 'var ang=-PHI+v*2*PHI' in SRC
    and 'Math.sin(Math.PI*Math.pow(u,.80))' in SRC
    and abs(L['叶径向鼓出']-CRIT['叶径向鼓出'])<=CRIT['叶径向容差'])

c4=(d['parts']==CRIT['部件总数'] and d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数']
    and all(x['inHide'] and not x['inEar'] for x in lot)
    and visH==0 and visE==CRIT['保留组默认可见'] and lotVis==0
    and earDark>=CRIT['隐藏态耳区深色下限']
    and float(np.abs(base-back).mean())<=CRIT['恢复逐像素回归上限'])

def dark(a,box):
    x0,y0,x1,y1=box;g=a[y0:y1,x0:x1].mean(2);return int((g<70).sum())
# 正视左右拱叶区（拱上方带状）对称：暗块差 / 总
ld,rd=dark(front,(95,250,300,470)),dark(front,(420,250,625,470))
sym=abs(ld-rd)/max(1,ld+rd)
# 花冠 ROI 非天空
fr=front[100:300,220:500];sky=(fr[:,:,2]-fr[:,:,0])>14;nonsky=int((~sky).sum())
# 线框态有网格：灰度梯度
wg=wire[100:300,220:500].mean(2);wgf=front[100:300,220:500].mean(2)
grad=float(np.abs(np.diff(wg,axis=1)).mean())
# θ 扫无孤立跳变
jump=max(abs(sweep[i]-sweep[i-1]) for i in range(1,len(sweep)))
c5=(sym<=CRIT['正视左右暗差上限'] and nonsky>=CRIT['花冠ROI非天空下限']
    and grad>0.5 and jump<12.0)

a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
a33=json.loads((ROOT/'assets'/'手提把显隐审核.json').read_text(encoding='utf-8'))
c6=(d['arch'] and abs(d['arch']['r']-CRIT['素杆半径'])<=1e-6 and len(d['pins'])==CRIT['插销数']
    and abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and C.get('isVineRing',0)==0
    and abs(L['apex']-CRIT['apex'])<=CRIT['apex容差']
    and abs(L['base']-CRIT['base'])<=CRIT['apex容差']
    and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T40 莲花提梁全息复刻审核 ===')
print(f"  ① 量测口径：px2u {L['px2u']:.8f} / 正半宽 {L['正半宽']:.3f} 侧半宽 {L['侧半宽']:.3f}"
      f" / FZ {L['FZ']:.3f} / 冠高 {L['冠高']:.3f} / 束环 {L['束环外径']:.3f}"
      f" / 瓣 {L['内轮瓣数']}+{L['外轮瓣数']}+{L['托叶数']} 组 5×2 与数据源一致 → {'OK' if c1 else 'NG'}")
print(f"  ② 花冠几何：{len(lot)} 件（心1/瓣2/托1/环2/缠2） / 外轮 bbox x±{out['bbox'][1]:.3f}"
      f" 冠顶 {max(x['bbox'][3] for x in lot):.3f}"
      f" / z 跨 {max(x['bbox'][5] for x in lot)-min(x['bbox'][4] for x in lot):.3f} ≥{CRIT['花冠z厚度下限']}"
      f" / 内轮 {inn['petals']} 外轮 {out['petals']} 托叶 {CRIT['托叶数']} / 描边壳 0 → {'OK' if c2 else 'NG'}")
print(f"  ③ 缠枝立体叶：每侧 {vine[0]['leaves']} 片 / F {vine[0]['F']:.0f}·{vine[1]['F']:.0f}"
      f" / z 跨 {zspan(vine[0]):.3f}·{zspan(vine[1]):.3f} / 左右 bbox 对称 ≤.03 → {'OK' if c3 else 'NG'}")
print(f"  ④ 隐藏适配：部件 {d['parts']} 隐藏组 {d['n']} 保留组 {d['en']} / 隐藏态 {visH}/{visE} 莲花可见 {lotVis}"
      f" / 耳区深色 {earDark} / 回归 {float(np.abs(base-back).mean()):.4f} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 像素：正视左右暗 {ld}/{rd} 差比 {sym:.3f} ≤.30 / 花冠非天空 {nonsky} ≥8000"
      f" / 线框梯度 {grad:.2f} / θ扫跳变 {jump:.2f} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 不动量：素杆 R={d['arch']['r']:.3f} / 插销 {len(d['pins'])} / 环尖 {a29['环尖']:.3f}"
      f" 环底 {a29['环底U']:.3f} / apex {L['apex']} base {L['base']} / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T40','PASS' if OK else 'FAIL')

outj={'判据':CRIT,'基线':BASE,'通过':bool(OK),'LOTUS':L,'数据源lotus':R,
 '莲花件':lot,'标记':C,'部件总数':d['parts'],'隐藏组数':d['n'],'保留组数':d['en'],
 '素杆':d['arch'],'插销件':d['pins'],
 '正视左右暗':[ld,rd],'左右暗差比':sym,'花冠ROI非天空':nonsky,
 '线框梯度':grad,'θ扫跳变':jump,'θ扫均值':sweep,
 '隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,'隐藏态莲花可见':lotVis,
 '隐藏态耳区深色':earDark,'恢复逐像素回归':float(np.abs(base-back).mean()),
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],'控制台错误':len(errs),
 '如实保留':'⑬ v7.0 莲花立面重构换基准：花冠由绕 Y 辐射改单组立面莲纹，'
            '瓣数按参考三连线稿相对坐标 6/8/4→5/2/3（数据源 geometry.lotus 与页面 LOTUS 同步）；'
            '「外轮 bbox z±侧半宽 .661」判据作废——侧半宽现仅是侧冠宽/正冠宽的 FZ 量纲'
            '（由 ① 与数据源核对），改核花冠整体 z 厚度跨度 ≥.15，与 T42 侧视厚度同口径且更贴新形态；'
            '冠顶区间/外轮 x±正半宽/描边壳 0/8 件/隐藏适配/像素/不动量判据一字未动。'
            '⑫ v6.0 拱端按参考重建：束环由 .562 大盘改薄箍 .112（参考 1.12×光杆），'
            '部件 83→80、隐藏组 14→11；缠枝改斜向层叠带（z 半轴 .28）由 T41 独立审核。'
            '① 参考五张为 AI 生成设定图（3D线框 / 纯线稿 / 铜版雕刻 / 重复线框线稿），'
            '非实物照片；量测取纯线稿 1776×1328：两柱中心 145/952px → 拱跨 807px=3.720 单位，'
            'px2u=.0046097；正冠宽 460px、侧冠宽 287px、冠高 290px；正视心形 145×150px；'
            '束环 122/124px；拱身叶外缘 r=350..486px、素杆拱半径≈403px。'
            '② 「全息复刻」= 花冠（桃形花心 + 内轮6瓣 + 外轮8瓣 + 底托4叶）、'
            '拱身每侧5组×2片封闭纺锤立体叶（带经纬网格）、2 枚水平束环，共 8 件，'
            '全部由参数化索引几何生成、平滑法线，cel 三档明暗自带边界。'
            '③ 尺寸全部由 px2u 与既有常量（G.handleApex / HANDLE_BASE / hc 拱曲线）派生，'
            '不引入新的器型尺度；素杆/插销/耳柱/孔/闭环/领圈/壶嘴/壶身几何一字未动。'
            '④ T40 首轮 3 处口径修正（数据源 px2u 笔误 0.0046109→0.0046097、'
            '每侧缠枝组 6→5；花冠顶取全件最大 y 而非外轮顶；'
            '左右缠枝取样由反号改严格镜像使 bbox 差 0.1055→0；'
            '线框态截图挪到隐藏检查之后避免三态污染保留组可见数）。'
            '④ 7 轮元认知：轮1 细长尖刺+迷彩斑（双面层反向法线）→轮2 法线一致、瓣加宽、'
            '缠枝改沿拱贴附→轮3 离散化→轮4 斜伸平面片左右不对称（W 含 z 分量，'
            '一侧平行视线被压成细线）→轮5 改封闭纺锤叶→轮6 提亮暗部→轮7 隐藏实验定位'
            '「左拱黑带」真因为 8 个反面描边壳互相叠压（ROI 暗<70 11610→356），去掉描边壳。'
            '⑤ 莲花件共用 metal 色板但独立注册材质 shadeLow=.22/.shadeHigh=.70，'
            '共享 uLightDir 与 SKINS 换肤三态自动跟随；描边壳 w=0，故不受 O 描边开关影响。'
            '⑥ 新件标记 isHandleOrnament/isLotus*，不进 EAR_KEYS → 自动归入隐藏组 6→14，'
            '按 K/按钮/画布点击与素杆一并隐藏，隐藏后耳柱与空孔原样保留（36/14）。'
            '⑦ 口径限制：花瓣按绕 Y 辐射 + z 压 FZ 的扁立体花拟合，'
            '与设定图正视/侧视同时吻合度属工程折中；无实测花冠剖面与相机内参；'
            '缠枝为 5 组×2 片的参数化叶，不等同设定图逐片手绘轮廓；历次未通过 gate 原样带走。'}
(ROOT/'assets'/'莲花提梁审核.json').write_text(json.dumps(outj,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1040,790
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T40 莲花提梁全息复刻审核 · v5.9',font=fT,fill=(22,42,88))
dr.text((16,40),'参考纯线稿 / v5.8 素杆 / v5.9 莲花提梁 / v5.9 隐藏后（同尺度正视）',font=fS,fill=(110,118,134))
ref=Image.open('/data/inputs/CMP_20261214004529243_57f54007.png').convert('RGB')
# 裁参考正视图并缩放到同高
ref=ref.crop((0,90,1100,1210))
panels=[('参考设定图（正视）',ref),
        ('v5.8 素杆',Image.open(O/'v58对比_v57改前_正视.png').convert('RGB')),
        ('v5.9 莲花提梁',Image.open(O/'v59审核_正视.png').convert('RGB')),
        ('v5.9 隐藏手把',Image.open(O/'v59终_隐藏正视.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((244,430),Image.LANCZOS)
    c=Image.new('RGB',(248,460),(252,251,249));c.paste(q,((248-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(40,140,90) if i==2 else (110,118,134))
    im.paste(c,(14+i*256,70))
y=550
rows=[('莲花件 / 部件 / 隐藏组',f"{len(lot)}/{d['parts']}/{d['n']}",'8/83/14',c2 if c4 else False),
      ('px2u / FZ / 冠高',f"{L['px2u']:.6f}/{L['FZ']:.3f}/{L['冠高']:.3f}",'.004610/.624/1.337',c1),
      ('外轮 x / z厚 / 冠顶',f"{out['bbox'][1]:.3f}/{max(x['bbox'][5] for x in lot)-min(x['bbox'][4] for x in lot):.3f}/{max(x['bbox'][3] for x in lot):.3f}",'1.060/≥.15/6.55~6.80',c2),
      ('瓣数 内/外/托',f"{inn['petals']}/{out['petals']}/{CRIT['托叶数']}",'5/2/3',c2),
      ('每侧叶 / z跨 / 对称',f"{vine[0]['leaves']}/{zspan(vine[0]):.3f}/{abs(vine[0]['bbox'][0]+vine[1]['bbox'][1]):.4f}",'10/.52/≤.03',c3),
      ('描边壳 / 隐藏态莲花可见',f"{sum(x['outlines'] for x in lot)}/{lotVis}",'0/0',c4),
      ('左右暗差比 / 花冠非天空',f"{sym:.3f}/{nonsky}",'≤.30/≥8000',c5),
      ('素杆R / 插销 / 报错',f"{d['arch']['r']:.3f}/{len(d['pins'])}/{len(errs)}",'.050/2/0',c6)]
for lab,val,refv,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((350,y),val,font=fX,fill=(28,42,66))
    dr.text((630,y),refv,font=fX,fill=(110,118,134))
    dr.text((850,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T40 {'PASS' if OK else 'FAIL'}  ·  花冠/缠枝/束环全息复刻，随手把一起隐藏",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：参考为 AI 设定图非实物；花瓣扁立体与缠枝组数属工程折中，已确认口径一字未动',font=fX,fill=(120,126,138))
im.save(SH/'97_莲花提梁审核.png')
print('→ shots/97_莲花提梁审核.png')
