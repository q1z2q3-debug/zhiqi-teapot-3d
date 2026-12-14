# -*- coding: utf-8 -*-
"""离散结构参数扫描：leaf_count / petal 层瓣数 / 网格密度。"""
import json,os,sys,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS
P=str(ASSETS/'handle_params.json'); ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ev():
    for c in ([sys.executable,'scripts/build_geom.py','--geom-only'],[sys.executable,'scripts/score_handle.py']):
        r=subprocess.run(c,cwd=ROOT,capture_output=True,text=True)
        if r.returncode: return -1
    return json.load(open(str(ASSETS/'handle_score.json')))['grid_score_pct']
base=json.load(open(P)); best=(ev(),dict())
print('base',best[0],flush=True)
grid=[
 ('leaf_count',[6,8,10,12,14,16]),
 ('petal_per_layer',[5,6,7,8]),
 ('petal_layers',[2,3]),
 ('leaf_nu',[7,9,11,13]),
 ('leaf_nv',[5,7,9]),
]
for k,vals in grid:
    for v in vals:
        d=dict(base); d[k]=v
        if k=='petal_layers' and v==3:
            d['petal_Lp']=base['petal_Lp']+[0.22]; d['petal_Wp']=base['petal_Wp']+[0.07]; d['petal_alpha']=base['petal_alpha']+[0.15]
        json.dump(d,open(P,'w'),ensure_ascii=False,indent=1)
        s=ev(); mark=''
        if s>best[0]: best=(s,dict(d)); mark=' NEW BEST'
        print(k,v,'->',s,mark,flush=True)
    json.dump(base,open(P,'w'),ensure_ascii=False,indent=1)
json.dump(best[1],open(P,'w'),ensure_ascii=False,indent=1)
print('BEST',best[0],{k:best[1][k] for k,_ in grid},flush=True)
