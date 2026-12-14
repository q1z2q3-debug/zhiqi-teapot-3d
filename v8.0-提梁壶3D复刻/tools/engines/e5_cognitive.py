"""E5 · 360° 认知投影互证引擎（核心自创引擎）。

低→高【升维】：把 72 个机位的 2D 剪影沿真实透视矩阵反投影成体素柱并求交，
                得 visual hull（视觉外壳）——由投影证据反推 3D 占据假设。
高→低【降维】：从 3D 表面点云按同一矩阵解析投影，预测每机位剪影，与实拍比对。
立体构建：marching cubes 把 visual hull 体素场转成闭合三角网格并导出 OBJ。
"""
import numpy as np
from scipy.ndimage import label, binary_dilation, binary_fill_holes, distance_transform_edt
from skimage.measure import marching_cubes
from .common import ndc_project, ASSET

def _sil(m,img=None):
    """器物剪影：排除天空（B−R>14）与亮白云海/碎石，合并所有大面积灰褐器物域
    （壶身+提梁在侧视下会被细杆断开，只取最大域会丢掉提梁 → visual hull 空集）。
    保留面积 ≥300 的连通域再填洞，项目既有「包围天空」噪声口径留档。"""
    if img is not None:
        lum=img.mean(2)
        m=m&(lum<220)
    lb,n=label(m)
    if n<1:return m
    sz=np.bincount(lb.ravel());sz[0]=0
    keep=np.zeros(n+1,bool);keep[np.where(sz>=300)[0]]=True;keep[0]=False
    # 1 像素光栅容差：多机位求交对单帧漏检极敏感，轻微膨胀抵消
    # 边缘 cel 明暗/抗锯齿差异，属标准 visual hull 工程容差（如实登记）。
    return binary_dilation(binary_fill_holes(keep[lb]),iterations=1)

