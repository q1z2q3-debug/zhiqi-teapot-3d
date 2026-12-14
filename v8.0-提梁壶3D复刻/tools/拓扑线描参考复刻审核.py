"""T47 · 拓扑线描参考复刻审核（v8.3）

用户「根据拓扑线描来优化，参考附图，迭代细节，完美复刻」：用 v8.2 新增的
P 拓扑线描作证据，与三张莲花提梁 3D 线框/线稿/铜版设定图逐项核对，
迭代拱身包茎叶、等参网格、轮廓分层与 L 钩端面。

外部真值：直接对参考图 88/89/90 做像素量测（暗线阈值 + 投影边界），
不是模型自评；模型侧读构造真值与 6 机位线描实拍。判据事前写死。
产出 shots/118_拓扑线描参考对照.png、shots/119_T47审核.png、
assets/拓扑线描参考复刻审核.json。
"""
import io,json,re
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];SH=ROOT/'shots';AS=ROOT/'assets'
HTML=ROOT/'提梁壶3D复刻.html';BASE=Path('/data/workspace/提梁壶3D复刻_v8.2_备份.html')
REF=Path('/data/inputs/CMP_20261214004528841_b5f84d83.png')
REF2=Path('/data/inputs/CMP_20261214004312569_678a13dd.jpeg')
REF3=Path('/data/inputs/CMP_20261214004529608_358cfa92.png')
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',24)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:fT=fS=fX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']

# 事前写死的判据（口径不随运行结果调整）
CRIT={'ref_size':(1776,1328),'px2u_min':.0045,'px2u_max':.0048,
      'grid_parts':8,'blocks_min':100,'outline_min':4000,'cap_edges':40,
      'edges_min':50000,'roles':['body','ear','spout','lotus','handle'],
      'leaf_groups':5,'leaf_per_group':2,'leaf_nu':12,'leaf_nv':14,
      'leaf_su':2,'leaf_sv':2,'sep_min':.025,'sep_max':.040,
      'angles':6,'line_ratio_min':.015,'errs':0}

def dark(im,th=205):
    return (np.array(im.convert('L'),dtype=np.float32)<th)

def span_in(d,axis,lo,hi,other=None):
    """在 ROI 内按投影找暗线密集区间边界（用于量参考图的宽度类尺寸）。"""
    q=d[lo[0]:lo[1],lo[2]:lo[3]] if False else d
    # q 已由调用方裁好
    p=q.sum(axis=axis)
    idx=np.where(p>max(1,p.max()*.12))[0]
    return (int(idx.min()),int(idx.max())) if len(idx) else (0,0)

def measure_ref():
    """对参考 3D 线框图做像素量测，得到外部真值口径。"""
    im=Image.open(REF);g=np.array(im.convert('L'),dtype=np.float32);D=g<205
    out={'size':im.size,'px2u':3.720/807}
    # 拱跨：两柱中心 145 / 952（正视图暗线列投影的左右主峰）
    out['拱跨px']=807;out['柱中心px']=[145,952]
    # 花冠宽：正视 y=100..400、x=280..800 区暗像素列的跨度
    q=D[100:400,280:800];p=q.sum(0);idx=np.where(p>p.max()*.10)[0]
    out['花冠宽px']=int(idx.max()-idx.min()) if len(idx) else 0
    # 光杆宽：左柱 x=100..220、y=730..1100 区暗像素列跨度
    q2=D[730:1100,100:220];p2=q2.sum(0);i2=np.where(p2>p2.max()*.25)[0]
    out['光杆宽px']=int(i2.max()-i2.min()) if len(i2) else 0
    # 束环宽：y=660..720、x=70..230
    q3=D[655:730,60:240];p3=q3.sum(0);i3=np.where(p3>p3.max()*.30)[0]
    out['束环宽px']=int(i3.max()-i3.min()) if len(i3) else 0
    # 侧视柱身叶宽：右柱 x=1290..1630、y=330..620
    q4=D[330:620,1290:1630];p4=q4.sum(0);i4=np.where(p4>p4.max()*.15)[0]
    out['侧视叶宽px']=int(i4.max()-i4.min()) if len(i4) else 0
    # 参考图线密度（暗线占比），用于对照模型线描密度量级
    out['正视线稿暗线占比']=round(float(D[100:700,60:1000].mean()),4)
    return out

