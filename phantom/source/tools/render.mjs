// Render a .glb from the reference cameras.
// node render.mjs --glb f.glb --view front|back|side|threeq --out a.png [--crop x,y,w,h] [--mask] [--fov --distance --height --azimuth]
// node render.mjs --glb f.glb --jobs '[{"view":"front","out":"a.png","mask":true}]'
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { LIB, CHROME, GPU } from './kit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const require = createRequire(LIB + '/x.js');
const esbuild = require('esbuild'), { chromium } = require('playwright');

const a = {};
for (let i = 2; i < process.argv.length; i++) {
  const k = process.argv[i].slice(2), n = process.argv[i + 1];
  if (n === undefined || n.startsWith('--')) a[k] = true; else { a[k] = n; i++; }
}
const cams = JSON.parse(fs.readFileSync(path.join(HERE, 'cameras.json')));
const nums = j => {
  for (const k of ['fov', 'distance', 'height', 'azimuth']) if (j[k] !== undefined) j[k] = +j[k];
  if (typeof j.crop === 'string') j.crop = j.crop.split(',').map(Number);
  return { ...(cams[j.view] ?? cams.front), ...j };
};
const jobs = a.jobs ? JSON.parse(a.jobs).map(nums) : [nums({ ...a })];

const js = await esbuild.build({ entryPoints: [path.join(HERE, 'viewer.js')], bundle: true, write: false, format: 'iife', nodePaths: [LIB] });
async function run() {
  const browser = await chromium.launch({ executablePath: CHROME, args: GPU });
  try {
    const page = await browser.newPage();
    page.on('pageerror', e => { console.error('page:', e.message); process.exitCode = 1; });
    await page.setContent('<body style="margin:0"></body>');
    await page.addScriptTag({ content: js.outputFiles[0].text });
    await page.evaluate(b => window.start(b), fs.readFileSync(a.glb).toString('base64'));
    for (const j of jobs) fs.writeFileSync(j.out, Buffer.from(await page.evaluate(o => window.shot(o), j), 'base64'));
  } finally { await browser.close(); }
}
// The graphics driver sometimes refuses a context when browsers start back to back: try again.
for (let t = 0; ; t++) {
  try { await run(); break; } catch (e) {
    if (t === 3 || !/WebGL context/.test(e.message)) throw e;
    await new Promise(r => setTimeout(r, 1500 * (t + 1)));
  }
}
