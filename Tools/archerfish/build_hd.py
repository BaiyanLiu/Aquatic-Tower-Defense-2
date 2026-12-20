"""Detailed Archerfish tower (Harpoon.atdm: base on pivot 0, fish on pivot 1) and water-jet shot (ShotHarpoon.atdm).

Pure Python (no numpy, no node): python build_hd.py <outDir> [<formsDir>]
Writes Harpoon.atdm and ShotHarpoon.atdm into outDir; with formsDir (Content/ATDModels) it also writes HarpoonSwordfish.atdm and
HarpoonNarwhal.atdm into outDir with their pivot 0 meshes swapped for the new base. Prints the fish's mouth, which is the
Harpoon model's Muzzle pivot (relative to the Anim pivot) in TDModelDataTowers1.cpp.
Everything is built in UE space (x forward, y right, z up, unreal units) and in sRGB colours.
"""
import math, struct, zlib, sys, os, random

# ------------------------------------------------------------------ small vector maths
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))
def norm(a):
    l = length(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 1.0)
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
def clamp(x, lo=0.0, hi=1.0): return lo if x < lo else (hi if x > hi else x)
def smooth(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)
def mix(a, b, t): return lerp(a, b, clamp(t))
def hexc(h): return ((h >> 16 & 255) / 255.0, (h >> 8 & 255) / 255.0, (h & 255) / 255.0)

def rot(p, yaw=0.0, pitch=0.0, roll=0.0):
    """roll about x, then pitch about y (positive lifts +x towards +z), then yaw about z (positive turns +x towards +y)"""
    x, y, z = p
    if roll:
        c, s = math.cos(roll), math.sin(roll); y, z = y * c - z * s, y * s + z * c
    if pitch:
        c, s = math.cos(pitch), math.sin(pitch); x, z = x * c - z * s, x * s + z * c
    if yaw:
        c, s = math.cos(yaw), math.sin(yaw); x, y = x * c - y * s, x * s + y * c
    return (x, y, z)

def frame(axis):
    """two unit vectors perpendicular to axis"""
    a = norm(axis)
    h = (0.0, 0.0, 1.0) if abs(a[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm(cross(h, a)); v = cross(a, u)
    return u, v

def catmull(pts, t):
    """uniform Catmull-Rom through pts, t in [0,1]"""
    n = len(pts) - 1
    f = clamp(t) * n; i = min(int(f), n - 1); u = f - i
    p0 = pts[max(i - 1, 0)]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[min(i + 2, n)]
    u2, u3 = u * u, u * u * u
    return tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * u + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u3) for k in range(len(p1)))

def curve1(keys, t):
    """smooth 1D curve through (t, value) keys (sorted by t)"""
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for i in range(len(keys) - 1):
        if keys[i][0] <= t <= keys[i + 1][0]:
            t0, v0 = keys[i]; t1, v1 = keys[i + 1]
            m0 = (v1 - keys[i - 1][1]) / (t1 - keys[i - 1][0]) if i > 0 else (v1 - v0) / (t1 - t0)
            m1 = (keys[i + 2][1] - v0) / (keys[i + 2][0] - t0) if i + 2 < len(keys) else (v1 - v0) / (t1 - t0)
            h = t1 - t0; u = (t - t0) / h
            h00 = 2 * u ** 3 - 3 * u * u + 1; h10 = u ** 3 - 2 * u * u + u; h01 = -2 * u ** 3 + 3 * u * u; h11 = u ** 3 - u * u
            return h00 * v0 + h10 * h * m0 + h01 * v1 + h11 * h * m1
    return keys[-1][1]

# ------------------------------------------------------------------ value noise
def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1442695041) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    h ^= h >> 16
    return (h & 0xffff) / 32767.5 - 1.0

def vnoise(x, y, z, seed=0):
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux, uy, uz = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy), fz * fz * (3 - 2 * fz)
    def L(a, b, t): return a + (b - a) * t
    c000 = _hash(ix, iy, iz, seed); c100 = _hash(ix + 1, iy, iz, seed); c010 = _hash(ix, iy + 1, iz, seed); c110 = _hash(ix + 1, iy + 1, iz, seed)
    c001 = _hash(ix, iy, iz + 1, seed); c101 = _hash(ix + 1, iy, iz + 1, seed); c011 = _hash(ix, iy + 1, iz + 1, seed); c111 = _hash(ix + 1, iy + 1, iz + 1, seed)
    return L(L(L(c000, c100, ux), L(c010, c110, ux), uy), L(L(c001, c101, ux), L(c011, c111, ux), uy), uz)

def fbm(p, scale=1.0, octaves=3, seed=0):
    x, y, z = p[0] * scale, p[1] * scale, p[2] * scale
    s, a, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        s += a * vnoise(x, y, z, seed + o * 17); tot += a
        x, y, z, a = x * 2.03, y * 2.03, z * 2.03, a * 0.5
    return s / tot

# ------------------------------------------------------------------ mesh
class Mesh:
    def __init__(self):
        self.P = []; self.C = []; self.L = []; self.T = []

    def grid(self, nu, nv, f, wrap=True, pole0=False, pole1=False, look=0, orient=True):
        """f(u, v) -> (pos, colour); u across (wrapped when wrap), v along; returns nothing. Faces are turned outward by signed volume."""
        cu = nu if wrap else nu + 1
        start = len(self.P); first_t = len(self.T)
        rows = []
        for i in range(nv + 1):
            v = i / nv
            if (i == 0 and pole0) or (i == nv and pole1):
                p, c = f(0.0, v)
                self.P.append(p); self.C.append(c); self.L.append(look)
                rows.append([len(self.P) - 1] * cu)
                continue
            row = []
            for j in range(cu):
                p, c = f(j / nu, v)
                self.P.append(p); self.C.append(c); self.L.append(look); row.append(len(self.P) - 1)
            rows.append(row)
        for i in range(nv):
            r0, r1 = rows[i], rows[i + 1]
            for j in range(nu):
                j1 = (j + 1) % cu if wrap else j + 1
                a, b, c, d = r0[j], r0[j1], r1[j1], r1[j]
                if a != b and b != c and a != c: self.T.append((a, b, c))
                if a != c and c != d and a != d: self.T.append((a, c, d))
        if orient:
            self._orient(start, first_t)

    def _orient(self, start, first_t):
        P = self.P; n = len(P) - start
        if n == 0: return
        cx = sum(P[k][0] for k in range(start, len(P))) / n
        cy = sum(P[k][1] for k in range(start, len(P))) / n
        cz = sum(P[k][2] for k in range(start, len(P))) / n
        c = (cx, cy, cz); vol = 0.0
        for t in range(first_t, len(self.T)):
            a, b, d = self.T[t]
            vol += dot(sub(P[a], c), cross(sub(P[b], c), sub(P[d], c)))
        if vol < 0:
            for t in range(first_t, len(self.T)):
                a, b, d = self.T[t]; self.T[t] = (a, d, b)

    def normals(self):
        N = [[0.0, 0.0, 0.0] for _ in self.P]
        P = self.P
        for a, b, c in self.T:
            n = cross(sub(P[b], P[a]), sub(P[c], P[a]))
            for k in (a, b, c):
                N[k][0] += n[0]; N[k][1] += n[1]; N[k][2] += n[2]
        return [norm(n) for n in N]

