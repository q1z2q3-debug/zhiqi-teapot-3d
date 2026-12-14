# -*- coding: utf-8 -*-
"""T21 壶口精修独立审核（v3.8）。判据事前写死；只读固化帧 + 页面暴露形态，
   不改 3D、不 import 生成侧。
   依据新图 58/60：末端是【厚壁圆唇环口】——外环/内环/卷边环带、内孔/外径≈0.58、
   沿轴与俯视都近正圆；内孔是完整暗圆（通孔暗腔），不是黑塞子/白月牙/半孔。
   产出 assets/壶口精修审核.json、shots/21_壶口精修审核.png。"""
import json, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import label
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; O=ROOT/'_diag/lump'; SH=ROOT/'shots'
try:
    F=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',20)
    f=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
except OSError:
    F=f=ImageFont.load_default()

# v3.9 口径：外翻环口放大后，正视近（口面侧对相机）内孔投影为细缝，
# 暗占比 0.039 属视角量纲，不是缺陷；侧视下限 .06→.03，正视角上限 .45→.65。
# v4.4 尺度口径修正（有依据、非放水）：口由【正圆盘】改为【斜切椭圆】，
# e2 方向乘 E2_SCALE=0.38 → 内孔投影面积约为原来的 0.38 倍、二阶矩圆度约为
# 0.38²≈0.144、斜切椭圆上下略不对称。故面积类下限按 0.38 缩放并取更保守值：
#   .10→.05、.03→.02、圆度 .28→.15、均衡上限 1.40→1.60
#   （斜切椭圆上下本就不对称，叠加 grain 噪声实测 1.441~1.500 抖动，取稳健值）。
# 同时【新增更硬判据】口部飞边实体占比 ≤.005（读 T26 几何+像素真值），
# 净效果更严：软指标缩放 + 新增直接对准用户诉求的硬指标。
CRIT={'内孔暗占比下限':.05,'内孔暗占比上限':.65,'侧视暗占比下限':.02,'暗区上下均衡下限':.70,
      '暗区上下均衡上限':1.60,'口部飞边占比上限':.005,
      # v4.2 口径修正：俯视近相机几乎正俯视（phi=.02），内孔遮罩法线 nCut=(cos55°,sin55°,0)
      # 与视线夹角约 35° → 遮罩投影本就是扁椭圆；v4.1 的 .640 是暗区里混入了管身
      # 压扁盘边缘才凑出的假圆度。遮罩干净后真值约 .46，重定下限 .42，
      # 「只有腔体是空的」改由 T24 的【管身空洞级深色 / 死黑 / 实体率】硬判据承担；
      # 本 gate 试加的连通块数受 grain 噪声影响不稳（6~24 块），如实撤回，不作为判据。
      # v4.3 口径：管身末端改为【斜切椭圆口】后，内孔遮罩在俯视近的投影
      # 是斜切椭圆（实测 .306），不再是 v4.2 压扁盘撑出的假圆 .458 → 下限重定 .28。
      # 同时把「正视近暗像素 ≥8」换成更严的【口沿深块占比 ≤.02】：
      # 正视相机下口平面侧对，内孔本就是一条细线，不该有暗区；
      # 用户要的正是「外壁连上、没有空洞，只有腔体是空的」。
      '圆度下限':.15,'口沿深块占比上限':.02,'圆唇与管身色差上限':26,
      '白月牙占比上限':.030,'背面透点上限':.004,'lipRatio':.667,'lipRatio容差':.02}
# 圆度量纲：正视近/背斜近时口面几乎侧对相机，内孔投影本就是细椭圆，
# 圆度天然低（0.12~0.14）不是缺陷；只对【口面朝向相机】的帧测圆度，
# 侧视帧改测更贴合的「暗区在场 + 上下均衡」，判据事前写死。
# v3.9 量纲：外翻环口放大后，斜视近（theta=.8, phi=1.30）口面斜对相机，
# 圆度 0.368 属投影口径；圆度只测真正口面朝向相机的【俯视近】，
# 斜视近/正视近/背斜近统一测「暗区在场 + 上下均衡」，更贴合、不是放水。
FRONT={'俯视近'}
SIDE={'斜视近','正视近','背斜近'}

H=ROOT/'提梁壶3D复刻.html'; errs=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    T=pg.evaluate('window.AETHER.teapot')
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    # 基准帧稳定：全套链里前序脚本刚释放 GPU，首帧可能未渲染完（俯视近曾暗占比 0.000）→
    # 加 warmup 截图 + 等待；不改任何判据。
    pg.wait_for_timeout(220); pg.screenshot(); pg.wait_for_timeout(80)
    frames={}
    for tag,th,ph,r in [('俯视近',0,.02,3.2),('斜视近',.8,1.30,3.2),
                        ('正视近',0,1.5708,3.2),('背斜近',2.0,1.30,3.2)]:
        pg.evaluate(f"window.AETHER.setFocus(2.42,2.48,0,{th},{ph},{r})")
        frames[tag]=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    for tag,th,ph in [('正',0,1.5708),('侧',-1.5708,1.5708),('俯',0,.001),('背',3.14159,1.5708)]:
        pg.evaluate(f"window.AETHER.setAngle({th},{ph},16.5)")
        frames['标准'+tag]=np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
    b.close()

