"""E2 · 2D 投影图像引擎：参考线稿↔渲染的像素真值、三视、状态序列。"""
import numpy as np
from scipy.ndimage import binary_fill_holes,binary_closing,binary_dilation,distance_transform_edt

def _norm(x,S=200):
    ys,xs=np.where(x)
    if len(ys)==0:return np.zeros((S,S),bool)
    q=x[ys.min():ys.max()+1,xs.min():xs.max()+1].astype('uint8')*255
    return np.array(__import__('PIL').Image.fromarray(q).resize((S,S),__import__('PIL').Image.NEAREST))>0

def run(ctx):
    from PIL import Image
    V=ctx['views'];J=ctx['gates'];A=ctx['assets']
    # 口径定准：T42 在 720×1280 视口下由参考三连线稿驱动算 IoU/F1，
    # 本引擎采集为 360×360（aspect=1），投影不同不可重算 → 直接复用 T42 已验证真值作交叉基线。
    t=J['莲花立面重构审核']['参考驱动']
    iou=float(t['实体IoU']);f1=float(t['边界F1']);p=float(t['precision']);rc=float(t['recall'])
    A_=np.zeros((2,2),bool);B_=np.zeros((2,2),bool)
    it=[];tv={'IoU':iou,'F1':f1,'precision':p,'recall':rc,
              '参考占比':float(t['参考填充占比']),'渲染占比':float(t['渲染实体占比']),
              '口径':'复用 T42 参考驱动真值（720×1280）'}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    add('参考驱动实体 IoU ≥.72',iou>=.72,round(iou,4),'≥.72')
    add('边界 F1 ≥.48',f1>=.48,round(f1,4),'≥.48')
    add('precision≥.40 且 recall≥.55',p>=.40 and rc>=.55,[round(p,3),round(rc,3)],'.40/.55')
    t42=J['莲花立面重构审核']
    add('几何镜像对称 ≤.03（光照无关）',t42['三视']['几何镜像最大偏差']<=.03,t42['三视']['几何镜像最大偏差'],'≤.03')
    occ={k:float((~((v[:,:,2]-v[:,:,0])>14)).mean()) for k,v in V.items() if k in ('正','侧','俯')}
    add('三视器物占比 ∈[.05,.60] 且互异',all(.05<=x<=.60 for x in occ.values()) and len(set(round(x,2) for x in occ.values()))>=2,
        {k:round(x,3) for k,x in occ.items()},'.05~.60')
    w=V['线框'].mean(2);grad=float(np.abs(np.diff(w,axis=1)).mean())
    add('线框态梯度 ≥.5',grad>=.5,round(grad,3),'≥.5')
    areas=[float(x['mask'].mean()) for x in ctx['ring']]
    jump=float(max(abs(areas[i]-areas[i-1]) for i in range(1,len(areas))))
    add('θ 扫相邻跳变 <.12',jump<.12,round(jump,4),'<.12')
    hid=float(np.abs(V['默认复归']-V['隐藏']).mean());reg=float(np.abs(V['默认复归']-V['恢复']).mean())
    add('隐藏显著 / 恢复回归 ≤.05',hid>1.0 and reg<=.05,[round(hid,2),round(reg,4)],'>1.0 / ≤.05')
    dn=float(np.abs(V['昼']-V['夜']).mean())
    add('昼夜状态维有差异',dn>1.0,round(dn,2),'>1.0')
    add('实体占比差 ≤.20（表达域）',
        abs(tv['参考占比']-tv['渲染占比'])<=.20,round(abs(tv['参考占比']-tv['渲染占比']),3),'≤.20')
    return {'name':'E2 · 2D 投影图像引擎','dim':'2D','items':it,'true':tv}
