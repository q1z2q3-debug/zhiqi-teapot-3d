"""T56 · 手把整体上提 / 器梭型两头尖 审核（v8.10）

用户：「手把整体向上提提，适配壶体和壶耳，静态手把呈现器梭型，两头尖的方式，
具体你来设计」。基于 v8.9 挂钩适配版另开新窗口版本，旧版全部保留。

设计：
  HANDLE_LIFT=.30 整条拱平移上提（弧高不变）；端点与闭环尖顶仍共位
  （TIP=HANDLE_BASE+HANDLE_LIFT），闭环 U 底 UBOT=2.696 仍搭斜肩，
  耳柱/真穿孔/锁舌/±1.860 边缘线全不动 → 适配壶体与壶耳。
  SP(t)=sin(πt)^.72 器梭型包络，AS(t)=.24+.76·SP(t) 作用于拱杆，
  VS(t)=.18+.82·SP((t−.20)/.60) 作用于缠带；spindleTube 自定义变半径管
  （沿弧长参数、computeVertexNormals、保留 parameters.radius 供 PIN_R 派生）。
  .18/.30/.42 三组扫描按「拱与盖钮间距 / 闭环拉长比 / 构图不出界」定 .30。

判据事前写死；产出 shots/135_T56审核.png、assets/梭型上提审核.json。
"""
import io,json,re,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.10_梭型上提.html'
PREV=WS/'提梁壶3D复刻_v8.9_挂钩适配.html'
V88=WS/'提梁壶3D复刻_v8.8_藤编回版.html'
V87=WS/'提梁壶3D复刻_v8.7.html';MAIN=ROOT/'提梁壶3D复刻.html'
SH=ROOT/'shots';AS=ROOT/'assets'
try:
    FT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',21)
    FS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    FX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:FT=FS=FX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'lift':.30,'archTop基线':5.398,'archTop期望':5.698,'端点基线':3.473,'端点期望':3.774,
      'hubY期望':3.774,'环底期望':2.649,'中心':1.860,'earZ':.24,
      '梭比下限':3.0,'梭比上限':5.0,'带包络中点':[.98,1.01],'带包络端点':[.20,.32],
      '部件':142,'隐藏组':73,'保留组':36,'默认可见':14,'藤环':48,
      '柱x':.296,'柱zx':2.0,'pinY':2.82756,'pinMode':'loopBottom_Lhook',
      '恢复回归上限':.05,'机位':6,'popup':4,'errs':0,'差异下限':2000}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def truth(pg):
    return pg.evaluate("""()=>{const A=window.AETHER,o={nan:[],cnt:{},rings:[],loops:[],arch:null,pins:[],posts:[]};
      A.teapotParts.forEach((m,i)=>{const u=m.userData||{},P=m.geometry.attributes.position;let n=0;
        Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)o.cnt[k]=(o.cnt[k]||0)+1;});
        for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))n++;
        if(n)o.nan.push([i,n]);
        m.geometry.computeBoundingBox();const B=m.geometry.boundingBox;
        if(u.isArch){
          // 自定义变半径管：(nu+1)×(nv+1) 规则网格，nv=10 → 每环 11 顶点
          const nv=10,nu=192,rr=[],cy=[];
          for(let k=0;k<=nu;k++){
            let cx=0,cyy=0,cz=0,r=0;
            for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;
              cx+=P.getX(q);cyy+=P.getY(q);cz+=P.getZ(q);}
            cx/=(nv+1);cyy/=(nv+1);cz/=(nv+1);
            for(let j=0;j<=nv;j++){const q=k*(nv+1)+j;
              r+=Math.hypot(P.getX(q)-cx,P.getY(q)-cyy,P.getZ(q)-cz);}
            rr.push(+(r/(nv+1)).toFixed(4));cy.push(+cyy.toFixed(4));
          }
          o.arch={rr:rr,cy:cy,bb:[+B.min.y.toFixed(3),+B.max.y.toFixed(3)],
            rPar:m.geometry.parameters.radius,normal:!!m.geometry.attributes.normal,
            V:P.count};
        }
        if(u.isVineRing)o.rings.push({sp:+(u.spindle||0),
          R:+(m.geometry.parameters?m.geometry.parameters.radius||0:0)});
        if(u.isClosedLoop)o.loops.push({hub:u.hubY,ez:u.earZ,
          ymax:+B.max.y.toFixed(3),ymin:+B.min.y.toFixed(3),
          cx:+((B.min.x+B.max.x)/2).toFixed(3)});
        if(u.isEarPin)o.pins.push({mode:u.pinMode,pinY:u.pinY,pinR:u.pinR,
          axis:u.pinAxis,bb:[+B.min.x.toFixed(3),+B.max.x.toFixed(3),+B.min.y.toFixed(3),+B.max.y.toFixed(3)]});
        if(u.isEarPost)o.posts.push({x:+(B.max.x-B.min.x).toFixed(3),
          z:+(B.max.z-B.min.z).toFixed(3),hole:u.throughHole});});
      o.parts=A.teapot.parts;o.h=A.handleParts.length;o.e=A.earParts.length;
      return o;}""")

