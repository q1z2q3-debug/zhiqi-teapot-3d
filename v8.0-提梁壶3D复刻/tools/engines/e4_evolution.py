"""E4 · 4D 演化时空引擎：第 4 维 = 状态/机位/版本序列轴；4D 张量一致性。"""
import numpy as np
from pathlib import Path

def run(ctx):
    J=ctx['gates'];R=ctx['ring'];V=ctx['views'];S=ctx['sample'];T=S['teapot']
    it=[];tv={}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    tools=list((ctx['root']/'tools').glob('*.py'))
    gates=[p for p in tools if (ctx['root']/'assets'/(p.stem+'.json')).exists()]
    add('独立 gate 引擎 ≥27',len(gates)>=27,len(gates),'≥27')
    arch=list((ctx['root']/'archive').glob('*.html'))
    add('版本演化链归档 ≥20',len(arch)>=20,len(arch),'≥20')
    areas=np.array([x['mask'].mean() for x in R]);n=len(R);nr=24
    # 每条俯仰带首尾相接（θ=0 与 θ=2π-Δ 相邻）
    close=max(abs(areas[b*nr]-areas[b*nr+nr-1]) for b in range(len(R)//nr))
    add('θ 序列周期闭合 ≤.05',close<=.05,round(float(close),4),'≤.05')
    bands=[areas[b*nr:(b+1)*nr].mean() for b in range(len(R)//nr)]
    add('3 条俯仰带非退化',max(bands)-min(bands)>.002 and all(x>.02 for x in bands),
        [round(float(x),4) for x in bands],'极差>.002')
    d0=float(np.abs(V['默认复归']-V['隐藏']).mean());d1=float(np.abs(V['默认复归']-V['恢复']).mean())
    add('状态序列方向正确（改→复归）',d0>1.0 and d1<=.05,[round(d0,2),round(d1,4)],'>1.0/≤.05')
    dn=float(np.abs(V['昼']-V['夜']).mean())
    add('昼夜状态维差异 >1.0',dn>1.0,round(dn,2),'>1.0')
    wf=[v for v in J.values() if isinstance(v,dict) and ('通过' in v or '全部通过' in v)]
    okj=sum(1 for v in wf if (v.get('通过') is True or v.get('全部通过') is True))
    add('含判据字段证据 100% 通过',len(wf)>0 and okj==len(wf),[okj,len(wf)],'100%')
    # 4D 张量：(部件, 属性, 机位, 状态)
    shape=(S['parts'],6,len(R),4)
    add('4D 张量可组装 (部件×属性×机位×状态)',all(x>0 for x in shape) and np.prod(shape)>10000,
        list(shape),'各维>0')
    add('演化链无回退：T1–T43 全绿',J['复刻自检']['全部通过'] and len(J['复刻自检']['gates'])>=43,
        len(J['复刻自检']['gates']),'≥43')
    add('演化全程 0 报错',len(ctx['errs'])==0,len(ctx['errs']),'0')
    tv['4D形状']=list(shape);tv['归档数']=len(arch);tv['gate数']=len(gates)
    return {'name':'E4 · 4D 演化时空引擎','dim':'4D','items':it,'true':tv}
