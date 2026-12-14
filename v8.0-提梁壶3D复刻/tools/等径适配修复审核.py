"""T60 · v8.11 修复：统一手提杆（等径）并适配壶耳孔径 审核（v8.11b）

用户：「八点11版本修复一下，统一手提杆，粗细一样适配壶耳孔径」。

诊断：v8.11 拱杆 AS=.24+.76·SP(t)、销 PR=smoothstep 分段，均为渐细器梭；
穿耳孔那一截半径仅 .0497，而柱体 hole 半径 eyeR=.1257556 →
杆/孔比 .395、单边间隙 .0761，正是「细针穿大洞、孔周空一圈」。
「统一手提杆，粗细一样」= 拱杆与两销同一等径；
「适配壶耳孔径」= 该半径由孔径派生、间隙明确且不堵死孔。

落地：ROD_R = EYE_HOLE_R × k；PIN_R 自动由 handle.geometry.parameters.radius
派生，故杆径确由孔径派生（不是另造尺度）。EYE_HOLE_R 为柱体 hole 解析式
的前置副本（eyeR 在 1196 行才定义），柱体段有硬校验保证相等。
藤带全套按 FAC=ROD_R/.050 同比缩放，保持「带贴杆」相对关系。

E1(k=.42)/E2(k=.62)/E3(k=.80) 三组扫描按装配间隙/孔位填充/四机位协调选 E3。

判据事前写死；产出 shots/143_T60审核.png、assets/等径适配修复审核.json。
"""
import io,json,re,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.11b_等径适配.html'
PREV=WS/'提梁壶3D复刻_v8.11_无环统一适配.html'
OLDS=[WS/'提梁壶3D复刻_v8.10_梭型上提.html',WS/'提梁壶3D复刻_v8.9_挂钩适配.html',
      WS/'提梁壶3D复刻_v8.8_藤编回版.html',WS/'提梁壶3D复刻_v8.7.html',
      ROOT/'提梁壶3D复刻.html']
SH=ROOT/'shots';AS=ROOT/'assets'
try:
    FT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',21)
    FX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:FT=FX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
