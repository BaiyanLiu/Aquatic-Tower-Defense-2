"""whale_rear.py <src dir> <dst dir> [Model...]  -- rebuild the rear half of the humpback whales (and the Chorus calf).

The baked whales ended in a short teardrop with a thin rod-like stock laid along the top of the rear body, and a
round paddle of a fluke on the Tail pivot. This tool:
  * reshapes every body vertex behind the widest section (x < XA) onto a lofted surface: elliptical sections whose
    top line, belly line and half width run on Hermite curves from the original widest section down to a deep,
    side-flattened stock that ends at the tail joint J (zero slope there), then closes in a slightly shrunken
    half-spheroid cap. Each vertex keeps its angle around the section, so the dark back / pale belly colours stay.
    Small parts on the body pivot (tubercles, flank marks, calf stand) move with their nearest body vertex.
  * replaces the fluke mesh on the Tail pivot with a new tail built from a signed distance field: a joint spheroid
    (r, w, r) centred on the pivot -- rotating about Y leaves it unchanged, so the joint stays closed through the wag
    -- then a stock that holds the joint size for the first ~25 degrees of swing and tapers into wide, flat, swept,
    notched flukes with a scalloped trailing edge, all smooth-blended (surface nets + projection onto the field).
  * the Chorus calf gets the same rear loft in its own frame and a static new tail; its old fluke pieces are removed.
Colours: stock from the reshaped body ring at the joint, flukes from the old flukes (mapped by span / chord fraction).
The Tail pivot moves to J (the C++ pivot tables must say the same: tbl.pivot_world is read from them).
Not idempotent: run on the backups (Saved/ModelFixBackup_tail2_2026-12-20) only.
"""
import sys, os, numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'eyes_detail'))
import atdm, tbl
from comps import comps

BODY_PIVOT, TAIL_PIVOT = 1, 4

# mother: widest section at XA; joint J (= the new Tail pivot, world/Anim space); joint radii r (x and z), w (y)
MOTHER = dict(xa=0.0, blend=10.0, J=np.array([-44.0, 0.0, 75.0]), r=7.0, w=4.2, cap=0.96,
              top_slope=None)
# tail (local to the joint, x forward): stock holds the joint size for `hold`, tapers over `taper` to (hz_f, hy_f)
MTAIL = dict(r=7.0, w=4.2, hold=3.0, taper=9.0, hz_f=4.2, hy_f=2.7, end=6.0, hz_e=1.2, S=21.0, le0=-7.5, tip=-24.0, te0=-19.0,
             te_drop=5.0, notch=1.8, notch_w=0.08, t_root=1.9, t_tip=0.55, t_min=0.55, scallop=0.35, lift=1.0, k=2.5)
CALF = dict(xa=-23.5, blend=4.0, J=None, r=3.0, w=1.85, cap=0.96)


def scaled_tail(s, r, w):
    t = dict(MTAIL)
    for k in ('hold', 'taper', 'hz_f', 'hy_f', 'end', 'hz_e', 'S', 'le0', 'tip', 'te0', 'te_drop', 'notch', 't_root', 't_tip', 't_min', 'scallop', 'lift', 'k'):
        t[k] = MTAIL[k] * s
    t['r'], t['w'] = r, w
    return t


def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def hermite(t, a, b, ma=0.0, mb=0.0):
    """value from a (t=0) to b (t=1), slopes ma, mb per unit t"""
    t = np.clip(t, 0, 1)
    h00 = 2 * t ** 3 - 3 * t ** 2 + 1; h10 = t ** 3 - 2 * t ** 2 + t; h01 = -2 * t ** 3 + 3 * t ** 2; h11 = t ** 3 - t ** 2
    return h00 * a + h10 * ma + h01 * b + h11 * mb


# ---------------------------------------------------------------- section stats of the original body
def section_stats(P, lo, hi, step=1.0):
    xs = np.arange(lo, hi + step, step)
    out = np.full((len(xs), 4), np.nan)
    for i, x in enumerate(xs):
        s = np.abs(P[:, 0] - x) < max(step, 1.2)
        if s.sum() < 6: continue
        q = P[s]
        out[i] = [(q[:, 2].min() + q[:, 2].max()) / 2, (q[:, 1].min() + q[:, 1].max()) / 2,
                  (q[:, 2].max() - q[:, 2].min()) / 2, (q[:, 1].max() - q[:, 1].min()) / 2]
    for j in range(4):
        ok = ~np.isnan(out[:, j]); out[:, j] = np.interp(xs, xs[ok], out[ok, j])
    k = np.array([1, 2, 3, 2, 1.0]); k /= k.sum()
    for j in range(4):
        out[:, j] = np.convolve(np.pad(out[:, j], 2, mode='edge'), k, 'valid')
    return xs, out


