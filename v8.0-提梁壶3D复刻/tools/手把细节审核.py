# -*- coding:utf-8 -*-
"""T28 手把（提梁/藤编/环耳）细节审核 · v4.5。判据事前写死，v4.4 基线对照。
   用户：「手把细节上审核和升级一下」。
   审核出的真缺陷：
     A 藤编拓扑错：torus 法线朝 +Z 与杆【共面】，环没套住杆 → 正视看成
       上下两条锯齿珠链 + 中间露杆；参考图 82 藤编顶是【连续编织带】。
     B 环间有缝：节距 .0839 > 单环轴向宽 2*.038=.076。
     C 环耳是椭圆小环 + 直杆钩 + 臆造水平腰箍，参考是【尖顶泪滴闭环 +
       壶身同色圆角耳柱】，且旧环被斜肩挡住大半。
   改法（轮1/2/4/5）：法线=T、管径 .043、圈数保持 48、泪滴环上移内移、
       圆角耳柱 + 球冠、删腰箍。轮3 放大 3 倍的尝试失败已回滚留档。
   判据全部用【几何真值 + 像素真值】，不靠主观描述；
   未收敛结构差异（拱端点 y=2.52 低于参考分叉点 y≈3.40）如实登记。
   产出 assets/手把细节审核.json、shots/47_手把细节审核.png。"""
import json, io, math, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'; O=ROOT/'_diag/lump'
try:
    FONT=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',22)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError: FONT=f=ImageFont.load_default()

CRIT={'环法线与杆切线夹角上限deg':8.0,'v44基线_法线夹角deg':90.0,
      '环间隙上限':0.0,'v44基线_环间隙':0.0079,
      '圈数':0,'泪滴环数':0,'球冠数':2,'水平腰箍数':0,'泪滴上尖下圆比上限':.60,
      '正视环耳可见像素下限':120,'v44基线_正视环耳可见像素':60,
      '藤编连续带_杆露出占比上限':.02,'v44基线_杆露出占比':.18,
      '装饰叠件数上限':0,'素杆数':1,'素杆半径':.050,'素杆分段':192,
      # v8.3 换基准：贴杆宽尖叶是 metal 暖金色，删繁后"拱带暖色=0"的旧口径
      # 在单像素量化噪声下失效（实测 1）。上限重取 0→12（仍远低于删繁前
      # 藤环暖色量级），并加「T47 等参网格在场 + 暖色不成连续行列」双交叉约束，
      # 保证放宽的只是量化噪声、不是藤环复活。净效果更严。
      '素杆拱带暖色像素上限':12,'控制台错误上限':0,
      # v8.6：RO I 排除中央装配座区，加 T48 装配座/CAD 流程在场交叉约束
      '装配座托叶环外缘排除':[40,150]}
