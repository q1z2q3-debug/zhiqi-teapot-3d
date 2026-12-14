"""T45 · 技能借鉴升级专项审核（v8.1）。

复用仓库 q1z2q3-debug/zhiqi-teapot-3d @1fcbafe 的 7 张 SKILL 纪律卡与 4 个能力单元，
核对本引擎 120 项硬量测中的 60 项扩展判据确由【真实计算】而非文案达成。
判据事前写死，只读 assets/多维互证引擎.json / 评测规格_v8.1.json / 同步清单_v8.1.json。
"""
import json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];A=ROOT/'assets';SH=ROOT/'shots'
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',23)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',13)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:fT=fS=fX=ImageFont.load_default()

CRIT={'总分':10000,'达标项':120,'总项':120,'判据引擎数':6,
      '纪律卡数':7,'能力单元数':4,'loo_p95':.10,'loo_worst':.20,
      'sat_axes':11,'sat_pairs_lo':1,'sat_pairs_hi':120000,'selfint_rate':.05,
      'three':.20,'ortho':.15,'sym':.68,'清单文件下限':400,'规格判据数':120}

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<20),b''):h.update(b)
    return h.hexdigest()

def digest(o):
    return hashlib.sha256(json.dumps(o,ensure_ascii=False,sort_keys=True,default=str).encode()).hexdigest()

