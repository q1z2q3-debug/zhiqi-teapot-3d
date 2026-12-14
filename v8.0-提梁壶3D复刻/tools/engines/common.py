"""多维互证引擎 · 公共采集层。

复用：项目页面 window.AETHER（scene/camera/setAngle/setFocus/setHandle）、
      playwright + numpy + PIL；已有 43 个 gate 的 assets/*.json 证据。
不修改页面几何，只读取真值 + 渲染剪影。
"""
import io, json
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SHOT = ROOT/'shots'
ASSET = ROOT/'assets'
CHROME = '/usr/local/bin/chromium'
ARGS = ['--no-sandbox','--disable-dev-shm-usage','--enable-webgl','--use-gl=angle',
        '--use-angle=swiftshader','--enable-unsafe-swiftshader']

def mask(a):
    """项目既有口径：天空蓝 (B−R)>14，器物 = 非天空。"""
    return ~((a[:,:,2]-a[:,:,0])>14)

def sky_fraction(a,box):
    x0,y0,x1,y1=box;return float((~mask(a))[y0:y1,x0:x1].mean())

SAMPLE_JS = r"""() => {
  const A=window.AETHER, out={meshes:[], pts:[], norms:[], vol:0, tris:0, verts:0,
    bbox:[1e9,1e9,1e9,-1e9,-1e9,-1e9], nan:0, indexed:0, outlines:0,
    handleN:A.handleParts.length, earN:A.earParts.length, parts:A.teapot.parts, tris_full:[],
    teapot:A.teapot, state:{wire:A.state.wire,mood:A.state.mood,handle:A.getHandle()},
    consts:{LOTUS:window.__LOTUS__||null, FACE:window.__LOTUS_FACE__||null,
            RESTORATION:window.__RESTORATION__||null,
            ridgeN:(window.__LOTUS_RIDGE__||[]).length}};
  const v=new (A.camera.position.constructor)();
  const TP=new Set(A.teapotParts||[]);
  out.teapotParts=TP.size;
  A.scene.updateMatrixWorld(true);
  A.scene.traverse(function(o){
    if(!o.isMesh) return;
    if(TP.size && !TP.has(o)) return;   /* 排除天空球/云海/底座/碎石/描边子壳 */
    const g=o.geometry, P=g.attributes.position, N=g.attributes.normal, I=g.index;
    if(!P) return;
    o.updateWorldMatrix(true,false);
    const u=o.userData||{};
    let vv=0;
    if(I){ out.indexed++;
      for(let k=0;k<I.count;k+=3){
        const a=I.getX(k),b=I.getX(k+1),c=I.getX(k+2);
        const ax=P.getX(a),ay=P.getY(a),az=P.getZ(a),
              bx=P.getX(b),by=P.getY(b),bz=P.getZ(b),
              cx=P.getX(c),cy=P.getY(c),cz=P.getZ(c);
        vv+=(ax*(by*cz-bz*cy)+ay*(bz*cx-bx*cz)+az*(bx*cy-by*cx))/6;
      }
      out.tris+=I.count/3;
    }
    out.vol+=Math.abs(vv); out.verts+=P.count;
    const step=Math.max(1,Math.floor(P.count/700));
    for(let q=0;q<P.count;q+=step){
      v.set(P.getX(q),P.getY(q),P.getZ(q)).applyMatrix4(o.matrixWorld);
      out.pts.push([v.x,v.y,v.z]);
      if(isNaN(v.x)||isNaN(v.y)||isNaN(v.z))out.nan++;
      out.bbox[0]=Math.min(out.bbox[0],v.x);out.bbox[1]=Math.min(out.bbox[1],v.y);
      out.bbox[2]=Math.min(out.bbox[2],v.z);out.bbox[3]=Math.max(out.bbox[3],v.x);
      out.bbox[4]=Math.max(out.bbox[4],v.y);out.bbox[5]=Math.max(out.bbox[5],v.z);
    }
    if(N){const s2=Math.max(1,Math.floor(N.count/700));
      for(let q=0;q<N.count;q+=s2)out.norms.push([N.getX(q),N.getY(q),N.getZ(q)]);}
    out.outlines+=o.children.filter(function(c){return c.isMesh;}).length;
    out.meshes.push({role:u.lotusRole||u.isArch&&'arch'||u.isSpout&&'spout'||u.isEarPost&&'ear'||'part',
      V:P.count,F:I?I.count/3:0,lotus:!!u.isLotus,
      outlines:o.children.filter(function(c){return c.isMesh;}).length,
      inHide:A.handleParts.indexOf(o)>=0});
    /* v8.1 借仓库 fusion_engine 的 SAT 11 轴精确自交：导出【完整】世界坐标顶点与三角形索引。
       只读构造侧真值，不参与渲染。 */
    if(I){
      var mid=out.meshes.length-1, wv=[];
      for(var z=0;z<P.count;z++){
        v.set(P.getX(z),P.getY(z),P.getZ(z)).applyMatrix4(o.matrixWorld);
        wv.push([v.x,v.y,v.z]);}
      var ti=[];for(var z=0;z<I.count;z++)ti.push(I.getX(z));
      out.tris_full.push({m:mid,v:wv,t:ti});
    }
  });
  return out;
}"""

