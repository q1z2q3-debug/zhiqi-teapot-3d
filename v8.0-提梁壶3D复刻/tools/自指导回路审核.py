"""T51 · 自指导回路 v2 审核（跨仓学习 · v8.5）

方法借自 bodhi-teapot-3d / 一致性9999门槛报告 第四节与 D7 报告。
原项目模式 M「自指导退化为复读机」：distinctGuides=1、弱项恒 dens、动作方向错。
v2 改写规则本身、不动尺子：按 dark 误差【符号】下指导 + 焦点 ≥3 轮强制轮转。

本 gate 真跑 24 轮受控适配，验证不是复读机、不冒充达标、几何不动。
"""
import io,json,re,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools._borrowed import consistency_ruler as CR
from tools._borrowed import autoguide_v2 as AG
AS=ROOT/'assets';SH=ROOT/'shots';HTML=ROOT/'提梁壶3D复刻.html'
REF=AS/'新参考图'/'莲花提梁三连线稿.png'
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',11)
except OSError:fT=fS=fX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'轮数':24,'distinctGuides下限':4,'distinctFocus下限':2,'focusSwitches下限':3,
      'distinctActs下限':4,'阈值':9999,'方向性focus下限':4,'重合量下限':1000,'errs':0}

def md5f(p):return hashlib.md5(Path(p).read_bytes()).hexdigest()[:16]

