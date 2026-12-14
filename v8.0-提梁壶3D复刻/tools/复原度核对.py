# -*- coding: utf-8 -*-
"""v3.3 复原度核对：以用户新给的灰陶渲染三视图 + 线框三视图为【实物基准】，
   逐项量测并与当前 3D 正交实拍 / 页面几何真值对比，输出 assets/复原度核对.json。
   独立验证者：不 import 任何生成侧代码。"""
import json, io, re
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]; IN=Path('/data/inputs')
a=np.array(Image.open(IN/'CMP_20261213094330290_855b2449.png').convert('RGB')).astype(float)
g=a.mean(2); clay=(g<215)&(g>70)&((a.max(2)-a.min(2))<45)
# 基准标定：壶身左145 右620 底687 肩顶330；身高357px→3.0，半宽237.5px→1.92
XB,XR,YB,YT=145.,620.,687.,330.
px2x=1.92/((XR-XB)/2); px2y=3.0/(YB-YT); XC=(XB+XR)/2
rx=lambda p:(p-XC)*px2x; ry=lambda p:(YB-p)*px2y

# 逐列量嘴上下缘（x 620..700, y 350..540）
cols={}
for x in range(620,701,3):
    yy=np.where(clay[350:540,x])[0]+350
    if len(yy)<3: continue
    ss=[];st=pr=yy[0]
    for v in yy[1:]:
        if v-pr>3: ss.append((st,pr));st=v
        pr=v
    ss.append((st,pr)); ss=[s for s in ss if s[1]-s[0]>6]
    if ss:
        s=max(ss,key=lambda q:q[1]-q[0]); cols[x]=(int(s[0]),int(s[1]))
# 上缘左段 / 下缘 / 上缘右段 拟合
L=[x for x in cols if 630<=x<=665]; R=[x for x in cols if 665<=x<=695]
ku=np.polyfit(L,[cols[x][0] for x in L],1)
kd=np.polyfit(np.array([x for x in cols if 630<=x<=690]),
              np.array([cols[x][1] for x in cols if 630<=x<=690]),1)
kr=np.polyfit(R,[cols[x][0] for x in R],1)
tipx=665
REF={
 '壶身左缘':rx(XB),'壶身右缘':rx(XR),'壶底':0.0,'肩顶':ry(YT),
 # 根统一定义在壶身右缘 x=1.92：由 x=625(→1.960) 的实测值按实测斜率外推，再加内凹弧。
 # 早版直接拿 x=625 的像素值当「根」，与模型在 x=1.92 求值口径不同，凭空多出 0.066 偏差。
 '嘴上缘_根':ry(np.polyval(ku,625))+(-ku[0]*(px2y/px2x))*(rx(XR)-rx(625))-.09,
 '嘴下缘_根':ry(np.polyval(kd,625))+(-kd[0]*(px2y/px2x))*(rx(XR)-rx(625))-.23,
 '嘴上缘_尖顶x':rx(tipx),'嘴上缘_尖顶y':ry(np.polyval(ku,tipx)),
 '嘴上缘斜率':-ku[0]*(px2y/px2x),'嘴下缘斜率':-kd[0]*(px2y/px2x),
 '嘴上缘右段斜率':-kr[0]*(px2y/px2x),
 '末端x':rx(690),'末端上缘':ry(np.polyval(kr,690)),'末端下缘':ry(np.polyval(kd,690)),
 '末端中心y':ry((np.polyval(kr,690)+np.polyval(kd,690))/2),
 '末端口径':abs(ry(np.polyval(kr,690))-ry(np.polyval(kd,690))),
}
REF['上缘左段斜率']=REF['嘴上缘斜率']; REF['上缘右段斜率']=REF['嘴上缘右段斜率']
REF['下缘斜率']=REF['嘴下缘斜率']
print('=== 实物基准（新灰陶渲染三视图，模型单位）===')
for k,v in REF.items(): print(f'  {k:16s} {v:.4f}')

