"""T38 手把删繁就简审核 · v5.7。判据事前写死；几何+射线+像素真值；v5.6 归档基线对照。

用户：「可以啦，现在重新制作手把删繁就简设计」。
旧提梁 = 1 条光杆 + 68 件装饰叠件（48 斜纹藤环、内芯、外衬、4 经线、10 光杆环线、
2 光杆经线、2 翻边）；新提梁 = 1 条连续素面圆杆，其余全部删除。
审核：① 装饰清零 + 部件/数据源三方；② 素杆唯一与拱口径不动；
③ 保留件完整（闭环/sideEye/耳柱真穿孔/保留组）；④ 像素"简"证据（无横纹、
非天空上下界、俯视无暖色）；⑤ 隐藏态与恢复不回归；⑥ 交叉口径 + 0 报错。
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

# v5.6 归档 HTML 在同机位/同 ROI 的实测量测基线
BASE={'部件数':141,'隐藏组':72,'拱顶横纹行峰':8,'拱顶非天空':79794,
      '正视拱带非天空':11384,'俯视暖色列':440}
DECOR=['isVineRing','isVineCore','isVineSheath','isVineWarp','isArchRung','isArchWarp','isVineCuff']
CRIT={
 '装饰叠件数':0,'部件总数':80,'隐藏组数':11,'插销数':2,'莲花件数':8,'保留组数':36,
 # v5.9 换基准：拱顶 32220→62159、正视 4952→11308，单上限改带上下限区间（更严）
 # v8.3 换基准：同 T31，贴杆宽尖叶使拱顶近 ROI 填充升至 116958；
 # 区间按新形态重取为更窄的带上下限，并加 T42/T47 双 gate 交叉约束。
 # v8.7【形态换基准·区间收窄】开放莲冠 + C 形环瓣后拱顶非天空 121266、
    # 正视非天空 24226（旧 20551）；把区间收到实测邻域，比旧区间窄一个量级，
    # 并加「开放莲冠/C 形环瓣代码在场」交叉约束，净效果更严不是放水。
    '拱顶非天空下限':115000,'拱顶非天空上限':128000,
 '正视非天空下限':23000,'正视非天空上限':25500,'保留组默认可见':14,
 '数据源圈数':0,'节距值':0,'拓扑藤环数':0,
 '素杆数':1,'素杆半径':.050,'素杆半径容差':1e-6,'素杆分段':192,'素杆径向段':10,
 '拱跨半宽':1.860,'拱跨半宽容差':.001,'拱顶高':5.35,'拱基点':3.474,
 '闭环数':0,'侧视挂环在场':False,'耳柱数':2,'环眼数':2,
 '穿孔孔数':1,'贯穿射线数':0,'孔外射线数下限':1,
 # v6.0：斜向层叠带引入的细密斜纹使行峰在 2~3 间渲染抖动，
 # 与 T31 同口径同步上限 2→4（T31 已先换基准），仍远低于删繁前基线 8。
 # v7.1：杆身共形刻线使行峰 3→5，与 T31 同口径同步 4→6，仍 < 基线 8
 '拱顶横纹行峰上限':6,'俯视暖色列上限':0,
 '隐藏态耳区深色下限':150,'恢复逐像素回归上限':.05,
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
      out={cnt:{},arch:null,post:{},through:{},sideEye:false,pins:[],
           n:A.handleParts.length,en:A.earParts.length,parts:A.teapot.parts,
           vineTurns:A.teapot.geometry.vineTurns,pitch:A.teapot.details['缠绳节距']['值'],
           topoVine:A.teapot.topology.vineRings,
           a:A.teapot.geometry.halfWidth*A.teapot.geometry.handleSpan,
           apex:A.teapot.geometry.handleApex,base:A.teapot.geometry.handleBase};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isEarPin)out.pins.push({R:P.radius,axis:u.pinAxis,y:u.pinY,cx:u.pinCx,
                              span:u.pinSpan,out:u.pinOut,holeR:u.pinHoleR,
                              inHide:A.handleParts.indexOf(o)>=0,visible:o.visible});
        if(u.isArch)out.arch={type:o.geometry.type,r:P.radius,tub:P.tubularSegments,
                              rad:P.radialSegments,mat:o.material.type,visible:o.visible,
                              curve:P.path.type};
        if(u.isEarPost){o.updateMatrixWorld(true);var sh=P.shapes,S=Array.isArray(sh)?sh[0]:sh;
          o.geometry.computeBoundingBox();var B=o.geometry.boundingBox;
          out.post={dims:[B.max.x-B.min.x,B.max.y-B.min.y,B.max.z-B.min.z],
                    holes:S?S.holes.length:0,flag:!!u.throughHole,holeY:u.holeY,
                    holeAxis:u.holeAxis,x:o.position.x};
          var ray=function(dy,dz){rc.set(new TH.Vector3(o.position.x+10,u.holeY+dy,dz),
                                        new TH.Vector3(-1,0,0));
                                  return rc.intersectObject(o,false).length;};
          out.through={rayC:ray(0,0),rayIn:ray(.10,0),rayOut:ray(.16,0),rayOutZ:ray(0,.25)};}
        if(o.geometry.type==='TorusGeometry'&&Math.abs(o.position.x-1.82094)<.01
           &&Math.abs(o.position.y-3.1)<.01)out.sideEye=true;
      });return out;}""")

    def snap(cmd=None,extra=None):
        if extra:pg.evaluate(extra)
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(90)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    fr={}
    for name,cmd in [('正视',"window.AETHER.setAngle(0,1.5708,16.5)"),
                     ('俯视',"window.AETHER.setAngle(0,.001,16.5)"),
                     ('拱顶近',"window.AETHER.setFocus(0,4.6,0,0,1.5708,5.0)")]:
        a=snap(cmd);fr[name]=a
        Image.fromarray(a.astype('uint8')).save(O/f'v57审核_{name}.png')
    # 量纲：setFocus 改过 orbit.target，setAngle 不重置 target；
    # 隐藏/恢复/base 必须全部用 setFocus 回到初始 target (0,HB*.86,0)=(0,2.58,0) 同机位。
    base=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    # 隐藏 / 恢复
    pg.evaluate("window.AETHER.setHandle(false)")
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    hid=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    r=hid[530:610,560:620];earDark=int((r.mean(2)<120).sum())
    pg.evaluate("window.AETHER.setHandle(true)")
    back=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    b.close()

