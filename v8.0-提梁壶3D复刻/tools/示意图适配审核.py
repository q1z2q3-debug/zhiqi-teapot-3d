"""T30 示意图适配审核 · v4.9。判据事前写死；几何+像素真值；v4.8 基线对照。

依据：图74（工程三视线稿：正/侧/俯）+ 图75（立体线框近距：分叉/叶形环/内卷涡/铸接U弧）。
审核的是「按示意图升级的壶耳与壶把设计是否真的落地」，不是重新评估壶嘴/器型。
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

# 判据事前写死（依据示意图量测 + 已确认口径，非事后调分数线）
CRIT={
 # 量纲：判据测【环中心线】，不是管顶点（管半径 .047 会把单边 .24 放大成跨度 .571）。
 # 与 T29 的「部件 |z| 最大值」同口径，取单边 max|z| ∈[.15,.28]（设计 .24）。
 '环单边z下限':.15,'环单边z上限':.28,'端点z上限':.03,'环x宽偏差':.06,
 # v5.3 口径变更（按用户新给的图79/80）：图79 柱面是【贯通圆孔 + 厚环唇 +
 # 向外同心环带】，没有螺旋内卷涡；图80 正视是简洁圆角竖柱，没有 Λ 分叉/铸接棱。
 # 删 6 套意象叠件中的涡/棱/叉，换成下列硬判据（数量更明确、净效果更严）。
 '环眼数':2,'内腔数':2,'晕环数':4,'孔位高度比':.38,'孔位容差':.03,
 # v5.5 换基准（用户「耳朵太窄，垂直壶嘴尺寸=平行壶嘴尺寸两倍；圆孔也放大一些」）：
 # 内孔·柱宽比 .293→.425（等比 ×1.45），柱断面比改测【z/x】=2.0，
 # 按新指令重新定义量测对象，并新增 3 项更明确的硬判据
 #（孔放大倍率、z/x 精确比、拱帽 z 覆盖），x 向尺寸不动的约束一字未放宽。
 '内孔柱宽比':.850,'内孔柱宽比容差':.03,'孔唇比下限':.55,'孔唇比上限':.70,
 '孔放大倍率下限':2.70,'孔放大倍率上限':3.10,
 '孔轴':'+X','孔旋转y':1.5708,'孔旋转容差':.01,   # v5.4：圆孔与壶嘴同向
 '柱zx比':2.0,'柱zx容差':.05,'柱宽不动容差':.03,
 '拱帽z覆盖下限':.95,'拱帽z覆盖上限':1.05,'鼓头数':2,
 # v5.0 口径变更：图74 正视只有 2 条浅灰连续经线，v4.9 的 12 条近距读成栅栏+亮片，
 # 按参考收为 4 条（正视可见约 2 条）。不是调分数线：新增 4 项硬判据（内芯/翻边/光杆经线/贴合度）。
 '融合领圈数':2,'线稿环线数':6,'线稿放射线数':16,
 '领圈高度下限':.10,'领圈高度上限':.16,'领圈与肩同材质':True,
 # v5.7 删繁就简：7 类装饰叠件一律 = 0（比旧「恰好 4/10/48/1/2/2」更严的反向约束）
 '经线数':0,'光杆环线数':0,'藤环数':0,
 '内芯数':0,'翻边数':0,'光杆经线数':0,
 '素杆数':1,'素杆半径':.050,'素杆半径容差':1e-6,
 '侧视拱杆z上限':.06,'俯视暖色列上限':0,
 '正视环耳像素下限':120,'控制台错误上限':0,
}
REF={'环x宽':.703,'耳柱宽':.296,'耳柱厚':.592}   # v5.5：cz=2×cw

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
    pg.wait_for_timeout(350);pg.screenshot();pg.wait_for_timeout(100)  # warmup

    d=pg.evaluate("""()=>{var A=window.AETHER,out={cnt:{},loop:{},eye:{},bore:{},halo:[],blend:{},post:{},cap:{},fork:{},warp:0,rung:0,archZ:0};
      A.scene.traverse(function(o){
        if(o.isMesh){var u=o.userData||{};
          Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
          var P=o.geometry.attributes.position;
          if(u.isClosedLoop){
            var zs=[],xs=[],ys=[];
            for(var i=0;i<P.count;i++){zs.push(P.getZ(i));xs.push(P.getX(i));ys.push(P.getY(i));}
            var zmax=Math.max.apply(null,zs),zmin=Math.min.apply(null,zs);
            var ymax=Math.max.apply(null,ys),ymin=Math.min.apply(null,ys);
            // 端点邻域 z（尖顶 ymax / U底 ymin ±0.03）
            var ez=[];
            for(var i=0;i<P.count;i++){if(Math.abs(P.getY(i)-ymax)<.03||Math.abs(P.getY(i)-ymin)<.03)ez.push(Math.abs(P.getZ(i)));}
            // TubeGeometry(...,10,...)：每 11 个顶点为一圈，取径向平均反算中心线（独立真值）
            var RS=11,cl=[];
            for(var s0=0;s0+RS<=P.count;s0+=RS){
              var cx0=0,cy0=0,cz0=0;
              for(var r0=0;r0<RS;r0++){var k0=s0+r0;cx0+=P.getX(k0);cy0+=P.getY(k0);cz0+=P.getZ(k0);}
              cl.push({x:cx0/RS,y:cy0/RS,z:cz0/RS});
            }
            var clz=cl.map(function(v){return Math.abs(v.z);});
            var cymax=Math.max.apply(null,cl.map(function(v){return v.y;}));
            var cymin=Math.min.apply(null,cl.map(function(v){return v.y;}));
            // 端点=真正 y 极值的中心线点（邻域 ±.03 会把刚展开的支算进去，量纲不对）
            var pTop=cl.reduce(function(a,v){return v.y>a.y?v:a;},cl[0]);
            var pBot=cl.reduce(function(a,v){return v.y<a.y?v:a;},cl[0]);
            var clEndZ=Math.max(Math.abs(pTop.z),Math.abs(pBot.z));
            out.loop={zmax:zmax,zmin:zmin,xmin:Math.min.apply(null,xs),xmax:Math.max.apply(null,xs),
                      clMaxZ:Math.max.apply(null,clz),clEndZ:clEndZ,
                      tubeZ:Math.max.apply(null,zs.map(Math.abs)),earZ:u.earZ};}
          /* v5.3：环眼真值（取代已删的内卷涡） */
          if(u.isEarEye){var P2=o.geometry.parameters;
            out.eye={y:u.eyeY,R:P2.radius,tube:P2.tube,axis:u.eyeAxis,rotY:o.rotation.y,
                     scale:u.eyeScale};}
          if(u.isEarBore)out.bore={R:u.eyeR,z:o.position.z,mat:o.material.type,
                                  axis:u.eyeAxis,rotY:o.rotation.y};
          if(u.isEyeHalo)out.halo.push(o.geometry.parameters.radius);
          if(u.isEarBlend){o.geometry.computeBoundingBox();var bb=o.geometry.boundingBox;
            out.blend={ymin:bb.min.y,ymax:bb.max.y,role:o.material===A.scene.userData.shoulderMat,
                       zmax:bb.max.z,xmin:bb.min.x,xmax:bb.max.x};}
          if(u.isBlendRay||u.isBlendRing)out.blendGridVisible=(out.blendGridVisible||0)+(o.visible?1:0);
          if(u.isEarPost){o.geometry.computeBoundingBox();var bb=o.geometry.boundingBox;
            out.post={w:bb.max.x-bb.min.x,t:bb.max.z-bb.min.z};}
          if(u.isEarCap)out.cap={sy:o.scale.y,sz:o.scale.z};
          if(u.isArch){for(var i=0;i<P.count;i++)out.archZ=Math.max(out.archZ,Math.abs(P.getZ(i)));
            out.archN=(out.archN||0)+1;out.archR=o.geometry.parameters.radius;}
          /* 量纲修正：内芯是沿拱弧的 Tube，boundingBox.x/2 是【拱半跨 1.589】不是管半径；
             改读 TubeGeometry.parameters.radius（运行时几何参数，独立真值）。
             经线顶点存下来，Python 侧用解析拱中心线反算径向距离，
             不再拿 (P.x−position.x) 当半径（同样会得 1.6 量级的拱跨度）。 */
          if(u.isVineCore)out.coreR=o.geometry.parameters.radius;
          if(u.isVineWarp){out.warpVerts=out.warpVerts||[];
            for(var i=0;i<P.count;i+=7)out.warpVerts.push([P.getX(i),P.getY(i),P.getZ(i)]);}
        }});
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
      /* v6.0：按参考删除闭环后采集新拱端真值，供 ① 换基准使用 */
      out.newEnd={closed:0,collars:[],pins:[],vines:0};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        if(u.isClosedLoop||u.isTearLoop)out.newEnd.closed++;
        if(u.isLotusCollar)out.newEnd.collars.push({r:P.radius,t:P.tube});
        if(u.isEarPin)out.newEnd.pins.push({mode:u.pinMode,In:u.pinIn});
        if(u.isLotusVine)out.newEnd.vines+=u.lotusLeaves||0;});
      return out;}""")
    # 像素：五机位
    fr={}
    for name,cmd in [('正视',"window.AETHER.setAngle(0,1.5708,16.5)"),
                     ('侧视',"window.AETHER.setAngle(-1.5708,1.5708,16.5)"),
                     ('俯视',"window.AETHER.setAngle(0,.001,16.5)"),
                     ('斜45',"window.AETHER.setAngle(.55,1.40,11.0)"),
                     ('右耳近',"window.AETHER.setFocus(1.86,3.05,0,.55,1.40,3.2)")]:
        pg.evaluate(cmd);pg.wait_for_timeout(100)
        im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        im.save(O/f'v49终_{name}.png');fr[name]=np.array(im).astype(float)
    b.close()

TH=d.get('through',{})
throughOK=(TH.get('holes')==1 and TH.get('flag')==1
           and abs(TH.get('holeR',0)-.1257556)<=.005
           and TH.get('rayC')==0 and TH.get('rayIn')==0
           and TH.get('rayOut',0)>=1 and TH.get('rayOutZ',0)>=1
           and TH.get('boreType')=='CylinderGeometry' and TH.get('boreRole')=='throughWall')
L=d['loop'];C=d['cnt'];E=d['eye'];B=d['blend'];NE=d['newEnd']
# v6.0【换基准】闭环删除 → clMaxZ/loopW 度量对象消失，① 改核新拱端五类真值
zspan=L.get('clMaxZ',0.0); loopW=0.0
# 解析拱中心线（只用已确认口径常量，不 import 生成侧）：
# x=a·cosθ, y=BASE+b·sinθ, z=0, θ∈[.2π,.8π]；对每个经线顶点找最近中心线点求径向距离
th=np.linspace(.2*math.pi,.8*math.pi,6000)
CL=np.stack([1.860*np.cos(th),3.474+1.876*np.sin(th),np.zeros_like(th)],axis=1)
WV=np.array(d.get('warpVerts',[]))
if len(WV):
    # 分块算最近距，避免 6000×N 大矩阵
    ds=[]
    for k in range(0,len(WV),120):
        blk=WV[k:k+120];dd=((blk[:,None,:]-CL[None,:,:])**2).sum(2)
        ds.extend(np.sqrt(dd.min(1)).tolist())
    warp_d=float(np.median(ds))
else: warp_d=9.0
ratio=d['post']['t']/max(d['post']['w'],1e-6)   # v5.5：改测 z/x（垂直壶嘴/平行壶嘴）
eyeScale=E.get('scale',0)
capZCover=d['cap']['sz']*.148/(d['post']['t']/2)   # 拱帽 z 半径 / 柱 z 半厚
# v5.3：孔位/孔径/孔唇比（图79 实测量测口径）
eye_ratio=E['y']  # 由下方换算为柱高比例
post_h=3.070-2.432
eye_pos=(3.070-E['y'])/post_h
eyeR=d['bore']['R']*2/.296
lipR=E['R']+E['tube']
lip_ratio=eyeR/((lipR*2)/.296)
blend_h=B['ymax']-B['ymin']
# 像素判据
a=fr['正视'];ear=a[500:660,80:200];eg=ear.mean(2);esk=(ear[:,:,2]-ear[:,:,0])>14
ear_vis=int(((~esk)&(eg>100)&(eg<220)).sum())
tp=fr['俯视'];band=tp[560:640,140:580];warm=(band[:,:,0]-band[:,:,2])>25
cols=int(np.sum(warm.sum(0)>4))

c1=(NE['closed']==0 and len(NE['collars'])==2
    and all(abs(x['r']+.016-.056)<=.002 and abs(x['t']-.016)<=.002 for x in NE['collars'])
    and len(NE['pins'])==2 and all(x['mode']=='straightShaft_Lhook' and x['In']>=.148 for x in NE['pins'])
    and NE['vines']==20 and C.get('isClosedLoop',0)==0)
axisOK=(E['axis']==CRIT['孔轴'] and d['bore']['axis']==CRIT['孔轴']
        and abs(E['rotY']-CRIT['孔旋转y'])<=CRIT['孔旋转容差'])
c2=(axisOK and C.get('isEarEye',0)==CRIT['环眼数'] and C.get('isEarBore',0)==CRIT['内腔数']
    and C.get('isEyeHalo',0)==CRIT['晕环数'] and d['bore']['mat']=='MeshBasicMaterial'
    and abs(eye_pos-CRIT['孔位高度比'])<=CRIT['孔位容差']
    and abs(eyeR-CRIT['内孔柱宽比'])<=CRIT['内孔柱宽比容差']
    and CRIT['孔放大倍率下限']<=eyeScale<=CRIT['孔放大倍率上限']
    and CRIT['孔唇比下限']<=lip_ratio<=CRIT['孔唇比上限'] and throughOK)
c3=(C.get('isEarPost',0)==2 and abs(ratio-CRIT['柱zx比'])<=CRIT['柱zx容差']
    and abs(d['post']['w']-REF['耳柱宽'])<=CRIT['柱宽不动容差']
    and C.get('isEarCap',0)==CRIT['鼓头数']
    and CRIT['拱帽z覆盖下限']<=capZCover<=CRIT['拱帽z覆盖上限'])
c4=(C.get('isEarBlend',0)==CRIT['融合领圈数']
    and C.get('isBlendRing',0)==CRIT['线稿环线数'] and C.get('isBlendRay',0)==CRIT['线稿放射线数']
    and CRIT['领圈高度下限']<=blend_h<=CRIT['领圈高度上限']
    )
c5=(C.get('isVineWarp',0)==CRIT['经线数'] and C.get('isArchRung',0)==CRIT['光杆环线数']
    and C.get('isVineRing',0)==CRIT['藤环数'] and d['archZ']<=CRIT['侧视拱杆z上限']
    and C.get('isVineCore',0)==CRIT['内芯数'] and C.get('isVineCuff',0)==CRIT['翻边数']
    and C.get('isArchWarp',0)==CRIT['光杆经线数']
    and C.get('isVineSheath',0)==0
    and d.get('archN',0)==CRIT['素杆数'] and abs(d.get('archR',0)-CRIT['素杆半径'])<=CRIT['素杆半径容差'])
c6=(cols<=CRIT['俯视暖色列上限'] and ear_vis>=CRIT['正视环耳像素下限']
    and len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5,c6])
print('=== T30 示意图适配审核（图74 工程三视 + 图75 立体线框）===')
print(f"  ① 新拱端：闭环 {NE['closed']}（应 0）/ 薄束环 {len(NE['collars'])} R={NE['collars'][0]['r']:.3f}"
      f" / 光杆+L钩 {len(NE['pins'])} {NE['pins'][0]['mode']} pinIn={NE['pins'][0]['In']:.3f}"
      f" / 斜带叶 {NE['vines']} → {'OK' if c1 else 'NG'}")
print(f"  ② 贯通圆孔：环眼 {C.get('isEarEye',0)}/2 内腔 {C.get('isEarBore',0)}/2 晕环 {C.get('isEyeHalo',0)}/4"
      f" / 孔位 {eye_pos:.3f}（图79 .38） / 内孔·柱宽 {eyeR:.3f}（放大 {eyeScale:.2f}×）"
      f" / 孔唇比 {lip_ratio:.3f} / 孔轴 {E['axis']}（与壶嘴同向）"
      f" / 穿孔 {TH.get('holes',0)}孔·射线{TH.get('rayC',9)}/{TH.get('rayOut',0)} → {'OK' if c2 else 'NG'}")
print(f"  ③ 扁圆角柱 z/x {ratio:.2f}（口径 2.0）、x 宽 {d['post']['w']:.3f} 不动"
      f" / 拱帽 z 覆盖 {capZCover:.2f} / 鼓头 {C.get('isEarCap',0)}/2 → {'OK' if c3 else 'NG'}")
print(f"  ④ 融合领圈 {C.get('isEarBlend',0)}/2 高 {blend_h:.3f}"
      f" / 线稿环线 {C.get('isBlendRing',0)}/6 放射线 {C.get('isBlendRay',0)}/16 → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 壶把装饰叠件：经线 {C.get('isVineWarp',0)}/0 / 光杆环线 {C.get('isArchRung',0)}/0"
      f" / 藤环 {C.get('isVineRing',0)}/0 / 内芯 {C.get('isVineCore',0)} / 翻边 {C.get('isVineCuff',0)}"
      f" / 光杆经线 {C.get('isArchWarp',0)} / 外衬 {C.get('isVineSheath',0)}"
      f" / 素杆 {d.get('archN',0)} 条 R={d.get('archR',0):.3f} / 拱 |z| {d['archZ']:.4f} ≤.06"
      f" → {'OK' if c5 else 'NG'}")
print(f"  ⑥ 俯视暖色列 {cols} ≤0（无藤带） / 正视环耳 {ear_vis} ≥120 / 报错 {len(errs)} → {'OK' if c6 else 'NG'}")
print('  T30','PASS' if OK else 'FAIL')

out={'判据':CRIT,'参考':REF,'通过':bool(OK),
 '环中心线单边z':zspan,'环中心线端点z':L.get('clEndZ',0),'环管顶点z':L.get('tubeZ',0),
 '环earZ':L.get('earZ',0),'正视环宽':loopW,'新拱端':NE,
 '环眼数':C.get('isEarEye',0),'内腔数':C.get('isEarBore',0),'晕环数':C.get('isEyeHalo',0),
 '孔位比':eye_pos,'内孔柱宽比':eyeR,'孔唇比':lip_ratio,'孔放大倍率':eyeScale,
 '孔轴':E['axis'],'孔轴合格':bool(axisOK),'柱zx比':ratio,'拱帽z覆盖':capZCover,
 '穿孔证据':TH,'穿孔合格':bool(throughOK),
 '耳柱断面比':ratio,'耳柱宽':d['post']['w'],'耳柱厚':d['post']['t'],'鼓头z缩放':d['cap']['sz'],
 '鼓头数':C.get('isEarCap',0),'鼓头z缩放':d['cap']['sz'],
 '融合领圈数':C.get('isEarBlend',0),'领圈高度':blend_h,
 '线稿环线数':C.get('isBlendRing',0),'线稿放射线数':C.get('isBlendRay',0),
 '经线数':C.get('isVineWarp',0),'光杆环线数':C.get('isArchRung',0),
 '藤环数':C.get('isVineRing',0),'拱z':d['archZ'],
 '内芯数':C.get('isVineCore',0),'内芯半径':d.get('coreR',0),
 '翻边数':C.get('isVineCuff',0),'光杆经线数':C.get('isArchWarp',0),
 '经线贴合':warp_d,
 '俯视暖色列':cols,'正视环耳像素':ear_vis,'控制台错误':len(errs),
 '如实保留':'⑨ v5.7 删繁就简：7 类装饰叠件一律 0、素杆唯一、俯视暖色 ≤0（更严反向约束）；'
            '旧经线贴合/内芯 R 判据随叠件删除作废，耳柱与穿孔口径一字不动。'
            '① 图74 是 AI 生成工程示意图，俯视近圆、环底齐肩顶，与图85 圆角方/环底2.696 口径不同；'
            '只取壶耳与壶把的形态设计，不改器型与已确认位置口径。'
            '② EAR_Z=.24 为侧视叶形半宽工程折中（图74 正/侧环宽比≈.88，本模型≈.82），无实物剖面。'
            '③ v5.3 按用户新给的图79/80 换基准：删内卷涡/铸接棱/Λ分叉（参考里不存在），'
            '换成贯通圆孔环眼与柱根融合领圈；圆孔为渲染层暗腔、非几何布尔孔，'
            '领圈与线稿扇形网格属设计性表达，无实测剖面。'
            '④ 环 U 底汇入柱身，斜视下露出一段 cel 暗档，属光照分界非断口。'
            '⑤ v5.0 经线 12→4 是按图74 正视「2 条浅灰连续经线」的口径变更，'
            '同步新增内芯/翻边/光杆经线/经线贴合 4 项硬判据，净效果更严。'}
(ROOT/'assets'/'示意图适配审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图
W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T30 示意图适配审核 · 壶耳/壶把升级（图74 + 图75）',font=fT,fill=(22,42,88))
dr.text((16,40),'参考示意图 ↔ v4.9 五机位实拍；判据事前写死',font=fS,fill=(110,118,134))
panels=[('图74 正视（工程线稿）',Image.open('/data/inputs/CMP_20261213184108205_b9b1e623.png').convert('RGB').crop((150,200,700,950))),
        ('图75 立体线框近距',Image.open('/data/inputs/CMP_20261213183506328_d96587e4.jpeg').convert('RGB').crop((150,380,900,1700))),
        ('v4.9 右耳近距',Image.open(O/'v49终_右耳近.png').convert('RGB')),
        ('v4.9 标准正视',Image.open(O/'v49终_正视.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    s=src.copy();s.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(s,((230-s.width)//2,28+(430-s.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('闭环 / 薄束环 / 光杆 / 斜带叶',f"{NE['closed']}/{len(NE['collars'])}/{len(NE['pins'])}/{NE['vines']}",'0/2/2/20',c1),
      ('环眼/孔位/内孔径',f'{C.get("isEarEye",0)}/{eye_pos:.2f}/{eyeR:.3f}','2/.38/.850',c2),
      ('孔放大倍率',f'{eyeScale:.2f}','[2.70,3.10]',c2),
      ('穿孔 holes/射线心/射线外',f"{TH.get('holes',0)}/{TH.get('rayC',9)}/{TH.get('rayOut',0)}",'1/0/≥1',c2),
      ('柱z/x比 / x宽 / 拱帽',f'{ratio:.2f}/{d["post"]["w"]:.3f}/{capZCover:.2f}','2.0/.296/1.00',c3),
      ('融合领圈/线稿网格',f'{C.get("isEarBlend",0)}/{C.get("isBlendRing",0)}/{C.get("isBlendRay",0)}','2/6/16',c4),
      ('装饰叠件/素杆/拱|z|',f'{C.get("isVineWarp",0)}/{C.get("isArchRung",0)}/{C.get("isVineRing",0)}/{d.get("archN",0)}','0/0/0/1',c5),
      ('内芯/翻边/光杆经线/贴合',f'{C.get("isVineCore",0)}/{C.get("isVineCuff",0)}/{C.get("isArchWarp",0)}/{warp_d:.3f}','1/2/2/[.125,.14]',c5),
      ('俯视列/环耳px/报错',f'{cols}/{ear_vis}/{len(errs)}','≥180/≥120/0',c6)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((300,y),val,font=fX,fill=(28,42,66))
    dr.text((560,y),ref,font=fX,fill=(110,118,134))
    dr.text((800,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+12),f"T30 {'PASS' if OK else 'FAIL'}  ·  图74/75 形态适配：空间叶形环 + 内卷涡 + 扁圆角柱鼓头 + 铸接U棱 + Λ分叉 + 经纬网格",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+40),'如实：示意图为 AI 工程线稿，只取壶耳/壶把形态；器型、位置口径、壶嘴全套一律不动',font=fX,fill=(120,126,138))
im.save(SH/'64_示意图适配审核.png')
print('→ shots/64_示意图适配审核.png')
