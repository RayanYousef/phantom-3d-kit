// The showcase film, 4:5. Everything on screen is a pure function of t; numbers come from the model file.
import * as THREE from 'three';
import {runSim} from 'teardown-kit/runtime.js';
import TL from '../phantom-film/timeline.json';
import {DATA, FPS, GROUPS, nf} from './phantom.js';
import {createStage} from './stage.js';

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smoother = (x) => { const u = clamp(x); return u * u * u * (u * (u * 6 - 15) + 10); };
export const ss = (a, b, t) => smoother((t - a) / (b - a));
const lerp = (a, b, k) => a + (b - a) * k;
const out3 = (x) => 1 - (1 - clamp(x)) ** 3;

// ------------------------------------------------------------ what the machine does
export const limbAt = (t) => ss(TL.apart, TL.apart + 1.9, t) * (1 - ss(TL.join, TL.join + 1.15, t));
export const armorAt = (t) => 0.55 * ss(TL.core - 0.3, TL.core + 1.3, t) * (1 - ss(TL.arm - 0.4, TL.arm + 0.7, t)) + 0.55 * ss(TL.arm, TL.arm + 1.4, t) * (1 - ss(TL.wing - 0.5, TL.wing + 0.6, t)) + 0.7 * ss(TL.leg - 0.1, TL.leg + 1.5, t) * (1 - ss(TL.join - 0.05, TL.join + 0.85, t));
const F0 = 12; // the flight clip starts here, in clip frames
export const flightFrame = (t) => clamp(F0 + (t - TL.fly) * FPS * TL.rate, 1, 397);
const at = (frame) => TL.fly + (frame - F0) / (FPS * TL.rate);
export const speedAt = (t) => { const f = flightFrame(t); return ss(128, 156, f) * (1 - ss(278, 306, f)); };
export const airAt = (t) => ss(TL.fly + 0.9, TL.fly + 2.6, t) * (1 - ss(at(330), at(368), t));
const DIST = [0];
const DT = 1 / 120;
for (let t = 0; t < TL.duration + 1; t += DT) DIST.push(DIST[DIST.length - 1] + (1.2 * airAt(t) + 15 * speedAt(t)) * DT);
const distAt = (t) => { const u = clamp(t / DT, 0, DIST.length - 2); const i = Math.floor(u); return lerp(DIST[i], DIST[i + 1], u - i); };
const FOCUS = [[TL.head, TL.core, ['01_Head_VFin']], [TL.core, TL.arm, ['02_Torso_CoreReactor']], [TL.arm, TL.wing, ['03_Arms_Shoulders']], [TL.wing, TL.leg, ['04_Thruster_Wing_Backpack']], [TL.leg, TL.frame, ['07_Thighs_Knee_Joints', '08_LowerLegs_Ankle_Feet']]];
const focusAt = (t) => { const f = FOCUS.find(([a, b]) => t >= a && t < b); return f ? {focus: f[2], ghostK: 0.93 * ss(f[0] + 0.25, f[0] + 0.95, t) * (1 - ss(f[1] - 0.4, f[1], t))} : {}; };
export function stateAt(t) {
  const limb = limbAt(t);
  const f = flightFrame(t);
  // opening: the wings spread out of the showcase clip, then rest for the teardown
  const open = 1 - ss(TL.apart - 0.5, TL.apart + 0.9, t);
  const end = ss(TL.end - 0.5, TL.end + 1.0, t);
  const flying = t >= at(1); // from the clip's standing first frame, so the pose never snaps
  const clips = flying ? [['flight', f / FPS, 1 - end + 1e-4], ['showcase', lerp(44, 62, ss(TL.end - 0.5, TL.end + 1.6, t)) / FPS, end]] : [['showcase', lerp(26, 60, ss(0, 2.6, t)) / FPS, open + 1e-4], ['idle', 0, 1 - open]];
  const lift = ss(26, 40, f) * (1 - ss(356, 374, f)) * (flying ? 1 : 0);
  return {clips: clips.filter((c) => c[2] > 0.0005), limb, armor: armorAt(t), glow: 0.85 + 0.15 * Math.sin(t * 2.4) * (1 - limb), thrust: lift * (0.5 + 0.5 * speedAt(t) + 0.12 * Math.sin(t * 9)), time: t, air: flying ? airAt(t) : 0, speed: speedAt(t), dist: distAt(t), ...focusAt(t)};
}

