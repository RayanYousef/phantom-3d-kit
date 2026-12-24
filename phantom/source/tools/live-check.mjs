// Open the teardown page in a real browser window size, press its buttons and save pictures: node live-check.mjs out.png
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {LIB, CHROME, GPU, ROOT as root} from './kit.mjs';
const {chromium} = createRequire(LIB + '/x.js')('playwright');
const b = await chromium.launch({executablePath: CHROME, args: GPU});
const p = await b.newPage({viewport: {width: 1440, height: 810}}); const errs = [];
p.on('console', (m) => m.type() === 'error' && errs.push(m.text())); p.on('pageerror', (e) => errs.push(e.message));
const t0 = Date.now(); await p.goto(pathToFileURL(process.argv[3] ?? path.join(root, 'teardown/out/dist/phantom-live.html')).href); await p.waitForFunction(() => window.PHANTOM, null, {timeout: 60000}); console.log('ready in', Date.now() - t0, 'ms');
const go = (s) => p.evaluate((s) => { window.__HOLD = true; for (let i = 0; i < s * 30; i++) { window.PHANTOM.st.composer.renderToScreen; window.PHANTOM.step(1 / 30); } }, s);
const shot = async (n) => { await p.screenshot({path: `${process.argv[2]}-${n}.png`}); console.log(n, JSON.stringify(await p.evaluate(() => window.PHANTOM.state))); };
await go(1.5); await shot('tour'); await go(3.8); await shot('apart');
await p.click('[data-view="02_Torso_CoreReactor"]'); await go(1.5); await shot('core');
await p.click('[data-view="whole"]'); await p.click('[data-move="fly_idle"]'); await go(2.5); await shot('hover');
await p.click('[data-move="fly_boost"]'); await go(2.2); await shot('boost');
await p.mouse.move(700, 300); await p.mouse.down(); await p.mouse.move(520, 340, {steps: 5}); await p.mouse.up(); await go(1); await shot('drag');
await go(26); console.log('hands back to the tour:', (await p.evaluate(() => window.PHANTOM.state)).tour);
await p.evaluate(() => { window.__HOLD = false; }); const fps = await p.evaluate(() => new Promise((r) => { let n = 0; const t = performance.now(); const f = () => { n++; performance.now() - t > 3000 ? r(n / 3) : requestAnimationFrame(f); }; f(); })); console.log('fps', Math.round(fps), 'errors', errs.length, errs.slice(0, 3)); await b.close(); process.exit(errs.length ? 1 : 0);
