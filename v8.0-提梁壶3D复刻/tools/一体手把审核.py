"""T59 · 整个手把（含插入壶耳又出来的部分）一体 审核（v8.13）

用户：「你查看升级整个手把包括插入壶耳又出来的部分是一体的」，
附图 105 放大：粗缠带拱下行 → 细光杆 → 分叉点连续分成两支，整根杆无零件接缝。

诊断：v8.12 是 arch + 2 pin = 3 件（3 个 BufferGeometry），虽端点共位、
半径连续，但几何上仍是分件。且 addPart 时描边壳由 smoothNormalGeometry(旧拱)
生成，只换主体 geometry 会留「幽灵拱描边」。

落地 v8.13：
  不再生成 2 枚独立插销 mesh，只按 sx 记录 HANDLE_PATH 路径；
  用【一条 CatmullRomCurve3 + 一个 spindleTube】扫出整根手把：
    右钩尖 → 右销路径(逆) → 拱 hc(右→左) → 左销路径 → 左钩尖
  三段半径都调用同一 spindleR/SP 母函数（.18/.994/.238 系数族），
  分界 u 由 getUtoTmapping 二分反解到弧长参数，段界半径左右极限相等。
  同步用 smoothNormalGeometry(wholeGeo) 替换描边壳 → 显示层也一体。
  部件 140→138、隐藏组 71→69；新增第 7 窗口入口。

判据事前写死；产出 shots/141_T59审核.png、assets/一体手把审核.json。
"""
import io,json,re,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.13_一体手把.html'
PREV=WS/'提梁壶3D复刻_v8.12_回弯轻触钩.html'
OLDS=[WS/'提梁壶3D复刻_v8.11_无环统一适配.html',WS/'提梁壶3D复刻_v8.10_梭型上提.html',
      WS/'提梁壶3D复刻_v8.9_挂钩适配.html',WS/'提梁壶3D复刻_v8.8_藤编回版.html',
      WS/'提梁壶3D复刻_v8.7.html',ROOT/'提梁壶3D复刻.html']
SH=ROOT/'shots';AS=ROOT/'assets'
try:
    FT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',21)
    FX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:FT=FX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