// ------------------------------------------------------------ cameras: u is seconds since the view came on
const VIEW = {
  open: (u) => { const k = smoother(u / 4.4); return {tx: 0, ty: lerp(1.24, 0.98, k), tz: 0, az: lerp(-30, 24, k), el: lerp(3, 7, k), d: lerp(4.2, 5.4, k), sy: 95}; },
  apart: (u) => ({tx: 0, ty: 1.34, tz: 0, az: 24 - 3.2 * u, el: 7, d: 7.9, sy: 95}),
  head: (u) => ({bone: /^Head/, az: -36 + 13 * u, el: 5, d: 1.75, dy: 0.02, sy: -110}),
  core: (u) => ({bone: /^Chest/, az: 36 - 9 * u, el: 8, d: 2.7, dy: 0, sy: -130}),
  arm: (u) => ({bone: /^(UpperArm_L|Forearm_L|Hand_L|Pauldron_L)/, az: 60 - 14 * u, el: 6, d: 2.9, dy: -0.08, sy: -130}),
  wing: (u) => ({bone: /^(Wing|Backpack)/, az: 150 + 11 * u, el: 10, d: 5.7, dy: -0.02, sy: -130}),
  leg: (u) => ({bone: /^(Shin_L|Foot_L|Thigh_L)/, az: 48 - 12 * u, el: 5, d: 3.6, dy: 0.02, sy: -130}),
  all: (u) => ({tx: 0, ty: 1.34, tz: 0, az: 20 + 7 * u, el: 7, d: 7.9, sy: 95}),
  join: (u) => ({tx: 0, ty: 0.94, tz: 0, az: 34 - 6 * u, el: 4, d: 5.9, sy: 85}),
  fly: (u) => { const k = smoother(u / 5.6); return {follow: 1, az: lerp(28, -34, k), el: lerp(2, -3, k), d: lerp(6.0, 6.5, k), low: lerp(-0.2, -0.18, k), sy: 70}; },
  boost: (u) => { const k = smoother(u / 5.2); return {follow: 1, az: lerp(-34, -66, k), el: lerp(-3, 12, k), d: lerp(6.5, 6.6, k), low: lerp(-0.18, 0, smoother(u / 2)), sy: 70, roll: 7 * Math.sin(Math.PI * k)}; },
  brake: (u) => { const k = smoother(u / 4.4); return {follow: 1, az: lerp(-66, 18, k), el: lerp(12, 3, k), d: lerp(6.6, 6.3, k), low: -0.2 * smoother(u / 1.3), sy: 70}; },
  end: (u) => ({tx: 0, ty: 0.95, tz: 0, az: 18 - 4 * u, el: 4, d: 6.2 - 0.05 * u, sy: -115}),
};
const CUTS = [['open', 0, 0], ['apart', TL.apart, 2.0], ['head', TL.head, 1.0], ['core', TL.core, 1.0], ['arm', TL.arm, 1.1], ['wing', TL.wing, 1.4], ['leg', TL.leg, 1.4], ['all', TL.frame, 1.3], ['join', TL.join, 1.2], ['fly', TL.fly, 1.2], ['boost', at(132), 0.9], ['brake', at(268), 0.9], ['end', TL.end, 1.4]];
const tmp = new THREE.Vector3();
function resolve(v, S) {
  if (v.bone) { S.centre((p) => v.bone.test(p.bone), tmp); return {...v, tx: tmp.x, ty: tmp.y + (v.dy ?? 0), tz: tmp.z}; }
  if (v.follow) { S.node.Pelvis.getWorldPosition(tmp); const a = tmp.clone(); S.node.Chest.getWorldPosition(tmp); tmp.lerp(a, 0.55); return {...v, tx: tmp.x * 0.5, ty: tmp.y + (v.low ?? 0), tz: tmp.z}; }
  return v;
}
export function camAt(t, S) {
  let i = 0;
  while (i < CUTS.length - 1 && CUTS[i + 1][1] <= t) i++;
  const get = (k, u) => resolve(VIEW[CUTS[k][0]](u), S);
  const [, t0, dur] = CUTS[i];
  const cur = get(i, t - t0);
  if (!i || t > t0 + dur) return cur;
  const prev = get(i - 1, t - CUTS[i - 1][1]);
  const k = ss(t0, t0 + dur, t);
  const c = {};
  for (const n of ['tx', 'ty', 'tz', 'el', 'd']) c[n] = lerp(prev[n], cur[n], k);
  for (const n of ['sx', 'sy', 'roll']) c[n] = lerp(prev[n] ?? 0, cur[n] ?? 0, k);
  const da = ((((cur.az - prev.az + 180) % 360) + 360) % 360) - 180;
  c.az = prev.az + da * k;
  c.d += 0.35 * Math.sin(Math.PI * k) * Math.min(1, Math.abs(da) / 90);
  return c;
}