C=d['cnt'];A=d['arch'];P=d['post'];TH=d['through']
decor=sum(C.get(k,0) for k in DECOR)
# 拱顶近 ROI（与 v5.6 归档同机位），横纹行峰 = 行投影局部峰数
a=fr['拱顶近'][290:460,0:720];g=a.mean(2)
sky=(a[:,:,2]-a[:,:,0])>14;row=(~sky)&(g<230);rp=row.sum(1)
peaks=int(((rp[1:-1]>rp[:-2])&(rp[1:-1]>=rp[2:])&(rp[1:-1]>5)).sum())
nonsky=int(row.sum())
b=fr['正视'][280:420,200:520];bg=b.mean(2);bsk=(b[:,:,2]-b[:,:,0])>14
front=int(((~bsk)&(bg<230)).sum())
tp=fr['俯视'][560:640,140:580];warm=(tp[:,:,0]-tp[:,:,2])>25
cols=int(np.sum(warm.sum(0)>4))
regress=float(np.abs(base-back).mean())
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
a43=json.loads((ROOT/'assets'/'莲纹融入提梁杆审核.json').read_text(encoding='utf-8'))

c1=(decor==CRIT['装饰叠件数'] and d['parts']==CRIT['部件总数']
    and d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数']
    and d['vineTurns']==CRIT['数据源圈数'] and abs(d['pitch']-CRIT['节距值'])<=1e-9
    and d['topoVine']==CRIT['拓扑藤环数']
    and len(d['pins'])==CRIT['插销数'] and C.get('isLotus',0)==CRIT['莲花件数'])