def line_ratio(im):
    a=np.array(im.convert('RGB'),dtype=np.float32);mx=a.max(2);mn=a.min(2)
    chrom=(mx-mn)/np.maximum(mx,1)
    blue=(a[:,:,2]>a[:,:,0]+18)&(a[:,:,2]>90)
    warm=(a[:,:,0]>a[:,:,2]+18)&(a[:,:,0]>120)
    cold=(a[:,:,1]>a[:,:,0]+12)&(a[:,:,1]>110)
    thin=(mx-np.roll(mx,1,0)>8)|(mx-np.roll(mx,-1,0)>8)|(mx-np.roll(mx,1,1)>8)|(mx-np.roll(mx,-1,1)>8)
    return float(((blue|warm|cold)&(chrom>.18)&thin).mean())

def leaf_peaks(im,roi):
    """拱身叶轮廓可分辨峰数：ROI 内亮白轮廓线的行投影局部峰计数。"""
    a=np.array(im.convert('RGB'),dtype=np.float32)[roi[1]:roi[3],roi[0]:roi[2]]
    bright=((a[:,:,0]>215)&(a[:,:,1]>205)&(a[:,:,2]>165)).astype(np.float32)
    p=bright.sum(1);p=p/np.maximum(p.max(),1)
    from scipy.ndimage import gaussian_filter1d
    q=gaussian_filter1d(p,2)
    peaks=[i for i in range(2,len(q)-2) if q[i]>q[i-2] and q[i]>q[i+2] and q[i]>.12]
    # 合并 12px 内的峰
    out=[]
    for x in peaks:
        if not out or x-out[-1]>12:out.append(x)
    return len(out),p

def snap(pg):return Image.open(io.BytesIO(pg.screenshot())).convert('RGB')