// ------------------------------------------------------------ words
const G = Object.fromEntries(GROUPS.map((g) => [g.id.slice(0, 2), g]));
const lim = (b) => `${DATA.limits[b][0]}–${DATA.limits[b][1]}°`;
const BLOCKS = [
  [-1, TL.apart - 0.25, 'title', 'PHANTOM', `${nf(DATA.parts)} parts. ${DATA.bones} bones. One machine.`],
  [TL.apart + 0.3, TL.head - 0.15, 'cap', 'Let’s take it apart', `${nf(DATA.parts)} separate parts in 8 assemblies`],
  [TL.head + 0.45, TL.core - 0.15, 'part', G['01'].name, G['01'].note, G['01']],
  [TL.core + 0.45, TL.arm - 0.15, 'part', G['02'].name, G['02'].note, G['02']],
  [TL.arm + 0.5, TL.wing - 0.15, 'part', G['03'].name, `Elbow bends ${lim('Forearm_L')}, 15 joints per hand`, G['03']],
  [TL.wing + 0.6, TL.leg - 0.15, 'part', G['04'].name, G['04'].note, G['04']],
  [TL.leg + 0.6, TL.frame - 0.15, 'part', 'Legs & feet', `Knee bends ${lim('Shin_L')}, calf thrusters`, {parts: G['07'].parts + G['08'].parts}],
  [TL.frame + 0.5, TL.join - 0.1, 'cap', 'Armor off, frame out', `${nf(DATA.tris)} triangles, every plate with real thickness`],
  [TL.join + 0.25, TL.fly - 0.1, 'cap', 'Back together', 'Every plate returns to its hinge'],
  [TL.fly + 0.15, at(56), 'cap', 'Take-off', 'Knees load, wings open'],
  [at(60), at(124), 'cap', 'Hover', 'Idle in the air'],
  [at(136), at(196), 'cap', 'Boost', 'Wings swept, legs back'],
  [at(200), at(262), 'cap', 'Barrel roll', 'A full 360° around its own axis'],
  [at(284), at(352), 'cap', 'Back to hover', 'Then down to land'],
  [TL.end + 0.4, 99, 'end', 'PHANTOM', 'Modeled, textured, rigged and animated from code'],
];
const CSS = `
#app{background:#e6e8eb}
.ob{position:absolute;inset:0;font-family:Inter,sans-serif;color:#101317;pointer-events:none;overflow:hidden}
.ob-scrim{position:absolute;left:0;right:0;opacity:0}
.ob-top{top:0;height:330px;background:linear-gradient(#f1f2f4 35%,#f1f2f400)}
.ob-low{bottom:0;height:430px;background:linear-gradient(#e4e6ea00,#e9ebee 58%)}
.ob-b{position:absolute;left:68px;right:68px;opacity:0;text-align:left}
.ob-b h1{margin:0;font-weight:800;letter-spacing:-.024em;line-height:1;font-size:84px}
.ob-b p{margin:14px 0 0;font-weight:500;color:#3d444d;line-height:1.28;font-size:40px;text-wrap:balance}
.ob-title{top:62px}.ob-title h1{font-size:110px;white-space:nowrap}.ob-title p{font-size:43px}
.ob-cap{top:62px}
.ob-part{bottom:70px}.ob-part h1{font-size:76px}.ob-part p{max-width:720px}
.ob-num{position:absolute;right:0;bottom:0;text-align:right;font-weight:800;font-size:112px;letter-spacing:-.04em;line-height:.84;color:#0a86b8;font-variant-numeric:tabular-nums}
.ob-num i{font-style:normal}.ob-num span{display:block;font-size:36px;letter-spacing:0;font-weight:600;color:#3d444d;margin-top:16px}
.ob-end{bottom:66px}.ob-end h1{font-size:110px;white-space:nowrap}.ob-end p{font-size:42px}
.ob-tag{position:absolute;font-weight:700;font-size:35px;line-height:1;white-space:nowrap;opacity:0;padding:11px 18px 12px;background:rgba(246,247,249,.94);border-radius:4px}
.ob-tag em{font-style:normal;color:#0a86b8;margin-left:13px;font-variant-numeric:tabular-nums}
.ob-tag:before{content:'';position:absolute;top:50%;height:3px;width:var(--w);background:#101317;opacity:.7}
.ob-tag.r:before{right:100%}.ob-tag.l:before{left:100%}
`;
// labels for the wide, taken-apart view: assembly, side of the frame, which bones they point at
const TAGS = [['01', 'r', /^Head/], ['04', 'l', /^Wing_Outer_R/], ['02', 'r', /^Chest/], ['03', 'l', /^Forearm_R/], ['06', 'r', /^Skirt_Side_L/], ['07', 'l', /^Thigh_R/], ['08', 'r', /^Foot_L/]];
const TAG_Y = {'01': 262, '04': 372, '02': 470, '03': 640, '06': 760, '07': 900, '08': 1120};