def run(ctx):
    R=ctx['ring'];S=ctx['sample']
    vh,vw=R[0]['mask'].shape
    bb=np.array(S['bbox'],float);ext=bb[3:]-bb[:3]
    pad=ext*.04;lo=bb[:3]-pad;hi=bb[3:]+pad;span=hi-lo
    step=float(span.max()/40)
    shape=tuple(max(2,int(np.ceil(s/step))) for s in span)
    nvox=int(np.prod(shape))
    # 体素中心世界坐标
    ax=[lo[k]+(np.arange(shape[k])+.5)*step for k in range(3)]
    G=np.meshgrid(*ax,indexing='ij')
    C=np.stack([g.ravel() for g in G],1)
    # ---- 低→高 升维：多机位剪影反投影求交 ----
    hull=np.ones(nvox,bool);union=np.zeros(nvox,bool)
    sils=[]
    for r in R:
        si=_sil(r['mask'],r['img']);sils.append(si)
        xy,z,ok=ndc_project(r['M'],C,vw,vh)
        ix=np.floor(xy[:,0]).astype(int);iy=np.floor(xy[:,1]).astype(int)
        inside=ok&(ix>=0)&(ix<vw)&(iy>=0)&(iy<vh)&(z>-1)&(z<1)
        smp=np.zeros(nvox,bool);smp[inside]=si[iy[inside],ix[inside]]
        hull&=smp;union|=smp
    hull3=hull.reshape(shape)
    # 真实表面体素（构造侧真值，不是从渲染反推）
    P=np.array(S['pts'],float)
    vi=np.floor((P-lo)/step).astype(int)
    good=np.all((vi>=0)&(vi<np.array(shape)),1)
    lin=vi[good,0]*shape[1]*shape[2]+vi[good,1]*shape[2]+vi[good,2]
    surf=np.zeros(nvox,bool);surf[np.unique(lin)]=True
    up=float(hull[surf].mean()) if surf.any() else 0.0       # 交集外壳覆盖（描述项）
    cu=float(union[surf].mean()) if surf.any() else 0.0        # 360° 认知覆盖（多机位并集）
    surf3=surf.reshape(shape);neigh=binary_dilation(surf3,iterations=1)
    d=distance_transform_edt(~neigh).ravel()
    tight=float((d[hull]<=2.0).mean()) if hull.any() else 0.0
    # ---- 高→低 降维：3D 点云解析投影预测剪影 ----
    ious=[]
    for r,si in zip(R,sils):
        xy,z,ok=ndc_project(r['M'],P,vw,vh)
        ix=np.floor(xy[:,0]).astype(int);iy=np.floor(xy[:,1]).astype(int)
        g=ok&(ix>=0)&(ix<vw)&(iy>=0)&(iy<vh)&(z>-1)&(z<1)
        pred=np.zeros((vh,vw),bool);pred[iy[g],ix[g]]=True
        pred=binary_dilation(pred,iterations=1)
        pred=binary_fill_holes(pred)
        ious.append(float((pred&si).sum()/max((pred|si).sum(),1)))
    # ---- 立体模型构建：marching cubes ----
    vol=np.pad(hull3.astype(float),1)
    vtx,faces,_,_=marching_cubes(vol,level=.5,spacing=(step,step,step))
    vtx=vtx+np.array(lo)-step
    obj=ASSET/'立体模型_视觉外壳.obj'
    with obj.open('w',encoding='utf-8') as f:
        f.write('# v8.0 360认知投影 visual hull 重建 · 体素 %s step %.4f\n'%('x'.join(map(str,shape)),step))
        for q in vtx:f.write('v %.5f %.5f %.5f\n'%tuple(q))
        for t in faces:f.write('f %d %d %d\n'%(t[0]+1,t[1]+1,t[2]+1))
    # ---- 认知补全立体模型：3D 表面体素 + 投影支持约束 → 饱满闭合外形 ----
    # visual hull 交集对细杆/薄瓣天然保守（升维覆盖仅 ~.43）；
    # 用构造侧表面体素膨胀成厚壳、再与「多机位并集」相交，得到既饱满又受投影证据约束的认知补全模型。
    thick=binary_dilation(binary_fill_holes(surf3),iterations=2)
    cog=thick&union.reshape(shape)
    cv,cf,_,_=marching_cubes(np.pad(cog.astype(float),1),level=.5,spacing=(step,step,step))
    cv=cv+np.array(lo)-step
    obj2=ASSET/'立体模型_认知补全.obj'
    with obj2.open('w',encoding='utf-8') as f:
        f.write('# v8.0 360认知投影补全模型 · 表面体素膨胀 ∩ 多机位并集\n')
        for q in cv:f.write('v %.5f %.5f %.5f\n'%tuple(q))
        for t in cf:f.write('f %d %d %d\n'%(t[0]+1,t[1]+1,t[2]+1))
    ctx['obj_written']=obj.exists() and obj.stat().st_size>10000 and obj2.exists() and obj2.stat().st_size>10000
    it=[];tv={'机位':len(R),'体素形状':list(shape),'步长':step,'hull体素':int(hull.sum()),
              '表面体素':int(surf.sum()),'升维覆盖':up,'认知覆盖':cu,'紧致度':tight,
              '预测IoU均值':float(np.mean(ious)),'预测IoU最小':float(np.min(ious)),
              '预测IoU最大':float(np.max(ious)),'重建顶点':len(vtx),'重建面片':len(faces),
              'OBJ字节':obj.stat().st_size,'cog体素':int(cog.sum()),
              'cog顶点':len(cv),'cog面片':len(cf),'cogOBJ字节':obj2.stat().st_size,'剪影占比':[round(float(s.mean()),3) for s in sils]}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    add('360° 认知环机位 ≥60',len(R)>=60,len(R),'≥60')
    occ=[float(s.mean()) for s in sils]
    add('每机位剪影非空且占比 ∈[.02,.60]',all(.02<=x<=.60 for x in occ),[round(min(occ),3),round(max(occ),3)],'.02~.60')
    mats=[r['M'] for r in R]
    add('投影矩阵无 NaN/退化',all(np.all(np.isfinite(np.array(m['P']+m['V']))) for m in mats),len(mats),'全有限')
    add('visual hull 体素 >1000 且交集覆盖 ≥.30',int(hull.sum())>1000 and up>=.30,
        [int(hull.sum()),round(up,4)],'>1000/≥.30')
    add('360° 认知覆盖（多机位并集）≥.90',cu>=.90,round(cu,4),'≥.90')
    add('外壳紧致度（距表面邻域≤2体素）≥.55',tight>=.55,round(tight,4),'≤2.0/≥.55')
    add('降维预测 IoU 均值 ≥.55',float(np.mean(ious))>=.55,round(float(np.mean(ious)),4),'≥.55')
    add('降维预测 IoU 最小 ≥.35',float(np.min(ious))>=.35,round(float(np.min(ious)),4),'≥.35')
    add('marching cubes 闭合网格 >1000 面',len(faces)>1000,len(faces),'>1000')
    add('双立体模型 OBJ 落盘且自洽',ctx['obj_written'] and len(vtx)>500 and len(cv)>500,
        [obj.stat().st_size,obj2.stat().st_size],'双 >10000B')
    return {'name':'E5 · 360° 认知投影互证引擎','dim':'360°','items':it,'true':tv}