def sphere(m, centre, radii, nu, nv, col, look=0, warp=None, yaw=0.0, pitch=0.0, roll=0.0):
    """ellipsoid; col(local_unit_dir, world_pos) -> colour; warp(local_unit_dir) -> radius factor"""
    def f(u, v):
        th = u * 2 * math.pi; ph = math.pi * v
        d = (math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), -math.cos(ph))
        k = warp(d) if warp else 1.0
        p = (d[0] * radii[0] * k, d[1] * radii[1] * k, d[2] * radii[2] * k)
        p = add(rot(p, yaw, pitch, roll), centre)
        return p, (col(d, p) if callable(col) else col)
    m.grid(nu, nv, f, True, True, True, look)

def tube(m, path, radius, nu, nv, col, look=0, warp=None, caps=True):
    """tube along a Catmull-Rom path; radius(t) ; warp(t, angle, pos) -> extra radius; col(t, angle, pos) -> colour"""
    def frame_at(t):
        e = 1e-3
        a = catmull(path, max(0.0, t - e)); b = catmull(path, min(1.0, t + e))
        return norm(sub(b, a))
    # parallel-transport frames so the tube doesn't twist
    frames = []; prev_u = None
    for i in range(nv + 1):
        t = i / nv; tg = frame_at(t)
        if prev_u is None:
            u, _ = frame(tg)
        else:
            u = norm(sub(prev_u, mul(tg, dot(prev_u, tg))))
        w = cross(tg, u); frames.append((tg, u, w)); prev_u = u
    def f(uu, vv):
        i = min(int(round(vv * nv)), nv)
        t = i / nv
        c = catmull(path, t); tg, u, w = frames[i]
        ang = uu * 2 * math.pi
        r = radius(t)
        if caps:
            # round the ends: the first and last rings close in like a hemisphere
            if i == 0 or i == nv:
                r = 0.0
            elif i == 1 or i == nv - 1:
                r *= 0.72
        dirv = add(mul(u, math.cos(ang)), mul(w, math.sin(ang)))
        if warp and r > 0: r += warp(t, ang, c) * (r / max(radius(t), 1e-6))
        p = add(c, mul(dirv, r))
        if caps and (i == 0 or i == nv):
            p = add(c, mul(tg, (-1 if i == 0 else 1) * radius(t) * 0.45))
        return p, (col(t, ang, p) if callable(col) else col)
    m.grid(nu, nv, f, True, caps, caps, look)

def fin(m, B, E, nrm, th, amp, rays, col, nu, nv, look=0, scallop=0.0, spread=None):
    """a rayed fin membrane: base curve B(s), edge curve E(s), side normal nrm(s); thickness th; pleat amp; col(s, r, ridge) -> colour"""
    def f(u, v):
        s = v; phi = u * 2 * math.pi
        r = (1 - math.cos(phi)) / 2
        side = math.sin(phi)
        b = B(s); e = E(s)
        if scallop:
            notch = 1 - abs(math.cos(math.pi * rays * s))
            e = lerp(b, e, 1 - scallop * notch ** 2)
        p = lerp(b, e, r)
        n = nrm(s)
        env = math.sqrt(max(0.02, math.sin(math.pi * clamp(s, 0.0, 1.0))))
        ridge = math.sin(2 * math.pi * rays * s)
        p = add(p, mul(n, amp * r ** 0.8 * ridge * env + side * th * (1 - 0.7 * r) * env))
        return p, col(s, r, ridge)
    m.grid(nu, nv, f, True, False, False, look)

# ------------------------------------------------------------------ the archerfish (pivot 1, +x forward)
FISH_AT = (2.0, 0.0, 24.0)
FISH_TILT = 0.16
X0, X1 = -48.0, 52.0     # body from the peduncle to the snout tip

TOP = [(-1.0, 6.0), (-0.8, 8.5), (-0.5, 15.0), (-0.2, 19.0), (0.1, 19.6), (0.4, 17.6), (0.7, 13.6), (0.88, 8.6), (1.0, 3.0)]
BOT = [(-1.0, -6.0), (-0.8, -8.5), (-0.5, -16.5), (-0.2, -21.0), (0.1, -21.2), (0.4, -18.0), (0.7, -11.5), (0.88, -5.5), (1.0, -1.6)]
WID = [(-1.0, 2.2), (-0.8, 3.2), (-0.5, 7.0), (-0.2, 10.2), (0.1, 11.0), (0.4, 10.2), (0.7, 8.2), (0.88, 5.2), (1.0, 1.4)]

def body_t(x): return (x - X0) / (X1 - X0) * 2 - 1
def body_top(x): return curve1(TOP, body_t(x))
def body_bot(x): return curve1(BOT, body_t(x))
def body_wid(x): return curve1(WID, body_t(x))

def to_pivot(p):
    """fish local (x along the body) -> pivot space (tilted nose up, moved to FISH_AT)"""
    return add(rot(p, 0.0, FISH_TILT), FISH_AT)

BLACK = hexc(0x17161a)
BARS = [  # (x at the top, width at the top, lowest height (-1 belly .. 1 back), slant)
    (36.5, 5.4, -0.62, 0.10), (19.0, 8.6, -0.18, 0.14), (3.0, 8.8, -0.08, 0.14), (-13.5, 8.0, 0.02, 0.12), (-30.0, 6.4, 0.06, 0.10), (-43.5, 3.6, -0.35, 0.0)]

def bar_amount(x, hn):
    a = 0.0
    for xt, wt, lo, slant in BARS:
        if hn < lo - 0.08: continue
        k = clamp((hn - lo) / (1 - lo))
        w = wt * (0.22 + 0.78 * k ** 0.7) * 0.5
        cx = xt - slant * (1 - hn) * 10
        jag = 0.35 * vnoise(x * 0.5, hn * 6, 3.0, 9)
        d = abs(x - cx) - w + jag
        bottom = smooth(lo - 0.05, lo + 0.06, hn)
        a = max(a, (1 - smooth(-0.35, 0.45, d)) * bottom)
    return a

def scale_at(x, z, S=4.3):
    """overlapping fish scales on the flank: (height 0..1 rising to the free edge, rim 0..1)"""
    RZ = S * 0.56; R = S * 0.74
    r0 = math.floor(z / RZ)
    best = None
    for rr in (r0 - 1, r0, r0 + 1):
        off = 0.5 * S if rr % 2 else 0.0
        cz = (rr + 0.5) * RZ
        c0 = math.floor((x - off) / S)
        for cc in (c0 - 1, c0, c0 + 1, c0 + 2):
            cx = cc * S + off + 0.5 * S
            dx = (x - cx) / R; dz = (z - cz) / (R * 0.92)
            d2 = dx * dx + dz * dz
            if d2 < 1.0 and (best is None or cx > best[0]):
                best = (cx, dx, d2)
    if best is None: return 0.0, 0.0
    _, dx, d2 = best
    h = clamp((1 - dx) / 2) ** 1.4 * (1 - d2 ** 3)
    rim = smooth(0.72, 0.97, math.sqrt(d2)) * smooth(0.25, -0.35, dx)
    return h, rim

OPERC_X = 29.0
def operc_x(hn): return OPERC_X - 3.5 * hn * hn + 1.2 * hn