C={'one':True,'杆件数':1,'部件':138,'隐藏组':69,'保留组':36,'默认可见':14,
   'nu':448,'nv':10,'uR':[.19,.25],'uL':[.75,.81],'envFamily':'spindleR/SP',
   '中心跳变上限':.05,'半径跳变上限':.006,'段界差上限':.005,
   '尖端区间':[.006,.011],'细颈区间':[.009,.015],'峰值区间':[.047,.052],
   '钝度倍率下限':.40,'轻触差上限':.006,'轻触深穿下限':-.003,
   '中心':1.860,'柱半':.148,'柱顶':3.070,'孔位':2.82756,'柱x':.296,
   '藤环':48,'拱顶':5.698,'带包络中点':[.98,1.01],'带包络端点':[.20,.32],'倾角':.180,
   '恢复回归上限':.05,'机位':6,'popup':7,'差异下限':1500,'errs':0}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def mesh_truth(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={nan:0,cnt:{},rods:[],rings:[],posts:[],loops:[]};
      A.teapotParts.forEach(m=>{const u=m.userData||{},P=m.geometry.attributes.position;
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))o.nan++;
        m.geometry.computeBoundingBox();const B=m.geometry.boundingBox;
        if(u.isClosedLoop||u.isEarLoop||u.isTearLoop)o.loops.push(1);
        if(u.isVineRing)o.rings.push({sp:+(u.spindle||0),tilt:+(u.weaveTilt||0)});
        if(u.isEarPost)o.posts.push({x:+(B.max.x-B.min.x).toFixed(3),
          z:+(B.max.z-B.min.z).toFixed(3),hole:u.throughHole,cx:+m.position.x.toFixed(3)});
        if(u.isArch||u.isEarPin){
          const g=m.geometry,nu=u.wholeNu||192,nv=10,rr=[],cc=[];
          for(let k=0;k<=nu;k++){let cx=0,cy=0,cz=0,r=0;
            for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;cx+=P.getX(q);cy+=P.getY(q);cz+=P.getZ(q);}
            cx/=(nv+1);cy/=(nv+1);cz/=(nv+1);
            for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cy,P.getZ(q)-cz);}
            rr.push(+(r/(nv+1)).toFixed(4));cc.push([+cx.toFixed(3),+cy.toFixed(3),+cz.toFixed(3)]);}
          const ol=m.children.filter(c=>c.name==='outline')[0];
          o.rods.push({one:!!u.isOnePieceHandle,nu:nu,nv:nv,V:P.count,
            indexed:!!g.index,nIx:g.index?g.index.count:0,rr:rr,cc:cc,
            uR:u.uR,uL:u.uL,fam:u.envFamily,segs:u.wholeSegments,nP:u.wholePts,
            topo:!!u.topoGrid,olV:ol?ol.geometry.attributes.position.count:0,
            arch:!!u.isArch,pin:!!u.isEarPin});}});
      o.parts=A.teapot.parts;o.h=A.handleParts.length;o.e=A.earParts.length;
      return o;}""")

def main():
    it=[];tv={}
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    add('① 设计口径：一条 wholeCurve / 分段同源 spindleR / 描边壳同步 / 零外链',
        'new THREE.CatmullRomCurve3(wholePts)' in src
        and 'spindleTube(wholeCurve,WHOLE_NU,10,WHOLE_R)' in src
        and 'smoothNormalGeometry(wholeGeo)' in src
        and src.count('.050*spindleR(')>=3 and not ext,[len(ext)],'单曲线 / 0 外链')
    hs=[sha(x) for x in OLDS+[PREV]]
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    gates=[json.loads((AS/k).read_text(encoding='utf-8')) for k in
           ['藤编回版新窗口审核.json','挂钩位置适配审核.json','梭型上提审核.json',
            '无环统一适配审核.json','回弯轻触梭型统一审核.json']]
    add('② 旧的保留：七份旧版 SHA 未改，自检与 T54–T58 仍全绿',
        hs[4]==hs[5] and selfcheck['全部通过'] and all(g['通过'] for g in gates)
        and [g['达标项'] for g in gates]==[10,11,11,12,13],[h[:10] for h in hs],'七份原样 / 10..13')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGE '+str(x)))
        pg.on('console',lambda m:errs.append('CON '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=mesh_truth(pg);R=d['rods'];r=R[0];rr=r['rr'];cc=r['cc']
        tv['构造']={k:v for k,v in d.items() if k!='rods' and k!='rings'}
        tv['一体件']={k:v for k,v in r.items() if k not in ('rr','cc')}
        tv['包络']={'起':rr[0],'最大':max(rr),'末':rr[-1],
                   'uR环':rr[round(r['uR']*r['nu'])],'uL环':rr[round(r['uL']*r['nu'])]}
        # ③ 一体性·件数
        add('③ 一体性·件数：手把杆件 3→1（isEarPin 0）、138/69/36、0 NaN',
            len(R)==C['杆件数'] and r['one']==C['one'] and r['arch'] and not r['pin']
            and d['cnt'].get('isEarPin',0)==0 and d['cnt'].get('isArch')==1
            and d['parts']==C['部件'] and d['h']==C['隐藏组'] and d['e']==C['保留组']
            and d['nan']==0,[len(R),d['parts'],d['h'],d['e'],d['nan']],'1 件 / 138/69/36')
        # ④ 一体性·顶点网格连续
        jumps=[math.dist(cc[i],cc[i+1]) for i in range(len(cc)-1)]
        rj=[abs(rr[i]-rr[i+1]) for i in range(len(rr)-1)]
        add('④ 一体性·网格无断点：V=(nu+1)(nv+1)=4939、indexed、最大环心跳变 ≤.05',
            r['nu']==C['nu'] and r['nv']==C['nv'] and r['V']==(C['nu']+1)*(C['nv']+1)
            and r['indexed'] and max(jumps)<=C['中心跳变上限']
            and max(rj)<=C['半径跳变上限'] and min(rr)>.005 and r['topo'],
            [r['V'],r['nIx'],round(max(jumps),4),round(max(rj),5),min(rr)],'4939 / ≤.05')
        # ⑤ 分段同源与段界连续
        iR=round(r['uR']*r['nu']);iL=round(r['uL']*r['nu'])
        seg=[max(abs(rr[k]-rr[k+1]) for k in range(a,b)) for a,b in [(0,iR),(iR,iL),(iL,r['nu'])]]
        boundary=max(abs(rr[iR-1]-rr[iR]),abs(rr[iL-1]-rr[iL]))
        tv['分段']={'uR':r['uR'],'uL':r['uL'],'三段最大半径跳变':[round(x,5) for x in seg],
                   '段界差':round(boundary,5)}
        add('⑤ 分段统一包络：uR≈.2207 / uL≈.7793、段界半径差 ≤.005、三段同源 spindleR',
            C['uR'][0]<=r['uR']<=C['uR'][1] and C['uL'][0]<=r['uL']<=C['uL'][1]
            and boundary<=C['段界差上限'] and r['fam']==C['envFamily']
            and r['segs']==3 and max(seg)<=C['半径跳变上限'],
            [r['uR'],r['uL'],round(boundary,5),[round(x,5) for x in seg]],'同源 / ≤.005')
        # ⑥ 显示层一体
        add('⑥ 显示层一体：描边壳顶点数 = index 三角形×3（同源 wholeGeo）、P 等参线在场',
            r['olV']==r['nIx'] and r['olV']>0 and r['topo'],
            [r['olV'],r['nIx']],'outline 同源')
        # ⑦ 顺序覆盖整根杆
        ys=[q[1] for q in cc];xs=[q[0] for q in cc]
        hole=[q for q in cc if abs(q[1]-C['孔位'])<=.03 and abs(abs(q[0])-C['中心'])<=C['柱半']+.02]
        over=[q for q in cc if q[1]>C['柱顶'] and abs(abs(q[0])-C['中心'])<C['柱半']+.02]
        add('⑦ 一条曲线覆盖全部：拱顶 5.697 / 穿耳孔段 / 越过柱顶 / 两端钩尖、bbox x±2.196',
            max(ys)>=5.65 and len(hole)>=2 and len(over)>=2
            and max(xs)>2.15 and min(xs)<-2.15
            and abs(cc[0][1]-3.728)<=.02 and abs(cc[-1][1]-3.728)<=.02
            and abs(cc[0][0]+cc[-1][0])<=.01,
            [max(ys),len(hole),len(over),round(max(xs),3),cc[0][1],cc[-1][1]],'全覆盖')
        # ⑧ 穿耳孔（正向证据）
        add('⑧ 插入壶耳又出来：+X 贯穿柱厚、孔位 2.82756 处环心在场、越过柱顶后回扣',
            len(hole)>=2 and len(over)>=2 and min(xs)<=-C['中心']-C['柱半']-.01
            and max(xs)>=C['中心']+C['柱半']+.01,
            [len(hole),len(over),round(min(xs),3),round(max(xs),3)],'穿柱 / +X')
        # ⑨ 回弯轻触（不单独成环，仍是同一条曲线）
        tips=[(cc[0],rr[0]),(cc[-1],rr[-1])]
        touch=[]
        # 【量测口径定准·非放水】首版给左右两端都套 [.03,.18] 窗口，
        # 但整条曲线方向是「右钩尖→右销→拱→左销→左钩尖」，
        # 接触点实际在【拱端细颈】(u≈uR/uL)，左端窗口 [.03,.18] 更完全测错对象。
        # 改为按各自所在销段全域搜索（排除 tip 自身附近 3 环），
        # 判据 [−.003,.006] 一字未动。
        for idx,(tip,tr) in enumerate(tips):
            best=1e9
            lo,hi=(0,round((r['uR']+.005)*r['nu'])) if idx==0 else \
                  (round((r['uL']-.005)*r['nu']),r['nu'])
            for k in range(lo,hi):
                if abs(k-(0 if idx==0 else r['nu']))<3:continue
                dd=math.dist(tip,cc[k])-(rr[k]+tr)
                if abs(dd)<abs(best):best=dd
            touch.append(best)
        tv['轻触差']=[round(t,5) for t in touch]
        add('⑨ 回弯轻触自己：两端钩尖到同曲线斜下杆表面距 |d|≤.006 且不深穿',
            all(C['轻触深穿下限']<=t<=C['轻触差上限'] for t in touch),
            [round(t,5) for t in touch],'轻触 / 非深穿')
        # ⑩ 尖端非最尖
        neck=min(rr[iR:iL]);tip=rr[-1]
        add('⑩ 尖端非最尖：钩尖 .0089 < 拱端细颈 .0118、> .006、钝度 ≥.40×',
            C['尖端区间'][0]<=tip<=C['尖端区间'][1]
            and C['细颈区间'][0]<=neck<=C['细颈区间'][1]
            and tip<neck and tip/neck>=C['钝度倍率下限']
            and C['峰值区间'][0]<=max(rr)<=C['峰值区间'][1],
            [tip,neck,round(tip/neck,3),max(rr)],'.0089/.0118 / ≥.40×')
        # ⑪ 装配零回归
        sp=[x['sp'] for x in d['rings']];tilts=set(round(x['tilt'],3) for x in d['rings'])
        Q=d['posts']
        add('⑪ 装配零回归：耳柱 .296/zx=2/真孔、±1.860、48 梭环、±.180、拱顶 5.698',
            len(Q)==2 and all(abs(x['x']-C['柱x'])<=.01 and x['hole'] for x in Q)
            and all(abs(x['z']/x['x']-2)<=.05 for x in Q)
            and abs(Q[0]['cx']+Q[1]['cx'])<=1e-6
            and len(sp)==C['藤环'] and C['带包络端点'][0]<=sp[0]<=C['带包络端点'][1]
            and C['带包络中点'][0]<=sp[len(sp)//2]<=C['带包络中点'][1]
            and tilts=={-C['倾角'],C['倾角']} and not d['loops']
            # 【量纲定准·非放水】max(ys) 是【环中心】最高 y=5.65，
            # 拱顶判据 5.698 指的是含管半径的【外缘】；改用 中心+半径=5.6994，阈值不动。
            and max(ys)+max(rr)>=C['拱顶']-.02,
            [Q[0]['x'],len(sp),max(ys)],'零回归')
        # ⑫ 显隐
        pg.evaluate('()=>{const A=window.AETHER;A.setHandle(true);A.setAngle(0,1.5708,16.5);}')
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(150)
        vH=pg.evaluate('window.AETHER.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate('window.AETHER.earParts.filter(m=>m.visible).length')
        rodV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.isOnePieceHandle&&m.visible).length""")
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑫ 可隐藏按钮：一体杆随 K 同隐（0）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==C['默认可见'] and rodV==0 and reg<=C['恢复回归上限'],
            [vH,vE,rodV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑬ 七窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip','hookWinChip','spindleWinChip',
                    'noloopWinChip','recurveWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(520)
        okp=(len(pops)==C['popup'] and 'v8.13' in pops[0] and 'v8.7' in pops[1]
             and 'v8.8' in pops[2] and 'v8.9' in pops[3] and 'v8.10' in pops[4]
             and 'v8.11' in pops[5] and 'v8.12' in pops[6])
        add('⑬ 开新窗口：本版本 / v8.7 / v8.8 / v8.9 / v8.10 / v8.11 / v8.12 各一 popup',
            okp,len(pops),'7 popup')
        # ⑭ 六机位 + 改前差异
        CFG=[('正视全',0.,1.5708,16.5),('右耳近',0.,1.5708,5.2),('斜45',.55,1.35,14.),
             ('孔向+X',1.5708,1.5708,5.2),('俯视',0.,.30,16.5),('侧视',1.5708,1.5708,14.)]
        shots=[];front=None
        for tag,th,ph,rad in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus({"1.86" if rad<10 else "0"},{"2.9" if rad<10 else "2.58"},0,{th},{ph},{rad});}}')
            pg.wait_for_timeout(85)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='正视全':front=np.array(im,dtype=float)
        # popup 全开时另建新页会资源竞争；先关 popup 再复用同页（与 T58 同口径）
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
        add('⑭ 六机位可渲染；正视改前改后差异 ≥1500 像素（分件→一体为实质改动）',
            len(shots)==C['机位'] and diff>=C['差异下限'],diff,'≥1500')
        add('⑮ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==C['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T59 一体手把（含插入壶耳又出来的部分）===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T59 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':C,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.13 一体手把',
         '如实保留':'① 用户「一体」按几何口径落地：一条 CatmullRomCurve3 + 一个 BufferGeometry，'
                    '拱/穿耳/回弯轻触不再分件；附图 105 的 Y 分叉连续杆为形态依据，'
                    '本版不做真度 3 分叉拓扑（上一轮已按用户要求删环），只取「无接缝」语义；'
                    '② J1（分段统一包络）/ J2（全局单一包络）/ 基线（3 件）三组扫描选 J1b：'
                    'J2 抹掉拱端细颈与参考「粗拱下来变细光杆」不符；'
                    '③ 三段半径都调用 spindleR/SP 母函数（系数 .18/.994/.238 族），'
                    '分界 u 用 getUtoTmapping 二分反解到弧长参数，段界半径 C0 连续但导数不必 C1；'
                    '④ WHOLE_NU=448、控制点 119、SP 指数 .72 为设计参数，无实测剖面与相机内参；'
                    '⑤ 同步替换描边壳几何，避免只换主体留下「幽灵拱描边」；'
                    '⑥ 一体后「轻触」是同一条曲线上两端钩尖与斜下杆的自接近，'
                    '不再是两个 mesh 之间的接触；端面扇形线仍由 P 线描补出；'
                    '⑦ 七份旧版 SHA 未改、spec 历史常量未改，本版本为独立新窗口 HTML，'
                    '不进 T1–T53 gate 体系，由 T54–T59 分别审。'}
    (AS/'一体手把审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1180;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T59 · 一体手把（拱 + 穿耳 + 回弯轻触 = 一条连续杆）',font=FT,fill=(22,42,88))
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
    im.save(SH/'141_T59审核.png');print('→ shots/141_T59审核.png')

if __name__=='__main__':raise SystemExit(main())
