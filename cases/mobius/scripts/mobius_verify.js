// 莫比乌斯三态 · 页面运行时验收（四档 / T 切相位 / 拖拽 / 移动端 / 控制台 / 零外链）
const path=require('path'),fs=require('fs'),puppeteer=require('puppeteer');
const CASE=path.resolve(__dirname,'..'),A=path.join(CASE,'assets');
const HTML='file://'+path.join(A,'莫比乌斯三态.html');
const SHOT=path.join(CASE,'docs','screenshots');fs.mkdirSync(SHOT,{recursive:true});
const OUT=path.join(A,'mobius_verify.json');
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
   hud:document.getElementById('hud').textContent.slice(0,400),
   external:document.querySelectorAll('[src^="http"],[href^="http"]').length,
   modes:[...document.querySelectorAll('[data-m]')].map(b=>b.dataset.m),
   states:ST.map(s=>({name:s.name,loops:s.loops,orient:s.orient,seam:s.seam_orient,V:s.V,F:s.F,E:s.E,chi:s.chi})),
   selfcheck:INFO.selfcheck}));
 const modes=[];
 for(const m of ['solid','wire','topo4','wire3d']){
   await page.click('#top button[data-m="'+m+'"]');
   await new Promise(r=>setTimeout(r,600));
   await page.screenshot({path:path.join(SHOT,'mobius_'+m+'.png')});
   modes.push(m);
 }
 // T 切三态：逐态截图 + 读回 si 与 HUD
 const tstates=[];
 for(let i=0;i<3;i++){
   await page.click('#bT');await new Promise(r=>setTimeout(r,450));
   tstates.push(await page.evaluate(()=>({si:si,name:ST[si].name,loops:ST[si].loops,
     orient:ST[si].orient,seam:ST[si].seam_orient,hud:document.getElementById('hud').textContent.slice(0,160)})));
   await page.screenshot({path:path.join(SHOT,'mobius_state_'+i+'.png')});
 }
 // 自由旋转
 await page.evaluate(()=>{yaw=0;pitch=.28;});
 await page.mouse.move(700,450);await page.mouse.down();
 for(let i=0;i<8;i++){await page.mouse.move(700+i*22,450+i*8);await new Promise(r=>setTimeout(r,60));}
 await page.mouse.up();
 const rot=await page.evaluate(()=>({dyaw:yaw,dpitch:pitch}));
 await page.screenshot({path:path.join(SHOT,'mobius_rotated.png')});
 for(const k of ['f','q','r','p','0'])await page.keyboard.press(k);
 await new Promise(r=>setTimeout(r,300));
 // 移动端
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});
 await new Promise(r=>setTimeout(r,500));
 const mobile=await page.evaluate(()=>({over:document.documentElement.scrollWidth>innerWidth+1,
   sw:document.documentElement.scrollWidth,iw:innerWidth}));
 await page.screenshot({path:path.join(SHOT,'mobius_mobile.png')});
 const ok=(errs.length===0&&mobile.over===false&&info.external===0&&modes.length===4
   &&Math.abs(rot.dyaw)>1&&tstates.length===3
   &&info.states.map(s=>s.loops).join(',')==='2,1,2'
   &&info.selfcheck[0]===info.selfcheck[1]);
 fs.writeFileSync(OUT,JSON.stringify(Object.assign({},info,{modes,tstates,rot,mobile,errs,
   verdict:ok?'PASS':'FAIL'}),null,1));
 console.log('MOBIUS_VERIFY',ok?'PASS':'FAIL','· 四档',modes.length,'· T三态',tstates.map(q=>q.name).join(' → '),
   '· Δyaw',rot.dyaw.toFixed(2),'· 移动端',JSON.stringify(mobile),'· 控制台',errs.length);
 if(errs.length)console.log(errs);
 await browser.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1)});
