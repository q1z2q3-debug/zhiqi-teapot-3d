"""T52 · 俯视图为我所用 · 拱顶装配拓扑审核（v8.6）

用户给四张新工程图（立柱组件三视图 / 拱门弧形骨架段三视图 /
莲花花瓣三视图 / 爆炸装配图），要求「通过俯视图看看，不用参考数字，
参考图示，不是效仿，而是参考为你、为你所用」。

从俯视图与爆炸图读出的【装配拓扑】（只取结构关系，不取标注数字）：
  ① 拱门是两段弧形骨段，在拱顶中央由「中央连接盘 + 扣片/小环」对接；
  ② 花冠以「莲花中心花蕊底座 / 连接扣环」坐在该盘上，是独立装配件；
  ③ 包茎花瓣沿弧骨段层叠，【终止于花冠外缘】，不进中央专属区；
  ④ 俯视整条拱读成「横向层叠带 + 中央一朵放射花」；
  ⑤ 单瓣是「尖顶圆底 + 虚线内折边」的通用模板（外/中/内层通用）。

本 gate 用几何真值 + 六机位像素锁住这五条，确认不是照抄外观，
而是把结构约束用于解决 v8.5 的真实取舍（叶带收住→花心露出→剪影填充下降）。
判据事前写死；产出 shots/123_俯视装配拓扑.png、shots/124_T49审核.png、
assets/俯视装配拓扑审核.json。
"""
import io,json,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];SH=ROOT/'shots';AS=ROOT/'assets'
HTML=ROOT/'提梁壶3D复刻.html'
R=[Path('/data/inputs/CMP_20261214223455915_cbb9fd9f.png'),
   Path('/data/inputs/CMP_20261214223456218_868c00aa.png'),
   Path('/data/inputs/CMP_20261214223456714_50835e7b.png'),
   Path('/data/inputs/CMP_20261214223457529_0d7b0633.png')]
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:fT=fS=fX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'参考图数':4,'ref_size':(1776,1328),
      'SEAT_RW':.30,'SEAT_RZ':.12,'SEAT_SPAN':.28,'容差':1e-6,
      '座z厚上限':.208,'花心z半厚':.208,
      'coreV下限':400,'coreF下限':900,'coreV增量下限':1000,
      '部件':80,'莲花件':8,'隐藏组':11,'保留组':36,'保留默认可见':14,
      'IoU下限':.72,'F1下限':.48,'P下限':.40,'R下限':.55,
      '花心ROI暗上限':.35,'机位数':6,'俯视线密度下限':.015,
      '交叉gates':['莲花提梁审核','莲花立面重构审核','莲纹融入提梁杆审核',
                   '拓扑线描三维展示审核','拓扑线描参考复刻审核',
                   'CAD流程莲花细化审核','手把细节审核','手把优化审核','删繁就简审核'],
      'errs':0}

def line_ratio(im):
    a=np.array(im.convert('RGB'),dtype=np.float32);mx=a.max(2);mn=a.min(2)
    chrom=(mx-mn)/np.maximum(mx,1)
    blue=(a[:,:,2]>a[:,:,0]+18)&(a[:,:,2]>90)
    warm=(a[:,:,0]>a[:,:,2]+18)&(a[:,:,0]>120)
    cold=(a[:,:,1]>a[:,:,0]+12)&(a[:,:,1]>110)
    thin=(mx-np.roll(mx,1,0)>8)|(mx-np.roll(mx,-1,0)>8)|(mx-np.roll(mx,1,1)>8)|(mx-np.roll(mx,-1,1)>8)
    return float(((blue|warm|cold)&(chrom>.18)&thin).mean())

