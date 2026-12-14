"""E3 · 3D 几何拓扑引擎：顶点/法线/面片/体积/饱满度/法线方向覆盖。"""
import numpy as np

def run(ctx):
    S=ctx['sample'];J=ctx['gates'];T=S['teapot']
    P=np.array(S['pts'],float);N=np.array(S['norms'],float)
    bb=S['bbox'];ext=[bb[3]-bb[0],bb[4]-bb[1],bb[5]-bb[2]]
    boxvol=float(np.prod(ext));vol=float(S['vol'])
    fill=vol/boxvol if boxvol>0 else 0
    nl=np.linalg.norm(N,axis=1);nd=float(np.abs(nl-1).mean())
    # 法线球面方向覆盖：量化到 6^3 方向 bin
    q=np.clip(np.floor((N+1)*3),0,5).astype(int)
    bins=np.unique(q[:,0]*36+q[:,1]*6+q[:,2]);cover=len(bins)/216
    it=[];tv={'体积':vol,'包围盒体积':boxvol,'饱满度':fill,'法线覆盖':cover,
              '顶点':S['verts'],'面片':S['tris'],'部件':S['parts'],'bbox':bb}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    lo_=sum(m['outlines'] for m in S['meshes'] if m['lotus'])
    add('部件 80 / 莲花 8 / 莲花件无描边壳',S['parts']==80 and sum(1 for m in S['meshes'] if m['lotus'])==8 and lo_==0,
        [S['parts'],sum(1 for m in S['meshes'] if m['lotus']),lo_],'80/8/0')
    add('顶点>30k / 面片>40k / NaN=0',S['verts']>30000 and S['tris']>40000 and S['nan']==0,
        [S['verts'],S['tris'],S['nan']],'30k/40k/0')
    add('索引化几何 ≥95%（2 件非索引）',S['indexed']>=.95*len(S['meshes']) and S['tris']>0,
        [S['indexed'],len(S['meshes'])],'≥76/80')
    add('散度定理体积 ∈(0, 包围盒)',0<vol<boxvol,[round(vol,1),round(boxvol,1)],'0<V<Vbox')
    add('饱满度 V/Vbox ≥.06',fill>=.06,round(fill,4),'≥.06')
    add('法线单位长度偏差 ≤.02',nd<=.02,round(nd,5),'≤.02')
    add('法线球面方向覆盖 ≥.40',cover>=.40,round(cover,3),'≥.40')
    t37=J['真穿孔审核']
    add('真穿孔射线证据在场',t37['通过'] and J['莲纹融入提梁杆审核']['通过'],True,'T37/T43 通过')
    add('分组 11/36 与隐藏态 0/14',S['handleN']==11 and S['earN']==36 and ctx['visH']==0 and ctx['visE']==14,
        [S['handleN'],S['earN'],ctx['visH'],ctx['visE']],'11/36/0/14')
    add('接口矩阵 9 部件齐备',len(T['interfaces'])==9 and T['facetCount']==0 and T['smoothTube'],len(T['interfaces']),'9')
    return {'name':'E3 · 3D 几何拓扑引擎','dim':'3D','items':it,'true':tv}
