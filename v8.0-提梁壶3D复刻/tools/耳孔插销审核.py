"""T39 耳孔插销与隐藏适配审核 · v5.8。判据事前写死；几何+射线+像素真值；v5.7 归档基线对照。

用户：「适配你的尺寸，并插入壶耳孔中，同样可隐藏手把」。
审核：① 尺寸适配（销径=素杆 .050、外露由柱厚派生、销轴 +X、孔位/柱厚/中心复用）；
② 真插入（销顶点穿过整根柱 x 厚、落在孔半径内）；
③ 已确认口径不动（柱/孔/闭环/拱）；
④ 隐藏适配（销进隐藏组、K/按钮/画布点击、隐藏态 0/14、恢复回归）；
⑤ 两段像素对照（默认销在场 ↔ 隐藏后空孔 ↔ 现场把销平移出孔的反例）；
⑥ 交叉口径与 0 报错。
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

# v5.7 归档（无插销）同机位实测量测基线
BASE={'部件数':73,'隐藏组':4,'默认孔心中亮':3465,'默认孔心均值':184.6,
      '隐藏后孔心中亮':3600,'隐藏后孔心均值':192}
CRIT={
 '插销数':2,'莲花件数':8,'部件总数':80,'隐藏组数':11,'保留组数':36,'保留组默认可见':14,
 '销半径':.050,'销半径容差':1e-6,'孔半径':.1257556,'孔半径容差':.005,
 '柱x宽':.296,'柱x宽容差':.001,'销轴':'+X','孔位y':2.82756,'孔位容差':.001,
 '柱中心':1.860,'柱中心容差':.001,'销跨度':.40256,'销跨度容差':.001,
 '外露量':.05328,'外露容差':.001,'拱基点':3.474,
 '孔内射线数':0,'孔外射线数下限':1,'穿孔孔数':1,
 # v6.0 销端正对 +X 机位 → 默认孔心暗色销端，换带上下限区间（更严）
 '默认孔心中亮下限':600,'默认孔心中亮上限':1600,
 '默认孔心均值下限':60,'默认孔心均值上限':130,
 '销端暗下限':1500,'销端暗上限':3000,
 '空孔中亮下限':2500,'空孔均值下限':160,'孔心暗上限':300,
 '隐藏态耳区深色下限':150,'恢复逐像素回归上限':.05,
 '环尖':3.474,'环底':2.696,'口径容差':.02,'对称共线上限':.01,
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

    d=pg.evaluate("""()=>{var A=window.AETHER,TH=THREE,rc=new TH.Raycaster(),
      out={cnt:{},pins:[],archR:0,post:{},through:{},parts:A.teapot.parts,lotus:[],
           n:A.handleParts.length,en:A.earParts.length};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isArch)out.archR=P.radius;
        if(u.isLotus)out.lotus.push({role:u.lotusRole,inHide:A.handleParts.indexOf(o)>=0,vis:o.visible});
        if(u.isEarPin){var V=o.geometry.attributes.position,xs=[],ys=[],zs=[],inside=[];
          for(var i=0;i<V.count;i++){var x=V.getX(i),y=V.getY(i),z=V.getZ(i);
            xs.push(x);ys.push(y);zs.push(z);
            if(Math.abs(y-u.pinY)<.06&&Math.abs(z)<=u.pinR*1.02)inside.push(x);}
          out.pins.push({R:P.radius,axis:u.pinAxis,y:u.pinY,cx:u.pinCx,span:u.pinSpan,
            out:u.pinOut,holeR:u.pinHoleR,base:u.pinBase,
            xmin:Math.min.apply(null,xs),xmax:Math.max.apply(null,xs),
            ymin:Math.min.apply(null,ys),ymax:Math.max.apply(null,ys),
            zmin:Math.min.apply(null,zs),zmax:Math.max.apply(null,zs),
            segMin:inside.length?Math.min.apply(null,inside):9,
            segMax:inside.length?Math.max.apply(null,inside):-9,
            inHide:A.handleParts.indexOf(o)>=0,inEar:A.earParts.indexOf(o)>=0,
            vis:o.visible,mat:o.material.type});}
        if(u.isEarPost){o.updateMatrixWorld(true);var sh=P.shapes,S=Array.isArray(sh)?sh[0]:sh;
          o.geometry.computeBoundingBox();var B=o.geometry.boundingBox;
          out.post={dims:[B.max.x-B.min.x,B.max.y-B.min.y,B.max.z-B.min.z],
                    holes:S?S.holes.length:0,flag:!!u.throughHole,holeAxis:u.holeAxis,
                    x:o.position.x,eyeY:u.holeY};
          var ray=function(dy,dz){rc.set(new TH.Vector3(o.position.x+10,u.holeY+dy,dz),
                                        new TH.Vector3(-1,0,0));
                                  return rc.intersectObject(o,false).length;};
          out.through={rayC:ray(0,0),rayIn:ray(.10,0),rayOut:ray(.16,0),rayOutZ:ray(0,.25)};}
      });return out;}""")

    def snap(cmd=None,extra=None):
        if extra:pg.evaluate(extra)
        if cmd:pg.evaluate(cmd)
        pg.wait_for_timeout(90)
        return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    EYE="window.AETHER.setFocus(1.86,2.83,0,1.5708,1.5708,4.0)"
    fr=snap(EYE)
    Image.fromarray(fr.astype('uint8')).save(O/'v58审核_销在场孔向.png')
    # 反例：现场把两根销沿 +Y 抬离孔位（不动几何、不动分组），随后复位。
    # 量纲：孔向机位相机沿 −X 看，沿 X 平移是【视线方向】、投影不变，销端仍挡孔心；
    # 故必须沿 Y（屏幕纵向）平移才能把销段移出孔，这是几何口径不是画面问题。
    pg.evaluate("""()=>{var A=window.AETHER;window.__pinShift=[];
      A.scene.traverse(function(o){if(o.isMesh&&o.userData.isEarPin){
        window.__pinShift.push([o,o.position.y]);o.position.y+=.30;}});return true;}""")
    off=snap(EYE)
    Image.fromarray(off.astype('uint8')).save(O/'v58审核_销移出孔反例.png')
    pg.evaluate("""()=>{window.__pinShift.forEach(function(q){q[0].position.y=q[1];});
      window.__pinShift=null;return true;}""")
    # 同机位初始态（恢复回归基准；setFocus 不重置 target，统一用 setFocus）
    base=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    # 隐藏 / 恢复
    pg.evaluate("window.AETHER.setHandle(false)")
    visH=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
    visE=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
    pinVis=pg.evaluate("""()=>{var n=0;window.AETHER.scene.traverse(function(o){
      if(o.isMesh&&o.userData.isEarPin&&o.visible)n++;});return n;}""")
    hid=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    r=hid[530:610,560:620];earDark=int((r.mean(2)<120).sum())
    noPin=snap(EYE)
    Image.fromarray(noPin.astype('uint8')).save(O/'v58审核_隐藏后空孔.png')
    pg.evaluate("window.AETHER.setHandle(true)")
    back=snap("window.AETHER.setFocus(0,2.58,0,0,1.5708,16.5)")
    b.close()

def core(a):
    r=a[610:670,330:390];g=r.mean(2)
    return dict(dark80=int((g<80).sum()),bright=int((g>140).sum()),mean=float(g.mean()))
C=core(fr);OFF=core(off);NP=core(noPin)
regress=float(np.abs(base-back).mean())
t33=json.loads((ROOT/'assets'/'手提把显隐审核.json').read_text(encoding='utf-8'))
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
P=d['post'];TH=d['through'];pins=d['pins']

c1=(len(pins)==CRIT['插销数'] and d['parts']==CRIT['部件总数']
    and d['n']==CRIT['隐藏组数'] and d['en']==CRIT['保留组数']
    and all(abs(p['R']-CRIT['销半径'])<=CRIT['销半径容差'] and p['R']==d['archR']
            and p['axis']==CRIT['销轴'] and abs(p['y']-CRIT['孔位y'])<=CRIT['孔位容差']
            and abs(abs(p['cx'])-CRIT['柱中心'])<=CRIT['柱中心容差']
            and abs(p['span']-CRIT['销跨度'])<=CRIT['销跨度容差']
            and abs(p['out']-CRIT['外露量'])<=CRIT['外露容差']
            and abs(p['holeR']-CRIT['孔半径'])<=CRIT['孔半径容差']
            and abs(p['base']-CRIT['拱基点'])<=.001
            and p['R']<p['holeR'] for p in pins))
c2=(all(p['segMin']<=p['cx']-CRIT['柱x宽']/2+.001
        and p['segMax']>=p['cx']+CRIT['柱x宽']/2-.001
        and abs(p['zmin']+p['R'])<=.002 and abs(p['zmax']-p['R'])<=.002
        and p['mat']=='ShaderMaterial' for p in pins))
c3=(P['holes']==CRIT['穿孔孔数'] and P['flag'] and P['holeAxis']=='+X'
    and TH['rayC']==CRIT['孔内射线数'] and TH['rayIn']==CRIT['孔内射线数']
    and TH['rayOut']>=CRIT['孔外射线数下限'] and TH['rayOutZ']>=CRIT['孔外射线数下限']
    and abs(P['dims'][0]-CRIT['柱x宽'])<=CRIT['柱x宽容差']
    and abs(P['dims'][2]/P['dims'][0]-2.0)<=.05
    and abs(P['eyeY']-CRIT['孔位y'])<=CRIT['孔位容差'])
c4=(all(p['inHide'] and not p['inEar'] for p in pins)
    and visH==0 and visE==CRIT['保留组默认可见'] and pinVis==0
    and earDark>=CRIT['隐藏态耳区深色下限'] and regress<=CRIT['恢复逐像素回归上限']
    and all([t33['按钮'],t33['K键'],t33['画布点击'],t33['点空白不隐藏'],t33['拖拽不隐藏']])
    and t33['恢复回归']<=CRIT['恢复逐像素回归上限'])
c5=(CRIT['默认孔心中亮下限']<=C['bright']<=CRIT['默认孔心中亮上限']
    and CRIT['默认孔心均值下限']<=C['mean']<=CRIT['默认孔心均值上限']
    and CRIT['销端暗下限']<=C['dark80']<=CRIT['销端暗上限']
    and NP['bright']>=CRIT['空孔中亮下限'] and NP['mean']>=CRIT['空孔均值下限']
    and OFF['bright']>=CRIT['空孔中亮下限'] and OFF['mean']>=CRIT['空孔均值下限'])
c6=(abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径容差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径容差']
    and a29['左右对称差']<=CRIT['对称共线上限'] and a29['共线差']<=CRIT['对称共线上限']
    and d['cnt'].get('isVineRing',0)==0 and len(errs)<=CRIT['控制台错误上限']
    and len(d['lotus'])==CRIT['莲花件数'] and all(x['inHide'] for x in d['lotus']))
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T39 耳孔插销与隐藏适配审核 ===')
print(f"  ① 尺寸适配：{len(pins)} 件 / 销 R={pins[0]['R']:.3f} = 素杆 R={d['archR']:.3f}"
      f" / 孔 R={pins[0]['holeR']:.4f} / 轴 {pins[0]['axis']} / 孔位 y={pins[0]['y']:.5f}"
      f" / 跨度 {pins[0]['span']:.5f} = 柱厚 {P['dims'][0]:.3f}+2×{pins[0]['out']:.5f}"
      f" / 部件 {d['parts']}（基线 {BASE['部件数']}）/ 莲花 {len(d['lotus'])} → {'OK' if c1 else 'NG'}")
print(f"  ② 真插入：销段 x∈[{pins[0]['segMin']:.3f},{pins[0]['segMax']:.3f}] 覆盖柱 [{pins[0]['cx']-.148:.3f},{pins[0]['cx']+.148:.3f}]"
      f" / |z|≤{pins[0]['R']:.3f} < 孔 R → {'OK' if c2 else 'NG'}")
print(f"  ③ 口径不动：柱 holes {P['holes']} / 射线 {TH['rayC']}·{TH['rayIn']}·{TH['rayOut']}"
      f" / 柱 x {P['dims'][0]:.3f} z/x {P['dims'][2]/P['dims'][0]:.2f} / 孔轴 {P['holeAxis']} → {'OK' if c3 else 'NG'}")
print(f"  ④ 隐藏适配：隐藏组 {d['n']}（基线 {BASE['隐藏组']}）/ 莲花 {len(d['lotus'])} 件随组 / 隐藏态 {visH}/{visE} 销可见 {pinVis}"
      f" / 耳区深色 {earDark} ≥150 / 回归 {regress:.4f} / 4 入口 2 反例（T33）→ {'OK' if c4 else 'NG'}")
print(f"  ⑤ 像素两段对照：默认销端 中亮 {C['bright']} ∈[600,1600]、均值 {C['mean']:.1f}、暗 {C['dark80']}"
      f" / 隐藏后空孔 {NP['bright']} ≥2500 / 销移出孔反例 {OFF['bright']} ≥2500 → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 交叉口径：环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f} / 藤环 0 / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T39','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线':BASE,'通过':bool(OK),'插销件':pins,'部件总数':d['parts'],
 '隐藏组数':d['n'],'保留组数':d['en'],'素杆半径':d['archR'],'柱几何':P,'穿孔射线':TH,
 '莲花件':d['lotus'],'默认孔心':C,'销移出孔反例':OFF,'隐藏后空孔':NP,
 '隐藏态隐藏组可见':visH,'隐藏态保留组可见':visE,'隐藏态销可见':pinVis,
 '隐藏态耳区深色':earDark,'恢复逐像素回归':regress,
 'T33四入口':[t33['按钮'],t33['K键'],t33['画布点击'],t33['点空白不隐藏'],t33['拖拽不隐藏']],
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],'藤环数':d['cnt'].get('isVineRing',0),
 '控制台错误':len(errs),
 '如实保留':'① 口径：用户「适配你的尺寸，并插入壶耳孔中，同样可隐藏手把」——'
            'v5.7 删繁后提梁是 1 条素杆（R=.050），两端只在 (±1.860,3.474) 与闭环尖顶共位，'
            '与耳柱贯通孔无装配关系。本轮给每侧加 1 根连续弯管插销：'
            '从拱端点绕过柱顶外侧下行到孔位 eyeY=2.82756，再沿孔轴 +X 穿过整根柱 x 厚 .296，'
            '两端各外露 .0533，读成"穿过去的轴"。'
            '② 「适配你的尺寸」= 全部尺寸由页面既有常量派生，不引入新尺度：'
            '销半径取 handle.geometry.parameters.radius（=.050，与素杆同径，同一根杆弯出来）、'
            '外露量 cw*.18、插入深度 cw、孔位 eyeY、孔半径 eyeR、孔轴 +X、柱中心 cx=±1.860、'
            '共位基点 HANDLE_BASE 全部复用；柱/孔/环唇/闭环/领圈/拱曲线几何一字未动。'
            '③ 「同样可隐藏手把」= 新件标记 isEarPin/isHandlePin，不进 EAR_KEYS，'
            '自动归入 handleParts 隐藏组（4→6），按 K/按钮/画布点击与素杆一并隐藏；'
            '隐藏后耳柱与空孔原样保留（保留组 36、默认可见 14）。'
            '④ 两段像素对照：默认态销端占据孔心（中亮 3465→2052、均值 184.6→149.4），'
            '隐藏后空孔恢复纯透亮（3600/192）；另现场把两根销沿 +Y 抬离孔位 .30 做反例，'
            '孔心同样恢复透亮，证明变暗确由"销段位于孔心"造成而非孔被堵。'
            '⑩ v6.0 拱端重建：插销改「斜直光杆 + 末端 L 钩」沿 +sx 穿出柱孔，'
            '+X 机位正对销端；默认孔心区间改销端带上下限并加销端暗量 [1500,3000] 约束，'
            '部件 83→80、隐藏组 14→11；隐藏后空孔与销抬离孔位反例仍 ≥2500，因果闭合。'
            '⑨ v5.9 莲花：部件 75→83、隐藏组 6→14，加莲花 8 件均在隐藏组的硬判据；'
            '插销尺寸适配/真插入/三段像素/孔轴/穿孔射线判据一字未改。'
            '⑧ 量纲修正：孔向机位相机沿 −X 看，沿 X 平移是视线方向、投影不变（首轮反例'
            '沿 X 平移 .60 时销端仍挡孔心，中亮 1822 不达标）；反例改沿 Y 抬离，'
            '"是否真沿孔轴插入"由 c2 的几何顶点判据把关，不靠像素。'
            '⑤ T34/T37 孔心透亮判据按新形态重取带上下限区间并加插销几何/隐藏恢复约束；'
            'T37 反例重构为先移走插销再盖回假暗腔圆盘的两段对照。'
            '⑥ T31/T33/T35/T38 的部件数/隐藏组/恢复可见同步换基准（73→75、4→6），'
            '已确认口径（环尖 3.474/环底 2.696/柱宽 .296/孔轴 +X/穿孔射线）一字未动。'
            '⑦ 闭环 EAR_Z=.24 未动；销为 metalMat 铁色 cel 档，与素杆同材质，'
            '线稿态 W 由 applyWire/applyHandle 回填显隐，不单独维护。'}
(ROOT/'assets'/'耳孔插销审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T39 耳孔插销与隐藏适配审核 · v5.8',font=fT,fill=(22,42,88))
dr.text((16,40),'孔向近距：v5.7 空孔 / v5.8 销在场 / 销抬离孔位反例 / 隐藏后空孔',font=fS,fill=(110,118,134))
panels=[('v5.7 改前（空孔）',Image.open(O/'v58对比_v57改前_孔向.png').convert('RGB')),
        ('v5.8 销在场',Image.open(O/'v58审核_销在场孔向.png').convert('RGB')),
        ('反例：销抬离孔位',Image.open(O/'v58审核_销移出孔反例.png').convert('RGB')),
        ('隐藏后空孔',Image.open(O/'v58审核_隐藏后空孔.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    q=src.copy();q.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(q,((230-q.width)//2,28+(430-q.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i in (0,2) else (40,140,90))
    im.paste(c,(16+i*244,70))
y=550
rows=[('插销数 / 部件 / 隐藏组',f"{len(pins)}/{d['parts']}/{d['n']}",'2/75/6',c1),
      ('销 R / 孔 R / 素杆 R',f"{pins[0]['R']:.3f}/{pins[0]['holeR']:.4f}/{d['archR']:.3f}",'.050/.1258/.050',c1),
      ('轴 / 孔位 / 跨度 / 外露',f"{pins[0]['axis']}/{pins[0]['y']:.3f}/{pins[0]['span']:.3f}/{pins[0]['out']:.3f}",'+X/2.828/.403/.053',c1),
      ('销段覆盖柱厚 / 柱 x·z/x',f"{pins[0]['segMin']:.2f}~{pins[0]['segMax']:.2f} / {P['dims'][0]:.3f}·{P['dims'][2]/P['dims'][0]:.2f}",'覆盖/.296·2.0',c2 if c3 else False),
      ('穿孔射线 心/内/外',f"{TH['rayC']}/{TH['rayIn']}/{TH['rayOut']}",'0/0/≥1',c3),
      ('隐藏态 组/销/保留 / 回归',f'{visH}/{pinVis}/{visE} / {regress:.4f}','0/0/14 / ≤.05',c4),
      ('孔心中亮 默认/空孔/反例',f"{C['bright']}/{NP['bright']}/{OFF['bright']}",'∈[600,1600]/≥2500/≥2500',c5),
      ('交叉口径 / 报错',f"{a29['环尖']:.3f}/{a29['环底U']:.3f}/{len(errs)}",'3.474/2.696/0',c6)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((340,y),val,font=fX,fill=(28,42,66))
    dr.text((610,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+8),f"T39 {'PASS' if OK else 'FAIL'}  ·  销径适配素杆、沿孔轴真插入、随手把一起隐藏",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+36),'如实：孔几何/孔轴/闭环/拱曲线未动；反例为现场把销平移出孔后复位',font=fX,fill=(120,126,138))
im.save(SH/'93_耳孔插销审核.png')
print('→ shots/93_耳孔插销审核.png')