MOUTH = [(52.2, 0.10), (49.5, -0.18), (46.0, -0.42), (43.2, -0.58)]   # (x, hn) of the mouth crease
def mouth_dist(x, hn, hz):
    best = 1e9
    for i in range(len(MOUTH) - 1):
        ax, ah = MOUTH[i]; bx, bh = MOUTH[i + 1]
        ah *= hz; bh *= hz; ph = hn * hz
        vx, vy = bx - ax, bh - ah; wx, wy = x - ax, ph - ah
        t = clamp((wx * vx + wy * vy) / (vx * vx + vy * vy))
        dx, dy = wx - t * vx, wy - t * vy
        best = min(best, math.sqrt(dx * dx + dy * dy))
    return best

EYE_X, EYE_HN = 38.0, 0.40

def body_point(x, phi, q):
    """fish body surface at x and angle phi (0 = right flank, pi/2 = back): (pos local, colour)"""
    top, bot, wid = body_top(x), body_bot(x), body_wid(x)
    t = body_t(x)
    env = 1.0
    if t > 0.955: env = math.sqrt(max(0.0, 1 - ((t - 0.955) / 0.045) ** 2))
    if t < -0.965: env = math.sqrt(max(0.0, 1 - ((t + 0.965) / 0.035) ** 2))
    zc = (top + bot) / 2; hz = (top - bot) / 2
    c, s = math.cos(phi), math.sin(phi)
    y = wid * env * math.copysign(abs(c) ** 0.78, c)
    z = zc + hz * env * s
    hn = s   # -1 belly .. 1 back
    p = (x, y, z)
    # displacement along the cross-section direction
    dirv = norm((0.0, y / max(wid, 0.1), (z - zc) / max(hz, 0.1)))
    disp = 0.0
    head = smooth(operc_x(hn) - 1.0, operc_x(hn) + 1.0, x)
    sc_h, sc_rim = scale_at(x, z) if q > 0.4 else (0.0, 0.0)
    if q <= 0.4:
        sc_h2, sc_rim = scale_at(x, z)
    scaly = (1 - head) * smooth(-48.0, -42.0, x) * (1 - smooth(0.93, 0.99, abs(hn)))
    amp = 0.55 if q >= 0.99 else (0.35 if q > 0.4 else 0.0)
    disp += amp * sc_h * scaly
    # gill cover: a groove along its edge and the cover standing a little proud of the body
    od = x - operc_x(hn)
    disp += (-0.75 * math.exp(-(od / 0.7) ** 2) + 0.35 * smooth(-0.5, 2.5, od)) * (1 - smooth(0.75, 0.95, abs(hn)))
    # mouth crease
    md = mouth_dist(x, hn, hz)
    disp -= 0.9 * math.exp(-(md / 0.8) ** 2) * smooth(41.0, 44.0, x)
    # eye socket bulge
    ed = math.sqrt((x - EYE_X) ** 2 + ((hn - EYE_HN) * hz) ** 2)
    disp += 1.3 * math.exp(-(ed / 5.5) ** 2)
    p = add(p, mul(dirv, disp * env))

    # ---- colour
    belly, flank, back, ridge = hexc(0xeef0ec), hexc(0xd5dbd6), hexc(0xa9a77a), hexc(0x7f7d52)
    col = mix(belly, flank, smooth(-0.95, -0.2, hn))
    col = mix(col, back, smooth(0.4, 0.9, hn))
    col = mix(col, ridge, smooth(0.86, 1.0, hn))
    # pearly sheen and pink throat
    sheen = fbm((x, z, y), 0.07, 2, 5)
    col = mix(col, hexc(0xc9d6e8), 0.35 * smooth(-0.1, 0.6, sheen) * (1 - smooth(0.2, 0.7, hn)))
    col = mix(col, hexc(0xf0d6cf), 0.55 * smooth(-0.6, -0.95, hn) * smooth(30.0, 44.0, x))
    # scales: darker free edges, lighter crowns
    col = mix(col, mul(col, 0.72), sc_rim * scaly * 0.9)
    col = mix(col, add(mul(col, 0.85), (0.15, 0.15, 0.15)), sc_h * scaly * 0.35)
    # lateral line: a row of pale dots
    ll_z = zc + hz * 0.55
    if x < operc_x(0.5) - 1 and x > -42:
        dz = z - (ll_z - (x + 42) * 0.02)
        dd = (math.fmod(x + 100.0, 2.3) - 1.15)
        col = mix(col, hexc(0xf4f2e4), 0.7 * math.exp(-(dz / 0.55) ** 2) * math.exp(-(dd / 0.5) ** 2))
    # black bars
    col = mix(col, BLACK, bar_amount(x, hn) * 0.96)
    # gill cover edge line
    col = mix(col, hexc(0x5f5a48), 0.6 * math.exp(-(od / 0.6) ** 2) * (1 - smooth(0.75, 0.95, abs(hn))))
    # lips and mouth crease
    col = mix(col, hexc(0xe9d9d0), 0.6 * math.exp(-(md / 1.6) ** 2) * smooth(41.0, 44.0, x))
    col = mix(col, hexc(0x3a3232), 0.9 * math.exp(-(md / 0.55) ** 2) * smooth(41.0, 44.0, x))
    # nostrils
    for nx, nh in ((46.8, 0.46), (45.2, 0.48)):
        nd = math.sqrt((x - nx) ** 2 + ((hn - nh) * hz) ** 2)
        col = mix(col, hexc(0x2a2a26), 0.85 * math.exp(-(nd / 0.45) ** 2))
    # fine speckle on the back
    sp = vnoise(x * 1.3, y * 1.3, z * 1.3, 31)
    col = mix(col, mul(col, 0.8), smooth(0.55, 0.8, sp) * smooth(0.3, 0.8, hn) * 0.6)
    return p, col