def matrices(pg):
    return pg.evaluate("""()=>{const c=window.AETHER.camera;
      return {P:Array.from(c.projectionMatrix.elements),V:Array.from(c.matrixWorldInverse.elements),
              pos:[c.position.x,c.position.y,c.position.z],fov:c.fov,aspect:c.aspect,
              near:c.near,far:c.far};}""")

def collect(html=None, n_ring=36, n_band=3, vw=360, vh=360, extra=True, perturb=True):
    """v8.1：借仓库 upgrade_sphere 的球面 108 帧（36 方位×3 仰角）替代 72 机位环；
    并采集【单变量扰动候选】的投影响应（成品不改，仅在浏览器内存临时扰动后恢复）。"""
    H = (html or ROOT/'提梁壶3D复刻.html').resolve()
    out={'ring':[],'views':{},'mat':{},'errs':[]}
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=CHROME,headless=True,args=ARGS)
        pg=b.new_page(viewport={'width':vw,'height':vh})
        pg.on('pageerror',lambda x:out['errs'].append(str(x)))
        pg.on('console',lambda m:out['errs'].append(m.text) if m.type=='error' else None)
        pg.goto(H.as_uri(),wait_until='load',timeout=90000)
        pg.wait_for_function('window.AETHER && window.AETHER.ready===true',timeout=60000)
        pg.evaluate("()=>{var A=window.AETHER;A.setAutoRotate(false);A.setFreeze(true);A.toggleClean();}")
        pg.wait_for_timeout(350);pg.screenshot();pg.wait_for_timeout(80)
        out['sample']=pg.evaluate(SAMPLE_JS)
        def snap(cmd=None):
            if cmd:pg.evaluate(cmd)
            pg.wait_for_timeout(75)
            return np.array(Image.open(io.BytesIO(pg.screenshot())).convert('RGB')).astype(float)
        # 球面认知投影：3 仰角带 × n_ring 方位 = 108 帧（借 upgrade_sphere.sphere_frames 口径）
        phis=[1.5708-0.349,1.5708,1.5708+0.349] if n_band==3 else [1.5708]
        for bi,ph in enumerate(phis):
            for k in range(n_ring):
                th=2*np.pi*k/n_ring
                a=snap(f"window.AETHER.setAngle({th:.6f},{ph:.6f},16.5)")
                out['ring'].append({'theta':float(th),'phi':float(ph),'band':bi,
                                    'mask':mask(a),'img':a,'M':matrices(pg)})
        # ---- 单变量扰动候选（借 upgrade_sphere 的 perturbation 响应对照，成品不改）----
        if perturb:
            PD=r"""(k)=>{const A=window.AETHER,T=A.teapotParts;
              const o=T[window.__PERT_IDX__];
              if(k===0){o.scale.set(1,1.18,1);}          /* 候选①：花冠纵向拉伸 */
              if(k===1){o.position.x+=0.30;}            /* 候选②：单件沿 X 平移 */
              if(k===2){o.rotation.y+=0.35;}            /* 候选③：单件绕 Y 旋转 */
              A.setAngle(0,1.5708,16.5);return true;}"""
            idx=pg.evaluate("""()=>{const A=window.AETHER;let best=-1,n=-1;
              A.teapotParts.forEach(function(o,i){if(o.geometry.attributes.position.count>n){n=o.geometry.attributes.position.count;best=i;}});
              window.__PERT_IDX__=best;
              const o=A.teapotParts[best];
              window.__PERT_ORIG__={p:o.position.clone(),s:o.scale.clone(),r:o.rotation.clone()};
              return best;}""")
            out['perturb_idx']=idx
            base_img=snap("window.AETHER.setAngle(0,1.5708,16.5)")
            out['perturb_base']=base_img
            out['perturb']=[]
            for k in range(3):
                pg.evaluate(PD,k)
                im=snap()
                out['perturb'].append({'k':k,'img':im,'mask':mask(im),'M':matrices(pg)})
                pg.evaluate("""()=>{const o=window.AETHER.teapotParts[window.__PERT_IDX__],q=window.__PERT_ORIG__;
                  o.position.copy(q.p);o.scale.copy(q.s);o.rotation.copy(q.r);}""")
            out['perturb_restore']=snap("window.AETHER.setAngle(0,1.5708,16.5)")
        pg.evaluate("window.AETHER.setAngle(0,1.5708,16.5)")
        base=snap();out['views']['正']=base;out['mat']['正']=matrices(pg)
        out['views']['侧']=snap("window.AETHER.setAngle(-1.5708,1.5708,16.5)")
        out['mat']['侧']=matrices(pg)
        out['views']['俯']=snap("window.AETHER.setAngle(0,.001,16.5)")
        out['mat']['俯']=matrices(pg)
        if extra:
            out['views']['默认复归']=snap("window.AETHER.setAngle(0,1.5708,16.5)")
            pg.evaluate("window.AETHER.setHandle(false)")
            out['visH']=pg.evaluate("()=>window.AETHER.handleParts.filter(function(m){return m.visible;}).length")
            out['visE']=pg.evaluate("()=>window.AETHER.earParts.filter(function(m){return m.visible;}).length")
            out['views']['隐藏']=snap("window.AETHER.setAngle(0,1.5708,16.5)")
            pg.evaluate("window.AETHER.setHandle(true)")
            out['views']['恢复']=snap("window.AETHER.setAngle(0,1.5708,16.5)")
            out['views']['夜']=snap("window.AETHER.setMood('dusk')")
            out['views']['昼']=snap("window.AETHER.setMood('day')")
            # 线框态最后采，避免三态残留影响隐藏态分组统计
            out['views']['线框']=snap("window.AETHER.setAngle(0,1.5708,16.5);window.AETHER.applyWire()")
        b.close()
    return out

def ndc_project(M, pts, vw, vh):
    """用页面真实 P·V 矩阵把世界点投到像素坐标。"""
    P=np.array(M['P'],dtype=float).reshape(4,4).T
    V=np.array(M['V'],dtype=float).reshape(4,4).T
    C=P@V
    X=np.concatenate([np.asarray(pts,float),np.ones((len(pts),1))],1)@C.T
    w=X[:,3]
    ok=np.abs(w)>1e-9
    q=X[:,:3]/np.where(ok,w,1)[:,None]
    return np.stack([(q[:,0]+1)*.5*vw,(1-q[:,1])*.5*vh],1),q[:,2],ok

def gate_jsons():
    """复用已有 43 个 gate 的证据 JSON。"""
    d={}
    for p in sorted(ASSET.glob('*.json')):
        try:d[p.stem]=json.loads(p.read_text(encoding='utf-8'))
        except Exception:pass
    return d