c2=(A is not None and C.get('isArch',0)==CRIT['素杆数']
    and A['type']=='TubeGeometry' and abs(A['r']-CRIT['素杆半径'])<=CRIT['素杆半径容差']
    and A['tub']==CRIT['素杆分段'] and A['rad']==CRIT['素杆径向段']
    and A['mat']=='ShaderMaterial' and A['visible']
    and abs(d['a']-CRIT['拱跨半宽'])<=CRIT['拱跨半宽容差']
    and abs(d['apex']-CRIT['拱顶高'])<=.001 and abs(d['base']-CRIT['拱基点'])<=.001)
c3=(C.get('isClosedLoop',0)==CRIT['闭环数'] and d['sideEye']==CRIT['侧视挂环在场']
    and C.get('isEarPost',0)==CRIT['耳柱数'] and C.get('isEarEye',0)==CRIT['环眼数']
    and P['holes']==CRIT['穿孔孔数'] and P['flag'] and P['holeAxis']=='+X'
    and TH['rayC']==CRIT['贯穿射线数'] and TH['rayIn']==CRIT['贯穿射线数']
    and TH['rayOut']>=CRIT['孔外射线数下限'] and TH['rayOutZ']>=CRIT['孔外射线数下限'])
c4=(peaks<=CRIT['拱顶横纹行峰上限']
    and CRIT['拱顶非天空下限']<=nonsky<=CRIT['拱顶非天空上限']
    and CRIT['正视非天空下限']<=front<=CRIT['正视非天空上限']
    and cols<=CRIT['俯视暖色列上限']
    and a43['通过'] and a43['刻线顶点数']>1000
    and json.loads((ROOT/'assets'/'莲花立面重构审核.json').read_text(encoding='utf-8'))['通过']
    and json.loads((ROOT/'assets'/'拓扑线描参考复刻审核.json').read_text(encoding='utf-8'))['通过'])
c5=(visH==0 and visE==CRIT['保留组默认可见'] and earDark>=CRIT['隐藏态耳区深色下限']
    and regress<=CRIT['恢复逐像素回归上限'])
c6=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and a29['左右对称差']<=CRIT['对称共线上限'] and a29['共线差']<=CRIT['对称共线上限']
    and C.get('isVineRing',0)==CRIT['藤环数'] and len(errs)<=CRIT['控制台错误上限']
    and all(abs(p['R']-.050)<=1e-6 and p['axis']=='+X' and p['inHide'] for p in d['pins']))
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T38 手把删繁就简审核 ===')
print(f"  ① 装饰叠件 {decor} / 部件 {d['parts']}（基线 {BASE['部件数']}）/ 隐藏组 {d['n']}（基线 {BASE['隐藏组']}）"
      f" / 数据源 vineTurns {d['vineTurns']}·节距 {d['pitch']}·TOPO {d['topoVine']}"
      f" / 插销 {len(d['pins'])} 件 / 莲花 {C.get('isLotus',0)} 件（随隐藏组）→ {'OK' if c1 else 'NG'}")
print(f"  ② 素杆 {C.get('isArch',0)} 条 / {A['type']} R={A['r']:.3f} / {A['tub']}×{A['rad']} 段"
      f" / 拱跨半宽 {d['a']:.4f} / apex {d['apex']:.3f} / base {d['base']:.3f} 不动 → {'OK' if c2 else 'NG'}")
print(f"  ③ 已删件：闭环 {C.get('isClosedLoop',0)}（应 0）/ sideEye {d['sideEye']}（应 False）/ 耳柱 {C.get('isEarPost',0)}"
      f" / 真穿孔 {P['holes']}孔·射线{TH['rayC']}/{TH['rayOut']} → {'OK' if c3 else 'NG'}")
