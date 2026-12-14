"""借自仓库 scripts/freeze_spec_v2.py：先冻结评测规格再允许打分。
口径不可随结果漂移；输入文件 SHA-256 + 判据名/阈值哈希 + 目标分。
"""
import json,hashlib
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()

def freeze(out,inputs,criteria,target=9999,full=10000,parent=None):
    spec={'protocol':'evaluation-spec-v8.1','status':'FROZEN',
          'note':'v8.0 60 项口径一字不动；新增 60 项为技能借鉴扩展包；v8.2 因 HTML 增加拓扑线描显示层而重冻结输入，判据名与阈值哈希未变、口径不漂移。'
                 '少一项最少扣 70 分 → 最高 9930 < 9999，9999 档仍为全绿硬门槛。',
          'inputs_sha256':{k:sha(str(v)) for k,v in inputs.items()},
          'criteria_count':(len(criteria['names']) if isinstance(criteria,dict) and 'names' in criteria else len(criteria)),
          'criteria_sha256':digest(criteria),
          'criteria':criteria,'target':target,'full':full,
          'parent':parent,'borrowed_from':'q1z2q3-debug/zhiqi-teapot-3d @ 1fcbafe'}
    Path(out).write_text(json.dumps(spec,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return spec

def verify(spec_path,inputs,criteria):
    s=json.loads(Path(spec_path).read_text(encoding='utf-8'))
    return {'status':s.get('status')=='FROZEN',
            'inputs':all(s['inputs_sha256'].get(k)==sha(str(v)) for k,v in inputs.items()),
            'criteria':s.get('criteria_sha256')==digest(criteria) and
                       s.get('criteria_count')==(len(criteria['names']) if isinstance(criteria,dict) and 'names' in criteria else len(criteria)),
            'target':s.get('target')==9999 and s.get('full')==10000}
