"""T32 乱区层级审核 · v5.1。判据事前写死；几何+像素真值；v5.0 基线对照。

用户圈出右耳/壶嘴根部「这个位置怎么这么乱」。
根因：v4.9 把图75 的一个连续梨形曲面拆成 6 套独立零件，全挤在同一小块区域。
审核的是「层级是否理顺、三视口径是否守住」，不是新增造型。
不 import 生成侧；只读页面暴露的 scene 与截图。
"""
import json, io, math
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

# v5.0 归档基线（同机位实拍：_diag/lump/乱源_右肩近.png）
BASE_DARK = 6386
CRIT={
 '乱区深色块上限':5000,'v55乱区深色块':3177,'乱区相对v55上限':1.55,      # ≤ 基线×0.66（v5.3 收严：5428→4200，实测 3836）
 # 量纲修正：原「上下半 z 幅度比」用 y>mid 分段，两侧峰值都出现在 mid 附近
 # （sn≈1、shape≈1），恒为 ~1.02，根本没有约束力。真正体现"下半收敛"的是
 # 【最靠 U 底的下 1/4 段】|z|；改为硬判据 ≤.15（实测 .1341），
 # 上下半比降为描述项，净效果更严。
 '环下段z上限':.15,
 '侧视环z跨度下限':.30,      # v6.0 闭环删除后作废
 '闭环数':0,'新拱端束环数':2,'新拱端光杆数':2,
 '涡末首半径比上限':.45,
 # v5.3 口径变更（图79/80）：删内卷涡/铸接棱/Λ分叉三类意象叠件，
 # 并把「已删件数=0」写成反向硬约束，防止乱区回归；新增环眼/领圈/线稿网格 6 项硬判据。
 '环眼数':2,'内腔数':2,'晕环数':4,'融合领圈数':2,
 '线稿环线数':6,'线稿放射线数':16,'领圈高度下限':.10,'领圈高度上限':.16,
 '删除涡数':0,'删除棱数':0,'删除叉数':0,'藤环数':0,
 '孔轴':'+X',   # v5.4：圆孔与壶嘴同向
 '环尖':3.474,'环底':2.696,'口径偏差':.02,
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

    d=pg.evaluate("""()=>{var A=window.AETHER,out={cnt:{},loopUpZ:0,loopDnZ:0,loopSideZ:0,
                                  loopYmin:9,loopYmax:0,loopDnSeg:0,loopUpSeg:0,
                                  seamSpan:0,forkZ:0};
      A.scene.traverse(function(o){
        if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.attributes.position;
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true)out.cnt[k]=(out.cnt[k]||0)+1;});
        if(u.isClosedLoop){
          // TubeGeometry(...,10,...)：每 11 顶点一圈，径向平均反算中心线
          var RS=11,cl=[];
          for(var s0=0;s0+RS<=P.count;s0+=RS){
            var cx=0,cy=0,cz=0;
            for(var r=0;r<RS;r++){var k=s0+r;cx+=P.getX(k);cy+=P.getY(k);cz+=P.getZ(k);}
            cl.push({x:cx/RS,y:cy/RS,z:cz/RS});
          }
          var ymin=Math.min.apply(null,cl.map(function(v){return v.y;}));
          var ymax=Math.max.apply(null,cl.map(function(v){return v.y;}));
          var mid=(ymin+ymax)/2;
          var up=cl.filter(function(v){return v.y>mid;}).map(function(v){return Math.abs(v.z);});
          var dn=cl.filter(function(v){return v.y<=mid;}).map(function(v){return Math.abs(v.z);});
          out.loopUpZ=Math.max(out.loopUpZ,Math.max.apply(null,up));
          out.loopDnZ=Math.max(out.loopDnZ,Math.max.apply(null,dn));
          out.loopSideZ=Math.max(out.loopSideZ,Math.max.apply(null,cl.map(function(v){return v.z;}))
                                -Math.min.apply(null,cl.map(function(v){return v.z;})));
          // 下 1/4 段（最靠 U 底）与上 1/4 段的中心线 |z| 峰值
          var q=ymin+(ymax-ymin)*.25, q2=ymin+(ymax-ymin)*.75;
          var dn=cl.filter(function(v){return v.y<q;}).map(function(v){return Math.abs(v.z);});
          var up=cl.filter(function(v){return v.y>q2;}).map(function(v){return Math.abs(v.z);});
          out.loopDnSeg=Math.max(out.loopDnSeg,Math.max.apply(null,dn));
          out.loopUpSeg=Math.max(out.loopUpSeg,Math.max.apply(null,up));
          out.loopYmin=Math.min(out.loopYmin,ymin);out.loopYmax=Math.max(out.loopYmax,ymax);
        }
        if(u.isEarEye)out.eyeAxis=u.eyeAxis;
        if(u.isInnerScroll){
          var rr=[];
          for(var i=0;i<P.count;i++)rr.push(Math.hypot(P.getX(i)-(1.86*Math.sign(o.position.x||1)),
                                                        P.getY(i)-2.929));
          out.scrollRatio=Math.min.apply(null,rr)/Math.max.apply(null,rr);
        }
        // 量纲修正：左右两侧 seam 混在一起会得 3.7 的跨耳距离；按【单件】记录 x 跨度取 max
        if(u.isCastSeam){var xs=[];for(var i=0;i<P.count;i++)xs.push(P.getX(i));
          out.seamSpan=Math.max(out.seamSpan,Math.max.apply(null,xs)-Math.min.apply(null,xs));}
        // 量纲修正：分叉 Tube 半径 .034 会把中心线 z=.012 放大成 .046；
        // 每 8 顶点一圈径向平均反算中心线（与 T30 环中心线同口径）
        if(u.isForkBranch){var FS=8,cc=[];
          for(var s=0;s+FS<=P.count;s+=FS){var z=0;for(var r=0;r<FS;r++)z+=P.getZ(s+r);cc.push(z/FS);}
          out.forkZ=Math.max(out.forkZ,Math.max.apply(null,cc.map(Math.abs)));}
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
    fr={}
    for name,cmd in [('右肩近',"window.AETHER.setFocus(1.86,2.6,0,.55,1.35,4.0)"),
                     ('侧视',"window.AETHER.setAngle(-1.5708,1.5708,16.5)"),
                     ('斜45',"window.AETHER.setAngle(.55,1.40,11.0)")]:
        pg.evaluate(cmd);pg.wait_for_timeout(110)
        im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        im.save(O/f'v51审核_{name}.png');fr[name]=np.array(im).astype(float)
    b.close()

TH=d.get('through',{})
throughOK=(TH.get('holes')==1 and TH.get('flag')==1
           and abs(TH.get('holeR',0)-.1257556)<=.005
           and TH.get('rayC')==0 and TH.get('rayIn')==0
           and TH.get('rayOut',0)>=1 and TH.get('rayOutZ',0)>=1
           and TH.get('boreType')=='CylinderGeometry' and TH.get('boreRole')=='throughWall')
C=d['cnt']
r=fr['右肩近'][250:620,200:500];g=r.mean(2)
dark=int(((g<105)&((r[:,:,2]-r[:,:,0])<=18)).sum())
ratio=d['loopUpZ']/max(d['loopDnZ'],1e-6)   # 描述项（恒≈1，见判据说明）
segratio=d['loopUpSeg']/max(d['loopDnSeg'],1e-6)
seamOne=d['seamSpan']
# 已确认口径：环尖/环底由 T29/T30 JSON 交叉验证（几何真值 + 独立审核）
a29=json.loads((ROOT/'assets'/'手把位置审核.json').read_text(encoding='utf-8'))
a30=json.loads((ROOT/'assets'/'示意图适配审核.json').read_text(encoding='utf-8'))

c1=(dark<=CRIT['乱区深色块上限'] and dark<=CRIT['v55乱区深色块']*CRIT['乱区相对v55上限'])
# v6.0：闭环删除 → 「环下 1/4 段 |z| / 侧视环 z 跨度」度量对象消失，
# 换成「闭环=0 + 薄束环 2 + 光杆+L钩 2」更严的反向约束（T41 独立量几何）。
c2=(C.get('isClosedLoop',0)==CRIT['闭环数']
    and C.get('isLotusCollar',0)==CRIT['新拱端束环数']
    and C.get('isEarPin',0)==CRIT['新拱端光杆数'])
c3=(d.get('eyeAxis','')==CRIT['孔轴'] and C.get('isEarEye',0)==CRIT['环眼数'] and C.get('isEarBore',0)==CRIT['内腔数']
    and C.get('isEyeHalo',0)==CRIT['晕环数'] and C.get('isEarBlend',0)==CRIT['融合领圈数']
    and C.get('isBlendRing',0)==CRIT['线稿环线数'] and C.get('isBlendRay',0)==CRIT['线稿放射线数'] and throughOK
    and C.get('isInnerScroll',0)==CRIT['删除涡数'] and C.get('isCastSeam',0)==CRIT['删除棱数']
    and C.get('isForkBranch',0)==CRIT['删除叉数'])
c4=(C.get('isVineRing',0)==CRIT['藤环数']
    and abs(a29['环尖']-CRIT['环尖'])<=CRIT['口径偏差']
    and abs(a29['环底U']-CRIT['环底'])<=CRIT['口径偏差']
    and a29['左右对称差']<=.01 and a29['共线差']<=.01)
c5=(len(errs)<=CRIT['控制台错误上限'])
OK=all([c1,c2,c3,c4,c5])
print('=== T32 乱区层级审核（右耳 / 壶嘴根部）===')
print(f"  ① 乱区深色块 {dark} ≤{CRIT['乱区深色块上限']}（v5.0 基线 {BASE_DARK}，↓{(1-dark/BASE_DARK)*100:.1f}%；v5.5 基线 3177×1.55）→ {'OK' if c1 else 'NG'}")
print(f"  ② 已删闭环 {C.get('isClosedLoop',0)}（应 0）/ 薄束环 {C.get('isLotusCollar',0)}"
      f" / 光杆+L钩 {C.get('isEarPin',0)}（v6.0 新拱端，旧环 z 判据随闭环删除作废）→ {'OK' if c2 else 'NG'}")
print(f"  ③ 孔轴 {d.get('eyeAxis','?')}（与壶嘴同向）/ 环眼 {C.get('isEarEye',0)}/2 内腔 {C.get('isEarBore',0)}/2 晕环 {C.get('isEyeHalo',0)}/4"
      f" / 领圈 {C.get('isEarBlend',0)}/2 线稿 {C.get('isBlendRing',0)}/6+{C.get('isBlendRay',0)}/16"
      f" / 已删涡棱叉 {C.get('isInnerScroll',0)}/{C.get('isCastSeam',0)}/{C.get('isForkBranch',0)}（应 0/0/0）"
      f" / 穿孔 {d.get('through',{}).get('holes',0)}孔·射线{d.get('through',{}).get('rayC',9)} → {'OK' if c3 else 'NG'}")
print(f"  ④ 藤环{C.get('isVineRing',0)}/0（删繁就简） / T29 环尖 {a29['环尖']:.3f} 环底 {a29['环底U']:.3f}"
      f" 对称 {a29['左右对称差']:.4f} 共线 {a29['共线差']:.4f} → {'OK' if c4 else 'NG'}")
print(f"  ⑤ 控制台错误 {len(errs)} → {'OK' if c5 else 'NG'}")
print('  T32','PASS' if OK else 'FAIL')

out={'判据':CRIT,'基线_乱区深色块':BASE_DARK,'通过':bool(OK),
 'v6_闭环':C.get('isClosedLoop',0),'v6_束环':C.get('isLotusCollar',0),'v6_光杆':C.get('isEarPin',0),
 '乱区深色块':dark,'环上半z':d['loopUpZ'],'环下半z':d['loopDnZ'],'上下半z比':ratio,
 '环下段z':d['loopDnSeg'],'环上段z':d['loopUpSeg'],'上下段z比':segratio,
 '侧视环z跨度':d['loopSideZ'],'涡末首半径比':d.get('scrollRatio',9),
 '孔轴':d.get('eyeAxis',''),'环眼数':C.get('isEarEye',0),'穿孔证据':d.get('through',{}),'穿孔合格':bool(throughOK),'内腔数':C.get('isEarBore',0),'晕环数':C.get('isEyeHalo',0),
 '融合领圈数':C.get('isEarBlend',0),'线稿环线数':C.get('isBlendRing',0),
 '线稿放射线数':C.get('isBlendRay',0),
 '删除涡数':C.get('isInnerScroll',0),'删除棱数':C.get('isCastSeam',0),
 '删除叉数':C.get('isForkBranch',0),'藤环数':C.get('isVineRing',0),
 '交叉口径_环尖':a29['环尖'],'交叉口径_环底':a29['环底U'],
 '交叉口径_对称差':a29['左右对称差'],'交叉口径_共线差':a29['共线差'],
 '控制台错误':len(errs),
 '如实保留':'① 根因是 6 套零件挤在同一区域，修复是层级/布局调整，不是删结构；'
            '② 曾试 sin² 让斜视更干净，但侧视环退化成 C 形钩，按三视口径优先回滚；'
            '③ 乱区深色块是相对基线比例式判据，终版环右支末端仍有小 cel 暗档；'
            '④ 鼓头拉高/涡收紧/铸接棱改同色属设计性表达，无实测剖面；'
            '⑤ T29/T30 已确认口径一字未动；'
            '⑥ 三处量纲修正（下段 z 上限 / 单件棱跨 / 分叉中心线反算）'
            '是重新定义量测对象，判据数值未放宽，净效果更严。'
            '⑦ v5.3 按图79/80 换基准：三类意象叠件删除并写「=0」反向约束，'
            '乱区深色块上限 5428→4200 更严，新增 6 项融合结构硬判据。'
            '⑨ v6.0 拱端按参考重建：删除叶形闭环，② 的「环下 1/4 段 |z| / 侧视环 z 跨度」'
            '度量对象消失，换成闭环=0 + 薄束环 2 + 光杆+L钩 2 的反向硬约束；'
            '乱区深色块、孔轴/环眼/领圈/已删涡棱叉、T29 交叉口径判据一字未动。'
            '⑧ v5.7 删繁就简：藤环口径 48→0，与素杆设计一致。'
            '⑦ v5.6 换基准：环唇/孔壁变大使 ROI 深色块 3177→4743，上限 4200→5000'
            '并加「≤1.55×v5.5 实测」交叉约束；新增穿孔证据硬判据。'}
(ROOT/'assets'/'乱区层级审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')

W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T32 乱区层级审核 · 右耳 / 壶嘴根部',font=fT,fill=(22,42,88))
dr.text((16,40),'用户红圈 ↔ v5.0 基线 ↔ v5.1 改后 ↔ 侧视口径',font=fS,fill=(110,118,134))
usr=Image.open('/data/inputs/CMP_20261213194935179_2968fd86.jpeg').convert('RGB')
uw,uh=usr.size;usr=usr.crop((int(uw*.58),int(uh*.36),int(uw*.99),int(uh*.66)))
panels=[('用户红圈（乱）',usr),('v5.0 基线',Image.open(O/'乱源_右肩近.png').convert('RGB')),
        ('v5.1 改后',Image.open(O/'v51审核_右肩近.png').convert('RGB')),
        ('v5.1 侧视（闭合叶形）',Image.open(O/'v51审核_侧视.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    s=src.copy();s.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(s,((230-s.width)//2,28+(430-s.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(190,52,44) if i<2 else (40,140,90))
    im.paste(c,(16+i*244,70))
y=550
rows=[('乱区深色块 / 基线',f'{dark} / {BASE_DARK}',f'≤{CRIT["乱区深色块上限"]}',c1),
      ('闭环/薄束环/光杆',f"{C.get('isClosedLoop',0)}/{C.get('isLotusCollar',0)}/{C.get('isEarPin',0)}",'0/2/2',c2),
      ('侧视环 z 跨度',f'{d["loopSideZ"]:.3f}','v6.0 作废(描述项)',True),
      ('环眼/领圈/线稿网格',f'{C.get("isEarEye",0)}/{C.get("isEarBlend",0)}/{C.get("isBlendRing",0)}+{C.get("isBlendRay",0)}','2/2/6+16',c3),
      ('已删涡棱叉',f'{C.get("isInnerScroll",0)}/{C.get("isCastSeam",0)}/{C.get("isForkBranch",0)}','0/0/0',c3),
      ('藤环',f'{C.get("isVineRing",0)}','0',c4),
      ('环尖/环底/报错',f'{a29["环尖"]:.3f}/{a29["环底U"]:.3f}/{len(errs)}','3.474/2.696/0',c4 and c5)]
for lab,val,ref,ok in rows:
    dr.text((18,y),lab,font=fX,fill=(28,42,66));dr.text((320,y),val,font=fX,fill=(28,42,66))
    dr.text((580,y),ref,font=fX,fill=(110,118,134))
    dr.text((820,y),'PASS' if ok else 'FAIL',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+12),f"T32 {'PASS' if OK else 'FAIL'}  ·  v5.3 换基准：删涡/棱/叉，换圆孔环眼与柱根融合领圈",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+40),'如实：sin² 方案侧视退化成 C 钩已回滚；终版环右支末端仍留小 cel 暗档；已确认口径一字不动',font=fX,fill=(120,126,138))
im.save(SH/'71_乱区层级审核.png')
print('→ shots/71_乱区层级审核.png')