class Loft:
    """the new rear body: sections from the original section at xa to the joint, then a cap"""

    def __init__(self, body, prm):
        self.p = prm
        xa, J, r, w = prm['xa'], prm['J'], prm['r'], prm['w']
        self.xs, self.st = section_stats(body, body[:, 0].min() - 1, xa + 6)
        zc, yc, hz, hy = [np.interp(xa, self.xs, self.st[:, j]) for j in range(4)]
        # slopes of the original lines at xa, per unit t (t runs 0..1 over xa..J.x, i.e. backwards)
        L = xa - J[0]
        d = 1.0
        def at(x, j): return np.interp(x, self.xs, self.st[:, j])
        top_s = ((at(xa - d, 0) + at(xa - d, 2)) - (zc + hz)) / d * L
        bot_s = ((at(xa - d, 0) - at(xa - d, 2)) - (zc - hz)) / d * L
        hy_s = (at(xa - d, 3) - hy) / d * L
        yc_s = (at(xa - d, 1) - yc) / d * L
        self.top = lambda t: hermite(t, zc + hz, J[2] + r, top_s * 0.5, 0)
        self.bot = lambda t: hermite(smoothstep(t) * 0.25 + t * 0.75, zc - hz, J[2] - r, bot_s * 0.5, 0)
        self.hy = lambda t: hermite(t, hy, w, hy_s * 0.5, 0)
        self.yc = lambda t: hermite(t, yc, J[1], yc_s * 0.5, 0)
        self.L = L
        self.xend = body[:, 0].min()
        self.uj = L / (xa - self.xend)

    def orig_section(self, x):
        return [np.interp(x, self.xs, self.st[:, j]) for j in range(4)]

    def surf(self, u, th, rho=1.0):
        """the loft surface at parameter u (0 = xa .. uj = joint .. 1 = cap tip), angle th; rho scales the section"""
        prm = self.p; J, r, w = prm['J'], prm['r'], prm['w']
        out = np.zeros((len(u), 3))
        rho = np.broadcast_to(np.asarray(rho, float), u.shape)
        tube = u < self.uj
        t = np.clip(u / self.uj, 0, 1)
        X = prm['xa'] - self.L * t
        top, bot = self.top(t), self.bot(t)
        zc, hz = (top + bot) / 2, (top - bot) / 2
        hy, yc = self.hy(t), self.yc(t)
        out[:, 0] = X
        out[:, 1] = yc + hy * np.cos(th) * rho
        out[:, 2] = zc + hz * np.sin(th) * rho
        c = ~tube
        if c.any():
            phi = (u[c] - self.uj) / (1 - self.uj) * np.pi / 2
            # the cap starts at the joint size and sinks just inside the tail's joint spheroid
            k = 1 - (1 - prm['cap']) * smoothstep(phi / 0.25)
            out[c, 0] = J[0] - r * k * np.sin(phi)
            out[c, 1] = J[1] + w * k * np.cos(phi) * np.cos(th[c]) * rho[c]
            out[c, 2] = J[2] + r * k * np.cos(phi) * np.sin(th[c]) * rho[c]
        return out

    def params(self, p):
        prm = self.p
        x = p[:, 0]
        zc0, yc0, hz0, hy0 = self.orig_section(x)
        th = np.arctan2((p[:, 2] - zc0) / np.maximum(hz0, 1e-3), (p[:, 1] - yc0) / np.maximum(hy0, 1e-3))
        u = np.clip((prm['xa'] - x) / (prm['xa'] - self.xend), 0, 1)
        return u, th

    def target(self, p, rho=1.0):
        """p: (n,3) original positions -> target positions on the loft (rho scales the section radius)"""
        u, th = self.params(p)
        out = self.surf(u, th, rho)
        wgt = smoothstep((self.p['xa'] - p[:, 0]) / self.p['blend'])
        return out, wgt, th

    def normals(self, p):
        """outward normals of the loft surface at the parameters of original positions p"""
        u, th = self.params(p)
        eu, et = 1e-4, 1e-3
        du = (self.surf(np.clip(u + eu, 0, 1), th) - self.surf(np.clip(u - eu, 0, 1), th))
        dt = self.surf(u, th + et) - self.surf(u, th - et)
        n = np.cross(du, dt)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        # outward: away from the section centre
        c = self.surf(u, th, 0.0)
        s = np.sign(((self.surf(u, th) - c) * n).sum(1))
        # at the cap tip the centre test degenerates: point backwards there
        s[s == 0] = 1
        return n * s[:, None]


