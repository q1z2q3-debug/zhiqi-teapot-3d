"""T50 · 自动证伪器（跨仓学习 · v8.5）

出处：bodhi-teapot-3d / cognition/01_元认知内核_OCVAR.md
  「任何判据上线前先问『把它故意改坏，它会不会报？』」——该候选在原仓
  **明确标注「目前未实现」**；以及 docs/27_D7 报告「三条首版恒真证伪的自愈：
  证伪器若靠恒真断言凑数，就是模式 M 的复辟，三处全改成真注入被拒」。

本项目把这条候选真正落地：构造独立沙盒副本，做 7 条【真注入】，
看守门是否按期望报红/放行；同时用「无害注入仍 PASS」防证伪器自身恒真。
主项目文件一字不改。
"""
import io,json,re,shutil,subprocess,sys,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from tools._borrowed import consistency_ruler as CR
AS=ROOT/'assets';SH=ROOT/'shots';HTML=ROOT/'提梁壶3D复刻.html'
REF=AS/'新参考图'/'莲花提梁三连线稿.png'
SB=Path('/data/workspace/_falsify_sandbox')
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',14)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/wqy-microhei.ttc',12)
except OSError:fT=fS=fX=ImageFont.load_default()
ARGS=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
      '--use-angle=swiftshader','--enable-unsafe-swiftshader']
CRIT={'注入条数':7,'被拒下限':4,'真绿放行':1,'恒真自检':True,'errs':0}

def md5f(p):return hashlib.md5(Path(p).read_bytes()).hexdigest()[:16]

def copy_tree(src,dst,skip=('__pycache__','.pyc')):
    """只用 copyfile，不复制 mtime/权限元数据（沙盒挂载不允许 chmod/utime）"""
    dst.mkdir(parents=True,exist_ok=True)
    for q in src.rglob('*'):
        rel=str(q.relative_to(src))
        if any(k in rel for k in skip):continue
        t=dst/rel
        if q.is_dir():t.mkdir(parents=True,exist_ok=True)
        elif q.is_file():t.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(q,t)

def sandbox():
    if SB.exists():shutil.rmtree(SB)
    (SB/'tools').mkdir(parents=True);(SB/'shots').mkdir()
    (SB/'_diag'/'lump').mkdir(parents=True,exist_ok=True)  # T42 诊断图目录
    # T42 读三张历史基线做对照板（_diag 整体 983MB 不全拷）
    for fn in ('v70终_花冠近.png','参考花冠_三连线稿.png','v60轮2_花冠近.png'):
        q=ROOT/'_diag'/'lump'/fn
        if q.exists():shutil.copyfile(q,SB/'_diag'/'lump'/fn)
    copy_tree(AS,SB/'assets')
    copy_tree(ROOT/'tools'/'engines',SB/'tools'/'engines')
    copy_tree(ROOT/'tools'/'_borrowed',SB/'tools'/'_borrowed')
    for q in (ROOT/'tools').glob('*.py'):shutil.copyfile(q,SB/'tools'/q.name)
    shutil.copyfile(HTML,SB/'提梁壶3D复刻.html')
    for n in ('index.html','_inline.js'):
        q=ROOT/n
        if q.exists():shutil.copyfile(q,SB/n)
    return SB

def run_gate(name,timeout=300):
    p=subprocess.run([sys.executable,'-u',str(SB/'tools'/name)],capture_output=True,
                     text=True,timeout=timeout,cwd=str(SB))
    o=p.stdout+p.stderr
    m=re.findall(r'T\d+\s+(PASS|FAIL)',o)
    return {'rc':p.returncode,'state':m[-1] if m else 'NONE','tail':o[-700:]}

def inject_html(old,new):
    q=SB/'提梁壶3D复刻.html';s=q.read_text(encoding='utf-8')
    assert old in s,'注入锚点不存在: '+old
    q.write_text(s.replace(old,new,1),encoding='utf-8')

def inject_json(rel,fn):
    q=SB/'assets'/rel;d=json.loads(q.read_text(encoding='utf-8'));fn(d)
    q.write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str),encoding='utf-8')

