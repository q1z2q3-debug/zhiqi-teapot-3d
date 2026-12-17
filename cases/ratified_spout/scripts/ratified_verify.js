// v4.1 · 形制纠错页面运行时验收：四档 / C 装配链 / 拖拽 / 移动端 / 控制台 / 零外链
const path=require('path'),fs=require('fs'),puppeteer=require('puppeteer');
const CASE=path.resolve(__dirname,'..'),A=path.join(CASE,'assets');
const HTML='file://'+path.join(A,'铸铁壶_用户裁定版.html');
const SHOT=path.join(CASE,'docs','screenshots');fs.mkdirSync(SHOT,{recursive:true});
const OUT=path.join(A,'ratified_verify.json');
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
   hud:document.getElementById('hud').textContent.slice(0,900),
   external:document.querySelectorAll('[src^="http"],[href^="http"]').length,
   modes:[...document.querySelectorAll('[data-m]')].map(b=>b.dataset.m),
   geom:[G.V,G.F,G.E],parts:G.parts.length,selfcheck:[G.selfcheck.pass_n,G.selfcheck.check_n],
   chain:INFO.form.chain,spout_angle:INFO.form.spout_angle,round_r:INFO.form.round_r,
   blocked:INFO.form.blocked.length,findings:INFO.form.findings,
   form:INFO.form,
   showChain:showChain,showOvl:showOvl}));
 const modes=[];
 for(const m of ['solid','wire','topo4','wire3d']){
   await page.click('#top button[data-m="'+m+'"]');await new Promise(r=>setTimeout(r,600));
   await page.screenshot({path:path.join(SHOT,'rt_'+m+'.png')});modes.push(m);
 }
 // C 装配链标注
 await page.click('#top button[data-m="solid"]');
 await page.click('#bChain');const con=await page.evaluate(()=>showChain);
 await page.screenshot({path:path.join(SHOT,'rt_chain.png')});
 await page.click('#bChain');const coff=await page.evaluate(()=>showChain);
 // O 叠加层
 await page.click('#bOvl');const off=await page.evaluate(()=>showOvl);
 await page.click('#bOvl');const on=await page.evaluate(()=>showOvl);
 // 自由旋转
 await page.evaluate(()=>{yaw=0;pitch=.10;});
 await page.mouse.move(700,450);await page.mouse.down();
 for(let i=0;i<8;i++){await page.mouse.move(700+i*22,450+i*8);await new Promise(r=>setTimeout(r,60));}
 await page.mouse.up();
 const rot=await page.evaluate(()=>({dyaw:yaw,dpitch:pitch}));
 await page.screenshot({path:path.join(SHOT,'rt_rotated.png')});
 for(const k of ['c','o','f','q','r','p','0'])await page.keyboard.press(k);
 await new Promise(r=>setTimeout(r,300));
 // 移动端
 await page.setViewport({width:390,height:844,deviceScaleFactor:1});await new Promise(r=>setTimeout(r,500));
 const mobile=await page.evaluate(()=>({over:document.documentElement.scrollWidth>innerWidth+1,
   sw:document.documentElement.scrollWidth,iw:innerWidth}));
 await page.screenshot({path:path.join(SHOT,'rt_mobile.png')});
 const ok=(errs.length===0&&mobile.over===false&&info.external===0&&modes.length===4
   &&con===true&&coff===false&&off===false&&on===true&&Math.abs(rot.dyaw)>1
   &&info.selfcheck[0]===info.selfcheck[1]-info.form.expected_fail.length&&info.parts===8
   &&info.chain.arch_to_loop<.1&&info.chain.loop_to_col<.1
   &&info.findings.length===3&&info.blocked===2
   &&info.form.parts===8&&info.form.organic_field.shared_edges>0
   &&info.form.organic_field.window_v43_diff<1e-9
   &&info.form.budget.measured_rows>=35&&info.form.budget.prior_count===0
   &&info.form.ruler.status==="FROZEN"&&info.form.expected_fail.length===1
   &&info.form.closure.seam_ratio<=1.35&&info.form.candidates.length===5);
 fs.writeFileSync(OUT,JSON.stringify(Object.assign({},info,{modes,
   chain_switch:{on:con,off:coff},ovl_switch:{off,on},rot,mobile,errs,
   verdict:ok?'PASS':'FAIL'}),null,1));
 console.log('RATIFIED_VERIFY',ok?'PASS':'FAIL','· 四档',modes.length,'· C',con,'→',coff,
   '· O',off,'→',on,'· Δyaw',rot.dyaw.toFixed(2),'· 分件',info.parts,
   '· 装配链',JSON.stringify(info.chain),'· 移动端',JSON.stringify(mobile),'· 控制台',errs.length);
 if(errs.length)console.log(errs);
 await browser.close();
})().catch(e=>{console.error('FATAL',e);process.exit(1)});