# ---------------------------------------------------------------- the tail field (local frame: joint at 0, tail toward -x)
class Tail:
    def __init__(self, t):
        self.t = t
        S = t['S']
        # 2D outline of the flukes on a fine grid (x, y), signed distance (negative inside)
        self.g = g = 0.04 * S / 21.0 + 0.02
        x0, x1 = t['tip'] - 2, t['le0'] + 3
        y0, y1 = -S - 2, S + 2
        self.ox, self.oy = x0, y0
        gx = np.arange(x0, x1, g); gy = np.arange(y0, y1, g)
        X, Y = np.meshgrid(gx, gy, indexing='ij')
        le, te = self.edges(np.abs(Y) / S)
        inside = (X < le) & (X > te) & (np.abs(Y) < S)
        din = distance_transform_edt(inside) * g
        dout = distance_transform_edt(~inside) * g
        self.d2 = np.where(inside, -din + 0.5 * g, dout - 0.5 * g)

    def edges(self, eta):
        t = self.t
        eta = np.clip(eta, 0, 1)
        le = t['le0'] + (t['tip'] - t['le0']) * eta ** 1.6
        te = t['te0'] - t['te_drop'] * eta ** 2
        te = te + t['notch'] * np.clip(1 - eta / t['notch_w'], 0, 1) ** 2
        win = smoothstep((eta - 0.12) / 0.1) * smoothstep((0.88 - eta) / 0.1)
        te = te - t['scallop'] * np.sin(np.pi * 4.5 * eta) ** 2 * win
        return le, te

    def blade(self, p):
        t = self.t; S = t['S']
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        eta = np.clip(np.abs(y) / S, 0, 1)
        d2 = map_coordinates(self.d2, [(x - self.ox) / self.g, (y - self.oy) / self.g], order=1, mode='nearest')
        le, te = self.edges(eta)
        xi = np.clip((le - x) / np.maximum(le - te, 1e-3), 0, 1)
        prof = np.sqrt(xi) * (1 - xi) ** 0.8 / 0.42
        th = np.maximum(t['t_min'], (t['t_root'] * (1 - eta) + t['t_tip'] * eta) * prof)
        zc = t['lift'] * eta ** 2
        rr = t['t_min'] * 0.9
        a = d2 + rr
        b = np.abs(z - zc) - (th - rr)
        return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - rr

    def stock_size(self, x):
        t = self.t
        s = smoothstep((-x - t['hold']) / t['taper'])
        e = smoothstep((-x - t['hold'] - t['taper']) / t['end'])
        hz = t['r'] + (t['hz_f'] - t['r']) * s
        return hz + (t['hz_e'] - hz) * e, t['w'] + (t['hy_f'] - t['w']) * s

    def stock(self, p):
        t = self.t
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        xe = -(t['hold'] + t['taper'] + t['end'])
        xc = np.clip(x, xe, 0)
        hz, hy = self.stock_size(xc)
        k0 = np.sqrt((y / hy) ** 2 + (z / hz) ** 2)
        k1 = np.sqrt((y / hy ** 2) ** 2 + (z / hz ** 2) ** 2)
        d = k0 * (k0 - 1) / np.maximum(k1, 1e-6)
        d = np.maximum(d, x)            # flat end at the joint plane (the spheroid covers it)
        d = np.maximum(d, xe - x)
        return d

    def sphere(self, p):
        t = self.t
        rad = np.array([t['r'], t['w'], t['r']])
        k0 = np.linalg.norm(p / rad, axis=1); k1 = np.linalg.norm(p / rad ** 2, axis=1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)

    def __call__(self, p):
        a, b = self.stock(p), self.blade(p)
        k = self.t['k']
        h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
        sm = b * (1 - h) + a * h - k * h * (1 - h)
        return np.minimum(self.sphere(p), sm)

    def bounds(self):
        t = self.t
        return np.array([t['tip'] - 1.5, -t['S'] - 1.5, -t['r'] - 1.5]), np.array([t['r'] + 1.5, t['S'] + 1.5, t['r'] + 1.5])


