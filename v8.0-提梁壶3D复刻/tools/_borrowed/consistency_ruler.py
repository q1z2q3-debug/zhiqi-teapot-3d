"""一致性 9999 尺子 · 移植自仓库 bodhi-teapot-3d / 一致性尺子.py（v8.8 S0）

出处：prajna-kettle-3d/细节适配/一致性尺子.py
「六项互相独立的指标，全部从两张图的像素实算，不读声明值、不读上一轮结论」

万分制 C ∈ [0,10000]，≥9999 才允许进入下一阶段。六项：
  s1 双向 Chamfer（二值线骨架距离场）      权 .26
  s2 逐行暗段重心/密度剖面相关             权 .16
  s3 逐列暗段重心/密度剖面相关             权 .16
  s4 DCT 低频幅值谱余弦相似                权 .14
  s5 梯度方向直方图（网格线角度）相关      权 .14
  s6 暗像素密度比 + 连通域数比             权 .14

防作弊：同图自比 md5 守门（selfCompare=true 不计达标）；所有指标先归一化
[0,1] 再加权；每轮输出六项原始值、加权分、图 md5、diff 图，全部落盘可复算。

本项目适配：gen = 模型正视渲染截图，ref = assets/新参考图/莲花提梁三连线稿.png。
两者是【不同表达域】（cel 着色 / 线稿），预期 C 远低于 9999 —— 如实报分，
不调权重、不改阈值、不把未达标包装成达标。
"""
import hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label as cc_label
from scipy.fftpack import dctn

W = {'chamfer':.26,'row':.16,'col':.16,'dft':.14,'grad':.14,'dens':.14}

def load_bin(im, size=(256,256), th=150):
    """PIL Image → 固定尺寸灰度 → 粗线二值（只取 <th 的深线，剥掉表现层浅网格）"""
    g = im.convert('L').resize(size, Image.LANCZOS)
    a = np.asarray(g).astype(np.float32)
    return (a < th).astype(np.uint8), a

def chamfer(P,G):
    dp=distance_transform_edt(1-P);dg=distance_transform_edt(1-G)
    a=float(dp[G.astype(bool)].mean()) if G.any() else 0
    b=float(dg[P.astype(bool)].mean()) if P.any() else 0
    d=(a+b)/2
    return float(np.exp(-d/3.0)),d   # 3px 特征尺度，与借来源同口径

def profile_corr(P,G,axis):
    p=P.sum(axis=axis).astype(np.float32);g=G.sum(axis=axis).astype(np.float32)
    if p.std()<1e-6 or g.std()<1e-6:return 0.0
    return float(np.clip(np.corrcoef(p,g)[0,1],-1,1)*.5+.5)

def dft_cos(P,G,k=16):
    a=np.abs(dctn(P.astype(np.float32),norm='ortho'))[:k,:k].ravel()
    b=np.abs(dctn(G.astype(np.float32),norm='ortho'))[:k,:k].ravel()
    return float(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9),0,1))

def grad_hist(P,G,n=18):
    def h(M):
        gy,gx=np.gradient(M.astype(np.float32))
        ang=(np.arctan2(gy,gx)+np.pi/2)%np.pi
        mag=np.hypot(gx,gy)
        hh,_=np.histogram(ang,bins=n,range=(0,np.pi),weights=mag*(M>0))
        return hh/(hh.sum()+1e-9)
    a,b=h(P),h(G)
    return float(np.clip((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9),0,1))

def dens_cc(P,G):
    dp,dg=float(P.mean()),float(G.mean())
    s1=min(dp,dg)/max(dp,dg,1e-9)
    _,np_=cc_label(P);_,ng_=cc_label(G)
    s2=min(np_,ng_)/max(np_,ng_,1e-9)
    return .6*s1+.4*s2,dp,dg,np_,ng_

def score(gen,ref,size=(256,256),th=150,md5s=None):
    """gen/ref 可为 PIL Image 或路径。md5s=(hgen,href) 可显式给出（渲染图无文件）。"""
    P,pa=(gen if isinstance(gen,Image.Image) else Image.open(gen)).convert('RGB'),None
    Q,qu=(ref if isinstance(ref,Image.Image) else Image.open(ref)).convert('RGB'),None
    P,_=load_bin(P,size,th);G,_=load_bin(Q,size,th)
    if md5s is None:
        hb=lambda x:hashlib.md5(x.read_bytes()).hexdigest()[:12]
        md5s=[hb(Path(gen)),hb(Path(ref))]
    s1,cd=chamfer(P,G);s2=profile_corr(P,G,1);s3=profile_corr(P,G,0)
    s4=dft_cos(P,G);s5=grad_hist(P,G);s6,dp,dg,np_,ng_=dens_cc(P,G)
    S={'chamfer':s1,'row':s2,'col':s3,'dft':s4,'grad':s5,'dens':s6}
    C=round(10000*sum(W[k]*S[k] for k in W))
    return {'C':C,'pass':bool(C>=9999 and md5s[0]!=md5s[1]),
            'parts':{k:round(v,6) for k,v in S.items()},
            'chamferPx':round(cd,4),'dark':[round(dp,5),round(dg,5)],
            'cc':[int(np_),int(ng_)],'md5':list(md5s),
            'selfCompare':md5s[0]==md5s[1],'gapTo9999':9999-C,
            'weights':W,'th':th,'size':list(size),
            'P':P,'G':G}

def diff_png(d,out,size=(256,256)):
    """红黄绿 diff：重合绿 / 生成多出红 / 原稿有生成缺黄"""
    P,G=d['P'],d['G']
    rgb=np.ones((*size,3),np.uint8)*245
    rgb[G.astype(bool)]=[40,50,60]
    both=G.astype(bool)&P.astype(bool);on=P.astype(bool)&~G.astype(bool);off=G.astype(bool)&~P.astype(bool)
    rgb[both]=[40,160,90];rgb[on]=[225,70,60];rgb[off]=[230,180,60]
    Image.fromarray(rgb).resize((size[0]*2,size[1]*2),Image.NEAREST).save(out)
    return {'重合':int(both.sum()),'生成多出':int(on.sum()),'原稿缺失':int(off.sum())}

def serialize(d):
    return {k:(v.tolist() if isinstance(v,np.ndarray) else v)
            for k,v in d.items() if k not in ('P','G')}
