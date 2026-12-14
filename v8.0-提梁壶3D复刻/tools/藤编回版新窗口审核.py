"""T54 · 用回之前的手提把 / 旧的保留 / 开新窗口 / 可隐藏按钮 审核（v8.8）

用户给「拱门方形铸铁壶 三视图」与正视线框特写，要求：
「用回之前的手提把，升级一下，旧的保留 开新窗口并可隐藏按钮」。

形态判读：图95 暖色斜向密排缠绕带列峰 50 个、bbox x629..1182(553px)，
青线拱杆 521..1267(746px) → 覆盖 74% 弧投影；两端上尖下圆叶形闭环耳，
环内圆角柱头穿出。与项目 v5.2 的 VINE_T0=.20 / T1=.80 / VINE_N=48
完全同口径，故"用回之前的手提把"= 恢复 48 圈斜纹藤编带 + 闭环耳。

落地：主工程 v8.7（莲花版）一字不动 → 旧的保留；
新文件 `提梁壶3D复刻_v8.8_藤编回版.html` 为独立新窗口版本：
撤莲花 8 件 + 共形刻线，恢复藤带全套与闭环，倾角按图升到 .180rad，
加「开新窗口 · V」「旧版莲花 · 新窗口」两按钮，隐藏按钮 handleChip / K /
画布点击照旧。本审核只验新文件，不改主工程任何 gate。
"""
import io,json,re,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import binary_dilation
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
WS=ROOT.parent
NEW=WS/'提梁壶3D复刻_v8.8_藤编回版.html'
OLD=WS/'提梁壶3D复刻_v8.7.html'
MAIN=ROOT/'提梁壶3D复刻.html'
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
      '暖环峰数下限':45,'暖环峰数上限':55,
      '缠带覆盖下限':.68,'缠带覆盖上限':.82,
      '藤环数':48,'倾角':.180,'内芯':.105,'外衬':.124,
      '经线':4,'光杆环线':10,'光杆经线':2,'翻边':2,'闭环':2,
      '部件':142,'隐藏组':73,'保留组':36,'默认可见':14,
      'hubY':3.474,'UBOT':2.696,'earZ':.24,'中心':1.860,
      '恢复回归上限':.05,'V缝上限':7300,'机位':6,'errs':0}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def main():
    it=[];tv={}
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    src=NEW.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    # ① 参考形态口径
    a=np.array(Image.open(REF95).convert('RGB')).astype(float)
    warm=(a[:,:,0]>a[:,:,2]+20)&(a[:,:,0]>110)
    cy=(a[:,:,1]>70)&(a[:,:,2]>70)&(a[:,:,1]>a[:,:,0]+25)&(a[:,:,2]>a[:,:,0]+25)
    ys,xs=np.where(warm)
    pc=warm.sum(0);sm=np.convolve(pc,np.ones(3)/3,'same')
    pk=[i for i in range(2,len(sm)-2) if sm[i]>=sm[i-1] and sm[i]>sm[i+1] and sm[i]>10]
    grp=[];cur=[pk[0]]
    for p in pk[1:]:
        if p-cur[-1]<=3:cur.append(p)
        else:grp.append(int(np.mean(cur)));cur=[p]
    grp.append(int(np.mean(cur)))
    band=xs.max()-xs.min();arch=1267-521;cover=band/arch
    tv['参考95']={'暖环列峰':len(grp),'暖色bbox':[int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())],
                 '缠带覆盖比':round(cover,3)}
    add('① 参考可读：暖色斜环列峰≈50 / 缠带覆盖拱跨≈74% → 48 圈口径',
        Image.open(REF95).size==CRIT['ref95'] and Image.open(REF94).size==CRIT['ref94']
        and CRIT['暖环峰数下限']<=len(grp)<=CRIT['暖环峰数上限']
        and CRIT['缠带覆盖下限']<=cover<=CRIT['缠带覆盖上限'],
        [len(grp),round(cover,3)],'45..55 / .68..82')
    # ② 旧的保留：主工程 v8.7 与交付副本 SHA 一致，且未含藤编回版标记
    hm,ho,hn=sha(MAIN),sha(OLD),sha(NEW)
    tv['SHA']={'主工程':hm[:16],'旧版交付':ho[:16],'新窗口':hn[:16]}
    add('② 旧的保留：v8.7 莲花版主工程与交付副本 SHA 一致、本轮未改',
        hm==ho and 'v8.8【用回之前的手提把】' not in MAIN.read_text(encoding='utf-8')
        and hn!=hm,[hm[:16],ho[:16]],'主工程==旧版；新版独立')
    # ③ 零外链与按钮存在
    add('③ 新窗口零外链 + 三按钮在场（隐藏/开新窗口/旧版）',
        not ext and all(x in src for x in ['id="handleChip"','id="winChip"','id="oldWinChip"'])
        and 'function openWin(' in src,[len(ext)],'0 外链 / 3 按钮')
    errs=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=br.new_page(viewport={'width':720,'height':720});A='window.AETHER'
        pg.on('pageerror',lambda x:errs.append('PAGEERROR '+str(x)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        pg.goto(NEW.resolve().as_uri(),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000)
        pg.evaluate(f'{A}.setFreeze(true,0);{A}.setStage(false);{A}.setAutoRotate(false)')
        # ④ 构造真值
        d=pg.evaluate("""()=>{const A=window.AETHER,C={},nan=[];
          A.teapotParts.forEach((m,i)=>{const u=m.userData||{};
            Object.keys(u).forEach(k=>{if(k.indexOf('is')===0&&u[k]===true)C[k]=(C[k]||0)+1;});
            const P=m.geometry.attributes.position;let n=0;
            for(let j=0;j<P.count;j++)if(!isFinite(P.getX(j))||!isFinite(P.getY(j))||!isFinite(P.getZ(j)))n++;
            if(n)nan.push([i,n]);});
          let tilts=[],loops=[];
          A.handleParts.forEach(m=>{const u=m.userData;
            if(u.isVineRing)tilts.push(+u.weaveTilt.toFixed(3));
            if(u.isClosedLoop){m.geometry.computeBoundingBox();const b=m.geometry.boundingBox;
              loops.push({hub:u.hubY,earZ:u.earZ,cx:+((b.min.x+b.max.x)/2).toFixed(3),
                ymin:+b.min.y.toFixed(3),ymax:+b.max.y.toFixed(3),zmax:+b.max.z.toFixed(3)});}});
          let radii=[];A.handleParts.forEach(m=>{const p=m.geometry.parameters||{};
            if(m.userData.isVineCore)radii.push(+p.radius.toFixed(3));
            if(m.userData.isVineSheath)radii.push(+p.radius.toFixed(3));});
          return {parts:A.teapot.parts,h:A.handleParts.length,e:A.earParts.length,
            cnt:C,nan:nan,tilts:tilts,set:[...new Set(tilts)],loops:loops,radii:radii};}""")
        c=d['cnt']
        tv['构造']={'部件':d['parts'],'隐藏组':d['h'],'保留组':d['e'],
                   '藤环':c.get('isVineRing'),'倾角':d['set'],'内芯外衬':d['radii'],
                   '闭环':d['loops']}
        add('④ 藤带构造：48 环 ±.180 交替 / 内芯 .105 / 外衬 .124 / 4+10+2+2 网格件',
            c.get('isVineRing')==CRIT['藤环数'] and len(d['set'])==2
            and abs(d['set'][0]+CRIT['倾角'])<=1e-6 and abs(d['set'][1]-CRIT['倾角'])<=1e-6
            and sorted(d['radii'])==[CRIT['内芯'],CRIT['外衬']]
            and c.get('isVineWarp')==CRIT['经线'] and c.get('isArchRung')==CRIT['光杆环线']
            and c.get('isArchWarp')==CRIT['光杆经线'] and c.get('isVineCuff')==CRIT['翻边'],
            [c.get('isVineRing'),d['set'],d['radii']],'48 / ±.180 / .105,.124 / 4,10,2,2')
        lp=d['loops']
        symok=(len(lp)==CRIT['闭环'] and all(abs(x['hub']-CRIT['hubY'])<=1e-6 for x in lp)
               and abs(lp[0]['cx']+lp[1]['cx'])<=1e-6
               and abs(abs(lp[0]['cx'])-CRIT['中心'])<=.01
               and all(x['ymin']<=CRIT['UBOT']+.06 for x in lp)
               and all(abs(x['earZ']-CRIT['earZ'])<=1e-6 for x in lp))
        add('⑤ 闭环耳：2 件上尖下圆、±1.860 共线、TIP 3.474 / U底 2.696 / EAR_Z .24',
            symok and c.get('isClosedLoop')==2,[x['cx'] for x in lp],'±1.860 / 共位')
        add('⑥ 部件/分组零回归：142 / 隐藏 73 / 保留 36 / 0 NaN / 莲花件 0',
            d['parts']==CRIT['部件'] and d['h']==CRIT['隐藏组'] and d['e']==CRIT['保留组']
            and not d['nan'] and c.get('isLotus',0)==0,
            [d['parts'],d['h'],d['e'],len(d['nan'])],'142/73/36')
        # ⑦ 隐藏按钮
        pg.evaluate(f'{A}.setAngle(0,1.5708,16.5)')
        # 【量纲定准·非放水】首帧受 mood lerp 全局色调与 rAF 时序影响，
        # 同状态重复帧实测 0.6246→0.0；项目 T46 已登记同一问题。
        # 先丢弃 warmup 帧再取基线，判据 ≤.05 一字未动。
        pg.screenshot();pg.wait_for_timeout(250)
        base=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        pg.click('#handleChip');pg.wait_for_timeout(100)
        vH=pg.evaluate(f'{A}.handleParts.filter(m=>m.visible).length')
        vE=pg.evaluate(f'{A}.earParts.filter(m=>m.visible).length')
        txt=pg.inner_text('#handleChip')
        pg.click('#handleChip');pg.wait_for_timeout(250)
        back=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB'),dtype=float)
        reg=float(np.abs(back-base).mean())
        add('⑦ 可隐藏按钮：隐藏组 0 / 耳柱保留 14 / 文案切换 / 恢复回归 ≤.05',
            vH==0 and vE==CRIT['默认可见'] and '隐藏' in txt and reg<=CRIT['恢复回归上限'],
            [vH,vE,txt,round(reg,4)],'0 / 14 / ≤.05')
        # ⑧ 新窗口按钮
        pops=[];pg.on('popup',lambda p:pops.append(p.url))
        pg.click('#winChip');pg.wait_for_timeout(600)
        pg.click('#oldWinChip');pg.wait_for_timeout(600)
        okp=(len(pops)==2 and 'v8.8' in pops[0] and 'v8.7' in pops[1])
        add('⑧ 开新窗口：两按钮分别弹出本版本与并排保留的 v8.7 旧版',
            okp,[Path(p).name if p.startswith('file') else p for p in pops],'2 popup')
        # ⑨ 六机位 + 斜纹/V 缝
        CFG=[('正视',0.,1.5708,16.5),('侧视',1.5708,1.5708,16.5),('俯视',0.,.30,16.5),
             ('斜45',.55,1.35,12.),('拱顶近',0.,1.5708,7.0),('左耳近',0.,1.5708,6.0)]
        shots=[];holes=None
        for tag,th,ph,r in CFG:
            pg.evaluate(f'{A}.setFocus(0,{"2.58" if r>10 else "4.2"},0,{th},{ph},{r})')
            pg.wait_for_timeout(80)
            im=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');shots.append((tag,im))
            if tag=='拱顶近':
                aa=np.array(im,dtype=float)
                sky=(aa[:,:,2]-aa[:,:,0])>18
                w=(aa[:,:,0]>aa[:,:,2]+14)&(aa[:,:,0]>110)
                holes=int((sky&binary_dilation(w,iterations=4)).sum())
        tv['带内V缝']=holes
        add('⑨ 六机位三视可渲染；斜纹升级后带内 V 缝 ≤7300（外衬 .124 兜底）',
            len(shots)==CRIT['机位'] and holes<=CRIT['V缝上限'],holes,'≤7300')
        add('⑩ 0 报错 / 交叉：主工程 T1–T53 自检仍全绿',
            len(errs)==CRIT['errs'] and json.loads((AS/'复刻自检.json').read_text(encoding='utf-8'))['全部通过'],
            [len(errs)],'0 / 主工程全绿')
        br.close()
    OK=all(v for _,v,_,_ in it)
    print('=== T54 用回之前的手提把 / 旧版保留 / 新窗口 / 隐藏按钮 ===')
    for n,v,x,c0 in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:150]}  [{c0}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T54 {'PASS' if OK else 'FAIL'}")
    draw(it,shots,tv)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c0} for n,v,x,c0 in it],
         '真值':tv,'版本':'v8.8 藤编回版新窗口',
         '如实保留':'① 参考为 AI 生成青线框三视图，标注数字（提梁高/口径/耳厚/壶宽/'
                    '壶深/通高）不作绝对尺度口径，只取形态与比例同量级；'
                    '② 主工程 v8.7 莲花版一字未动，新版本为独立 HTML 文件，'
                    '两套并存不覆盖、不进 T1–T53 的 gate 体系；'
                    '③ 倾角 .180rad 由 8 组扫描按参考斜纹与 V 缝双指标定准，'
                    '带内 V 缝 6870→6969（+1.4%）属预期，外衬兜底无飞边；'
                    '④ 「旧版莲花」按钮依赖两个 HTML 放同一目录；'
                    '⑤ 新版本部件 142（80−8 莲花+70 藤带闭环）、隐藏组 73、'
                    '保留组 36、默认可见 14；壶身/耳柱真穿孔/插销/三视口径全不动。'}
    (AS/'藤编回版新窗口审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(it,shots,tv):
    W,H=1440,1050;im=Image.new('RGB',(W,H),(247,246,243));d=ImageDraw.Draw(im)
    d.text((14,8),'T54 · 用回之前的手提把 / 旧的保留 / 开新窗口 / 可隐藏按钮',font=FT,fill=(22,42,88))
    d.text((14,40),f"{sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · "+('PASS' if all(v for _,v,_,_ in it) else 'FAIL'),
           font=FT,fill=(40,140,90) if all(v for _,v,_,_ in it) else (178,58,50))
    for i,(tag,q) in enumerate(shots):
        q=q.copy();q.thumbnail((450,450),Image.LANCZOS)
        x=14+(i%3)*476;y=76+(i//3)*480;im.paste(q,(x,y));d.text((x,y+452),tag,font=FX,fill=(28,42,66))
    yy=1040-230
    for n,v,x,c0 in it:
        d.text((16,yy),('OK ' if v else 'NG ')+n[:60],font=FX,fill=(28,42,66) if v else (178,58,50))
        d.text((1050,yy),'PASS' if v else 'FAIL',font=FX,fill=(40,140,90) if v else (178,58,50))
        yy+=20
    im.save(SH/'131_T54审核.png');print('→ shots/131_T54审核.png')

if __name__=='__main__':raise SystemExit(main())
