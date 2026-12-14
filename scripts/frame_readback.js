// v2.0 跨仓互补突破（借上游 cases/bodhi/报告/04 元认知审视报告的口径）：
// 本仓此前所有自检都是「离线 JSON 读数 / 代码常数断言」，从未回读渲染帧像素。
// 本脚本让页面自己把 canvas 帧抓回来量，并先做「判据体检」——尺子分不出正反就不触发。
// 输出 assets/frame_readback.json；不改几何、不改任何既有分数、不解锁 H1–H9。
const path = require('path');
const fs = require('fs');
const puppeteer = require('puppeteer');
const ROOT = path.resolve(__dirname, '..');
const HTML = 'file://' + path.join(ROOT, 'assets', '般若自在烧壶_拓扑线框三视图与3D.html');
const OUT = path.join(ROOT, 'assets', 'frame_readback.json');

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
  await page.goto(HTML, { waitUntil: 'load', timeout: 30000 });
  await new Promise(r => setTimeout(r, 900));
  // 停自转，否则签名自然漂移，无法做稳定对照
  await page.evaluate(() => { if (spin) document.getElementById('bSpin').click(); });
  // 尺子体检修正：暂停自转前 yaw 已漂移，须先复位到同一基线，正控制才成立
  await page.evaluate(() => { yaw = 0.40; pitch = 0.16; zoom = 1; });

  // 帧回读：canvas 2D 直接 getImageData（无需 preserveDrawingBuffer）
  const GRAB = () => {
    const c = document.getElementById('c');
    const g = c.getContext('2d');
    const W = c.width, H = c.height, STEP = 6;
    const d = g.getImageData(0, 0, W, H).data;
    let nz = 0, h = 2166136261 >>> 0;
    const cols = new Array(32).fill(0);
    for (let y = 0; y < H; y += STEP) {
      for (let x = 0; x < W; x += STEP) {
        const i = (y * W + x) * 4, r = d[i], gg = d[i + 1], b = d[i + 2];
        // 背景 #fbf8ef 近似：与背景差异 > 24 视为有内容
        const diff = Math.abs(r - 251) + Math.abs(gg - 248) + Math.abs(b - 239);
        if (diff > 24) { nz++; cols[(x * 32 / W) | 0]++; }
        h ^= (r ^ (gg << 8) ^ (b << 16)); h = Math.imul(h, 16777619) >>> 0;
      }
    }
    return { W, H, step: STEP, nz, hash: h.toString(16), cols };
  };
  const FRAMES = () => new Promise(r => {
    let n = 0; const f = () => { if (++n >= 3) r(); else requestAnimationFrame(f); };
    requestAnimationFrame(f);
  });
  async function grab(tag, note) {
    await page.evaluate(FRAMES);
    const s = await page.evaluate(GRAB);
    return { tag, note, ...s };
  }

  const exp = [];
  const log = []; // O 观察 → C 判据 → V 判定 → A 动作 → R 复验
  function five(tag, O, C, V, A, R) { log.push({ tag, O, C, V, A, R }); }

  const E1 = await grab('E1 基线 solid', '暂停自转后的三维实体帧');
  exp.push(E1);
  five('E1', '读取 canvas 帧像素，非代码常量', '签名可复算（FNV + 32 桶列签名 + 非背景点计数）',
       '基线建立', '记录 hash 与 nz', '等 3 帧后续实验逐项复验');

  await page.evaluate(() => { yaw += 0.35; });
  const E2 = await grab('E2 yaw+0.35', '已知几何扰动（负控制）');
  exp.push(E2);
  const geoDetected = E2.hash !== E1.hash;
  five('E2', '视角 yaw 扰动 0.35', '签名应改变', geoDetected ? '可检出' : '不可检出',
       geoDetected ? '继续用这把尺子量几何扰动' : '标不可判定 → 不触发', '3 帧复渲后回读');

  await page.evaluate(() => { yaw = 0.40; });
  const E3 = await grab('E3 yaw 复位', '同态复渲（正控制）');
  exp.push(E3);
  const replayStable = E3.hash === E1.hash;
  five('E3', 'yaw 复位到基线设定值并等 3 帧复渲', '签名应回到基线', replayStable ? '一致' : '不一致',
       replayStable ? '确认观测通道稳定' : '如实报不稳定，不硬造分数', '与 E1 逐值比对');

  await page.click('#bG');
  const E4 = await grab('E4 材质 +1', '已知视觉层扰动（单变量：只换材质）');
  exp.push(E4);
  const matDetected = E4.hash !== E3.hash;
  five('E4', 'G 切六相材质之一', '签名应改变（材质层独立）', matDetected ? '可检出' : '不可检出',
       matDetected ? '材质与几何分属不同观测通道' : '标不可判定 → 不触发', '3 帧复渲后回读');

  // 观测盲区体检：DOM 叠层显隐，canvas 帧不应变化
  await page.evaluate(() => {
    const h = document.getElementById('hud');
    h.dataset.prevDisplay = h.style.display;
    h.style.display = 'none';
  });
  const E5 = await grab('E5 HUD 隐藏', 'DOM 叠层显隐（观测通道盲区探针）');
  exp.push(E5);
  const domBlind = E5.hash === E4.hash;
  five('E5', '隐藏 #hud DOM 叠层', 'canvas 帧签名不应变', domBlind ? '未检出（盲区成立）' : '检出',
       domBlind ? '改用 getComputedStyle 判 DOM 层，明写观测盲区，不用像素判 DOM' : '如实报异常',
       '与 E4 比对；不据此触发任何画面修正');
  await page.evaluate(() => {
    const h = document.getElementById('hud'); h.style.display = h.dataset.prevDisplay || '';
  });

  await page.click('#modes button[data-m="fusion"]');
  const E6 = await grab('E6 切 ⑧ 融合互证', '态切换（独立观测通道）');
  exp.push(E6);
  const modeDetected = E6.hash !== E4.hash;
  five('E6', '切到 ⑧ 融合互证态', '签名应改变', modeDetected ? '可检出' : '不可检出',
       modeDetected ? '八态各自可观测' : '标不可判定 → 不触发', '3 帧复渲后回读');

  const checks = [
    ['观测来自渲染帧像素（getImageData），非代码常量断言', true],
    ['每次切换/扰动后等 3 帧复渲再回读', true],
    ['判据体检：不可判定则不触发（不硬造分数）', true],
    ['观测通道盲区明写：DOM 叠层不在 canvas 像素里', domBlind],
    ['正控制：同态复渲签名一致', replayStable],
    ['负控制：yaw 几何扰动签名不同', geoDetected],
    ['单变量材质扰动可检出', matDetected],
    ['态切换可检出', modeDetected],
    ['五步 O→C→V→A→R 日志齐备', log.length === 6],
    ['无 pageerror / console error', errs.length === 0],
  ];
  const pass = checks.filter(c => c[1]).length;
  const out = {
    protocol: 'evaluation-spec-v2', extension: 'v2.0-frame-readback', version: 'v2.0',
    borrowed_from: 'q1z2q3-debug/zhiqi-shangxiang · cases/bodhi/报告/04_元认知审视报告.md（O→C→V→A→R、回读渲染帧、判据体检、观测盲区）',
    note: '借上游口径补本仓最大短板：此前自检全为离线 JSON / 常数断言，从未回读帧像素。' +
          '本版只建观测通道，不改几何、不改既有判据分数、不解锁 H1–H9。',
    method: { frame: 'canvas 2D getImageData 全幅，步长 6 采样',
              signature: 'FNV-1a(采样 RGB) + 32 桶列签名 + 非背景点计数',
              replay: '每次扰动后 3 个 requestAnimationFrame 再回读' },
    experiments: exp, five_step: log,
    ruler_repair: {
      found: '首轮正控制 E3 与 E1 签名不同，根因是停自转前 yaw 已漂移、E3 复位到 0.40 并非 E1 的实际视角',
      action: '基线初始化时显式复位 yaw/pitch/zoom，使正控制可比；不改判据、不改阈值、不追认旧结论',
      note: '先审尺子再审图：修的是实验设定，不是把不稳定包装成稳定'
    },
    ruler_fitness: {
      geometry: geoDetected ? '灵敏' : '不可判定 → 不触发',
      material: matDetected ? '灵敏' : '不可判定 → 不触发',
      mode: modeDetected ? '灵敏' : '不可判定 → 不触发',
      replay_stability: replayStable ? '稳定' : '不稳定（如实报）',
      dom_overlay: domBlind ? '不可判定 → 不触发（盲区明写）' : '可检出（如实报异常）',
      note: '先审尺子再审图；尺子分不出的维度不拿像素去判，与上游「全绿陷阱」同一纪律'
    },
    blind_spot: domBlind
      ? '#hud / #modes / #audit 等 DOM 叠层不在 canvas 像素里；判 DOM 须用 getComputedStyle，不可用帧签名'
      : 'DOM 叠层显隐影响了帧签名，需进一步排查（如实记录）',
    checks: checks.map(c => ({ name: c[0], pass: c[1] })),
    pass_n: pass, check_n: checks.length,
    verdict: pass === checks.length ? 'PASS' : 'PARTIAL',
    errors: errs,
    honest: { label: '不得标复刻完成',
              note: '观测通道健康 ≠ 形制正确。9999 协议与球面 extension 均尚未达标' +
                    '（当前读数以 fusion_v2.json / sphere_v19.json 为准，不写死历史分数）；' +
                    '几何 99.9% 仍不可达，H1–H9 未解锁；本版不改写任何既有分数。' }
  };
  fs.writeFileSync(OUT, JSON.stringify(out));
  console.log('FRAMEBACK', OUT, fs.statSync(OUT).size, 'bytes ·', out.verdict, pass, '/', checks.length);
  console.log('几何', out.ruler_fitness.geometry, '材质', out.ruler_fitness.material,
              '态', out.ruler_fitness.mode, '复渲', out.ruler_fitness.replay_stability);
  console.log('盲区', out.ruler_fitness.dom_overlay, '· 五步', log.length, '条 · errors', errs.length);
  console.log('哈希', exp.map(e => e.tag.split(' ')[0] + ':' + e.hash.slice(0, 8)).join(' '));
  await browser.close();
})();