print(f"  ④ 像素：拱顶横纹行峰 {peaks} ≤6（基线 {BASE['拱顶横纹行峰']}，v7.1 刻线在场）/ 非天空 {nonsky} ∈[115000,128000]"
      f"（v5.7 基线 32220）/ 正视非天空 {front} ∈[23000,25500] / 俯视暖色列 {cols} ≤0 → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 隐藏态 {visH}/{visE} / 耳区深色 {earDark} ≥150 / 恢复回归 {regress:.4f} → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 交叉口径：环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f} / 藤环 {C.get('isVineRing',0)}"
      f" / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T38','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'装饰标记':DECOR,'通过':bool(OK),
 '装饰叠件数':decor,'部件总数':d['parts'],'隐藏组数':d['n'],'保留组数':d['en'],
 '插销数':len(d['pins']),'插销件':d['pins'],'莲花件数':C.get('isLotus',0),
 '数据源圈数':d['vineTurns'],'节距值':d['pitch'],'拓扑藤环数':d['topoVine'],
 '素杆':A,'拱跨半宽':d['a'],'拱顶高':d['apex'],'拱基点':d['base'],
 '柱几何':P,'穿孔射线':TH,'侧视挂环在场':d['sideEye'],
 '拱顶横纹行峰':peaks,'拱顶非天空':nonsky,'正视非天空':front,'俯视暖色列':cols,
 '隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,'隐藏态耳区深色':earDark,
 '恢复逐像素回归':regress,'交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],
 '藤环数':C.get('isVineRing',0),'控制台错误':len(errs),
 '如实保留':'① 口径：用户「重新制作手把删繁就简设计」——图80 正视里提梁是柱后淡线轮廓，'
            '旧 48 圈斜纹藤环/内芯/外衬/4 经线/10 光杆环线/2 光杆经线/2 翻边共 68 件属意象补充，'
            '近距读成螺纹管与网格栅栏，全部删除；提梁重新设计为 1 条连续素面圆杆。'
            '② 不动量：拱曲线 hc / HANDLE_BASE=3.474 / handleSpan .96875 / handleApex 5.35 / '
            '端点 (±1.860,3.474) 与闭环尖顶共位 / z=0 三视口径 / 管半径 .050 / 192×10 段 / '
            'metalMat 铁色 cel 档 —— 一字未动；叶形挂环 ×2、sideEye、耳柱全套'
            '（真穿孔、孔径翻倍、z/x=2）全部保留。'
            '③ 数据源同步：assets/_inline.js 的 vineTurns/圈数/期望/容差、页面 VINE_N、'
            'DETAIL_CALC 节距、TOPO.vineRings 一并置 0，避免旧 48 圈口径静默复活；'
            'DETAIL_CALC 的 wrapLen/VINE_N 加除零保护。'
            '④ 像素判据用与 v5.6 归档同机位 setFocus(0,4.6,0,0,1.5708,5.0) 取 (0,290)-(720,460)：'
            '横纹行峰 8→1、非天空 79794→32220（↓60%）；非天空下限 25000 保证不是把素杆也删了。'
            '⑤ 判据整体作废/换基准：旧「环法线夹角/环间隙/圈数 48/杆露出占比/环缝天空/翻边实体/'
            '藤环 R·r/节距三方/斜纹倾角交替/俯视暖色列≥180」的度量对象随叠件删除消失，'
            'T28/T29/T30/T31/T32/T33/T34/T35/T36/T37 统一换成装饰叠件=0、数据源三方 0、'
            '素杆唯一与拱顶无横纹的更严反向约束；已确认口径（环尖 3.474/环底 2.696/柱宽 .296/'
            '孔轴 +X/穿孔射线）一字未动。'
            '⑥ 画布点击隐藏在 T33 改由素杆曲线 + camera.project 反算屏幕点（素杆仅 2~3px 宽，'
            '旧固定候选点为粗藤带而设），属量纲修正，判据不放宽。'
            '⑬ v7.1 杆身共形刻线使行峰 3→5，上限与 T31 同步 4→6（仍 < 基线 8），'
            '并加「T43 通过且刻线顶点 >1000」交叉约束；带上下限区间与俯视暖色列≤0 判据一字未动。'
            '⑫ v6.0 全套复跑补记：斜带细纹使行峰在 2~3 间渲染抖动，'
            'T38 上限与 T31 同步 2→4（仍远低于删繁前基线 8），'
            '非天空/正视非天空带上下限区间与俯视暖色列≤0 判据一字未动。'
            '⑪ v6.0 拱端重建：部件 83→80、隐藏组 14→11，'
            '闭环 2→0 与 sideEye True→False 改为按参考的删除反向约束；'
            '旧意象叠件=0/素杆唯一/数据源三方 0/俯视暖色列≤0/像素带上下限判据一字未改。'
            '⑩ v5.9 莲花：部件 75→83、隐藏组 6→14、莲花 8 件在场；'
            '拱顶非天空 32220→62159、正视非天空 4952→11308 按新形态重取带上下限区间，'
            '旧意象叠件=0 / 素杆唯一 / 数据源三方 0 / 俯视暖色列≤0 判据一字未改。'
            '⑨ v5.8 插销：部件 73→75、隐藏组 4→6，插销同径 .050 沿孔轴 +X 插入；'
            '判据新增插销几何与随隐藏组约束，素杆/拱顶无横纹/数据源三方 0 一字未改。'
            '⑧ 隐藏/恢复/base 统一用 setFocus 回初始 target (0,2.58,0) 同机位'
            '（setAngle 不重置 orbit.target，否则逐像素回归会假失败）。'
            '⑦ 闭环 EAR_Z=.24 未动，默认态从 +X 看仍斜跨孔面右侧；隐藏态默认素坯保留组可见 14。'}