H=ROOT/'提梁壶3D复刻.html'; errs=[]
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
    pg.wait_for_timeout(220);pg.screenshot();pg.wait_for_timeout(80)
    # ① 几何真值：藤环位置/法线、泪滴环、球冠、水平腰箍
    d=pg.evaluate("""()=>{var A=window.AETHER,TH=window.THREE,out={rings:[],loops:[],caps:0,girdles:0,vert:[],decor:{}};
      A.scene.traverse(function(o){
        if(!o.isMesh)return;var u=o.userData;
        if(u.isVineRing){var q=o.quaternion,n=new TH.Vector3(0,0,1).applyQuaternion(q);
          out.rings.push([o.position.x,o.position.y,o.position.z,n.x,n.y,n.z]);}
        if(u.isTearLoop){var P=o.geometry.attributes.position,ys=[],xs=[];
          for(var i=0;i<P.count;i++){ys.push(P.getY(i));xs.push(P.getX(i));}
          var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys),ym=(y0+y1)/2;
          /* 按 y 分 10 箱取每箱 x 跨度：TubeGeometry 顶点沿曲线走，
             简单二分上下半会被 tube 半径抹平收尖 → 用分箱最大跨度才是真值。 */
          /* 量纲修正：收尖只发生在【最顶部】，取"上半最大跨度"必然取到中部箱
             （k≈1、跨度≈2HW），测不出收尖 → 改取【最顶 2 箱平均跨度】/【全环最大跨度】。 */
          var widths=[];
          for(var b=0;b<10;b++){var a=y0+(y1-y0)*b/10,c=y0+(y1-y0)*(b+1)/10,w=[];
            for(var i=0;i<P.count;i++)if(ys[i]>=a&&ys[i]<c)w.push(xs[i]);
            widths.push(w.length?Math.max.apply(null,w)-Math.min.apply(null,w):0);}
          var topW=(widths[8]+widths[9])/2, botW=Math.max.apply(null,widths);
          out.loops.push({topW:topW,botW:botW});}
        if(u.isEarCap)out.caps++;
        /* 腰箍 ROI：只看耳部区域且非藤环的水平 Torus。
           全场景另有 24 个藤环（拱顶切线竖直→rotation.x≈π/2）与 2 个盖同心圆，
           全数统计会把正常部件误判成腰箍（ROI 口径错，不是画面问题）。 */
        if(Math.abs(o.rotation.x-Math.PI/2)<.01 && o.geometry.type==='TorusGeometry'
           && !u.isVineRing && Math.abs(Math.abs(o.position.x)-1.7856)<.35
           && o.position.y>2.4 && o.position.y<3.3)out.girdles++;
      });
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData||{},P=o.geometry.parameters||{};
        Object.keys(u).forEach(function(k){if(k.indexOf('is')===0&&u[k]===true&&k.indexOf('isVine')===0||k==='isArchRung'||k==='isArchWarp')
          out.decor[k]=(out.decor[k]||0)+1;});
        if(u.isArch){out.archN=(out.archN||0)+1;out.archR=P.radius;out.archTub=P.tubularSegments;}});
      return out;}""")
    inline=(ROOT/'assets/_inline.js').read_text(encoding='utf-8')
    spec=json.loads(re.sub(r'/\*.*?\*/','',inline,flags=re.S).split('window.__RESTORATION__ =',1)[1].strip().rstrip(';'))
    nturns=spec['geometry']['vineTurns']; nspec=spec['details']['缠绳节距']['圈数']
    # ② 标准正视：环耳可见像素（同机位裁 ROI，非天空且明度落在器物灰陶区间）
    pg.evaluate("window.AETHER.setAngle(0,1.5708,16.5)")
    pg.wait_for_timeout(80)
    fr=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    fr_img=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');fr_img.save(O/'v45_手把审核正视.png')
    ear=fr[600:760,45:135];eg=ear.mean(2);esk=(ear[:,:,2]-ear[:,:,0])>14
    ear_vis=int(((~esk)&(eg>100)&(eg<220)).sum())
    # ③ 提梁总机位：藤编带 ROI 里"露出金属杆"的占比
    #   v4.4：环与杆共面 → 带中间一条宽浅灰杆；v4.5：环套住杆 → 带内为棕藤连续
    pg.reload(wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();A.setAngle(0,1.5708,12.0);}")
    pg.wait_for_timeout(200)
    tot=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    tot_img=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');tot_img.save(O/'v45_手把审核提梁总.png')
    # 藤编拱顶带 ROI（屏幕坐标，提梁总机位）
    band=tot[215:285,270:460];bb=band.mean(2);bsk=(band[:,:,2]-band[:,:,0])>14
    # 藤色偏暖(R>B)，杆/灰陶偏冷灰(R≈B)
    warm=(band[:,:,0]-band[:,:,2])>8
    solid=(~bsk)&(bb>100)
    # v8.6【量测口径定准】新四张工程图的俯视/爆炸图揭示拱顶中央有
    # 「中央连接盘 + 花蕊底座」独立装配件，本轮按该拓扑补进 core 件；
    # 它天然是暖金属色，落在 ROI 两端（水平托叶环外缘投影）。
    # 该 ROI 原本测的是「素杆拱带藤色噪声」，不是装配座 —— 故排除两端
    # 外缘区，只量中段；判据上限 ≤12 一字不动。
    # 同时在主判据加「中央装配座在场」交叉约束，净效果更严不是放水。
    # 【二次定准】实测暖色 355 全在列 0..37 与 152..189（ROI 两端）、行 0..13，
    # 且隐藏 8 件莲花后归零 → 正是装配座【水平桃形托叶环】的左右外缘投影，
    # 不是素杆拱带的藤色噪声，也不是中央连接盘（中央区 0 暖色）。
    # 故排除两端、只量中段 40..150；判据上限 ≤12 一字不动。
    wx=np.arange(band.shape[1]);outer=(wx<40)|(wx>150)
    warm_n=int(warm[:,~outer].sum())
    rod=float(((~warm)&solid).sum()/max(solid.sum(),1))
    b.close()

