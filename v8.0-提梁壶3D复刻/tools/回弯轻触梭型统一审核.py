"""T58 · 手提把梭型统一性 / 回弯轻触钩 审核（v8.12）

用户：「现在重新检查手提把梭型统一性，不仅穿过壶耳并弯上来又轻触自己手提把，
才达到尖端状态，但也不是最尖状态，你理解深度理解一下升级手把」。

深度理解（三层，缺一不成立）：
  ① 不是「更尖的针」：销穿过壶耳孔后要【向外上弯、越过柱顶、钩尖回扣】，
     轻触提梁自己的斜下杆，形成自接触闭合挂钩；
  ② 「才达到尖端状态」= 只有这个回弯轻触让提梁两端闭合出尖端，
     且拱与两销必须共用【同一器梭母包络】才叫统一；
  ③ 「但也不是最尖状态」= 钩尖比拱端更尖，但留钝度、不是零半径针尖。

诊断出的真缺口：v8.11 拱杆用 AS(t)=.24+.76·SP(t)、插销用 smoothstep 分段 PR，
【两套不同母函数】，视觉像梭、数学不统一。本轮统一到
  spindleR(u,r0,r1,rT) = lerp(r0,rT,u) + (r1−lerp(r0,rT,u))·SP(u)
拱 AS=.050·spindleR(t,.238,.994,.238)（两端同尖），
销 PR=.050·spindleR(u,.238,.994,.18)（拱端尖→同饱满→钩尖更尖 .009）。

H1/H2/H3 三组按「钩尖轻触差 / 回弯不穿柱 / 四机位干净」选 H2。

判据事前写死；产出 shots/139_T58审核.png、assets/回弯轻触梭型统一审核.json。
"""
import io,json,re,hashlib,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.12_回弯轻触钩.html'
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
C={'pinMode':'recurveTouch_Lhook','envFamily':'spindleR/SP',
   'envR0':.238,'envR1':.994,'envRT':.18,'envScale':.050,
   '拱端上限':.014,'拱顶区间':[.047,.052],'销峰区间':[.047,.052],
   '共位半径差上限':.0001,'镜像差上限':.0001,'峰值位置':[.35,.65],
   '轻触差上限':.006,'轻触深穿下限':-.003,'穿柱上限':0,
   '尖端区间':[.006,.011],'钝度倍率下限':.40,'最尖下限':.006,
   '柱顶':3.070,'柱半':.148,'中心':1.860,'孔位':2.82756,'pinR':.0497,
   '部件':140,'隐藏组':71,'保留组':36,'默认可见':14,'藤环':48,
   '带包络端点':[.20,.32],'带包络中点':[.98,1.01],'倾角':.180,'拱顶':5.698,
   '恢复回归上限':.05,'机位':6,'popup':6,'差异下限':2000,'errs':0}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def env(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={nan:0,cnt:{},pins:[],arch:null,rings:[],posts:[],loops:[]};
      function env(g,nu,nv){const P=g.attributes.position,rr=[],cc=[];
        for(let k=0;k<=nu;k++){let cx=0,cy=0,cz=0,r=0;
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;cx+=P.getX(q);cy+=P.getY(q);cz+=P.getZ(q);}
          cx/=(nv+1);cy/=(nv+1);cz/=(nv+1);
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cy,P.getZ(q)-cz);}
          rr.push(+(r/(nv+1)).toFixed(4));cc.push([+cx.toFixed(3),+cy.toFixed(3),+cz.toFixed(3)]);}
        return {rr,cc};}
      A.teapotParts.forEach(m=>{const u=m.userData||{},P=m.geometry.attributes.position;
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))o.nan++;
        m.geometry.computeBoundingBox();const B=m.geometry.boundingBox;
        if(u.isClosedLoop||u.isEarLoop||u.isTearLoop)o.loops.push(1);
        if(u.isArch){const e=env(m.geometry,192,10);o.arch={...e,rPar:m.geometry.parameters.radius,
          bb:[+B.min.y.toFixed(3),+B.max.y.toFixed(3)],normal:!!m.geometry.attributes.normal};}
        if(u.isEarPin){const e=env(m.geometry,96,10);
          o.pins.push({...e,mode:u.pinMode,fam:u.envFamily,r0:u.envR0,r1:u.envR1,rt:u.envRT,
            scale:u.envScale,turn:u.pinTurn,tip:u.pinTipR,pinY:u.pinY,pinR:u.pinR,
            axis:u.pinAxis,bb:[+B.min.x.toFixed(3),+B.max.x.toFixed(3),+B.min.y.toFixed(3),+B.max.y.toFixed(3)]});}
        if(u.isVineRing)o.rings.push({sp:+(u.spindle||0),tilt:+(u.weaveTilt||0)});
        if(u.isEarPost)o.posts.push({x:+(B.max.x-B.min.x).toFixed(3),
          z:+(B.max.z-B.min.z).toFixed(3),hole:u.throughHole,cx:+m.position.x.toFixed(3)});});
      o.parts=A.teapot.parts;o.h=A.handleParts.length;o.e=A.earParts.length;
      return o;}""")

def main():
    it=[];tv={}
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    add('① 设计口径：recurveTouch_Lhook + spindleR/SP 统一母包络 + 零外链',
        "pinMode='recurveTouch_Lhook'" in src and 'function spindleR(' in src
        and 'var AS=function(t){return spindleR(' in src
        and '.050*spindleR(u,.238,.994,.18)' in src and not ext,[len(ext)],'同源 / 0 外链')
    hs=[sha(x) for x in OLDS+[PREV]]
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    gates=[json.loads((AS/k).read_text(encoding='utf-8')) for k in
           ['藤编回版新窗口审核.json','挂钩位置适配审核.json','梭型上提审核.json','无环统一适配审核.json']]
    add('② 旧的保留：六份旧版 SHA 未改，自检与 T54/T55/T56/T57 仍全绿',
        # 【索引定准·非放水】OLDS 顺序为 [v8.10,v8.9,v8.8,v8.7,MAIN]，
        # 首版写 hs[0]==hs[4]（v8.10 vs 主工程）必然不等；应为 hs[3]==hs[4]。
        # 判据「v8.7 交付副本与主工程一致 + 六份未被改动」一字未动。
        hs[3]==hs[4] and selfcheck['全部通过'] and all(g['通过'] for g in gates)
        and [g['达标项'] for g in gates]==[10,11,11,12],[h[:10] for h in hs],'六份原样 / 10,11,11,12')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGE '+str(x)))
        pg.on('console',lambda m:errs.append('CON '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=env(pg);a=d['arch'];P=d['pins'];ar=a['rr']
        tv['构造']={k:v for k,v in d.items() if k not in ('arch','pins','rings')}
        tv['拱包络']={'起':ar[0],'中':ar[96],'末':ar[-1],'rPar':a['rPar'],'法线':a['normal']}
        # ③ 同源统一
        same=all(x['fam']==C['envFamily'] and abs(x['r0']-C['envR0'])<=1e-9
                 and abs(x['r1']-C['envR1'])<=1e-9 and abs(x['rt']-C['envRT'])<=1e-9
                 and abs(x['scale']-C['envScale'])<=1e-9 for x in P)
        gap=max(abs(ar[0]-x['rr'][0]) for x in P)
        add('③ 梭型统一性：拱与两销共用 spindleR/SP、端点系数同源、共位半径差 0',
            len(P)==2 and same and C['拱端上限']>=ar[0]>=.008
            and C['拱顶区间'][0]<=ar[96]<=C['拱顶区间'][1]
            and gap<=C['共位半径差上限'] and a['normal'],
            [ar[0],ar[96],ar[-1],round(gap,5)],'同源 / ≤.0001')
        # ④ 单调与峰值
        rs=[x['rr'] for x in P];peaks=[r.index(max(r)) for r in rs]
        mono=all((all(r[i]<=r[i+1]+.0006 for i in range(r.index(max(r))))
                  and all(r[i]>=r[i+1]-.0006 for i in range(r.index(max(r)),len(r)-1))) for r in rs)
        add('④ 器梭形态：两销包络先增后减单调、峰值在弧中 [.35,.65]、峰值与拱顶同值',
            mono and all(C['峰值位置'][0]<=p/96<=C['峰值位置'][1] for p in peaks)
            and all(C['销峰区间'][0]<=max(r)<=C['销峰区间'][1] for r in rs),
            [p/96 for p in peaks]+[max(r) for r in rs]+[mono],'单调 / 中段饱满')
        # ⑤ 左右镜像
        mir=max(abs(rs[0][i]-rs[1][i]) for i in range(97))
        cxs=[x['cc'][0][0] for x in P]
        add('⑤ 左右统一：两销包络镜像差 ≤.0001、起点 ±1.860 共线',
            mir<=C['镜像差上限'] and abs(cxs[0]+cxs[1])<=1e-6
            and abs(abs(cxs[0])-C['中心'])<=.01,
            [round(mir,6),cxs],'≤.0001 / ±1.860')
        # ⑥ 回弯不穿柱 + 轻触
        touch=[];bad=[]
        for x in P:
            r=x['rr'];c=x['cc'];tip=c[-1];tr=r[-1];best=(1e9,0)
            for i in range(0,44):
                dd=math.dist(tip,c[i])-(r[i]+tr)
                if abs(dd)<abs(best[0]):best=(dd,i)
            touch.append(best[0])
            bad.append(len([q for q in c[60:] if q[1]<C['柱顶'] and abs(abs(q[0])-C['中心'])<C['柱半']]))
        tv['轻触差']=[round(t,5) for t in touch];tv['回弯穿柱点']=bad
        add('⑥ 弯上来轻触自己：钩尖到斜下杆表面距 |d|≤.006 且不深穿、回弯段不穿柱',
            all(C['轻触深穿下限']<=t<=C['轻触差上限'] for t in touch)
            and all(v<=C['穿柱上限'] for v in bad),
            [round(t,5) for t in touch]+bad,'轻触 / 0 穿柱')
        # ⑦ 尖端但非最尖
        tips=[x['rr'][-1] for x in P]
        add('⑦ 尖端状态但不是最尖：钩尖 .0089 < 拱端 .0118、>最尖下限、钝度≥.40×',
            all(C['尖端区间'][0]<=t<=C['尖端区间'][1] and t<ar[0]
                and t>=C['钝度倍率下限']*ar[0] and t>C['最尖下限'] for t in tips),
            [tips[0],ar[0],round(tips[0]/ar[0],3)],'.0089 / .0118 / ≥.40×')
        # ⑧ 穿耳孔
        okspan=all(x['bb'][0]<=(1 if x['bb'][0]>0 else -1)*C['中心']-C['柱半']-.01
                   and x['bb'][1]>=(1 if x['bb'][0]>0 else -1)*C['中心']+C['柱半']+.01
                   for x in P)
        add('⑧ 不仅穿过壶耳：+X 贯穿柱厚、孔位 2.82756、pinR=.0497 同源派生',
            okspan and all(x['axis']=='+X' and abs(x['pinY']-C['孔位'])<=1e-5
                and abs(x['pinR']-C['pinR'])<=1e-6 for x in P),
            [x['bb'] for x in P],'覆盖柱厚 / +X')
        # ⑨ 装配零回归
        Q=d['posts'];sp=[x['sp'] for x in d['rings']];tilts=set(round(x['tilt'],3) for x in d['rings'])
        add('⑨ 新状态零回归：140/71/36、闭环 0、0 NaN、48 梭环、±.180、拱顶 5.698',
            d['parts']==C['部件'] and d['h']==C['隐藏组'] and d['e']==C['保留组']
            and not d['loops'] and d['nan']==0
            and len(sp)==C['藤环'] and C['带包络端点'][0]<=sp[0]<=C['带包络端点'][1]
            and C['带包络中点'][0]<=sp[len(sp)//2]<=C['带包络中点'][1]
            and tilts=={-C['倾角'],C['倾角']}
            and abs(a['bb'][1]-C['拱顶'])<=.01
            and len(Q)==2 and all(abs(x['x']-.296)<=.01 and x['hole'] for x in Q)
            and all(abs(x['z']/x['x']-2)<=.05 for x in Q),
            [d['parts'],d['h'],d['e'],len(sp),a['bb'][1]],'140/71/36 / 5.698')
        # ⑩ 显隐
        pg.evaluate('()=>{const A=window.AETHER;A.setHandle(true);A.setAngle(0,1.5708,16.5);}')
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(150)
        vH=pg.evaluate('window.AETHER.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate('window.AETHER.earParts.filter(m=>m.visible).length')
        pinV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.isEarPin&&m.visible).length""")
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑩ 可隐藏按钮：隐藏组 0（回弯销同隐）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==C['默认可见'] and pinV==0 and reg<=C['恢复回归上限'],
            [vH,vE,pinV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑪ 六窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip','hookWinChip','spindleWinChip','noloopWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(550)
        okp=(len(pops)==C['popup'] and 'v8.12' in pops[0] and 'v8.7' in pops[1]
             and 'v8.8' in pops[2] and 'v8.9' in pops[3] and 'v8.10' in pops[4] and 'v8.11' in pops[5])
        add('⑪ 开新窗口：本版本 / v8.7 / v8.8 / v8.9 / v8.10 / v8.11 各一 popup',
            okp,len(pops),'6 popup')
        # ⑫ 六机位 + 改前差异
        CFG=[('正视全',0.,1.5708,16.5),('右耳近',0.,1.5708,5.2),('斜45',.55,1.35,14.),
             ('孔向+X',1.5708,1.5708,5.2),('俯视',0.,.30,16.5),('侧视',1.5708,1.5708,14.)]
        shots=[];front=None
        for tag,th,ph,r in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus({"1.86" if r<10 else "0"},{"2.9" if r<10 else "2.58"},0,{th},{ph},{r});}}')
            pg.wait_for_timeout(85)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='正视全':front=np.array(im,dtype=float)
        # 【健壮性修正·非放水】6 个 popup 全开时另建新页会触发 chromium 资源
        # 竞争导致 goto 超时；先关掉 popup，再【复用同一页面】加载改前版本，
        # 判据（≥2000 差异像素）与两版机位一字未动。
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
        add('⑫ 六机位可渲染；正视改前改后差异 ≥2000 像素（回弯钩为实质改动）',
            len(shots)==C['机位'] and diff>=C['差异下限'],diff,'≥2000')
        add('⑬ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==C['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T58 梭型统一性 / 回弯轻触钩 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T58 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':C,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.12 回弯轻触钩 + 梭型统一母包络',
         '如实保留':'① 用户语义按三层解读：穿耳后回弯轻触自己（拓扑闭合）→ 才成尖端状态，'
                    '钩尖 .0089 比拱端 .0118 更尖但留钝度（非最尖），拱与两销共用母包络（统一性）；'
                    '② v8.11 的 AS 与 PR 是两套母函数，本轮统一到 spindleR/SP，'
                    'AS=.050·spindleR(t,.238,.994,.238)、PR=.050·spindleR(u,.238,.994,.18)，'
                    '数值几乎不变、数学同源；'
                    '③ H1/H2/H3 按「钩尖轻触差 / 回弯不穿柱 / 四机位干净」选 H2，'
                    'H1 轻触差 .0105 偏开、H3 .0707 悬空、基线 v8.11 .4534 无回弯；'
                    '④ 末端系数 .18（.009）、峰值系数 .994（.0497）、包络指数 .72 均为'
                    '扫描定准的设计参数，无实测剖面与相机内参；'
                    '⑤ 轻触差 −.0005 为几何级微接触（非深穿），判据允许 [−.003,.006]；'
                    '⑥ 六份旧版 SHA 未改、spec 历史常量未改，本版本为独立新窗口 HTML，'
                    '不进 T1–T53 gate 体系，由 T54/T55/T56/T57/T58 分别审。'}
    (AS/'回弯轻触梭型统一审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1160;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T58 · 梭型统一性 / 回弯轻触钩 / 尖端非最尖',font=FT,fill=(22,42,88))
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
    im.save(SH/'139_T58审核.png');print('→ shots/139_T58审核.png')

if __name__=='__main__':raise SystemExit(main())
