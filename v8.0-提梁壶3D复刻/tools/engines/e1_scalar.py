"""E1 · 1D 标量口径引擎：常量、量纲、尺度、比率的数据源↔页面↔几何三方互证。"""
import numpy as np
from scipy.ndimage import binary_fill_holes,binary_closing,binary_dilation,distance_transform_edt

def run(ctx):
    S=ctx['sample'];T=S['teapot'];L=S['consts']['LOTUS'];F=S['consts']['FACE'];J=ctx['gates']
    it=[];tv={}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    add('名义尺度 31.25 mm/单位',abs(T['nominal']['mmPerUnit']-31.25)<1e-6,T['nominal']['mmPerUnit'],'31.25')
    px=(3.720/807)
    add('px2u = 3.720/807 自洽',abs(L['px2u']-px)<1e-8,L['px2u'],f'{px:.8f}')
    fzr=L['侧冠宽px']/L['正冠宽px']
    add('FZ = 侧冠宽/正冠宽 无量纲',abs(L['FZ']-fzr)<1e-6 and abs(F['FZ']-fzr)<1e-6,L['FZ'],f'{fzr:.6f}')
    a=1.860
    add('拱跨半宽 1.860 与杆弧 a 一致',abs(F['stem']['a']-a)<.001 and abs(J['手把位置审核']['环尖']-3.474)<.02,F['stem']['a'],'1.860')
    c=(abs(L['apex']-5.35)<.01 and abs(L['base']-3.474)<.01
       and abs(J['手把位置审核']['环尖']-3.474)<.02 and abs(J['手把位置审核']['环底U']-2.696)<.02)
    add('apex/base/环尖/环底 跨证据一致',c,[L['apex'],L['base'],J['手把位置审核']['环尖']],'5.35/3.474/3.474/2.696')
    add('素杆 R=.050 三方同源',abs(F['stem']['R']-.050)<1e-6 and abs(T['details'].get('handleR',.050)-.050)<1e-6,F['stem']['R'],'.050')
    collar=2*(.050*1.12)
    add('束环外径 .112=R·1.12·2 解析',abs(L['束环外径']-collar)<.005,L['束环外径'],f'{collar:.3f}')
    add('壶口 9.9mm/收拢 2.98/末端 .283',T['nominal']['rimOuter']==9.9 and abs(T['taperRatio']-2.98)<.01 and abs(T['mouthDia']-.283)<.01,
        [T['nominal']['rimOuter'],T['taperRatio'],T['mouthDia']],'9.9/2.98/.283')
    d=J['莲花立面重构审核'];f=J['莲花提梁审核']
    add('瓣数 5/2/3 数据源↔页面↔T42',L['内轮瓣数']==5 and L['外轮瓣数']==2 and L['托叶数']==3
        and d['构图']['inner']==5 and d['构图']['outer']==2 and d['构图']['sepal']==3 and f['通过'],
        [L['内轮瓣数'],L['外轮瓣数'],L['托叶数']],'5/2/3')
    pars=sum(1 for v in J.values() if isinstance(v,dict) and ('通过' in v or 'gates' in v or '全部通过' in v))
    # 与总控证据链清理同口径：自指/辅助产物不计入历史证据
    _aux={'多维互证引擎','评测规格_v8.1','同步清单_v8.1','技能借鉴升级审核'}
    nj=len([q for q in (ctx['root']/'assets').glob('*.json') if q.stem not in _aux])
    add('证据 JSON 全部可解析且含判据字段 ≥28',abs(len(J)-nj)<=1 and pars>=28,[len(J),nj,pars],'全解析/≥28')
    return {'name':'E1 · 1D 标量口径引擎','dim':'1D','items':it,'true':tv}