def surface_nets(f, lo, hi, h):
    nx, ny, nz = (np.ceil((hi - lo) / h)).astype(int) + 1
    gx, gy, gz = [lo[i] + h * np.arange(n) for i, n in enumerate((nx, ny, nz))]
    G = np.stack(np.meshgrid(gx, gy, gz, indexing='ij'), -1).reshape(-1, 3)
    F = f(G).reshape(nx, ny, nz)
    F[F == 0] = 1e-6
    ins = F < 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if sum(abs(np.array(corners[a]) - corners[b])) == 1]
    cs = (nx - 1, ny - 1, nz - 1)
    acc = np.zeros(cs + (3,)); cnt = np.zeros(cs)
    for a, b in edges:
        ca, cb = corners[a], corners[b]
        Fa = F[ca[0]:ca[0] + cs[0], ca[1]:ca[1] + cs[1], ca[2]:ca[2] + cs[2]]
        Fb = F[cb[0]:cb[0] + cs[0], cb[1]:cb[1] + cs[1], cb[2]:cb[2] + cs[2]]
        m = (Fa < 0) != (Fb < 0)
        tt = np.where(m, Fa / np.where(m, Fa - Fb, 1), 0)
        off = np.array(ca, float)[None, None, None, :] + tt[..., None] * (np.array(cb) - np.array(ca))[None, None, None, :]
        acc += off * m[..., None]; cnt += m
    act = cnt > 0
    vid = -np.ones(cs, np.int64); vid[act] = np.arange(act.sum())
    I, Jj, K = np.nonzero(act)
    V = lo + h * (np.stack([I, Jj, K], 1) + acc[act] / cnt[act][:, None])
    quads = []
    # x edges: (i,j,k)-(i+1,j,k); cells (i, j-1|j, k-1|k)
    for ax in range(3):
        sl0 = [slice(None)] * 3; sl1 = [slice(None)] * 3
        sl0[ax] = slice(0, -1); sl1[ax] = slice(1, None)
        ch = ins[tuple(sl0)] != ins[tuple(sl1)]
        o1, o2 = [a for a in range(3) if a != ax]
        idx = np.argwhere(ch)
        idx = idx[(idx[:, o1] >= 1) & (idx[:, o1] < ins.shape[o1] - 1) & (idx[:, o2] >= 1) & (idx[:, o2] < ins.shape[o2] - 1)]
        def cell(d1, d2):
            c = idx.copy(); c[:, o1] -= d1; c[:, o2] -= d2
            return vid[c[:, 0], c[:, 1], c[:, 2]]
        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        flip = ins[idx[:, 0], idx[:, 1], idx[:, 2]]
        if ax == 1: flip = ~flip
        q[flip] = q[flip][:, ::-1]
        quads.append(q)
    Q = np.vstack(quads)
    Q = Q[(Q >= 0).all(1)]
    # split each quad along its shorter diagonal
    d02 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1); d13 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1)
    A = np.where((d02 <= d13)[:, None], np.stack([Q[:, 0], Q[:, 1], Q[:, 2]], 1), np.stack([Q[:, 0], Q[:, 1], Q[:, 3]], 1))
    B = np.where((d02 <= d13)[:, None], np.stack([Q[:, 0], Q[:, 2], Q[:, 3]], 1), np.stack([Q[:, 1], Q[:, 2], Q[:, 3]], 1))
    T = np.vstack([A, B])
    return V, T


def grad(f, p, e):
    g = np.zeros_like(p)
    for k in range(3):
        d = np.zeros(3); d[k] = e
        g[:, k] = (f(p + d) - f(p - d)) / (2 * e)
    return g


def build_tail_mesh(tail, h):
    lo, hi = tail.bounds()
    V, T = surface_nets(tail, lo, hi, h)
    for _ in range(4):
        g = grad(tail, V, h * 0.3)
        V = V - (tail(V) / np.maximum((g * g).sum(1), 1e-9))[:, None] * g
    g = grad(tail, V, h * 0.3)
    N = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    # orient triangles like the baked files
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    bad = (fn * N[T].mean(1)).sum(1) > 0  # the files wind clockwise about the outward normal (UE)
    T[bad] = T[bad][:, ::-1]
    # drop degenerate triangles
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    T = T[area > 1e-7]
    return V, N, T


# ---------------------------------------------------------------- helpers
def welded_normals(L, sel_v):
    key = np.round(L.pos.astype(np.float64) * 200).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    P = L.pos.astype(np.float64)
    tri = L.idx.astype(np.int64)
    fn = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    acc = np.zeros((inv.max() + 1, 3))
    for k in range(3):
        np.add.at(acc, inv[tri[:, k]], fn)
    n = acc[inv]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return n


def set_normals(L, sel, n):
    nn = L.nrm.copy()
    nn[sel, :3] = np.clip(np.round(n * 127), -127, 127).astype(nn.dtype)
    L.nrm[:] = nn


