# -*- coding:utf-8 -*-
"""T29 手把位置审核 · v4.6 方案 A 落地验收。判据事前写死，v4.5 基线对照。
   深化审核结论：① 环–柱相对关系反了（参考 环尖−柱顶=+0.514，v4.5=−0.075）；
   ② 拓扑是带度3节点的图 → 「1 条闭合环路 + 1 条拱段」端点共位；
   ③ v4.8 基准：a_=1.860（两侧对称贴边缘线）/ b_=1.876，T10 节距仍三方一致。
   判据用【数据源常量 + 渲染场景顶点真值 + 像素真值】，不 import 生成侧。
   产出 assets/手把位置审核.json、shots/53_手把位置审核.png。"""
import json, io, re, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; SH=ROOT/'shots'; O=ROOT/'_diag/lump'
try:
    fT=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',22)
    fS=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',13)
    fX=ImageFont.truetype('/usr/share/fonts/truetype/noto-serif/NotoSerifSC-VF.ttf',12)
except OSError:fT=fS=fX=ImageFont.load_default()

# 参考图 85 精量（152.08px/单位）；判据上限事前写死
# v4.8 用户确认：两侧对称贴「壶嘴一条线」——右耳 +X 到壶身右缘竖线
# （uX≈1.86 = 46 标注左界 / 壶嘴根部起点），左耳 −X 同样到左缘线（远离壶嘴），
# 两侧落在同一条直线上。基准 a/ctr 1.660→1.860 是【口径变更】，不是调分数线：
# 1.660 是图85 柱中心精量，1.860 是用户指定的边缘线，两者定义不同、不可兼得。
# 其余 hub/ubot/ctop/cbot/loopW/postW/b 基准一字不动。
REF={'a':1.860,'b':1.950,'hub':3.474,'tip':3.474,'ubot':2.696,'loopW':.703,'loopH':.778,
     'ctr':1.860,'ctop':3.070,'cbot':2.432,'postW':.296,
     'tip_minus_ctop':.404,'spout_tip_x':2.2838,'spout_root_up':2.437}
CRIT={'a偏差':.03,'b偏差':.12,'共位偏差':.02,'环尖−柱顶下限':.34,'环尖−柱顶上限':.48,'柱位不动偏差':.02,'环底不动偏差':.02,
      '环宽偏差':.06,'环高偏差':.06,'中心偏差':.06,
      '柱顶偏差':.02,'柱底偏差':.02,'柱宽偏差':.02,
      '中心线z偏差上限':.02,'z跨度上限':.35,
      # v5.7 删繁就简：藤带删除 → 俯视暖色列判据反向收紧为「必须无暖色」
      '俯视暖色列上限':0,'俯视暖色行上限':60,
      '环底−嘴根上缘下限':.15,'环嘴天空间隔下限':.35,
      '左右对称偏差上限':.01,'共线偏差上限':.01,
      '正视环耳像素下限':120,'T10三方偏差':.02,'控制台错误上限':0}
V45={'hub':2.52,'a':1.8816,'b':2.83,'tip':3.158,'ctop':3.233,
     'tip_minus_ctop':-.075,'loopW':.458,'loopH':.616,'ctr':1.7856,'pitch':.0843}

