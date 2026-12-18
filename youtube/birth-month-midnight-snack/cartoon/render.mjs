// Render the cartoon scenes in scene.html to silent MP4s (or preview PNGs).
//   node render.mjs                 -> build/cartoon/<id>.mp4 for every shot
//   node render.mjs --only 03-march
//   node render.mjs --stills out/   -> a few PNG frames per shot for checking
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.dirname(HERE);
const FPS = 30;
const DUR = id => (id === '12-december' || id === '13-twist') ? 6 : 4;

const args = process.argv.slice(2);
const only = args.includes('--only') ? args.slice(args.indexOf('--only') + 1).filter(a => !a.startsWith('--')) : null;
const stillsDir = args.includes('--stills') ? args[args.indexOf('--stills') + 1] : null;
const shots = JSON.parse(fs.readFileSync(path.join(ROOT, 'shots.json'))).shots.map(s => s.id)
  .filter(id => !only || only.includes(id));

const browser = await chromium.launch();
async function page() {
  const p = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  await p.goto('file://' + path.join(HERE, 'scene.html'));
  await p.waitForFunction(() => window.ready);
  return p;
}
const grab = (p, id, t, type, q) => p.evaluate(([id, t, type, q]) => {
  window.draw(id, t); return document.getElementById('c').toDataURL(type, q).split(',')[1];
}, [id, t, type, q]);

async function renderShot(p, id) {
  if (stillsDir) {
    fs.mkdirSync(stillsDir, { recursive: true });
    const d = DUR(id);
    for (const t of [0.2, d * 0.35, d * 0.6, d - 0.1]) {
      fs.writeFileSync(path.join(stillsDir, `${id}_${t.toFixed(1)}.png`), Buffer.from(await grab(p, id, t, 'image/png'), 'base64'));
    }
    console.log('stills', id);
    return;
  }
  const outDir = path.join(ROOT, 'build', 'cartoon'); fs.mkdirSync(outDir, { recursive: true });
  const out = path.join(outDir, id + '.mp4');
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => ff.on('close', c => c ? rej(new Error('ffmpeg ' + c)) : res()));
  const n = DUR(id) * FPS;
  for (let i = 0; i < n; i++) {
    const buf = Buffer.from(await grab(p, id, i / FPS, 'image/jpeg', 0.93), 'base64');
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
  }
  ff.stdin.end(); await done;
  console.log('rendered', id);
}

// a few pages in parallel
const queue = [...shots];
await Promise.all(Array.from({ length: Math.min(4, queue.length) }, async () => {
  const p = await page();
  p.on('pageerror', e => { console.error('page error:', e.message); process.exitCode = 1; });
  while (queue.length) await renderShot(p, queue.shift());
}));
await browser.close();
