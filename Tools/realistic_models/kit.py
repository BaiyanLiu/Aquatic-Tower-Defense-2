"""Toolkit for the realistic model previews: signed-distance bodies meshed with surface nets, rayed fins, real eyes, a quick renderer."""
import os, sys, numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
for d in ('Tools/thresher', 'Tools/atdm_tweaks'): sys.path.insert(0, os.path.join(ROOT, d))
import atdm
from geom import fbm, noise, spline, srgb2lin, make_mesh, Piece
A = lambda *v: np.array(v, float)


def paint_of(lift):
	"""Colours given as they should end up in the game, before save() lifts them"""
	return lambda *c: 255 * (np.array(c, float) / 255) ** (1 / lift)


def recolor(lift, pairs):
	"""Like paint_of, but moves the colours of a base animal to another palette: pairs of (its colour, the new one), blended by nearness"""
	F, T = np.array([p[0] for p in pairs], float), np.array([p[1] for p in pairs], float)
	def V(*c): w = 1 / (np.linalg.norm(F - np.array(c, float), axis=1) + 4) ** 3; return 255 * ((w @ T) / w.sum() / 255) ** (1 / lift)
	return V


def lerp(a, b, t):
	t = np.clip(np.asarray(t, float), 0, 1)[..., None]; return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def ss(e0, e1, x):
	t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def smin(a, b, k):
	h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)


def smax(a, b, k): return -smin(-a, -b, k)


def cells(P, size, seed=0):
	"""Nearest and second nearest distance to jittered points (Worley), with the nearest's id"""
	P = np.asarray(P, float) / size; i = np.floor(P).astype(int); best = np.full((len(P), 2), 9.0); who = np.zeros(len(P))
	for dx in (-1, 0, 1):
		for dy in (-1, 0, 1):
			for dz in (-1, 0, 1):
				c = i + (dx, dy, dz); h = np.sin(c @ A(127.1, 311.7, 74.7) + seed) * 43758.5453; r = np.stack([h % 1, (h * 1.37) % 1, (h * 2.11) % 1], 1)
				d = np.linalg.norm(c + 0.15 + 0.7 * r - P, axis=1); n = d < best[:, 0]; best[:, 1] = np.where(n, best[:, 0], np.minimum(best[:, 1], d)); who = np.where(n, r[:, 0], who); best[:, 0] = np.where(n, d, best[:, 0])
	return best[:, 0] * size, best[:, 1] * size, who


# ---------------- distance fields ----------------
def body(st):
	"""st rows: x, top z, widest z, bottom z, half width, exponent. Rounded where a row closes to a point"""
	s = np.array(sorted(st), float); x = np.linspace(s[0, 0], s[-1, 0], 1500)
	sq = lambda v: np.maximum(PchipInterpolator(s[:, 0], np.maximum(v, 0) ** 2)(x), 1e-6) ** 0.5
	zc = PchipInterpolator(s[:, 0], s[:, 2])(x); up = sq(s[:, 1] - s[:, 2]); dn = sq(s[:, 2] - s[:, 3]); w = sq(s[:, 4]); e = PchipInterpolator(s[:, 0], s[:, 5])(x)
	def f(P):
		X = np.clip(P[:, 0], x[0], x[-1]); g = lambda v: np.interp(X, x, v)
		dz = P[:, 2] - g(zc); h = np.where(dz > 0, g(up), g(dn)); W = g(w); n = g(e); dy = np.abs(P[:, 1]); r = np.hypot(dy, dz) + 1e-9
		rho = ((dy / W) ** n + (np.abs(dz) / h) ** n) ** (1 / n) + 1e-9; d = np.maximum(r - r / rho, -np.minimum(W, h)); ex = np.abs(P[:, 0] - X)
		return np.where(ex > 0, np.hypot(np.maximum(d, 0), ex), d)
	f.x, f.zc, f.up, f.dn, f.w = x, zc, up, dn, w
	f.top = lambda X: np.interp(X, x, zc + up); f.bot = lambda X: np.interp(X, x, zc - dn); f.wid = lambda X: np.interp(X, x, w); f.mid = lambda X: np.interp(X, x, zc)
	return f