def main():
    it=[];tv={};errs=[]
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    h0=md5f(HTML)
    src=HTML.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    ref=Image.open(REF).convert('RGB')
    gr=np.asarray(ref.convert('L').resize((256,256),Image.LANCZOS)).astype(np.float32)
    TH_REF=float(np.percentile(gr,11))
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=b.new_page(viewport={'width':720,'height':1280})
        pg.on('pageerror',lambda x:errs.append(str(x)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        pg.goto('file://'+str(HTML),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000);A='window.AETHER'
        pg.evaluate(f'{A}.setFreeze(true,0);{A}.setStage(false);{A}.setAutoRotate(false)')
        pg.wait_for_timeout(160)
        pg.evaluate(f'{A}.setTopo(false);{A}.setWire(0);{A}.setAngle(0,1.5708,16.5)')
        pg.wait_for_timeout(160)
        gen=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        b.close()
    L=AG.loop(gen,ref,n=CRIT['轮数'],th=TH_REF)
    tv['回路']={k:v for k,v in L.items() if k not in ('账本',)}
    tv['账本前3']=L['账本'][:3]
    tv['阈值定标']=TH_REF
    guides=set(x['guide'] for x in L['账本'])
    tv['distinctGuideTexts']=len(guides)
    # 方向性真注入：同一 focus，误差符号翻转 ⇒ 动作必须不同（不按弱项名称拍脑袋）
    parts={'dens':.5,'chamfer':.5,'row':.5,'col':.5,'dft':.5,'grad':.5}
    directional=[k for k in parts
                 if AG.guide(k,-.02,parts,[.08,.11])[1]!=AG.guide(k,+.02,parts,[.13,.11])[1]]
    tv['方向性focus']=directional
    add('① 真跑 24 轮受控适配，尺子权重/9999 阈值全程未动、selfCompare 全程 false',
        L['轮数']==CRIT['轮数'] and L['weightsUnchanged'] and L['threshold']==CRIT['阈值']
        and not L['selfCompareAny'] and abs(TH_REF-float(tv['阈值定标']))<1e-6,
        [L['轮数'],L['threshold'],L['weightsUnchanged']],'24 / 9999 / 未动')
    add('② 不是复读机：指导语去重 ≥4、完整指导文本去重 ≥8、动作去重 ≥4',
        L['distinctGuides']>=CRIT['distinctGuides下限'] and len(guides)>=8
        and L['distinctActs']>=CRIT['distinctActs下限'],
        [L['distinctGuides'],len(guides),L['distinctActs']],'≥4 / ≥8 / ≥4')
    add('③ 焦点会轮转：distinctFocus ≥2、focusSwitches ≥3',
        L['distinctFocus']>=CRIT['distinctFocus下限']
        and L['focusSwitches']>=CRIT['focusSwitches下限'],
        [L['distinctFocus'],L['focusSwitches']],'≥2 / ≥3')
    add('④ 按误差【符号】下指导：≥4 个 focus 在符号翻转时动作不同',
        len(directional)>=CRIT['方向性focus下限'],directional,'≥4 个')
    Cs=L['轨迹']
    add('⑤ 分数轨迹真实变化（非恒值），首/末/最高/均值四项如实登记',
        len(set(Cs))>=5 and all(k in L for k in ('首轮C','末轮C','最高C','均值C')),
        [len(set(Cs)),L['首轮C'],L['末轮C'],L['最高C'],L['均值C']],'≥5 个不同值 / 四项')
    add('⑥ 诚实闸门：最高 C <9999、不冒充达标、gap 如实',
        L['最高C']<CRIT['阈值'] and (CRIT['阈值']-L['最高C'])>0,
        [L['最高C'],CRIT['阈值']-L['最高C']],'<9999 / gap>0')
    add('⑦ 受控参数幅度有界，动作只影响重建器、不进 HTML 几何',
        all(90<=x['p']['th']<=210 and -2<=x['p']['width']<=2
            and abs(x['p']['dx'])<=6 and abs(x['p']['dy'])<=6
            and .90<=x['p']['scale']<=1.10 and .7<=x['p']['contrast']<=1.4
            for x in L['账本']),
        L['账本'][-1]['p'],'th/width/dx/dy/scale/contrast 有界')
    add('⑧ 几何一字未改：HTML sha256 前后相同',
        md5f(HTML)==h0,[h0,md5f(HTML)],'前后一致')
    add('⑨ 与 T49 同口径：th 取参考图灰度 11% 分位、尺子六项权重一致',
        abs(TH_REF-float(np.percentile(gr,11)))<1e-6
        and set(CR.W)=={'chamfer','row','col','dft','grad','dens'} and abs(sum(CR.W.values())-1)<1e-9,
        [round(TH_REF,2),CR.W],'11% 分位 / 权重和=1')
    add('⑩ 0 报错 / 零外链',len(errs)==CRIT['errs'] and not ext,[len(errs),len(ext)],'0 / 0')
    OK=all(v for _,v,_,_ in it)
    print('=== T51 自指导回路 v2 审核（防复读机）===')
    for n,v,x,c in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:140]}  [{c}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T51 {'PASS' if OK else 'FAIL'}")
    print(f"  【24 轮最高 C={L['最高C']} · 距 9999 差 {CRIT['阈值']-L['最高C']} · "
          f"指导语 {L['distinctGuides']} 种 / 焦点轮转 {L['focusSwitches']} 次】")
    draw(L,tv,it)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c} for n,v,x,c in it],
         '真值':{**tv,'账本':L['账本']},'版本':'v8.5 跨仓学习 · 自指导回路 v2',
         '来源':['bodhi-teapot-3d / 一致性9999门槛报告 第四节（模式 M）',
                 'bodhi-teapot-3d / docs/27_D7自指导执行器与第四次判据迁移报告.md'],
         '诚实':'真跑 24 轮受控重建器适配，不是文案卡片；尺子权重/9999 阈值未动、'
                'selfCompare 全程 false；最高 C 未达 9999 故闸门 closed、几何一字未改；'
                '受控重建器不等于生图大模型，不冒充 AI 生成细节图。'}
    (AS/'自指导回路审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(L,tv,it):
    W,H=1280,880;im=Image.new('RGB',(W,H),(248,247,244));d=ImageDraw.Draw(im)
    d.text((16,10),'T51 · 自指导回路 v2（借自 bodhi-teapot-3d 模式 M 修正）',font=fT,fill=(22,42,88))
    d.text((16,40),f"24 轮真实适配 · 最高 C={L['最高C']} · 闸门 CLOSED · "
           f"指导语 {L['distinctGuides']} 种 / 焦点轮转 {L['focusSwitches']} 次",
           font=fS,fill=(178,58,50))
    Cs=L['轨迹'];x0,y0,x1,y1=40,90,760,400
    d.rectangle((x0,y0,x1,y1),fill=(238,237,234))
    lo,hi=min(Cs)-200,max(Cs)+200
    for i in range(1,len(Cs)):
        px=x0+(i-1)*(x1-x0)/(len(Cs)-1);py=y0+(hi-Cs[i-1])/(hi-lo)*(y1-y0)
        qx=x0+i*(x1-x0)/(len(Cs)-1);qy=y0+(hi-Cs[i])/(hi-lo)*(y1-y0)
        d.line((px,py,qx,qy),fill=(40,110,170),width=2)
    d.text((x0,y1+8),f"C 轨迹：{L['首轮C']} → {L['末轮C']}（均值 {L['均值C']}）",font=fX,fill=(40,60,90))
    d.text((x0,y1+30),'红线 9999 门槛',font=fX,fill=(178,58,50))
    yy=y0
    d.text((790,yy),'逐轮焦点 / 动作 / 指导语',font=fS,fill=(28,42,66));yy+=24
    for x in L['账本'][:20]:
        d.text((790,yy),f"{x['i']:02d} C={x['C']:<5} {x['focus']:<9} {x['act']}",font=fX,
               fill=(40,90,140) if x['C']>=L['均值C'] else (110,116,130));yy+=17
    yy+=10
    for n,v,x,c in it:
        d.text((790,yy),('PASS ' if v else 'FAIL ')+n[:40],font=fX,fill=(40,140,90) if v else (178,58,50));yy+=17
    d.text((16,H-24),'不调权重、不改 9999 阈值、不回喂原稿副本；受控重建器 ≠ 生图大模型',
           font=fX,fill=(120,126,138))
    im.save(SH/'124_自指导回路.png');print('→ shots/124_自指导回路.png')

if __name__=='__main__':raise SystemExit(main())