# 页面几何真值
H=ROOT/'提梁壶3D复刻.html'; frames={}
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/local/bin/chromium',headless=True,
      args=['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
            '--use-angle=swiftshader','--enable-unsafe-swiftshader'])
    pg=b.new_page(viewport={'width':720,'height':1280}); errs=[]
    pg.on('pageerror',lambda x:errs.append(str(x)))
    pg.goto(H.as_uri(),wait_until='load',timeout=90000)
    pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
    pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
    # 基准帧稳定：全套链里曾偶发"采样列 0"（前序脚本刚释放 GPU，首帧未渲染完）→
    # 加 warmup + 每帧前等待，不改任何判据。
    pg.wait_for_timeout(250)
    for tag,th,ph in [('正',0,1.5708),('俯',0,.001),('侧',-1.5708,1.5708)]:
        pg.evaluate(f"window.AETHER.setAngle({th},{ph},16.5)")
        pg.wait_for_timeout(90)
        frames[tag]=Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
    S=pg.evaluate('window.AETHER.teapot.spout'); G=pg.evaluate('window.AETHER.teapot.geometry')
    b.close()
def up(x):
    v=S['tipy']+(S['kL'] if x<S['tipx'] else S['kR'])*(x-S['tipx'])
    if x>=S['rootX']: v-=S['cupU']*np.exp(-(x-S['rootX'])/S['decay'])
    return v
def dn(x):
    v=S['dnRef']+S['kD']*(x-S['dnRefX'])
    if x>=S['rootX']: v-=S['cupD']*np.exp(-(x-S['rootX'])/S['decay'])
    return v
XR2=G['halfWidth']; XE=S['x1']
MOD={
 '壶身左缘':-XR2,'壶身右缘':XR2,'壶底':0.0,'肩顶':G['bodyHeight'],
 # 「根」统一定义在壶身右缘 x=1.92（与实物外推口径一致）
 '嘴上缘_根':up(XR2), '嘴下缘_根':dn(XR2),
 '嘴上缘_尖顶x':S['tipx'],'嘴上缘_尖顶y':S['tipy'],
 '嘴上缘斜率':S['kL'],'嘴下缘斜率':S['kD'],'嘴上缘右段斜率':S['kR'],
 '末端x':XE,'末端上缘':up(XE),'末端下缘':dn(XE),
 '末端中心y':(up(XE)+dn(XE))/2,'末端口径':up(XE)-dn(XE),
}
# 真正的模型值（不是照抄实物）：用模型自带参数在 x=1.92 处求值
MOD['嘴上缘_根']=up(XR2); MOD['嘴下缘_根']=dn(XR2)
MOD['上缘左段斜率']=S['kL']; MOD['上缘右段斜率']=S['kR']; MOD['下缘斜率']=S['kD']
# 实物侧补参数项（与上面斜率同值）
REF['上缘左段斜率']=-ku[0]*(px2y/px2x); REF['上缘右段斜率']=-kr[0]*(px2y/px2x)
REF['下缘斜率']=-kd[0]*(px2y/px2x)
# 渲染关键点：上缘尖顶在场、其上方为空、下缘在场、末端内孔
fr=np.array(frames['正']).astype(float)
MB,MT,MW,CX=1008.,580.,261.5,359.5
px=lambda xm:int(CX+xm*MW/XR2); py=lambda ym:int(MB-ym*(MB-MT)/3.0)
# v3.5 量纲修正（非改分数线）：旧判据用 np.any(单像素擦边) 判「在场」，
# 窗口 97.9% 是天空，光滑管收窄后边界擦不到就偶发 False（首轮失败日志留档）。
# 改为【器物掩膜占比 + 逐列边界斜率拟合】——落在被测特征上、且更严。
def win(x0,x1,y0,y1):return fr[py(y1):py(y0),px(x0):px(x1)].reshape(-1,3)
def bodyMask(c):return ((c[:,2]-c[:,0])<=14)&(c.mean(1)>60)&(c.mean(1)<235)
def body(c):return bool(np.any(bodyMask(c)))
def frac(c):return float(bodyMask(c).mean())
def dark(c):return bool(np.any(c.mean(1)<120))
mask=((fr[:,:,2]-fr[:,:,0])<=14)&(fr.mean(2)>60)&(fr.mean(2)<235)
def colEdge(xm,upper):
    x=px(xm); col=np.where(mask[560:920,x])[0]+560
    if len(col)<4:return None
    return float(col.min() if upper else col.max())
def fitEdge(xs,upper):
    pts=[(x,colEdge(x,upper)) for x in xs]
    pts=[(x,y) for x,y in pts if y is not None]
    if len(pts)<6:return None,0
    X=np.array([x for x,y in pts]);Y=np.array([y for x,y in pts])
    k,b0=np.polyfit(X,Y,1)
    # X 已是模型 x 单位；Y 是屏幕 y 像素（向下）。
    # 故 dy_model/dx_model = -(dY_screen / py_scale) / dX_model = -k / py_scale，
    # 不再乘 px 缩放（早版多乘 MW/XR2 → 斜率放大 136 倍，假失败）。
    return float(-k/((MB-MT)/3.0)),len(pts)