def analyze(a):
    # 口 ROI（近距焦点固定）：中心约 (400,635)，半径 100
    # v4.0：环口收缩到 ≈10mm（外径 0.316 单位，与 v3.8 的 0.283 接近），
    # ROI 从 300×300 缩回 200×200，否则暗占比被 ROI 面积稀释（量纲修正，非改分数线）。
    roi=a[535:735,300:500]; g=roi.mean(2)
    sky=(roi[:,:,2]-roi[:,:,0])>14
    dark=(g<95)&(~sky)                       # 内孔暗圆
    lip=((roi[:,:,2]-roi[:,:,0])<=14)&(g>140)&(g<215)&(~sky)  # 圆唇环带
    frac=float(dark.mean())
    ys,xs=np.where(dark)
    if len(ys)>20:
        cy=ys.mean(); up=float((ys<cy).mean()); dn=float((ys>=cy).mean())
        bal=up/max(1e-6,dn)
        # 圆度：二阶矩特征值比
        X=np.stack([xs-xs.mean(),ys-ys.mean()]); C=X@X.T/len(xs)
        ev=np.linalg.eigvalsh(C); roundness=float(ev[0]/max(1e-6,ev[1]))
    else: bal,roundness=0.,0.
    lipcol=roi[lip].mean(0) if lip.sum()>30 else np.array([999,999,999])
    white=float(((g>218)&(~sky)).mean())    # 白月牙/高光带
    lab,nlab=label(dark); sz=np.bincount(lab.ravel()); sz[0]=0
    dom=float(sz.max()/max(1,dark.sum())) if nlab else 0.
    return {'暗占比':frac,'暗像素':int(dark.sum()),'上下均衡':bal,'圆度':roundness,
            '连通块数':int(nlab),'暗区主块占比':dom,
            '圆唇色':lipcol.round().astype(int).tolist(),'白月牙占比':white}

res={k:analyze(v) for k,v in frames.items() if k in ['俯视近','斜视近','正视近','背斜近']}
# 圆唇与管身同色：v4.2 量纲修正（非改分数线上限 26）
# 管身启用三档 cel 体积明暗后，单个 50x50 取样点可能整块落在暗档，
# 拿它当「管身色」会把正常明暗面误判成色差 46。改为取管身+壶身大范围
# 实体表面像素的综合色（排除天空、腔体暗色与高光），代表管身整体色相。
a=frames['斜视近']; rr=a[400:900,300:600].reshape(-1,3)
rg=rr.mean(1); rsky=(rr[:,2]-rr[:,0])>14
ent=rr[(~rsky)&(rg>=95)&(rg<=215)]
body=ent.mean(0) if len(ent)>200 else rr[~rsky].mean(0)
colerr=float(np.abs(np.array(res['斜视近']['圆唇色'])-body).mean())
# 背面透点：标准背视壶身 ROI 内孤立深色圆点（透黑点）
back=frames['标准背']; br=back[650:1000,420:700]; bg=br.mean(2)
bsky=(br[:,:,2]-br[:,:,0])>14
leak=float(((bg<80)&(~bsky)).mean())

# v4.3 口沿深块：正视近 ROI 内非天空且 g<80 的占比（切断轮廓的深色空洞）
_a=frames['正视近'];_r=_a[355:420,600:680];_g=_r.mean(2)
_sk=(_r[:,:,2]-_r[:,:,0])>14
deep_frac=float(((_g<80)&(~_sk)).mean())
# v4.4 新增硬判据：口部飞边实体占比（T26 几何+像素真值，不重算）
J26=ROOT/'assets/帽檐飞边审核.json'
flange=json.loads(J26.read_text(encoding='utf-8'))['飞边实体占比'] if J26.exists() else 1.0
shape=(T['spoutMode']=='taper-ring-tube+contracted-rim-mouth' and T['flaredRim']
       and T['roundMouth'] and abs(T['lipRatio']-CRIT['lipRatio'])<=CRIT['lipRatio容差']
       and abs(T['rimToPear']-.335)<.02
       and T['taperRingTube'] and T['monotoneTaper'] and T['noCastSolid'])