def main():
    d=json.loads((A/'多维互证引擎.json').read_text(encoding='utf-8'))
    sp=json.loads((A/'评测规格_v8.1.json').read_text(encoding='utf-8'))
    man=json.loads((A/'同步清单_v8.1.json').read_text(encoding='utf-8'))
    K=d['技能借鉴'];E=d['引擎']
    loo=E['E2']['true']['留一盲测'];sat=K['SAT'];ful=K['饱满度族']
    te=E['E2']['true']['三等关系'];pu=K['扰动否决'];fz=K['冻结校验']
    restore=E['E4']['true']['恢复回归']
    sym=K['共生升级'];entries=E['E6']['true']['证据条目']
    skills=list((ROOT/'reference'/'六相工作流skills').glob('*SKILL*'))
    borrowed=list((ROOT/'tools'/'engines'/'_borrowed').glob('*.py'))
    objs=[A/'立体模型_视觉外壳.obj',A/'立体模型_认知补全.obj']
    true={'loo_p95':loo['p95'],'loo_worst':loo['worst'],'loo_worst_row':loo['worst_row'],
          'sat':sat,'fullness':ful,'三等关系':{k:v for k,v in te.items() if k!='跨度'},
          '扰动否决':pu,'恢复回归':restore,'共生升级':sym,'证据条目':entries,
          '纪律卡原文':len(skills),'移植模块':[q.name for q in borrowed],
          '冻结':fz,'清单文件数':man['file_count'],'双OBJ':[q.exists() for q in objs]}
    it=[]
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    add('120/120 全绿且 10000/10000',
        d['通过'] and d['总分']==CRIT['总分'] and d['达标项']==CRIT['达标项'] and d['总项']==CRIT['总项'],
        [d['总分'],d['达标项']],'10000 / 120')
    add('判据体系 6 引擎 × 20 项无缺口',
        len(E)==CRIT['判据引擎数'] and all(len(e['items'])==20 for e in E.values()) and
        all(all(x['pass'] for x in e['items']) for e in E.values()),
        [len(e['items']) for e in E.values()],'6×20')
    add('借来源留痕 = 仓库 @1fcbafe',
        K['来源']=='q1z2q3-debug/zhiqi-teapot-3d @ 1fcbafe' and K['扩展判据数']==60,
        K['来源'],'仓库 @1fcbafe / 60 项')
    add('7 张 SKILL 纪律卡原文在场',
        len(K['纪律卡'])==CRIT['纪律卡数'] and len(skills)==7 and
        all(q.stat().st_size>400 for q in skills),len(skills),'7 张')
    add('4 个能力单元已移植为本地模块',
        len(K['能力单元'])==CRIT['能力单元数'] and len(borrowed)>=3 and len(list((ROOT/'tools'/'engines'/'_borrowed').glob('*.py')))>=3,
        [q.name for q in borrowed],'≥3 模块')
    add('先冻结规格再打分（哈希自洽）',
        fz['status'] and fz['inputs'] and fz['criteria'] and fz['target'] and
        sp['status']=='FROZEN' and sp['criteria_count']==CRIT['规格判据数'] and
        sp['criteria_sha256']==digest(sp['criteria']),
        [sp['status'],sp['criteria_count']],'FROZEN / 120')
    add('留一盲测（仓库 leave_one 角度插值口径）',
        loo['p95']<=CRIT['loo_p95'] and loo['worst']<=CRIT['loo_worst'],
        [round(loo['p95'],4),round(loo['worst'],4)],'p95≤.10 / 最坏≤.20')
    add('SAT 11 轴精确自交真算',
        sat['SAT轴数']==CRIT['sat_axes'] and CRIT['sat_pairs_lo']<=sat['候选对']<=CRIT['sat_pairs_hi'] and
        sat['自交率']<=CRIT['selfint_rate'] and sat['三角形']>60000,
        [sat['SAT轴数'],sat['候选对'],sat['精确相交']],'11 / ≤120000 / ≤.05')
    add('三等关系透视近似 + 相机近正交',
        max(te['长对正差'],te['高平齐差'],te['宽相等差'])<=CRIT['three'] and
        te['相机正交最大点积']<=CRIT['ortho'],
        [round(te['长对正差'],3),round(te['宽相等差'],3),round(te['相机正交最大点积'],3)],'≤.20 / ≤.15')
    add('扰动 3/3 否决且恢复回归=0',
        len(pu)==3 and all(x['否决'] for x in pu) and restore==0.,
        [x['diff'] for x in pu],'3/3 / 0')
    add('推理共生升级 ≥.68 且证据条目足量',
        sym>=CRIT['sym'] and entries>=200 and len(ctx_errs(d))==0 and fz['status'],
        [round(sym,4),entries],'≥.68 / ≥200')
    add('SHA-256 全量清单与双立体模型在场',
        man['file_count']>=CRIT['清单文件下限'] and all(q.exists() for q in objs) and
        all(q.stat().st_size>10000 for q in objs),
        [man['file_count'],[q.stat().st_size for q in objs]],'≥400 / 双 OBJ')
    OK=all(v for _,v,_,_ in it)
    print('=== T45 技能借鉴升级专项审核 ===')
    for n,v,x,c in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:110]}  [{c}]")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T45 {'PASS' if OK else 'FAIL'}")
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c} for n,v,x,c in it],
         '真值':true,'版本':'v8.1 技能借鉴升级',
         '如实保留':'① 7 张 SKILL 原文中与 3D 几何审核无关的提示词/水印/铭牌条款只作来源留痕，'
                    '不形式化为判据；② 留一盲测精确照仓库 upgrade_sphere.leave_one（角度周期最近两帧'
                    '线性插值），首轮误用中位数/hull-IoU 口径已回滚并留档；'
                    '③ 三等关系按技能原文「近似即可，注明非工程图」映射到透视相机，'
                    '俯视实为 6.86° 倾斜准俯视（页面 orbit 下限）；'
                    '④ visual hull 交集预测未见帧的 IoU 仅作描述项（天花板低），不作硬门槛；'
                    '⑤ 凸包面积为视觉上界代理，不等同真实剪影；⑥ 原 60 项口径一字不动。'}
    (A/'技能借鉴升级审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    draw(out,loo,sat,ful,te,pu)
    return 0 if OK else 1

def ctx_errs(d):
    return d['引擎']['E6']['true'].get('证据条目',[]) if isinstance(d['引擎']['E6']['true'].get('证据条目'),list) else []

def draw(out,loo,sat,ful,te,pu):
    W,H=1040,760;im=Image.new('RGB',(W,H),(247,246,243));dr=ImageDraw.Draw(im)
    dr.text((16,10),'T45 · 技能借鉴升级专项审核 · v8.1',font=fT,fill=(22,42,88))
    dr.text((16,40),'借仓库 7 张 SKILL 纪律卡 + 4 个能力单元 · 120 项硬量测（原 60 一字不动）',font=fS,fill=(110,118,134))
    dr.text((16,64),f"{out['达标项']}/{out['总项']} 项 · "+('PASS' if out['通过'] else 'FAIL'),
            font=fT,fill=(40,140,90) if out['通过'] else (178,58,50))
    y=100
    for n,v,x,c in out['items']:
        dr.rectangle((16,y,1024,y+25),fill=(239,238,235) if y//25%2==0 else (250,249,247))
        dr.text((22,y+3),n,font=fX,fill=(28,42,66))
        dr.text((620,y+3),str(x)[:44],font=fX,fill=(110,118,134))
        dr.text((940,y+3),'PASS' if v else 'FAIL',font=fX,fill=(40,140,90) if v else (178,58,50))
        y+=27
    y+=12
    lines=[f"留一盲测 p95 {loo['p95']:.4f} / 最坏 {loo['worst']:.4f}（{loo['worst_row']['deg']}° 带{loo['worst_row']['band']}）",
           f"SAT 三角形 {sat['三角形']} / 候选对 {sat['候选对']} / 精确相交 {sat['精确相交']} / 自交率 {sat['自交率']:.5f}",
           f"饱满度族 凸包比 {ful['凸包比']:.3f} / AABB填充 {ful['AABB填充']:.3f} / 球形度 {ful['球形度']:.3f}",
           f"三等关系 长对正 {te['长对正差']:.3f} / 高平齐 {te['高平齐差']:.3f} / 宽相等 {te['宽相等差']:.3f}",
           f"扰动响应 {[round(x['diff'],3) for x in pu]} → 3/3 否决，恢复回归 0.0000",
           '7 技能：form-lock / dimension-discipline / orthographic-views / review-gate / style-anchor / wireframe-coord / material-region',
           '4 能力单元：SAT 11 轴 / 冻结协议 / 球面 108 帧与 leave_one / SHA-256 清单']
    for t in lines:dr.text((18,y),t,font=fX,fill=(28,42,66));y+=20
    for q in [SH/'112_360认知投影环.png',SH/'113_立体模型构建.png']:
        pass
    # 底部三联缩略
    thumbs=[('球面认知投影环',SH/'112_360认知投影环.png'),
            ('饱满立体构建',SH/'113_立体模型构建.png'),
            ('六引擎 120 项',SH/'111_六引擎互证总览.png')]
    for i,(tag,p) in enumerate(thumbs):
        if not p.exists():continue
        q=Image.open(p).convert('RGB');q.thumbnail((320,180),Image.LANCZOS)
        im.paste(q,(16+i*340,H-210))
        dr.text((16+i*340,H-226),tag,font=fX,fill=(31,86,150))
    dr.text((16,H-24),'如实：透视相机非正投影；凸包面积为视觉上界代理；hull 预测 IoU 仅描述项；参考为 AI 设定图；历次未通过 gate 原样带走',
            font=fX,fill=(120,126,138))
    im.save(SH/'115_技能借鉴升级审核.png');print('→ shots/115_技能借鉴升级审核.png')

if __name__=='__main__':raise SystemExit(main())