def rot_between(a, b):
    """rotation matrices taking unit vectors a to b (rows)"""
    v = np.cross(a, b); c = (a * b).sum(1); s = np.linalg.norm(v, axis=1)
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 0], K[:, 1, 2], K[:, 2, 0], K[:, 2, 1] = -v[:, 2], v[:, 1], v[:, 2], -v[:, 0], -v[:, 1], v[:, 0]
    f = np.where(s > 1e-9, (1 - c) / np.maximum(s * s, 1e-18), 0.5)
    return np.eye(3)[None] + K + np.einsum('nij,njk->nik', K, K) * f[:, None, None]


def drop_verts(L, keep):
    remap = -np.ones(len(L.pos), np.int64); remap[keep] = np.arange(keep.sum())
    tri = remap[L.idx.astype(np.int64)]
    tri = tri[(tri >= 0).all(1)]
    L.pos = L.pos[keep].copy(); L.nrm = L.nrm[keep].copy(); L.col = L.col[keep].copy(); L.idx = tri.astype(np.uint32)


def make_lod(V, N, C, T):
    L = atdm.Lod()
    L.pos = V.astype(np.float32)
    L.nrm = np.zeros((len(V), 4), np.int8); L.nrm[:, :3] = np.clip(np.round(N * 127), -127, 127)
    L.col = np.zeros((len(V), 4), np.uint8); L.col[:, :3] = np.clip(np.round(C), 0, 255)
    L.idx = T.astype(np.uint32)
    return L


# ---------------------------------------------------------------- reshape one body (mother or calf) in one LOD
def reshape_body(meshes_lods, owner_main, loft, Wb):
    """meshes_lods: list of (L, body_mask, owned_mask) on the body pivot; body_mask = the main body comp verts.
    Moves body verts onto the loft (blended), attached verts follow their nearest body vertex."""
    # body verts across all given meshes
    allp, alln, refs = [], [], []
    for mi, (L, bm, om) in enumerate(meshes_lods):
        if bm.any():
            allp.append(L.pos[bm].astype(np.float64) + Wb); refs.append((mi, np.nonzero(bm)[0]))
    P0 = np.vstack(allp)
    tgt, wgt, th = loft.target(P0)
    P1 = P0 + (tgt - P0) * wgt[:, None]
    disp_any = wgt > 0
    # write back body verts and recompute their normals
    off = 0
    old_n = []
    for mi, ids in refs:
        L = meshes_lods[mi][0]
        n = len(ids)
        oldn = L.nrm[ids, :3].astype(np.float64) / 127
        old_n.append(oldn)
        L.pos[ids] = (P1[off:off + n] - Wb).astype(np.float32)
        off += n
    off = 0
    newN = []
    for (mi, ids), oldn in zip(refs, old_n):
        L = meshes_lods[mi][0]
        n = len(ids)
        w = wgt[off:off + n]
        nn = welded_normals(L, None)[ids]
        if (nn * oldn).sum() < 0: nn = -nn
        # fully reshaped: the loft's own normal (folds left over from the old rear can't spoil the shading)
        full = w > 0.999
        if full.any():
            nn[full] = loft.normals(P0[off:off + n][full])
        mix = oldn * (1 - np.clip(w * 3, 0, 1))[:, None] + nn * np.clip(w * 3, 0, 1)[:, None]
        mix /= np.maximum(np.linalg.norm(mix, axis=1, keepdims=True), 1e-9)
        set_normals(L, ids, mix)
        newN.append(mix)
        off += n
    # attached parts (tubercles, marks, inner pieces): the same section map, keeping their height over the old skin
    zc0, yc0, hz0, hy0 = loft.orig_section(P0[:, 0])
    rho_s = np.sqrt(((P0[:, 1] - yc0) / hy0) ** 2 + ((P0[:, 2] - zc0) / hz0) ** 2)
    tree = cKDTree(P0)
    for L, bm, om in meshes_lods:
        att = om & ~bm
        if not att.any(): continue
        ids = np.nonzero(att)[0]
        p = L.pos[ids].astype(np.float64) + Wb
        _, j = tree.query(p)
        rs = np.maximum(rho_s[j], 0.3)

        def g(q):
            zc, yc, hz, hy = loft.orig_section(q[:, 0])
            rho = np.sqrt(((q[:, 1] - yc) / hy) ** 2 + ((q[:, 2] - zc) / hz) ** 2) / rs
            tg, w, _ = loft.target(q, rho)
            return q + (tg - q) * w[:, None]
        q = g(p)
        moved = np.linalg.norm(q - p, axis=1) > 1e-5
        if not moved.any(): continue
        e = 0.03
        Jm = np.zeros((len(p), 3, 3))
        for k in range(3):
            d = np.zeros(3); d[k] = e
            Jm[:, :, k] = (g(p + d) - g(p - d)) / (2 * e)
        n = L.nrm[ids, :3].astype(np.float64) / 127
        n2 = np.einsum('nij,nj->ni', np.linalg.inv(Jm).transpose(0, 2, 1), n)
        n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
        pos = L.pos.copy(); pos[ids[moved]] = (q[moved] - Wb).astype(np.float32); L.pos[:] = pos
        set_normals(L, ids[moved], n2[moved])
    return P1, th, wgt