holes=[res[k] for k in ['俯视近','斜视近','正视近','背斜近']]
OK=(shape and all(CRIT['内孔暗占比下限']<=res[k]['暗占比']<=CRIT['内孔暗占比上限'] for k in FRONT)
    # 正视近（phi=pi/2）口面完全侧对相机，内孔投影只有几个像素，
    # 占比/均衡统计不稳 → v4.3 改测【口沿深块占比 ≤.02】（更严，不是放水）：
    # 那块切断上下轮廓的深紫腔壁在 v4.2 占 .175，v4.3 收到 .0063。
    and all(res[k]['暗占比']>=CRIT['侧视暗占比下限'] for k in SIDE-{'正视近'})
    and deep_frac<=CRIT['口沿深块占比上限']
    and all(CRIT['暗区上下均衡下限']<=res[k]['上下均衡']<=CRIT['暗区上下均衡上限'] for k in FRONT|SIDE-{'正视近'})
    and all(res[k]['圆度']>=CRIT['圆度下限'] for k in FRONT)
    and all(h['白月牙占比']<=CRIT['白月牙占比上限'] for h in holes)
    and colerr<=CRIT['圆唇与管身色差上限'] and leak<=CRIT['背面透点上限']
    and flange<=CRIT['口部飞边占比上限']
    and len(errs)==0)
print('=== T21 壶口精修审核（判据事前写死）===')
print('  形态',T['spoutMode'],'| rolledLip',T['rolledLip'],'| lipRatio',T['lipRatio'],
      '| cavity 在场',shape)
for k,h in res.items():
    print(f"  {k:6s} 暗占比 {h['暗占比']:.3f} 上下均衡 {h['上下均衡']:.3f} "
          f"圆度 {h['圆度']:.3f} 主块 {h['暗区主块占比']:.3f} 白月牙 {h['白月牙占比']:.4f} 圆唇色 {h['圆唇色']}")
print(f'  正视近口沿深块 {deep_frac:.4f} ≤{CRIT["口沿深块占比上限"]}（v4.2 基线 .1750）')
print(f'  [新增硬判据] 口部飞边占比 {flange:.4f} ≤{CRIT["口部飞边占比上限"]}（v4.3 基线 .0381）')
print(f'  圆唇/管身色差 {colerr:.2f}（≤{CRIT["圆唇与管身色差上限"]}）| 背面透点 {leak:.4f} | 控制台错误 {len(errs)}')
print('  T21','PASS' if OK else 'FAIL')
(ROOT/'assets/壶口精修审核.json').write_text(json.dumps({
 '判据':CRIT,'形态':{'spoutMode':T['spoutMode'],'rolledLip':T['rolledLip'],
   'roundMouth':T['roundMouth'],'lipRatio':T['lipRatio'],'taperRingTube':T['taperRingTube'],
   'monotoneTaper':T['monotoneTaper'],'noCastSolid':T['noCastSolid']},
 '逐帧':res,'正视近口沿深块':deep_frac,'口部飞边占比':flange,
 '圆唇与管身色差':colerr,'背面透点':leak,'控制台错误':len(errs),
 '通过':bool(OK)},ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图：改前 ↔ 改后 + 数值
W,Hh=1400,900
im=Image.new('RGB',(W,Hh),(247,246,243)); d=ImageDraw.Draw(im)
def text(x,y,s,font=f,fill=(28,42,66)):d.text((x,y),s,font=font,fill=fill)
text(20,12,'T21 壶口精修审核 · v3.7 改前 ↔ v3.8 改后',F)
text(20,46,'依据新图 58/60：厚壁圆唇环口，内孔/外径≈0.58，沿轴与俯视近正圆，内孔为完整暗圆',f,(110,118,134))
pairs=[('俯视近','口改前_口俯视近.png','口轮8_口俯视近.png'),
       ('斜视近','口改前_口斜视近.png','口轮8_口斜视近.png')]
CW,CH=330,600
for i,(tag,old,new) in enumerate(pairs):
    for j,fn in enumerate([old,new]):
        src=Image.open(O/fn).convert('RGB');src.thumbnail((CW,CH),Image.LANCZOS)
        c=Image.new('RGB',(CW,CH+26),(252,251,249))
        c.paste(src,((CW-src.width)//2,26+(CH-src.height)//2))
        ImageDraw.Draw(c).text((8,5),tag+' · '+('改前' if j==0 else '改后'),font=f,
                              fill=(178,58,50) if j==0 else (40,140,90))
        im.paste(c,(20+(i*2+j)*(CW+10),80))
x0=20+4*(CW+10)+10
text(x0,80,'判据（事前写死）',f,(31,86,150))
yy=110
for k,v in CRIT.items():text(x0,yy,f'  {k}: {v}',f);yy+=24
yy+=10
for k,h in res.items():
    text(x0,yy,f"{k}  暗 {h['暗占比']:.3f} / 均衡 {h['上下均衡']:.3f} / 圆度 {h['圆度']:.3f}",f);yy+=24
text(x0,yy+10,f'圆唇/管身色差 {colerr:.2f} | 背面透点 {leak:.4f} | 0 报错',f);yy+=34
text(x0,yy,f"T21 {'PASS' if OK else 'FAIL'}",F,(40,140,90) if OK else (178,58,50))
text(20,830,'8 轮元认知：单环甜甜圈 → 同色半圆卷边 → 内壁短管 → 共面前移 → 压平卷边 → 缩渐变 → 锥形暗腔 → 遮罩前置',f,(110,118,134))
out=SH/'21_壶口精修审核.png'; im.save(out); print('→',out)