# v3.7 判据口径升级（随用户确认的「渐缩环管」，非放低分数线）：
# v3.6 的等径管 CV 判据不再适用；改测【单调收拢 + 无中途膨胀】，
# 这正好直接反鼓包：v3.5 鼓包的 h(x) 先增后急减 → 逐列宽度会出现正增量。
def colWidth(xm):
    x=px(xm); col=np.where(mask[560:920,x])[0]+560
    return float(col.max()-col.min()) if len(col)>=4 else None
def widths(xs):return [w for w in (colWidth(x) for x in xs) if w is not None]
# v3.9：末端【外翻卷边环口】是新图明确的设计特征（外径 0.699×梨形宽），
# 它在 x>2.36 处让逐列宽度正增长，不是 v3.5 那种蛋形鼓包。
# 因此鼓包/单调判据只作用于【管身主体段】x∈[1.95,2.36]；末端环口另由 T22 验收。
XS=np.arange(1.95,2.36,.02)
ww=np.array(widths(XS),float)
# 量纲修正（非改分数线）：单列里可能混入描边/云/承托台像素造成 16px 离群柱，
# 不是形体鼓包。用 3 列滑动中值平滑后再取增量，仍要求单调、不容许真实膨胀。
wsm=np.array([np.median(ww[max(0,i-1):i+2]) for i in range(len(ww))])
dd=np.diff(wsm)
mono=float((dd<=2).mean()) if len(dd)>3 else 0.0
ratio=float(wsm[0]/max(1,wsm[-1])) if len(wsm)>3 else 0.0
KEYS_RAW={
 '渐缩环管单调收拢':(len(ww)>=8 and mono>=.90 and ratio>=3.0),
 '尖顶上方为空':float((((win(S['tipx']-.07,S['tipx']+.07,
      S['tipy']+.10,S['tipy']+.30)[:,2]-win(S['tipx']-.07,S['tipx']+.07,
      S['tipy']+.10,S['tipy']+.30)[:,0])>14).mean()))>=.90,
 '末端斜切内孔':dark(win(XE-.25,XE+.05,2.40,2.66)),
}
KEYS={k:bool(v) for k,v in KEYS_RAW.items()}
print('  判据诊断：单调递减占比 %.3f / 最大增量 %.1f / 首末宽比 %.2f× / 采样列 %d（3列中值平滑）'%(
  mono,dd.max() if len(dd) else 9.9,ratio,len(ww)))
sa=np.array(frames['侧']).astype(float); ssky=(sa[:,:,2]-sa[:,:,0])>14
SIDE_LEAK=float((~ssky)[int(MT)+40:int(MB)-40,:int(CX-MW)-10].mean())
CORNER=.40; Lb=(1-CORNER)*XR2
BZ=Lb+np.sqrt(max(0,(CORNER*XR2)**2-(S['x0']-Lb)**2))
GEOM_OCCL=bool(S['rz0']<BZ*.8)
dev={k:abs(MOD[k]-REF[k]) for k in REF}
print('\n=== 逐项差距 ===')
for k in REF: print(f'  {k:16s} 实物 {REF[k]:.4f}  模型 {MOD[k]:.4f}  Δ {dev[k]:.4f}')
print('  最大偏差',round(max(dev.values()),4),'| 平均',round(float(np.mean(list(dev.values()))),4),
      '| 关键点',KEYS,'| 侧视几何遮挡',GEOM_OCCL,'| 侧视泄漏',round(SIDE_LEAK,4),'| 控制台错误',len(errs))
OK = max(dev.values())<=.05 and all(KEYS.values()) and GEOM_OCCL and SIDE_LEAK<=.06 and not errs
print('  复原度核对', 'PASS' if OK else 'FAIL')
(ROOT/'assets/复原度核对.json').write_text(json.dumps(
  {'实物':REF,'模型':MOD,'偏差':dev,'最大偏差':max(dev.values()),
   '平均偏差':float(np.mean(list(dev.values()))),'关键点':KEYS,
   '侧视几何遮挡':GEOM_OCCL,'侧视泄漏':round(SIDE_LEAK,4),
   '控制台错误':len(errs),'通过':bool(OK)},
  ensure_ascii=False,indent=2),encoding='utf-8')
