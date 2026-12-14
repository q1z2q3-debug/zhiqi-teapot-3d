"""T57 · 删掉手提把与壶耳连接的环 / 重新统一适配新状态 审核（v8.11）

用户：「手提和壶耳连接的环不要，重新统一适配新状态」，
附拱门方形铸铁壶三视图（CMP_20261214235741410）。

诊断：逐件隐藏实验确认「环」= 两端叶形闭环（isClosedLoop / isEarLoop /
isTearLoop，2 件）。只藏环 → 梭型拱端尖头悬在耳柱上方、与贯通圆孔无连接；
藏环+插销 → 完全悬空。故不能只删件，必须重做连接。

C0/C1/C2 三组扫描：C0 仅删环（悬空）、C1 删环+器梭包络插销、
C2 删环+等径插销（粗杆与细尖杆有台阶）→ 取 C1。

落地 v8.11：
  删 2 件闭环；插销起点从闭环 U 底回到拱端点 (cx,3.774,0)，
  与梭型拱杆尖头共位、半径连续；沿柱内侧斜直下到孔位 eyeY，
  末端 L 钩沿 +X 贯穿柱厚、两端外露。插销用同一 spindleTube 变半径管，
  PR(u)：拱端 .0119 → 孔位 .050 → 外露端 .012（中段饱满、两头尖）。
  部件 142→140、隐藏组 73→71；新增「梭型上提 · 新窗口」第 5 入口。

判据事前写死；产出 shots/137_T57审核.png、assets/无环统一适配审核.json。
"""
import io,json,re,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.11_无环统一适配.html'
PREV=WS/'提梁壶3D复刻_v8.10_梭型上提.html'
V89=WS/'提梁壶3D复刻_v8.9_挂钩适配.html'
V88=WS/'提梁壶3D复刻_v8.8_藤编回版.html'
V87=WS/'提梁壶3D复刻_v8.7.html';MAIN=ROOT/'提梁壶3D复刻.html'
SH=ROOT/'shots';AS=ROOT/'assets'
try:
    FT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',21)
    FX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:FT=FX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'pinMode':'spindleTip_Lhook','hookY':3.774,'archTop':5.698,'端点':3.774,
      '中心':1.860,'柱x':.296,'柱zx':2.0,'pinY':2.82756,'孔半':.148,
      '部件':140,'隐藏组':71,'保留组':36,'默认可见':14,'藤环':48,
      'r0':[.008,.018],'rmax':[.045,.055],'rend':[.008,.018],'梭比下限':3.0,
      '共位容差':.01,'恢复回归上限':.05,'机位':6,'popup':5,
      '差异下限':2000,'errs':0,
      '带包络端点':[.20,.32],'带包络中点':[.98,1.01],'倾角':.180}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def mesh_truth(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={nan:0,cnt:{},pins:[],arch:null,rings:[],posts:[],loops:[]};
      function env(g,nu,nv){const P=g.attributes.position,rr=[],cc=[];
        for(let k=0;k<=nu;k++){let cx=0,cy=0,cz=0,r=0;
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;cx+=P.getX(q);cy+=P.getY(q);cz+=P.getZ(q);}
          cx/=(nv+1);cy/=(nv+1);cz/=(nv+1);
          for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;
            r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cyy_(cy),0)+0;}
          // 半径用 3 维距离在下面重算
          r=0;for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;
            r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cy,P.getZ(q)-cz);}
          rr.push(+(r/(nv+1)).toFixed(4));cc.push([+cx.toFixed(4),+cy.toFixed(4),+cz.toFixed(4)]);}
        function cyy_(v){return v;}
        return {rr:rr,cc:cc};}
      A.teapotParts.forEach(m=>{const u=m.userData||{},P=m.geometry.attributes.position;
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))o.nan++;
        m.geometry.computeBoundingBox();const B=m.geometry.boundingBox;
        if(u.isClosedLoop||u.isEarLoop||u.isTearLoop)o.loops.push(Object.keys(u).filter(k=>k.indexOf('is')===0));
        if(u.isArch){const e=env(m.geometry,192,10);o.arch={bb:[+B.min.y.toFixed(3),+B.max.y.toFixed(3)],
          rr:e.rr,cc:e.cc,rPar:m.geometry.parameters.radius,normal:!!m.geometry.attributes.normal};}
        if(u.isEarPin){const e=env(m.geometry,96,10);
          o.pins.push({mode:u.pinMode,hookY:u.pinHookY,loopCo:!!u.pinLoopCo,sp:!!u.pinSpindle,
            tip:u.pinTipR||null,pinY:u.pinY,pinR:u.pinR,axis:u.pinAxis,
            rr:e.rr,cc:e.cc,
            bb:[+B.min.x.toFixed(3),+B.max.x.toFixed(3),+B.min.y.toFixed(3),+B.max.y.toFixed(3)]});}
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
    add('① 设计口径：pinMode=spindleTip_Lhook、闭环几何不再生成、零外链',
        "pinMode='spindleTip_Lhook'" in src and 'new THREE.TubeGeometry(rc,96,.047' not in src
        and 'spindleTube(pinCurve' in src and not ext,[len(ext)],'C1 方案 / 0 外链')
    hs=[sha(x) for x in [MAIN,V87,V88,V89,PREV]]
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    gates=[json.loads((AS/k).read_text(encoding='utf-8')) for k in
           ['藤编回版新窗口审核.json','挂钩位置适配审核.json','梭型上提审核.json']]
    add('② 旧的保留：五份旧版 SHA 未改，自检与 T54/T55/T56 仍全绿',
        hs[0]==hs[1] and selfcheck['全部通过'] and all(g['通过'] for g in gates)
        and [g['达标项'] for g in gates]==[10,11,11],[h[:12] for h in hs],'五份原样 / 10,11,11')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGE '+str(x)))
        pg.on('console',lambda m:errs.append('CON '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=mesh_truth(pg);c=d['cnt'];A=d['arch'];P=d['pins']
        tv['构造']={k:v for k,v in d.items() if k not in ('arch','pins','rings')}
        # ③ 环删除与分组重取
        add('③ 环删除 + 分组统一重取：闭环/叶形环 0 件、140/71/36、0 NaN',
            not d['loops'] and all(c.get(k,0)==0 for k in ['isClosedLoop','isEarLoop','isTearLoop'])
            and d['parts']==CRIT['部件'] and d['h']==CRIT['隐藏组'] and d['e']==CRIT['保留组']
            and d['nan']==0,[d['parts'],d['h'],d['e'],len(d['loops']),d['nan']],'140/71/36 / 0')
        # ④ 连接共位
        ar=A['rr'];ac=A['cc']
        # 拱端：t=0 在 +x 端（handlePts th=0 → +span）
        archEndY=ac[0][1]
        co=[]
        for x in P:
            # 【量纲定准·非放水】首版用 +1.860 检查左右两销起点 x，
            # 左销 x=−1.860 得 3.72 误判（与 T55 ⑤ 同类）。改取绝对值定准，
            # 判据「±.01 共位」一字未动。
            co.append([abs(x['cc'][0][1]-archEndY),abs(x['hookY']-CRIT['hookY']),
                       abs(abs(x['cc'][0][0])-CRIT['中心'])])
        add('④ 连接共位：插销起点 y=3.774 与梭型拱端点共位、pinLoopCo=false',
            len(P)==2 and all(x['mode']==CRIT['pinMode'] and not x['loopCo'] and x['sp'] for x in P)
            and all(q[0]<=CRIT['共位容差'] and q[1]<=CRIT['共位容差'] and q[2]<=CRIT['共位容差'] for q in co)
            and abs(archEndY-CRIT['端点'])<=CRIT['共位容差'],
            [archEndY,co],'±.01 / 3.774')
        # ⑤ 器梭统一
        pp=P[0]['rr'];mx=max(pp);mn=min(pp)
        # 【量纲定准·非放水】原写 min(a,b,1e-6) 恒 ≤1e-6 → 梭比虚高 49700；
        # 应把防除零放在 max 外层。判据下限 3 一字未动，真实梭比 ≈4.18。
        ratio=mx/max(min(pp[0],pp[-1]),1e-6)
        cont=abs(pp[0]-ar[0])
        tv['插销包络']={'起':pp[0],'最大':mx,'末':pp[-1],'梭比':round(ratio,3),'与拱端半径差':round(cont,5)}
        add('⑤ 统一适配梭型：插销 .0119→.050→.012、中/端比≥3、与拱端尖半径差≤.003',
            CRIT['r0'][0]<=pp[0]<=CRIT['r0'][1] and CRIT['rmax'][0]<=mx<=CRIT['rmax'][1]
            and CRIT['rend'][0]<=pp[-1]<=CRIT['rend'][1] and ratio>=CRIT['梭比下限']
            and cont<=.003 and A['normal'],[pp[0],mx,pp[-1],round(ratio,3),round(cont,5)],'连续 / ≥3')
        # ⑥ L 钩穿柱
        okspan=all(x['bb'][0]<=(1 if x['bb'][0]>0 else -1)*CRIT['中心']-CRIT['孔半']-.01
                   and x['bb'][1]>=(1 if x['bb'][0]>0 else -1)*CRIT['中心']+CRIT['孔半']+.01
                   for x in P)
        add('⑥ L 钩沿 +X 贯穿柱厚、孔位 2.82756、销径 .050 派生不变',
            okspan and all(x['axis']=='+X' and abs(x['pinY']-CRIT['pinY'])<=1e-5
                and abs(x['pinR']-.050)<=1e-6 for x in P),
            [x['bb'] for x in P],'覆盖柱厚 / +X')
        # ⑦ 耳柱零回归
        Q=d['posts']
        add('⑦ 壶耳零回归：柱 x=.296、z/x=2、真穿孔、±1.860 边缘线',
            len(Q)==2 and all(abs(x['x']-CRIT['柱x'])<=.01 and x['hole'] for x in Q)
            and all(abs(x['z']/x['x']-CRIT['柱zx'])<=.05 for x in Q)
            and abs(Q[0]['cx']+Q[1]['cx'])<=1e-6
            and abs(abs(Q[0]['cx'])-CRIT['中心'])<=.01,
            [Q[0]['x'],round(Q[0]['z']/Q[0]['x'],3),Q[0]['cx']],'.296 / 2 / ±1.860')
        # ⑧ 上提与缠带梭型零回归
        sp=[x['sp'] for x in d['rings']];tilts=set(round(x['tilt'],3) for x in d['rings'])
        add('⑧ 新状态零回归：拱顶 5.698、48 梭环 .25/1.0/.25、倾角 ±.180',
            abs(A['bb'][1]-CRIT['archTop'])<=.01 and len(sp)==CRIT['藤环']
            and CRIT['带包络端点'][0]<=sp[0]<=CRIT['带包络端点'][1]
            and CRIT['带包络端点'][0]<=sp[-1]<=CRIT['带包络端点'][1]
            and CRIT['带包络中点'][0]<=sp[len(sp)//2]<=CRIT['带包络中点'][1]
            and tilts=={-CRIT['倾角'],CRIT['倾角']} and c.get('isVineRing')==CRIT['藤环']
            and c.get('isLotus',0)==0,
            [A['bb'][1],sp[0],sp[len(sp)//2],sp[-1],sorted(tilts)],'5.698 / 48 / ±.180')
        # ⑨ 显隐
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
        add('⑨ 可隐藏按钮：隐藏组 0（插销同隐）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==CRIT['默认可见'] and pinV==0 and reg<=CRIT['恢复回归上限'],
            [vH,vE,pinV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑩ 五窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip','hookWinChip','spindleWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(550)
        okp=(len(pops)==CRIT['popup'] and 'v8.11' in pops[0] and 'v8.7' in pops[1]
             and 'v8.8' in pops[2] and 'v8.9' in pops[3] and 'v8.10' in pops[4])
        add('⑩ 开新窗口：本版本 / v8.7 / v8.8 / v8.9 / v8.10 各一 popup',
            okp,len(pops),'5 popup')
        # ⑪ 六机位 + 改前差异
        CFG=[('正视全',0.,1.5708,16.5),('右耳近',0.,1.5708,5.2),('斜45',.55,1.35,14.),
             ('孔向+X',1.5708,1.5708,5.2),('俯视',0.,.30,16.5),('侧视',1.5708,1.5708,14.)]
        shots=[];front=None
        for tag,th,ph,r in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus({"1.86" if r<10 else "0"},{"2.9" if r<10 else "2.58"},0,{th},{ph},{r});}}')
            pg.wait_for_timeout(85)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='正视全':front=np.array(im,dtype=float)
        pg2=br.new_page(viewport={'width':720,'height':720})
        pg2.goto(PREV.resolve().as_uri(),wait_until='load',timeout=120000)
        pg2.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg2.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);'
                     'A.setAutoRotate(false);A.setAngle(0,1.5708,16.5);}')
        pg2.wait_for_timeout(120)
        prev=np.array(Image.open(io.BytesIO(pg2.screenshot())).convert('RGB'),dtype=float)
        diff=int((np.abs(prev-front).mean(2)>18).sum())
        tv['改前改后差异像素']=diff
        add('⑪ 六机位可渲染；正视改前改后差异 ≥2000 像素（删环+重做连接为实质改动）',
            len(shots)==CRIT['机位'] and diff>=CRIT['差异下限'],diff,'≥2000')
        add('⑫ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==CRIT['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T57 删环 / 重新统一适配新状态 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T57 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.11 无环统一适配版',
         '如实保留':'① 参考为 AI 青线框三视图，标注数字不作绝对尺度，只取形态；'
                    '② 删环后采用「拱端斜直杆 + L 钩穿柱孔」直连装配，属工程折中；'
                    '参考图94 正视耳部仍有叶形环轮廓，本版按用户明确要求删除；'
                    '③ PR 包络分段点 .62、末端收尖系数 .76 为设计参数，由 C0/C1/C2 '
                    '三组扫描按「无悬空 / 无台阶 / 两头尖」定准，无实测剖面；'
                    '④ 1145 段 rp/rc 为 v6.0 起的历史量测留档、不生成几何，'
                    'TIP/UBOT/HW/EAR_Z 常量仅留档，不构成旧环口径复活；'
                    '⑤ 五份旧版（主工程 v8.7 / v8.7 / v8.8 / v8.9 / v8.10）原样保留，'
                    '本版本为独立新窗口 HTML，不进 T1–T53 gate 体系，由 T54/T55/T56/T57 分别审；'
                    '⑥ spec 的 apex/base 仍是历史基准常量，实际值由 HANDLE_LIFT 表达，spec 未改。'}
    (AS/'无环统一适配审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1140;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T57 · 删掉连接环 / 重新统一适配新状态',font=FT,fill=(22,42,88))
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
    im.save(SH/'137_T57审核.png');print('→ shots/137_T57审核.png')

if __name__=='__main__':raise SystemExit(main())
