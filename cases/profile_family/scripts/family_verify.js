// v4.0 · 一型三相页面运行时验收：四档 / T 切三态 / 拖拽 / 移动端 / 控制台 / 零外链
const path=require('path'),fs=require('fs'),puppeteer=require('puppeteer');
const CASE=path.resolve(__dirname,'..'),A=path.join(CASE,'assets');
const HTML='file://'+path.join(A,'铸铁壶_一型三相.html');
const SHOT=path.join(CASE,'docs','screenshots');fs.mkdirSync(SHOT,{recursive:true});
const OUT=path.join(A,'family_verify.json');
(async()=>{
 const browser=await puppeteer.launch({headless:true,
   executablePath:process.env.CHROME_PATH||'/usr/bin/google-chrome',
   args:['--no-sandbox','--disable-gpu','--allow-file-access-from-files','--disable-dev-shm-usage']});
 const page=await browser.newPage();const errs=[];
 page.on('pageerror',e=>errs.push('PAGEERR '+e.message));
 page.on('console',m=>{if(m.type()==='error')errs.push('CONSOLE '+m.text());});
 await page.setViewport({width:1440,height:900,deviceScaleFactor:1});
 await page.goto(HTML,{waitUntil:'load',timeout:60000});
 await new Promise(r=>setTimeout(r,1200));
 const info=await page.evaluate(()=>({
   foot:document.getElementById('foot').textContent,
   hud:document.getElementById('hud').textContent.slice(0,700),
   external:document.querySelectorAll('[src^="http"],[href^="http"]').length,
   modes:[...document.querySelectorAll('[data-m]')].map(b=>b.dataset.m),
   keys:KEYS,curIdx:curIdx,curKey:KEYS[curIdx],
   geom:[G.V,G.F,G.E],narrow:G.narrow_pct,half:G.half_px,
   selfcheck:[FAM.selfcheck.pass_n,FAM.selfcheck.check_n],
   interval:INFO.interval,blocked:INFO.blocked.length,
   vine:G.overlay.vine.n_turns,showOvl:showOvl}));
 const modes=[];
 for(const m of ['solid','wire','topo4','wire3d']){
   await page.click('#top button[data-m="'+m+'"]');
   await new Promise(r=>setTimeout(r,600));
   await page.screenshot({path:path.join(SHOT,'family_'+m+'.png')});
   modes.push(m);
 }
 // T 切三态：逐态读回收窄率与 ring_sha，并各留一帧
 await page.click('#top button[data-m="solid"]');
 const states=[];
 for(let i=0;i<3;i++){
   const s=await page.evaluate(()=>({key:KEYS[curIdx],narrow:G.narrow_pct,half:G.half_px,
     ring:G.ring_sha,verts:G.verts.length,faces:G.faces.length}));
   states.push(s);
   await page.screenshot({path:path.join(SHOT,'family_state_'+s.key+'.png')});
   await page.click('#bState');await new Promise(r=>setTimeout(r,450));
 }
 const after=await page.evaluate(()=>KEYS[curIdx]);
 // O 叠加层
 await page.click('#bOvl');const off=await page.evaluate(()=>showOvl);
 await page.click('#bOvl');const on=await page.evaluate(()=>showOvl);
 // 自由旋转
 await page.evaluate(()=>{yaw=0;pitch=.10;});
 await page.mouse.move(700,450);await page.mouse.down();
 for(let i=0;i<8;i++){await page.mouse.move(700+i*22,450+i*8);await new Promise(r=>setTimeout(r,60));}
 await page.mouse.up();
 const rot=await page.evaluate(()=>({dyaw:yaw,dpitch:pitch}));
 await page.screenshot({path:path.join(SHOT,'family_rotated.png')});
 for(const k of ['t','o','f','q','r','p','0'])await page.keyboard.press(k);
 await new Promise(r=>setTimeout(r,300));
 // 移动端
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});
 await new Promise(r=>setTimeout(r,500));
 const mobile=await page.evaluate(()=>({over:document.documentElement.scrollWidth>innerWidth+1,
   sw:document.documentElement.scrollWidth,iw:innerWidth}));
 await page.screenshot({path:path.join(SHOT,'family_mobile.png')});
 const distinct=new Set(states.map(q=>q.narrow)).size===3;
 const ok=(errs.length===0&&mobile.over===false&&info.external===0&&modes.length===4
   &&distinct&&after===info.curKey&&off===false&&on===true
   &&Math.abs(rot.dyaw)>1&&info.selfcheck[0]===info.selfcheck[1]
   &&states.every(q=>q.verts===3698&&q.faces===3880));
 fs.writeFileSync(OUT,JSON.stringify(Object.assign({},info,{modes,states,loop_back:after,
   ovl_switch:{off,on},rot,mobile,errs,distinct_narrow:distinct,
   verdict:ok?'PASS':'FAIL'}),null,1));
 console.log('FAMILY_VERIFY',ok?'PASS':'FAIL','· 四档',modes.length,'· 三态收窄',
   states.map(q=>q.key+':'+q.narrow+'%').join(' / '),'· O',off,'→',on,
   '· Δyaw',rot.dyaw.toFixed(2),'· 移动端',JSON.stringify(mobile),'· 控制台',errs.length);
 if(errs.length)console.log(errs);
 await browser.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1)});