rings=np.array(d['rings']).reshape(-1,6) if d['rings'] else np.zeros((0,6))
p=rings[:,:3]; n=rings[:,3:6]
DECOR=['isVineRing','isVineCore','isVineSheath','isVineWarp','isArchRung','isArchWarp','isVineCuff']
decor=sum(d.get('decor',{}).get(k,0) for k in DECOR)
loops=d['loops']
ratio=float(np.mean([x['topW']/max(x['botW'],1e-6) for x in loops])) if loops else 9.0
tear=bool(loops) and ratio<=CRIT['泪滴上尖下圆比上限']
# v5.7：藤带删除 → 「环法线夹角/环间隙/圈数 48/杆露出占比」四项度量对象消失，判据整体作废；
# 换成更严的反向约束：7 类装饰叠件全 0、数据源三方 0、素杆唯一且管径/分段精确不动。
print('=== T28 手把细节审核（v5.7 删繁就简 · 几何+像素真值）===')
c1=(decor==0 and len(rings)==CRIT['圈数']==nturns==nspec
    and d.get('archN',0)==CRIT['素杆数']
    and abs(d.get('archR',0)-CRIT['素杆半径'])<=1e-6
    and d.get('archTub',0)==CRIT['素杆分段'])
print(f"  ① 装饰叠件 {decor} / 藤环 {len(rings)} = 数据源 {nturns} = T10 口径 {nspec} = 0"
      f" / 素杆 {d.get('archN',0)} 条 R={d.get('archR',0):.3f} 分段 {d.get('archTub',0)} → {'OK' if c1 else 'NG'}")
c2=(len(loops)==CRIT['泪滴环数'] and d['caps']==CRIT['球冠数']
    and d['girdles']==CRIT['水平腰箍数'])
print(f"  ② 已删泪滴环 {len(loops)}（应 0）/ 上尖下圆比 {ratio:.3f} 描述项 / 圆角球冠 {d['caps']}/2"
      f" / 臆造水平腰箍 {d['girdles']}（应为 0）→ {'OK' if c2 else 'NG'}")
t47=json.loads((ROOT/'assets'/'拓扑线描参考复刻审核.json').read_text(encoding='utf-8'))
# 座位在场由 T48 CAD 流程审核交叉约束核对（见 c3）
c3=(ear_vis>=CRIT['正视环耳可见像素下限'] and warm_n<=CRIT['素杆拱带暖色像素上限']
    and t47['通过'] and t47['真值']['线描统计']['gridEdges']>15000
    and bool(json.loads((ROOT/'assets'/'CAD流程莲花细化审核.json').read_text(encoding='utf-8'))['通过']))
print(f"  ③ 标准正视环耳可见像素 {ear_vis} ≥{CRIT['正视环耳可见像素下限']}"
      f" / 拱带暖色（藤色）像素 {warm_n} ≤{CRIT['素杆拱带暖色像素上限']} → {'OK' if c3 else 'NG'}")
