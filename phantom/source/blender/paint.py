"""Paint the color, occlusion/roughness/metal and normal maps from the 3D shape itself: python paint.py [torso|arms|legs|wings|glow]
Nothing is copied from the pictures. Panel lines and slots are vector shapes (details.py), worn and rounded edges come from the
real edges of every part, and grain, brushing, scratches and carbon weave are computed in 3D, so no seams show and lines stay sharp."""
import json, pathlib, re, sys, time, zlib
import numpy as np, cv2, numba as nb
from numba import njit, prange
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import details as DT
ROOT = pathlib.Path(__file__).resolve().parents[2]; W = ROOT / "work"; SIZE = 4096; T0 = time.time()
nb.set_num_threads(max(1, nb.get_num_threads() - 3))
EX = (ROOT / "source/tools/expand.mjs").read_text()
def cam(n): return np.array([float(x) for x in re.search(rf"{n} = \{{ f: ([\d.]+), d: ([\d.]+), h: ([\d.]+)", EX).groups()])
FRONT, BACK = cam("CAM"), cam("BACK")
D = np.load(W / "tris.npz"); P, N, U, I, NAMES = D["P"].astype(np.float64), D["N"].astype(np.float64), D["U"].astype(np.float64), D["I"].astype(np.int64), D["names"]
REARS = {}
for f in (ROOT / "source/sculta").glob("0[1-9]*.sculta"):
    for names, ym in re.findall(r"^@rear (.*?)\s*:\s*([-\d.]+)\s*$", f.read_text(), re.M):
        for n in names.split(): REARS[n[:-2] + "_rear_L"] = float(ym)
KIND = {"charcoal": 0, "navy": 1, "silver": 2, "frame": 3, "frame_dark": 4, "carbon": 5, "cyan_glow": 6, "cyan_core": 7}

# ---------- noise in 3D
@njit(inline="always")
def hsh(x, y, z):
    h = (x * 374761393 + y * 668265263 + z * 2147483647) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 16)) * 2246822519) & 0xFFFFFFFF; return ((h ^ (h >> 13)) & 0xFFFFFF) / 16777215.0
@njit(inline="always")
def noise(x, y, z):
    """Smooth random values from -1 to 1."""
    a, b, c = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); x -= a; y -= b; z -= c
    u, v, w = x*x*x*(x*(6*x-15)+10), y*y*y*(y*(6*y-15)+10), z*z*z*(z*(6*z-15)+10); r = 0.0
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1): r += hsh(a+i, b+j, c+k) * (u if i else 1-u) * (v if j else 1-v) * (w if k else 1-w)
    return 2 * r - 1
@njit(inline="always")
def fbm(x, y, z, o):
    s = 0.0; a = 0.55
    for _ in range(o): s += a * noise(x, y, z); a *= 0.5; x = 2.03*x + 17.1; y = 2.03*y + 5.3; z = 2.03*z + 9.7
    return s