def ring_colours(P1, C, th, J, x_lo, x_hi, nb=None):
    """colour around the body's last sections, as (sorted angles, colours) of the body verts there"""
    s = (P1[:, 0] >= x_lo) & (P1[:, 0] <= x_hi)
    o = np.argsort(th[s])
    return th[s][o], C[s][o]


def old_fluke_sampler(Pold, Cold, Nold, S_old_guess=None):
    """old fluke verts in the tail-local frame; returns f(eta, xi, up) -> colour"""
    y = Pold[:, 1]; S = np.abs(y).max()
    eta = np.abs(y) / S
    bins = np.linspace(0, 1, 41)
    bi = np.clip(np.digitize(eta, bins) - 1, 0, 39)
    le = np.full(40, np.nan); te = np.full(40, np.nan)
    for i in range(40):
        s = bi == i
        if s.sum(): le[i] = Pold[s, 0].max(); te[i] = Pold[s, 0].min()
    ok = ~np.isnan(le)
    mid = (bins[:-1] + bins[1:]) / 2
    le_f = lambda e: np.interp(e, mid[ok], le[ok]); te_f = lambda e: np.interp(e, mid[ok], te[ok])
    xi = (le_f(eta) - Pold[:, 0]) / np.maximum(le_f(eta) - te_f(eta), 1e-3)
    up = Nold[:, 2] >= 0
    trees = {}
    for u in (True, False):
        s = up == u
        trees[u] = (cKDTree(np.stack([eta[s] * 3, xi[s], np.sign(y[s]) * 0.0], 1)), Cold[s])

    def f(e, x, upn):
        out = np.zeros((len(e), 3))
        for u in (True, False):
            s = upn == u
            if not s.any(): continue
            tr, cc = trees[u]
            d, j = tr.query(np.stack([e[s] * 3, x[s], np.zeros(s.sum())], 1), k=4)
            w = 1 / np.maximum(d, 1e-3)
            out[s] = (cc[j] * w[..., None]).sum(1) / w.sum(1)[:, None]
        return out
    return f


def colour_tail(tail, V, N, ring, fluke_f):
    t = tail.t
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    hz, hy = tail.stock_size(np.clip(x, -(t['hold'] + t['taper']), 0))
    th = np.arctan2(z / hz, y / hy)
    rt, rc = ring
    cs = np.stack([np.interp(th, rt, rc[:, c], period=2 * np.pi) for c in range(3)], 1)
    eta = np.clip(np.abs(y) / t['S'], 0, 1)
    le, te = tail.edges(eta)
    xi = np.clip((le - x) / np.maximum(le - te, 1e-3), 0, 1)
    cf = fluke_f(eta, xi, N[:, 2] >= 0)
    # stock colour near the joint, flukes further back and out along the span
    s_end = t['hold'] + t['taper']
    wx = smoothstep((-x - s_end * 0.55) / (s_end * 0.5))
    wy = smoothstep((np.abs(y) - t['hy_f'] * 1.2) / (t['S'] * 0.15))
    w = np.maximum(wx, wy)
    return cs * (1 - w)[:, None] + cf * w[:, None]


# ---------------------------------------------------------------- per model
H_LOD = [0.26, 0.5, 0.85]


def main_comp(L, exclude=None):
    k, lab = comps(L)
    cnt = np.bincount(lab, minlength=k).astype(float)
    if exclude is not None:
        for c in range(k):
            pass
    return k, lab, cnt


