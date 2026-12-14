// 页面运行时验收：自检面板 / 零外链 / 控制台报错 / 五态截图
// 依赖：npm i puppeteer，且本机有 Chrome（可用 CHROME_PATH 覆盖）
const path = require('path');
const fs = require('fs');
const puppeteer = require('puppeteer');
const ROOT = path.resolve(__dirname, '..');
const HTML = 'file://' + path.join(ROOT, 'assets', '般若自在烧壶_拓扑线框三视图与3D.html');
const SHOT_DIR = path.join(ROOT, 'docs', 'screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

(async () => {
  const browser = await puppeteer.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
    args: ['--no-sandbox', '--disable-gpu', '--allow-file-access-from-files', '--disable-dev-shm-usage']
  });
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()); });
  await page.goto(HTML, { waitUntil: 'load', timeout: 30000 });
  await new Promise(r => setTimeout(r, 1500));
  const info = await page.evaluate(() => ({
    foot: document.getElementById('f1').textContent,
    foot2: document.getElementById('f2').textContent,
    canvas: [document.getElementById('c').width, document.getElementById('c').height],
    external: document.querySelectorAll('[src^="http"],[href^="http"]').length,
    panel: document.getElementById('panel').textContent.slice(0, 120)
  }));
  console.log(JSON.stringify(info, null, 2));
  for (const m of ['solid', 'wire', 'views', 'back', 'spout', 'audit', 'handle', 'fusion', 'handles', 'topology']) {
    await page.click('#modes button[data-m="' + m + '"]');
    await new Promise(r => setTimeout(r, 700));
    await page.screenshot({ path: path.join(SHOT_DIR, 'shot_' + m + '.png') });
  }
  // v2.2：新创款可隐藏 + ① 态叠加预览，各留一张证据截图
  await page.click('#bHide');
  await new Promise(r => setTimeout(r, 400));
  await page.screenshot({ path: path.join(SHOT_DIR, 'shot_handles_hidden.png') });
  await page.click('#bHide');
  await page.click('#modes button[data-m="solid"]');
  await page.keyboard.press('v');
  await new Promise(r => setTimeout(r, 400));
  await page.screenshot({ path: path.join(SHOT_DIR, 'shot_design_overlay.png') });
  await page.keyboard.press('v');
  for (let i = 0; i < 3; i++) { await page.click('#bG'); await new Promise(r => setTimeout(r, 250)); }
  await page.click('#bO');
  await new Promise(r => setTimeout(r, 300));
  const sc = await page.evaluate(() => document.getElementById('panel').textContent.slice(0, 90));
  console.log('PANEL', sc);
  await page.click('#modes button[data-m="audit"]');
  await new Promise(r => setTimeout(r, 300));
  const at = await page.evaluate(() => document.getElementById('audit').textContent.slice(0, 220));
  console.log('AUDIT', at);
  // v1.5：把 999 冻结协议区块滚到面板顶部，留一张可核对的证据截图
  await page.click('#bO');
  await page.evaluate(() => {
    const el = [...document.querySelectorAll('#audit h3')]
      .find(e => e.textContent.indexOf('五之甲') >= 0);
    if (el) document.getElementById('audit').scrollTop = el.offsetTop - 40;
  });
  await new Promise(r => setTimeout(r, 300));
  await page.screenshot({ path: path.join(SHOT_DIR, 'shot_eval999.png') });
  // v1.6：骨架审核区块单独留证
  await page.evaluate(() => {
    const el = [...document.querySelectorAll('#audit h3')]
      .find(e => e.textContent.indexOf('五之乙') >= 0);
    if (el) document.getElementById('audit').scrollTop = el.offsetTop - 40;
  });
  await new Promise(r => setTimeout(r, 250));
  await page.screenshot({ path: path.join(SHOT_DIR, 'shot_skeleton.png') });
  console.log('ERRORS', JSON.stringify(errs));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
