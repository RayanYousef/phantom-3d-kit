// The page you drive. Same machine and studio as the film: take it apart with a slider, isolate an assembly, change the
// motion, read the joints. Left alone it tours itself with a cursor pressing the real buttons; any input hands control
// over, 25 s of quiet hands it back.
import * as THREE from 'three';
import {warmComposer} from 'teardown-kit/warm.js';
import {DATA, FPS, GROUPS, nf} from './phantom.js';
import {createStage} from './stage.js';

const W = 1600; const H = 900; const IDLE = 25;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smoother = (x) => { const u = clamp(x); return u * u * u * (u * (u * 6 - 15) + 10); };
const ss = (a, b, t) => smoother((t - a) / (b - a));
const CSS = `
html,body{background:#e4e6e9;overflow:hidden}
#app{position:absolute!important;inset:auto!important;left:0;top:0;width:${W}px;height:${H}px;transform-origin:0 0;font-family:Inter,sans-serif;color:#101317}
#gl{position:absolute;touch-action:none;cursor:grab;outline:none}#gl.drag{cursor:grabbing}
.ui{position:absolute;inset:0;pointer-events:none;transition:opacity .25s}.ui.off{opacity:0}
.pn{position:absolute;pointer-events:auto}
.hd h1{margin:0;font-size:35px;font-weight:800;letter-spacing:-.02em;line-height:1}
.hd p{margin:9px 0 0;font-size:15px;line-height:1.45;color:#3d444d;font-variant-numeric:tabular-nums}
.ls{display:grid;gap:3px;width:286px}
.ls button{all:unset;box-sizing:border-box;cursor:pointer;display:flex;justify-content:space-between;align-items:center;height:36px;padding:0 13px;font-size:15px;font-weight:600;background:#f6f7f8d9;border-radius:4px}
.ls button span{font-weight:700;color:#0a7fae;font-variant-numeric:tabular-nums}
.ls button:hover{background:#fff}.ls button.on{background:#101317;color:#fff}.ls button.on span{color:#6fd4f8}
button:focus-visible,input:focus-visible{outline:3px solid #0a86b8!important;outline-offset:2px}
.jt{width:270px;padding:15px 17px 13px;background:#f6f7f8d9;border-radius:4px}
.jt h2{margin:0 0 9px;font-size:15px;font-weight:700}
.jr{display:grid;grid-template-columns:104px 1fr 46px;align-items:center;height:25px;font-size:14px;color:#3d444d}
.jr b{color:#101317;text-align:right;font-variant-numeric:tabular-nums}
.jb{position:relative;height:4px;background:#cdd2d8;border-radius:2px}.jb i{position:absolute;top:-4px;width:4px;height:12px;border-radius:2px;background:#0a86b8;margin-left:-2px}.jb u{position:absolute;top:0;height:4px;width:1px;background:#6a727c}
.dk{left:50%;bottom:28px;transform:translateX(-50%);display:flex;gap:22px;align-items:center;padding:13px 18px;background:#f6f7f8ed;border-radius:6px;white-space:nowrap}
.sg{display:flex;gap:3px}.sg button{all:unset;cursor:pointer;height:38px;line-height:38px;padding:0 15px;font-size:15px;font-weight:600;border-radius:4px}
.sg button:hover{background:#e2e6ea}.sg button.on{background:#101317;color:#fff}
.sl{display:flex;align-items:center;gap:13px;font-size:15px;font-weight:700}.sl input{appearance:none;width:236px;height:24px;margin:0;background:transparent;cursor:ew-resize}
.sl input::-webkit-slider-runnable-track{height:5px;border-radius:3px;background:linear-gradient(90deg,#0a86b8 var(--p,0%),#c5cbd2 var(--p,0%))}
.sl input::-webkit-slider-thumb{appearance:none;width:20px;height:20px;margin-top:-7.5px;border-radius:50%;background:#101317}
.sl input::-moz-range-track{height:5px;border-radius:3px;background:#c5cbd2}.sl input::-moz-range-progress{height:5px;border-radius:3px;background:#0a86b8}.sl input::-moz-range-thumb{width:20px;height:20px;border:0;border-radius:50%;background:#101317}
.tour{left:50%;top:26px;transform:translateX(-50%)}.tour button{all:unset;cursor:pointer;height:32px;line-height:32px;padding:0 15px;font-size:14px;font-weight:600;background:#f6f7f8ed;border-radius:4px}
.tg{position:absolute;transform:translate(-50%,-50%);padding:6px 11px 7px;font-size:15px;font-weight:700;line-height:1;white-space:nowrap;background:#f6f7f8f0;border-radius:3px;opacity:0;transition:opacity .2s}.tg em{font-style:normal;color:#0a7fae;margin-left:7px}
.nt{position:absolute;left:50%;bottom:112px;transform:translateX(-50%);text-align:center;opacity:0;transition:opacity .3s;white-space:nowrap}.nt b{display:block;font-size:30px;font-weight:800;letter-spacing:-.02em}.nt span{display:block;margin-top:5px;font-size:17px;color:#3d444d}.nt.on{opacity:1}
.cu{position:absolute;left:0;top:0;width:24px;height:24px;margin:-2px 0 0 -3px;opacity:0;transition:opacity .3s}.rg{position:absolute;width:40px;height:40px;margin:-20px 0 0 -20px;border:3px solid #0a86b8;border-radius:50%;opacity:0}
.hl{right:40px;bottom:36px;font-size:13px;line-height:1.55;color:#3d444d;text-align:right}
.ld{position:fixed;inset:0;display:grid;place-items:center;background:#e4e6e9;font:600 17px Inter,sans-serif;color:#3d444d;z-index:9;transition:opacity .4s}
.turn{position:fixed;left:0;right:0;bottom:22px;text-align:center;font:600 15px/1.4 Inter,sans-serif;color:#3d444d;display:none}@media (orientation:portrait) and (max-width:820px){.turn{display:block}}
@media (prefers-reduced-motion:reduce){.ui,.tg,.nt,.cu{transition:none}}
`;
const LIST = [['whole', 'Whole machine', DATA.parts], ...GROUPS.filter((g) => !g.id.startsWith('05')).map((g) => [g.id, g.name, g.parts, g.note])];
const MOVES = [['stand', 'Stand'], ['showcase', 'Showcase'], ['fly_idle', 'Hover'], ['fly_boost', 'Boost'], ['flight', 'Full flight']];
const JOINTS = [['Left elbow', 'Forearm_L'], ['Right elbow', 'Forearm_R'], ['Left knee', 'Shin_L'], ['Right knee', 'Shin_R'], ['Left ankle', 'Foot_L'], ['Front skirt', 'Skirt_Front_L'], ['Upper wing', 'Wing_Upper_L'], ['Side blade', 'Wing_Side_L'], ['Outer blade', 'Wing_Outer_L']];
const VIEW = {
  whole: {az: 26, el: 6, d: 5.2}, '01_Head_VFin': {bone: /^Head/, az: -28, el: 6, d: 1.7}, '02_Torso_CoreReactor': {bone: /^Chest/, az: 28, el: 9, d: 2.5}, '03_Arms_Shoulders': {bone: /^(Pauldron_L|UpperArm_L|Forearm_L|Hand_L)/, az: 52, el: 7, d: 2.7},
  '04_Thruster_Wing_Backpack': {bone: /^(Wing|Backpack)/, az: 156, el: 11, d: 4.6}, '06_Waist_Skirt_Armor': {bone: /^(Pelvis|Skirt)/, az: 32, el: 8, d: 2.8}, '07_Thighs_Knee_Joints': {bone: /^Thigh/, az: 38, el: 6, d: 2.6}, '08_LowerLegs_Ankle_Feet': {bone: /^(Shin|Foot|Toe)/, az: 40, el: 7, d: 3.0},
};
const TAGS = [['01', /^Head/], ['02', /^Chest/], ['03', /^Forearm_L/], ['04', /^Wing_Upper_L/], ['06', /^Skirt_Front/], ['07', /^Thigh_L/], ['08', /^Shin_L/]];
// the tour: [seconds, what the cursor does]
const TOUR = [[0, ['view', 'whole'], ['move', 'stand']], [2.6, ['slide', 1, 2.4]], [6.6, ['view', '01_Head_VFin']], [10, ['view', '02_Torso_CoreReactor']], [13.4, ['view', '03_Arms_Shoulders']], [16.8, ['view', '04_Thruster_Wing_Backpack']], [20.4, ['view', '08_LowerLegs_Ankle_Feet']], [23.8, ['view', 'whole']], [25.4, ['slide', 0, 1.7]], [28.2, ['move', 'fly_idle']], [32.4, ['move', 'fly_boost']], [36.2, ['move', 'fly_idle']], [39.6, ['move', 'stand']]];
const TOUR_END = 43;