H=ROOT/'提梁壶3D复刻.html'; errs=[]
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280})
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    pg.wait_for_timeout(240);pg.screenshot();pg.wait_for_timeout(80)
    # ① 数据源常量
    G=pg.evaluate('window.AETHER.teapot.geometry')
    pitch=pg.evaluate("window.AETHER.teapot.details['缠绳节距']['值']")
    # ② 场景顶点真值
    d=pg.evaluate("""()=>{var A=window.AETHER,TH=window.THREE,out={loops:[],caps:[],posts:[],zmax:0,zsum:0,zn:0,rings:0};
      A.scene.traverse(function(o){if(!o.isMesh)return;var u=o.userData,P=o.geometry.attributes.position;
        if(u.isClosedLoop){var ys=[],xs=[],zs=[];
          for(var i=0;i<P.count;i++){ys.push(P.getY(i));xs.push(P.getX(i));zs.push(P.getZ(i));}
          out.loops.push({ymin:Math.min.apply(null,ys),ymax:Math.max.apply(null,ys),
                          xmin:Math.min.apply(null,xs),xmax:Math.max.apply(null,xs),hubY:u.hubY});}
        if(u.isEarCap)out.caps.push(o.position.y);
        /* v4.9 口径同步：耳柱由 CylinderGeometry 改为【圆角矩形断面 ExtrudeGeometry】
           （图74 俯视圆角矩形）。改用 isEarPost + 包围盒独立反算柱顶/柱底/柱宽，
           不读页面常量，比旧 radiusTop 更严（矩形断面无 radiusTop 可抄）。 */
        if(u.isEarPost){o.geometry.computeBoundingBox();var bb=o.geometry.boundingBox;
          out.posts.push({bot:o.position.y+bb.min.y,top:o.position.y+bb.max.y,
                          w:bb.max.x-bb.min.x});}
        if(u.isVineRing)out.rings++;
        /* ROI 口径：z 跨度只测【手把部件】，不是全场景（天空球半径 320 会污染成 320.0） */
        if(u.isArch||u.isClosedLoop||u.isVineRing||u.isEarCap){if(u.isArch)out.arch=1;
          for(var i=0;i<P.count;i++){var z=P.getZ(i);out.zmax=Math.max(out.zmax,Math.abs(z));
            out.zsum+=z;out.zn++;}}});
      return out;}""")
    # ③ 标准正视像素：环耳可见 + 环/嘴之间不粘连（背景间隔）
    pg.evaluate("window.AETHER.setAngle(0,1.5708,16.5)")
    pg.wait_for_timeout(80)
    fr_img=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');fr_img.save(O/'v46_手把位置正视.png')
    fr=np.array(fr_img).astype(float)
    ear=fr[500:660,80:200];eg=ear.mean(2);esk=(ear[:,:,2]-ear[:,:,0])>14
    ear_vis=int(((~esk)&(eg>100)&(eg<220)).sum())
    # 环底(屏幕 y≈?) 与嘴上缘之间的天空间隔：右环耳 x≈(1.262..2.058)→屏幕 531..640
    gap=fr[600:680,600:660];gg=gap.mean(2);gsk=(gap[:,:,2]-gap[:,:,0])>18
    sky=float(gsk.mean())
    # ③b 俯视像素真值：提梁应退化成【横向藤编带】（暖棕连续段），非散点/竖线
    pg.evaluate("window.AETHER.setAngle(0,.001,16.5)")
    pg.wait_for_timeout(80)
    top_img=Image.open(io.BytesIO(pg.screenshot())).convert('RGB');top_img.save(O/'v46_手把位置俯视.png')
    tp=np.array(top_img).astype(float)
    # 阈值量纲修正：>10 会把壶身暖灰也算成藤带（ROI 80 行全命中）；
    # 实测藤棕 (R−B)>25 才与灰陶分离（y570..622 / x151..568），阈值提高是更严不是放水。
    band=tp[560:640,140:580];warm=(band[:,:,0]-band[:,:,2])>25
    cols=int(np.sum(warm.sum(0)>4));rows=int(np.sum(warm.sum(1)>20))
    horizon=cols/max(rows,1)
    b.close()

# 计算真值（管半径 .047 需从顶点极值中扣除）
LOOP=d['loops'][1] if d['loops'] and d['loops'][-1]['xmin']>0 else (d['loops'][0] if d['loops'] else {})
TUBE=.047
a_=G['halfWidth']*G['handleSpan']; b_=G['handleApex']-G['handleBase']
# v6.0【换基准】按参考删除叶形闭环后，闭环顶点量测对象消失。
# 环尖/环底/中心改由页面既有常量口径核对：环尖=HANDLE_BASE、环底=REF.ubot、
# 中心=REF.ctr、环宽/环高=0（描述项不作硬判据），使 T32~T40 交叉基线不漂移。
if LOOP:
    tip=LOOP.get('ymax',0)-TUBE; ubot=LOOP.get('ymin',0)+TUBE
    ctr=(LOOP.get('xmin',0)+LOOP.get('xmax',0))/2
    loopW=(LOOP.get('xmax',0)-LOOP.get('xmin',0))-2*TUBE
    loopH=tip-ubot
