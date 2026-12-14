// OBJ 导出 / 六相材质 / 移动端溢出 验收
const path = require('path');
const fs = require('fs');
const puppeteer = require('puppeteer');
const ROOT = path.resolve(__dirname, '..');
const URL = 'file://' + path.join(ROOT, 'assets', '般若自在烧壶_拓扑线框三视图与3D.html');
const SHOT_DIR = path.join(ROOT, 'docs', 'screenshots');
fs.mkdirSync(SHOT_DIR, { recursive: true });

(async () => {
  const browser = await puppeteer.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || '/usr/bin/google-chrome',
    args: ['--no-sandbox', '--disable-gpu', '--allow-file-access-from-files', '--disable-dev-shm-usage']
  });
  const page = await browser.newPage();
  const errs = [];
  page.on('pageerror', e => errs.push('PAGEERR ' + e.message));
  page.on('console', m => { if (m.type() === 'error') errs.push('CONSOLE ' + m.text()); });
  await page.setViewport({ width: 1440, height: 900, deviceScaleFactor: 1 });
  await page.goto(URL, { waitUntil: 'load' });
  await new Promise(r => setTimeout(r, 800));

  await page.evaluate(() => {
    window.__obj = null; const Old = window.Blob;
    window.Blob = function (parts, opts) { window.__obj = parts.join(''); return new Old(parts, opts); };
  });
  await page.click('#bS');
  await new Promise(r => setTimeout(r, 300));
  const obj = await page.evaluate(() => window.__obj);
  const lines = obj.split('\n');
  const vc = lines.filter(l => l.startsWith('v ')).length;
  const fc = lines.filter(l => l.startsWith('f ')).length;
  let maxIdx = 0, bad = 0;
  lines.filter(l => l.startsWith('f ')).forEach(l => l.slice(2).split(' ').forEach(t => {
    const n = +t; if (n > maxIdx) maxIdx = n; if (n < 1 || n > vc) bad++;
  }));
  console.log('OBJ', JSON.stringify({ bytes: obj.length, verts: vc, faces: fc, maxIdx, badRefs: bad }));

  await page.click('#modes button[data-m="views"]');
  for (let i = 0; i < 6; i++) { await page.click('#bG'); await new Promise(r => setTimeout(r, 180)); }
  console.log('MAT6', await page.evaluate(() => document.getElementById('f2').textContent));

  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 2 });
  await new Promise(r => setTimeout(r, 500));
  const mob = await page.evaluate(() => ({
    scrollW: document.documentElement.scrollWidth, innerW: innerWidth,
    foot: document.getElementById('f1').textContent,
    canvas: [document.getElementById('c').width, document.getElementById('c').height]
  }));
  console.log('MOBILE', JSON.stringify(mob));
  await page.screenshot({ path: path.join(SHOT_DIR, 'shot_mobile.png') });
  console.log('ERRORS', JSON.stringify(errs));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