def fix(src, dst, name, log):
    W = [np.array(v, float) for v in tbl.pivot_world(name)]
    J = W[TAIL_PIVOT]
    Wb = W[BODY_PIVOT]
    ms = atdm.read(src)
    chorus = name == 'HumpbackChorus'
    mprm = dict(MOTHER); mprm['J'] = J
    assert np.allclose(J, MOTHER['J']), ('pivot table not moved yet', J)
    tail_mesh = [m for m in ms if m.pivot == TAIL_PIVOT and m.solid]
    assert len(tail_mesh) == 1
    tail_mesh = tail_mesh[0]
    OLD_TAIL = np.array([-40.0, 0.0, 84.0])
    body_ids = [i for i, m in enumerate(ms) if m.pivot == BODY_PIVOT and len(m.lods[0].pos)]
    calf_tail_lods = []
    for lod in range(3):
        # label components of every body-pivot mesh; mother main = largest comp of a solid mesh; calf main = largest comp with y centroid < -20
        info = {}
        best, cbest = None, None
        for mi in body_ids:
            L = ms[mi].lods[lod]
            if not len(L.pos): continue
            k, lab = comps(L)
            cnt = np.bincount(lab, minlength=k)
            cy = np.bincount(lab, weights=L.pos[:, 1], minlength=k) / np.maximum(cnt, 1)
            info[mi] = (k, lab, cnt, cy)
            if not ms[mi].solid: continue
            for c in np.argsort(-cnt)[:4]:
                if abs(cy[c]) < 6 and (best is None or cnt[c] > best[2]): best = (mi, c, cnt[c])
                if chorus and cy[c] < -20 and (cbest is None or cnt[c] > cbest[2]): cbest = (mi, c, cnt[c])
        # chorus: remove the calf's old fluke pieces (two lobes behind the calf)
        old_calf = []
        if chorus:
            mi = cbest[0]; L = ms[mi].lods[lod]; k, lab, cnt, cy = info[mi]
            cx = np.bincount(lab, weights=L.pos[:, 0], minlength=k) / np.maximum(cnt, 1)
            cz = np.bincount(lab, weights=L.pos[:, 2], minlength=k) / np.maximum(cnt, 1)
            lob = [c for c in range(k) if cnt[c] >= 40 and cx[c] < -37 and -46 < cy[c] < -17 and cz[c] > 91 and c != cbest[1]]
            assert len(lob) == 2, (lod, lob, [(cnt[c], cx[c], cy[c], cz[c]) for c in range(k) if cx[c] < -35 and cnt[c] > 30])
            sel = np.isin(lab, lob)
            old_calf = (L.pos[sel].astype(np.float64) + Wb, L.col[sel, :3].astype(np.float64), L.nrm[sel, :3].astype(np.float64) / 127)
            drop_verts(L, ~sel)
            k, lab = comps(L); cnt = np.bincount(lab, minlength=k); cy = np.bincount(lab, weights=L.pos[:, 1], minlength=k) / np.maximum(cnt, 1)
            info[mi] = (k, lab, cnt, cy)
            cbest = (mi, max(range(k), key=lambda c: cnt[c] if cy[c] < -20 else -1), 0)
            best = (best[0], max(range(k), key=lambda c: cnt[c] if abs(cy[c]) < 6 else -1), 0) if best[0] == mi else best
        # ownership of every body-pivot vertex: mother or calf (nearest main body vertex)
        mb_mi, mb_c = best[0], best[1]
        Lm = ms[mb_mi].lods[lod]
        mother_body = info[mb_mi][1] == mb_c
        Pm = Lm.pos[mother_body].astype(np.float64) + Wb
        trees = [cKDTree(Pm)]
        if chorus:
            Lc = ms[cbest[0]].lods[lod]; calf_body = info[cbest[0]][1] == cbest[1]
            Pc = Lc.pos[calf_body].astype(np.float64) + Wb
            trees.append(cKDTree(Pc))
        own = {}
        for mi in info:
            L = ms[mi].lods[lod]
            k, lab, cnt, cy = info[mi]
            # whole components go to whichever body their centroid is nearest
            cen = np.stack([np.bincount(lab, weights=L.pos[:, a].astype(np.float64), minlength=k) / np.maximum(cnt, 1) for a in range(3)], 1) + Wb
            dm = trees[0].query(cen)[0]
            dc = trees[1].query(cen)[0] if chorus else np.full(k, np.inf)
            own[mi] = (dm <= dc)[lab]
        # ---- mother
        loft = Loft(Pm, mprm)
        ml = []
        for mi in info:
            L = ms[mi].lods[lod]
            bm = np.zeros(len(L.pos), bool)
            if mi == mb_mi: bm = mother_body.copy()
            ml.append((L, bm, own[mi]))
        P1, th, wgt = reshape_body(ml, None, loft, Wb)
        Cm = Lm.col[mother_body, :3].astype(np.float64)
        ring = ring_colours(P1, Cm, th, J, J[0] + 0.05, J[0] + 2.5)
        # ---- new mother tail (tail-local frame = Anim space - J)
        TL = Tail(dict(MTAIL))
        Lt_old = tail_mesh.lods[lod]
        Pold = Lt_old.pos.astype(np.float64) + OLD_TAIL - J  # old flukes, in the new local frame (shape only)
        Pold = Lt_old.pos.astype(np.float64)
        fl = old_fluke_sampler(Pold, Lt_old.col[:, :3].astype(np.float64), Lt_old.nrm[:, :3].astype(np.float64) / 127)
        if lod == 0:
            fl0 = fl
        V, N, T = build_tail_mesh(TL, H_LOD[lod])
        C = colour_tail(TL, V, N, ring, fl0)
        tail_mesh.lods[lod] = make_lod(V, N, C, T)
        log.append(f'{name} lod{lod}: tail {len(V)} verts {len(T)} tris')
        # ---- calf
        if chorus:
            Lc = ms[cbest[0]].lods[lod]
            calf_body = info[cbest[0]][1] == cbest[1]
            Pc = Lc.pos[calf_body].astype(np.float64) + Wb
            cprm = dict(CALF)
            # the calf's joint: on its centre line, top a little under its back line
            xs, st = section_stats(Pc[Pc[:, 0] < cprm['xa'] + 2], Pc[:, 0].min(), cprm['xa'] + 2)
            if lod == 0:
                zc0, yc0, hz0, hy0 = [np.interp(cprm['xa'], xs, st[:, j]) for j in range(4)]
                top0 = zc0 + hz0
                CALF_J = np.array([-37.5, yc0, top0 - 0.9 - cprm['r']])
                fix.calf_J = CALF_J
            cprm['J'] = fix.calf_J
            cl = Loft(Pc, cprm)
            lst = []
            for mi in info:
                L = ms[mi].lods[lod]
                bm = np.zeros(len(L.pos), bool)
                if mi == cbest[0]: bm = calf_body.copy()
                # flippers share the calf's body comp: keep verts far off the section (rho > 1.35) out of the loft
                if mi == cbest[0]:
                    p = L.pos.astype(np.float64) + Wb
                    zc_, yc_, hz_, hy_ = cl.orig_section(p[:, 0])
                    rho = np.sqrt(((p[:, 1] - yc_) / hy_) ** 2 + ((p[:, 2] - zc_) / hz_) ** 2)
                    bm &= ~((rho > 1.35) & (p[:, 0] > cprm['xa'] - cprm['blend'] - 1))
                lst.append((L, bm, ~own[mi]))
            P1c, thc, wc = reshape_body(lst, None, cl, Wb)
            Cc = Lc.col[calf_body, :3].astype(np.float64)[:len(P1c)] if False else None
            # colours of the calf body verts used (same order as reshape_body gathered them: only the calf mesh has body verts)
            bmask = lst[list(info).index(cbest[0])][1]
            Cc = Lc.col[bmask, :3].astype(np.float64)
            cJ = fix.calf_J
            cring = ring_colours(P1c, Cc, thc, cJ, cJ[0] + 0.02, cJ[0] + 1.2)
            s = 0.42
            ct = scaled_tail(s, cprm['r'], cprm['w'])
            CT = Tail(ct)
            if lod == 0:
                Po, Co, No = old_calf
                # old calf flukes in calf-local frame (only their span/chord pattern is used)
                fix.calf_fl = old_fluke_sampler(Po - np.array([Po[:, 0].max(), cJ[1], 0]), Co, No)
            V, N, T = build_tail_mesh(CT, H_LOD[lod] * s * 1.25)
            C = colour_tail(CT, V, N, cring, fix.calf_fl)
            calf_tail_lods.append(make_lod(V + cJ - Wb, N, C, T))
            log.append(f'{name} lod{lod}: calf tail {len(V)} verts, calf joint {np.round(cJ, 2)}')
    if chorus:
        src_m = ms[cbest[0]]
        m = atdm.Mesh(); m.pivot = BODY_PIVOT; m.solid = 1
        m.looks = [dict(l) for l in src_m.looks]; m.palette = [list(p) for p in src_m.palette]
        m.lods = calf_tail_lods
        ms.append(m)
    atdm.write(dst, ms)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or ['Humpback', 'HumpbackSonar', 'HumpbackChorus']
    os.makedirs(dst, exist_ok=True)
    log = []
    for n in names:
        fix(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'), n, log)
        print('\n'.join(log)); log.clear()