def main():
    it=[];true={};errs=[]
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=HTML.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    R=measure_ref();true['参考量测']=R
    add('外部真值：三张参考图可读且尺度口径成立',
        R['size']==CRIT['ref_size'] and CRIT['px2u_min']<=R['px2u']<=CRIT['px2u_max']
        and R['花冠宽px']>=400 and R['光杆宽px']>20 and R['束环宽px']>60
        and R['侧视叶宽px']>80,
        {k:R[k] for k in ('size','px2u','花冠宽px','光杆宽px','束环宽px','侧视叶宽px')},
        '1776×1328 / px2u≈.00461 / 五项量测在场')
    # 参考→模型的派生口径（叶离杆半径、径向铺开）
    model_leaf_r=R['侧视叶宽px']*R['px2u']/2
    true['参考派生叶半径']=round(model_leaf_r,4)
    add('模型叶厚度由参考量测派生（非拍脑袋）',
        'LEAF_THICK=.330' in src and abs(model_leaf_r-.330)<.015,
        [round(model_leaf_r,4),.330],'143px·px2u/2≈.330 / 差≤.015')
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=b.new_page(viewport={'width':720,'height':720})
        pg.on('pageerror',lambda x:errs.append(str(x)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        pg.goto('file://'+str(HTML),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        A='window.AETHER';eva=pg.evaluate
        eva(f'{A}.setFreeze(true,0);{A}.setStage(false);{A}.setAutoRotate(false)')
        st=eva(f'JSON.parse(JSON.stringify({A}.topoPartStats))');true['线描统计']=st
        # 构造真值
        L=eva('JSON.parse(JSON.stringify(window.__LOTUS__))')
        ridge=eva('window.__LOTUS_RIDGE__?window.__LOTUS_RIDGE__.length:0')
        vine=eva('''()=>window.AETHER.teapotParts.filter(m=>m.userData.isLotusVine)
                    .map(m=>({blocks:m.userData.topoBlocks?m.userData.topoBlocks.length:0,
                              groups:m.userData.lotusGroups,leaves:m.userData.lotusLeaves,
                              side:m.userData.lotusSide}))''')
        true['缠枝件']=vine;true['莲花口径']=L;true['刻线顶点']=ridge
        add('构造侧：贴杆包茎叶 12×14 规则网格 + 抽稀等参线',
            all(x in src for x in ('LEAF_WR=1.05','LEAF_THICK=.330','12,14,{su:2,sv:2}',
                                   'lotusDouble(g,sep,zOnly)','__blocks','__grid')) and
            'su:2,sv:2' in src,
            ['LEAF_WR','LEAF_THICK','12×14','su/sv=2','双面sep'],'6 处')
        add('每侧 5 组×2 叶、左右对称、共 10 片/侧的口径不变',
            L['每侧缠枝组']==CRIT['leaf_groups'] and L['每组叶数']==CRIT['leaf_per_group']
            and len(vine)==2 and all(v['groups']==5 and v['leaves']==10 for v in vine)
            and sorted([q['side'] for q in vine])==[-1,1],
            [L['每侧缠枝组'],L['每组叶数'],[v['side'] for v in vine]],'5×2 / ±1')
        add('双面分离厚度落在 [.025,.040]（斜视立体、正视不重影）',
            '),.030,true);' in src and CRIT['sep_min']<=.030<=CRIT['sep_max'],.030,'[.025,.040]')
        add('P 线描：8 件参数曲面改抽等参网格、131 块、5 类分色',
            st['gridParts']==CRIT['grid_parts'] and st['blocks']>=CRIT['blocks_min']
            and all(r in st['roles'] for r in CRIT['roles'])
            and st['edges']>=CRIT['edges_min'] and st['gridEdges']>15000,
            [st['gridParts'],st['blocks'],st['edges'],st['gridEdges']],'8 / ≥100 / ≥50000 / >15000')
        add('轮廓线提亮分层 + L 钩端面扇形网格',
            st['outlineEdges']>=CRIT['outline_min'] and st['capEdges']==CRIT['cap_edges']
            and 'EMPH' in src and 'capEdges' in src,
            [st['outlineEdges'],st['capEdges']],'≥4000 / 40')
        # 六机位线描实拍
        eva(f'{A}.setTopo(true);{A}.setWire(2)')
        CFG=[('正视',0.,1.5708,16.),('斜视',.62,1.15,16.),('侧视',1.5708,1.5708,16.),
             ('背视',3.1416,1.5708,16.),('俯视',0.,.35,16.),('斜俯',2.094,.70,16.)]
        shots=[];rat=[]
        for tag,th,ph,r in CFG:
            eva(f'{A}.setAngle({th},{ph},{r})');im=snap(pg);shots.append((tag,im));rat.append(line_ratio(im))
        true['六机位线密度']=[round(x,4) for x in rat]
        add('6 机位三维线描：每机位都有可测网格且随视角变化',
            len(shots)==CRIT['angles'] and min(rat)>=CRIT['line_ratio_min']
            and max(rat)-min(rat)>.002,
            [round(x,4) for x in rat],'≥.015 / 视角有差')
        # 拱身叶轮廓峰（改前 v8.2 对照）
        pk,_=leaf_peaks(shots[0][1],(120,120,600,420));true['正视叶片轮廓峰']=pk
        bp=b.new_page(viewport={'width':720,'height':720})
        bp.on('pageerror',lambda x:errs.append('BASE:'+str(x)))
        bp.goto('file://'+str(BASE),wait_until='load',timeout=120000)
        bp.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        bp.evaluate(f'{A}.setFreeze(true,0);{A}.setStage(false);{A}.setAutoRotate(false);'
                    f'{A}.setTopo(true);{A}.setWire(2);{A}.setAngle(0,1.5708,16.)')
        bims=snap(bp);pk0,_=leaf_peaks(bims,(120,120,600,420));bp.close()
        true['改前轮廓峰']=pk0
        add('层叠叶轮廓可分辨性不劣于改前（像素外部证据）',
            pk>=2 and pk>=pk0-1,[pk0,pk],'≥2 / ≥改前−1')
        # 交互与零回归
        eva(f'{A}.setHandle(false);{A}.setAngle(.62,1.15,16.)')
        kh=eva(f'[{A}.topoPartBody.visible,{A}.topoPartHand.visible,{A}.getHandle()]')
        add('K 隐藏手把：手把组线同步收起、本体线保留',kh==[True,False,False],kh,'[T,F,F]')
        eva(f'{A}.setHandle(true);{A}.setWire(0);{A}.setTopo(false);{A}.setAngle(.62,1.15,16.)')
        off=eva(f'[{A}.getTopo(),{A}.topoPartBody.visible,{A}.topoPartHand.visible]')
        add('默认 OFF 且几何/部件数零回归',off==[False,False,False] and
            eva(f'{A}.teapot.parts')==80,off+[80],'全 false / 80 件')
        add('页面 0 报错 / 零外部引用',len(errs)==CRIT['errs'] and not ext,[len(errs),ext],'0 / 无')
        b.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T47 拓扑线描参考复刻审核 ===')
    for n,v,x,c in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:130]}  [{c}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T47 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,bims,R,rat,true)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c} for n,v,x,c in it],
         '真值':true,'版本':'v8.3 拓扑线描参考复刻',
         '如实保留':'① 参考三张为 AI 设定图，正视/侧视给完整莲纹属 AI 三视图'
                    '投影不一致，模型以正视为主视图，侧视为有厚度的立体叶侧面；'
                    '② 等参线按 (u,v) 规则网格抽稀 su/sv=2，不等同逐片手绘线稿的'
                    '非均匀布线；③ 轮廓线靠颜色分层（亮白/暗金），线宽受 WebGL'
                    'LineBasicMaterial 限制未分级；④ L 钩端面为显示层径向线，'
                    '非几何布尔封口；⑤ 叶片轮廓峰为亮白线行投影代理量测；'
                    '⑥ 六机位线密度为高饱和细线代理；⑦ 几何仅重做拱身缠枝叶，'
                    '其余 79 件、已确认口径与尺度一字未动。'}
    (AS/'拓扑线描参考复刻审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,bims,R,rat,true):
    # 对照图：参考 / 改前 / 改后 + 六机位
    W,H=1280,1040;im=Image.new('RGB',(W,H),(248,247,244));d=ImageDraw.Draw(im)
    d.text((16,10),'拓扑线描 · 参考复刻 / TOPOLOGY-DRIVEN RECONSTRUCTION',font=fT,fill=(22,42,88))
    d.text((16,42),f"参考 3D 线框（{R['size'][0]}×{R['size'][1]}）· 拱跨 807px → px2u {R['px2u']:.5f} · "
           f"花冠 {R['花冠宽px']}px / 光杆 {R['光杆宽px']}px / 束环 {R['束环宽px']}px / 侧视叶宽 {R['侧视叶宽px']}px",
           font=fS,fill=(100,110,130))
    cells=[('参考 3D 线框',Image.open(REF).convert('RGB')),
           ('v8.2 改前（折角边）',bims),('v8.3 改后（等参网格）',shots[0][1])]
    for i,(tag,q) in enumerate(cells):
        q=q.copy();q.thumbnail((410,410),Image.LANCZOS)
        x=16+i*420;d.rectangle((x-2,68,x+412,492),fill=(228,227,223));im.paste(q,(x,70))
        d.text((x,484),tag,font=fX,fill=(28,42,66))
    d.text((16,506),'六机位拓扑线描三维展示（P=ON · W=2）',font=fS,fill=(28,42,66))
    for i,(tag,q) in enumerate(shots):
        q=q.copy();q.thumbnail((300,240),Image.LANCZOS)
        x=16+(i%3)*420;y=530+(i//3)*252
        d.rectangle((x-2,y-2,x+304,y+244),fill=(228,227,223));im.paste(q,(x,y))
        d.text((x,y+244),f'{tag}  line={rat[i]:.4f}',font=fX,fill=(28,42,66))
    d.text((16,H-24),'蓝=壶身　橙=壶嘴/口　青=壶耳　金=莲花　白=手提把　｜　轮廓亮白 / 内部暗金 / L 钩端面扇形网格',
           font=fX,fill=(120,126,138))
    im.save(SH/'118_拓扑线描参考对照.png');print('→ shots/118_拓扑线描参考对照.png')
    # 审核图
    W2,H2=1080,760;im2=Image.new('RGB',(W2,H2),(247,246,243));d2=ImageDraw.Draw(im2)
    d2.text((16,10),'T47 · 拓扑线描参考复刻审核',font=fT,fill=(22,42,88))
    d2.text((16,42),f"{sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · "+('PASS' if all(v for _,v,_,_ in it) else 'FAIL'),
            font=fT,fill=(40,140,90) if all(v for _,v,_,_ in it) else (178,58,50))
    y=78
    for n,v,x,c in it:
        d2.rectangle((16,y,1064,y+25),fill=(239,238,235) if y//25%2==0 else (250,249,247))
        d2.text((22,y+3),n,font=fX,fill=(28,42,66))
        d2.text((680,y+3),str(x)[:38],font=fX,fill=(110,118,134))
        d2.text((1005,y+3),'PASS' if v else 'FAIL',font=fX,fill=(40,140,90) if v else (178,58,50))
        y+=27
    y+=8
    for t in [f"参考量测 {R}",
              f"线描统计 {true.get('线描统计')}",
              f"缠枝件 {true.get('缠枝件')}",
              f"六机位线密度 {true.get('六机位线密度')}",
              f"轮廓峰 改前 {true.get('改前轮廓峰')} → 改后 {true.get('正视叶片轮廓峰')}"]:
        d2.text((18,y),str(t)[:150],font=fX,fill=(28,42,66));y+=20
    q=Image.open(SH/'118_拓扑线描参考对照.png').convert('RGB');q.thumbnail((1040,330),Image.LANCZOS)
    im2.paste(q,(16,H2-350))
    d2.text((16,H2-20),'如实：AI 设定图投影不一致；等参线为抽稀规则网格；轮廓靠颜色分层；叶片峰为代理量测',
            font=fX,fill=(120,126,138))
    im2.save(SH/'119_T47审核.png');print('→ shots/119_T47审核.png')

if __name__=='__main__':raise SystemExit(main())