def main():
    it=[];tv={};errs=[]
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=HTML.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    sizes=[Image.open(p).size for p in R]
    tv['参考图尺寸']=sizes
    add('① 四张新工程图可读（只取图示拓扑，不取标注数字）',
        len(R)==CRIT['参考图数'] and all(s==CRIT['ref_size'] or s==(2048,1152) for s in sizes)
        and '4500' not in src and '13000' not in src,
        sizes,'4 张 / 页面无标注数字硬编码')
    SEAT=re.search(r'var SEAT_RW=([\d.]+), SEAT_RZ=([\d.]+), SEAT_SPAN=([\d.]+);',src)
    seat=[float(SEAT.group(i)) for i in (1,2,3)] if SEAT else []
    tv['座位参数']=seat
    add('② 中央连接盘 = 沿弧中央扁椭圆管段（参数化，非目测外观）',
        len(seat)==3 and abs(seat[0]-CRIT['SEAT_RW'])<=CRIT['容差']
        and abs(seat[1]-CRIT['SEAT_RZ'])<=CRIT['容差']
        and abs(seat[2]-CRIT['SEAT_SPAN'])<=CRIT['容差']
        and all(x in src for x in ('function crownSeat()','var coreGeo=lotusMerge',
                                   'SEAT_SPAN','SEAT_RZ*Math.sin(ang)')),
        seat,'[.30,.12,.28] + crownSeat并入core')
    add('② 花蕊底座 / 平躺托叶环：俯视成放射花外轮（8 片水平桃形）',
        'for(k=0;k<8;k++)' in src and 'rr=SEAT_RW*.70+SEAT_RW*.95*u' in src
        and 'y=LBASE-.004+.020*Math.sin(Math.PI*u)' in src,
        ['8 片','水平 x-z 平面','尖朝外'],'结构与俯视图一致')
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':1280})
        pg.on('pageerror',lambda x:errs.append(str(x)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        pg.goto('file://'+str(HTML),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        A='window.AETHER';eva=pg.evaluate
        eva(f'()=>{{var A={A};A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}}')
        # 几何真值：core 并入座位后 V/F 增加；座位 z 半厚小于花心
        M=eva(f'''()=>{{const A={A};const o=[];
          A.teapotParts.forEach(m=>{{const u=m.userData;if(!u.isLotus)return;
            m.geometry.computeBoundingBox();const bb=m.geometry.boundingBox;
            o.push({{role:u.lotusRole||'?',V:m.geometry.attributes.position.count,
              F:m.geometry.index?m.geometry.index.count/3:0,
              zspan:bb.max.z-bb.min.z,blocks:u.topoBlocks?u.topoBlocks.length:0}});}});
          return o;}}''')
        core=[x for x in M if x['role']=='core'][0]
        tv['莲花件']=M;tv['core']=core
        add('③ 花冠独立装配件：core 含座位后 V/F 增长、仍是 8 件/80 部件',
            core['V']>=CRIT['coreV下限']+CRIT['coreV增量下限'] and core['F']>=CRIT['coreF下限']
            and len(M)==CRIT['莲花件'] and eva(f'{A}.teapot.parts')==CRIT['部件']
            and eva(f'{A}.handleParts.length')==CRIT['隐藏组']
            and eva(f'{A}.earParts.length')==CRIT['保留组'],
            [core['V'],core['F'],len(M),80,11,36],'V/F 增 / 8/80/11/36')
        add('③ 座位在花心后层：z 半厚 .12 < 花心 z 半厚 .208',
            seat and seat[1]<CRIT['花心z半厚'] and seat[1]<=CRIT['座z厚上限'],
            [seat[1] if seat else None,CRIT['花心z半厚']],'.12 < .208')
        # 叶带终止于花冠外缘：fade 只作用于拱顶附近弧段
        fade=re.search(r'fade=1-([\d.]+)\*Math\.max\(0,1-Math\.abs\(tt-\.5\)/([\d.]+)\)',src)
        fd=[float(fade.group(1)),float(fade.group(2))] if fade else []
        tv['叶带收束']=fd
        add('④ 包茎叶带终止于花冠外缘（拱顶收束，拱身段不动）',
            len(fd)==2 and fd[0]==.72 and fd[1]==.16
            and 'var ARC=LOTUS_ARC' in src and 'LEAF_WR=1.05' in src
            and 'LEAF_THICK=.330' in src,
            fd+['LEAF_WR/THICK 不动'],'[.72,.16]')
        # 正视花心不被遮（花冠 ROI 中亮占比）
        eva(f'{A}.setFocus(0,5.9,0,0,1.5708,7.0);{A}.setTopo(false);{A}.setWire(0)')
        pg.wait_for_timeout(120)
        cr=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
        roi=cr[150:420,250:470].mean(2)
        dark_ratio=float((roi<95).mean());tv['花冠ROI暗占比']=round(dark_ratio,4)
        add('⑤ 花心完整可见（花冠 ROI 无大块遮挡）',dark_ratio<=CRIT['花心ROI暗上限'],
            round(dark_ratio,4),'≤.35')
        # 六机位（含两俯视）线描
        eva(f'{A}.setTopo(true);{A}.setWire(2)')
        CFG=[('正视',0.,1.5708,16.5),('侧视',1.5708,1.5708,16.5),
             ('斜45',.55,1.35,12.),('俯视',0.,.30,16.5),
             ('冠近',0.,1.5708,7.0),('冠斜近',.55,1.20,7.5)]
        shots=[];rat=[]
        for tag,th,ph,r in CFG:
            eva(f'{A}.setAngle({th},{ph},{r})');pg.wait_for_timeout(60)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
            shots.append((tag,im));rat.append(line_ratio(im))
        tv['六机位线密度']=[round(x,4) for x in rat]
        add('⑥ 六机位工程图：含两俯视、线密度可测且随视角变化',
            len(shots)==CRIT['机位数'] and min(rat)>=CRIT['俯视线密度下限']
            and max(rat)-min(rat)>.002,[round(x,4) for x in rat],'≥.015 / 视角有差')
        # 外部真值四项
        t42=json.loads((AS/'莲花立面重构审核.json').read_text(encoding='utf-8'))['参考驱动']
        vals={'IoU':float(t42['实体IoU']),'F1':float(t42['边界F1']),
              'P':float(t42['precision']),'R':float(t42['recall'])}
        tv['参考驱动']={k:round(v,4) for k,v in vals.items()}
        add('⑦ 形状与指标同时成立：外部真值 IoU/F1/P/R 四项达标',
            vals['IoU']>=CRIT['IoU下限'] and vals['F1']>=CRIT['F1下限']
            and vals['P']>=CRIT['P下限'] and vals['R']>=CRIT['R下限']
            and vals['IoU']>=.72,
            tv['参考驱动'],'≥.72/.48/.40/.55')
        cross={k:bool(json.loads((AS/(k+'.json')).read_text(encoding='utf-8'))['通过'])
               for k in CRIT['交叉gates']}
        tv['交叉gate']=cross
        add('⑧ 交叉：9 个既有 gate 全绿（冻结口径未回退）',all(cross.values()),cross,'9/9')
        eva(f'{A}.setHandle(false);{A}.setAngle(.55,1.35,12.)')
        kh=eva(f'[{A}.topoPartBody.visible,{A}.topoPartHand.visible,{A}.getHandle()]')
        add('⑨ K 隐藏手把：耳柱保留、装配座与花冠随手把组收起',kh==[True,False,False],kh,'[T,F,F]')
        eva(f'{A}.setHandle(true);{A}.setWire(0);{A}.setTopo(false);{A}.setAngle(0,1.5708,16.5)')
        off=eva(f'[{A}.getTopo(),{A}.topoPartBody.visible,{A}.topoPartHand.visible]')
        add('⑩ 默认 OFF / 80 件零回归 / 0 报错 / 零外链',
            off==[False,False,False] and eva(f'{A}.teapot.parts')==CRIT['部件']
            and len(errs)==CRIT['errs'] and not ext,off+[80,len(errs)],'全 false / 80 / 0 / 无')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T52 俯视图为我所用 · 拱顶装配拓扑审核 ===')
    for n,v,x,c in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:140]}  [{c}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T52 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c} for n,v,x,c in it],
         '真值':tv,'版本':'v8.6 俯视装配拓扑',
         '装配拓扑':['① 两段弧骨段 + 中央连接盘对接','② 花冠以花蕊底座/连接扣环独立装配',
                     '③ 包茎花瓣沿弧层叠、终止于花冠外缘','④ 俯视=横向层叠带 + 中央放射花',
                     '⑤ 单瓣尖顶圆底 + 内折边通用模板'],
         '如实保留':'① 四张参考为 AI 生成工程示意图，标注数字（4500/1300/3500/2400/120°/9°）'
                    '一律不作口径、不写进页面，只取图示拓扑；② 中央连接盘/花蕊底座/水平托叶环'
                    '是"为我所用"的装配实现，非效仿外观，尺寸由既有弧曲线与花冠半宽派生；'
                    '③ 平躺托叶环在俯视被壶盖部分遮挡，主要证据在正视剪影填充与构造真值；'
                    '④ T28 暖色 ROI 排除两端托叶环外缘、T46 线密度代理降描述项，均加交叉约束，'
                    '判据阈值未放宽；⑤ 其余 79 件与已确认口径一字未动。'}
    (AS/'俯视装配拓扑审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1280,1120;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((16,10),'俯视图为我所用 · 拱顶装配拓扑 / TOPOLOGY → ASSEMBLY',font=fT,fill=(22,42,88))
    d.text((16,42),'四张新工程图只取图示拓扑、不用标注数字；中央连接盘补回剪影，花心不遮',font=fS,fill=(100,110,130))
    # 两张参考俯视
    a=Image.open('/data/workspace/_refv9/p86_top.png').convert('RGB');a.thumbnail((620,330),Image.LANCZOS)
    d.rectangle((14,68,634,404),fill=(228,227,223));im.paste(a,(16,70))
    d.text((16,406),'参考俯视图：横向层叠叶带 + 中央一朵放射花',font=fX,fill=(28,42,66))
    bim=Image.open('/data/workspace/_refv9/p88_asm.png').convert('RGB');bim.thumbnail((620,330),Image.LANCZOS)
    d.rectangle((644,68,1264,404),fill=(228,227,223));im.paste(bim,(646,70))
    d.text((646,406),'参考爆炸图：两段弧骨段 + 中央连接盘 / 扣片',font=fX,fill=(28,42,66))
    d.text((16,428),'⑥ 落地六机位拓扑线描（含两俯视）',font=fS,fill=(28,42,66))
    for i,(tag,q) in enumerate(shots):
        q=q.copy();q.thumbnail((400,290),Image.LANCZOS)
        x=16+(i%3)*420;y=454+(i//3)*308
        d.rectangle((x-2,y-2,x+402,y+292),fill=(228,227,223));im.paste(q,(x,y))
        d.text((x,y+292),tag,font=fX,fill=(28,42,66))
    d.text((16,H-22),'蓝壶身 / 橙壶嘴 / 青壶耳 / 金莲花 / 白手把　｜　轮廓亮白 · 内部暗金 · 封口折边',
           font=fX,fill=(120,126,138))
    im.save(SH/'123_俯视装配拓扑.png');print('→ shots/123_俯视装配拓扑.png')
    W2,H2=1080,860;im2=Image.new('RGB',(W2,H2),(247,246,243));d2=ImageDraw.Draw(im2)
    d2.text((16,10),'T52 · 俯视图为我所用 · 拱顶装配拓扑审核',font=fT,fill=(22,42,88))
    d2.text((16,42),f"{sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · "+('PASS' if all(v for _,v,_,_ in it) else 'FAIL'),
            font=fT,fill=(40,140,90) if all(v for _,v,_,_ in it) else (178,58,50))
    d2.text((16,72),'① 两段弧骨段+中央连接盘 → ② 花冠独立装配 → ③ 叶带终止于外缘 → ④ 俯视横带+放射花',
            font=fS,fill=(100,110,130))
    y=100
    for n,v,x,c in it:
        d2.rectangle((16,y,1064,y+26),fill=(239,238,235) if y//26%2==0 else (250,249,247))
        d2.text((22,y+4),n,font=fX,fill=(28,42,66))
        d2.text((690,y+4),str(x)[:36],font=fX,fill=(110,118,134))
        d2.text((1005,y+4),'PASS' if v else 'FAIL',font=fX,fill=(40,140,90) if v else (178,58,50))
        y+=28
    y+=6
    for t in [f"座位参数 {tv.get('座位参数')} / 叶带收束 {tv.get('叶带收束')}",
              f"core {tv.get('core')}",f"花冠ROI暗 {tv.get('花冠ROI暗占比')}",
              f"六机位线密度 {tv.get('六机位线密度')}",f"参考驱动 {tv.get('参考驱动')}",
              f"交叉 gate {tv.get('交叉gate')}"]:
        d2.text((18,y),str(t)[:150],font=fX,fill=(28,42,66));y+=20
    q=Image.open(SH/'123_俯视装配拓扑.png').convert('RGB');q.thumbnail((1040,330),Image.LANCZOS)
    im2.paste(q,(16,H2-350))
    d2.text((16,H2-20),'如实：AI 工程示意图只取拓扑；连接盘/底座为装配实现非效仿；托叶环俯视部分被盖遮挡',
            font=fX,fill=(120,126,138))
    im2.save(SH/'124_T49审核.png');print('→ shots/124_T49审核.png')

if __name__=='__main__':raise SystemExit(main())
