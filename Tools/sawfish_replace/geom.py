"""Small procedural modeller for tower previews: lofted bodies, fin membranes, swept tubes and cones, built at three levels of
detail and written as ATDM meshes (Tools/atdm_tweaks/atdm.py). Colours are sRGB 0..255. Space is the game's: x forward, y right,
z up, unreal units."""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'atdm_tweaks'))
import atdm

LOD_RES = (1.25, 0.55, 0.3)	# resolution scale per level of detail


# ---------------- noise ----------------
def _hash(x, y, z):
	h = (x * 374761393 + y * 668265263 + z * 1440662683) & 0xFFFFFFFF
	h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
	return ((h ^ (h >> 16)) & 0xFFFFFFFF) / 4294967295.0


def noise(p):
	p = np.asarray(p, float)
	i = np.floor(p).astype(np.int64); f = p - i
	s = f * f * (3 - 2 * f)
	out = 0.0
	for dx in (0, 1):
		for dy in (0, 1):
			for dz in (0, 1):
				w = (s[:, 0] if dx else 1 - s[:, 0]) * (s[:, 1] if dy else 1 - s[:, 1]) * (s[:, 2] if dz else 1 - s[:, 2])
				out = out + w * _hash(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
	return out * 2 - 1


def fbm(p, octaves=3):
	p = np.asarray(p, float); a = 0.0; f = 1.0; s = 0.5
	for _ in range(octaves):
		a = a + noise(p * f) * s; f *= 2.1; s *= 0.5
	return a


# ---------------- mesh pieces ----------------
class Piece:
	"""One smooth surface: positions, colours (sRGB, N x 3) and triangles; normals come from the faces"""
	def __init__(self, P, I, C=None):
		self.P = np.asarray(P, float); self.I = np.asarray(I, np.int64)
		self.C = np.zeros((len(self.P), 3)) + 128 if C is None else np.asarray(C, float)

	def normals(self):
		p = self.P[self.I]
		f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
		n = np.zeros_like(self.P)
		for k in range(3):
			np.add.at(n, self.I[:, k], f)
		l = np.linalg.norm(n, axis=1, keepdims=True); l[l == 0] = 1
		return n / l

	def relief(self, amp, freq, seed=0.0):
		"""Pushes the surface in and out along its normals by fbm noise"""
		if amp == 0: return self
		n = self.normals()
		self.P = self.P + n * (fbm(self.P * freq + seed, 3) * amp)[:, None]
		return self

	def paint(self, fn):
		self.C = np.clip(np.asarray(fn(self.P, self.C), float), 0, 255); return self

	def moved(self, M=None, t=(0, 0, 0)):
		P = self.P @ (np.eye(3) if M is None else np.asarray(M)).T + np.asarray(t, float)
		return Piece(P, self.I.copy(), self.C.copy())


def grid_tris(nu, nv, wrap_u=False):
	"""Triangles of an nu x nv vertex grid (u fastest), optionally closed around u"""
	I = []
	us = nu if wrap_u else nu - 1
	for v in range(nv - 1):
		for u in range(us):
			a = v * nu + u; b = v * nu + (u + 1) % nu; c = a + nu; d = b + nu
			I += [(a, b, c), (b, d, c)]
	return np.array(I, np.int64)


def loft(xs, prof, na, color, cap=True):
	"""A closed body along x. prof(x) -> (cy, cz, w, h, n): centre, half width, half height, superellipse exponent.
	color(P) -> sRGB colours. Ends are closed with a point; cap may be (start, end) to leave one end open (a joint hidden
	inside another part), so its last ring keeps smooth normals instead of creasing into a flat cap."""
	xs = np.asarray(xs, float); P = []
	ang = np.linspace(0, 2 * np.pi, na, endpoint=False)
	for x in xs:
		cy, cz, w, h, n = prof(x)
		c, s = np.cos(ang), np.sin(ang)
		e = 2.0 / n
		P += [(x, cy + w * np.sign(ci) * abs(ci) ** e, cz + h * np.sign(si) * abs(si) ** e) for ci, si in zip(c, s)]
	P = np.array(P); I = list(grid_tris(na, len(xs), True))
	caps = (cap, cap) if isinstance(cap, bool) else tuple(cap)
	if any(caps):
		for end, row in ((0, 0), (1, len(xs) - 1)):
			if not caps[end]: continue
			cy, cz, w, h, n = prof(xs[row])
			k = len(P); P = np.vstack([P, [(xs[row] + (-0.01 if end == 0 else 0.01), cy, cz)]])
			for u in range(na):
				a = row * na + u; b = row * na + (u + 1) % na
				I.append((k, b, a) if end == 0 else (k, a, b))
	pc = Piece(P, np.array(I)); pc.C = color(pc.P); return pc


def sweep(pts, radii, na, color, flat=None, cap=True):
	"""A tube along a polyline; flat (0..1) squashes the section across the path's side axis"""
	pts = np.asarray(pts, float); radii = np.broadcast_to(np.asarray(radii, float), (len(pts),))
	T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
	up = np.array([0, 0, 1.0]) if abs(T[0] @ [0, 0, 1]) < 0.9 else np.array([0, 1.0, 0])
	Nv = np.cross(T[0], up); Nv /= np.linalg.norm(Nv)
	frames = []
	for t in T:
		Nv = Nv - t * (Nv @ t); Nv /= np.linalg.norm(Nv); frames.append((Nv.copy(), np.cross(t, Nv)))
	ang = np.linspace(0, 2 * np.pi, na, endpoint=False); P = []
	for p, r, (a, b) in zip(pts, radii, frames):
		for t in ang:
			P.append(p + a * np.cos(t) * r * (flat if flat else 1.0) + b * np.sin(t) * r)
	P = np.array(P); I = list(grid_tris(na, len(pts), True))
	if cap:
		for row, end in ((0, 0), (len(pts) - 1, 1)):
			k = len(P); P = np.vstack([P, [pts[row]]])
			for u in range(na):
				a = row * na + u; b = row * na + (u + 1) % na
				I.append((k, b, a) if end == 0 else (k, a, b))
	pc = Piece(P, np.array(I)); pc.C = color(pc.P); return pc


def cone(base, tip, r, na, color):
	base, tip = np.asarray(base, float), np.asarray(tip, float)
	n = 6
	pts = [base + (tip - base) * t for t in np.linspace(0, 1, n)]
	radii = [r * (1 - t) ** 0.9 + 0.02 for t in np.linspace(0, 1, n)]
	return sweep(pts, radii, na, color)


def spline(pts, n):
	"""n points along a Catmull-Rom curve through pts (so a fin's outline is round rather than a polygon)"""
	pts = np.asarray(pts, float)
	if len(pts) < 3:
		return np.array([np.interp(np.linspace(0, len(pts) - 1, n), np.arange(len(pts)), pts[:, k]) for k in range(3)]).T
	Q = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
	t = np.linspace(0, len(pts) - 1, n); i = np.minimum(t.astype(int), len(pts) - 2); s = (t - i)[:, None]
	p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
	return 0.5 * (2 * p1 + (p2 - p0) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * s ** 3)


def fin(root, edge, nu, nv, thick, color, bulge=0.0, ray_n=0, ray_depth=0.0, smooth=False):
	"""A membrane between a root curve (embedded in the body) and an edge curve, both nu x 3. Thick at the root, thin at the
	edge and the ends. Two skins (both sides); ray_n raised rays run from root to edge. smooth: the curves are splines
	through the given points instead of polylines."""
	root, edge = np.asarray(root, float), np.asarray(edge, float)
	u = np.linspace(0, 1, nu); v = np.linspace(0, 1, nv)
	if smooth:
		ri, ei = spline(root, nu), spline(edge, nu)
	else:
		ri = np.array([np.interp(np.linspace(0, len(root) - 1, nu), np.arange(len(root)), root[:, k]) for k in range(3)]).T
		ei = np.array([np.interp(np.linspace(0, len(edge) - 1, nu), np.arange(len(edge)), edge[:, k]) for k in range(3)]).T
	M = ri[None, :, :] * (1 - v[:, None, None]) + ei[None, :, :] * v[:, None, None]	# nv x nu x 3
	du = np.gradient(M, axis=1); dv = np.gradient(M, axis=0)
	n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
	ends = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.35
	t = thick * (1 - v[:, None] ** 1.6) * ends[None, :] * 0.5 + 0.06
	if ray_n:
		t = t + ray_depth * (np.abs(np.cos(u * np.pi * ray_n)) ** 6)[None, :] * (1 - v[:, None] * 0.7)
	M = M + n * (bulge * np.sin(np.pi * v)[:, None, None] * ends[None, :, None])
	top = (M + n * t[:, :, None]).reshape(-1, 3); bot = (M - n * t[:, :, None]).reshape(-1, 3)
	I1 = grid_tris(nu, nv); I2 = I1[:, ::-1] + len(top)
	pc = Piece(np.vstack([top, bot]), np.vstack([I1, I2]))
	uv = np.concatenate([np.stack(np.meshgrid(u, v), -1).reshape(-1, 2)] * 2)
	pc.C = color(pc.P, uv); return pc


# ---------------- writing ----------------
VC_LOOK = [{'color': [1.0, 1.0, 1.0, 1.0], 'mat': 0, 'flags': 0, 'vert': 1, 'pad': 0}]


def to_lod(pieces):
	P, N, C, I = [], [], [], []; base = 0
	for pc in pieces:
		P.append(pc.P); N.append(pc.normals()); C.append(pc.C); I.append(pc.I + base); base += len(pc.P)
	L = atdm.Lod()
	L.pos = np.vstack(P).astype(np.float32)
	L.nrm = np.zeros((len(L.pos), 4), np.int8); L.nrm[:, :3] = np.round(np.vstack(N) * 127).astype(np.int8)
	L.col = np.zeros((len(L.pos), 4), np.uint8); L.col[:, :3] = np.round(np.clip(np.vstack(C), 0, 255)).astype(np.uint8)
	I = np.vstack(I)
	# the game's winding (left-handed): face normal against the vertex normal
	p = L.pos[I].astype(float); f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); nn = L.nrm[I][:, :, :3].astype(float).sum(1)
	if (np.einsum('ij,ij->i', f, nn) > 0).mean() > 0.5:
		I = I[:, ::-1]
	L.idx = I.astype(np.uint32)
	return L


def srgb2lin(c):
	c = np.asarray(c, float) / 255.0
	return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def make_mesh(pivot, lods_pieces, solid=1):
	m = atdm.Mesh(); m.pivot = pivot; m.solid = solid; m.looks = [dict(l) for l in VC_LOOK]
	m.lods = [to_lod(p) for p in lods_pieces]
	cols = m.lods[0].col[:, :3].astype(float)
	q = np.unique(np.round(cols / 32) * 32, axis=0)
	keep = q[np.argsort([-(np.abs(cols - c).sum(1) < 48).sum() for c in q])][:8]
	m.palette = [list(map(float, srgb2lin(c))) for c in keep]
	return m