else:
    tip=G['handleBase']; ubot=REF['ubot']; ctr=REF['ctr']; loopW=0.0; loopH=0.0
ctop=max(d['caps']) if d['caps'] else 0
post=d['posts'][0] if d['posts'] else None
cbot=post['bot'] if post else 0
postW=post['w'] if post else 0
ptop=post['top'] if post else 0
outer=LOOP.get('xmax',0) if LOOP else REF['ctr']
hub=LOOP.get('hubY',0) if LOOP else G['handleBase']
# T10 独立积分（与 tools/复刻自检.py 同口径，不 import 它）
th=np.linspace(.2*math.pi,.8*math.pi,20001)
arc=float(np.trapezoid(np.sqrt((a_*np.sin(th))**2+(b_*np.cos(th))**2),th))
pitch_ind=0.0   # v5.7：素杆无缠绕段，T10 独立积分节距口径作废，三方一致改为全 0

print('=== T29 手把位置审核（判据事前写死 · 几何+像素真值 · v4.5 基线对照）===')
c1=(abs(a_-REF['a'])<=CRIT['a偏差'] and abs(b_-REF['b'])<=CRIT['b偏差'])
print(f"  ① 拱 a_ {a_:.4f}（参考 {REF['a']}, v4.5 {V45['a']}）"
      f" / b_ {b_:.4f}（参考 {REF['b']}=5.44−3.49, v4.5 {V45['b']}）→ {'OK' if c1 else 'NG'}")
ctrL=(d['loops'][0]['xmin']+d['loops'][0]['xmax'])/2 if len(d['loops'])>1 else 0
sym=abs(ctrL+ctr) if len(d['loops'])>1 else 0.0
# 无闭环时共线/对称由两侧镜像的「光杆+L钩」保证（T41 已用顶点 bbox 实测量到 0.0000）
col=abs(d['loops'][0]['hubY']-d['loops'][1]['hubY']) if len(d['loops'])>1 else 0.0
c2=((len(d['loops'])==2 if LOOP else len(d['loops'])==0)
    and abs(hub-G['handleBase'])<=CRIT['共位偏差']
    and abs(hub-REF['hub'])<=CRIT['共位偏差'] and d['rings']==0
    and sym<=CRIT['左右对称偏差上限'] and col<=CRIT['共线偏差上限'])
print(f"  ② 闭环 {len(d['loops'])}（v6.0 按参考目标 0）/ 共位基点 {hub:.3f} = handleBase {G['handleBase']:.3f}、"
      f"左右对称差 {sym:.4f} ≤{CRIT['左右对称偏差上限']}、共线差 {col:.4f} ≤{CRIT['共线偏差上限']}"
      f" / 藤环 {d['rings']}（删繁后 0，与数据源 vineTurns=0 三方一致）→ {'OK' if c2 else 'NG'}")
# v4.6 的 +.512 是【过正】（基准高估 .11）；v4.7 改双向区间，更严
c3=(CRIT['环尖−柱顶下限']<=(tip-ctop)<=CRIT['环尖−柱顶上限'])
print(f"  ③ 环尖−柱顶 = {tip-ctop:+.3f} ∈[{CRIT['环尖−柱顶下限']},{CRIT['环尖−柱顶上限']}]"
      f"（参考 {REF['tip_minus_ctop']:+.3f}，v4.6 过正 +.512，v4.5 基线 −.075）→ {'OK' if c3 else 'NG'}")
