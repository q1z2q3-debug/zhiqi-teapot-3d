# -*- coding: utf-8 -*-
"""铸铁壶自主复刻 · 闭环 v2（标定/优化同源 + 单调保留）

冻结协议 9 条判据不变；标定目标与优化目标都取「单格三项归一化缺口和」，
避免纯 XOR 把缩放推到极端、与 width/haus 打架。全局最优单调保留，不追认更差解。
"""
import json, os, sys, time, copy
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rep_engine as E
A = E.A; TH = E.SPEC["metrics"]
def jdump(o,n): json.dump(o,open(os.path.join(A,n),"w"),ensure_ascii=False,indent=1)

def cell_loss(key, M):
    """单格三项归一化缺口和（只作搜索方向，达标仍按 9 条独立 PASS）"""
    R=E.MASKS[key];x0,x1,y0,y1=E.CELLS[key]
    xor=float((M^R).sum()/max(1,(M|R).sum()))
    wr=R.sum(1);wm=M.sum(1);sel=(wr>8)&(wm>8)
    wp=float(np.percentile(np.abs(wm[sel]-wr[sel])/np.maximum(wr[sel],1),95)) if sel.sum()>10 else 9.99
    def bp(m):
        p=[]
        for i in range(m.shape[0]):
            xx=np.where(m[i])[0]
            if len(xx)>8:p+=[[x0+xx.min(),y0+i],[x0+xx.max(),y0+i]]
        return np.array(p,float)
    A_,B_=bp(R),bp(M)
    hp=float(np.percentile(np.concatenate([cKDTree(B_).query(A_)[0],cKDTree(A_).query(B_)[0]]),95))
    return (max(0.,xor/TH["xor"]["threshold"]-1)**2
            +max(0.,wp/TH["width"]["threshold"]-1)**2
            +max(0.,hp/TH["hausdorff"]["threshold"]-1)**2)

def calibrate(G,view):
    out=copy.deepcopy(view)
    for key in E.CELLS:
        b=view[key];best=(1e9,None)
        sf=[.84,.92,1.0,1.08,1.16];cf=[-30.,0.,30.];vf=[-48.,-24.,0.,24.,48.]
        for sx in sf:
          for sy in sf:
            for cx in cf:
              for dv in vf:
                v=copy.deepcopy(view)
                v[key]["sx"]=b["sx"]*sx;v[key]["sy"]=b["sy"]*sy;v[key]["cx"]=b["cx"]+cx
                f="cy" if key=="R" else "y0";v[key][f]=b[f]+dv
                L=cell_loss(key,E.silhouette(G,key,v))
                if L<best[0]:best=(L,v[key])
        b2=best[1]
        for sx in [.97,1.,1.03]:
          for sy in [.97,1.,1.03]:
            for cx in [-10.,0.,10.]:
              for dv in [-14.,0.,14.]:
                v=copy.deepcopy(view)
                v[key]["sx"]=b2["sx"]*sx;v[key]["sy"]=b2["sy"]*sy;v[key]["cx"]=b2["cx"]+cx
                f="cy" if key=="R" else "y0";v[key][f]=b2[f]+dv
                L=cell_loss(key,E.silhouette(G,key,v))
                if L<best[0]:best=(L,v[key])
        out[key]=best[1]
        print("  CAL",key,"sx %.1f sy %.1f cx %.1f %s %.1f · loss %.2f"%(
            best[1]["sx"],best[1]["sy"],best[1]["cx"],
            "cy" if key=="R" else "y0",best[1]["cy"] if key=="R" else best[1]["y0"],best[0]))
    return out

def evaluate(P,view):
    G=E.build(P);mt=E.metrics(G,view)
    return E.shortfall(mt),E.passed(mt),mt

def main():
    t0=time.time();P=dict(E.P0);view=copy.deepcopy(E.BASE_VIEW);LOG=[]
    sf,n,mt=evaluate(P,view);BEST=(sf,P,view,mt)
    print("基线 shortfall %.2f pass %d/9"%(sf,n))
    LOG.append(dict(round=-1,phase="baseline",shortfall=round(sf,3),pass_n=n,metrics=mt,params=P,view=view))
    STAG=0
    for rd in range(1,7):
        print("=== ROUND",rd,"===")
        v2=calibrate(E.build(P),view)
        s2,n2,m2=evaluate(P,v2)
        if s2<BEST[0]-1e-6:
            view=v2;sf,n,mt=s2,n2,m2;BEST=(sf,dict(P),copy.deepcopy(view),mt);STAG=0
            print(" 标定接受 shortfall %.2f pass %d/9"%(sf,n))
        else:
            print(" 标定回退（%.2f ≥ 最优 %.2f）"%(s2,BEST[0]));STAG+=1
        LOG.append(dict(round=rd,phase="calibrate",shortfall=round(sf,3),pass_n=n,metrics=mt,params=dict(P),view=view))
        for name in E.SEARCH:
            lo,hi=E.SPACE[name];cur=P[name];best=(sf,cur,mt)
            for frac in [0.,.2,.4,.6,.8,1.]:
                for sign in ([-1,1] if frac else [0]):
                    q=dict(P);q[name]=max(lo,min(hi,cur+sign*frac*(hi-lo)*.45))
                    v,p,m=evaluate(q,view)
                    if v<best[0]-1e-6:best=(v,q[name],m)
            if best[1]!=cur:
                P[name]=best[1];sf,n,mt=best[0],E.passed(best[2]),best[2]
                if sf<BEST[0]-1e-6:BEST=(sf,dict(P),copy.deepcopy(view),mt);STAG=0
                else:STAG+=1
                print("  %-10s %.5f → %.5f · %.2f pass %d/9"%(name,cur,best[1],sf,n))
            LOG.append(dict(round=rd,phase="opt",param=name,shortfall=round(sf,3),pass_n=n,params=dict(P)))
        print(" 轮末最优 %.2f pass %d/9"%(BEST[0],E.passed(BEST[3])))
        if E.passed(BEST[3])>=9 or STAG>=12: break
    sf,P,view,mt=BEST;n=E.passed(mt)
    print("\nFINAL pass %d/9 · shortfall %.3f · %.1fs"%(n,sf,time.time()-t0))
    for k,v in mt.items():print(" ",k,v["xor"],v["width"],v["haus"],v["checks"])
    jdump(LOG,"rep_log.json")
    jdump(dict(params=P,view=view,pass_n=n,check_n=9),"rep_params.json")
    jdump(dict(metrics=mt,pass_n=n,check_n=9,verdict="PASS" if n==9 else "PARTIAL"),"rep_final_metrics.json")

if __name__=="__main__":main()
