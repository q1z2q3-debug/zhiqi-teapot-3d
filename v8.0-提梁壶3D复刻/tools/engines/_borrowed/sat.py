"""借自仓库 scripts/fusion_engine.py：SAT 11 轴精确三角求交（向量化）。
来源留痕见 README.md。只借算法口径，重实现以适配本项目完整三角形真值。
"""
import numpy as np
from collections import defaultdict

def tri_aabb(T):
    return np.stack([T.min(1),T.max(1)],axis=1)

def sat_axes(TA,TB):
    eA=np.stack([TA[:,1]-TA[:,0],TA[:,2]-TA[:,1],TA[:,0]-TA[:,2]],axis=1)
    eB=np.stack([TB[:,1]-TB[:,0],TB[:,2]-TB[:,1],TB[:,0]-TB[:,2]],axis=1)
    axes=[]
    for e in (eA,eB):
        n=np.cross(e[:,0],e[:,1]);L=np.linalg.norm(e[:,0],axis=1)*0+np.linalg.norm(n,axis=1)+1e-12
        axes.append(n/L[:,None])
    for u in range(3):
        for v in range(3):
            c=np.cross(eA[:,u,:],eB[:,v,:]);L=np.linalg.norm(c,axis=1)+1e-12
            axes.append(c/L[:,None])
    return np.stack(axes,axis=1)   # (M,11,3)

def sat_batch(TA,TB,eps=1e-8):
    """(M,3,3) 严格相交布尔：任一轴投影区间分离即不相交；接触不算相交。"""
    M=len(TA)
    if M==0:return np.zeros(0,bool)
    AX=sat_axes(TA,TB)
    pa=np.einsum('mka,mia->mki',AX,TA)   # (M,11,3)
    pb=np.einsum('mka,mia->mki',AX,TB)
    sep=(pa.max(2)<=pb.min(2)+eps)|(pb.max(2)<=pa.min(2)+eps)
    return ~sep.any(1)

def candidate_pairs(T,cell=.08,max_pairs=200000):
    """空间哈希粗筛同部件非邻接三角对（借 upgrade_sphere.part_selfint 口径）。"""
    box=tri_aabb(T);ctr=box.mean(1)
    keys=np.floor(ctr/cell).astype(int)
    grid=defaultdict(list)
    for i,k in enumerate(keys):grid[tuple(k)].append(i)
    seen=set();pairs=[]
    for k,inds in grid.items():
        near=set()
        for dx in (-1,0,1):
            for dy in (-1,0,1):
                for dz in (-1,0,1):
                    near.update(grid.get((k[0]+dx,k[1]+dy,k[2]+dz),[]))
        for i in inds:
            for j in near:
                if j<=i:continue
                key=(i,j)
                if key in seen:continue
                seen.add(key)
                # 同面三角（来自同一多边形扇形三角化）不算自交
                if abs(i-j)<=2 and np.abs(ctr[i]-ctr[j]).max()<cell*2:continue
                pairs.append(key)
                if len(pairs)>=max_pairs:return np.array(pairs,int)
    return np.array(pairs,int).reshape(-1,2)
