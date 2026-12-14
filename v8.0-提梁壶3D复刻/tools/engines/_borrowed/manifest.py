"""借自仓库 scripts/make_manifest.py：文件级 SHA-256 全量清单。"""
import json,hashlib,os
from pathlib import Path
from .freeze import sha

def build(root,out,exclude=('.git','__pycache__','_diag')):
    root=Path(root);rows=[]
    for base,dirs,fs in os.walk(root):
        dirs[:]=[d for d in dirs if d not in exclude]
        for fn in sorted(fs):
            p=Path(base)/fn;rel=str(p.relative_to(root))
            if rel==out:continue
            rows.append({'path':rel,'bytes':p.stat().st_size,'sha256':sha(p)})
    rows.sort(key=lambda r:r['path'])
    d={'project':'提梁壶3D复刻 v8.1','generated_by':'tools/engines/_borrowed/manifest.py',
       'file_count':len(rows),'total_bytes':sum(r['bytes'] for r in rows),'files':rows}
    (root/out).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    return d
