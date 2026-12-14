import json,os,sys,subprocess
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from _paths import ASSETS
P=str(ASSETS/'handle_params.json'); ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ev():
    for c in ([sys.executable,'scripts/build_geom.py','--geom-only'],[sys.executable,'scripts/score_handle.py']):
        if subprocess.run(c,cwd=ROOT,capture_output=True,text=True).returncode: return -1
    return json.load(open(str(ASSETS/'handle_score.json')))['grid_score_pct']
base=json.load(open(P)); best=(ev(),dict(base)); print('base',best[0],flush=True)
for lc in [16,18,20,24]:
  for nu in [9,13]:
    for nv in [7,9]:
      d=dict(base); d['leaf_count']=lc; d['leaf_nu']=nu; d['leaf_nv']=nv
      json.dump(d,open(P,'w'),ensure_ascii=False,indent=1)
      s=ev(); mark=''
      if s>best[0]: best=(s,dict(d)); mark=' NEW BEST'
      print(lc,nu,nv,'->',s,mark,flush=True)
json.dump(best[1],open(P,'w'),ensure_ascii=False,indent=1)
print('BEST',best[0],'leaf_count',best[1]['leaf_count'],'nu',best[1]['leaf_nu'],'nv',best[1]['leaf_nv'],flush=True)