def build_fish(q):
    m = Mesh(); glass = Mesh()
    nu = max(24, int(128 * q)); nv = max(24, int(150 * q))
    # body: v along x (tail -> snout), u around (phi)
    def f(u, v):
        x = X0 + (X1 - X0) * v
        p, c = body_point(x, u * 2 * math.pi, q)
        return to_pivot(p), c
    m.grid(nu, nv, f, True, True, True)

    def surf(x, hn, side):
        top, bot, wid = body_top(x), body_bot(x), body_wid(x)
        zc = (top + bot) / 2; hz = (top - bot) / 2
        c = math.sqrt(max(0.0, 1 - hn * hn))
        return (x, side * wid * c ** 0.78, zc + hz * hn)

    # ---- eyes: an iris-painted ball in a socket, a glass cornea and a glint
    for side in (-1, 1):
        sp = surf(EYE_X, EYE_HN, side)
        axis = norm((0.42, side * 0.85, 0.32))
        centre = add(sp, mul(axis, -1.2))
        R = 4.4
        u_, w_ = frame(axis)
        def eye_col(d, p, axis=axis, u_=u_, w_=w_):
            a = dot(d, axis)
            ang = math.acos(clamp(a, -1.0, 1.0))
            if ang < 0.36: return hexc(0x0b0b0d)
            if ang < 0.42: return hexc(0x2c2112)
            if ang < 0.78:
                k = (ang - 0.42) / 0.36
                streak = 0.5 + 0.5 * math.sin(math.atan2(dot(d, w_), dot(d, u_)) * 22)
                c = mix(hexc(0xe0b23c), hexc(0x9a6520), k)
                return mix(c, mul(c, 0.75), streak * 0.5)
            if ang < 0.86: return hexc(0x3b3326)
            return hexc(0xc9ccc4)
        def eye_f(u, v, centre=centre, axis=axis, u_=u_, w_=w_, eye_col=eye_col):
            th = u * 2 * math.pi; ph = math.pi * v
            d = add(add(mul(u_, math.sin(ph) * math.cos(th)), mul(w_, math.sin(ph) * math.sin(th))), mul(axis, -math.cos(ph)))
            pl = add(centre, mul(d, R))
            return to_pivot(pl), eye_col(d, pl)
        m.grid(max(12, int(40 * q)), max(10, int(30 * q)), eye_f, True, True, True)
        # socket rim
        def rim_f(u, v, centre=centre, axis=axis, u_=u_, w_=w_):
            th = u * 2 * math.pi; ph = v * 2 * math.pi
            ring = add(mul(u_, math.cos(ph)), mul(w_, math.sin(ph)))
            rr = R * 0.98 + 0.75 * math.cos(th)
            pl = add(add(centre, mul(axis, 1.8 + 0.75 * math.sin(th))), mul(ring, rr))
            return to_pivot(pl), mix(hexc(0x8d8a62), hexc(0xb9b48a), 0.5 + 0.5 * math.sin(th))
        m.grid(max(8, int(14 * q)), max(16, int(48 * q)), rim_f, True, False, False)
        # glint
        g = add(centre, mul(norm(add(axis, (0.25, 0.0, 0.55))), R + 0.15))
        sphere(m, to_pivot(g), (0.55, 0.55, 0.55), 10, 8, hexc(0xffffff))
        # cornea (see-through)
        def cor_f(u, v, centre=centre, axis=axis, u_=u_, w_=w_):
            th = u * 2 * math.pi; ph = math.pi * 0.5 * v + 0.0
            d = add(add(mul(u_, math.sin(ph) * math.cos(th)), mul(w_, math.sin(ph) * math.sin(th))), mul(axis, math.cos(ph)))
            pl = add(centre, mul(d, R + 0.45))
            return to_pivot(pl), (1.0, 1.0, 1.0)
        glass.grid(max(12, int(32 * q)), max(6, int(12 * q)), cor_f, True, True, False)

    # ---- fins
    finbase, findark, finedge = hexc(0xc4b35e), hexc(0x24221c), hexc(0x0f0f0f)
    def dark_fin(s, r, ridge, lo=0.42):
        c = mix(finbase, findark, smooth(lo, lo + 0.2, r))
        c = mix(c, hexc(0xe4dcae), 0.5 * smooth(0.94, 1.0, r))       # pale margin
        return mix(c, mul(c, 0.7), 0.5 * smooth(0.2, 0.9, ridge))      # rays darker
    # dorsal: spiny front, soft lobe, set far back
    def d_B(s):
        x = -6 - 32 * s
        return to_pivot((x, 0.0, body_top(x) - 1.2))
    def d_E(s):
        x = -6 - 32 * s
        if s < 0.32:
            h = 5.5 + 7.0 * s / 0.32
            back = 0.35
        else:
            k = (s - 0.32) / 0.68
            h = 12.5 + 5.5 * math.sin(math.pi * min(1.0, k * 1.15)) - 6.0 * k * k
            back = 0.35 + 0.9 * k
        d = norm((-back, 0.0, 1.0))
        return to_pivot(add((x, 0.0, body_top(x) - 1.2), mul(d, h)))
    ny = lambda s: (0.0, 1.0, 0.0)
    fin(m, d_B, d_E, ny, 0.45, 0.35, 13, dark_fin, max(10, int(16 * q)), max(16, int(70 * q)), scallop=0.06)
    for k in range(4):   # strong dorsal spines
        s = 0.03 + k * 0.08
        b = d_B(s); e = lerp(b, d_E(s), 1.08)
        tube(m, [b, lerp(b, e, 0.5), e], lambda t: 0.75 * (1 - t) + 0.15, max(6, int(10 * q)), max(4, int(10 * q)),
             lambda t, a, p: mix(hexc(0xd9d3b4), hexc(0x2b2922), smooth(0.4, 0.8, t)))
    # anal fin
    def a_B(s):
        x = -2 - 33 * s
        return to_pivot((x, 0.0, body_bot(x) + 1.2))
    def a_E(s):
        x = -2 - 33 * s
        if s < 0.25:
            h = 4.5 + 6.5 * s / 0.25; back = 0.3
        else:
            k = (s - 0.25) / 0.75
            h = 11.0 + 7.0 * math.sin(math.pi * min(1.0, k * 1.1)) - 6.5 * k * k
            back = 0.3 + 0.95 * k
        d = norm((-back, 0.0, -1.0))
        return to_pivot(add((x, 0.0, body_bot(x) + 1.2), mul(d, h)))
    fin(m, a_B, a_E, ny, 0.45, 0.35, 12, dark_fin, max(10, int(16 * q)), max(16, int(64 * q)), scallop=0.06)
    for k in range(3):
        s = 0.03 + k * 0.08
        b = a_B(s); e = lerp(b, a_E(s), 1.08)
        tube(m, [b, lerp(b, e, 0.5), e], lambda t: 0.7 * (1 - t) + 0.15, max(6, int(10 * q)), max(4, int(10 * q)),
             lambda t, a, p: mix(hexc(0xd9d3b4), hexc(0x2b2922), smooth(0.4, 0.8, t)))
    # tail: a broad, slightly notched fan
    def c_B(s):
        return to_pivot((-45.5, 0.0, -5.6 + 11.2 * s))
    def c_E(s):
        th = (s - 0.5) * 1.55
        ln = 19.5 + 4.0 * abs(2 * s - 1) ** 1.6 - 1.2 * math.cos(math.pi * (2 * s - 1))
        return to_pivot((-45.5 - ln * math.cos(th), 0.0, ln * math.sin(th) * 1.05))
    def tail_col(s, r, ridge):
        c = mix(hexc(0xc8b862), hexc(0x8c8450), smooth(0.35, 0.85, r))
        c = mix(c, hexc(0x2a281f), smooth(0.86, 0.97, r))
        c = mix(c, mul(c, 0.72), 0.55 * smooth(0.2, 0.9, ridge))
        return mix(c, hexc(0x1d1c18), 0.6 * smooth(0.0, 0.25, r) * (1 - smooth(0.25, 0.5, r)) * 0.0)
    fin(m, c_B, c_E, ny, 0.5, 0.4, 16, tail_col, max(10, int(16 * q)), max(18, int(80 * q)), scallop=0.05)
    # pectoral fins: pale, low behind the gill cover, laid back along the flank
    for side in (-1, 1):
        def p_B(s, side=side):
            hn = -0.30 + 0.16 * s
            return to_pivot(add(surf(OPERC_X - 3.0, hn, side), (0.0, -side * 0.6, 0.0)))
        def p_E(s, side=side):
            b = p_B(s)
            ln = 11.0 + 3.5 * math.sin(math.pi * s)
            d = rot(norm((-1.0, side * 0.42, -0.35 + 0.7 * (s - 0.5))), 0.0, FISH_TILT)
            return add(b, mul(d, ln))
        def p_N(s, side=side):
            return rot(norm((0.25, side * 1.0, 0.1)), 0.0, FISH_TILT)
        fin(m, p_B, p_E, p_N, 0.3, 0.25, 10, lambda s, r, ridge: mix(mix(hexc(0xe9dfa0), hexc(0xd4c27a), r), hexc(0xb8a862), 0.4 * smooth(0.2, 0.9, ridge)),
            max(8, int(12 * q)), max(10, int(36 * q)), scallop=0.05)
        # pelvic fin with its white spine
        def v_B(s, side=side):
            x = 16.0 - 4.0 * s
            return to_pivot((x, side * 2.6, body_bot(x) + 1.5))
        def v_E(s, side=side):
            x = 16.0 - 4.0 * s
            ln = 8.5 - 2.0 * s
            return to_pivot(add((x, side * 2.6, body_bot(x) + 1.5), mul(norm((-1.0, side * 0.25, -0.75)), ln)))
        fin(m, v_B, v_E, lambda s, side=side: (0.0, 1.0, 0.0), 0.3, 0.2, 6,
            lambda s, r, ridge: mix(hexc(0xe7e2c6), hexc(0xc9bb7c), r), max(8, int(10 * q)), max(8, int(20 * q)))
        b = v_B(0.0); e = v_E(0.0)
        tube(m, [b, lerp(b, e, 0.5), e], lambda t: 0.55 * (1 - t) + 0.12, max(6, int(8 * q)), max(4, int(8 * q)), hexc(0xf2efe4))

    mouth = to_pivot((X1 + 0.8, 0.0, (body_top(X1 - 1) + body_bot(X1 - 1)) / 2 + 0.6))
    return m, glass, mouth

