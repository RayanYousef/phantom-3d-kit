// Expands the tracing helpers into plain Sculta operations.
//   SYM[(u,v),...]            right half of a centered outline; the left half is added
//   SLAB(poly, z0, z1)        plain extrusion, height towards the viewer
//   PL(poly, t, w=2, o)       plate of thickness t with a front edge chamfer w; o grows the outline (1.3 px for thick parts,
//                             because the traced line runs inside the dark border)
//   cutp(m, u, v, h, a, b)    keep what lies below the plane through (u,v,h) with slopes a, b
//   ridge(m, u1,v1,u2,v2,h,s) roof along a line, falling by s on both sides; keel(m,h,s): along the center line
//   F(m, u, v, y, a=0, b=0)   place in front view at depth y (m) at (u,v), tilted by slopes a, b (sheared, so the outline stays)
//                             the outline is matched at the plate's front face, so thick parts line up too
//   B(...)                    the same from the back view, with the fitted back camera
//   SP(poly(y,z), x0, x1)     solid from a side outline in metres, for intersect()
//   RING(x0, x1, f, b, q)     rounded 48-point section for lofts; q 0 = ellipse, 1 = square with round corners
//   @rear a_L b_L : ym        rear copies of front plates, mirrored through the depth plane ym at each part's anchor
export const CAM = { f: 8558.12, d: 8, h: 0.934 };
export const BACK = { f: 26255, d: 25, h: 0.940 };
let depth = 0;                 // thickness of the plate being placed, in pixels
const K0 = CAM.d / CAM.f;
function grow(p, o) {          // move every edge of a traced outline outwards by o pixels
  if (!o) return p;
  const q = [...p.matchAll(/\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)/g)].map(m => [+m[1], +m[2]]);
  let area = 0; q.forEach(([x, y], i) => { const [a, b] = q[(i + 1) % q.length]; area += x * b - a * y; });
  const s = area > 0 ? 1 : -1, N = q.length;
  const nrm = i => { const [x, y] = q[i], [a, b] = q[(i + 1) % N], L = Math.hypot(a - x, b - y) || 1; return [s * (b - y) / L, -s * (a - x) / L]; };
  return '[' + q.map(([x, y], i) => {
    const m = nrm((i + N - 1) % N), k = nrm(i), c = 1 + m[0] * k[0] + m[1] * k[1], f = o / Math.max(0.5, c);
    return `(${n(x + (m[0] + k[0]) * f)},${n(y + (m[1] + k[1]) * f)})`;
  }).join(',') + ']';
}
const n = x => { const s = (+x).toFixed(7).replace(/\.?0+$/, ''); return s === '-0' || s === '' ? '0' : s; };
const D = 180 / Math.PI;

function shear(u, v, a, b) {
  const t = Math.hypot(a, b);
  if (t < 1e-6) return '';
  const p = Math.atan2(b, a) * D, bt = 0.5 * Math.atan2(2 * t, t * t);
  const s = Math.sqrt(1 + t * t / 2 + t * Math.sqrt(1 + t * t / 4));
  const al = Math.atan2(t * Math.cos(bt) + Math.sin(bt), Math.cos(bt));
  return ` | move(${n(-u)},${n(-v)},0) | rot(0,0,${n(-p)}) | rot(0,${n(bt * D)},0) | scale(${n(s)},1,${n(1 / s)}) | rot(0,${n(-al * D)},0) | rot(0,0,${n(p)}) | move(${n(u)},${n(v)},0)`;
}
const plane = (u, v, h, a, b) => { const L = Math.hypot(a, b, 1); return ` | bisect(normal=(${n(-a / L)},${n(-b / L)},${n(1 / L)}), offset=${n((h - a * u - b * v) / L)})`; };
const roof = (m, u1, v1, u2, v2, h, s) => {
  const L = Math.hypot(u2 - u1, v2 - v1), x = -(v2 - v1) / L, y = (u2 - u1) / L;
  return m + plane(u1, v1, h, -s * x, -s * y) + plane(u1, v1, h, s * x, s * y);
};
const place = (m, u, v, y, a, b, k, side, h) =>
  `${m}${shear(+u, +v, +a, +b)} | move(-864,-1152,0) | rot(90,0,0) | scale(${n(k)},${n(side < 0 ? K0 : -K0)},${n(-k)}) | move(0,${n(y)},${h})`;