def tube(pts, r, chord=None, flat=1.0, n=160):
	"""A tapering limb along a spline; chord (a direction) with flat < 1 makes it a blade that wide and flat * r thick"""
	C = spline(pts, n); t = np.linspace(0, 1, n); R = PchipInterpolator(np.linspace(0, 1, len(r)), r)(t); Fl = np.interp(t, np.linspace(0, 1, np.size(flat)), np.atleast_1d(flat)); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; tree = cKDTree(C)
	if chord is not None:
		ch = np.asarray(chord, float); ch = ch - T * (T @ ch)[:, None] if ch.ndim == 1 else ch; ch /= np.linalg.norm(ch, axis=1)[:, None]; nn = np.cross(T, ch)
	def f(P):
		_, i = tree.query(P); q = P - C[i]; al = np.einsum('ij,ij->i', q, T[i]); L = np.linalg.norm(C[1] - C[0]) * 1.0
		al = np.where((i == 0) | (i == n - 1), al, 0 * al); a = np.clip(i + al / L, 0, n - 1); rr = np.interp(a, np.arange(n), R)
		if chord is None: return np.linalg.norm(q, axis=1) - rr
		u, v, th = np.einsum('ij,ij->i', q, ch[i]), np.einsum('ij,ij->i', q, nn[i]), Fl[i] * rr; rho = np.sqrt((u / rr) ** 2 + (v / th) ** 2 + (al / np.maximum(th, 0.2)) ** 2) + 1e-9; r = np.linalg.norm(q, axis=1) + 1e-9
		return np.maximum(r - r / rho, -th)
	f.C, f.R, f.T, f.tree = C, R, T, tree; return f


def ball(c, r):
	c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
	def f(P):
		q = P - c; l = np.linalg.norm(q, axis=1) + 1e-9; return np.maximum(l - l / (np.linalg.norm(q / r, axis=1) + 1e-9), -r.min())
	return f


def mirrored(f): return lambda P: np.minimum(f(P), f(P * (1, -1, 1)))