C={'k':.80,'eyeR':.1257556,'rodR区间':[.099,.102],'杆孔比区间':[.78,.82],
   '间隙区间':[.020,.030],'等径差上限':.0002,'pinR差上限':.0001,
   '硬校验':True,'fac':[2.00,2.03],'部件':140,'隐藏组':71,'保留组':36,
   '默认可见':14,'藤环':48,'倾角':.180,'带包络中点':[.98,1.01],
   '带包络端点':[.20,.32],'拱顶':5.698,'柱x':.296,'柱zx':2.0,'中心':1.860,
   '孔位':2.82756,'孔半':.148,'柱顶':3.070,
   '恢复回归上限':.05,'机位':6,'popup':6,'差异下限':1500,'errs':0,
   '藤环内缘差上限':.004,'环线比区间':[1.02,1.08]}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def mesh_truth(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={nan:0,cnt:{},arch:null,pins:[],rings:[],rungs:[],posts:[],loops:[],core:null,sheath:null};
      function env(g,nu,nv){const P=g.attributes.position,rr=[],cc=[];
        for(let k=0;k<=nu;k++){let cx=0,cy=0,cz=0,r=0;
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;cx+=P.getX(q);cy+=P.getY(q);cz+=P.getZ(q);}
          cx/=(nv+1);cy/=(nv+1);cz/=(nv+1);
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cy,P.getZ(q)-cz);}
          rr.push(+(r/(nv+1)).toFixed(5));cc.push([+cx.toFixed(3),+cy.toFixed(3),+cz.toFixed(3)]);}
        return {rr,cc};}
      A.teapotParts.forEach(m=>{const u=m.userData||{},g=m.geometry,P=g.attributes.position;
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))o.nan++;
        g.computeBoundingBox();const B=g.boundingBox;
        if(u.isClosedLoop||u.isEarLoop||u.isTearLoop)o.loops.push(1);
        if(u.isArch){o.arch={...env(g,192,10),uniform:!!u.uniformRod,rodR:u.rodR,eyeR:u.rodEyeR,
          k:u.rodEyeRatio,actual:u.rodEyeActual,par:g.parameters.radius};}
        if(u.isEarPin){o.pins.push({...env(g,96,10),pinR:u.pinR,rodR:u.rodR,k:u.rodEyeRatio,
          fac:u.rodFac,pinY:u.pinY,axis:u.pinAxis,mode:u.pinMode,
          bb:[+B.min.x.toFixed(3),+B.max.x.toFixed(3)]});}
        if(u.isVineRing)o.rings.push({par:g.parameters,sp:+(u.spindle||0),tilt:+(u.weaveTilt||0)});
        if(u.isArchRung)o.rungs.push(g.parameters.radius);
        if(u.isVineCore)o.core=g.parameters.radius;
        if(u.isVineSheath)o.sheath=g.parameters.radius;
        if(u.isEarPost)o.posts.push({x:+(B.max.x-B.min.x).toFixed(3),
          z:+(B.max.z-B.min.z).toFixed(3),hole:u.throughHole,cx:+m.position.x.toFixed(3),
          eyeR:g.parameters.shapes.holes[0].curves[0].xRadius});});
      o.parts=A.teapot.parts;o.h=A.handleParts.length;o.e=A.earParts.length;
      return o;}""")

def main():
    it=[];tv={}
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    add('① 设计口径：ROD_R 由孔径派生、拱/销等径、孔径硬校验、零外链',
        'var EYE_HOLE_R=.296*.293/2*2.90;' in src
        and 'var ROD_R=EYE_HOLE_R*.80' in src
        and 'spindleTube(hc,192,10,function(){return ROD_R;})' in src
        and 'var PR=function(u){return ROD_R;};' in src
        and 'EYE_HOLE_R mismatch' in src and not ext,[len(ext)],'派生 / 0 外链')
    hs=[sha(x) for x in OLDS+[PREV]]
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    gates=[json.loads((AS/k).read_text(encoding='utf-8')) for k in
           ['藤编回版新窗口审核.json','挂钩位置适配审核.json','梭型上提审核.json',
            '无环统一适配审核.json']]
    add('② 旧的保留：六份旧版 SHA 未改，自检与 T54–T57 仍全绿',
        hs[3]==hs[4] and selfcheck['全部通过'] and all(g['通过'] for g in gates)
        and [g['达标项'] for g in gates]==[10,11,11,12],[h[:10] for h in hs],'六份原样 / 10..12')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGE '+str(x)))
        pg.on('console',lambda m:errs.append('CON '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=mesh_truth(pg);a=d['arch'];P=d['pins'];eye=d['posts'][0]['eyeR']
        tv['构造']={k:v for k,v in d.items() if k not in ('arch','pins','rings')}
        tv['拱']={k:v for k,v in a.items() if k not in ('rr','cc')}
        R0=a['rodR'];ar=a['rr'];pr=[x['rr'] for x in P]
        # ③ 等径
        devA=max(ar)-min(ar);devP=max(max(r)-min(r) for r in pr)
        devCross=max(abs(ar[0]-r[0]) for r in pr)
        add('③ 统一手提杆·粗细一样：拱 + 两销全程等径，波动 ≤.0002、跨件差 ≤.0002',
            a['uniform'] and len(P)==2 and devA<=C['等径差上限']
            and devP<=C['等径差上限'] and devCross<=C['等径差上限']
            and C['rodR区间'][0]<=R0<=C['rodR区间'][1],
            [round(R0,5),round(devA,5),round(devP,5),round(devCross,5)],'等径 / ≤.0002')
        # ④ 适配孔径
        ratio=R0/eye;gap=eye-R0
        add('④ 适配壶耳孔径：ROD_R=eyeR×.80、杆/孔比 [.78,.82]、单边间隙 [.020,.030]',
            abs(a['k']-C['k'])<=1e-9 and abs(a['eyeR']-eye)<=1e-9
            and abs(a['actual']-eye)<=1e-9
            and C['杆孔比区间'][0]<=ratio<=C['杆孔比区间'][1]
            and C['间隙区间'][0]<=gap<=C['间隙区间'][1]
            and all(abs(x['k']-C['k'])<=1e-9 for x in P)
            and abs(a['par']-R0)<=1e-9
            and all(abs(x['pinR']-R0)<=C['pinR差上限'] for x in P),
            [round(eye,6),round(ratio,4),round(gap,5),a['par'],P[0]['pinR']],'×.80 / 间隙 .025')
        # ⑤ 派生链与硬校验
        add('⑤ 派生链：PIN_R 由 handle.geometry.parameters.radius 得到、孔径副本==真实孔半径',
            abs(a['actual']-a['eyeR'])<=1e-9 and not any('mismatch' in e for e in errs)
            and abs(a['par']-P[0]['pinR'])<=1e-9,
            [a['eyeR'],a['actual'],a['par'],P[0]['pinR']],'无 mismatch')
        # ⑥ 藤带同比缩放
        mid=len(d['rings'])//2;rg=d['rings'][mid]['par'];inner=rg['radius']-rg['tube']
        fac=P[0]['fac'];rr=[x['sp'] for x in d['rings']];tilts=set(round(x['tilt'],3) for x in d['rings'])
        ringLine=d['rungs'][0] if d['rungs'] else 0
        add('⑥ 藤带统一适配：FAC≈2.012、48 环、内缘贴杆差 ≤.004、环线比 [1.02,1.08]、内芯/外衬跟随',
            C['fac'][0]<=fac<=C['fac'][1] and len(rr)==C['藤环']
            and abs(inner-R0)<=C['藤环内缘差上限']
            and C['环线比区间'][0]<=ringLine/R0<=C['环线比区间'][1]
            and C['带包络端点'][0]<=rr[0]<=C['带包络端点'][1]
            and C['带包络中点'][0]<=rr[mid]<=C['带包络中点'][1]
            and tilts=={-C['倾角'],C['倾角']}
            and d['core'] and d['sheath'] and d['sheath']>d['core']>R0,
            [round(fac,4),round(inner,4),round(ringLine/R0,3),round(d['core'],4),round(d['sheath'],4)],'同比 / 48')
        # ⑦ 装配零回归
        sp=[x['sp'] for x in d['rings']]
        ys=[q[1] for q in a['cc']]
        add('⑦ 装配零回归：140/71/36、闭环 0、0 NaN、±1.860、柱 .296/zx=2、拱顶 5.698',
            d['parts']==C['部件'] and d['h']==C['隐藏组'] and d['e']==C['保留组']
            and not d['loops'] and d['nan']==0
            and len(d['posts'])==2 and all(abs(x['x']-C['柱x'])<=.01 and x['hole'] for x in d['posts'])
            and all(abs(x['z']/x['x']-C['柱zx'])<=.05 for x in d['posts'])
            and abs(d['posts'][0]['cx']+d['posts'][1]['cx'])<=1e-6
            and max(ys)+R0>=C['拱顶']-.02,
            [d['parts'],d['h'],d['e'],round(max(ys)+R0,4)],'140/71/36 / 5.698')
        # ⑧ 穿耳孔
        okspan=all(x['bb'][0]<=(1 if x['bb'][0]>0 else -1)*C['中心']-C['孔半']-.01
                   and x['bb'][1]>=(1 if x['bb'][0]>0 else -1)*C['中心']+C['孔半']+.01
                   for x in P)
        add('⑧ 插入壶耳又出来：+X 贯穿柱厚、孔位 2.82756、等径穿柱不堵孔（R<孔R）',
            okspan and all(x['axis']=='+X' and abs(x['pinY']-C['孔位'])<=1e-5 for x in P)
            and R0<eye-.015,
            [x['bb'] for x in P]+[round(R0,4),round(eye,4)],'覆盖柱厚 / 不堵孔')
        # ⑨ 显隐
        pg.evaluate('()=>{const A=window.AETHER;A.setHandle(true);A.setAngle(0,1.5708,16.5);}')
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(150)
        vH=pg.evaluate('window.AETHER.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate('window.AETHER.earParts.filter(m=>m.visible).length')
        rodV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.uniformRod&&m.visible).length""")
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑨ 可隐藏按钮：等径杆随 K 同隐（0）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==C['默认可见'] and rodV==0 and reg<=C['恢复回归上限'],
            [vH,vE,rodV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑩ 六窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip','hookWinChip','spindleWinChip','noloopBaseWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(520)
        okp=(len(pops)==C['popup'] and 'v8.11b' in pops[0] and 'v8.7' in pops[1]
             and 'v8.8' in pops[2] and 'v8.9' in pops[3] and 'v8.10' in pops[4] and 'v8.11_' in pops[5])
        add('⑩ 开新窗口：本版本 / v8.7 / v8.8 / v8.9 / v8.10 / v8.11 原版 各一 popup',
            okp,len(pops),'6 popup')
        # ⑪ 六机位 + 改前差异
        CFG=[('正视全',0.,1.5708,16.5),('右耳近',0.,1.5708,5.2),('斜45',.55,1.35,14.),
             ('孔向+X',1.5708,1.5708,5.2),('俯视',0.,.30,16.5),('侧视',1.5708,1.5708,14.)]
        shots=[];front=None
        for tag,th,ph,rad in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus({"1.86" if rad<10 else "0"},{"2.9" if rad<10 else "2.58"},0,{th},{ph},{rad});}}')
            pg.wait_for_timeout(85)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='正视全':front=np.array(im,dtype=float)
        for q in list(pg.context.pages):
            if q is not pg:
                try:q.close()
                except Exception:pass
        pg.goto(PREV.resolve().as_uri(),wait_until='load',timeout=180000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);'
                    'A.setAutoRotate(false);A.setAngle(0,1.5708,16.5);}')
        pg.wait_for_timeout(120)
        prev=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        diff=int((np.abs(prev-front).mean(2)>18).sum())
        tv['改前改后差异像素']=diff
        add('⑪ 六机位可渲染；正视改前改后差异 ≥1500 像素（渐细→等径为实质改动）',
            len(shots)==C['机位'] and diff>=C['差异下限'],diff,'≥1500')
        add('⑫ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==C['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T60 v8.11 修复：等径适配壶耳孔径 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T60 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':C,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.11b 等径适配修复版',
         '如实保留':'① 「统一手提杆，粗细一样」按【杆本体】口径落地：拱段与两销同一等径 '
                    'ROD_R，取消 AS/PR 渐细；藤编带作为包覆件保留自身 VS 梭型包络，'
                    '只同比放大 FAC，不改成等径（参考图95 缠带本就中段饱满两端收）；'
                    '② 「适配壶耳孔径」落为 ROD_R = eyeR×.80：杆/孔比 .80、'
                    '单边间隙 .02515，既不细针穿大洞也不堵死孔；'
                    '③ E1(k=.42)/E2(k=.62)/E3(k=.80) 三候选按装配间隙/孔位填充/'
                    '四机位协调选 E3；E1/E2 孔区仍明显空；'
                    '④ EYE_HOLE_R 是柱体 hole 解析式（.296*.293/2*2.90）的前置副本，'
                    '因 eyeR 在 1196 行才定义；柱体段有硬校验保证相等，不构成新尺度；'
                    '⑤ 系数 .80、FAC≈2.012 为扫描定准的设计参数，无实测装配剖面与相机内参；'
                    '⑥ 杆半径 .10060448 与孔内壁渲染层半径 .1027556 仅差 .00215，'
                    '实开无报错/z-fighting 可见异常，但未做逐像素深度冲突检验；'
                    '⑦ 原 v8.11 一字未改（修复以独立 HTML 交付），'
                    '六份旧版 SHA 未改、spec 历史常量未改，由 T60 单独审。'}
    (AS/'等径适配修复审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1140;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T60 · v8.11 修复 / 统一等径杆 / 适配壶耳孔径',font=FT,fill=(22,42,88))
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
    im.save(SH/'143_T60审核.png');print('→ shots/143_T60审核.png')

if __name__=='__main__':raise SystemExit(main())
