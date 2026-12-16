// P8 · 升级版页面运行时验收（四档 / O 叠加 / 拖拽 / 移动端 / 控制台 / 零外链）
const path=require('path'),fs=require('fs'),puppeteer=require('puppeteer');
const CASE=path.resolve(__dirname,'..'),A=path.join(CASE,'assets');
const HTML='file://'+path.join(A,'线源铸铁壶_升级版.html');
const SHOT=path.join(CASE,'docs','screenshots');fs.mkdirSync(SHOT,{recursive:true});
const OUT=path.join(A,'line_v38_verify.json');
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
   hud:document.getElementById('hud').textContent.slice(0,500),
   external:document.querySelectorAll('[src^="http"],[href^="http"]').length,
   modes:[...document.querySelectorAll('[data-m]')].map(b=>b.dataset.m),
   geom:[G.V,G.F,G.E],selfcheck:[G.selfcheck.pass_n,G.selfcheck.check_n],
   phase:INFO.phase,vine:[OV.vine.n_turns,OV.vine.phase_cv,OV.vine.cos_tau],
   overlay:[OV.vine.points.length,OV.drops.rings.length,OV.holes.rings.length,OV.plaque.text],
   showOvl:showOvl}));
 const modes=[];
 for(const m of ['solid','wire','topo4','wire3d']){
   await page.click('#top button[data-m="'+m+'"]');
   await new Promise(r=>setTimeout(r,650));
   await page.screenshot({path:path.join(SHOT,'v38_'+m+'.png')});
   modes.push(m);
 }
 // O 叠加层开关：关/开各留一帧
 await page.click('#top button[data-m="solid"]');
 await page.click('#bOvl');await new Promise(r=>setTimeout(r,400));
 const off=await page.evaluate(()=>showOvl);
 await page.screenshot({path:path.join(SHOT,'v38_ovl_off.png')});
 await page.click('#bOvl');await new Promise(r=>setTimeout(r,400));
 const on=await page.evaluate(()=>showOvl);
 await page.screenshot({path:path.join(SHOT,'v38_ovl_on.png')});
 // 自由旋转
 await page.evaluate(()=>{yaw=0;pitch=.10;});
 await page.mouse.move(700,450);await page.mouse.down();
 for(let i=0;i<8;i++){await page.mouse.move(700+i*22,450+i*8);await new Promise(r=>setTimeout(r,60));}
 await page.mouse.up();
 const rot=await page.evaluate(()=>({dyaw:yaw,dpitch:pitch}));
 await page.screenshot({path:path.join(SHOT,'v38_rotated.png')});
 for(const k of ['o','f','q','r','p','0'])await page.keyboard.press(k);
 await new Promise(r=>setTimeout(r,300));
 // 移动端
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});
 await new Promise(r=>setTimeout(r,500));
 const mobile=await page.evaluate(()=>({over:document.documentElement.scrollWidth>innerWidth+1,
   sw:document.documentElement.scrollWidth,iw:innerWidth}));
 await page.screenshot({path:path.join(SHOT,'v38_mobile.png')});
 const ok=(errs.length===0&&mobile.over===false&&info.external===0&&modes.length===4
   &&Math.abs(rot.dyaw)>1&&off===false&&on===true&&info.selfcheck[0]===info.selfcheck[1]
   &&info.vine[0]===64&&info.phase.orient===7&&info.phase.loops===0);
 fs.writeFileSync(OUT,JSON.stringify(Object.assign({},info,{modes,ovl_switch:{off,on},rot,mobile,errs,
   verdict:ok?'PASS':'FAIL'}),null,1));
 console.log('V38_VERIFY',ok?'PASS':'FAIL','· 四档',modes.length,'· O开关',off,'→',on,
   '· 藤编',info.vine[0],'圈 · 相位体检',info.phase.orient,'/7',
   '· Δyaw',rot.dyaw.toFixed(2),'· 移动端',JSON.stringify(mobile),'· 控制台',errs.length);
 if(errs.length)console.log(errs);
 await browser.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1)});