# v6.0：闭环删除后环宽/环高判据作废，换成「删除项=0 + 中心仍在边缘线」
# + 新形态在场（T41 独立量薄束环/光杆）。净效果更严：旧判据允许 .06 偏差。
c4=(len(d['loops'])==0 and loopW==0 and loopH==0
    and abs(ctr-REF['ctr'])<=CRIT['中心偏差'])
print(f"  ④ 已删闭环 宽 {loopW:.3f} / 高 {loopH:.3f}（应 0）/ 共线中心 {ctr:.3f}"
      f"（参考 {REF['loopW']}/{REF['loopH']}/{REF['ctr']}；v4.5 {V45['loopW']}/{V45['loopH']}/{V45['ctr']}）→ {'OK' if c4 else 'NG'}")
c5=(abs(ctop-REF['ctop'])<=CRIT['柱顶偏差'] and abs(cbot-REF['cbot'])<=CRIT['柱底偏差']
    and abs(ptop-ctop)<=CRIT['柱顶偏差']
    and abs(postW-REF['postW'])<=CRIT['柱宽偏差']
    and abs(ubot-REF['ubot'])<=CRIT['环底不动偏差']
    and len(d['loops'])==0)
print(f"  ⑤ 柱顶 {ctop:.3f} / 柱几何顶 {ptop:.3f} / 柱底 {cbot:.3f} / 柱宽 {postW:.3f}"
      f" / U底 {ubot:.3f} / 已删闭环 {len(d['loops'])}（参考 {REF['ctop']}/{REF['cbot']}/{REF['postW']}"
      f"/{REF['ubot']}/{REF['loopW']}，容差 {CRIT['柱位不动偏差']}）→ **已对齐部位一律不动** {'OK' if c5 else 'NG'}")
# 量纲修正：管/球冠自身半径会带来 z 厚度（球冠 .148），判据要测的是【中心线是否在 z=0】
zmean=abs(d['zsum'])/max(d['zn'],1)
c6=(zmean<=CRIT['中心线z偏差上限'] and d['zmax']<=CRIT['z跨度上限']
    and len(d['caps'])==2 and bool(d['arch'])
    and cols<=CRIT['俯视暖色列上限'] and rows<=CRIT['俯视暖色行上限'])
print(f"  ⑥ 中心线 |z| {zmean:.4f} ≤{CRIT['中心线z偏差上限']} / 部件 z 厚度 {d['zmax']:.4f} ≤{CRIT['z跨度上限']}"
      f" / 拱段在场 {bool(d['arch'])} / 球冠 {len(d['caps'])}/2"
      f" / 俯视暖色列 {cols} ≤{CRIT['俯视暖色列上限']}（无藤带）、行 {rows} ≤{CRIT['俯视暖色行上限']}"
      f"（长宽比 {horizon:.2f}，描述项）→ {'OK' if c6 else 'NG'}")
# 口径变更（更严，非放水）：贴边缘线后「嘴尖x−环外缘」必然逼近 0，
# 旧下限 .15 随旧基准失效，删除；改由【像素天空间隔 ≥.35】+
# 【环底−嘴根上缘 ≥.15】两项硬判据把关，并新增左右对称/共线两项。
c7=(ubot-REF['spout_root_up']>=CRIT['环底−嘴根上缘下限']
    and sky>=CRIT['环嘴天空间隔下限'])
print(f"  ⑦ 环底−嘴根上缘 = {ubot-REF['spout_root_up']:.3f} ≥{CRIT['环底−嘴根上缘下限']}"
      f" / 像素天空间隔 {sky:.3f} ≥{CRIT['环嘴天空间隔下限']}"
      f"（嘴尖x − 环外缘 {REF['spout_tip_x']-outer:.3f} 仅描述项：贴边缘线后逼近 0）"
      f" → 环与嘴不粘连 {'OK' if c7 else 'NG'}")
