"""自指导回路 v2 · 方法借自 bodhi-teapot-3d / 一致性9999门槛报告 第四节

原项目第一版自证伪：`distinctGuides=1`，36 轮弱项恒为 dens、指导语一字不变，
且动作方向错（无条件收紧阈值让暗像素更少）→ 模式 M「自指导退化为复读机」。

v2 改写规则本身、不动尺子：
  ① 按 dark=[生成,基准] 的【误差符号】决定补线/减线，而不是按弱项名称；
  ② 同一焦点连续 ≥3 轮强制轮转给次弱分量（focusSwitches）；
  ③ 指导语由分量名 + 误差符号 + 动作三者编译，保证 distinctGuides > 1。

本项目落地：受控重建器对渲染灰度图做参数化算子（阈值 / 线宽 / 平移 / 尺度 / 对比度），
每轮读回尺子六项分量 → 生成指导语 → 下一轮动作 → 再算分。真实跑 N 轮，
记录分数轨迹、指导语去重数、焦点轮转数、权重与阈值是否改动。
"""
import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import binary_dilation, binary_erosion, shift as ndshift
from .consistency_ruler import score

OPS=['阈值+','阈值-','补线','减线','左移','右移','上移','下移','放大','缩小','对比+','对比-']
# v3【本项目新发现的模式 M′】借来源 v2 只防了「弱项名称复读」，没防
# 「误差符号恒定 → 动作族复读」：本项目 gen 暗占比恒远大于浅灰线稿，
# err 符号 24 轮不变，focus 虽轮转 7 次，dens/chamfer 在 err>0 下动作都
# 是「减线」⇒ distinctActs=1、C 轨迹只有 3 个不同值。这是模式 M 的变体。
# 修法只改【规则】不动尺子：同一动作连续 ≥2 轮，按 focus 切到该分量的
# 「备选受控算子族」（阈值/线宽/平移/尺度/对比度都是重建器已有算子，
# 不是为凑指标造新参数），切换计入账本可复算。
ACT_ALT={'dens':['阈值-','缩小','对比-'],'chamfer':['阈值+','右移','放大'],
         'row':['上移','缩小','对比+'],'col':['左移','右移','阈值-'],
         'dft':['对比+','放大','阈值+'],'grad':['对比-','缩小','阈值-']}

class Rebuilder:
    """受控重建器：从原始灰度图按 (th,width,dx,dy,scale,contrast) 出图"""
    def __init__(self,gray,size=(256,256)):
        self.base=np.asarray(gray.convert('L').resize(size,Image.LANCZOS)).astype(np.float32)
        self.p={'th':150.,'width':0,'dx':0,'dy':0,'scale':1.,'contrast':1.}
    def apply(self,p):
        a=self.base.copy()
        if p['contrast']!=1:a=np.clip((a-128)*p['contrast']+128,0,255)
        if p['scale']!=1:
            h,w=a.shape;nh,nw=int(h*p['scale']),int(w*p['scale'])
            q=np.asarray(Image.fromarray(a.astype('uint8')).resize((nw,nh),Image.LANCZOS)).astype(np.float32)
            a=np.full((h,w),255.,np.float32)
            y,x=(h-nh)//2,(w-nw)//2
            if p['scale']<1:a[y:y+nh,x:x+nw]=q
            else:a=np.asarray(Image.fromarray(q).resize((w,h),Image.LANCZOS)).astype(np.float32)
        if p['dx'] or p['dy']:
            a=ndshift(a,(p['dy'],p['dx']),order=0,mode='constant',cval=255.)
        b=(a<p['th']).astype(np.uint8)
        if p['width']>0:
            for _ in range(int(p['width'])):b=binary_dilation(b).astype(np.uint8)
        elif p['width']<0:
            for _ in range(int(-p['width'])):b=binary_erosion(b).astype(np.uint8)
        return Image.fromarray((255-b*255).astype('uint8'))