# ------------------------------------------------------------------ the base (pivot 0)
def sand_h(x, y):
    r = math.hypot(x, y)
    h = 4.0 + 5.5 * math.exp(-(r / 15.0) ** 2)                                  # a mound of silt around the stump
    h += 0.35 * math.sin(0.55 * (x * 0.8 + y * 0.6) + 1.6 * fbm((x, y, 0.0), 0.05, 2, 2))   # ripples
    h += 0.7 * fbm((x, y, 3.0), 0.09, 3, 4)
    return h

def bark_col(p, ridge, seed=0):
    c = mix(hexc(0x55453a), hexc(0x8c7862), 0.5 + 0.5 * ridge)
    c = mix(c, hexc(0x9a8670), 0.35 * smooth(0.3, 0.8, fbm(p, 0.15, 2, 40 + seed)))
    lich = fbm(p, 0.11, 3, 60 + seed)
    c = mix(c, hexc(0xa3ab8e), 0.75 * smooth(0.35, 0.5, lich))
    return c

def build_base(q):
    m = Mesh()
    rnd = random.Random(5)
    # ---- sand puck: u around, v from the centre out over the rim and back under
    RS = 41.5
    def sand_f(u, v):
        a = u * 2 * math.pi
        if v <= 0.8:
            r = RS * (v / 0.8) ** 0.9
            x, y = r * math.cos(a), r * math.sin(a)
            z = sand_h(x, y) * (1 - smooth(RS - 3.0, RS, r) * 0.55)
        elif v <= 0.92:
            k = (v - 0.8) / 0.12
            r = RS + 1.6 * math.sin(k * math.pi * 0.5)
            x, y = r * math.cos(a), r * math.sin(a)
            z = sand_h(RS * math.cos(a), RS * math.sin(a)) * 0.45 * (1 - k)
        else:
            k = (v - 0.92) / 0.08
            r = (RS + 1.6) * (1 - k)
            x, y = r * math.cos(a), r * math.sin(a); z = 0.0
        p = (x, y, z)
        n = fbm((x, y, 7.0), 0.12, 3, 11)
        c = mix(hexc(0xd9c59b), hexc(0xe8d8b4), 0.5 + 0.8 * n)
        c = mix(c, hexc(0xb59d74), 0.6 * math.exp(-(math.hypot(x, y) / 16.0) ** 2))      # damp silt by the stump
        c = mix(c, hexc(0xc7ae84), 0.4 * smooth(0.2, 0.5, fbm((x, y, 1.0), 0.04, 2, 13)))
        g = vnoise(x * 1.7, y * 1.7, 0.5, 21)
        c = mix(c, hexc(0x8d7b62), smooth(0.62, 0.75, g) * 0.8)                           # grains
        c = mix(c, hexc(0xf5ecd8), smooth(0.62, 0.75, -g) * 0.6)
        return p, c
    m.grid(max(32, int(100 * q)), max(20, int(46 * q)), sand_f, True, True, True)

    # ---- the mangrove stump
    def trunk_r(z):
        return curve1([(0.0, 15.0), (6.0, 12.5), (14.0, 10.2), (26.0, 9.2), (38.0, 8.8), (41.0, 8.8)], z)
    TOPZ = 40.0
    def trunk_f(u, v):
        a = u * 2 * math.pi
        if v <= 0.86:
            z = 2.0 + (TOPZ - 2.0) * (v / 0.86)
            r = trunk_r(z)
            p0 = (r * math.cos(a), r * math.sin(a), z)
            furrow = math.sin(11 * a + 0.12 * z + 2.2 * fbm(p0, 0.08, 2, 3))
            r += 0.8 * furrow + 1.1 * fbm(p0, 0.12, 3, 7)
            # the cut tilts a little and the rim is chipped
            z += 0.0
            return (r * math.cos(a), r * math.sin(a), z), bark_col(p0, furrow)
        k = (v - 0.86) / 0.14
        r0 = trunk_r(TOPZ)
        r = r0 * (1 - k)
        p0 = (r0 * math.cos(a), r0 * math.sin(a), TOPZ)
        rim = 1.1 * fbm(p0, 0.12, 3, 7) + 0.8 * math.sin(11 * a + 0.12 * TOPZ + 2.2 * fbm(p0, 0.08, 2, 3))
        r = (r0 + rim) * (1 - k) if k < 0.12 else r
        x, y = r * math.cos(a), r * math.sin(a)
        z = TOPZ + 0.9 + 0.08 * x - 1.2 * smooth(0.0, 0.12, k) * 0 + 0.5 * fbm((x, y, 0.0), 0.2, 2, 8) - 0.9 * (k < 0.06)
        rr = math.hypot(x, y)
        ring = math.sin(rr * 2.3 + 2.5 * fbm((x, y, 2.0), 0.1, 2, 9))
        c = mix(hexc(0xa47b4c), hexc(0xc89f6c), 0.5 + 0.5 * ring)
        c = mix(c, hexc(0x7a5532), smooth(4.0, 0.5, rr) * 0.6)
        c = mix(c, hexc(0x4a3526), smooth(r0 - 2.2, r0 - 0.6, rr))
        crack = abs(math.sin(math.atan2(y, x) * 3 + 0.7)) < 0.04 and rr < r0 - 2
        if crack: c = mul(c, 0.55)
        if k < 0.06: c = bark_col(p0, 0.0)
        return (x, y, z), c
    m.grid(max(24, int(80 * q)), max(20, int(52 * q)), trunk_f, True, False, True)

    # ---- prop roots arching out of the stump into the sand
    roots = []
    for i, (a, h, rend, lift) in enumerate([(0.35, 30, 35, 0), (1.4, 27, 32, 0), (2.45, 31, 36, 0), (3.5, 26, 31, 0),
                                            (4.5, 29, 35, 0), (5.5, 27, 33, 0)]):
        a += rnd.uniform(-0.12, 0.12)
        ca, sa = math.cos(a), math.sin(a)
        wob = rnd.uniform(-3, 3)
        perp = (-sa, ca, 0.0)
        hs = h - 8
        pts = [(ca * 5, sa * 5, hs - 2), (ca * 10, sa * 10, h - 1.5), (ca * 16, sa * 16, h + 0.5), (ca * 22, sa * 22, h - 3),
               (ca * (rend - 5), sa * (rend - 5), h * 0.5), (ca * (rend - 1.5), sa * (rend - 1.5), 6), (ca * rend, sa * rend, -1.5)]
        pts = [add(p, mul(perp, wob * math.sin(k / 6 * math.pi))) for k, p in enumerate(pts)]
        roots.append(pts)
        r0 = rnd.uniform(3.6, 4.3)
        def rad(t, r0=r0): return r0 * (1 - 0.35 * t) + 1.0 * smooth(0.85, 1.0, t) + 1.5 * smooth(0.12, 0.0, t)
        def warp(t, ang, c, i=i): return 0.45 * math.sin(6 * ang + 3 * t) + 0.5 * fbm(c, 0.2, 2, 70 + i)
        def rcol(t, ang, p, i=i):
            c = bark_col(p, math.sin(6 * ang + 3 * t), i)
            return mix(c, hexc(0x3d3226), 0.55 * smooth(0.85, 1.0, t))   # wet, muddy where it meets the sand
        tube(m, pts, rad, max(8, int(16 * q)), max(14, int(48 * q)), rcol, warp=warp, caps=False)
        # a thinner rootlet off the arch
        b = catmull(pts, 0.62)
        e = add(b, (ca * 6 + perp[0] * 4 * (1 if i % 2 else -1), sa * 6 + perp[1] * 4 * (1 if i % 2 else -1), -b[2] - 1))
        mid = add(lerp(b, e, 0.5), (0.0, 0.0, 3.0))
        tube(m, [b, mid, e], lambda t: 1.6 * (1 - 0.5 * t), max(6, int(10 * q)), max(6, int(20 * q)),
             lambda t, ang, p, i=i: bark_col(p, math.sin(5 * ang), i + 3), caps=True)

    # ---- barnacles and oysters low on the roots
    def barnacle(at, up, size, seed):
        u_, w_ = frame(up)
        def f(u, v, at=at, up=up, u_=u_, w_=w_):
            a = u * 2 * math.pi
            plates = 1 + 0.12 * math.cos(6 * a)
            if v < 0.55:
                k = v / 0.55; r = size * (1.0 - 0.45 * k) * plates; h = size * 1.1 * k; c = mix(hexc(0xd8d0bd), hexc(0xf1ece0), k)
                c = mix(c, hexc(0xa79f8f), 0.5 * (0.5 + 0.5 * math.cos(6 * a)))
            elif v < 0.75:
                k = (v - 0.55) / 0.2; r = size * 0.55 * (1 - 0.6 * k) * plates; h = size * 1.1; c = hexc(0xe9e3d3)
            else:
                k = (v - 0.75) / 0.25; r = size * 0.22 * (1 - k); h = size * (1.1 - 0.6 * k); c = hexc(0x2a231e)
            p = add(add(at, mul(up, h)), add(mul(u_, r * math.cos(a)), mul(w_, r * math.sin(a))))
            return p, c
        m.grid(max(8, int(16 * q)), max(6, int(12 * q)), f, True, False, True)
    for i, pts in enumerate(roots):
        for k in range(4):
            t = 0.7 + 0.07 * k + rnd.uniform(-0.02, 0.02)
            c = catmull(pts, t)
            tg = norm(sub(catmull(pts, t + 0.01), catmull(pts, t - 0.01)))
            u_, w_ = frame(tg)
            a = rnd.uniform(0, 2 * math.pi)
            out = norm(add(mul(u_, math.cos(a)), mul(w_, math.sin(a))))
            if out[2] < -0.3: out = norm((out[0], out[1], abs(out[2])))
            barnacle(add(c, mul(out, 2.2)), out, rnd.uniform(0.9, 1.5), i * 10 + k)
    for k in range(9):   # barnacles around the stump's foot
        a = k / 9 * 2 * math.pi + rnd.uniform(-0.2, 0.2); z = rnd.uniform(6, 16)
        r = trunk_r(z) + 0.4
        out = (math.cos(a), math.sin(a), 0.25)
        barnacle((r * math.cos(a), r * math.sin(a), z), norm(out), rnd.uniform(1.0, 1.6), 100 + k)
    for k in range(3):   # oysters
        a = 0.8 + k * 2.1; r = 19 + 3 * k
        x, y = r * math.cos(a), r * math.sin(a)
        def oy(d, p, a=a):
            ring = math.sin(math.hypot(p[0], p[1]) * 4.0 + 6 * math.atan2(d[1], d[0]))
            return mix(hexc(0x7f7380), hexc(0xb9adb4), 0.5 + 0.5 * ring) if d[2] > -0.2 else hexc(0x6d6070)
        sphere(m, (x, y, sand_h(x, y) + 0.6), (3.4, 2.5, 1.1), max(10, int(24 * q)), max(8, int(14 * q)), oy,
               warp=lambda d: 1 + 0.12 * math.sin(9 * math.atan2(d[1], d[0])) * (1 - abs(d[2])), yaw=a)

    # ---- stones round the rim (grey: the game gives them the stone crust)
    for k, (a, r, s) in enumerate([(0.9, 33, 6.5), (2.7, 35, 5.5), (4.4, 34, 7.0), (5.9, 36, 5.0), (1.8, 37, 4.0)]):
        x, y = r * math.cos(a), r * math.sin(a)
        greys = [0x9a948c, 0x8b857e, 0xa8a196]
        def scol(d, p, k=k, greys=greys):
            c = mix(hexc(greys[k % 3]), hexc(0x6f6a64), smooth(0.1, 0.6, fbm(p, 0.25, 2, 200 + k)))
            return mix(c, hexc(0x66704c), 0.6 * smooth(0.5, 0.75, d[2] + 0.3 * fbm(p, 0.3, 2, 210 + k)))   # moss on top
        sphere(m, (x, y, sand_h(x, y) + s * 0.2), (s * 1.3, s, s * 0.75), max(12, int(28 * q)), max(8, int(20 * q)), scol,
               warp=lambda d, k=k: 1 + 0.16 * fbm(mul(d, 3.0), 1.0, 3, 300 + k), yaw=a)

    # ---- mangrove seedlings (propagules) with a crown of leaves
    def leaf(base, direction, ln, wd, seed, col0=0x3a5530, col1=0x5d7842):
        d = norm(direction); side, _ = frame(d)
        up = norm(cross(d, side))
        def f(u, v):
            a = u * 2 * math.pi
            t = v
            w = wd * math.sin(math.pi * t) ** 0.8 * (1 - 0.2 * t)
            sx = math.cos(a); sy = math.sin(a)
            p = add(base, mul(d, ln * t))
            p = add(p, mul(side, w * sx))
            p = add(p, mul(up, 0.25 * sy * (1 - t) + 0.9 * w / wd * (1 - sx * sx) * 0.6 - 1.2 * t * t))
            mid = math.exp(-(sx * w / 0.35) ** 2) if w > 0 else 1
            c = mix(hexc(col0), hexc(col1), 0.5 + 0.5 * sy)
            c = mix(c, hexc(0x9aa36e), 0.5 * mid)
            c = mix(c, hexc(0xb29a45), 0.5 * smooth(0.75, 1.0, t) * (seed % 2))
            return p, c
        m.grid(max(8, int(14 * q)), max(6, int(14 * q)), f, True, False, False)
    for k, (a, r, h, tilt) in enumerate([(2.45, 30, 17, 0.2), (5.25, 27, 14, -0.15)]):
        x, y = r * math.cos(a), r * math.sin(a)
        b = (x, y, sand_h(x, y) - 1.0)
        top = add(b, (math.cos(a) * h * 0.18 + tilt * 3, math.sin(a) * h * 0.18, h))
        tube(m, [b, lerp(b, top, 0.5), top], lambda t: 1.4 * (1 - 0.35 * t) + 0.3 * math.sin(t * 9) * 0.2, max(8, int(12 * q)), max(8, int(20 * q)),
             lambda t, ang, p: mix(hexc(0x5b4a2a), hexc(0x6f7e3a), smooth(0.2, 0.9, t)))
        for j in range(4):
            la = a + j * 1.6 + 0.4
            leaf(add(top, (0.0, 0.0, -0.3)), (math.cos(la), math.sin(la), 0.55 - 0.1 * j), 8.5 - j * 0.8, 2.6 - 0.2 * j, k * 4 + j)
    # fallen leaves on the sand
    for k, (a, r) in enumerate([(0.2, 24), (3.6, 21), (4.9, 38)]):
        x, y = r * math.cos(a), r * math.sin(a)
        leaf((x, y, sand_h(x, y) + 0.5), (math.cos(a + 1.9), math.sin(a + 1.9), 0.05), 7.0, 2.4, k + 1, 0x8a7a34, 0xb09a4a)

    # ---- seagrass blades
    for k in range(7):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(17, 37)
        x, y = r * math.cos(a), r * math.sin(a)
        for j in range(3):
            ba = rnd.uniform(0, 2 * math.pi); h = rnd.uniform(9, 16)
            b0 = (x + math.cos(ba) * 0.9, y + math.sin(ba) * 0.9, sand_h(x, y) - 0.5)
            bend = (math.cos(ba) * h * 0.35, math.sin(ba) * h * 0.35, 0.0)
            path = [b0, add(b0, add(mul(bend, 0.2), (0.0, 0.0, h * 0.5))), add(b0, add(bend, (0.0, 0.0, h)))]
            nrm_ = norm((-math.sin(ba), math.cos(ba), 0.0))
            def B(s, path=path): return catmull(path, s * 0.02)
            def E(s, path=path, nrm_=nrm_):
                return add(catmull(path, s), mul(cross(nrm_, (0.0, 0.0, 1.0)), 0.0))
            def bl_f(u, v, path=path, nrm_=nrm_):
                a2 = u * 2 * math.pi
                c = catmull(path, v)
                w = 0.85 * (1 - v * 0.75)
                side = norm(cross(nrm_, (0.0, 0.0, 1.0)))
                p = add(c, add(mul(side, w * math.cos(a2)), mul(nrm_, 0.18 * math.sin(a2))))
                col = mix(hexc(0x4a6e38), hexc(0x7d9a52), v)
                col = mix(col, hexc(0xb9a554), smooth(0.85, 1.0, v) * 0.7)
                return p, col
            m.grid(max(6, int(8 * q)), max(6, int(14 * q)), bl_f, True, False, False)

    # ---- shells: a ribbed scallop and a cone snail
    for k, (a, r) in enumerate([(1.1, 28), (4.0, 31)]):
        x, y = r * math.cos(a), r * math.sin(a)
        def shell_f(u, v, x=x, y=y, a=a):
            th = (u - 0.5) * 2.4; ph = v * math.pi * 0.5
            rr = 3.4 * math.sin(ph) * (1 + 0.07 * math.cos(16 * th))
            px, py = rr * math.cos(th + a), rr * math.sin(th + a)
            pz = 1.6 * math.cos(ph)
            c = mix(hexc(0xf3dcc6), hexc(0xd98f78), 0.5 + 0.5 * math.cos(16 * th))
            c = mix(c, hexc(0xb5604c), smooth(0.6, 1.0, math.sin(rr * 2.5)) * 0.4)
            return (x + px, y + py, sand_h(x, y) + pz), c
        m.grid(max(8, int(24 * q)), max(6, int(10 * q)), shell_f, False, True, False)
    x, y = 36 * math.cos(3.3), 36 * math.sin(3.3)
    tube(m, [(x, y, sand_h(x, y) + 1.2), (x + 2.2, y + 1.0, sand_h(x, y) + 1.6), (x + 4.6, y + 2.0, sand_h(x, y) + 1.2)],
         lambda t: 1.9 * math.sin(math.pi * min(1.0, t * 0.85 + 0.15)) + 0.2, max(8, int(14 * q)), max(8, int(18 * q)),
         lambda t, ang, p: mix(hexc(0x8a5a3c), hexc(0xe6cfa6), 0.5 + 0.5 * math.sin(t * 30 + ang)))

    # ---- the archerfish's prey: a little beetle on the stump
    bx, by = 5.5, -4.0
    bz = TOPZ + 1.2 + 0.08 * bx
    def beetle(d, p):
        if d[0] > 0.55: return hexc(0x161616)
        c = hexc(0xc8281e)
        sp = [(0.2, 0.5), (-0.4, 0.45), (0.2, -0.5), (-0.4, -0.45), (-0.1, 0.0)]
        for sx, sy in sp:
            if (d[0] - sx) ** 2 + (d[1] - sy) ** 2 < 0.045 and d[2] > 0.2: return hexc(0x111111)
        if abs(d[1]) < 0.06 and d[2] > 0.3: return hexc(0x3a0c08)
        return c if d[2] > -0.2 else hexc(0x1a1a1a)
    sphere(m, (bx, by, bz + 1.0), (2.0, 1.5, 1.05), max(10, int(20 * q)), max(8, int(14 * q)), beetle, yaw=0.6)
    sphere(m, add((bx, by, bz + 0.9), rot((2.0, 0.0, 0.0), 0.6)), (0.8, 0.85, 0.65), 10, 8, hexc(0x141414), yaw=0.6)
    return m

