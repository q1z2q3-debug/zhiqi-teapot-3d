// P7 · 线源页面运行时验收（四档 / 拖拽旋转 / 移动端 / 控制台 / 零外链）
// 用法：node line_verify.js   （依赖 puppeteer，CHROME_PATH 可覆盖）
const path=require('path'),fs=require('fs'),puppeteer=require('puppeteer');
const CASE=path.resolve(__dirname,'..'),A=path.join(CASE,'assets');
const HTML='file://'+path.join(A,'线源铸铁壶.html');
const SHOT=path.join(CASE,'docs','screenshots');fs.mkdirSync(SHOT,{recursive:true});
const OUT=path.join(A,'line_verify.json');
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
   hud:document.getElementById('hud').textContent.slice(0,300),
   external:document.querySelectorAll('[src^="http"],[href^="http"]').length,
   modes:[...document.querySelectorAll('[data-m]')].map(b=>b.dataset.m),
   geom:[G.V,G.F,G.E],selfcheck:[G.selfcheck.pass_n,G.selfcheck.check_n],
   line:INFO.line,not_comparable:INFO.not_comparable}));
 const modes=[];
 for(const m of ['solid','wire','topo4','wire3d']){
   await page.click('#top button[data-m="'+m+'"]');
   await new Promise(r=>setTimeout(r,650));
   await page.screenshot({path:path.join(SHOT,'line_shot_'+m+'.png')});
   modes.push(m);
 }
 // 自由旋转：8 步拖拽，读回 yaw/pitch
 await page.evaluate(()=>{yaw=0;pitch=.10;});
 const box=await page.evaluate(()=>{const c=document.getElementById('cv');return [c.getBoundingClientRect().x,c.getBoundingClientRect().y];});
 await page.mouse.move(700,450);await page.mouse.down();
 for(let i=0;i<8;i++){await page.mouse.move(700+i*22,450+i*8);await new Promise(r=>setTimeout(r,60));}
 await page.mouse.up();
 const rot=await page.evaluate(()=>({dyaw:yaw,dpitch:pitch}));
 await page.screenshot({path:path.join(SHOT,'line_shot_rotated.png')});
 // 键位：F / Q / R / 0
 for(const k of ['f','q','r','0'])await page.keyboard.press(k);
 await new Promise(r=>setTimeout(r,300));
 // 移动端
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});
 await new Promise(r=>setTimeout(r,500));
 const mobile=await page.evaluate(()=>({over:document.documentElement.scrollWidth>innerWidth+1,
   sw:document.documentElement.scrollWidth,iw:innerWidth}));
 await page.screenshot({path:path.join(SHOT,'line_shot_mobile.png')});
 const out=Object.assign({},info,{modes,rot,mobile,errs,
   verdict:(errs.length===0&&mobile.over===false&&info.external===0&&modes.length===4
            &&Math.abs(rot.dyaw)>1&&info.selfcheck[0]===info.selfcheck[1])?'PASS':'FAIL'});
 fs.writeFileSync(OUT,JSON.stringify(out,null,1));
 console.log('LINE_VERIFY',out.verdict,'· 四档',modes.length,'· Δyaw',rot.dyaw.toFixed(2),
   '· 移动端',JSON.stringify(mobile),'· 控制台',errs.length);
 if(errs.length)console.log(errs);
 await browser.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1)});