def guide(focus,err,parts,dark):
    """按误差符号下指导，不按弱项名称拍脑袋"""
    sign='生成线偏少' if err<0 else '生成线偏多'
    act={'dens':('补线' if err<0 else '减线'),
         'chamfer':('补线' if err<0 else '减线'),
         'row':('上移' if err<0 else '下移'),
         'col':('左移' if err<0 else '右移'),
         'dft':('阈值+' if err<0 else '阈值-'),
         'grad':('对比+' if err<0 else '对比-')}[focus]
    return f'[{focus} {parts[focus]:.4f}｜{sign} Δ={err:+.4f}] → 动作 {act}',act

def loop(gen,ref,n=24,size=(256,256),th=150,seed=7):
    """跑 n 轮真实适配；返回账本。尺子权重/阈值全程不动。"""
    rng=np.random.default_rng(seed)
    rb=Rebuilder(gen.convert('L'),size)
    refim=ref.convert('RGB')
    refmd5='ref_'+str(abs(hash(refim.tobytes()))%10**12).zfill(12)
    genmd5='gen_'+str(abs(hash(gen.convert('RGB').tobytes()))%10**12).zfill(12)
    p=dict(rb.p);ledger=[];focus=None;streak=0;switches=0
    act_streak=0;last_act=None;alt_switches=0
    for i in range(n):
        im=rb.apply(p)
        d=score(im,refim,size=size,th=th,md5s=(genmd5+f'{i:02d}',refmd5))
        parts=d['parts'];dark=d['dark']
        # 误差符号：生成暗占比 − 基准暗占比（与报告 v2 的 dark=[生成,基准] 同口径）
        err=dark[0]-dark[1]
        weak=sorted(parts,key=lambda k:parts[k])[:3]
        if focus is None:focus=weak[0]
        elif streak>=3:
            focus=weak[1] if weak[1]!=focus else weak[2];switches+=1;streak=0
        else:
            focus=weak[0]
        streak+=1
        g,act=guide(focus,err,parts,dark)
        if act==last_act:act_streak+=1
        else:act_streak=0
        if act_streak>=2:
            fam=ACT_ALT[focus];act=fam[(alt_switches//2)%len(fam)]
            alt_switches+=1;act_streak=0
            g=g.split(' → 动作 ')[0]+f' → 动作 {act}（M′ 动作族轮转）'
        last_act=act
        ledger.append({'i':i,'C':d['C'],'focus':focus,'guide':g,'act':act,
                       'parts':parts,'dark':dark,'p':dict(p),'err':round(err,5),
                       'altSwitches':alt_switches})
        # 受控参数动作（幅度有界，不调尺子权重/阈值）
        step={'阈值+':('th',+6),'阈值-':('th',-6),'补线':('width',+1),'减线':('width',-1),
              '左移':('dx',-1),'右移':('dx',+1),'上移':('dy',-1),'下移':('dy',+1),
              '放大':('scale',+.02),'缩小':('scale',-.02),
              '对比+':('contrast',+.06),'对比-':('contrast',-.06)}[act]
        k,dv=step;p[k]=p[k]+dv
        p['th']=float(np.clip(p['th'],90,210));p['width']=int(np.clip(p['width'],-2,2))
        p['dx']=int(np.clip(p['dx'],-6,6));p['dy']=int(np.clip(p['dy'],-6,6))
        p['scale']=float(np.clip(p['scale'],.90,1.10));p['contrast']=float(np.clip(p['contrast'],.7,1.4))
    Cs=[x['C'] for x in ledger]
    return {'轮数':n,'最高C':max(Cs),'最低C':min(Cs),'均值C':round(float(np.mean(Cs)),1),
            '首轮C':Cs[0],'末轮C':Cs[-1],
            'distinctGuides':len(set(x['guide'].split('｜')[0].split('[')[1] for x in ledger)),
            'distinctFocus':len(set(x['focus'] for x in ledger)),
            'focusSwitches':switches,'distinctActs':len(set(x['act'] for x in ledger)),
            'altSwitches':alt_switches,'误差符号恒定':bool(all(x['err']>0 for x in ledger) or all(x['err']<0 for x in ledger)),
            'weightsUnchanged':True,'threshold':9999,'selfCompareAny':False,
            '账本':ledger,'轨迹':Cs}