# ------------------------------------------------------------------ the water-jet shot (pivot 0, +x forward)
def build_shot(q):
    m = Mesh(); glass = Mesh()
    rnd = random.Random(3)
    # the slug of water: a teardrop, look 1 so crits can tint it
    def slug_r(x):
        return curve1([(12.0, 0.0), (14.0, 1.8), (20.0, 3.4), (30.0, 5.4), (37.0, 6.0), (42.0, 4.8), (45.5, 0.0)], x)
    def slug_f(u, v, grow=1.0):
        x = 12.0 + 33.5 * v
        a = u * 2 * math.pi
        r = slug_r(x) * grow
        r *= 1 + 0.06 * math.sin(3 * a + x * 0.4) * smooth(12.0, 30.0, x)
        return (x, r * math.cos(a), r * math.sin(a)), (1.0, 1.0, 1.0)
    m.grid(max(12, int(40 * q)), max(12, int(40 * q)), slug_f, True, True, True, look=1)
    # the trailing stream: twisting, beaded, white streaks
    path = []
    for k in range(13):
        t = k / 12; x = 16 - 66 * t
        path.append((x, 1.0 * math.sin(t * 7.0) * t, 1.0 * math.cos(t * 6.0) * t - 0.2 * t))
    def srad(t): return (3.6 * (1 - t) ** 1.2 + 0.5) * (1 + 0.18 * math.sin(t * 40) ** 2)
    def scol(t, ang, p):
        c = mix(hexc(0xbfe6ff), hexc(0x6eb8ea), t)
        streak = 0.5 + 0.5 * math.sin(ang * 2 + t * 18)
        c = mix(c, hexc(0xffffff), smooth(0.85, 1.0, streak) * (1 - t) * 0.9)
        return c
    tube(m, path, srad, max(8, int(20 * q)), max(16, int(60 * q)), scol)
    # spray: droplets around and behind the slug, streaked backward
    drops = []
    for k in range(10):   # a crown thrown off the slug's sides
        a = k / 10 * 2 * math.pi + rnd.uniform(-0.2, 0.2)
        r = 6.6 + rnd.uniform(-0.5, 0.8)
        drops.append(((24 + rnd.uniform(-2, 2), r * math.cos(a), r * math.sin(a)), rnd.uniform(0.7, 1.2)))
    for k in range(16):   # loose droplets along the stream
        t = rnd.uniform(0.1, 1.0); c = catmull(path, t)
        a = rnd.uniform(0, 2 * math.pi); r = srad(t) + rnd.uniform(1.5, 4.5)
        drops.append((add(c, (0.0, r * math.cos(a), r * math.sin(a))), rnd.uniform(0.4, 1.0) * (1.2 - 0.6 * t)))
    for at, s in drops:
        sphere(m, at, (s * 2.4, s, s), max(8, int(12 * q)), max(6, int(8 * q)),
               lambda d, p: mix(hexc(0x9fd6f6), hexc(0xffffff), smooth(0.2, 0.9, d[2] + 0.3 * d[0])))
    # see-through water skin over the slug and the start of the stream
    glass.grid(max(12, int(36 * q)), max(12, int(36 * q)), lambda u, v: slug_f(u, v, 1.22), True, True, True, look=0)
    # a bright glint along the top of the slug
    sphere(glass, (36.0, -1.5, 5.2), (5.0, 1.0, 0.6), 12, 8, (1.0, 1.0, 1.0), look=1, pitch=-0.15)
    return m, glass