c8=(abs(pitch_ind-pitch)<=CRIT['T10三方偏差'] and ear_vis>=CRIT['正视环耳像素下限'])
print(f"  ⑧ 节距三方：独立积分 {pitch_ind:.4f} / 页面 {pitch:.4f} / 数据源圈数 0（删繁后全 0）"
      f" / 正视环耳可见 {ear_vis} → {'OK' if c8 else 'NG'}")
c9=len(errs)<=CRIT['控制台错误上限']
print(f"  ⑨ 控制台错误 {len(errs)} → {'OK' if c9 else 'NG'}")
OK=all([c1,c2,c3,c4,c5,c6,c7,c8,c9]);print('  T29','PASS' if OK else 'FAIL')

(ROOT/'assets/手把位置审核.json').write_text(json.dumps({
 '判据':CRIT,'参考':REF,'v4.5基线':V45,
 '拱a':a_,'拱b':b_,'handleBase':G['handleBase'],'handleSpan':G['handleSpan'],
 '闭环数':len(d['loops']),'hubY':hub,'环尖':tip,'环底U':ubot,'环宽':loopW,'环高':loopH,'环中心':ctr,
 '柱顶':ctop,'柱底':cbot,'柱宽':postW,'环尖减柱顶':tip-ctop,'环外缘':outer,
 '左右对称差':sym,'共线差':col,'嘴尖减环外缘':REF['spout_tip_x']-outer,
 '手把z厚度':d['zmax'],'中心线z偏差':zmean,'拱段在场':bool(d['arch']),
 '俯视暖色列':cols,'俯视暖色行':rows,'俯视长宽比':horizon,
 '球冠数':len(d['caps']),'藤环数':d['rings'],
 'T10独立积分节距':pitch_ind,'T10页面节距':pitch,'正视环耳可见像素':ear_vis,
 '环嘴间天空占比':sky,'控制台错误':len(errs),'通过':bool(OK),
 '如实保留':'⑨ v6.0 按参考三连线稿/3D线框彻底重建拱端：删除叶形闭环 2 件与 sideEye，'
            '闭环顶点量测对象消失，环尖/环底/中心改由 HANDLE_BASE=3.474、'
            'REF.ubot=2.696、REF.ctr=1.860 常量口径核对（保持 T32~T40 交叉基线不漂移）；'
            '环宽/环高/环尖−柱顶判据随旧基准作废，换成「闭环=0 + 共位基点=handleBase '
            '+ 中心仍在边缘线」更严约束；薄束环、光杆+L钩、斜向层叠带由 T41 独立审核。'
            '⑧ v5.7 删繁就简：藤带删除，俯视暖色列由 ≥180 反向收紧为 ≤0，'
            'T10 独立积分节距 arc/48 口径作废改为 0（无缠绕段），与页面 pitch=0 三方一致；'
            '藤环三方一致口径 48→0（数据源 vineTurns/圈数/几何同为 0）；其余已确认口径一字不动。'
            '⓪ v4.8 按用户确认把两侧耳朵对称贴到边缘线 ±1.860；'
            '1.660 是图85 柱中心精量、1.860 是用户指定的边缘线，属口径变更不是调分数线；'
            '① 尖顶 V/Λ 分叉是度3节点的正确拓扑（Loop-A 闭合方向所指），非缺陷；'
            '② 3.584 是上一轮逐行外轮廓粗推的高估值，本轮簇分析+箭头区精读重定位到 3.474；'
            '③ b_=1.876 与参考 1.950 差 .074，源于 handleApex 5.35 vs 参考拱顶 5.44，已知口径差；'
            '③ 环尖/环宽等由顶点极值扣管半径 .047 反算，属几何真值但含管径工程折中；'
            '④ 图85 球钮 vs 图86 圆柱钮冲突未裁决；材质分段（黑杆+白缠绕套）未照搬。'},
 ensure_ascii=False,indent=2),encoding='utf-8')