export async function runLive(glb) {
  const style = document.createElement('style'); style.textContent = CSS; document.head.appendChild(style);
  document.title = 'Phantom, taken apart';
  const app = document.getElementById('app');
  const load = document.createElement('div'); load.className = 'ld'; load.textContent = 'Loading 726 parts'; document.body.appendChild(load);
  await new Promise((r) => setTimeout(r, 30));
  const canvas = document.createElement('canvas'); canvas.id = 'gl'; canvas.tabIndex = 0; canvas.setAttribute('aria-label', 'Phantom 3D model. Drag to turn, scroll to zoom.'); app.appendChild(canvas);
  const st = await createStage({canvas, glb});
  const S = st.S;
  const ui = document.createElement('div'); ui.className = 'ui'; app.appendChild(ui);
  ui.innerHTML = `
  <div class="pn hd" style="left:40px;top:34px"><h1>Phantom</h1><p>1.82 m tall at 1:10 scale<br>${nf(DATA.parts)} parts, ${DATA.bones} bones, ${nf(DATA.tris)} triangles</p></div>
  <div class="pn ls" style="left:40px;top:160px" role="group" aria-label="Assemblies">${LIST.map(([id, n, c]) => `<button data-view="${id}">${n}<span>${c}</span></button>`).join('')}</div>
  <div class="pn jt" style="right:40px;top:34px"><h2>Joints, live</h2>${JOINTS.map(([n, b]) => { const [lo, hi] = DATA.limits[b]; return `<div class="jr" data-j="${b}" title="${n}: ${lo}° to ${hi}°">${n}<div class="jb"><u style="left:${(-lo / (hi - lo)) * 100}%"></u><i></i></div><b></b></div>`; }).join('')}</div>
  <div class="pn dk"><div class="sg" role="group" aria-label="Motion">${MOVES.map(([id, n]) => `<button data-move="${id}">${n}</button>`).join('')}</div><label class="sl">Take apart<input type="range" min="0" max="100" value="0" step="0.5"></label></div>
  <div class="pn tour"><button></button></div><div class="nt"><b></b><span></span></div><div class="pn hl">Drag to turn, scroll to zoom<br>Space pauses, H hides the panels</div>`;
  const $ = (q) => ui.querySelector(q); const $$ = (q) => [...ui.querySelectorAll(q)];
  const G = Object.fromEntries(GROUPS.map((g) => [g.id.slice(0, 2), g]));
  const tags = TAGS.map(([id, test]) => { const d = document.createElement('div'); d.className = 'tg'; d.innerHTML = `${G[id].name}<em>${G[id].parts}</em>`; ui.appendChild(d); return {d, test}; });
  const ring = document.createElement('div'); ring.className = 'rg'; ui.appendChild(ring);
  const cur = document.createElement('div'); cur.className = 'cu'; cur.innerHTML = '<svg viewBox="0 0 24 24" width="28" height="28"><path d="M4 2l15 11.2-6.6.9L9 20.4z" fill="#101317" stroke="#fff" stroke-width="1.6"/></svg>'; ui.appendChild(cur);
  const turn = document.createElement('div'); turn.className = 'turn'; turn.textContent = 'Turn your phone sideways for the full page'; document.body.appendChild(turn);
  const range = $('input'); const tourBtn = $('.tour button'); const note = $('.nt');

  // ---------- quality steps down by itself on slower machines
  const TIERS = [{samples: 4, ao: true, shadow: 2048, pr: 2}, {samples: 4, ao: false, shadow: 1024, pr: 1.5}, {samples: 2, ao: false, shadow: 512, pr: 1}];
  let tier = matchMedia('(pointer: coarse)').matches ? 2 : 0; let scale = 1;
  const fit = () => { scale = Math.min(innerWidth / W, innerHeight / H); app.style.transform = `translate(${(innerWidth - W * scale) / 2}px,${(innerHeight - H * scale) / 2}px) scale(${scale})`;
    // the picture fills the window, the panels keep their 16:9 layout
    const w = innerWidth / scale; const h = innerHeight / scale; canvas.style.cssText = `left:${(W - w) / 2}px;top:${(H - h) / 2}px;width:${w}px;height:${h}px`; st.resize(w, h, clamp((devicePixelRatio || 1) * scale, 0.6, TIERS[tier].pr)); };
  const applyTier = () => { st.setQuality(TIERS[tier]); fit(); };
  applyTier(); addEventListener('resize', fit);

  // ---------- state
  let T = 0; let paused = false; let apart = 0; let apartTo = 0; let view = 'whole'; let viewAt = 0; let dist = 0; let air = 0; let speed = 0; let thrust = 0; let ghost = 0; let ghostOf = null;
  let layers = [{id: 'stand', t: 0, w: 1}]; const off = {az: 0, el: 0, k: 1}; let cam = null; let lastInput = -99;
  const setView = (v) => { view = v; viewAt = T; Object.assign(off, {az: 0, el: 0, k: 1}); $$('[data-view]').forEach((b) => { b.classList.toggle('on', b.dataset.view === v); b.setAttribute('aria-pressed', b.dataset.view === v); }); const l = LIST.find((x) => x[0] === v); note.classList.toggle('on', v !== 'whole'); if (v !== 'whole') { note.children[0].textContent = l[1]; note.children[1].textContent = `${l[2]} parts. ${l[3]}`; } };
  const setMove = (m) => { if (layers[layers.length - 1].id !== m) layers.push({id: m, t: 0, w: 0}); $$('[data-move]').forEach((b) => { b.classList.toggle('on', b.dataset.move === m); b.setAttribute('aria-pressed', b.dataset.move === m); }); if (m !== 'stand') { apartTo = 0; if (m.startsWith('fl') && view !== 'whole') setView('whole'); } };
  const setApart = (k) => { apartTo = k; if (k > 0.01 && layers[layers.length - 1].id !== 'stand') setMove('stand'); };

  // ---------- the tour presses the same buttons a visitor would
  const AP = {on: true, t0: 0, i: 0, slide: null}; const cp = {x: 800, y: 560, fx: 800, fy: 560, tx: 800, ty: 560, t0: 0, t1: 1, press: -9};
  const spot = (el, k = 0.5) => { const r = el.getBoundingClientRect(); const a = app.getBoundingClientRect(); return [(r.left + r.width * k - a.left) / scale, (r.top + r.height / 2 - a.top) / scale]; };
  const target = (a) => a[0] === 'slide' ? spot(range, 0.04 + 0.92 * apart) : spot($(a[0] === 'view' ? `[data-view="${a[1]}"]` : `[data-move="${a[1]}"]`));
  const goto = (p, at, dur) => Object.assign(cp, {fx: cp.x, fy: cp.y, tx: p[0], ty: p[1], t0: at, t1: at + dur});
  const startTour = () => { Object.assign(AP, {on: true, t0: T, i: 0, slide: null}); paused = false; setApart(0); };
  const takeOver = () => { lastInput = T; if (AP.on) { AP.on = false; AP.slide = null; apartTo = apart; } };
  const tour = () => {
    const c = T - AP.t0; if (c > TOUR_END) { startTour(); return; }
    const next = TOUR[AP.i];
    if (next && next[0] > 0 && !next.aimed && c > next[0] - 0.75) { next.aimed = AP.t0; goto(target(next[1]), T, 0.65); }
    if (next && c >= next[0]) { for (const a of next.slice(1)) { if (a[0] === 'view') setView(a[1]); else if (a[0] === 'move') setMove(a[1]); else AP.slide = {from: apart, to: a[1], t0: T, d: a[2]}; } if (next[0] > 0) cp.press = T; delete next.aimed; AP.i++; }
    if (AP.slide) { const k = ss(0, 1, (T - AP.slide.t0) / AP.slide.d); setApart(AP.slide.from + (AP.slide.to - AP.slide.from) * k); apart = apartTo; const p = spot(range, 0.04 + 0.92 * apart); Object.assign(cp, {x: p[0], y: p[1], fx: p[0], fy: p[1], tx: p[0], ty: p[1]}); if (k >= 1) AP.slide = null; }
    else { const k = smoother((T - cp.t0) / (cp.t1 - cp.t0)); cp.x = cp.fx + (cp.tx - cp.fx) * k; cp.y = cp.fy + (cp.ty - cp.fy) * k; }
  };

  // ---------- input
  ui.addEventListener('click', (e) => { const b = e.target.closest('button'); if (!b) return; if (b === tourBtn) { lastInput = T; if (AP.on) takeOver(); else startTour(); return; } takeOver(); if (b.dataset.view) setView(b.dataset.view); if (b.dataset.move) setMove(b.dataset.move); });
  range.addEventListener('input', () => { takeOver(); setApart(range.value / 100); });
  range.addEventListener('pointerdown', takeOver);
  let drag = null; const pts = new Map(); let pinch = 0;
  canvas.addEventListener('pointerdown', (e) => { takeOver(); pts.set(e.pointerId, e); drag = {x: e.clientX, y: e.clientY}; canvas.setPointerCapture(e.pointerId); canvas.classList.add('drag'); pinch = 0; });
  canvas.addEventListener('pointermove', (e) => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, e); lastInput = T;
    if (pts.size === 2) { const [a, b] = [...pts.values()]; const d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (pinch) off.k = clamp(off.k * pinch / d, 0.3, 2.2); pinch = d; return; }
    off.az -= ((e.clientX - drag.x) / scale) * 0.32; off.el = clamp(off.el + ((e.clientY - drag.y) / scale) * 0.2, -25, 70); drag = {x: e.clientX, y: e.clientY}; });
  const up = (e) => { pts.delete(e.pointerId); pinch = 0; if (!pts.size) canvas.classList.remove('drag'); };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); takeOver(); off.k = clamp(off.k * Math.exp(e.deltaY * 0.0011), 0.3, 2.2); }, {passive: false});
  addEventListener('keydown', (e) => { if (e.altKey || e.ctrlKey || e.metaKey) return; const k = e.key.toLowerCase(); if (k === 'h') { ui.classList.toggle('off'); lastInput = T; } else if (k === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); takeOver(); paused = !paused; } else if (e.target === canvas && k.startsWith('arrow')) { takeOver(); off.az += k === 'arrowleft' ? 8 : k === 'arrowright' ? -8 : 0; off.el = clamp(off.el + (k === 'arrowup' ? 5 : k === 'arrowdown' ? -5 : 0), -25, 70); e.preventDefault(); } });

  // ---------- one frame
  const v = new THREE.Vector3(); const a3 = new THREE.Vector3(); const jr = Object.fromEntries($$('[data-j]').map((d) => [d.dataset.j, {i: d.querySelector('i'), b: d.querySelector('b')}]));
  const ease = (x, to, rate, dt) => x + (to - x) * (1 - Math.exp(-rate * dt));
  let n = 0;
  const step = (dt) => {
    T += dt;
    if (AP.on) tour(); else if (T - lastInput > IDLE) startTour();
    const run = paused ? 0 : dt;
    apart = AP.slide ? apart : ease(apart, apartTo, 7, dt);
    const top = layers[layers.length - 1];
    for (const l of layers) { const len = l.id === 'stand' ? S.length('idle') : S.length(l.id); l.t = (l.t + run * (apart > 0.02 ? 0 : 1)) % len; l.w = l === top ? Math.min(1, l.w + dt / 0.8) : l.w; }
    if (top.w >= 1) layers = [top];
    const clips = []; let left = 1;
    for (let i = layers.length - 1; i >= 0 && left > 0.001; i--) { const l = layers[i]; const w = left * (i === 0 ? 1 : smoother(l.w)); clips.push([l.id === 'stand' ? 'idle' : l.id, l.t, w]); left -= w; }
    // how airborne, how fast: from the motion that is on
    const f = top.t * FPS; const fast = top.id === 'fly_boost' ? 1 : top.id === 'flight' ? ss(128, 156, f) * (1 - ss(278, 306, f)) : 0; const up_ = top.id === 'fly_idle' || top.id === 'fly_boost' ? 1 : top.id === 'flight' ? ss(30, 60, f) * (1 - ss(340, 372, f)) : 0;
    air = ease(air, up_, 2.6, dt); speed = ease(speed, fast, 3, dt); thrust = ease(thrust, up_ * (0.5 + 0.5 * fast), 5, dt); dist += (1.2 * air + 15 * speed) * run;
    const solo = view !== 'whole'; if (solo) ghostOf = [view]; ghost = ease(ghost, solo ? (AP.on || apart > 0.3 ? 0.93 : 0.8) : 0, 6, dt);
    st.pose({clips, limb: ss(0, 0.62, apart), armor: 0.75 * ss(0.5, 1, apart), glow: 0.9 + 0.1 * Math.sin(T * 2.2), thrust: thrust * (1 + 0.08 * Math.sin(T * 9)), time: T, air, speed, dist, focus: ghost > 0.01 ? ghostOf : null, ghostK: ghost});
    // camera: aim at what is shown, follow it in the air
    const V = VIEW[view]; const spin = AP.on && !solo ? 5 * Math.sin((T - viewAt) * 0.35) : AP.on ? 6 * Math.min(1, (T - viewAt) / 3.4) : 0; const L = ss(0, 0.62, apart); let to;
    if (V.bone) { S.centre((p) => V.bone.test(p.bone), v); to = {tx: v.x, ty: v.y - 0.05 * V.d, tz: v.z, az: V.az + spin, el: V.el, d: V.d * (1 + 0.3 * L)}; }
    else { S.node.Pelvis.getWorldPosition(v); S.node.Chest.getWorldPosition(a3); a3.lerp(v, 0.55); const fl = air; to = {tx: 0, ty: (0.86 + 0.44 * L) * (1 - fl) + (a3.y - 0.16) * fl, tz: a3.z * fl, az: V.az + spin - 60 * speed, el: V.el + 5 * speed, d: V.d + 3.1 * L + 0.7 * fl + 0.4 * speed}; }
    to.az += off.az; to.el = clamp(to.el + off.el, -12, 80); to.d *= off.k;
    if (!cam) cam = {...to}; const r = drag && pts.size ? 14 : 3.4;
    for (const k of ['tx', 'ty', 'tz', 'el', 'd', 'az']) cam[k] = ease(cam[k], to[k], k === 'az' || k === 'el' ? r : 3.6, dt);
    st.draw({...cam, sy: -26});
    // readouts
    if (n++ % 2 === 0) {
      for (const [, b] of JOINTS) { const [lo, hi] = DATA.limits[b]; const d = S.angle(b); jr[b].i.style.left = `${clamp((d - lo) / (hi - lo)) * 100}%`; jr[b].b.textContent = `${Math.round(d) || 0}°`; }
      range.value = apart * 100; range.style.setProperty('--p', `${apart * 100}%`);
      const label = AP.on ? 'Touring. Click to take over' : 'Play the tour'; if (tourBtn.textContent !== label) tourBtn.textContent = label;
    }
    const show = !solo && apart > 0.55 && ghost < 0.2; const x0 = (W - st.size.w) / 2; const y0 = (H - st.size.h) / 2;
    for (const g of tags) { g.d.style.opacity = show ? 1 : 0; if (show) { const [x, y] = st.project(S.centre((p) => g.test.test(p.bone), v)); const sx = x + x0 < W / 2 - 30 ? -1 : 1; g.d.style.left = `${x + x0 + sx * (58 + g.d.offsetWidth / 2)}px`; g.d.style.top = `${y + y0}px`; } }
    cur.style.opacity = AP.on ? 1 : 0; cur.style.transform = `translate(${cp.x}px,${cp.y}px) scale(${T - cp.press < 0.14 ? 0.86 : 1})`; const q = clamp((T - cp.press) / 0.5); ring.style.opacity = AP.on ? (1 - q) * 0.9 : 0; ring.style.left = `${cp.x}px`; ring.style.top = `${cp.y}px`; ring.style.transform = `scale(${0.4 + 0.9 * q})`;
  };
  setView('whole'); setMove('stand'); step(0.001);
  await warmComposer(st.renderer, st.composer, st.scene, st.camera).catch(() => {});
  step(0.001); load.style.opacity = 0; setTimeout(() => load.remove(), 450);
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) takeOver();
  window.PHANTOM = {step, setView, setMove, setApart, takeOver, st, get state() { return {T, view, apart, tour: AP.on, moves: layers.map((l) => l.id), tier}; }};
  let last = performance.now(); const perf = {t: 0, n: 0, slow: 0, age: 0};
  const loop = (now) => {
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000)); last = now;
    if (!window.__HOLD) step(dt);
    perf.age += dt;
    if (tier < TIERS.length - 1 && perf.age > 1) { perf.t += dt; perf.n++; if (perf.t >= 0.7) { perf.slow = perf.t / perf.n > 0.026 ? perf.slow + 1 : 0; perf.t = perf.n = 0; if (perf.slow >= 2) { tier++; applyTier(); perf.slow = 0; perf.age = 0; } } }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
}