def par(f, P, n=400000):
	from concurrent.futures import ThreadPoolExecutor
	if len(P) <= n: return f(P)
	with ThreadPoolExecutor(8) as ex: return np.concatenate(list(ex.map(f, np.array_split(P, len(P) // n + 1))))


def grad(f, P, e=0.05):
	g = np.stack([par(f, P + d) - par(f, P - d) for d in np.eye(3) * e], 1) / (2 * e); return g


def mesh(f, lo, hi, h, disp=None, color=None):
	"""Surface nets over the cells the surface may cross, then projected onto it. disp(P, N) moves it along its normals"""
	lo = np.asarray(lo, float); B = 6; n = np.ceil((np.asarray(hi, float) - lo) / (h * B)).astype(int) + 1
	G = np.stack(np.meshgrid(*[np.arange(k + 1) for k in n], indexing='ij'), -1); D = par(f, (lo + G.reshape(-1, 3) * h * B)).reshape(G.shape[:3])
	near = np.abs(D) < h * B * 1.3; s = D < 0; act = np.zeros(n, bool)
	c8 = [(slice(a, a + n[0]), slice(b, b + n[1]), slice(c, c + n[2])) for a in (0, 1) for b in (0, 1) for c in (0, 1)]
	cnt = sum(s[c].astype(int) for c in c8); act = (cnt > 0) & (cnt < 8)
	for c in c8: act |= near[c]
	bl = np.argwhere(act); o = np.stack(np.meshgrid(*[np.arange(B + 1)] * 3, indexing='ij'), -1).reshape(-1, 3)
	S = (bl[:, None] * B + o[None]).reshape(-1, 3); V = par(f, lo + S * h).reshape(-1, B + 1, B + 1, B + 1)
	N = np.asarray(n) * B + 2; key = lambda c: (c[..., 0] * N[1] + c[..., 1]) * N[2] + c[..., 2]
	corner = {c: V[:, c[0]:c[0] + B, c[1]:c[1] + B, c[2]:c[2] + B] for c in np.ndindex(2, 2, 2)}
	cnt = sum((v < 0).astype(int) for v in corner.values()); w = np.argwhere((cnt > 0) & (cnt < 8)); cell = bl[w[:, 0]] * B + w[:, 1:]
	val = {c: v[tuple(w.T)] for c, v in corner.items()}; acc = np.zeros((len(w), 3)); m = np.zeros(len(w))
	for a in range(3):
		for c in val:
			if c[a]: continue
			d = tuple(1 if k == a else c[k] for k in range(3)); x = (val[c] < 0) != (val[d] < 0); t = np.where(x, val[c] / np.where(x, val[c] - val[d], 1), 0)
			p = np.tile(A(*c), (len(w), 1)); p[:, a] += t; acc += p * x[:, None]; m += x
	P = lo + (cell + acc / m[:, None]) * h; K = key(cell); od = np.argsort(K); K = K[od]; P = P[od]; cell = cell[od]; val = {c: v[od] for c, v in val.items()}; F = []
	for a in range(3):
		b, c = (a + 1) % 3, (a + 2) % 3; e = tuple(int(k == a) for k in range(3)); x = np.where((val[(0, 0, 0)] < 0) != (val[e] < 0))[0]; q = []
		for db, dc in ((0, 0), (1, 0), (1, 1), (0, 1)):
			cc = cell[x].copy(); cc[:, b] -= db; cc[:, c] -= dc; k = key(cc); j = np.clip(np.searchsorted(K, k), 0, len(K) - 1); q.append(np.where(K[j] == k, j, -1))
		q = np.array(q).T; ok = (q >= 0).all(1); q = q[ok]; inside = val[(0, 0, 0)][x][ok] < 0; q[~inside] = q[~inside][:, ::-1]; F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
	F = np.vstack(F)
	for _ in range(2):
		g = grad(f, P); l2 = np.maximum((g * g).sum(1), 0.05); step = par(f, P) / l2; P = P - g * np.clip(step, -h * .6, h * .6)[:, None]
	pc = Piece(P, F); N0 = vn(P, F)
	if disp is not None: pc.P = P + N0 * disp(P, N0)[:, None]
	pc.P0, pc.N0 = P, N0; pc.C = np.clip(color(P, N0), 0, 255); return pc


def vn(P, I):
	p = P[I]; f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n = np.stack([sum(np.bincount(I[:, k], f[:, a], len(P)) for k in range(3)) for a in range(3)], 1); return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


Piece.normals = lambda s: vn(s.P, s.I)


# ---------------- surfaces ----------------
def grid(nu, nv, wrap=False):
	u, v = np.meshgrid(np.arange(nu if wrap else nu - 1), np.arange(nv - 1)); a = (v * nu + u).ravel(); b = (v * nu + (u + 1) % nu).ravel(); return np.vstack([np.stack([a, b, a + nu], 1), np.stack([b, b + nu, a + nu], 1)])


def swept(pts, r, col, na=12, n=None, squash=None, chord=(0, 0, 1)):
	"""A plain tapering tube (spines, feelers, bristles)"""
	n = n or max(6, len(pts) * 6); C = spline(pts, n); R = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
	c = np.asarray(chord, float); c = c if abs(T[0] @ c) < 0.95 else A(0, 1, 0); a = c - T * (T @ c)[:, None]; a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(T, a); th = np.linspace(0, 2 * np.pi, na, endpoint=False)
	P = C[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * a[:, None] + np.sin(th)[None, :, None] * b[:, None] * (squash or 1)); P = np.vstack([P.reshape(-1, 3), C[:1], C[-1:] + T[-1:] * R[-1] * .6]); I = grid(na, n, True); k = np.arange(na); j = (k + 1) % na; e = (n - 1) * na
	I = np.vstack([I, np.stack([j, k, np.full(na, n * na)], 1), np.stack([e + k, e + j, np.full(na, n * na + 1)], 1)]); t = np.concatenate([np.repeat(np.linspace(0, 1, n), na), [0, 1]])
	return outward(Piece(P, I, np.clip(col(P, t) if callable(col) else np.tile(np.asarray(col, float), (len(P), 1)), 0, 255)))


def outward(pc):
	p = pc.P[pc.I]
	if np.einsum('ij,ij->i', p[:, 0] - pc.P.mean(0), np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])).sum() < 0: pc.I = pc.I[:, ::-1].copy()
	return pc


def rayfin(base, tip, rays, col, sub=8, nv=40, thick=0.5, ray=0.35, notch=0.0, bow=(0, 0, 0), ripple=0.0, close=0.0, taper=0.3):
	"""A fin with real rays: base and tip are splines read once per ray, a membrane hangs between them, cut back by notch between the rays.
	col(P, u in rays, v along the ray, r: 1 on a ray to 0 between two)"""
	nu = (rays - 1) * sub + 1; u = np.linspace(0, rays - 1, nu); v = np.linspace(0, 1, nv); b, t = spline(base, nu), spline(tip, nu)
	r = np.abs(np.cos(np.pi * u)) ** 1.0; near = np.abs(u - np.round(u)) * 2; cut = 1 - notch * (np.sin(np.pi * near / 2) ** 0.7 if notch else 0 * u)
	V = v[:, None] * cut[None]; M = b[None] * (1 - V[..., None]) + t[None] * V[..., None] + np.asarray(bow, float) * (4 * V * (1 - V) * 0.5 + V ** 2 * 0.0)[..., None]
	n = np.cross(np.gradient(M, axis=1), np.gradient(M, axis=0)); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
	M = M + n * (ripple * np.sin(u * 0.9)[None] * V ** 2)[..., None]; ridge = np.clip(1 - near * 2.6, 0, 1) ** 0.5
	th = (thick * (1 - V) ** 1.5 + 0.10 + ray * ridge[None] * (1 - V * (1 - taper))) * np.minimum(1, (1 - v[:, None]) * nv / 2 + 0.15)
	if close: th = th * np.clip(np.minimum(u, rays - 1 - u) / close, 0.15, 1)[None]
	P = np.concatenate([(M + n * th[..., None] / 1).reshape(-1, 3), (M - n * th[..., None]).reshape(-1, 3)]); I = grid(nu, nv); k = nu * nv
	edge = np.concatenate([np.arange(nu), nu * np.arange(1, nv) + nu - 1, k - 2 - np.arange(nu - 1), nu * np.arange(nv - 2, 0, -1)]); e2 = np.roll(edge, -1); I = np.vstack([I, I[:, ::-1] + k, np.stack([edge, edge + k, e2], 1), np.stack([e2, edge + k, e2 + k], 1)])
	uu = np.tile(np.tile(u, nv), 2); vv = np.tile(V.ravel(), 2); rr = np.tile(np.tile(ridge, nv), 2); pc = Piece(P, I); pc.C = np.clip(col(P, uu, vv, rr), 0, 255)
	p = pc.P[I[:len(grid(nu, nv))]]; q = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); nn = np.repeat(n.reshape(-1, 3)[I[:len(q), 0]], 1, 0)
	if np.einsum('ij,ij->i', q, nn).sum() < 0: pc.I = pc.I[:, ::-1].copy()
	return pc


def flip(pc): q = pc.moved(np.diag([1, -1, 1])); q.I = q.I[:, ::-1].copy(); return q


def eye(c, n, r, iris, skin, pupil=0.45, rim=(20, 18, 16), slit=None, up=(0, 0, 1), dome=0.8, streak=0.25, lid=0.16, seg=56):
	"""A real eyeball: a clear-looking dome with an iris, a dark limbus and a pupil, held by a rim of skin. c is on the skin, n points out. slit = (width, height) of the pupil"""
	n = np.asarray(n, float) / np.linalg.norm(n); a = np.asarray(up, float); a = a - n * (a @ n); a /= np.linalg.norm(a); b = np.cross(a, n); th = np.linspace(0, 2 * np.pi, seg, endpoint=False); out = []
	ph = np.linspace(0, 1.75, seg // 2); R, H = np.sin(ph), np.cos(ph); T, Q = np.meshgrid(th, R); Hh = np.repeat(H, seg).reshape(Q.shape); loc = np.stack([Q * np.cos(T), Q * np.sin(T)], -1)
	P = np.asarray(c, float) + r * (loc[..., :1] * b + loc[..., 1:] * a + (Hh * dome - dome * 0.42)[..., None] * n); rad = np.where(Hh > 0, Q, 2 - Q); x, y = loc[..., 0], loc[..., 1]
	k = np.hypot(x / slit[0], y / slit[1]) if slit else rad / pupil; st = 1 - streak + streak * np.abs(np.sin(T * 9 + 1.3 * np.sin(T * 5))); C = np.asarray(iris, float) * (st * (0.75 + 0.35 * ss(0.4, 0.85, rad)))[..., None]
	C = lerp(C, rim, ss(0.80, 0.90, rad)); C = lerp(C, (4, 4, 5), ss(1.08, 0.95, k)); g = ss(0.17, 0.10, np.hypot(x - 0.24, y - 0.34)); C = lerp(C, (255, 255, 255), g)
	pc = Piece(P.reshape(-1, 3), grid(seg, len(ph), True), C.reshape(-1, 3)); out.append(outward2(pc, n)); t2 = np.linspace(0, 2 * np.pi, 14, endpoint=False); X, Y = np.meshgrid(t2, th); rr = r * lid; rad = r * 1.0 + rr * np.cos(X)
	P = np.asarray(c, float) + rad[..., None] * (np.cos(Y)[..., None] * b + np.sin(Y)[..., None] * a) + (rr * 1.1 * np.sin(X) - r * 0.05)[..., None] * n; k = P.shape; J = grid(14, seg, True); J2 = np.stack([np.stack([(seg - 1) * 14 + np.arange(14), (seg - 1) * 14 + (np.arange(14) + 1) % 14, np.arange(14)], 1), np.stack([(seg - 1) * 14 + (np.arange(14) + 1) % 14, (np.arange(14) + 1) % 14, np.arange(14)], 1)]).reshape(-1, 3)
	q = Piece(P.reshape(-1, 3), np.vstack([J, J2])); q.C = lerp(skin, np.asarray(skin, float) * 0.45, np.repeat(ss(0.2, -0.9, np.cos(t2))[None], seg, 0).ravel()); m = q.P[q.I]; ctr = np.asarray(c, float); f = np.cross(m[:, 1] - m[:, 0], m[:, 2] - m[:, 0]); w = m.mean(1) - ctr; w -= np.outer(w @ n, n); w = ctr + w / np.linalg.norm(w, axis=1)[:, None] * r
	if np.einsum('ij,ij->i', f, m.mean(1) - w).sum() < 0: q.I = q.I[:, ::-1].copy()
	out.append(q); return out


def outward2(pc, n):
	p = pc.P[pc.I]
	if (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) @ n).sum() < 0: pc.I = pc.I[:, ::-1].copy()
	return pc


def hit(f, o, d, far=200):
	"""Where a ray from outside first meets a distance field, and the normal there"""
	d = np.asarray(d, float) / np.linalg.norm(d); t = np.arange(far, 0, -0.1); P = np.asarray(o, float) + t[:, None] * d; v = f(P); i = np.argmax(v < 0); p = P[i]; g = grad(f, p[None])[0]; return p, g / np.linalg.norm(g)


OPTS = {}	# set by run.py before it runs an animal's script


def opt(k, d=None): return OPTS.get(k, d)


def glow(pc, c): pc.look = ('glow', tuple(c[:3]) + (1.0,)); pc.C = np.tile(np.clip(np.array(c[:3], float) ** (1 / 2.2), 0, 1) * 255, (len(pc.P), 1)); return pc


def glass(pc, c): pc.look = ('glass', tuple(c)); pc.C = np.tile(np.clip(np.array(c[:3], float) ** (1 / 2.2), 0, 1) * 255, (len(pc.P), 1)); return pc


def lerpc(a, b, t): return lerp(a, b, t)


def place(pcs, scale=1.0, yaw=0.0, at=(0, 0, 0), about=(0, 0, 0)):
	"""Copies of the pieces scaled and turned about a point, then moved"""
	c, s = np.cos(yaw), np.sin(yaw); M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * scale; ab = np.asarray(about, float); out = []
	for q in pcs:
		n = q.moved(M, ab + np.asarray(at, float) - M @ ab); n.C = q.C.copy()
		if hasattr(q, 'look'): n.look = q.look
		out.append(n)
	return out


def lit(q): return not hasattr(q, 'look')


def sphere(c, r, col=(255, 255, 255), n=16):
	th = np.linspace(0, 2 * np.pi, n, endpoint=False); ph = np.linspace(0, np.pi, n // 2 + 1); r = np.broadcast_to(np.asarray(r, float), 3); P = np.stack([np.outer(np.sin(ph), np.cos(th)), np.outer(np.sin(ph), np.sin(th)), np.outer(np.cos(ph), np.ones(n))], -1).reshape(-1, 3) * r + np.asarray(c, float)
	return outward(Piece(P, grid(n, len(ph), True), np.tile(np.asarray(col, float), (len(P), 1))))


def loft(S, col, caps=True):
	"""A closed skin over sections of the same number of points (n sections, m points, xyz). col(P, section 0..1, round 0..1)"""
	S = np.asarray(S, float); n, m = S.shape[:2]; P = S.reshape(-1, 3); I = grid(m, n, True); u = np.repeat(np.linspace(0, 1, n), m); v = np.tile(np.arange(m) / m, n)
	if caps:
		P = np.vstack([P, S[0].mean(0), S[-1].mean(0)]); k = np.arange(m); j = (k + 1) % m; e = (n - 1) * m; I = np.vstack([I, np.stack([j, k, np.full(m, n * m)], 1), np.stack([e + k, e + j, np.full(m, n * m + 1)], 1)]); u = np.r_[u, 0, 1]; v = np.r_[v, 0, 0]
	pc = Piece(P, I); p = P[I]
	if np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum() < 0: pc.I = I[:, ::-1].copy()
	pc.C = np.clip(col(P, u, v), 0, 255); return pc


def reach(f, p, d, far=40, inside=False):
	"""Marches from p along d to the first skin met"""
	d = np.asarray(d, float) / np.linalg.norm(d); t = np.arange(0, far, 0.1); P = np.asarray(p, float) + t[:, None] * d; v = f(P); i = np.argmax(v < 0); return P[i] if (v < 0).any() else None


def fishscale(P, S, ratio=.5):
	"""Overlapping scales: each covers the front of the one behind it. 1 on a scale to 0 at its free edge, and a random number per scale"""
	x, v = P[:, 0] / S, P[:, 2] / (S * ratio); R0 = np.round(v); best = np.full(len(P), -1e9); e = np.zeros(len(P)); h = np.zeros(len(P))
	for dr in (-1, 0, 1):
		row = R0 + dr; o = .5 * (row % 2)
		for k in (-1, 0, 1):
			i = np.round(x - o) + k; cx = i + o; d = np.hypot(x - cx, (v - row) * ratio * 1.05); ok = (d < .66) & (cx > best); best = np.where(ok, cx, best); e = np.where(ok, ss(.66, .52, d), e); h = np.where(ok, np.sin(i * 12.9 + row * 78.2) * 43758.5 % 1, h)
	return e, h


def kept(name, fn):
	"""Meshes of the game's own model that a preview carries over: fn(index, mesh) -> bool"""
	return [m for i, m in enumerate(atdm.read(ROOT + '/Saved/RealisticPreview/original_models/' + name + '.atdm')) if fn(i, m)]


def save(path, groups, keep=(), scale=1.0, shift=(0, 0, 0), lift=0.74):
	"""groups: {pivot: (pieces, offset)}. keep: meshes carried over from the game's model. lift brightens the paint for the dim light of the game"""
	ms = list(keep)
	for p, (pcs, off) in groups.items():
		by = {}
		for q in pcs: by.setdefault(getattr(q, 'look', None), []).append(q)
		for lk, L in by.items():
			big = [q.moved(np.eye(3) * scale, np.asarray(shift, float) - np.asarray(off, float)) for q in L]
			for q, o in zip(big, L): q.C = 255 * (np.clip(o.C, 0, 255) / 255) ** lift
			m = make_mesh(p, [big])
			if lk is None: m.looks[0]['flags'] = 8
			else: m.solid = 0; m.looks = [{'color': list(map(float, lk[1])), 'mat': {'glow': 1, 'glass': 2}[lk[0]], 'flags': 0, 'vert': 0, 'pad': 0}]; m.palette = []; m.lods[0].col[:] = 0
			m.lods = [m.lods[0]] * 3; ms.append(m)
	atdm.write(path, ms); print(os.path.basename(path), sum(len(m.lods[0].idx) for m in ms), 'triangles')


# ---------------- quick look ----------------
def look(pcs, out, views=((200, -35), (90, -8), (180, -10), (20, -35)), size=640, zoom=None):
	from PIL import Image
	P = np.vstack([q.P for q in pcs]); N = np.vstack([q.normals() for q in pcs]); C = np.vstack([q.C for q in pcs]); b = np.cumsum([0] + [len(q.P) for q in pcs]); I = np.vstack([q.I + o for q, o in zip(pcs, b)]); ims = []
	for yaw, pit in views:
		y, t = np.radians(yaw), np.radians(pit); f = A(np.cos(t) * np.cos(y), np.cos(t) * np.sin(y), np.sin(t)); r = np.cross(f, (0, 0, 1)); r = -r / np.linalg.norm(r); u = np.cross(f, r); u = u if u[2] > 0 else -u
		X, Y, Z = P @ r, P @ u, P @ f; lo, hi = A(X.min(), Y.min()), A(X.max(), Y.max())
		if zoom: c, half = zoom; lo = A(np.dot(c, r), np.dot(c, u)) - half; hi = lo + 2 * half
		s = (size - 30) / (hi - lo).max(); o = (lo + hi) / 2; L = 0.45 * u - 0.6 * f + 0.45 * r; L /= np.linalg.norm(L); H = L - f; H /= np.linalg.norm(H); l = np.clip(N @ L, 0, 1); sh = (0.32 + 0.12 * N[:, 2] + 0.75 * l)[:, None]; sp = 60 * np.clip(N @ H, 0, 1) ** 40
		col = srgb2lin(C) * sh; col = np.where(col < .0031, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055) * 255 + sp[:, None]; img = np.zeros((size * size, 3)) + (44, 84, 96); zb = np.full(size * size, 1e9)
		x = (X - o[0]) * s + size / 2; yy = size / 2 - (Y - o[1]) * s; T = I[(np.einsum('ij,j->i', np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), f) < 0)]; ext = np.maximum(np.ptp(x[T], 1), np.ptp(yy[T], 1)); 
		for lo_, hi_, k in ((0, 1.5, 2), (1.5, 4, 6), (4, 12, 16), (12, 999, 60)):
			S = T[(ext >= lo_) & (ext < hi_)]
			if not len(S): continue
			w = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k
			for part in np.array_split(S, len(S) * len(w) // 4000000 + 1):
				px = (x[part] @ w.T).ravel(); py = (yy[part] @ w.T).ravel(); z = (Z[part] @ w.T).ravel(); ok = (px >= 0) & (py >= 0) & (px < size) & (py < size); id_ = py[ok].astype(int) * size + px[ok].astype(int); z = z[ok]; cc = np.stack([(col[part][..., a] @ w.T).ravel()[ok] for a in range(3)], 1)
				od = np.lexsort((z, id_)); id_, z, cc = id_[od], z[od], cc[od]; first = np.r_[True, id_[1:] != id_[:-1]]; id_, z, cc = id_[first], z[first], cc[first]; win = z < zb[id_]; zb[id_[win]] = z[win]; img[id_[win]] = cc[win]
		ims.append(img.reshape(size, size, 3))
	Image.fromarray(np.clip(np.vstack([np.hstack(ims[i:i + 2]) for i in range(0, len(ims), 2)]) if len(ims) > 2 else np.hstack(ims), 0, 255).astype(np.uint8)).save(out)
