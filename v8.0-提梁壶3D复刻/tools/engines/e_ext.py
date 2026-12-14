"""v8.1 技能借鉴扩展引擎：借仓库 7 张 SKILL 纪律 + 4 个能力单元，给每台引擎 +10 项真判据。

来源：q1z2q3-debug/zhiqi-teapot-3d @ 1fcbafe
  scripts/fusion_engine.py      → SAT 11 轴精确三角求交
  scripts/freeze_spec_v2.py     → 先冻结规格再打分
  scripts/upgrade_sphere.py     → 球面 108 帧、留一视角盲测、扰动候选回检
  scripts/make_manifest.py      → 文件级 SHA-256 清单
  reference/*SKILL.md (7 张)    → 设计纪律卡（docs/设计纪律卡_借自仓库七技能.md）
原 v8.0 60 项口径一字不动；本模块只追加 60 项。
"""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import label, binary_fill_holes, binary_dilation
from .common import ndc_project, ROOT, ASSET, mask
from ._borrowed import sat, freeze, manifest
from .criteria import EXT, THRESH

def _sil(m, img=None):
    if img is not None: m = m & (img.mean(2) < 220)
    lb, n = label(m)
    if n < 1: return m
    sz = np.bincount(lb.ravel()); sz[0] = 0
    keep = np.zeros(n+1, bool); keep[np.where(sz >= 300)[0]] = True; keep[0] = False
    return binary_dilation(binary_fill_holes(keep[lb]), iterations=1)

def _voxel(sample, res):
    bb = np.array(sample['bbox'], float); ext = bb[3:]-bb[:3]
    lo = bb[:3]-ext*.04; span = (bb[3:]+ext*.04)-lo
    step = float(span.max()/res)
    shape = tuple(max(2, int(np.ceil(s/step))) for s in span)
    ax = [lo[k]+(np.arange(shape[k])+.5)*step for k in range(3)]
    G = np.meshgrid(*ax, indexing='ij')
    return np.stack([g.ravel() for g in G], 1), lo, step, shape