# ------------------------------------------------------------------ writing ATDM
def srgb_to_linear(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def palette(m, n=14):
    """a few representative linear colours (k-means on a sample) for the no-vertex-colour fallback"""
    cols = [tuple(srgb_to_linear(x) for x in m.C[i]) for i in range(0, len(m.C), max(1, len(m.C) // 4000))]
    rnd = random.Random(1)
    cent = rnd.sample(cols, min(n, len(cols)))
    for _ in range(12):
        acc = [[0.0, 0.0, 0.0, 0] for _ in cent]
        for c in cols:
            best = min(range(len(cent)), key=lambda k: (c[0] - cent[k][0]) ** 2 + (c[1] - cent[k][1]) ** 2 + (c[2] - cent[k][2]) ** 2)
            a = acc[best]; a[0] += c[0]; a[1] += c[1]; a[2] += c[2]; a[3] += 1
        cent = [(a[0] / a[3], a[1] / a[3], a[2] / a[3]) if a[3] else cent[k] for k, a in enumerate(acc)]
    return cent

def lod_blob(m):
    N = m.normals()
    out = bytearray()
    out += struct.pack('<II', len(m.P), len(m.T) * 3)
    for p in m.P: out += struct.pack('<3f', *p)
    for n in N: out += struct.pack('<4b', int(round(n[0] * 127)), int(round(n[1] * 127)), int(round(n[2] * 127)), 0)
    for c, l in zip(m.C, m.L):
        out += struct.pack('<4B', int(round(clamp(c[0]) * 255)), int(round(clamp(c[1]) * 255)), int(round(clamp(c[2]) * 255)), l)
    for a, b, c in m.T: out += struct.pack('<3I', a, c, b)   # the game's winding
    return bytes(out)

def mesh_blob(pivot, solid, looks, lods, pal):
    out = bytearray()
    out += struct.pack('<BBBB', pivot, solid, len(lods), len(looks))
    for col, mat, flags, vert in looks:
        out += struct.pack('<4f', *col); out += struct.pack('<4B', mat, flags, vert, 0)
    out += struct.pack('<B', len(pal))
    for p in pal: out += struct.pack('<3f', *p)
    for L in lods: out += lod_blob(L)
    return bytes(out)

def write_atdm(path, blobs):
    raw = struct.pack('<H', len(blobs)) + b''.join(blobs)
    open(path, 'wb').write(b'ATDM' + struct.pack('<II', 1, len(raw)) + zlib.compress(raw, 9))

def read_blobs(path):
    """split an ATDM file into (pivot, solid, raw mesh bytes) without decoding the arrays"""
    f = open(path, 'rb').read(); d = zlib.decompress(f[12:]); at = 2
    (n,) = struct.unpack_from('<H', d, 0); out = []
    for _ in range(n):
        s = at
        pivot, solid, nl, nlooks = struct.unpack_from('<BBBB', d, at); at += 4 + nlooks * 20
        (npal,) = struct.unpack_from('<B', d, at); at += 1 + npal * 12
        for _ in range(nl):
            nv, ni = struct.unpack_from('<II', d, at); at += 8 + nv * 20 + ni * 4
        out.append((pivot, solid, d[s:at]))
    return out

VC_LOOK = [((1.0, 1.0, 1.0, 1.0), 0, 0, 1)]
QS = (1.0, 0.6, 0.34)

def main():
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    forms = sys.argv[2] if len(sys.argv) > 2 else None
    only = sys.argv[3] if len(sys.argv) > 3 else 'all'
    if only in ('all', 'tower'):
        bases = [build_base(q) for q in QS]
        fish = [build_fish(q) for q in QS]
        mouth = fish[0][2]
        for name, ms in (('base', bases), ('fish', [f[0] for f in fish]), ('cornea', [f[1] for f in fish])):
            print(name, [(len(x.P), len(x.T)) for x in ms])
        base_blob = mesh_blob(0, 1, VC_LOOK, bases, palette(bases[0]))
        blobs = [base_blob,
                 mesh_blob(1, 1, VC_LOOK, [f[0] for f in fish], palette(fish[0][0])),
                 mesh_blob(1, 0, [((0.92, 0.97, 1.0, 0.28), 2, 0, 0)], [f[1] for f in fish], [])]
        write_atdm(os.path.join(out, 'Harpoon.atdm'), blobs)
        print('mouth (Muzzle, relative to Anim):', ', '.join('%.1f' % v for v in mouth))
        if forms:
            for name in ('HarpoonSwordfish', 'HarpoonNarwhal'):
                old = read_blobs(os.path.join(forms, name + '.atdm'))
                write_atdm(os.path.join(out, name + '.atdm'), [base_blob] + [b for p, s, b in old if p != 0])
                print(name, 'kept', [(p, s) for p, s, b in old if p != 0])
    if only in ('all', 'shot'):
        shots = [build_shot(q) for q in QS]
        print('shot', [(len(s[0].P), len(s[0].T)) for s in shots], 'skin', [(len(s[1].P), len(s[1].T)) for s in shots])
        looks = [((1.0, 1.0, 1.0, 1.0), 0, 0, 1), ((0.45, 0.78, 1.0, 1.0), 0, 1, 0)]   # flag 1: the slug turns gold on crits
        write_atdm(os.path.join(out, 'ShotHarpoon.atdm'), [
            mesh_blob(0, 1, looks, [s[0] for s in shots], palette(shots[0][0], 6)),
            mesh_blob(0, 0, [((0.78, 0.93, 1.0, 0.35), 2, 0, 0), ((0.95, 0.98, 1.0, 1.0), 1, 0, 0)], [s[1] for s in shots], [])])

if __name__ == '__main__':
    main()