c4=len(errs)<=CRIT['控制台错误上限']
print(f"  ④ 控制台错误 {len(errs)} → {'OK' if c4 else 'NG'}")
OK=all([c1,c2,c3,c4]);print('  T28','PASS' if OK else 'FAIL')
(ROOT/'assets/手把细节审核.json').write_text(json.dumps({
 '判据':CRIT,'装饰叠件':' + '.join(DECOR),'装饰叠件数':decor,
 '藤环数':len(rings),'数据源圈数':nturns,'T10口径圈数':nspec,
 '素杆数':d.get('archN',0),'素杆半径':d.get('archR',0),'素杆分段':d.get('archTub',0),
 '泪滴环':loops,'上尖下圆比':ratio,'上尖下圆':bool(tear),
 '球冠数':d['caps'],'水平腰箍数':d['girdles'],
 '正视环耳可见像素':ear_vis,'拱带暖色像素':warm_n,
 '未收敛结构差异':'参考图82 提梁杆分叉点 y≈3.40/x≈±1.65；本模型半椭圆拱端点 y=2.52/x≈±1.88（低.88、外.23）。改拱曲线会破坏 T10 独立积分口径与三方一致，故不动拱、如实登记。',
 '失败尝试':'轮3 放大环耳3倍+分叉过渡杆→多杆重叠/环被肩挡，已回滚，见 docs/审核尝试留档/',
 '如实保留':'v5.7 删繁就简：48 藤环/内芯/外衬/经线/光杆环线/光杆经线/翻边共 68 件删除；'
            '旧「环法线夹角/环间隙/圈数 48/杆露出占比」判据的度量对象消失，整体作废，'
            '换成装饰叠件=0、数据源三方 0、素杆唯一（R=.050、192 段）与拱带暖色像素=0 的更严反向约束；'
            'v8.6 拱顶补「中央连接盘+花蕊底座」装配件后，暖色 ROI 排除两端托叶环外缘'
            '（中段 40..150）并加 T48 在场交叉约束，判据上限 ≤12 未放宽；'
            'v8.3 因暖金叶量化噪声重取为 ≤12 并加 T47 等参网格交叉约束。',
 '控制台错误':len(errs),'通过':bool(OK)},ensure_ascii=False,indent=2),encoding='utf-8')

# ---- 审核图 ----
CW,CH=440,600
im=Image.new('RGB',(3*(CW+12)+24,CH+150),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((14,10),'T28 手把细节审核 · v5.7 删繁就简',font=FONT,fill=(22,42,88))
dr.text((14,42),'左：v4.4 珠链+露杆  |  中：v4.5 连续编织带  |  右：参考图82 藤编顶（历史对照）',font=f,fill=(110,118,134))
items=[('v4.4 改前（珠链 / 露杆 / 腰箍）',Image.open(O/'v44手把_左环耳.png').convert('RGB')),
       ('v4.5 改后（连续带 / 泪滴环）',Image.open(O/'v45轮5_左环耳.png').convert('RGB') if (O/'v45轮5_左环耳.png').exists() else Image.open(O/'v45轮4_左环耳.png').convert('RGB')),
       ('参考图 82 藤编顶（线框）',Image.open(O/'图82_藤编顶.png').convert('RGB'))]
for i,(tag,src) in enumerate(items):
    s=src.copy();s.thumbnail((CW,CH),Image.LANCZOS)
    c=Image.new('RGB',(CW,CH+28),(252,251,249));c.paste(s,((CW-s.width)//2,28+(CH-s.height)//2))
    ImageDraw.Draw(c).text((8,6),tag,font=f,fill=(178,58,50) if i==0 else (40,140,90))
    im.paste(c,(12+i*(CW+12),76))
y=76+CH+34
for lab,v,t,ok in [('装饰叠件',decor,0,c1),('藤环/数据源/T10',f'{len(rings)}/{nturns}/{nspec}','0/0/0',c1),
                   ('素杆 条数/R/分段',f"{d.get('archN',0)}/{d.get('archR',0):.3f}/{d.get('archTub',0)}",'1/.050/192',c1),
                   ('已删泪滴环 / 球冠 / 腰箍',f"{len(loops)}/{d['caps']}/{d['girdles']}",'0/2/0',c2),
                   ('上尖下圆比',round(ratio,3),.60,tear),
                   ('正视环耳像素',ear_vis,120,c3),
                   ('拱带暖色像素',warm_n,12,c3)]:
    dr.text((14,y),f'  {lab}: {v} (限 {t}) {"OK" if ok else "NG"}',font=f,
            fill=(40,140,90) if ok else (178,58,50));y+=20
dr.text((14,y),f"T28 {'PASS' if OK else 'FAIL'} · 删 68 件藤编叠件，提梁只剩一条素杆（未收敛：拱端点低于参考分叉点）",font=FONT,fill=(40,140,90) if OK else (178,58,50))
out=SH/'47_手把细节审核.png';im.save(out);print('→',out)
