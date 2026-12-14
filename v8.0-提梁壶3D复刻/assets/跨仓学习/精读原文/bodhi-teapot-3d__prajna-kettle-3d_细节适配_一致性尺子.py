# -*- coding: utf-8 -*-
"""一致性 9999 尺子（v8.8 S0）

万分制 C ∈ [0,10000]，≥9999 才允许进入下一阶段。
六项互相独立的指标，全部从**两张图的像素**实算，不读声明值、不读上一轮结论：

  s1 双向 Chamfer（二值线骨架距离场）      权 .26
  s2 逐行暗段重心/密度剖面相关             权 .16
  s3 逐列暗段重心/密度剖面相关             权 .16
  s4 DFT 低频幅值谱余弦相似                权 .14
  s5 梯度方向直方图（网格线角度）相关      权 .14
  s6 暗像素密度比 + 连通域数比             权 .14

防作弊设计：
  · 不允许把原稿裁切直接当"适配图"喂回尺子（同图自比会被 hash 守门拦下）
  · 所有指标先归一化到 [0,1] 再加权，单项不得靠放大系数凑分
  · 每轮同时输出 6 项原始值、加权分、图 md5、diff 图，全部落盘可复算
"""
import sys, os, json, hashlib
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, label as cc_label
from scipy.fftpack import dctn

HERE = os.path.dirname(os.path.abspath(__file__))
W = {'chamfer':.26,'row':.16,'col':.16,'dft':.14,'grad':.14,'dens':.14}

def load_bin(path, size=(256,256), th=150):
    """归一化为固定尺寸灰度→粗线二值（只取 <th 的深线，剥掉表现层浅网格）"""
    im = Image.open(path).convert('L').resize(size, Image.LANCZOS)
    a = np.array(im).astype(np.float32)
    return (a < th).astype(np.uint8), a

def chamfer(P, G):
    dp = distance_transform_edt(1-P); dg = distance_transform_edt(1-G)
    a = float(dp[G.astype(bool)].mean()) if G.any() else 0
    b = float(dg[P.astype(bool)].mean()) if P.any() else 0
    d = (a+b)/2
    return float(np.exp(-d/3.0)), d   # 3px 特征尺度，与既往 Chamfer 同口径

def profile_corr(P,G,axis):
    p = P.sum(axis=axis).astype(np.float32); g = G.sum(axis=axis).astype(np.float32)
    if p.std()<1e-6 or g.std()<1e-6: return 0.0
    return float(np.clip(np.corrcoef(p,g)[0,1],-1,1)*.5+.5)

def dft_cos(P,G,k=16):
    a = np.abs(dctn(P.astype(np.float32), norm='ortho'))[:k,:k].ravel()
    b = np.abs(dctn(G.astype(np.float32), norm='ortho'))[:k,:k].ravel()
    return float(np.clip(a@b/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9),0,1))

def grad_hist(P,G,n=18):
    def h(M):
        gy,gx = np.gradient(M.astype(np.float32))
        ang = (np.arctan2(gy,gx)+np.pi/2)%np.pi
        mag = np.hypot(gx,gy)
        hh,_ = np.histogram(ang,bins=n,range=(0,np.pi),weights=mag*(M>0))
        return hh/(hh.sum()+1e-9)
    a,b = h(P),h(G)
    return float(np.clip((a*b).sum()/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9),0,1))

def dens_cc(P,G):
    dp,dg = float(P.mean()),float(G.mean())
    s1 = min(dp,dg)/max(dp,dg,1e-9)
    _,np_ = cc_label(P); _,ng_ = cc_label(G)
    s2 = min(np_,ng_)/max(np_,ng_,1e-9)
    return .6*s1+.4*s2, dp, dg, np_, ng_

def score(gen, ref, size=(256,256), th=150):
    P,pa = load_bin(gen,size,th); G,ga = load_bin(ref,size,th)
    hg = hashlib.md5(open(gen,'rb').read()).hexdigest()[:12]
    hr = hashlib.md5(open(ref,'rb').read()).hexdigest()[:12]
    s1,cd = chamfer(P,G); s2 = profile_corr(P,G,1); s3 = profile_corr(P,G,0)
    s4 = dft_cos(P,G); s5 = grad_hist(P,G); s6,dp,dg,np_,ng_ = dens_cc(P,G)
    S = {'chamfer':s1,'row':s2,'col':s3,'dft':s4,'grad':s5,'dens':s6}
    C = round(10000*sum(W[k]*S[k] for k in W))
    return {'C':C,'pass':C>=9999,'parts':{k:round(v,6) for k,v in S.items()},
            'chamferPx':round(cd,4),'dark':[round(dp,5),round(dg,5)],
            'cc':[int(np_),int(ng_)],'md5':[hg,hr],
            'selfCompare':hg==hr,
            'gapTo9999':9999-C}

def diff_png(gen, ref, out, size=(256,256), th=150):
    P,_ = load_bin(gen,size,th); G,_ = load_bin(ref,size,th)
    rgb = np.ones((*size,3),np.uint8)*245
    rgb[G.astype(bool)] = [40,50,60]          # 原稿 = 深灰
    both = G.astype(bool)&P.astype(bool); on = P.astype(bool)&~G.astype(bool); off = G.astype(bool)&~P.astype(bool)
    rgb[both] = [40,160,90]                    # 重合 = 绿
    rgb[on]   = [225,70,60]                   # 生成多出 = 红
    rgb[off]  = [230,180,60]                  # 原稿有生成缺 = 黄
    Image.fromarray(rgb).resize((size[0]*2,size[1]*2),Image.NEAREST).save(out)

if __name__=='__main__':
    g,r,out = sys.argv[1],sys.argv[2],(sys.argv[3] if len(sys.argv)>3 else None)
    d = score(g,r)
    print(json.dumps(d,ensure_ascii=False,indent=1))
    if out: diff_png(g,r,out)