export function run(glb) {
  runSim({duration: TL.duration, fps: 60, theme: 'light', hud: {enabled: false, title: 'Phantom', subtitle: ''}, director: {enabled: false}, watermark: ''}, async ({canvas, capture}) => {
    const st = await createStage({canvas, glb});
    const style = document.createElement('style'); style.textContent = CSS; document.head.appendChild(style);
    const ov = document.createElement('div'); ov.className = 'ob'; canvas.parentElement.appendChild(ov);
    const W = 1080; const H = 1350;
    const scrim = ['top', 'low'].map((k) => { const d = document.createElement('div'); d.className = `ob-scrim ob-${k}`; ov.appendChild(d); return d; });
    const els = BLOCKS.map(([a, b, kind, h, p, g]) => { const d = document.createElement('div'); d.className = `ob-b ob-${kind}`; d.innerHTML = `<h1>${h}</h1><p>${p}</p>${g ? `<div class="ob-num"><i>0</i><span>parts</span></div>` : ''}`; ov.appendChild(d); return {a, b, kind, d, n: g?.parts, num: d.querySelector('i')}; });
    const tags = TAGS.map(([id, side, test]) => { const d = document.createElement('div'); d.className = `ob-tag ${side}`; d.innerHTML = `${G[id].name}<em>${G[id].parts}</em>`; ov.appendChild(d); return {id, side, test, d}; });
    const fit = () => { const k = Math.min(innerWidth / W, innerHeight / H); ov.style.width = `${W}px`; ov.style.height = `${H}px`; ov.style.inset = 'auto'; ov.style.transformOrigin = '0 0'; const x = (innerWidth - W * k) / 2; const y = (innerHeight - H * k) / 2; ov.style.left = `${x}px`; ov.style.top = `${y}px`; ov.style.transform = `scale(${k})`; canvas.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${W * k}px;height:${H * k}px`; st.resize(W, H, k * (window.devicePixelRatio || 1)); };
    fit();
    return {
      resize: fit,
      render(t) {
        st.pose(stateAt(t));
        st.draw(camAt(t, st.S));
        const sc = [0, 0];
        for (const e of els) {
          const i = out3((t - e.a) / 0.55); const o = 1 - clamp((e.b - t) / 0.25);
          const on = t >= e.a && t < e.b;
          e.d.style.opacity = on ? i * (1 - o) : 0;
          if (on) { const q = e.kind === 'part' || e.kind === 'end' ? 1 : 0; sc[q] = Math.max(sc[q], i * (1 - o)); }
          e.d.style.transform = `translateY(${(1 - i) * 26 - o * 14}px)`;
          if (e.n) e.num.textContent = Math.round(e.n * out3((t - e.a) / 0.8));
        }
        scrim[0].style.opacity = sc[0] * 0.9 * (1 - airAt(t)); scrim[1].style.opacity = sc[1];
        const T0 = TL.apart + 1.5; const show = clamp((t - T0) / 0.4) * (1 - clamp((t - TL.head + 0.15) / 0.3));
        tags.forEach((g, i) => {
          const k = out3((t - T0 - 0.09 * i) / 0.45) * show;
          g.d.style.opacity = k;
          if (k <= 0) return;
          const [x] = st.project(st.S.centre((p) => g.test.test(p.bone), tmp));
          const w = g.d.offsetWidth; const left = g.side === 'r' ? W - 40 - w : 40; const gap = g.side === 'r' ? left - x : x - (left + w);
          g.d.style.left = `${left}px`; g.d.style.top = `${TAG_Y[g.id]}px`; g.d.style.setProperty('--w', `${Math.max(0, Math.min(gap, 330)) * k}px`);
        });
        return {};
      },
    };
  });
}
