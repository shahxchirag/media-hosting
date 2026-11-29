// Usage: node render.mjs still out_dir t1 t2 ...   |   node render.mjs video start_s end_s out.mp4 [fps]
import { createRequire } from 'module'; const require = createRequire(import.meta.url);
const { chromium } = require('playwright'); import { spawn } from 'child_process'; import fs from 'fs'; import path from 'path';
const dir = path.dirname(new URL(import.meta.url).pathname); const [mode, ...args] = process.argv.slice(2);
const browser = await chromium.launch(); const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('PAGEERROR', e.message)); page.on('console', m => m.type() === 'error' && console.error('CONSOLE', m.text()));
await page.goto('file://' + dir + '/render.html'); await page.evaluate(() => window.fontsReady);
if (mode === 'still') { const [out, ...ts] = args; fs.mkdirSync(out, { recursive: true });
  for (const t of ts) { await page.evaluate(t => window.renderAt(+t), t); await page.screenshot({ path: `${out}/t${String(t).padStart(6, '0')}.png` }); } }
else { const [s, e, out, fps = '25'] = args, F = +fps, n = Math.round((+e - +s) * F);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(F), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < n; i++) { await page.evaluate(t => window.renderAt(t), +s + i / F); const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await new Promise(r => ff.on('close', r)); }
await browser.close();