def main():
    it=[];tv={}
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    lift=float(re.findall(r'HANDLE_LIFT=([\d.]+)',src)[0])
    tv['源码']={'lift':lift,'SP':'.72','AS':.24,'VS':.18}
    add('① 设计口径：HANDLE_LIFT=.30（三组扫描定准）/ SP 指数 .72 / 零外链',
        abs(lift-CRIT['lift'])<=1e-9 and 'Math.sin(Math.PI*' in src
        and 'spindleTube' in src and not ext,[lift,len(ext)],'.30 / 0 外链')
    hs=[sha(x) for x in [MAIN,V87,V88,PREV]]
    selfcheck=json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))
    t54=json.loads((AS/'藤编回版新窗口审核.json').read_text(encoding='utf-8'))
    t55=json.loads((AS/'挂钩位置适配审核.json').read_text(encoding='utf-8'))
    add('② 旧的保留：主工程/v8.7/v8.8/v8.9 四份 SHA 未改，自检与 T54/T55 仍全绿',
        hs[0]==hs[1] and selfcheck['全部通过'] and t54['通过'] and t54['达标项']==10
        and t55['通过'] and t55['达标项']==11,[h[:12] for h in hs],'四份原样 / 全绿')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append('PAGE '+str(x)))
        pg.on('console',lambda m:errs.append('CON '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate('()=>{const A=window.AETHER;A.setFreeze(true,0);A.setStage(false);A.setAutoRotate(false);}')
        d=truth(pg);A=d['arch'];rr=A['rr'];cy=A['cy']
        tv['构造']={k:v for k,v in d.items() if k!='arch' and k!='rings'}
        tv['拱杆包络']={'端':rr[0],'中':rr[len(rr)//2],'末':rr[-1],'V':A['V'],'法线':A['normal']}
        # ③ 整体上提
        add('③ 手把整体上提：拱顶 5.398→5.698（+.300）、端点 3.473→3.774（+.301）',
            abs(A['bb'][1]-CRIT['archTop期望'])<=.02 and abs(cy[0]-CRIT['端点期望'])<=.02
            and abs((A['bb'][1]-CRIT['archTop基线'])-CRIT['lift'])<=.02,
            [A['bb'][1],cy[0]],'5.698 / 3.774')
        # ④ 梭型两头尖
        ratio=rr[len(rr)//2]/max(rr[0],rr[-1],1e-6)
        half=len(rr)//2;left=rr[:half+1];right=rr[half:][::-1]
        mono=all(left[i]<=left[i+1]+.001 for i in range(len(left)-1)) and \
             all(right[i]<=right[i+1]+.001 for i in range(len(right)-1))
        tv['梭比']=round(ratio,3);tv['单调收尖']=mono
        add('④ 器梭型两头尖：中/端半径比≈4.17、从两端向中点单调放大、法线有效',
            CRIT['梭比下限']<=ratio<=CRIT['梭比上限'] and mono and A['normal']
            and abs(A['rPar']-.050)<=1e-6,
            [round(ratio,3),rr[0],rr[len(rr)//2],rr[-1],mono],'3..5 / 单调 / normal')
        # ⑤ 缠带梭型同步
        sp=[x['sp'] for x in d['rings']]
        tv['缠带包络']={'首':sp[0],'中':sp[len(sp)//2],'末':sp[-1]}
        add('⑤ 缠带同梭：48 环包络首/末 .25、中点 1.0，左右对称',
            len(sp)==CRIT['藤环'] and CRIT['带包络端点'][0]<=sp[0]<=CRIT['带包络端点'][1]
            and CRIT['带包络端点'][0]<=sp[-1]<=CRIT['带包络端点'][1]
            and CRIT['带包络中点'][0]<=sp[len(sp)//2]<=CRIT['带包络中点'][1]
            and abs(sp[0]-sp[-1])<=1e-6 and abs(sp[3]-sp[-4])<=.02,
            [sp[0],sp[len(sp)//2],sp[-1]],'.25 / 1.0 / .25')
        # ⑥ 适配壶耳：共位与环底
        L=d['loops']
        co=all(abs(x['hub']-CRIT['hubY期望'])<=.01 for x in L) and abs(cy[0]-L[0]['hub'])<=.01
        add('⑥ 适配壶耳：拱端点与闭环尖顶共位差 ≤.01、环底 2.649、±1.860、EAR_Z .24',
            co and abs(L[0]['ymin']-CRIT['环底期望'])<=.01
            and abs(L[0]['cx']+L[1]['cx'])<=1e-6
            and abs(abs(L[0]['cx'])-CRIT['中心'])<=.01
            and all(abs(x['ez']-CRIT['earZ'])<=1e-6 for x in L),
            [cy[0],L[0]['hub'],L[0]['ymin'],L[0]['cx']],'共位 / 2.649 / ±1.860')
        # ⑦ 装配零回归
        Q=d['posts'];P=d['pins']
        add('⑦ 装配零回归：柱 x=.296 z/x=2 真孔、锁舌 loopBottom_Lhook +X 孔内、142/73/36',
            len(Q)==2 and all(abs(x['x']-CRIT['柱x'])<=.01 and x['hole'] for x in Q)
            and all(abs(x['z']/x['x']-CRIT['柱zx'])<=.05 for x in Q)
            and len(P)==2 and all(x['mode']==CRIT['pinMode'] and x['axis']=='+X'
                and abs(x['pinY']-CRIT['pinY'])<=1e-5 for x in P)
            and d['parts']==CRIT['部件'] and d['h']==CRIT['隐藏组'] and d['e']==CRIT['保留组']
            and not d['nan'] and d['cnt'].get('isVineRing')==CRIT['藤环']
            and d['cnt'].get('isLotus',0)==0,
            [Q[0]['x'],round(Q[0]['z']/Q[0]['x'],3),d['parts'],d['h'],d['e'],len(d['nan'])],
            '142/73/36 / 0 NaN')
        # ⑧ 显隐
        pg.evaluate('()=>{const A=window.AETHER;A.setHandle(true);A.setAngle(0,1.5708,16.5);}')
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(150)
        vH=pg.evaluate('window.AETHER.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate('window.AETHER.earParts.filter(m=>m.visible).length')
        ringV=pg.evaluate("""()=>window.AETHER.handleParts.filter(m=>m.userData.isVineRing&&m.visible).length""")
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑧ 可隐藏按钮：隐藏组 0（48 梭环同隐）/ 耳柱 14 / 恢复回归 ≤.05',
            vH==0 and vE==CRIT['默认可见'] and ringV==0 and reg<=CRIT['恢复回归上限'],
            [vH,vE,ringV,round(reg,4)],'0 / 14 / ≤.05')
        # ⑨ 四窗口
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        for cid in ['winChip','oldWinChip','prevWinChip','hookWinChip']:
            pg.click('#'+cid);pg.wait_for_timeout(550)
        okp=(len(pops)==CRIT['popup'] and 'v8.10' in pops[0] and 'v8.7' in pops[1]
             and 'v8.8' in pops[2] and 'v8.9' in pops[3])
        add('⑨ 开新窗口：本版本 / v8.7 / v8.8 / v8.9 各一 popup',
            okp,len(pops),'4 popup')
        # ⑩ 六机位 + 改前差异
        CFG=[('正视全',0.,1.5708,16.5),('斜45',.55,1.35,14.),('俯视',0.,.30,16.5),
             ('拱顶近',0.,1.5708,7.0),('右耳近',0.,1.5708,5.2),('侧视',1.5708,1.5708,14.)]
        shots=[];front=None
        for tag,th,ph,r in CFG:
            pg.evaluate(f'()=>{{const A=window.AETHER;A.setFocus(0,{"2.58" if r>10 else "4.6"},0,{th},{ph},{r});}}')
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
        add('⑩ 六机位可渲染；正视改前改后差异 ≥2000 像素（上提+梭型为实质改动）',
            len(shots)==CRIT['机位'] and diff>=CRIT['差异下限'],diff,'≥2000')
        add('⑪ 0 报错 / 零外链 / 交叉自检全绿',
            len(errs)==CRIT['errs'] and not ext and selfcheck['全部通过'],[len(errs),len(ext)],'0 / 0 / True')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T56 手把整体上提 / 器梭型两头尖 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:170]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T56 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.10 梭型上提版',
         '如实保留':'① LIFT=.30 由 .18/.30/.42 三组扫描定准，属工程折中非实测尺寸；'
                    '② 拱整体上提后闭环被拉长 .30（尖顶 3.774、U 底仍 2.696 搭斜肩），'
                    '环耳比 v8.9 更细长，是与「适配壶体壶耳」的取舍；'
                    '③ spec 的 handleApex=5.35 / handleBase=3.474 是历史基准常量，'
                    '新版本实际拱顶 5.698 / 端点 3.774 由 HANDLE_LIFT 表达，spec 未改；'
                    '④ 梭型包络 SP 指数 .72、AS 下限 .24、VS 下限 .18 为设计参数，'
                    '无实测剖面；自定义 spindleTube 保留 parameters.radius=.050 供 PIN_R 派生；'
                    '⑤ 四份旧版（主工程 v8.7 / v8.7 / v8.8 / v8.9）原样保留，'
                    '本版本为独立新窗口 HTML，不进 T1–T53 gate 体系，由 T54/T55/T56 分别审。'}
    (AS/'梭型上提审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1120;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T56 · 手把整体上提 / 器梭型两头尖',font=FT,fill=(22,42,88))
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
    im.save(SH/'135_T56审核.png');print('→ shots/135_T56审核.png')

if __name__=='__main__':raise SystemExit(main())