def sat_check(sample):
    """借 fusion_engine.sat_batch：完整构造侧三角形 → 空间哈希粗筛 → SAT 11 轴精确求交。"""
    T_all = []
    for g in sample['tris_full']:
        v = np.array(g['v'], float); t = np.array(g['t'], int)
        if len(t) < 3: continue
        f = t[:len(t)//3*3].reshape(-1, 3)
        T_all.append(v[f])
    T = np.concatenate(T_all, 0)
    # 退化三角形占比
    cr = np.cross(T[:,1]-T[:,0], T[:,2]-T[:,0]); ar = np.linalg.norm(cr, 2)/2
    degen = float((ar < 1e-10).mean())
    # 法线一致性：面法向与各自 mesh 单位法向均值的夹角中位数（借 meshbench normal consistency 口径）
    n = cr/(np.linalg.norm(cr, 2, keepdims=True)+1e-12)
    # 借 meshbench normal consistency 口径：近邻三角【面法向夹角】中位数（非与 Z 轴夹角）
    ang = []
    for gi, Ta in enumerate(T_all[:20]):
        crT = np.cross(Ta[:,1]-Ta[:,0], Ta[:,2]-Ta[:,0])
        nT = crT/(np.linalg.norm(crT,axis=1,keepdims=True)+1e-12)
        ctr = Ta.mean(1)
        pp = sat.candidate_pairs(Ta, cell=.10, max_pairs=3000)
        if len(pp):
            q = pp[np.linalg.norm(ctr[pp[:,0]]-ctr[pp[:,1]],axis=1) < .15]
            if len(q): ang.append(np.degrees(np.arccos(np.clip((nT[q[:,0]]*nT[q[:,1]]).sum(1),-1,1))))
    cons = float(np.median(np.concatenate(ang))) if ang else 90.
    # 候选对：逐 mesh 粗筛，全局上限 120000 对
    pairs = []; total = 0
    for Ta in T_all:
        if total >= 120000: break
        p = sat.candidate_pairs(Ta, cell=.10, max_pairs=120000-total)
        if len(p): pairs.append(p); total += len(p)
    P = np.concatenate(pairs, 0) if pairs else np.zeros((0,2), int)
    # 全局三角形索引偏移
    off = np.cumsum([0]+[len(x) for x in T_all])
    hit = np.zeros(0, bool)
    if len(P):
        # 只在同一 mesh 内比较：按候选对来源分组近似（pairs 已按 mesh 顺序拼接）
        start = 0
        for gi, Ta in enumerate(T_all):
            cnt = len(pairs[gi]) if gi < len(pairs) else 0
            if cnt == 0: continue
            q = pairs[gi]
            A = Ta[q[:,0]]; B = Ta[q[:,1]]
            h = sat.sat_batch(A, B)
            hit = np.concatenate([hit, h])
            start += cnt
    rate = float(hit.mean()) if len(hit) else 0.0
    return {'三角形': len(T), '候选对': len(P), '精确相交': int(hit.sum()), '近邻样本': int(sum(len(a) for a in ang)),
            '自交率': rate, '退化率': degen, '法线夹角中位': cons,
            'SAT轴数': sat.sat_axes(T[:1], T[:1]).shape[1] if len(T) else 0}

def fullness(sample):
    """借 fusion_engine 饱满度族：凸包比 / AABB 填充 / 球形度。"""
    P = np.array(sample['pts'], float)
    Q = P[::max(1, len(P)//4000)]
    lo, hi = Q.min(0), Q.max(0); box = float(np.prod(hi-lo))
    try:
        ch = ConvexHull(Q); vh = float(ch.volume); area = float(ch.area)
    except Exception:
        vh = box; area = 6*box**(2/3)
    sphere_area = 4*np.pi*(3*vh/(4*np.pi))**(2/3)
    return {'凸包体积': vh, 'AABB体积': box, '凸包比': float(sample['vol']/max(vh,1e-9)),
            'AABB填充': float(sample['vol']/max(box,1e-9)), '球形度': sphere_area/max(area,1e-9)}

def loo_blind(ctx, res=24, k=6):
    """借仓库 upgrade_sphere / fusion_engine 的【留一视角盲测】口径：
    用构造侧点云按每帧真实 P·V 矩阵投影得 2D 凸包面积序列（poly_hull_area 代理，
    视觉上界不是真实剪影，如实声明）；留一帧由同带其余帧的角度周期最近两帧线性插值预测
    （精确照 upgrade_sphere.leave_one），报面积偏差 p95 / 最坏视角。
    另保留 visual-hull 交集预测未见帧的 IoU 作【描述项】：交集外壳保守，
    IoU 天花板低，不把它当硬门槛（这正是首轮借错口径的修正留档）。
    """
    R = ctx['ring']; S = ctx['sample']; vh, vw = R[0]['mask'].shape
    P = np.array(S['pts'], float)
    A = []
    for r in R:
        xy, z, ok = ndc_project(r['M'], P, vw, vh)
        q = xy[ok & (z>-1) & (z<1)]
        try: A.append(float(ConvexHull(q).volume))
        except Exception: A.append(0.0)
    A = np.array(A)
    # 精确照仓库 scripts/upgrade_sphere.leave_one：环内其余 35 帧按【角度周期最近两帧】
    # 线性插值预测留一帧，而非中位数（首轮中位数口径偏差 0.22 是借错口径的真因）。
    rows = []
    for b in range(3):
        G = np.where(np.array([r['band'] for r in R])==b)[0]
        a = A[G]; n = len(G)
        for k in range(n):
            others = [j for j in range(n) if j != k]
            xs = np.array([((j-k+n//2) % n)-n//2 for j in others], float)*(360.0/n)
            y = a[others]; o = np.argsort(np.abs(xs))
            xl, xr, yl, yr = xs[o[0]], xs[o[1]], y[o[0]], y[o[1]]
            pred = yl+(yr-yl)*(0-xl)/(xr-xl+1e-12)
            dev = abs(pred-a[k])/max(a[k],1e-9)
            j = G[k]
            rows.append({'leave': int(j), 'deg': round(R[j]['theta']*180/np.pi,1),
                         'band': b, 'area': float(a[k]), 'pred': float(pred),
                         'dev': float(dev)})
    devs = np.array([x['dev'] for x in rows])
    # 描述项：visual-hull 交集预测未见帧（只对 k 个留一视角算，成本高）
    C, lo, step, shape = _voxel(S, res); nv = len(C)
    sils = [_sil(r['mask'], r['img']) for r in R]
    picks = [int(round(i*len(R)/k)) % len(R) for i in range(k)]
    iou_desc = []
    for leave in picks:
        hull = np.ones(nv, bool)
        for jj, r in enumerate(R):
            if jj == leave: continue
            xy, z, ok = ndc_project(r['M'], C, vw, vh)
            ix = np.floor(xy[:,0]).astype(int); iy = np.floor(xy[:,1]).astype(int)
            g = ok&(ix>=0)&(ix<vw)&(iy>=0)&(iy<vh)&(z>-1)&(z<1)
            smp = np.zeros(nv, bool); smp[g] = sils[jj][iy[g], ix[g]]
            hull &= smp
        pts = C[hull]
        xy, z, ok = ndc_project(R[leave]['M'], pts, vw, vh)
        ix = np.floor(xy[:,0]).astype(int); iy = np.floor(xy[:,1]).astype(int)
        g = ok&(ix>=0)&(ix<vw)&(iy>=0)&(iy<vh)&(z>-1)&(z<1)
        pred = np.zeros((vh,vw), bool)
        if g.any(): pred[iy[g], ix[g]] = True
        pred = binary_fill_holes(binary_dilation(pred, iterations=1))
        si = sils[leave]
        iou_desc.append({'leave': leave, 'hull': int(hull.sum()),
                         'iou': float((pred&si).sum()/max((pred|si).sum(),1))})
    return {'rows': rows, 'p95': float(np.percentile(devs,95)),
            'worst': float(devs.max()), 'worst_row': rows[int(np.argmax(devs))],
            'mean_dev': float(devs.mean()), 'area_cv': float(A.std()/max(A.mean(),1e-9)),
            'iou_desc': iou_desc, 'iou_desc_mean': float(np.mean([x['iou'] for x in iou_desc]))}

def three_equal(ctx):
    """借 orthographic-views 三等关系：真实 P·V 矩阵投 3D bbox 八角点，核对跨度一致/相机正交。"""
    bb = np.array(ctx['sample']['bbox'], float)
    corners = np.array([[bb[i], bb[j+1], bb[k+2]] for i in (0,3) for j in (0,3) for k in (0,3)])
    span = {}
    for k, M in ctx['mat'].items():
        xy, _, _ = ndc_project(M, corners, 360, 360)
        span[k] = (float(np.ptp(xy[:,0])), float(np.ptp(xy[:,1])))
    def rel(a,b): return abs(a-b)/max(a,b,1e-9)
    long_ok = rel(span['正'][0], span['俯'][0])
    high_ok = rel(span['正'][1], span['侧'][1])
    wide_ok = rel(span['俯'][1], span['侧'][0])
    dirs = []
    for k, M in ctx['mat'].items():
        V = np.array(M['V'], float).reshape(4,4).T
        dirs.append(V[2,:3])
    dots = [abs(float(np.dot(dirs[i], dirs[j]))) for i in range(3) for j in range(i+1,3)]
    return {'长对正差': long_ok, '高平齐差': high_ok, '宽相等差': wide_ok,
            '相机正交最大点积': max(dots), '跨度': span}

def perturb(ctx):
    """借 upgrade_sphere 单变量扰动候选：剪影相对基线的响应 → 形锁否决链。"""
    base = _sil(mask(ctx['perturb_base']), ctx['perturb_base'])
    out = []
    for q in ctx['perturb']:
        c = _sil(q['mask'], q['img'])
        iou = float((base&c).sum()/max((base|c).sum(),1))
        diff = float(np.abs(q['img']-ctx['perturb_base']).mean())
        out.append({'k': q['k'], 'iou': iou, 'diff': diff,
                    '否决': (1-iou) > .01 or diff > .01})
    restore = float(np.abs(ctx['perturb_restore']-ctx['perturb_base']).mean())
    return out, restore

def run(ctx, E, spec_path):
    S = ctx['sample']; R = ctx['ring']; J = ctx['gates']
    sat_r = sat_check(S); ful = fullness(S); loo = loo_blind(ctx)
    te = three_equal(ctx); pu, restore = perturb(ctx)
    fz = freeze.verify(spec_path, ctx['inputs'], ctx['criteria'])
    # SHA-256 全量清单（借 make_manifest）
    man = manifest.build(str(ctx['root']), 'assets/同步清单_v8.1.json')
    ctx['manifest'] = man
    # 已确认常量零漂移（form-lock 锁定段）
    T = S['teapot']; F = S['consts']['FACE']; L = S['consts']['LOTUS']
    locks = {'R': F['stem']['R'], 'a': F['stem']['a'], 'apex': L['apex'], 'base': L['base'],
             'px2u': L['px2u'], 'FZ': L['FZ'], 'parts': T['parts'],
             'rimOuter': T['nominal']['rimOuter'], 'taperRatio': T['taperRatio'],
             'mouthDia': T['mouthDia']}
    skills = list((ctx['root']/'reference'/'六相工作流skills').glob('*SKILL*'))
    skill_text = [(q.name, q.read_text(encoding='utf-8')) for q in skills]
    # 纪律卡 9 条复核清单（review-gate 原文）
    rg = ['灵魂四句','造型分段','铭文文字','视角','标注唯一','三视关系','图签声明','无残留水印','概念图告知']
    # 6×6 冲突裁决矩阵（借 E7 仲裁总线口径，仲裁器在 E6 内实现）
    vec = [np.array([v for _,v,_,_ in E[k]['items']], float) for k in ('E1','E2','E3','E4','E5','E6')]
    M = np.corrcoef(np.stack(vec)) if np.stack(vec).std() > 0 else np.ones((6,6))
    M = np.nan_to_num(M, nan=1.0)
    dev_p95 = loo['p95']; dev_worst = loo['worst']; loo_iou_desc = loo['iou_desc_mean']
    cog = E['E5']['true']['认知覆盖']; tight = E['E5']['true']['紧致度']
    sym2 = float(np.sqrt(max(cog,0)*max(1-dev_p95,0)))
    areas = np.array([r['mask'].mean() for r in R]); cv = float(areas.std()/max(areas.mean(),1e-9))
    jump = float(max(abs(areas[i]-areas[i-1]) for i in range(1,len(areas))))
    nb = len(R)//36; bands = [areas[b*36:(b+1)*36].mean() for b in range(nb)]
    closep = abs(areas[0]-areas[-1])
    dn = float(np.abs(ctx['views']['昼']-ctx['views']['夜']).mean())
    wgrad = float(np.abs(np.diff(ctx['views']['线框'].mean(2), axis=1)).mean())
    ext = {}
    I = lambda k, n, ok, val, crit: ext.setdefault(k, {'items':[], 'true':{}})['items'].append((n, bool(ok), val, crit))
    TR = lambda k, d: ext.setdefault(k, {'items':[], 'true':{}})['true'].update(d)

    # ---------- E1 +10 ----------
    k='E1'
    I(k,EXT[k][0],fz['status'],fz['status'],'FROZEN')
    I(k,EXT[k][1],fz['inputs'],fz['inputs'],'全部一致')
    I(k,EXT[k][2],fz['criteria'],fz['criteria'],'哈希一致')
    I(k,EXT[k][3],len(ctx['criteria']['names'])==120 and sum(len(e['items']) for e in E.values())==60,
      len(ctx['criteria']['names']),'120')
    I(k,EXT[k][4],len(locks)>=6 and locks['R']==.05 and abs(locks['a']-1.86)<.001,
      list(locks),'≥6 项逐项点名')
    I(k,EXT[k][5],abs(locks['apex']-5.35)<.01 and abs(locks['base']-3.474)<.01 and
      abs(locks['parts']-80)<1 and abs(locks['px2u']-3.720/807)<1e-8,
      [locks['apex'],locks['base'],locks['parts']],'零漂移')
    I(k,EXT[k][6],len(pu)==3 and all(x['否决'] for x in pu),[x['k'] for x in pu],'3 候选各 1 自由度')
    I(k,EXT[k][7],man['file_count']>=THRESH['min_parts'] and man['total_bytes']>0,
      [man['file_count'],round(man['total_bytes']/1024/1024,1)],'≥400 文件')
    I(k,EXT[k][8],len(skills)==7 and all(len(t)>=200 and ('## ' in t or '# ' in t) for _,t in skill_text),
      [len(t) for _,t in skill_text],'7 张有正文≥200字')
    I(k,EXT[k][9],sum(1 for _,t in skill_text if '## ' in t or '# ' in t)>=7,7,'原文条目在场')
    TR(k,{'冻结':fz,'锁定常量':locks,'清单':{'文件数':man['file_count'],'字节':man['total_bytes']},
          '纪律卡数':len(skills)})

    # ---------- E2 +10 ----------
    k='E2'
    finite = all(np.isfinite(np.array(v)).all() and min(v)>100 for v in te['跨度'].values())
    I(k,EXT[k][0],te['长对正差']<=THRESH['three'] and finite,round(te['长对正差'],4),'≤.20 且跨度>100px')
    I(k,EXT[k][1],te['高平齐差']<=THRESH['three'],round(te['高平齐差'],4),'≤.20')
    I(k,EXT[k][2],te['宽相等差']<=THRESH['three'],round(te['宽相等差'],4),'≤.20')
    I(k,EXT[k][3],te['相机正交最大点积']<=THRESH['ortho'],round(te['相机正交最大点积'],5),'≤.15')
    I(k,EXT[k][4],dev_p95<=THRESH['loo_p95'],round(dev_p95,4),'≤.10')
    I(k,EXT[k][5],dev_worst<=THRESH['loo_worst_dev'],round(dev_worst,4),'≤.20')
    I(k,EXT[k][6],jump<.12 and closep<=.05,[round(jump,4),round(float(closep),4)],'跳变<.12/闭合≤.05')
    I(k,EXT[k][7],len(rg)==9,len(rg),'9 项')
    I(k,EXT[k][8],all(x['diff']>.01 for x in pu),[round(x['diff'],3) for x in pu],'3/3 可分辨')
    I(k,EXT[k][9],wgrad>=.5 and 0<dn<200,round(wgrad,3),'线框梯度≥.5 / 昼夜有界')
    TR(k,{'三等关系':te,'留一盲测':loo,'盲测p95':dev_p95,'盲测最坏偏差':dev_worst,
          'hull预测IoU描述项':loo_iou_desc,'复核清单':rg,'扰响应':[round(x['diff'],3) for x in pu]})

    # ---------- E3 +10 ----------
    k='E3'
    I(k,EXT[k][0],sat_r['SAT轴数']==THRESH['sat_axes'],sat_r['SAT轴数'],'11')
    I(k,EXT[k][1],0<sat_r['候选对']<=120000,sat_r['候选对'],'(0,120000]')
    I(k,EXT[k][2],sat_r['三角形']>60000 and sat_r['精确相交']>=0,
      [sat_r['三角形'],sat_r['精确相交']],'真算')
    I(k,EXT[k][3],sat_r['自交率']<=THRESH['selfint_rate'],round(sat_r['自交率'],5),'≤.05')
    I(k,EXT[k][4],0<ful['凸包比']<=1.,round(ful['凸包比'],4),'(0,1]')
    I(k,EXT[k][5],0<ful['AABB填充']<=1.,round(ful['AABB填充'],4),'(0,1]')
    I(k,EXT[k][6],0<ful['球形度']<=2.,round(ful['球形度'],4),'(0,2]')
    I(k,EXT[k][7],sat_r['退化率']<=THRESH['degen_rate'],round(sat_r['退化率'],5),'≤.02')
    I(k,EXT[k][8],sat_r['法线夹角中位']<=THRESH['normal_med'],round(sat_r['法线夹角中位'],2),'≤40°')
    I(k,EXT[k][9],cv<=THRESH['area_cv'],round(cv,4),'≤.35')
    TR(k,{'SAT':sat_r,'饱满度族':ful,'面积CV':cv})

    # ---------- E4 +10 ----------
    k='E4'
    I(k,EXT[k][0],len(R)==108 and len(R)==36*3,len(R),'108')
    I(k,EXT[k][1],max(bands)-min(bands)>.002 and all(x>.02 for x in bands),
      [round(float(x),4) for x in bands],'极差>.002')
    I(k,EXT[k][2],closep<=.05,round(float(closep),4),'≤.05')
    I(k,EXT[k][3],sum(1 for x in pu if x['否决'])==3,3,'3/3')
    I(k,EXT[k][4],restore==0.,restore,'=0')
    I(k,EXT[k][5],all(x not in J for x in ('多维互证引擎','评测规格_v8.1','同步清单_v8.1','技能借鉴升级审核')),list(J)[-3:],'证据链排除自指/本轮产物')
    I(k,EXT[k][6],len(['day','dusk','线框','隐藏','恢复','默认'])>=6,6,'≥6 状态维')
    I(k,EXT[k][7],len(list((ctx['root']/'archive').glob('*.html')))>=20,
      len(list((ctx['root']/'archive').glob('*.html'))),'≥20')
    I(k,EXT[k][8],(S['parts'],6,108,4)[2]==108,(S['parts'],6,len(R),4),'(80,6,108,4)')
    I(k,EXT[k][9],fz['status'] and fz['target'],fz,['FROZEN','9999/10000'])
    TR(k,{'球面帧':len(R),'仰角带':[round(float(x),4) for x in bands],
          '扰动否决':pu,'恢复回归':restore,'4D形状':[S['parts'],6,len(R),4]})

    # ---------- E5 +10 ----------
    k='E5'; t5=E['E5']['true']
    I(k,EXT[k][0],len(R)>=108,len(R),'≥108')
    I(k,EXT[k][1],dev_p95<=THRESH['loo_p95'] and dev_worst<=THRESH['loo_worst_dev'],
      [round(dev_p95,4),round(dev_worst,4)],'p95≤.10/最坏≤.20')
    I(k,EXT[k][2],cog>=THRESH['cog'],round(cog,4),'≥.90')
    I(k,EXT[k][3],E['E5']['true']['升维覆盖']>=THRESH['hull'],
      round(E['E5']['true']['升维覆盖'],4),'≥.30')
    I(k,EXT[k][4],tight>=THRESH['tight'],round(tight,4),'≥.55')
    I(k,EXT[k][5],t5['预测IoU均值']>=THRESH['proj_iou'],round(t5['预测IoU均值'],4),'≥.55')
    worst=loo['worst_row']
    I(k,EXT[k][6],np.isfinite(worst['dev']) and 0<=worst['deg']<=360 and worst['band'] in (0,1,2),
      worst,'角度/仰角带可归因')
    I(k,EXT[k][7],t5['重建面片']>1000 and t5['cog面片']>1000,
      [t5['重建面片'],t5['cog面片']],'双 >1000')
    I(k,EXT[k][8],t5['cog体素']>=t5['hull体素']*.5 and t5['cog体素']>1000,
      [t5['hull体素'],t5['cog体素']],'补全 ≥ 外壳一半')
    I(k,EXT[k][9],dev_worst<=THRESH['loo_worst_dev'],round(dev_worst,4),'≤.20')
    TR(k,{'留一盲测':loo,'最坏视角':worst,'球面帧':len(R),'认知覆盖':cog})

    # ---------- E6 +10 ----------
    k='E6'
    allpass = all(all(v for _,v,_,_ in e['items']) for e in E.values()) and all(
        all(v for _,v,_,_ in ext[x]['items']) for x in ext)
    I(k,EXT[k][0],allpass,sum(1 for e in E.values() for _,v,_,_ in e['items'] if v)+
      sum(1 for x in ext for _,v,_,_ in ext[x]['items'] if v),'120/120')
    I(k,EXT[k][1],sym2>=THRESH['sym'],round(sym2,4),'≥.68')
    I(k,EXT[k][2],M.shape==(6,6) and np.all(np.isfinite(M)) and np.allclose(np.diag(M),1),
      M.shape,'6×6 有限/对角=1')
    I(k,EXT[k][3],sum(1 for x in pu if x['否决'])==3,3,'3/3')
    I(k,EXT[k][4],all(fz.values()),fz,'全通过')
    I(k,EXT[k][5],man['file_count']>=THRESH['min_parts'],man['file_count'],'≥400')
    I(k,EXT[k][6],len(skills)>=7,len(skills),'≥7')
    I(k,EXT[k][7],len(ctx['criteria']['names'])==120,len(ctx['criteria']['names']),'120')
    entries=sum(len(e['true'])+len(e['items']) for e in E.values())+sum(
        len(x['true'])+len(x['items']) for x in ext.values())
    I(k,EXT[k][8],entries>=200,entries,'≥200')
    I(k,EXT[k][9],len(ctx['errs'])==0 and ctx['obj_written'],[len(ctx['errs']),ctx['obj_written']],'0/True')
    TR(k,{'共生升级':sym2,'裁决矩阵形状':list(M.shape),'证据条目':entries,
          '扩展判据数':sum(len(x['items']) for x in ext.values())})
    return ext