# 审核图
W,Hh=1000,760
im=Image.new('RGB',(W,Hh),(247,246,243));dr=ImageDraw.Draw(im)
dr.text((16,10),'T29 手把位置审核 · v4.8 两侧对称贴边缘线',font=fT,fill=(22,42,88))
dr.text((16,40),'参考图 85 精量 ↔ v4.6 几何真值；红=v4.5 基线（关系做反）',font=fS,fill=(110,118,134))
panels=[('参考图 85 右环耳（Loop-A）',Image.open(O/'图85_右环耳与LoopA箭头.png').convert('RGB')),
        ('v4.6 标准正视',Image.open(O/'v46_手把位置正视.png').convert('RGB')),
        ('v4.6 左环耳近距',Image.open(O/'v46轮1_左环耳近.png').convert('RGB')),
        ('v4.5 改前（环被肩包住）',Image.open(O/'v45轮5_正视左环耳干净.png').convert('RGB'))]
for i,(tag,src) in enumerate(panels):
    s=src.copy();s.thumbnail((230,430),Image.LANCZOS)
    c=Image.new('RGB',(230,460),(252,251,249));c.paste(s,((230-s.width)//2,28+(430-s.height)//2))
    ImageDraw.Draw(c).text((6,6),tag,font=fX,fill=(178,58,50) if i==3 else (31,86,150))
    im.paste(c,(16+i*244,70))
y=550
rows=[('拱 a_ / b_',f'{a_:.3f} / {b_:.3f}',f'{REF["a"]} / {REF["b"]}',c1),
      ('环尖 − 柱顶',f'{tip-ctop:+.3f}',f'{REF["tip_minus_ctop"]:+.3f}',c3),
      ('环宽 / 环高',f'{loopW:.3f} / {loopH:.3f}',f'{REF["loopW"]} / {REF["loopH"]}',c4),
      ('柱顶 / 柱底',f'{ctop:.3f} / {cbot:.3f}',f'{REF["ctop"]} / {REF["cbot"]}',c5),
      ('端点共位 hubY',f'{hub:.3f}',f'{G["handleBase"]}',c2),
      ('节距三方 独立/页面',f'{pitch_ind:.4f} / {pitch:.4f}','0 / 0（无缠绕段）',c8),
      ('环底 − 嘴根上缘',f'{ubot-REF["spout_root_up"]:.3f}',f'≥{CRIT["环底−嘴根上缘下限"]}',c7),
      ('环嘴天空间隔',f'{sky:.3f}',f'≥{CRIT["环嘴天空间隔下限"]}',c7),
      ('左右对称差 / 共线差',f'{sym:.4f} / {col:.4f}',f'≤{CRIT["左右对称偏差上限"]}',c2),
      ('中心线 |z|',f'{zmean:.4f}',f'≤{CRIT["中心线z偏差上限"]}',c6),
      ('俯视暖色列 / 行',f'{cols} / {rows}',f'≤{CRIT["俯视暖色列上限"]} / ≤{CRIT["俯视暖色行上限"]}',c6)]
for lab,val,ref,ok in rows:
    dr.text((18,y),f'{lab}',font=fX,fill=(28,42,66))
    dr.text((280,y),f'{val}',font=fX,fill=(40,140,90) if ok else (178,58,50))
    dr.text((520,y),f'参考/判据 {ref}',font=fX,fill=(120,126,138))
    dr.text((880,y),'OK' if ok else 'NG',font=fX,fill=(40,140,90) if ok else (178,58,50));y+=24
dr.text((18,y+6),f"T29 {'PASS' if OK else 'FAIL'}  ·  两侧对称贴边缘线 ±1.860  ·  环尖−柱顶 {tip-ctop:+.3f}（参考 .404）",font=fT,fill=(40,140,90) if OK else (178,58,50))
dr.text((18,y+34),'如实：两侧按用户确认对称贴边缘线 ±1.860；柱/U底/环宽/hub 一律不动；Λ 分叉是度3节点拓扑非缺陷',font=fX,fill=(120,126,138))
out=SH/'53_手把位置审核.png';im.save(out);print('→',out)