@njit(inline="always")
def step(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

# ---------- real edges of the parts
def edges():
    """Sharp edges of every part, listed for each triangle they may touch: two ends, the direction of the other face, outward or inward."""
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ln = np.linalg.norm(fn, axis=1); fn /= ln[:, None] + 1e-15
    E, ptr = [], np.zeros(len(P) + 1, np.int64); R = 0.006
    for i in range(len(NAMES)):
        t = np.nonzero(I == i)[0]
        if NAMES[i][0].endswith("_R") or not len(t): continue
        key = {}; q = np.round(P[t] * 2e5).astype(np.int64)
        for a in range(len(t)):
            if ln[t[a]] < 1e-12: continue
            for k in range(3): u, v = tuple(q[a, k]), tuple(q[a, (k + 1) % 3]); key.setdefault((u, v) if u < v else (v, u), []).append((a, k))
        S = []
        for e in key.values():
            for a, k in e:
                for b, _ in e:
                    if a == b or fn[t[a]] @ fn[t[b]] > 0.95: continue
                    p0, p1 = P[t[a], k], P[t[a], (k + 1) % 3]; S.append((*p0, *p1, *fn[t[b]], 1.0 if fn[t[a]] @ (P[t[b]].mean(0) - p0) < 0 else -1.0, *fn[t[a]]))
        if not S: continue
        S = np.array(S); lo, hi = np.minimum(S[:, :3], S[:, 3:6]) - R, np.maximum(S[:, :3], S[:, 3:6]) + R; tl, th = P[t].min(1), P[t].max(1)
        for a in range(len(t)):
            m = (lo <= th[a]).all(1) & (hi >= tl[a]).all(1) & (S[:, 10:13] @ fn[t[a]] > 0.97) & (np.abs((S[:, :3] - P[t[a], 0]) @ fn[t[a]]) < 0.0012)
            E.append((t[a], S[m][:, :10])); ptr[t[a] + 1] = m.sum()
    E.sort(key=lambda x: x[0]); return np.concatenate([e for _, e in E]), np.cumsum(ptr), fn

# ---------- vector details, sorted into small squares of the picture
CELL = 12
def shapes(d):
    """Every shape as line pieces (x0, y0, x1, y1, kind, shape number); kinds: 0 groove, 1 slot, 2 marking, 3 bolt."""
    S, n = [], 0
    for key, kind, closed in (("L", 0, 0), ("P", 0, 1), ("S", 1, 1), ("D", 2, 0), ("C", 3, 1)):
        for p in d.get(key, []):
            if key == "C": u, v, r = p; p = [(u + r * np.cos(a), v + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
            q = list(p) + [p[0]] if closed else p
            for a, b in zip(q, q[1:]): S.append((*a, *b, kind, n))
            n += 1
    S = np.array(S, float); W_, H_ = 1728 // CELL + 1, 2304 // CELL + 1; B = [[] for _ in range(W_ * H_)]
    for k in range(n):
        m = np.nonzero(S[:, 5] == k)[0]; whole = S[m[0], 4] in (1, 3)
        for g in ([m] if whole else [[x] for x in m]):
            b = S[g]; x0, x1 = min(b[:, 0].min(), b[:, 2].min()) - 5, max(b[:, 0].max(), b[:, 2].max()) + 5; y0, y1 = min(b[:, 1].min(), b[:, 3].min()) - 5, max(b[:, 1].max(), b[:, 3].max()) + 5
            for cy in range(max(0, int(y0 // CELL)), min(H_, int(y1 // CELL) + 1)):
                for cx in range(max(0, int(x0 // CELL)), min(W_, int(x1 // CELL) + 1)): B[cy * W_ + cx] += list(g)
    return S, np.cumsum([0] + [len(b) for b in B]), np.array([x for b in B for x in b], np.int64)
def lines(paths):
    r = [(*a, *b, 0, 0) for p in paths for a, b in zip(p, p[1:])]; return np.array(r, float).reshape(-1, 6)

@njit(inline="always")
def seg(px, py, S, k):
    x0, y0, x1, y1 = S[k, 0], S[k, 1], S[k, 2], S[k, 3]; dx, dy = x1 - x0, y1 - y0; t = ((px-x0)*dx + (py-y0)*dy) / (dx*dx + dy*dy + 1e-12); t = min(1.0, max(0.0, t))
    return np.sqrt((px - x0 - t*dx)**2 + (py - y0 - t*dy)**2), t
@njit(inline="always")
def look(u, v, S, ptr, idx):
    """Distance to the nearest groove and marking, signed distance to the nearest slot and bolt (negative inside)."""
    g = m = s = c = 99.0
    if u < 0 or v < 0 or u >= 1727 or v >= 2303: return g, s, m, c
    b = int(v // CELL) * (1728 // CELL + 1) + int(u // CELL); a, e = ptr[b], ptr[b + 1]
    while a < e:
        k = idx[a]; kind = S[k, 4]
        if kind == 0 or kind == 2:
            d, _ = seg(u, v, S, k)
            if kind == 0: g = min(g, d)
            else: m = min(m, d)
            a += 1; continue
        n = S[k, 5]; d = 99.0; inside = False
        while a < e and S[idx[a], 5] == n:
            k = idx[a]; q, _ = seg(u, v, S, k); d = min(d, q)
            if (S[k, 1] > v) != (S[k, 3] > v) and u < (S[k, 2] - S[k, 0]) * (v - S[k, 1]) / (S[k, 3] - S[k, 1]) + S[k, 0]: inside = not inside
            a += 1
        d = -d if inside else d
        if kind == 1: s = min(s, d)
        else: c = min(c, d)
    return g, s, m, c

@njit(cache=True)
def zbuffer(P, c, side):
    Z = np.full((2304, 1728), 1e9, np.float32); f, d, h = c
    for k in range(len(P)):
        x = np.empty(3); y = np.empty(3); z = np.empty(3)
        for i in range(3): z[i] = d + side * P[k, i, 1]; x[i] = 864 + P[k, i, 0] * f / z[i]; y[i] = 1152 - (P[k, i, 2] - h) * f / z[i]
        D = (x[1]-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(y[1]-y[0])
        if abs(D) < 1e-9: continue
        for v in range(max(0, int(np.floor(y.min()))), min(2303, int(np.ceil(y.max()))) + 1):
            for u in range(max(0, int(np.floor(x.min()))), min(1727, int(np.ceil(x.max()))) + 1):
                a = ((u-x[0])*(y[2]-y[0]) - (x[2]-x[0])*(v-y[0])) / D; b = ((x[1]-x[0])*(v-y[0]) - (u-x[0])*(y[1]-y[0])) / D
                if a >= -1e-6 and b >= -1e-6 and a + b <= 1 + 1e-6: q = z[0] + a*(z[1]-z[0]) + b*(z[2]-z[0]); Z[v, u] = min(Z[v, u], q)
    return Z

@njit(cache=True)
def raster(T, ids, S):
    """Triangle number of every texel, a little past the triangle's border so edges are fully covered."""
    out = np.full((S, S), -1, np.int32)
    for grow in (1, 0):
        for k in range(len(T)):
            a, b, c = T[k, 0], T[k, 1], T[k, 2]; D = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
            if abs(D) < 1e-12: continue
            ea = np.hypot(b[0]-c[0], b[1]-c[1]) / abs(D) * 0.75 * grow; eb = np.hypot(c[0]-a[0], c[1]-a[1]) / abs(D) * 0.75 * grow; ec = np.hypot(b[0]-a[0], b[1]-a[1]) / abs(D) * 0.75 * grow
            for y in range(max(0, int(min(a[1], b[1], c[1])) - 1), min(S - 1, int(max(a[1], b[1], c[1])) + 2) + 1):
                for x in range(max(0, int(min(a[0], b[0], c[0])) - 1), min(S - 1, int(max(a[0], b[0], c[0])) + 2) + 1):
                    if grow and out[y, x] >= 0: continue
                    v = ((x-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(y-a[1])) / D; w = ((b[0]-a[0])*(y-a[1]) - (x-a[0])*(b[1]-a[1])) / D
                    if 1 - v - w >= -ea - 1e-6 and v >= -eb - 1e-6 and w >= -ec - 1e-6: out[y, x] = ids[k]
    return out

BASE = np.array([(66, 67, 68), (35, 37, 45), (152, 148, 142), (92, 90, 87), (20, 20, 21), (34, 35, 37), (66, 186, 236), (184, 240, 255)], np.float64)
METAL = np.array([0.45, 0.55, 0.95, 0.90, 0.25, 0.15, 0, 0]); ROUGH = np.array([0.45, 0.33, 0.31, 0.37, 0.70, 0.38, 0.3, 0.3])

@njit(parallel=True, cache=True)
def shade(tri, T, P, N, fn, part, kind, seed, axis, rear, back_ok, E, ep, ao, FR, BK, ZF, ZB, F1, F2, F3, B1, B2, B3, X1, xp, BASE, METAL, ROUGH, col, orm, hgt, nrm):
    S = tri.shape[0]; aS = ao.shape[0]
    for y in prange(S):
        for x in range(S):
            k = tri[y, x]
            if k < 0: continue
            a, b, c = T[k, 0], T[k, 1], T[k, 2]; D = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
            w1 = ((x-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(y-a[1])) / D; w2 = ((b[0]-a[0])*(y-a[1]) - (x-a[0])*(b[1]-a[1])) / D; w0 = 1 - w1 - w2
            p = w0*P[k, 0] + w1*P[k, 1] + w2*P[k, 2]; n = w0*N[k, 0] + w1*N[k, 1] + w2*N[k, 2]; n = n / (np.sqrt((n*n).sum()) + 1e-12)
            i = part[k]; m = kind[i]; sd = seed[i]; X, Y, Z = p[0]*1000 + sd, p[1]*1000 + 0.37*sd, p[2]*1000 - 0.61*sd       # millimetres
            A = ao[min(aS-1, y*aS//S), min(aS-1, x*aS//S)]
            # nearest outward and inward edges
            de = dc = 9.0; bend = n * 0.0; wt = 0.0
            for q in range(ep[k], ep[k+1]):
                e0, e1 = E[q, :3], E[q, 3:6]; d = e1 - e0; t = ((p - e0)*d).sum() / ((d*d).sum() + 1e-15); t = min(1.0, max(0.0, t)); r = p - e0 - t*d; r = np.sqrt((r*r).sum()) * 1000
                if E[q, 9] > 0:
                    de = min(de, r)
                    if r < 0.9: f = (1 - r/0.9)**2; bend = bend + f * E[q, 6:9]; wt += f
                else: dc = min(dc, r)
            if wt > 0: s = min(1.0, wt); v = n + bend * (s / wt); n2 = v / (np.sqrt((v*v).sum()) + 1e-12)
            else: n2 = n
            # vector details, seen from the front, the back or the side
            g = s_ = mk = bo = 99.0
            for side in (0, 1):
                C = FR if side == 0 else BK; py = p[1]; ny = n[1]
                if rear[i] == rear[i]:
                    if side == 1: continue
                    py = 2*rear[i] - py; ny = -ny
                elif side == 1 and not back_ok[i]: continue
                sg = 1.0 if side == 0 else -1.0
                if -sg*ny < 0.45: continue
                dist = C[1] + sg*py; u = 864 + abs(p[0])*C[0]/dist; v_ = 1152 - (p[2]-C[2])*C[0]/dist; zz = (ZF if side == 0 else ZB)[min(2303, max(0, int(v_ + 0.5))), min(1727, max(0, int(u + 0.5)))]
                if dist > zz + 0.007: continue
                q0, q1, q2, q3 = look(u, v_, F1, F2, F3) if side == 0 else look(u, v_, B1, B2, B3); g = min(g, q0); s_ = min(s_, q1); mk = min(mk, q2); bo = min(bo, q3)
            for q in range(xp[i, 0], xp[i, 1]):
                if X1[q, 5] == 0 and abs(n[0]) > 0.5: d_, _ = seg(p[1], p[2], X1, q); g = min(g, d_*1000/0.935)
                if X1[q, 5] == 1 and n[1] > 0.4: d_, _ = seg(864 + abs(p[0])*FR[0]/FR[1], 1152 - (p[2]-FR[2])*FR[0]/FR[1], X1, q); g = min(g, d_)
            g *= 0.935; s_ *= 0.935; mk *= 0.935; bo *= 0.935                                                                # to millimetres
            big = fbm(X/46, Y/46, Z/46, 4); mid = fbm(X/9 + 40, Y/9, Z/9, 3); tiny = noise(X/0.75, Y/0.75, Z/0.75); spark = noise(X/0.42, Y/0.42, Z/0.42)
            C0, C1, C2 = BASE[m, 0], BASE[m, 1], BASE[m, 2]; me = METAL[m]; ro = ROUGH[m]; h = 0.0; L = 1.0
            painted = m < 2
            if painted:
                L *= 1 + 0.07*big + 0.035*mid + 0.055*tiny + 0.05*spark; ro += 0.10*big + 0.05*mid + 0.04*spark; h += 0.010*tiny + 0.007*spark
            elif m == 2 or m == 3:
                ax = axis[i]; al = X*ax[0] + Y*ax[1] + Z*ax[2]; rx, ry, rz = X - al*ax[0], Y - al*ax[1], Z - al*ax[2]
                br = 0.6*noise(rx/0.55 + al/34, ry/0.55, rz/0.55 + al/41) + 0.4*noise(rx/1.5 + al/60, ry/1.5 + 9, rz/1.5)
                if m == 2: L *= 1 + 0.06*big + 0.085*br + 0.03*spark; ro += 0.07*big + 0.09*br; h += 0.007*br
                else: L *= 1 + 0.10*big + 0.08*mid + 0.05*br + 0.06*spark; ro += 0.10*big + 0.08*mid; h += 0.012*tiny + 0.012*mid
            elif m == 4: L *= 1 + 0.12*mid + 0.10*spark; ro += 0.08*mid; h += 0.012*tiny
            elif m == 5:
                # 2x2 twill weave, seen flat from the front
                a_ = (X - sd) / 2.3; b_ = (Z + 0.61*sd) / 2.3; ia, ib = int(np.floor(a_)), int(np.floor(b_)); fa, fb = a_ - ia - 0.5, b_ - ib - 0.5; over = ((ia + ib) % 4) < 2
                r1 = fa if over else fb; crown = 1 - 4*r1*r1; fib = noise((a_ if over else b_)*9, (b_ if over else a_)*0.7, 3.0)
                L *= (1.28 if over else 0.80) * (0.72 + 0.38*crown) * (1 + 0.10*fib); ro += (-0.04 if over else 0.05); h += 0.045*crown
            # hairline scratches: thin ridges of a stretched noise, only here and there
            if m != 4:
                sc = 0.0
                for q in (0, 1):
                    ca, sa = (0.83, 0.56) if q == 0 else (0.35, -0.94); u1 = X*ca + Z*sa + 0.6*Y; u2 = -X*sa + Z*ca + 0.3*Y; r_ = abs(noise(u1/420, u2/4.2, 11.0*q + sd))
                    sc = max(sc, step(0.034, 0.006, r_) * step(0.34, 0.60, noise(X/19 + 31*q, Y/19, Z/19)))
                L *= 1 + 0.26*sc; ro -= 0.06*sc; h -= 0.010*sc
            # dust and dark oil in corners and under other parts
            gr = min(1.0, 0.75*step(0.72, 0.18, A) + 0.55*step(2.4, 0.0, dc) + 0.5*step(1.9, 0.2, g) + 0.5*step(1.6, 0.0, abs(s_))) * (0.72 + 0.4*mid); gr = min(1.0, max(0.0, gr)); L *= 1 - 0.42*gr; ro += 0.13*gr; me *= 1 - 0.3*gr
            # rounded edges: paint gets thin, then chips to bare metal
            if m != 4 and m != 5:
                L *= 1 + (0.34 if painted else 0.20) * step(1.25, 0.10, de) * (0.75 + 0.5*mid)
                chip = step(0.05, 0.40, 0.34 + 0.95*mid + 0.40*tiny + 0.55*big - de/0.80) * step(-0.05, 0.30, noise(X/31 + 7, Y/31, Z/31) + 0.45*mid)
                if painted and de < 2.2: C0 += (138-C0)*chip; C1 += (134-C1)*chip; C2 += (128-C2)*chip; me += (0.92-me)*chip; ro += (0.36-ro)*chip; h -= 0.03*chip; L += (1 - L)*0.6*chip
                elif de < 2.2: L *= 1 + 0.12*chip; ro -= 0.07*chip
            # grooves, slots, bolts and markings
            if g < 1.6:
                cut = step(0.50, 0.26, g); L *= 1 - 0.82*cut; ro += (0.75-ro)*cut; me *= 1 - 0.7*cut; h -= 0.34*step(0.56, 0.14, g); L *= 1 + 0.26*step(0.98, 0.62, g)*(1-cut)*(1 if g > 0.5 else 0)
            if s_ < 1.6:
                fl = step(0.10, -0.22, s_); L *= 1 - 0.74*fl; ro += (0.62-ro)*fl; h -= 0.42*step(0.16, -0.36, s_); L *= 1 + 0.42*step(0.75, 0.25, abs(s_ - 0.38))*(1-fl)
            if bo < 1.6:
                ring = step(0.42, 0.12, abs(bo)); L *= 1 - 0.75*ring; h -= 0.30*step(0.5, 0.1, abs(bo))
                if bo < -0.35: C0 += (118-C0)*0.8; C1 += (114-C1)*0.8; C2 += (109-C2)*0.8; me += (0.9-me)*0.8; ro += (0.4-ro)*0.8
            if mk < 0.9:
                ink = step(0.62, 0.40, mk) * (1.0 if hsh(int(np.floor(X/1.15)), int(np.floor(Z/9)), 7) > 0.24 else 0.0) * (0.78 + 0.25*tiny); ink = min(1.0, max(0.0, ink)); C0 += (188-C0)*ink; C1 += (190-C1)*ink; C2 += (190-C2)*ink; L += (1-L)*ink; me *= 1-ink; ro += (0.55-ro)*ink
            L *= 0.80 + 0.20*A
            col[y, x, 0] = min(255.0, max(0.0, C0*L + 0.5)); col[y, x, 1] = min(255.0, max(0.0, C1*L + 0.5)); col[y, x, 2] = min(255.0, max(0.0, C2*L + 0.5))
            orm[y, x, 0] = 255*min(1.0, max(0.0, A)); orm[y, x, 1] = 255*min(0.95, max(0.16, ro)); orm[y, x, 2] = 255*min(1.0, max(0.0, me)); hgt[y, x] = h
            # into the map's own directions
            q1, q2 = P[k, 1] - P[k, 0], P[k, 2] - P[k, 0]; du1, dv1, du2, dv2 = b[0]-a[0], -(b[1]-a[1]), c[0]-a[0], -(c[1]-a[1]); r = 1.0 / (du1*dv2 - du2*dv1)
            t_ = (q1*dv2 - q2*dv1) * r; mm = np.sqrt((t_*t_).sum()) * 1000; bt = (q2*du1 - q1*du2) * r
            t_ = t_ - n*(t_*n).sum(); t_ = t_ / (np.sqrt((t_*t_).sum()) + 1e-15); cr0 = n[1]*t_[2]-n[2]*t_[1]; cr1 = n[2]*t_[0]-n[0]*t_[2]; cr2 = n[0]*t_[1]-n[1]*t_[0]
            if cr0*bt[0] + cr1*bt[1] + cr2*bt[2] < 0: cr0, cr1, cr2 = -cr0, -cr1, -cr2
            nrm[y, x, 0] = (n2*t_).sum(); nrm[y, x, 1] = n2[0]*cr0 + n2[1]*cr1 + n2[2]*cr2; nrm[y, x, 2] = mm

@njit(parallel=True, cache=True)
def relief(tri, hgt, nrm, out):
    """Add the slope of the height map to the rounded edges. Heights and texel size are in millimetres."""
    S = tri.shape[0]
    for y in prange(S):
        for x in range(S):
            if tri[y, x] < 0: continue
            o = hgt[y, x]; q = np.zeros(4); d = ((0, 1), (0, -1), (1, 0), (-1, 0))
            for i in range(4):
                a, b = y + d[i][0], x + d[i][1]; q[i] = hgt[a, b] if 0 <= a < S and 0 <= b < S and tri[a, b] >= 0 else o
            mm = max(0.05, nrm[y, x, 2]); gx = (q[0] - q[1]) / (2*mm); gy = -(q[2] - q[3]) / (2*mm); gx = min(1.6, max(-1.6, gx)); gy = min(1.6, max(-1.6, gy))
            nx, ny = nrm[y, x, 0], nrm[y, x, 1]; nz = np.sqrt(max(0.05, 1 - nx*nx - ny*ny)); nx -= gx*nz; ny -= gy*nz; l = np.sqrt(nx*nx + ny*ny + nz*nz)
            out[y, x, 0] = 127.5 + 127.5*nx/l + 0.5; out[y, x, 1] = 127.5 + 127.5*ny/l + 0.5; out[y, x, 2] = 127.5 + 127.5*nz/l + 0.5

def spread(tri):
    """Which painted texel fills each empty one, so no seams show from a distance."""
    cov = tri >= 0; _, lab = cv2.distanceTransformWithLabels((~cov).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    at = np.flatnonzero(cov); order = np.zeros(lab.max() + 1, np.int64); order[lab.ravel()[at]] = at; return ~cov, order[lab[~cov]]
def save(name, im, fill, data):
    m, src = fill; im[m] = im.reshape(-1, 3)[src]; cv2.imwrite(str(W / f"{name}.png"), im[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])

def setup():
    # The edge search is the slow part, so it is kept until the unwrap changes.
    f = W / "edges.npz"; new = not f.exists() or f.stat().st_mtime < (W / "tris.npz").stat().st_mtime
    if new: E, ep, fn = edges(); np.savez(f, E=E, ep=ep, fn=fn)
    else: E, ep, fn = (np.load(f)[k] for k in ("E", "ep", "fn"))
    FS, BS = shapes({k: getattr(DT, "FRONT")[k] for k in DT.FRONT}), shapes(DT.BACK)
    kind = np.array([KIND[n[2]] for n in NAMES]); seed = np.array([zlib.crc32(n[0].replace("_rear", "").encode()) % 9973 / 7.0 for n in NAMES])
    axis = np.zeros((len(NAMES), 3)); rear = np.array([REARS.get(n[0], np.nan) for n in NAMES]); back_ok = np.array([not n[0].startswith(("inner_", "wing_link", "calf_fin_in")) for n in NAMES])
    for i in range(len(NAMES)): q = P[I == i].reshape(-1, 3); axis[i] = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][0] if len(q) else (1, 0, 0)
    X, xp = [], np.zeros((len(NAMES), 2), np.int64)
    for i, (n, *_) in enumerate(NAMES):
        a = len(X)
        for src, code in ((DT.SIDE, 0), (DT.REAR, 1)):
            for r in lines(src.get(n, [])): r[5] = code; X.append(r)
        xp[i] = a, len(X)
    return dict(E=E, ep=ep, fn=fn, FS=FS, BS=BS, kind=kind, seed=seed, axis=axis, rear=rear, back_ok=back_ok, X=np.array(X), xp=xp, ZF=zbuffer(P, FRONT, 1.0), ZB=zbuffer(P, BACK, -1.0))

def layout(s, size):
    sel = np.nonzero(np.array([NAMES[i][1] == s and not NAMES[i][0].endswith("_R") for i in range(len(NAMES))])[I])[0]
    T = np.zeros((len(P), 3, 2)); T[:, :, 0] = U[..., 0] * size - 0.5; T[:, :, 1] = (1 - U[..., 1]) * size - 0.5; return T, raster(T[sel], sel, size)

def paint(s, G):
    T, tri = layout(s, SIZE); ao = cv2.imread(str(W / f"{s}-ao.png"), 0); ac = cv2.resize((tri >= 0).astype(np.uint8), (ao.shape[1],) * 2, interpolation=cv2.INTER_AREA) > 0
    w = (ac & (ao > 0)).astype(np.float32); ao = cv2.GaussianBlur(ao.astype(np.float32) * w, (0, 0), 1.3) / (cv2.GaussianBlur(w, (0, 0), 1.3) + 1e-3) / 255
    col, orm, nout = (np.zeros((SIZE, SIZE, 3), np.uint8) for _ in range(3)); hgt = np.zeros((SIZE, SIZE), np.float32); nrm = np.zeros((SIZE, SIZE, 3), np.float32)
    shade(tri, T, P, N, G["fn"], I, G["kind"], G["seed"], G["axis"], G["rear"], G["back_ok"], G["E"], G["ep"], ao.astype(np.float64), FRONT, BACK, G["ZF"], G["ZB"], *G["FS"], *G["BS"], G["X"], G["xp"], BASE, METAL, ROUGH, col, orm, hgt, nrm)
    relief(tri, hgt, nrm, nout); mm = nrm[..., 2][tri >= 0]; fill = spread(tri)
    print(s, "coverage", round(float((tri >= 0).mean()), 3), "texel mm", np.percentile(mm, (10, 50, 90)).round(3), round(time.time() - T0, 1), flush=True)
    save(f"{s}-color", col, fill, False); save(f"{s}-normal", nout, fill, True)
    small = cv2.resize(np.where(tri[..., None] >= 0, orm, 0).astype(np.float32), (SIZE // 2,) * 2, interpolation=cv2.INTER_AREA) / np.maximum(cv2.resize((tri >= 0).astype(np.float32), (SIZE // 2,) * 2, interpolation=cv2.INTER_AREA), 1e-3)[..., None]
    t2 = np.where(cv2.resize((tri >= 0).astype(np.float32), (SIZE // 2,) * 2, interpolation=cv2.INTER_AREA) > 0, 0, -1); save(f"{s}-orm", np.clip(small + 0.5, 0, 255).astype(np.uint8), spread(t2), True)
    print(s, "saved", round(time.time() - T0, 1), flush=True)

@njit(parallel=True, cache=True)
def glow_shade(tri, T, P, part, mode, E, ep, box, out):
    S = tri.shape[0]
    for y in prange(S):
        for x in range(S):
            k = tri[y, x]
            if k < 0: continue
            a, b, c = T[k, 0], T[k, 1], T[k, 2]; D = (b[0]-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(b[1]-a[1])
            w1 = ((x-a[0])*(c[1]-a[1]) - (c[0]-a[0])*(y-a[1])) / D; w2 = ((b[0]-a[0])*(y-a[1]) - (x-a[0])*(b[1]-a[1])) / D; p = (1-w1-w2)*P[k, 0] + w1*P[k, 1] + w2*P[k, 2]
            de = 9.0; i = part[k]; lo, hi = box[i, 0], box[i, 1]
            for q in range(ep[k], ep[k+1]):
                e0, d = E[q, :3], E[q, 3:6] - E[q, :3]; t = min(1.0, max(0.0, ((p-e0)*d).sum() / ((d*d).sum() + 1e-15))); r = p - e0 - t*d; de = min(de, np.sqrt((r*r).sum())*1000)
            r0, g0, b0 = 30.0, 172.0, 222.0; r1, g1, b1 = 150.0, 240.0, 255.0; f = step(0.0, 2.6, de)                     # strips: deep blue rim, bright middle
            if mode[i] == 1:                                                                                                # chest core: a bright star behind glass
                u, v = p[0]*1000/19, (p[2] - (lo[2]+hi[2])/2)*1000/30; r = np.sqrt(u*u + v*v); f = np.exp(-(r*1.75)**2) + 0.30*np.exp(-abs(u)*16 - abs(v)*1.5) + 0.22*np.exp(-abs(v)*20 - abs(u)*1.6)
                f = min(1.0, f + 0.12 + 0.16*np.exp(-r)); r0, g0, b0 = 10.0, 138.0, 200.0; r1, g1, b1 = 236.0, 252.0, 255.0; f = f*(0.35 + 0.65*step(0.0, 1.2, de)) + 0.30*step(2.2, 1.2, de)*step(0.5, 1.2, de)
            elif mode[i] == 2: f = 0.35 + 0.65*step(0.0, 1.9, de)*(0.55 + 0.45*(p[2]-lo[2])/(hi[2]-lo[2]+1e-9)); r1, g1, b1 = 206.0, 250.0, 255.0        # eyes and crest sensors
            elif mode[i] == 3:                                                                                              # thrusters: bright deep inside, dark at the rim
                s = ((p - box[i, 2])*np.array([0.19, 0.60, -0.77])).sum()*1000; f = step(24.0, 0.0, s); r0, g0, b0 = 8.0, 40.0, 58.0; r1, g1, b1 = 150.0, 234.0, 255.0; f = f**1.5
            out[y, x, 0] = r0 + (r1-r0)*f; out[y, x, 1] = g0 + (g1-g0)*f; out[y, x, 2] = b0 + (b1-b0)*f

def glow(G, size=2048):
    T, tri = layout("glow", size); names = [n[0] for n in NAMES]; box = np.zeros((len(names), 3, 3)); mode = np.zeros(len(names), np.int64)
    q = P[np.isin(I, [i for i, n in enumerate(names) if n in ("bell_glow_L",)])].reshape(-1, 3); deep = q[(q * [0.19, 0.60, -0.77]).sum(1).argmax()]
    for i, n in enumerate(names):
        r = P[I == i].reshape(-1, 3); box[i, 0], box[i, 1], box[i, 2] = r.min(0), r.max(0), deep
        mode[i] = 1 if n.startswith("core") else 3 if n.startswith("bell") else 2 if n.startswith(("eye", "crest", "sensor", "head")) or NAMES[i][2] == "cyan_core" else 0
    out = np.zeros((size, size, 3), np.uint8); glow_shade(tri, T, P, I, mode, G["E"], G["ep"], box, out); save("glow-color", out, spread(tri), False)

if __name__ == "__main__":
    G = setup(); print("setup", round(time.time() - T0, 1), flush=True)
    for s in sys.argv[1:] or ("torso", "arms", "legs", "wings", "glow"): glow(G) if s == "glow" else paint(s, G)
    print("PAINT DONE")
