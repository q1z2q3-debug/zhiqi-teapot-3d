"""E6 · 融合仲裁与升维创造引擎：低→高升维假设、高→低可检验预测、推理共生、10000 分制。"""
import numpy as np

def run(ctx,E,score):
    t5=E['E5']['true'];t3=E['E3']['true'];t2=E['E2']['true'];t1=E['E1']['true'];t4=E['E4']['true']
    # 推理共生：升维（2D 投影 → 3D 视觉外壳）与降维（3D → 2D 预测）双向闭环
    up=t5['认知覆盖'];down=t5['预测IoU均值']
    sym=float(np.sqrt(max(up,0)*max(down,0)))
    it=[];tv={'共生指数':sym,'升维覆盖':up,'降维预测':down}
    def add(k,ok,val,crit):it.append((k,bool(ok),val,crit));tv[k]=val
    add('E1–E5 五台引擎全部达标',all(all(v for _,v,_,_ in e['items']) for e in E.values()),
        [sum(1 for _,v,_,_ in e['items'] if v) for e in E.values()],'10/10 ×6')
    add('低→高升维假设被 3D 几何交叉确认',up>=.80 and t3['饱满度']>=.06 and t5['hull体素']>1000,
        [round(up,3),round(t3['饱满度'],3),t5['hull体素']],'≥.80/.06/>1000')
    add('高→低预测被 2D 像素交叉确认',down>=.55 and t2['IoU']>=.72,
        [round(down,3),round(t2['IoU'],3)],'≥.55/.72')
    add('推理共生指数 ≥.68',sym>=.68,round(sym,4),'≥.68')
    add('E1–E5 满分 8600 已达成（9999 档前提）',score>=8600,score,'≥8600')
    passed=sum(1 for e in E.values() for _,v,_,_ in e['items'] if v)
    need=sum(len(e['items']) for e in E.values())
    add('E1–E5 共 50 项硬量测全绿',passed==need,[passed,need],'50/50')
    add('E1–E5 证据条目（判据+真值）≥130',
        sum(len(e['true'])+len(e['items']) for e in E.values())>=130,
        sum(len(e['true'])+len(e['items']) for e in E.values()),'≥130')
    add('1D/2D/3D/4D 四维证据齐备',all(k in E for k in ('E1','E2','E3','E4')) and
        t1['px2u = 3.720/807 自洽']>0 and t4['4D形状'][2]>=60,list(t4['4D形状']),'四维')
    hist=ctx['gates']['整体审核'].get('未通过gate',[])
    add('未通过 gate 如实登记',len(hist)>=1,len(hist),'≥1')
    add('0 报错 / 产物落盘',len(ctx['errs'])==0 and ctx['obj_written'],[len(ctx['errs']),ctx['obj_written']],'0/True')
    return {'name':'E6 · 融合仲裁与升维创造引擎','dim':'⊕','items':it,'true':tv}