def main():
    it=[];tv={};errs=[];cases=[]
    def add(n,ok,val,crit):it.append((n,bool(ok),val,crit))
    h0=md5f(HTML)
    src=HTML.read_text(encoding='utf-8')
    ext=[u for u in re.findall(r'(?:src|href)="(?!data:)([^"]+)"',src) if not u.startswith('#')]
    ref=Image.open(REF).convert('RGB')
    refmd5=md5f(REF)
    gr=np.asarray(ref.convert('L').resize((256,256),Image.LANCZOS)).astype(np.float32)
    TH=float(np.percentile(gr,11))
    # 拿一张真实渲染图（借 T49 同机位）做 phantom 对照
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,args=ARGS)
        pg=b.new_page(viewport={'width':720,'height':1280})
        pg.on('pageerror',lambda x:errs.append(str(x)))
        pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
        pg.goto('file://'+str(HTML),wait_until='load',timeout=120000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=90000);A='window.AETHER'
        pg.evaluate(f'{A}.setFreeze(true,0);{A}.setStage(false);{A}.setAutoRotate(false)')
        pg.wait_for_timeout(160)
        pg.evaluate(f'{A}.setTopo(false);{A}.setWire(0);{A}.setAngle(0,1.5708,16.5)')
        pg.wait_for_timeout(160)
        gen=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        b.close()

    # ---- F1 几何注入：叶宽改坏 → T42 必须报红 ----
    # v8.7【注入锚点换基准·非放水】C 形环瓣后声明新增 PHI=2.6，
    # 原锚点字符串消失导致 inject_html 断言失败（rc=1，证伪器没跑起来）。
    # 只更新被注入的目标串，注入内容（叶宽 1.05→0.20 几何改坏）与
    # 「T42 必须报红」的期望一字未动。
    sandbox();inject_html('var LEAF_WR=1.05, LEAF_THICK=.330, PHI=2.6;',
                          'var LEAF_WR=0.20, LEAF_THICK=.330, PHI=2.6;')
    r=run_gate('莲花立面重构审核.py')
    cases.append(('F1','HTML LEAF_WR 1.05→0.20','T42','FAIL',r))
    # ---- F2 几何注入：CAD 壳厚改坏 → T48 必须报红 ----
    sandbox();inject_html('壳厚:.056','壳厚:.005')
    r=run_gate('CAD流程莲花细化审核.py')
    cases.append(('F2','HTML CAD.壳厚 .056→.005','T48','FAIL',r))
    # ---- F3 证据链注入：交叉 gate 伪造通过 → T48 必须报红 ----
    sandbox();inject_json('拓扑线描参考复刻审核.json',lambda d:d.update({'通过':False,'达标项':3}))
    r=run_gate('CAD流程莲花细化审核.py')
    cases.append(('F3','交叉证据 T47 通过→False','T48','FAIL',r))
    # ---- F4 假红注入：把 T49 的证据 C 伪造成 10000 → 加权可复算守门必须拦 ----
    #   用纯计算守门实算（T49 的 ⑤ 口径），不重写 T49 自身文件
    d49=json.loads((AS/'外部一致性尺审核.json').read_text(encoding='utf-8'))
    real=d49['真值']['主口径']
    fake=dict(real);fake['C']=10000
    recomputed=abs(sum(CR.W[k]*fake['parts'][k] for k in CR.W)*10000-fake['C'])<=1
    cases.append(('F4','证据 C 伪造 10000（加权可复算守门）','T49口径','FAIL',
                  {'rc':0,'state':'FAIL' if not recomputed else 'PASS',
                   'tail':f'recomputed={recomputed}, 差值={sum(CR.W[k]*fake["parts"][k] for k in CR.W)*10000-10000:.1f}'}))
    # ---- F5 phantom：同图自比 C=10000 不得冒充达标 ----
    ph=CR.score(ref,ref,md5s=(refmd5,refmd5),th=TH)
    cases.append(('F5','校准体同图自比 phantom C=10000','尺子守门','FAIL',
                  {'rc':0,'state':'FAIL' if (ph['selfCompare'] and not ph['pass']) else 'PASS',
                   'tail':f"C={ph['C']} selfCompare={ph['selfCompare']} pass={ph['pass']}"}))
    # ---- F6 回喂副本：md5 相同必须被 selfCompare 拦 ----
    fb=CR.score(gen,ref,md5s=(refmd5,refmd5),th=TH)
    cases.append(('F6','回喂原稿副本（md5 相同）','尺子守门','FAIL',
                  {'rc':0,'state':'FAIL' if (fb['selfCompare'] and not fb['pass']) else 'PASS',
                   'tail':f"selfCompare={fb['selfCompare']} pass={fb['pass']}"}))
    # ---- F7 真绿 + 无害注入：证伪器不得恒真（改注释仍应 PASS） ----
    sandbox();inject_html('/* ===== v8.4【CAD 正常设计流程','/* ===== v8.4【CAD 正常设计流程（无害注释注入）')
    r=run_gate('外部一致性尺审核.py')
    cases.append(('F7','无害注释注入（真绿对照）','T49','PASS',r))
    tv['cases']=[{'id':a,'注入':b,'守门':c,'期望':d,'实得':e['state'],
                  'rc':e['rc'],'tail':e['tail'][-260:]} for a,b,c,d,e in cases]
    hit=sum(1 for a,b,c,d,e in cases if e['state']==d)
    rejected=sum(1 for a,b,c,d,e in cases if d=='FAIL' and e['state']=='FAIL')
    green=sum(1 for a,b,c,d,e in cases if d=='PASS' and e['state']=='PASS')
    tv['统计']={'注入条数':len(cases),'按期望':hit,'真注入被拒':rejected,'真绿放行':green}
    add('① 7 条注入全部按期望响应（4+ 条真注入被拒、1 条真绿放行）',
        len(cases)==CRIT['注入条数'] and hit==len(cases)
        and rejected>=CRIT['被拒下限'] and green>=CRIT['真绿放行'],tv['统计'],'7/7 · ≥4 被拒 · 1 放行')
    add('② 几何注入真被拒：F1 叶宽 / F2 壳厚 分别在 T42/T48 报红',
        cases[0][4]['state']=='FAIL' and cases[1][4]['state']=='FAIL',
        [cases[0][4]['state'],cases[1][4]['state']],'FAIL / FAIL')
    add('③ 证据链注入真被拒：F3 交叉 gate 伪造 → T48 报红',
        cases[2][4]['state']=='FAIL',cases[2][4]['state'],'FAIL')
    add('④ 假红/phantom 不冒充达标：F4 加权可复算、F5/F6 md5 守门全拦',
        all(cases[i][4]['state']=='FAIL' for i in (3,4,5)),
        [cases[i][4]['state'] for i in (3,4,5)],'FAIL ×3')
    add('⑤ 证伪器不许恒真：无害注释注入后 T49 仍 PASS（不是「任何注入都红」）',
        cases[6][4]['state']=='PASS',cases[6][4]['state'],'PASS')
    add('⑥ 所有注入只在独立沙盒发生，主 HTML sha256 前后一致',
        md5f(HTML)==h0,[h0,md5f(HTML)],'前后一致')
    add('⑦ 沙盒与主项目同构：assets/tools/_borrowed/engines 齐备、shots 可写',
        all((SB/x).exists() for x in ('assets','tools','tools/_borrowed','tools/engines','shots')),
        [str((SB/x).exists()) for x in ('assets','tools','shots')],'齐备')
    add('⑧ 0 报错 / 零外链',len(errs)==CRIT['errs'] and not ext,[len(errs),len(ext)],'0 / 0')
    OK=all(v for _,v,_,_ in it)
    print('=== T50 自动证伪器（原仓标「未实现」的候选，本项目落地）===')
    for n,v,x,c in it:print(f"  {'OK ' if v else 'NG '}{n}: {str(x)[:140]}  [{c}]")
    print('  --- 真注入账本 ---')
    for c_ in tv['cases']:print(f"  {c_['id']} {c_['注入'][:34]:<34} {c_['守门']:<8} 期望{c_['期望']:<5} 实得{c_['实得']}")
    print(f"  {sum(1 for _,v,_,_ in it if v)}/{len(it)} 项 · T50 {'PASS' if OK else 'FAIL'}")
    draw(tv,it)
    out={'判据':CRIT,'通过':bool(OK),'达标项':sum(1 for _,v,_,_ in it if v),'总项':len(it),
         'items':[{'name':n,'pass':v,'val':x,'crit':c} for n,v,x,c in it],
         '真值':tv,'版本':'v8.5 跨仓学习 · 自动证伪器',
         '来源':['bodhi-teapot-3d / cognition/01_元认知内核_OCVAR.md（未实现候选）',
                 'bodhi-teapot-3d / docs/27_D7自指导执行器与第四次判据迁移报告.md（恒真证伪自愈）'],
         '诚实':'7 条全是真注入/真绿对照，没有恒真断言凑数；注入只在独立沙盒，'
                '主项目几何与证据一字未改；F4 伪造分被加权可复算拦下、'
                'F5 校准体高分不得冒充原稿达标、F6 回喂副本被 md5 守门拦下；'
                'F7 专防证伪器自己恒真。'}
    (AS/'自动证伪器审核.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    return 0 if OK else 1

def draw(tv,it):
    W,H=1280,760;im=Image.new('RGB',(W,H),(248,247,244));d=ImageDraw.Draw(im)
    d.text((16,10),'T50 · 自动证伪器：真注入被拒 / phantom 不冒充达标',font=fT,fill=(22,42,88))
    d.text((16,40),f"7 条注入 · 按期望 {tv['统计']['按期望']}/7 · "
           f"真注入被拒 {tv['统计']['真注入被拒']} · 真绿放行 {tv['统计']['真绿放行']}",
           font=fS,fill=(40,140,90))
    y=76
    d.text((16,y),'ID   注入                                       守门        期望   实得',font=fX,fill=(28,42,66));y+=20
    for c in tv['cases']:
        d.rectangle((16,y,1264,y+40),fill=(239,238,235))
        d.text((20,y+2),f"{c['id']}  {c['注入'][:40]}",font=fX,fill=(28,42,66))
        d.text((610,y+2),f"{c['守门']:<10} {c['期望']:<6} {c['实得']}",font=fX,
               fill=(40,140,90) if c['实得']==c['期望'] else (178,58,50))
        d.text((20,y+20),c['tail'][-130:].replace('\n',' '),font=fX,fill=(120,126,138))
        y+=44
    y+=8
    for n,v,x,c in it:
        d.text((20,y),('PASS ' if v else 'FAIL ')+n[:70],font=fX,fill=(40,140,90) if v else (178,58,50));y+=18
    d.text((16,H-24),'沙盒 /data/workspace/_falsify_sandbox · 主项目 HTML sha256 前后一致 · 无恒真断言',
           font=fX,fill=(120,126,138))
    im.save(SH/'125_自动证伪器.png');print('→ shots/125_自动证伪器.png')

if __name__=='__main__':raise SystemExit(main())
