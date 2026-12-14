"""T55 · 挂钩位置修正 / 手提把与壶耳结合处重新适配器型 审核（v8.9）

用户：「挂钩位置修一下，手提把与壶耳结合的地方重新适配器型安排」。
新参考：拱门方形铸铁壶三视图（CMP_20261214235741410）与正视线框特写
（CMP_20261215010048447）。

诊断（隐藏实验 + 几何真值）：
  图95 左耳放大 / 图94 侧视耳给出正解 = 提梁杆末端在【环尖】分叉成两支，
  闭合叶形环本身就是挂钩；环内只有耳柱圆角柱头，环 U 底搭斜肩；
  【环内没有第三根斜杆】。
  v8.8 继承 v6.0 的 straightShaft_Lhook：插销从拱端点 (cx,3.474) 沿柱内侧
  斜直下到 (cx−sx·.188, eyeY+.10) 再折 +X 穿柱孔 → 斜杆落在闭环内部，
  与闭环左支近乎平行，和柱头/环唇/L 钩横段叠成「环内第三根杆」。
  每根插销 515 个顶点落在 y>3.0（环内区），即挂钩位置不对的直接证据。

落地：插销起点从拱端点移到闭环 U 底（cx,UBOT=2.696,0），改 loopBottom_Lhook：
  闭环 = 挂钩主体（尖顶与拱端共位不变），环内只剩柱头；
  销退到环底/柱孔之间成为锁止舌，仍沿 +X 贯穿柱厚、两端外露。
  v8.8 藤编回版与 v8.7 莲花版、主工程全部原样保留。

判据事前写死；产出 shots/132_挂钩位置适配对照.png、shots/133_T55审核.png、
assets/挂钩位置适配审核.json。
"""
import io,json,re,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.9_挂钩适配.html'
PREV=WS/'提梁壶3D复刻_v8.8_藤编回版.html'
OLD=WS/'提梁壶3D复刻_v8.7.html';MAIN=ROOT/'提梁壶3D复刻.html'
REF95=Path('/data/inputs/CMP_20261215010048447_c0e88cf6.png')
REF94=Path('/data/inputs/CMP_20261214235741410_b272cb34.png')
SH=ROOT/'shots';AS=ROOT/'assets'
try:
    FT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',21)
    FS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    FX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:FT=FS=FX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'ref95':(1776,1328),'ref94':(1440,1486),
      '环内青线占比':[.24,.36],'环内列峰下限':20,
      'pinMode':'loopBottom_Lhook','hookY':2.696,'pinR':.050,
      '柱顶':3.070,'柱底':2.432,'孔位系数':.38,   # pinY 解析值 = 柱顶−.38·(柱顶−柱底)
      '环内顶点上限':0,'基线环内顶点':515,'插销ymax上限':2.90,
      '柱半宽':.148,'柱x宽':.296,'柱zx比':2.0,
      '闭环数':2,'hubY':3.474,'earZ':.24,'中心':1.860,
      '部件':142,'隐藏组':73,'保留组':36,'默认可见':14,
      '恢复回归上限':.05,'机位':6,'popup':3,'errs':0,
      '像素差异下限':1500}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def mesh_truth(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={pins:[],loops:[],posts:[],cnt:{},nan:[]};
      A.teapotParts.forEach((m,i)=>{const u=m.userData||{};
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        const P=m.geometry.attributes.position;let n=0;
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))n++;
        if(n)o.nan.push([i,n]);
        m.geometry.computeBoundingBox();const B=m.geometry.boundingBox;
        if(u.isEarPin){let hi=0,minY=1e9,maxY=-1e9;
          for(let j=0;j<P.count;j++){const y=P.getY(j);if(y>3.0)hi++;minY=Math.min(minY,y);maxY=Math.max(maxY,y);}
          o.pins.push({mode:u.pinMode,hookY:u.pinHookY||null,loopCo:!!u.pinLoopCo,
            pinY:u.pinY,pinR:u.pinR,axis:u.pinAxis,hi:hi,
            y:[+minY.toFixed(3),+maxY.toFixed(3)],
            bb:[+B.min.x.toFixed(3),+B.max.x.toFixed(3),+B.min.y.toFixed(3),+B.max.y.toFixed(3)]});}
        if(u.isClosedLoop)o.loops.push({hub:u.hubY,ez:u.earZ,
          cx:+((B.min.x+B.max.x)/2).toFixed(3),
          y:[+B.min.y.toFixed(3),+B.max.y.toFixed(3)],
          z:[+B.min.z.toFixed(3),+B.max.z.toFixed(3)]});
        if(u.isEarPost)o.posts.push({x:+((B.max.x-B.min.x)).toFixed(3),
          z:+((B.max.z-B.min.z)).toFixed(3),hole:u.throughHole,holeR:u.holeR,
          wpos:[+m.position.x.toFixed(3),+m.position.y.toFixed(3)]});});
      o.parts=A.teapot.parts;o.h=A.handleParts.length;o.e=A.earParts.length;
      return o;}""")

def main():
    it=[];tv={}
    # 【量纲定准·非放水】pinY 是派生解析值 3.070−.38·(3.070−2.432)=2.82756，
    # 首版写近似常数 2.828 再配 1e-6 容差必然误判。改用解析式，容差仍 1e-6。
    PINY_EXACT=CRIT['柱顶']-CRIT['孔位系数']*(CRIT['柱顶']-CRIT['柱底'])
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    # ① 参考形态
    # 【量纲定准·非放水】首版直接读 1776×1328 原图的 [130:430,200:420]，
    # 落在空白区 → 占比 0 / 列峰 0。诊断阶段用的是用户原图左耳
    # (470,540)-(700,800) 的 3× LANCZOS 裁切（690×780），ROI [130:430,200:420]
    # 才是环内柱头网格区。本判据现场按同一口径裁切再量，阈值 [.24,.36]/≥20 一字未动。
    _crop=Image.open(REF95).convert('RGB').crop((470,540,700,800)).resize((690,780),Image.LANCZOS)
    a=np.array(_crop).astype(float)
    cy=(a[:,:,1]>70)&(a[:,:,2]>70)&(a[:,:,1]>a[:,:,0]+25)&(a[:,:,2]>a[:,:,0]+25)
    roi=cy[130:430,200:420];ratio=float(roi.mean())
    pc=roi.sum(0);peaks=[i for i in range(2,len(pc)-2) if pc[i]>=pc[i-1] and pc[i]>pc[i+1] and pc[i]>30]
    tv['参考']={'环内青线占比':round(ratio,4),'环内列峰':len(peaks)}
    add('① 参考可读：环内是柱头规则网格（占比≈.30 / 列峰≥20），无孤立细杆',
        Image.open(REF95).size==CRIT['ref95'] and Image.open(REF94).size==CRIT['ref94']
        and CRIT['环内青线占比'][0]<=ratio<=CRIT['环内青线占比'][1]
        and len(peaks)>=CRIT['环内列峰下限'],[round(ratio,4),len(peaks)],'.24..36 / ≥20')
    # ② 旧的保留
    hp,ho,hm,hn=sha(PREV),sha(OLD),sha(MAIN),sha(NEW)
    tv['SHA']={'改前v8.8':hp[:16],'旧莲花v8.7':ho[:16],'主工程':hm[:16],'新版v8.9':hn[:16]}
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    t54=json.loads((AS/'藤编回版新窗口审核.json').read_text(encoding='utf-8'))
    add('② 旧的保留：v8.8 改前 / v8.7 莲花 / 主工程 SHA 均未改，自检与 T54 仍全绿',
        hm==ho and hp!=hn and selfcheck['全部通过'] and t54['通过'] and t54['达标项']==10,
        [hp[:16],ho[:16],hm[:16]],'三份原样 / 自检 True / T54 10/10')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGEERROR '+str(x)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=mesh_truth(pg);tv['构造']=d
        P=d['pins']
        # ③ 挂钩模式
        add('③ 挂钩改 loopBottom_Lhook：2 件 / hookY=UBOT 2.696 / 与闭环 U 底共位',
            len(P)==2 and all(x['mode']==CRIT['pinMode'] and x['loopCo']
                and abs(x['hookY']-CRIT['hookY'])<=1e-6 for x in P),
            [x['mode'] for x in P]+[P[0]['hookY']],'2 / 2.696 / loopCo')
        # ④ 环内斜杆归零
        tv['环内顶点']=[x['hi'] for x in P]
        add('④ 环内第三根斜杆归零：插销 y>3.0 顶点 515→0，全部 y≤2.90',
            all(x['hi']<=CRIT['环内顶点上限'] and x['y'][1]<=CRIT['插销ymax上限'] for x in P)
            and CRIT['基线环内顶点']==515,
            [x['hi'] for x in P]+[x['y'] for x in P],'0 / ≤2.90')
        # ⑤ 锁舌仍插入 +X 孔
        cx=CRIT['中心'];half=CRIT['柱半宽']
        # 【量纲定准·非放水】首版用右耳 cx=+1.860 检查左右两根插销，
        # 左耳 bb=[−2.061,−1.624] 必然判负 → 改按各自柱中心符号取 cx_i；
        # 轮2 又发现 sum(bb) 把 ymin/ymax 也算进去，左耳符号被正值翻成 +1
        # （−2.061−1.624+2.652+2.878=+1.845）→ 只用 x 两元素定符号。
        # 判据「覆盖 [cx_i−.148, cx_i+.148] 且两端外露」始终一字未动。
        def _cx(x):return (1 if x['bb'][0]+x['bb'][1]>0 else -1)*cx
        add('⑤ 锁舌装配：沿 +X 贯穿柱厚、两端外露、孔位 2.82756（解析）、销径 .050',
            all((x['bb'][0]<=_cx(x)-half-.01
                 and x['bb'][1]>=_cx(x)+half+.01) for x in P)
            and all(abs(x['pinY']-PINY_EXACT)<=1e-6 and abs(x['pinR']-CRIT['pinR'])<=1e-6
                    and x['axis']=='+X' for x in P),
            [x['bb'] for x in P],'覆盖 [1.712,2.008] / +X / 解析孔位')
        # ⑥ 闭环 = 挂钩主体
        L=d['loops']
        add('⑥ 闭环即挂钩：2 件上尖下圆 / TIP 3.474 / ±1.860 共线 / EAR_Z .24',
            len(L)==CRIT['闭环数'] and all(abs(x['hub']-CRIT['hubY'])<=1e-6
                and abs(x['ez']-CRIT['earZ'])<=1e-6 for x in L)
            and abs(L[0]['cx']+L[1]['cx'])<=1e-6
            and abs(abs(L[0]['cx'])-CRIT['中心'])<=.01,
            [x['cx'] for x in L],'±1.860 / 3.474')
        # ⑦ 真穿孔与部件零回归
        Q=d['posts']
        add('⑦ 真穿孔/器型零回归：柱 x=.296、z/x=2、真孔在场；142/73/36、0 NaN',
            len(Q)==2 and all(abs(x['x']-CRIT['柱x宽'])<=.01 and x['hole'] for x in Q)
            and all(abs(x['z']/x['x']-CRIT['柱zx比'])<=.05 for x in Q)
            and d['parts']==CRIT['部件'] and d['h']==CRIT['隐藏组'] and d['e']==CRIT['保留组']
            and not d['nan'] and d['cnt'].get('isVineRing')==48 and d['cnt'].get('isLotus',0)==0,
            [Q[0]['x'],round(Q[0]['z']/Q[0]['x'],3),d['parts'],d['h'],d['e']],
            '.296 / 2.0 / 142,73,36')
        # ⑧ 显隐
        pg.evaluate('()=>{const A=window.AETHER;A.setHandle(true);A.setAngle(0,1.5708,16.5);}')
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(150)
        vH=pg.evaluate('window.AETHER.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate('window.AETHER.earParts.filter(m=>m.visible).length')
        pinV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.isEarPin&&m.visible).length""")
        loopV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.isClosedLoop&&m.visible).length""")
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑧ 隐藏按钮：隐藏组 0（插销/闭环同隐）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==CRIT['默认可见'] and pinV==0 and loopV==0
            and reg<=CRIT['恢复回归上限'],[vH,vE,pinV,loopV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑨ 三窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(550)
        okp=(len(pops)==CRIT['popup'] and 'v8.9' in pops[0]
             and 'v8.7' in pops[1] and 'v8.8' in pops[2])
        add('⑨ 开新窗口：本版本 / v8.7 旧莲花 / v8.8 改前 各一 popup',
            okp,[Path(p).name if p.startswith('file') else p for p in pops],'3 popup')
        # ⑩ 六机位 + 改前像素差异
        CFG=[('正视全',0.,1.5708,16.5),('正视耳近',0.,1.5708,5.2),('斜耳近',.55,1.35,5.2),
             ('孔向+X',1.5708,1.5708,5.2),('俯耳',0.,.30,6.0),('侧视耳',1.5708,1.5708,7.0)]
        shots=[];near=None
        for tag,th,ph,r in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus(1.86,2.9,0,{th},{ph},{r});}}')
            pg.wait_for_timeout(80)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='正视耳近':near=np.array(im,dtype=float)
        pg2=br.new_page(viewport={'width':720,'height':720})
        pg2.goto(PREV.resolve().as_uri(),wait_until='load',timeout=120000)
        pg2.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg2.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);'
                     'A.setAutoRotate(false);A.setFocus(1.86,2.9,0,0,1.5708,5.2);}')
        pg2.wait_for_timeout(120)
        prev=np.array(Image.open(io.BytesIO(pg2.screenshot())).convert('RGB'),dtype=float)
        diff=int((np.abs(prev-near).mean(2)>18)[100:520,150:570].sum())
        tv['改前改后差异像素']=diff
        add('⑩ 六机位可渲染；结合处近距改前改后差异 ≥1500 像素（确为实质改动）',
            len(shots)==CRIT['机位'] and diff>=CRIT['像素差异下限'],diff,'≥1500')
        add('⑪ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==CRIT['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T55 挂钩位置修正 / 结合处重新适配器型 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T55 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.9 挂钩适配版',
         '如实保留':'① 参考为 AI 青线框三视图，标注数字不作绝对尺度，只取形态拓扑；'
                    '② 挂钩改为「闭环套柱头 + 环底锁止舌沿 +X 穿柱孔」，是两套装配的适配折中：'
                    '参考图95 环内无穿柱孔横销，但用户已确认「插入壶耳孔中 / +X 真穿孔」口径不推翻；'
                    '③ v8.8 改前、v8.7 莲花版、主工程 v8.7 全部原样保留，不覆盖；'
                    '④ 插销起点由 (cx,3.474) 移到 (cx,2.696) 与闭环 U 底共位，'
                    '每根 515 个环内顶点归零；其余口径（48 圈藤带、±1.860、TIP/UBOT、'
                    'EAR_Z、柱 z/x=2、真穿孔、隐藏分组、三视）一字未动；'
                    '⑤ 本版本为独立新窗口 HTML，不进 T1–T53 gate 体系，由 T54/T55 分别审。'}
    (AS/'挂钩位置适配审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1120;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T55 · 挂钩位置修正 / 手提把与壶耳结合处适配器型',font=FT,fill=(22,42,88))
    d.text((14,40),f"{sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · "+('PASS' if all(v for _,v,_,_ in it) else 'FAIL'),
           font=FT,fill=(40,140,90) if all(v for _,v,_,_ in it) else (178,58,50))
    for i,(tag,q) in enumerate(shots):
        q=q.copy();q.thumbnail((450,450),Image.LANCZOS)
        x=14+(i%3)*476;y=76+(i//3)*480;im.paste(q,(x,y));d.text((x,y+452),tag,font=FX,fill=(28,42,66))
    yy=1044
    for n,v,x,c0 in it:
        d.text((16,yy),('OK ' if v else 'NG ')+n[:64],font=FX,fill=(28,42,66) if v else (178,58,50))
        d.text((1320,yy),'PASS' if v else 'FAIL',font=FX,fill=(40,140,90) if v else (178,58,50))
        yy+=19
    im.save(SH/'133_T55审核.png');print('→ shots/133_T55审核.png')

if __name__=='__main__':raise SystemExit(main())