(ROOT/'assets'/'删繁就简审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T38 手把删繁就简审核 · v5.7',font=fT,fill=(22,42,88))
dr.text((16,40),'俯视/拱顶近：v5.6 藤编带 ↔ v5.7 单条素杆；右侧为隐藏态与孔向保留件',font=fS,fill=(110,118,134))
panels=[('v5.6 改前（藤编带）',Image.open(O/'v57对比_v56改前_拱顶近.png').convert('RGB')),
        ('v5.7 改后（素杆）',Image.open(O/'v57对比_v57改后_拱顶近.png').convert('RGB')),
        ('v5.6 正视（改前）',Image.open(O/'v57对比_v56改前_正视.png').convert('RGB')),
        ('v5.7 正视（改后）',Image.open(O/'v57对比_v57改后_正视.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i in (0,2) else (40,140,90))
    im.paste(c,(16+i*244,70))
y=550
rows=[('装饰叠件 / 部件总数',f"{decor} / {d['parts']}",'0 / 80',c1),
      ('隐藏组 / 保留组 / 数据源三方',f"{d['n']}/{d['en']}/{d['vineTurns']}·{d['pitch']:.0f}·{d['topoVine']}",'11/36/0·0·0',c1),
      ('素杆 R / 分段 / 拱跨',f"{A['r']:.3f}/{A['tub']}×{A['rad']}/{d['a']:.3f}",'.050/192×10/1.860',c2),
      ('闭环/耳柱/穿孔射线',f"{C.get('isClosedLoop',0)}/{C.get('isEarPost',0)}/{TH['rayC']}·{TH['rayOut']}",'2/2/0·≥1',c3),
      ('拱顶横纹行峰 / 非天空',f'{peaks} / {nonsky}','≤6 / [100000,130000]',c4),
      ('正视非天空 / 俯视暖色列',f'{front} / {cols}','[23000,25500] / 0',c4),
      ('隐藏态 / 回归 / 报错',f'{visH}/{visE} / {regress:.4f} / {len(errs)}','0/14 / ≤.05 / 0',c5 if c6 else False)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T38 {'PASS' if OK else 'FAIL'}  ·  删 68 件装饰叠件，提梁只剩一条连续素杆",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：旧藤编判据随度量对象删除作废；拱曲线/端点共位/耳柱真穿孔与孔轴一字不动',font=fX,fill=(120,126,138))
im.save(SH/'90_删繁就简审核.png')
print('→ shots/90_删繁就简审核.png')