const OPS = {
  SLAB: (p, z0, z1) => `extrude2d(${p}, ${z0}, ${z1})`,
  PL: (p, t, w = 2, o = +t >= 20 ? 1.3 : 0) => { depth = Math.max(depth, +t); return `extrude2d(${grow(p, +o)}, 0, ${t}) | bevel(top_rim, ${w})`; },
  cutp: (m, ...q) => m + plane(...q.map(Number)),
  ridge: (m, ...q) => roof(m, ...q.map(Number)),
  keel: (m, h, s) => roof(m, 864, 400, 864, 500, +h, +s),
  F: (m, u, v, y, a = 0, b = 0) => { const k = (CAM.d + +y - depth * K0) / CAM.f; depth = 0; return place(m, u, v, y, a, b, k, -1, CAM.h); },
  B: (m, u, v, y, a = 0, b = 0) => { const k = (BACK.d - +y - depth * K0) / BACK.f; depth = 0; return place(m, u, v, y, a, b, k, 1, BACK.h); },
  R: (m, u, v, y, a = 0, b = 0, y0 = y) => { const k = (CAM.d + +y0 - depth * K0) / CAM.f; depth = 0; return place(m, u, v, y, a, b, k, 1, CAM.h); },
  SP: (p, x0, x1) => `extrude2d(${p}, ${x0}, ${x1}) | rot(90,0,0) | rot(0,0,90)`,
  RING: (x0, x1, f, b, q = 0.5) => {
    const ev = e => Function('X', `return ${e}`)(u => (u - 864) * K0);
    x0 = ev(x0); x1 = ev(x1); f = +f; b = +b; const P = [];
    for (let i = 0; i < 48; i++) {
      const t = (i + 0.5) / 48 * 2 * Math.PI, c = Math.cos(t), z = Math.sin(t), r = 1 + q * (1 / Math.sqrt(Math.sqrt(c ** 4 + z ** 4)) - 1);
      P.push(`(${n((x0 + x1) / 2 + (x1 - x0) / 2 * r * c)},${n((f + b) / 2 + (b - f) / 2 * r * z)})`);
    }
    return '[' + P.join(',') + ']';
  },
};
function args(s, i) {           // s[i] is just after the opening bracket
  const out = []; let d = 0, st = i;
  for (; i < s.length; i++) {
    const c = s[i];
    if ('([{'.includes(c)) d++;
    else if (')]}'.includes(c)) { if (d === 0) { out.push(s.slice(st, i).trim()); return [out, i + 1]; } d--; }
    else if (c === ',' && d === 0) { out.push(s.slice(st, i).trim()); st = i + 1; }
  }
  throw new Error('unbalanced brackets: ' + s.slice(st, st + 80));
}
// Lofts traced from a few outlines get extra sections on a smooth curve, so calves and thighs have no visible corners.
const mono = (x, y) => {          // monotone cubic interpolation: never swings past the traced points
  const n = x.length, h = [], d = [], m = [];
  for (let i = 0; i < n - 1; i++) { h[i] = x[i + 1] - x[i]; d[i] = (y[i + 1] - y[i]) / h[i]; }
  m[0] = d[0]; m[n - 1] = d[n - 2];
  for (let i = 1; i < n - 1; i++) { const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1]; m[i] = d[i - 1] * d[i] <= 0 ? 0 : (a + b) / (a / d[i - 1] + b / d[i]); }
  return (i, t) => (2 * t ** 3 - 3 * t ** 2 + 1) * y[i] + (t ** 3 - 2 * t ** 2 + t) * h[i] * m[i] + (3 * t ** 2 - 2 * t ** 3) * y[i + 1] + (t ** 3 - t ** 2) * h[i] * m[i + 1];
};
const smoothLoft = s => s.replace(/loft\(\[((?:\(Z\([\d.]+\), RING\(X\([-\d.]+\), X\([-\d.]+\), [-\d.]+, [-\d.]+, [\d.]+\)\)(?:, )?){5,})\]/g, (_, body) => {
  const v = [...body.matchAll(/Z\(([\d.]+)\), RING\(X\(([-\d.]+)\), X\(([-\d.]+)\), ([-\d.]+), ([-\d.]+), ([\d.]+)\)/g)].map(m => m.slice(1).map(Number)).sort((a, b) => a[0] - b[0]);
  const f = [1, 2, 3, 4, 5].map(k => mono(v.map(r => r[0]), v.map(r => r[k]))), out = [];
  v.forEach((r, i) => { out.push(r); if (i < v.length - 1) for (const t of [0.25, 0.5, 0.75]) out.push([r[0] + (v[i + 1][0] - r[0]) * t, ...f.map(g => g(i, t))]); });
  return 'loft([' + out.reverse().map(r => `(Z(${n(r[0])}), RING(X(${n(r[1])}), X(${n(r[2])}), ${n(r[3])}, ${n(r[4])}, ${n(r[5])}))`).join(', ') + ']';
});
export function expand(s) {
  s = smoothLoft(s);
  s = s.replace(/SYM\[([^\]]*)\]/g, (_, body) => {
    const pts = [...body.matchAll(/\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)/g)].map(m => [+m[1], +m[2]]);
    return '[' + [...pts, ...pts.map(([u, v]) => [1728 - u, v]).reverse()].map(p => `(${p[0]},${p[1]})`).join(',') + ']';
  });
  const re = /(?<![\w.])(SLAB|PL|cutp|ridge|keel|F|B|R|SP|RING)\(/g;
  let out = '', i = 0;
  for (;;) {
    re.lastIndex = i; const m = re.exec(s);
    if (!m) return out + s.slice(i);
    const [a, end] = args(s, m.index + m[0].length);
    a[0] = expand(a[0]);
    out += s.slice(i, m.index) + OPS[m[1]](...a); i = end;
  }
}

// '@rear name_L ... : ym' copies the named front plates onto the rear side of the same body.
export function rears(text) {
  return text.replace(/^@rear (.*?)\s*:\s*([-\d.]+)\s*$/gm, (_, names, ym) => names.trim().split(/\s+/).map(nm => {
    const line = text.match(new RegExp(`^${nm}\\s*=\\s*(.*)$`, 'm'))?.[1];
    if (!line) throw new Error('@rear: no part ' + nm);
    const at = line.search(/(?<![\w.])F\(/), [a, end] = args(line, at + 2);
    const [m, u, v, y, sa = '0', sb = '0'] = a;
    return `${nm.replace(/_L$/, '_rear_L')} = ${line.slice(0, at)}R(${m}, ${u}, ${v}, ${n(2 * ym - y)}, ${-sa}, ${-sb}, ${y})${line.slice(end)}`;
  }).join('\n'));
}
