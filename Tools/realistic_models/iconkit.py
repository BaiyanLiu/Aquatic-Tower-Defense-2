"""The studio for the painted-looking icons made from real 3D scenes: materials, shared props and a renderer.
Scenes are built with x to the right, z up and y towards the viewer, about 100 units across."""
import json, os, sys, numpy as np
from kit import *
from kit import Piece
from pose import R as ueR
from scipy import ndimage as nd
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from PIL import Image
RIG = os.environ.get('ATD_RIG', os.path.join(ROOT, 'Content', 'ATDModels'))	# animals' .atdm and .json from rig.py
G = 256	# icon size
rgb = lambda *c: np.array(c, float)
GOLD, SILVER, IRON, BRASS, COPPER = rgb(255, 196, 70), rgb(214, 224, 236), rgb(120, 130, 146), rgb(226, 170, 84), rgb(214, 126, 84)
WOOD, WOOD2, SAND, IVORY = rgb(150, 98, 58), rgb(96, 58, 34), rgb(226, 200, 150), rgb(244, 234, 210)
# diffuse, highlight, its sharpness, mirror, alpha (0 = solid)
MATS = {'matte': (1, .24, 40, 0, 0), 'dull': (1, 0, 10, 0, 0), 'wet': (.95, .55, 70, .16, 0), 'metal': (.30, .75, 60, .95, 0), 'pearl': (.86, .60, 90, .40, 0), 'glow': (0, 0, 1, 0, 0), 'water': (.9, .8, 90, .30, .62), 'glass': (.6, 1, 90, .6, .34), 'smoke': (1, 0, 10, 0, .80), 'bubble': (1.1, 1, 40, .9, .26), 'gem': (.62, .95, 110, .55, 0), 'liq': (1, 1, 200, .2, .6), 'fluid': (1, 1, 200, .2, 0)}
KEYS = list(MATS)


def flat(p): return [q for x in p for q in flat(x)] if isinstance(p, (list, tuple)) else [p]


def mat(p, m):
	for q in flat(p): q.mat = m
	return p


def soft(p, a=None):
	"""Light, water and vapour: no ink line round them. a(P) fades them out"""
	for q in flat(p):
		q.soft = True
		if a is not None: q.a = np.clip(a(q.P), 0, 1)
	return p


def lum(p, c=None):
	"""Lights the pieces up: they show their colour whatever the light"""
	for q in flat(p):
		q.mat = 'glow'; q.soft = True
		if c is not None: q.C = np.tile(np.asarray(c, float), (len(q.P), 1))
	return p


def rot(rx=0, tilt=0, rz=0):
	"""Degrees. rz turns about the vertical, then rx leans towards the viewer, then tilt turns on the screen (counterclockwise)"""
	a, b, c = np.radians((rx, tilt, rz)); X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]]); Y = np.array([[np.cos(b), 0, -np.sin(b)], [0, 1, 0], [np.sin(b), 0, np.cos(b)]]); Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
	return Y @ X @ Z


def tr(p, s=1, rx=0, tilt=0, rz=0, at=(0, 0, 0), about=(0, 0, 0)):
	"""Copies of the pieces scaled, turned and moved"""
	M = rot(rx, tilt, rz); S = np.diag(np.broadcast_to(np.asarray(s, float), 3)); T = M @ S; ab = np.asarray(about, float); o = []
	for q in flat(p):
		n = Piece((q.P - ab) @ T.T + ab + np.asarray(at, float), q.I[:, ::-1] if np.linalg.det(T) < 0 else q.I, q.C.copy())
		for w in ('mat', 'soft', 'a', 'keep'):
			if hasattr(q, w): setattr(n, w, getattr(q, w))
		if hasattr(q, 'Nn'): v = q.Nn @ (M @ np.linalg.inv(S)).T; n.Nn = v / np.linalg.norm(v, axis=1)[:, None]
		o.append(n)
	return o


def fit(p, size, at=(0, 0, 0)):
	"""Scales the pieces to a largest width or height and centres them on a point"""
	P = np.vstack([q.P for q in flat(p)]); lo, hi = P.min(0), P.max(0); s = size / max(hi[0] - lo[0], hi[2] - lo[2]); return tr(p, s, at=np.asarray(at, float) - (lo + hi) / 2 * s)


def tint(p, f):
	for q in flat(p): q.C = np.clip(f(q.C, q.P), 0, 255)
	return p


# ---------------- the renderer ----------------
def env(r, u, x, L, horizon=True):
	"""A studio reflected in shiny things: bright above, a dark horizon, light from the sea floor and two lamps"""
	a, h = r @ u, r @ x; e = .22 + .75 * ss(-.15, .85, a) + .20 * ss(-.2, -.9, a) - (.22 * np.exp(-((a + .05) / .16) ** 2) if horizon else 0); return e + 1.5 * ss(.86, .95, r @ L) + .55 * ss(.90, .97, r @ (-.8 * x + .5 * u - .33 * L))


def raster(ps, f, r, u, s, o, S):
	P = np.vstack([q.P for q in ps]); N = np.vstack([q.Nn if hasattr(q, 'Nn') else q.normals() for q in ps]); C = np.vstack([q.C for q in ps]); K = np.concatenate([np.full(len(q.P), KEYS.index(getattr(q, 'mat', 'matte'))) for q in ps]); b = np.cumsum([0] + [len(q.P) for q in ps]); I = np.vstack([q.I + k for q, k in zip(ps, b)])
	x = (P @ r - o[0]) * s + S / 2; y = S / 2 - (P @ u - o[1]) * s; z = P @ f; V = np.hstack([N, C, np.concatenate([getattr(q, 'a', np.ones(len(q.P))) for q in ps])[:, None]]); W = np.repeat(np.arange(len(ps)), [len(q.P) for q in ps]); T = I[np.einsum('ij,j->i', np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]), f) < 0]; ext = np.maximum(np.ptp(x[T], 1), np.ptp(y[T], 1)) if len(T) else np.zeros(0)
	zb = np.full(S * S, 1e9); vb = np.zeros((S * S, 7)); kb = np.zeros(S * S, int); wb = np.zeros(S * S, int)
	for a0, a1, k in ((0, 1.5, 2), (1.5, 4, 6), (4, 12, 16), (12, 40, 52), (40, 160, 200), (160, 9999, 700)):
		Q = T[(ext >= a0) & (ext < a1)]
		if not len(Q): continue
		w = np.array([(i, j, k - i - j) for i in range(k + 1) for j in range(k + 1 - i)], float) / k
		for part in np.array_split(Q, len(Q) * len(w) // 3000000 + 1):
			px = (x[part] @ w.T).ravel(); py = (y[part] @ w.T).ravel(); ok = (px >= 0) & (py >= 0) & (px < S) & (py < S); i = py[ok].astype(int) * S + px[ok].astype(int); d = (z[part] @ w.T).ravel()[ok]; j = np.flatnonzero(ok)
			od = np.lexsort((d, i)); i, d, j = i[od], d[od], j[od]; g = np.r_[True, i[1:] != i[:-1]] if len(i) else np.zeros(0, bool); i, d, j = i[g], d[g], j[g]; win = d < zb[i]; i, d, j = i[win], d[win], j[win]
			tri, wi = part[j // len(w)], w[j % len(w)]; zb[i] = d; vb[i] = np.einsum('ijk,ij->ik', V[tri], wi); kb[i] = K[tri[:, 0]]; wb[i] = W[tri[:, 0]]
	return zb.reshape(S, S), vb[:, :3].reshape(S, S, 3), vb[:, 3:6].reshape(S, S, 3), kb.reshape(S, S), vb[:, 6].reshape(S, S), wb.reshape(S, S)


def meld(m, zb, n, C, K, W, ps, s, ss_):
	"""Melts the joins between touching parts of one thing: normals and colours run into each other where two parts meet at the same depth"""
	ok = np.array([getattr(q, 'mat', 'matte') in ('matte', 'dull', 'wet') and not hasattr(q, 'keep') and np.ptp(q.P, 0).max() * s > 26 * ss_ for q in ps]); org = m & ok[W]; e = np.zeros_like(m)
	for ax in (0, 1): j = org & np.roll(org, 1, ax) & (W != np.roll(W, 1, ax)) & (np.abs(zb - np.roll(zb, 1, ax)) * s < 1.6 * ss_); e |= j | np.roll(j, -1, ax)
	if not e.any(): return n, C
	r = 5.0 * ss_; t = np.clip(1 - nd.distance_transform_edt(~e) / r, 0, 1) * org; t = (t * t * (3 - 2 * t))[..., None]; w = nd.gaussian_filter(org.astype(float), r * .42) + 1e-6; f = lambda v, g: np.dstack([nd.gaussian_filter(v[..., i] * org, g) for i in range(3)]) / w[..., None]; n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
	return n * (1 - t) + f(n, r * .42) * t, C * (1 - t) + f(C, r * .42) * t


def crisp(m, zb, n, s, ss_):
	"""Deepens fine relief: normals lean further from their neighbourhood's average, except across edges"""
	n = n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); w = nd.gaussian_filter(m.astype(float), 1.6 * ss_) + 1e-6; b = np.dstack([nd.gaussian_filter(n[..., i] * m, 1.6 * ss_) / w for i in range(3)]); z = np.where(m, zb, 0); e = np.abs(z - nd.gaussian_filter(z, 1.6 * ss_) / w) * s / ss_; w2 = nd.gaussian_filter(m.astype(float), .7 * ss_) + 1e-6; d = np.dstack([nd.gaussian_filter(n[..., i] * m, .7 * ss_) / w2 for i in range(3)]) - b	# (finer than that is only the mesh's own facets)
	return n + d * (.75 * m * ss(3, 1, e) * ss(.7, .3, np.linalg.norm(d, axis=2)))[..., None]


tosrgb = lambda c: np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055) * 255


def shade(n, C, K, f, r, u, ao):
	n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; L = .45 * u - .6 * f + .45 * r; L /= np.linalg.norm(L); H = L - f; H /= np.linalg.norm(H); M = np.array([MATS[k] for k in KEYS])[K]; kd, ks, pw, mi, al = M.T; l = np.clip(n @ L, 0, 1); v = np.clip(-(n @ f), 0, 1); fr = (1 - v) ** 3
	alb = srgb2lin(np.clip(C, 0, 255)); out = alb * ((.32 + .12 * (n @ u) + .75 * l) * ao * kd)[:, None]; ref = f - 2 * (n @ f)[:, None] * n; metal = K == KEYS.index('metal'); e = np.where(metal, env(ref, u, r, L), env(ref, u, r, L, False)); pe = K == KEYS.index('pearl')
	ge = K == KEYS.index('gem'); tone = np.where(metal[:, None], alb * 1.25, np.where(pe[:, None], lerp(alb ** .5, np.stack([.85 + .55 * np.cos(7 * v + 2.2 * (n @ r) + k) for k in (0, 2.1, 4.2)], 1), np.clip(1.15 - 1.5 * np.ptp(alb, 1), .12, 1)), np.where(ge[:, None], alb ** .6, 1))); out = out + tone * (e * mi * np.where(metal, 1, np.where(ge, .30 + .7 * fr, .35 + .65 * fr)) * (.4 + .6 * ao))[:, None]
	c = tosrgb(out) + (np.clip(n @ H, 0, 1) ** pw * ks * 255 * (.5 + .5 * ao))[:, None]; gl = K == KEYS.index('glow'); c = np.where(gl[:, None], lerp(C, (255, 255, 255),   .42 * v ** 2), c); ao_ = np.where(al > 0, np.clip(al + (1 - al) * fr * 1.1, 0, 1), 1); lq = (K == KEYS.index('liq')) | (K == KEYS.index('fluid'))
	if lq.any():	# clear liquid: a dark rim, a sharp lamp in it, and the light it gathers on the far side
		x, y = n[lq] @ r, n[lq] @ u; w = v[lq]; rim = ss(.55, .08, w); far = ss(.15, .85, -(x + y) * .707) * (1 - rim); hi = np.maximum(ss(.955, .985, n[lq] @ H), .55 * ss(.12, .04, np.abs(x + .52)) * ss(.75, .35, np.abs(y - .15)) * ss(.2, .5, w)); q = C[lq] * (.62 + .38 * w)[:, None]; q = q * (1 - .42 * rim)[:, None]; q = q + (255 - q) * (.50 * far)[:, None]; q = q + (255 - q) * hi[:, None]; c[lq] = q; ao_[lq] = np.where(al[lq] > 0, np.clip(.50 + .45 * np.maximum(rim, .6 * far) + .6 * hi, 0, 1), 1)
	return c, ao_


class Icon:
	"""A scene: parts, plus lights painted around it"""
	def __init__(s, parts, halos=(), aura=None, pitch=-12, yaw=-90, frame=None, margin=.44, ink=1.5, shadow=.5): s.ink, s.shadow = ink, shadow; s.parts, s.halos, s.aura, s.pitch, s.yaw, s.frame, s.margin = flat(parts), halos, aura, pitch, yaw, frame, margin


def vivid(o, sat=.42, lift=.86):
	"""Richer, brighter colours for a finished picture: what has a colour gets more of it and a little more light, while white, pearl, silver and black stay as they are"""
	c = o[..., :3].astype(float) / 255; hi, lo = c.max(2, keepdims=True), c.min(2, keepdims=True); s = (hi - lo) / np.maximum(hi, 1e-4); w = ss(.10, .34, s) * ss(.06, .22, hi)
	c = c * (1 + w * (np.maximum(hi, 1e-4) ** (lift - 1) - 1)); hi = c.max(2, keepdims=True); c = hi - (hi - c) * (1 + sat * w * (1 - s * .75)); return np.dstack([np.clip(c * 255, 0, 255).round().astype(np.uint8), o[..., 3]])


def curl(P, N, k):
	"""The Kraken's arms are sculpted straight, and the game bends them. For a picture, arm k (0 to 7) sways and rolls up towards its tip"""
	L = P[:, 0].max(); q = np.linspace(0, 1, 200); a = np.radians((1 if k % 2 else -1) * (-34 * np.sin(q * np.pi * .9) + 215 * q ** 3.2)); C = np.stack([np.cos(a), np.sin(a)], 1) * L / 199; C = np.vstack([(0, 0), np.cumsum((C[1:] + C[:-1]) / 2, 0)]); t = np.clip(P[:, 0] / L, 0, 1); t0 = np.minimum(P[:, 0], 0)
	b = np.interp(t, q, a); c, s = np.cos(b), np.sin(b); x, y = (np.interp(t, q, C[:, i]) for i in (0, 1)); return np.stack([x + t0 - s * P[:, 1], y + c * P[:, 1], P[:, 2]], 1), np.stack([c * N[:, 0] - s * N[:, 1], s * N[:, 0] + c * N[:, 1], N[:, 2]], 1)


def sharpen(c, a, k=.55, g=.9):
	"""A light unsharp mask that keeps to the picture"""
	a = a.reshape(a.shape[0], -1)[..., :1]; w = nd.gaussian_filter(a[..., 0], g)[..., None] + 1e-4; return np.clip(c + k * a * (c - np.dstack([nd.gaussian_filter(c[..., i] * a[..., 0], g) for i in range(3)]) / w), 0, 255)


def render(ic, ss_=4):
	"""halos: (point, radius, colour, strength, in front?). aura: (colour, width, strength) of light round the whole outline. frame: only these parts set the size"""
	S = G * ss_; t, y = np.radians(ic.pitch), np.radians(ic.yaw); f = A(np.cos(t) * np.cos(y), np.cos(t) * np.sin(y), np.sin(t)); r = -np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(f, r); u = u if u[2] > 0 else -u
	F = np.vstack([q.P for q in flat(ic.frame or ic.parts)]); X, Y = F @ r, F @ u; o = ((X.min() + X.max()) / 2, (Y.min() + Y.max()) / 2); s = S * ic.margin / (max(np.ptp(X), np.ptp(Y)) / 2)
	S_ = lambda q: hasattr(q, 'soft'); sol = [q for q in ic.parts if not S_(q) and MATS[getattr(q, 'mat', 'matte')][4] == 0]; cl = [q for q in ic.parts if not S_(q) and MATS[getattr(q, 'mat', 'matte')][4] > 0]; img = np.zeros((S, S, 3)); al = np.zeros((S, S)); zb = np.full((S, S), 1e9)
	if sol:
		zb, n, C, K, _, W = raster(sol, f, r, u, s, o, S); m = zb < 1e8; n, C = meld(m, zb, n, C, K, W, sol, s, ss_); n = crisp(m, zb, n, s, ss_); m2 = nd.binary_closing(m, iterations=2); fill = m2 & ~m
		if fill.any(): j = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); zb[fill], n[fill], C[fill], K[fill] = (q[j[0], j[1]][fill] for q in (zb, n, C, K)); m = m2
		ao = np.ones((S, S))
		for sg, k in ((5 * ss_ / 4, .5), (16 * ss_ / 4, .45), (44 * ss_ / 4, .30)): w = nd.gaussian_filter(m.astype(float), sg) + 1e-6; b = nd.gaussian_filter(np.where(m, zb, 0), sg) / w; ao *= 1 - k * np.clip((zb - b) * s / (sg * 1.6), 0, 1)
		c, _ = shade(n[m], C[m], K[m], f, r, u, ao[m]); img[m] = np.clip(c, 0, 255); al[m] = 1
	for q in sorted(cl, key=lambda q: -(q.P @ f).mean()):
		z, n, C, K, _, _ = raster([q], f, r, u, s, o, S); m = (z < 1e8) & (z < zb)
		if m.any(): c, a = shade(n[m], C[m], K[m], f, r, u, np.ones(m.sum())); a0 = al[m]; na = a + a0 * (1 - a); img[m] = (np.clip(c, 0, 255) * a[:, None] + img[m] * (a0 * (1 - a))[:, None]) / na[:, None]; al[m] = na
	mask = al > .02; yy, xx = np.mgrid[:S, :S]; at = lambda p: ((np.asarray(p, float) @ r - o[0]) * s + S / 2, S / 2 - (np.asarray(p, float) @ u - o[1]) * s); back, bc = np.zeros((S, S)), np.zeros((S, S, 3)); front = np.zeros((S, S, 3))
	def under(a, c):	# paints light behind everything so far painted behind
		nonlocal back, bc; bc += (a * (1 - back))[..., None] * np.asarray(c, float); back = back + a * (1 - back)
	for h in ic.halos:
		p, q, c, k = h[:4]; x, y_ = at(p); a = k * np.exp(-2.6 * ((xx - x) ** 2 + (yy - y_) ** 2) / (q * s) ** 2); a = np.clip((a - .03 * k) / .97, 0, 1)
		if len(h) > 4 and h[4]: front += a[..., None] * np.asarray(c, float)
		under(a, c)
	if ic.aura: c, w, k = ic.aura; a = nd.gaussian_filter(nd.binary_dilation(nd.zoom(mask.astype(np.uint8), .25, order=0) > 0, iterations=max(1, int(w * ss_ / 16))).astype(float), w * ss_ / 10); a = nd.zoom(a, 4, order=1)[:S, :S]; under(np.clip(a * k * 1.2, 0, 1), c)
	fa, fc = np.zeros((S, S)), np.zeros((S, S, 3)); ga, gc = np.zeros((S, S)), np.zeros((S, S, 3))	# soft things, and the lights among them
	for q in sorted([q for q in ic.parts if S_(q)], key=lambda q: -(q.P @ f).mean()):
		z, n, C, K, va, _ = raster([q], f, r, u, s, o, S); m = (z < 1e8) & (z < zb)
		if not m.any(): continue
		if q.mat == 'glow': c, a = C[m], va[m]; ga[m] = np.maximum(ga[m], a); gc[m] = c
		else: c, a = shade(n[m], C[m], K[m], f, r, u, np.ones(m.sum())); a = a * va[m]
		fc[m] = np.clip(c, 0, 255) * a[:, None] + fc[m] * (1 - a)[:, None]; fa[m] = a + fa[m] * (1 - a)
	if ga.any():	# lights bloom, with a deeper rim of their own colour so they read on pale things too
		j = nd.distance_transform_edt(ga < .02, return_indices=True); G_ = gc[j[1][0], j[1][1]]; deep = 255 * (G_ / 255) ** 2.6; ed = np.clip(1 - j[0] / (2.2 * ss_), 0, 1) * ga[j[1][0], j[1][1]] * .75; bl = nd.gaussian_filter(ga, 5 * ss_) * .9 + nd.gaussian_filter(ga, 2 * ss_) * .35; under(np.clip(bl, 0, .8), 255 * (G_ / 255) ** 1.5); ed = ed * (1 - fa); fc += deep * ed[..., None]; fa = fa + ed
	win = np.minimum(np.minimum(xx, yy), np.minimum(S - 1 - xx, S - 1 - yy)) / (13. * ss_); win = np.clip(win, 0, 1); win = win * win * (3 - 2 * win); back = back * win; bc = bc * win[..., None]; front = front * win[..., None]	# no light is cut off by the tile's edge
	d = nd.distance_transform_edt(~mask) if mask.any() else np.full((S, S), 1e6); w = ic.ink * ss_; ol = np.clip(w - d + .5, 0, 1); sh = nd.gaussian_filter(np.roll(ol, (5 * ss_, 2 * ss_), (0, 1)), 4 * ss_) * ic.shadow; ink = A(9, 20, 32)
	img = np.clip(img + front * (1 - img / 255), 0, 255); pre = bc + 0.; a = back; a, pre = a + sh * (1 - a), pre + (sh * (1 - a))[..., None] * 0
	pre = pre * (1 - ol)[..., None] + ink * ol[..., None]; a = a * (1 - ol) + ol
	if ic.aura or ic.halos: g = np.clip(front + bc * .35, 0, 255); pre = pre + g * (ol * (1 - al))[..., None] * .8	# lights reach over the ink line
	pre = pre * (1 - al)[..., None] + img * al[..., None]; a = a * (1 - al) + al; pre = pre * (1 - fa)[..., None] + fc; a = a * (1 - fa) + fa; bx = lambda v: v.reshape(G, ss_, G, ss_, -1).mean((1, 3)); aa = bx(a); return np.dstack([sharpen(bx(pre) / np.maximum(aa, 1e-6), aa), np.clip(aa, 0, 1) * 255]).round().astype(np.uint8)


# ---------------- the game's own animals ----------------
BR = dict.fromkeys(('HorseshoeCrab', 'Archerfish', 'Jelly', 'Puffer', 'Eel', 'Mantis', 'Octopus', 'Lionfish', 'Thresher', 'Humpback', 'Crab', 'Piranha', 'Manta', 'Kraken', 'SeaStar', 'ShockEel', 'Parrotfish', 'Nautilus', 'Anglerfish', 'Megalodon', 'AcidVent'), .92)
def animal(n, view=240, tilt=0, size=60, at=(0, 0, 0), rx=0, recolor=None, lod=None, only=None, pose=None, stand=False, nolure=False):
	"""A game model seen from the same yaw as its own icon (about 240: facing right, 90 less: facing left), sized and centred. only(pivot) picks parts, pose {pivot: (pitch, yaw, roll)} turns them"""
	J = json.load(open(f'{RIG}/{n}.json')); base = next(k for k in sorted(BR, key=len, reverse=True) if n.startswith(k)); o = []; lod = (0 if size > 55 else 1) if lod is None else lod
	for m in atdm.read(f'{RIG}/{n}.atdm'):
		i = m.pivot
		if (i == 0 and not stand) or (n == 'Humpback' and i == 5) or (only and not only(i)) or (base == 'AcidVent' and i > 15): continue
		l = m.lods[min(lod, len(m.lods) - 1)]; P, N = l.pos.astype(float), l.nrm[:, :3] / 127.; W = np.eye(3); dy = 0
		if n == 'Kraken' and i > 1: (P, N), W = curl(P, N, i - 2), ueR(4, 22.5 + 45 * (i - 2))
		if n == 'Megalodon' and i == 5: W = ueR(-8)
		if n == 'ShockEel' and i > 1: q = -(i - 2) * .6 + .6; W = ueR(0, np.degrees(np.arctan(.6 * np.cos(q) * (3 + (i - 2) * 1.1) / 8.5))); dy = np.sin(q) * (3 + (i - 2) * 1.1)
		if pose and i in pose: W = ueR(*pose[i]) @ W
		P = P @ W.T + (A(*J[i][2]) if i > 1 else 0) - (A(*J[1][2]) if i == 0 and base != 'AcidVent' else 0) + (0, dy, 0); N = N @ W.T; mats = [k['mat'] for k in m.looks]
		c = np.where(np.array([k['vert'] for k in m.looks])[l.col[:, 3]][:, None] > 0, l.col[:, :3], np.clip(np.array([k['color'][:3] for k in m.looks])[l.col[:, 3]], 0, 1) ** .45 * 255).astype(float); q = Piece(P, l.idx[:, ::-1].astype(int), 255 * (np.clip(c, 0, 255) / 255) ** (1 / BR[base])); q.Nn = N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
		q.keep = True
		if set(mats) == {1}: q.mat = 'glow'
		if base == 'Anglerfish' and nolure and (set(mats) == {1} or P[:, 2].max() - P[:, 2].min() < 9 and P[:, 2].min() > 22): continue
		o.append(q)
	if recolor: tint(o, recolor)
	return fit(tr(o, rx=rx, tilt=tilt, rz=-90 - view), size, at)


def grey(k=1.0, to=(255, 255, 255)): return lambda C, P: (C @ A(.35, .5, .15))[:, None] * np.asarray(to, float) / 255 * k


def hue(to, keep=.25, k=1.25):
	"""Another colour for an animal, keeping its light and dark"""
	return lambda C, P: C * keep + (1 - keep) * k * (C @ A(.35, .5, .15))[:, None] * np.asarray(to, float) / 200


# ---------------- shapes ----------------
def sdpoly(p, pts):
	"""Signed distance to a flat outline"""
	v = np.asarray(pts, float); d = np.full(len(p), 1e18); s = np.ones(len(p))
	for a, b in zip(v, np.roll(v, 1, 0)):
		e, w = b - a, p - a; q = w - e * np.clip((w @ e) / max(e @ e, 1e-9), 0, 1)[:, None]; d = np.minimum(d, (q * q).sum(1)); c = np.stack([p[:, 1] >= a[1], p[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]]); s = np.where(c.all(0) | (~c).all(0), -s, s)
	return s * np.sqrt(d)


def smooth(pts, n=90):
	"""A closed smooth outline through a few points"""
	p = np.asarray(pts, float); k = len(p); q = np.vstack([p, p, p]); C = spline(np.c_[q, 0 * q[:, 0]], n * 3); return C[n:2 * n, :2]


def slab(pts, d, col, bevel=1.5, at=(0, 0, 0), h=.8, disp=None, holes=(), puff=0):
	"""An outline (x, z) given thickness d with rounded edges; puff swells its middle"""
	v = np.asarray(pts, float); H = [np.asarray(q, float) for q in holes]
	def f(P):
		q = sdpoly(P[:, [0, 2]], v)
		for g in H: q = np.maximum(q, -sdpoly(P[:, [0, 2]], g))
		return smax(q, np.abs(P[:, 1]) - d / 2 - puff * np.sqrt(np.clip(-q, 0, 60)), bevel)
	e = d / 2 + puff * 7 + 2; q = mesh(f, (v[:, 0].min() - 2, -e, v[:, 1].min() - 2), (v[:, 0].max() + 2, e, v[:, 1].max() + 2), h, disp, col if callable(col) else lambda P, N: np.tile(np.asarray(col, float), (len(P), 1))); q.P = q.P + A(*at); return q


def solid(f, lo, hi, col, h=.8, disp=None): return mesh(f, lo, hi, h, disp, col if callable(col) else lambda P, N: np.tile(np.asarray(col, float), (len(P), 1)))


def lathe(prof, col, n=72, smoothed=False, at=(0, 0, 0)):
	"""A turned shape about the vertical: (radius, height) from bottom to top"""
	p = np.asarray(prof, float)
	if smoothed: p = spline(np.c_[p, 0 * p[:, 0]], 70)[:, :2]
	else: p = np.vstack([np.vstack([a + (b - a) * t for t in (0, .06, .5, .94)]) for a, b in zip(p[:-1], p[1:])] + [p[-1:]])
	th = np.linspace(0, 2 * np.pi, n, endpoint=False); r = np.maximum(p[:, 0], .01); S = np.stack([r[:, None] * np.cos(th), r[:, None] * np.sin(th), np.repeat(p[:, 1:2], n, 1)], -1); q = loft(S, col if callable(col) else lambda P, u, v: np.tile(np.asarray(col, float), (len(P), 1))); q.P = q.P + A(*at); return q


def sheet(M, th, col):
	"""A bent plate over a grid of points (rows, columns, xyz). col(P, u across, v along, side 1 or -1)"""
	M = np.asarray(M, float); nv, nu = M.shape[:2]; n = np.cross(np.gradient(M, axis=1), np.gradient(M, axis=0)); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9); k = nu * nv; P = np.concatenate([(M + n * th / 2).reshape(-1, 3), (M - n * th / 2).reshape(-1, 3)]); I = grid(nu, nv)
	e = np.concatenate([np.arange(nu), nu * np.arange(1, nv) + nu - 1, k - 2 - np.arange(nu - 1), nu * np.arange(nv - 2, 0, -1)]); g = np.roll(e, -1); I = np.vstack([I, I[:, ::-1] + k, np.stack([e, e + k, g], 1), np.stack([g, e + k, g + k], 1)]); p = P[I[:len(grid(nu, nv))]]; m = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
	if np.einsum('ij,ij->i', m, n.reshape(-1, 3)[I[:len(m), 0]]).sum() < 0: I = I[:, ::-1].copy()
	U, W = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); return Piece(P, I, np.clip(col(P, np.tile(U.ravel(), 2), np.tile(W.ravel(), 2), np.r_[np.ones(k), -np.ones(k)]), 0, 255))


def ring(R, r, col, at=(0, 0, 0), a0=0, a1=360, n=90, ez=1.0, na=14):
	"""A hoop facing the viewer (or part of one); lay it flat with tr(rx=...)"""
	if a1 - a0 >= 360:	# a closed hoop, no seam
		t, p = np.meshgrid(np.linspace(0, 2 * np.pi, n, endpoint=False), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); N = np.stack([np.cos(p) * np.cos(t), np.sin(p), np.cos(p) * np.sin(t)], -1).reshape(-1, 3); P = np.stack([R * np.cos(t), 0 * t, R * ez * np.sin(t)], -1).reshape(-1, 3) + N * r; i, j = np.meshgrid(np.arange(n), np.arange(na), indexing='ij'); a, b, c, d = (((i + u) % n * na + (j + v) % na).ravel() for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))); I = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); e = P[I]
		if np.einsum('ij,ij->i', np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), N[I[:, 0]]).sum() < 0: I = I[:, ::-1].copy()
		q = Piece(P + A(*at), I, np.tile(np.asarray(col, float), (len(P), 1))); q.Nn = N; return q
	t = np.radians(np.linspace(a0, a1, n)); return tr([swept(np.stack([R * np.cos(t), 0 * t, R * ez * np.sin(t)], 1), [r * .3, r, r, r * .3], col, na, n, chord=(0, 1, 0))], at=at)[0]


def rod(a, b, r, col, r2=None, na=20): return swept([a, (A(*a) + A(*b)) / 2, b], [r, r if r2 is None else r2], col, na, 24)


def ballp(c, r, col, n=48):
	q = sphere((0, 0, 0), 1, col, n); q.Nn = q.P.copy() / np.maximum(np.linalg.norm(q.P, axis=1), 1e-9)[:, None]; q.P = q.P * r + A(*c) if np.size(r) == 1 else q.P * A(*r) + A(*c)
	if np.size(r) > 1: del q.Nn
	return q


def fuse(F, lo, hi, k=2.5, h=.7, disp=None, cut=()):
	"""Several shapes grown into one skin: F = [(distance function, colour or colour(P))]. Colours run into each other at the joins"""
	def f(P):
		d = F[0][0](P)
		for g, _ in F[1:]: d = smin(d, g(P), k)
		for g in cut: d = smax(d, -g(P), .8)
		return d
	def col(P, N):
		D = np.stack([g(P) for g, _ in F]); w = np.exp(-(D - D.min(0)) / (.45 * k)); w /= w.sum(0); return sum(w[i][:, None] * np.asarray(c(P) if callable(c) else np.tile(np.asarray(c, float), (len(P), 1)), float) for i, (_, c) in enumerate(F))
	return solid(f, lo, hi, col, h, disp)


def slabf(pts, d, puff=0, bevel=1.2):
	"""The distance function of a slab"""
	v = np.asarray(pts, float); return lambda P: (lambda q: smax(q, np.abs(P[:, 1]) - d / 2 - puff * np.sqrt(np.clip(-q, 0, 60)), bevel))(sdpoly(P[:, [0, 2]], v))


def turned(g, tilt=0, at=(0, 0, 0), rx=0, rz=0): M = rot(rx, tilt, rz); return lambda P: g((P - A(*at)) @ M)


def kelp(pts, w=3.2, col=(70, 146, 62), col2=(150, 200, 90)):
	"""A ruffled ribbon of weed, one smooth sheet"""
	C = spline(pts, 80); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.stack([-T[:, 2], 0 * T[:, 0], T[:, 0]], 1); t = np.linspace(0, 1, 80); u = np.linspace(-1, 1, 15); W = w * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .6 * (1 - .55 * t); M = C[:, None] + n[:, None] * (u[:, None] * W[:, None, None]) + A(0, 1, 0) * ((np.abs(u) ** 2)[:, None] * np.sin(t * 26)[:, None, None] * 1.1); return mat(sheet(M, .7, lambda P, a, v, s: lerp(col, col2, ss(.25, .0, np.abs(a - .5)) * .6 + .3 * v)), 'wet')


def splash(at, r, col=(70, 160, 220), foam=(244, 251, 255), s=0):
	"""Where something breaks the surface: ripples, a ragged ring of fine froth and a few drops thrown up"""
	R = np.random.RandomState(s); x, y, z = at; n = 230; a = R.uniform(0, 2 * np.pi, n); w = 1.02 + .13 * np.sin(a * 5 + s) + np.abs(R.randn(n)) * .20; hgt = np.maximum(0, 1.25 - w) * R.uniform(0, 1, n) * r * .9; q = r * R.uniform(.022, .085, n) * ss(2.0, 1.0, w).clip(.35)
	F = [(x + r * w_ * np.cos(t), y + r * .8 * w_ * np.sin(t), z + h_, e) for t, w_, h_, e in zip(a, w, hgt, q)]; D = [(x + r * 1.25 * np.cos(t), y + r * .9 * np.sin(t), z + r * R.uniform(.35, .95), r * R.uniform(.05, .10)) for t in R.uniform(0, 2 * np.pi, 9)]; return [plate((x, y, z - 1), r * 2.4, r * 1.4, col, rings=2, s=s), beads(F, foam, 'dull', 10), beads(D, lerp(col, (255, 255, 255), .35), 'liq', 16)]


def beads(L, col, m='liq', n=16):
	"""Many little balls as one piece, (x, y, z, radius, stretch along, direction) each; light and soft, with no ink line"""
	P, I, C, N, k = [], [], [], [], 0
	for b in L:
		q = ballp((0, 0, 0), 1, col, n); X = q.P * b[3]
		if len(b) > 4: d = A(*b[5]) / np.linalg.norm(b[5]); X = X + np.outer(X @ d, d) * (b[4] - 1); nn = q.Nn - np.outer(q.Nn @ d, d) * (1 - 1 / b[4]); nn /= np.linalg.norm(nn, axis=1)[:, None]
		else: nn = q.Nn
		P.append(X + A(*b[:3])); I.append(q.I + k); C.append(q.C); N.append(nn); k += len(X)
	o = Piece(np.vstack(P), np.vstack(I), np.vstack(C)); o.Nn = np.vstack(N); return soft(mat(o, m))


def stream(pts, r, col, s=0, whole=.55, wob=.55, spread=1.0, thin=.75, m='liq', haze=0):
	"""A jet of liquid along a path: smooth where it starts, then its waves grow until it parts into beads. whole: how much of it holds together"""
	R = np.random.RandomState(s); C = spline(pts, 500); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; e = L[-1] * whole; at = lambda l: np.array([np.interp(l, L, C[:, i]) for i in range(3)]); dr = lambda l: np.array([np.interp(l, L, T[:, i]) for i in range(3)]); lam = r * 5.2
	l = np.linspace(0, e, 260); t = l / e; rad = r * (1 - (1 - thin) * t) * (1 + wob * t ** 2.2 * np.sin(2 * np.pi * (l - e) / lam - .6)) * np.sqrt(np.clip((e - l) / (r * 1.6), 0, 1)) * np.sqrt(np.clip(l / (r * 1.4) + .02, 0, 1)); rad = np.maximum(rad, .03); q = swept([at(x) for x in l], rad, col, 26, 260); o = [soft(mat(q, m))]; B = []; x = e + r * .9; side = lambda d: A(-d[2], 0, d[0])
	while x < L[-1]:
		f = (x - e) / max(L[-1] - e, 1e-6); d = dr(x); z = r * thin * R.uniform(.72, 1.18) * (1 - .45 * f); j = side(d) * R.randn() * spread * f * r * 1.1; B.append((*(at(x) + j), z, 1.55 - .45 * f, d))
		if R.rand() < .75: B.append((*(at(min(x + z * 2.1, L[-1])) + side(d) * R.randn() * spread * r * (.5 + 1.3 * f)), z * R.uniform(.22, .42), 1.1, d))
		x += z * R.uniform(2.9, 3.9) * (1 + .35 * f)
	for i in range(haze): f = R.uniform(.1, 1); x = e + (L[-1] - e) * f; d = dr(x); B.append((*(at(x) + side(d) * R.randn() * spread * r * (1 + 2.6 * f)), r * R.uniform(.07, .2), 1.2, d))
	return o + ([beads(B, col, m)] if B else [])


def wisp(pts, w, col, s=0, a=.8, n=3.2):
	"""Rising vapour: a veil of fine threads that thins out at its edges and its top"""
	C = spline(pts, 220); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.linspace(-1, 1, 81); t = np.linspace(0, 1, 220); W_ = np.interp(t, np.linspace(0, 1, len(w)), w); D = np.stack([-T[:, 2], 0 * t, T[:, 0]], 1); M = C[:, None] + D[:, None] * (u[:, None] * W_[:, None, None]); q = Piece(M.reshape(-1, 3), grid(81, 220), np.tile(np.asarray(col, float), (81 * 220, 1)))
	if q.normals()[:, 1].mean() < 0: q.I = q.I[:, ::-1].copy()
	U, V = np.meshgrid(u, t); g = lambda x, y, z: noise(np.stack([x.ravel(), y.ravel(), np.full(x.size, z + s * 3.7)], 1)); wa = .55 * g(U * .8, V * 3, 1.) + .25 * g(U * 2, V * 7, 5.); X = U.ravel() + wa; f = ss(-.25, .55, g(X.reshape(U.shape) * n, V * 2.2, 9.)) * .75 + .5 * ss(.10, .0, np.abs(g(X.reshape(U.shape) * n * .8, V * 1.8, 14.))); q.a = np.clip(a * f * ss(1, .35, np.abs(U.ravel())) * ss(0, .14, V.ravel()) * ss(1, .5, V.ravel()), 0, 1); q.mat = 'dull'; q.soft = True; q.C = lerp(q.C, (255, 255, 255), .35 * f); return q


# ---------------- props ----------------
def pearl(c, r, col=(246, 240, 242)): return mat(ballp(c, r, col, 72), 'pearl')
def bubbles(L): return soft([mat(ballp(p[:3], p[3], (214, 242, 255), 32), 'bubble') for p in L])
def bubbletrail(a, d, n, r, s=0): q = np.random.RandomState(s); return bubbles([tuple(A(*a) + A(*d) * (i + .6) / n + q.uniform(-1, 1, 3) * r * 1.3) + (r * q.uniform(.45, 1) * (1 - .4 * i / n),) for i in range(n)])


def drop(c, s, col, tilt=0, m='gem'): return mat(tr([lathe([(0, -10), (5.5, -8.6), (8.2, -4.5), (8, 0), (5.6, 5), (2.6, 11), (.6, 17), (0, 18)], col, 48, True)], s / 28, tilt=tilt, at=c), m)


def bolt(pts, r=1.7, col=(255, 216, 60), fork=0, s=0):
	"""Lightning through the points: a finely jagged channel, thinning to its end, with a white-hot core and side branches"""
	q = np.random.RandomState(s); o = []
	def jag(P, n, w):
		P = [A(*p) for p in P]
		for _ in range(n):
			Q = [P[0]]
			for a, b in zip(P[:-1], P[1:]): d = b - a; Q += [(a + b) / 2 + A(-d[2], 0, d[0]) * q.choice((-1, 1)) * q.uniform(.4, 1) * w, b]
			P = Q
		return P
	def draw(P, r0, r1):
		R = np.linspace(r0, r1, len(P))
		for c, z, k, y in ((col, 1.0, .0, 0), ((255, 255, 246), .46, .0, 1.5)):
			o.extend(ballp(p + (0, y, 0), x * z, c, 12) for p, x in zip(P, R)); o.extend(rod(a + (0, y, 0), b + (0, y, 0), x * z, c, x1 * z, 10) for a, b, x, x1 in zip(P[:-1], P[1:], R[:-1], R[1:]))
	r = r * .66; M = jag(pts, 3 if len(pts) > 2 else 4, .16); draw(M, r, r * .35); L = np.linalg.norm(A(*pts[-1]) - A(*pts[0]))
	for i in range(fork * 2): j = int(len(M) * (.25 + .38 * i)); j = min(j, len(M) - 2); d = M[-1] - M[max(0, j - 2)]; d /= np.linalg.norm(d) + 1e-6; g = (1 if i % 2 else -1) * q.uniform(.6, .85); e = A(d[0] * np.cos(g) - d[2] * np.sin(g), 0, d[0] * np.sin(g) + d[2] * np.cos(g)); draw(jag([M[j], M[j] + e * L * q.uniform(.24, .36)], 3, .18), r * .5, .1)
	return lum(o)


def glows(pts, r, c, k=.5, front=False): return [(p, r, c, k, front) for p in pts]


def coin(c, r=16, tilt=0, rx=0, rz=0, emblem='trident', col=GOLD):
	"""A thick struck coin facing the viewer"""
	t = r * .20; L = [tr([lathe([(0, -t), (r * .97, -t), (r, -t * .7), (r, t * .7), (r * .97, t), (r * .84, t), (r * .80, t * .55), (0, t * .55)], col, 96)], rx=-90)]; z = t * .75; e = []
	if emblem == 'trident':
		w = r * .07; e = [rod((0, z, -r * .62), (0, z, r * .55), w, col), rod((-r * .34, z, r * .02), (r * .34, z, r * .02), w, col), rod((-r * .34, z, r * .02), (-r * .34, z, r * .44), w, col, w * .5), rod((r * .34, z, r * .02), (r * .34, z, r * .44), w, col, w * .5)]
	elif emblem == 'skull':
		f = lambda P: smax(smax(smin(ball((0, 0, r * .16), (r * .33, r * .22, r * .30))(P), ball((0, 0, -r * .14), (r * .21, r * .18, r * .18))(P), r * .09), -ball((-r * .13, r * .30, r * .13), (r * .11, r * .3, r * .10))(P), .4), -ball((r * .13, r * .30, r * .13), (r * .11, r * .3, r * .10))(P), .4)
		e = [ballp((s * r * .13, z * .8 + r * .13, r * .13), (r * .085, r * .05, r * .075), (96, 58, 20), 20) for s in (1, -1)] + [ballp((0, z * .8 + r * .185, -r * .035), (r * .035, r * .035, r * .05), (96, 58, 20), 20)] + tr([solid(f, (-r * .5, -r * .4, -r * .5), (r * .5, r * .4, r * .6), col, r * .013)], at=(0, z * .8, 0)) + [q for s in (1, -1) for q in [rod((-r * .55 * s, z * .8, -r * .45), (r * .55 * s, z * .8, r * .42), r * .06, col)] + [ballp((x * r * .57 * s, z * .8, y * r * .45 + d), r * .09, col, 16) for x, y in ((1, 1), (-1, -1)) for d in (-r * .05, r * .05)]]
	return mat(tr(L + e, rx=-rx, tilt=tilt, rz=rz, at=c), 'metal')


def sand(c, rx, ry=None, h=4, s=0, col=SAND):
	"""A low mound of rippled sand"""
	c = A(*c); ry = ry or rx * .5; f = lambda P: np.maximum(ball(c, (rx, ry, h))(P), c[2] - h * .45 - P[:, 2]); return mat(solid(f, c - (rx + 2, ry + 2, h + 2), c + (rx + 2, ry + 2, h + 2), lambda P, N: lerp(np.asarray(col) * .72, col, ss(-.4, .5, fbm(P * .16 + s, 3) + .5 * N[:, 2])) * (1 + .10 * noise(P * 2.2))[:, None], .8, lambda P, N: .5 * np.sin(P[:, 0] * .55 + 2.5 * noise(P * .06 + s)) * N[:, 2] + .5 * fbm(P * .1 + s, 2)), 'dull')


def rock(c, r, s=0, col=(150, 146, 152), col2=(96, 92, 104), h=.8, moss=.0):
	c, r = A(*c), np.broadcast_to(np.asarray(r, float), 3); k = r.mean() / 18
	def d(P, N): a, b, w = cells(P / k + 2 * noise(P / k * .15 + s)[:, None], 14, s); return k * (2.6 * fbm(P / k * .07 + s, 3) - 1.6 * ss(2, 0, b - a) + 1.8 * (w - .5) + .4 * fbm(P / k * .4, 2))
	def cl(P, N): q = lerp(col2, col, ss(-1.8, 1.8, d(P, N) / k + .8 * N[:, 2])); return lerp(q, (92, 152, 74), moss * ss(.2, .7, N[:, 2]) * ss(-.05, .2, fbm(P / k * .08 + s + 9, 2))) * (1 + .10 * noise(P * 1.3))[:, None]
	return solid(ball(c, r), c - r * 1.35 - 2, c + r * 1.35 + 2, cl, h, d)


def smoke(balls, col, s=0, m='smoke', h=.7):
	"""Billows: big puffs that break into smaller and smaller ones"""
	B = np.asarray(balls, float); F = [ball(b[:3], b[3]) for b in B]
	def f(P):
		d = F[0](P)
		for g in F[1:]: d = smin(d, g(P), 3.5)
		return d
	pf = lambda P, z, k: np.clip(1 - (cells(P + 1.2 * noise(P * .2 + s)[:, None], z, k)[0] / (z * .8)) ** 2, 0, 1); D = lambda P: 2.6 * pf(P, 7.5, s) + 1.3 * pf(P, 3.6, s + 1) + .6 * pf(P, 1.9, s + 2)
	return mat(solid(f, (B[:, :3] - B[:, 3:]).min(0) - 5, (B[:, :3] + B[:, 3:]).max(0) + 5, lambda P, N: lerp(np.asarray(col, float) * .50, col, ss(-.9, 1.2, N[:, 2] * .7 + (D(P) - 2.0) * .55)), h, lambda P, N: D(P)), m)


def gillfish(col=(96, 156, 220), belly=(236, 242, 246), back=None, stripe=None):
	"""A small plain silvery fish facing +x, about 60 long"""
	back = np.asarray(back if back is not None else np.asarray(col) * .62, float); b = body([(30, 1, 0, -1, 1, 2), (26, 4.5, 0, -4, 3.2, 2), (14, 9.5, .5, -8.5, 5.6, 2), (0, 11, .5, -10, 6, 2), (-14, 7.5, .5, -6.5, 4, 2), (-24, 3.6, .4, -2.8, 1.8, 2), (-29, 3.4, .4, -2.6, .9, 2)])
	def cl(P, N):
		e, h = fishscale(P, 2.6); c = lerp(belly, col, ss(-5, 2, P[:, 2])); c = lerp(c, back, ss(3, 9, P[:, 2])); c = c * (.86 + .14 * e + .10 * (h - .5) * (P[:, 0] < 14))[:, None]; c = lerp(c, back * .7, ss(1.2, .4, np.abs(np.hypot(P[:, 0] - 26, P[:, 2] * .9) - 13)) * .7 * (P[:, 0] < 18)); return lerp(c, stripe, ss(1.8, .8, np.abs(P[:, 2] - 1.5)) * (P[:, 0] < 14)) if stripe is not None else c
	L = [mat(solid(b, (-32, -9, -13), (33, 9, 14), cl, .7, lambda P, N: -.5 * ss(1, 0, np.abs(np.hypot(P[:, 0] - 26, P[:, 2] * .9) - 13)) * (P[:, 0] < 18)), 'wet')]; fc = lambda P, u, v, r: lerp(np.asarray(col) * .8, lerp(col, (255, 255, 255), .35), r * .7 + .2 * v)
	L += [rayfin([(-28, 0, -2), (-29, 0, .4), (-28, 0, 3)], [(-47, 0, -14), (-39, 0, 0), (-47, 0, 15)], 13, fc, thick=.5, notch=.05), rayfin([(10, 0, 9), (0, 0, 10.5), (-12, 0, 7)], [(3, 0, 20), (-10, 0, 18), (-19, 0, 11)], 11, fc, thick=.5, notch=.1), rayfin([(-6, 0, -8), (-16, 0, -5)], [(-14, 0, -16), (-22, 0, -9)], 7, fc, thick=.4)]
	L += [rayfin([(9, y * 5.4, -1), (8, y * 5.2, -5)], [(-4, y * 12, -3), (-1, y * 10, -12)], 7, fc, thick=.4) for y in (1, -1)]
	for y in (1, -1): L += eye((21.5, y * 4.1, 2.8), (.25, y, .1), 2.6, (236, 206, 96), np.asarray(col) * .9, .55)
	return L


_F = {}
def fish(at, size, tilt=0, col=(96, 156, 220), view=250, stripe=None, belly=(236, 242, 246), rx=0):
	k = (tuple(col), stripe if stripe is None else tuple(stripe))
	if k not in _F: _F[k] = gillfish(col, belly, stripe=stripe)
	return fit(tr(_F[k], rx=rx, tilt=tilt, rz=-90 - view), size, at)


def coral(at, s=0, H=40, col=(240, 110, 100), tip=(255, 214, 190), r=3.2, n=3, depth=2, lean=0, spread=.55, cups=.5):
	"""A branching coral grown as one skin, its pores part of the surface"""
	R = np.random.RandomState(s); F = []; T = []; col, tip = np.asarray(col, float), np.asarray(tip, float); foot = A(*at)
	def grow(p, d, l, r, k):
		m = p + d * l * .5 + R.randn(3) * (1, .4, 1) * l * .06; e = d + (0, 0, .15); e /= np.linalg.norm(e); q = m + e * l * .5; F.append((tube([p, m, q], [r, r * .9, r * (.62 if k == 0 else .82)], n=26), p, q, r))
		if k == 0: T.append(q)
		if k:
			for sg in (1, -1): w = A(-e[2], R.uniform(-.5, .5), e[0]) * sg; f = e + w * R.uniform(spread * .8, spread * 1.3); f /= np.linalg.norm(f); grow(q, f, l * R.uniform(.62, .85), r * .78, k - 1)
	for i in range(n): a = (i - (n - 1) / 2) * .55 + lean; d = A(np.sin(a), R.uniform(-.25, .25), np.cos(a)); grow(foot, d, H * R.uniform(.38, .46), r, depth)
	E = np.array([x for _, p, q, _ in F for x in (p, q)]); lo, hi = E.min(0) - r * 1.9 - 1, E.max(0) + r * 1.9 + 1; T = np.array(T); base = ball(foot, (r * (1.15 + .35 * n), r * 1.5, r * 1.15))
	def f(P):
		d = base(P)
		for g, p, q, rr in F:
			b = np.linalg.norm(P - (p + q) / 2, axis=1) - np.linalg.norm(q - p) / 2 - rr * 1.4; i = b < 5; e = b.copy(); e[i] = g(P[i]); d = smin(d, e, r * .75)
		return d
	pore = lambda P: ss(.30, .12, cells(P, r * 1.05, s)[0] / (r * 1.05)) * (cups > .1); h = max(.42, min(.8, r * .2))
	return [mat(solid(f, lo, hi, lambda P, N: lerp(lerp(col * (.86 + .14 * noise(P * .5))[:, None], tip, ss(r * 3.4, r * .4, cKDTree(T).query(P)[0]) * .85), tip, pore(P) * .45), h, lambda P, N: .16 * r * pore(P)), 'wet')]
def spiral(turns=7, H=80, W=10.5, r=15.5, g=.06, col=None, lip=(246, 150, 130), knob=0, knobs=9, canal=0, spine=0, ribs=0, sg=1, flare=1.15, squash=1.0):
	"""A coiled snail shell, apex up, its mouth turned to the viewer. knob: lumps on the shoulder, spine: long thorns, canal: how far the mouth runs down into a spout"""
	T = turns * 2 * np.pi; n = int(turns * 60); th = np.linspace(0, T, n); s = np.exp(-g * (T - th)); m = 44; ph = np.linspace(0, 2 * np.pi, m, endpoint=False); end = np.pi * .35; an = th - T + end; c = np.stack([W * s * np.cos(an) * sg, W * s * np.sin(an), H * (1 - s)], 1); col = col or (lambda P, u, v: lerp((214, 170, 120), (250, 236, 210), .5 + .5 * np.sin(v * 40)))
	def sec(i, k=1.0, open_=0.0):
		e = A(np.cos(an[i]) * sg, np.sin(an[i]), 0); q = 1 + knob * np.exp(-((ph - 1.0) / .45) ** 2) * (np.maximum(np.cos(an[i] * knobs), 0) ** 3) + ribs * np.cos(ph * 14); up = np.sin(ph); up = np.where(up < 0, up * (1 + canal * ss(.45, 1, -up) * ss(.86, 1, s[i])), up); a = r * s[i] * k * (1 + open_); return c[i] + (a * q * np.cos(ph))[:, None] * e + (a * q * squash * up * 1.05)[:, None] * A(0, 0, 1)
	fl = lambda i: (min(flare, 1.14) - 1) * ss(n - 34, n - 1, i); S = [sec(i, 1, fl(i)) for i in range(n)] + [sec(n - 1, k_, fl(n - 1)) for k_ in (1.02, 1.0, .95, .88)] + [sec(n - 7, .80), sec(n - 16, .72), sec(n - 26, .3)]; N = len(S)
	def cl(P, u, v): i = u * (N - 1); q = col(P, np.clip(i / n, 0, 1), v); q = lerp(q, lip, ss(n - 2, n + 1, i)); return lerp(q, np.asarray(lip, float) * .28, ss(n + 2.5, n + 5, i))
	L = [mat(loft(S, cl), 'wet')]
	if spine:
		for i in range(int(n * .30), n - 4):
			if (an[i] * knobs / (2 * np.pi)) % 1 > (an[i - 1] * knobs / (2 * np.pi)) % 1: continue
			for z, k in ((.75, 1), (-.35, .75)): e = A(np.cos(an[i]) * sg, np.sin(an[i]), 0); d = e * np.cos(z) + A(0, 0, np.sin(z)); p = c[i] + d * r * s[i] * .9; q = col(p[None], A(i / n), A(.2))[0]; L.append(mat(swept([p, p + d * spine * s[i] * k * .5 + (0, 0, 1), p + d * spine * s[i] * k + (0, 0, spine * s[i] * .22)], [r * s[i] * .17, r * s[i] * .11, .15], lambda P, t, q=q: lerp(q, (250, 230, 236), t * .7), 10, 10), 'wet'))
	return L


def scallop(col=(246, 160, 130), col2=(255, 222, 200), ribs=17, R=44, bulge=15, a0=66, inside=None, band=None):
	"""One fan shell, hinge at the bottom, its outside to the viewer"""
	nu, nv = ribs * 10 + 1, 70; a = np.radians(np.linspace(-a0, a0, nu)); v = np.linspace(0, 1, nv); w = np.cos(np.linspace(-ribs * np.pi, ribs * np.pi, nu)); e = np.abs(a) / np.radians(a0); rr = R * (1 - .16 * e ** 2.5 + .018 * w); V, Aa = np.meshgrid(v, a, indexing='ij'); X = rr * V ** .85 * np.sin(Aa) * 1.0; Z = rr * V ** .85 * np.cos(Aa); hump = np.sin(np.pi * np.clip(V * .80 + .12, 0, 1)) ** .8 * (1 - .75 * e ** 3); Y = bulge * hump + 1.1 * w * V ** .6 * (1 - .4 * e); M = np.stack([X, Y, Z], -1); inside = inside if inside is not None else (250, 236, 228)
	def cl(P, u, q, side): k = np.cos((u * 2 - 1) * ribs * np.pi); g = .5 + .5 * np.sin(q * 46 + 1.5 * noise(P * .12)); c = lerp(col, col2, ss(-.2, 1, k) * .55 + .25 * g * ss(.1, .5, q)); c = lerp(c, np.asarray(col) * .72, ss(-.4, -1, k) * .7); c = lerp(c, col2, ss(.35, 0, q) * .5); c = lerp(c, band, ss(.86, .93, q)) if band is not None else c; return np.where(side[:, None] * SG > 0, c, np.asarray(inside, float))
	SG = 1; q = sheet(M, 2.2, lambda *k: np.zeros((len(k[0]), 3))); n = q.normals(); SG = 1 if n[:nu * nv, 1].mean() > 0 else -1; q = sheet(M, 2.2, cl); L = [mat(q, 'wet')]
	for s in (1, -1): L.append(mat(slab([(s * 1, -1), (s * 15, -3), (s * 13, 8), (s * 9, 14), (s * 1, 9)], 3.4, lambda P, N: lerp(col, col2, .4 + .5 * np.sin(P[:, 0] * 2.2)), 1.2, (0, 2.5, 0)), 'wet'))
	return L


def oyster(at=(0, 0, 0), s=1, rim=(120, 112, 122), inner=(214, 206, 226), opened=72, seed=2):
	"""An open oyster, both halves showing their mother of pearl"""
	def half(up, k):
		th = np.linspace(0, 2 * np.pi, 120); v = np.linspace(0, 1, 34); q = 1 + .06 * np.sin(5 * th + k) + .04 * np.sin(11 * th + 2 * k) + .02 * np.sin(23 * th); V, T = np.meshgrid(v, th, indexing='ij'); X = 42 * q * V * np.cos(T); Y = 30 * q * V * np.sin(T); Z = 13 * V ** 2.2 + 1.3 * np.sin(9 * T + k) * V ** 5; M = np.stack([X, Y, Z], -1); L = [mat(sheet(M, 3.4, lambda P, u, w, side: np.where(side[:, None] * SG > 0, lerp(inner, np.asarray(rim, float), ss(.86, .95, w)), lerp(rim, np.asarray(rim, float) * .6, .5 + .5 * np.sin(w * 40)))) , 'wet')]; return L
	SG = 1; t = half(1, 0)[0].normals(); SG = 1 if t[:34 * 120, 2].mean() > 0 else -1; lo = half(1, seed); hi = tr(half(1, seed + 1.4), rx=-(180 - opened)); P = hi[0].P; hi = tr(hi, at=(0, -29 - P[P[:, 2] < P[:, 2].min() + 3, 1].mean(), 11 - P[:, 2].min())); return tr(lo + hi, s, at=at)


def heart(c, s, col, disp=None, m='gem', d=.62):
	"""A plump heart, one smooth swell from lobe to lobe and down to its point"""
	def f(P): x, y, z = P[:, 0] / 27, P[:, 1] / (27 * d) , (P[:, 2] + 3) / 27; return 11 * (x * x + y * y + z * z - 1 - np.cbrt((x * x + .06 * y * y) * z ** 3))
	return tr(mat([solid(f, (-36, -22, -36), (36, 22, 36), col, .7, disp)], m), s / 64, at=c)


def skull(c, r, col, hole, m='wet'):
	"""A small skull facing the viewer"""
	f = lambda P: smin(ball((0, 0, r * .30), (r * .82, r * .62, r * .74))(P), ball((0, r * .04, -r * .48), (r * .46, r * .50, r * .42))(P), r * .22)
	return tr([mat(solid(f, (-r, -r, -r * 1.1), (r, r, r * 1.2), lambda P, N: lerp(col, hole, np.clip(ss(r * .27, r * .21, np.hypot(np.abs(P[:, 0]) - r * .34, (P[:, 2] - r * .18) * 1.05)) + ss(r * .12, r * .07, np.hypot(P[:, 0] * 1.2, (P[:, 2] + r * .17) * .8)) + (np.abs(P[:, 0]) < r * .34) * ss(-r * .56, -r * .60, P[:, 2]) * ss(.25, .6, np.cos(P[:, 0] / r * 27) * -1), 0, 1) * (N[:, 1] > 0)), r * .035), m)], at=c)


def chain(pts, r=2.6, w=.75, col=GOLD, n=None):
	"""Links along a path, every other one edge on"""
	C = spline(pts, 200); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = n or int(L[-1] / (r * 2.5)); o = []
	for i in range(n):
		t = (i + .5) / n * L[-1]; p = np.array([np.interp(t, L, C[:, k]) for k in range(3)]); d = np.array([np.interp(min(t + 1, L[-1]), L, C[:, k]) - np.interp(max(t - 1, 0), L, C[:, k]) for k in range(3)]); a = np.degrees(np.arctan2(d[2], d[0])); o += tr([ring(r, w, col, n=28, ez=.62, na=8)], rx=75 if i % 2 else 0, tilt=a, at=p)
	return mat(o, 'metal')


def rope(pts, r=2, col=(206, 170, 110), k=.9):
	C = spline(pts, 160); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a = np.cross(T, (0, 1, 0)); a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; b = np.cross(T, a); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))] * k / r; return mat([swept(C + (np.cos(L + q)[:, None] * a + np.sin(L + q)[:, None] * b) * r * .5, [r * .62] * 2, lambda P, t: np.asarray(col) * (1 + .14 * noise(P * 2))[:, None], 9, 160) for q in (0, 2.09, 4.19)], 'dull')


def sstar(n, R, w, col, disp=None, bend=(0,), flat=.62, k=4., horns=(), turn=0, at=(0, 0, 0), s=1., m='wet', h=.42):
	"""A starfish facing the viewer, one skin: n arms of length R, w the arm's half width from the middle to the tip. horns: (point, length, width). col(P, N, r, a, e, q): r from the middle, a the angle within an arm (0 along it), e the depth inside the outline, q how near a horn is"""
	F = []
	for i in range(n):
		t = np.pi / 2 + 2 * np.pi * i / n + np.radians(turn); o = A(np.cos(t), 0, np.sin(t)); g = A(-o[2], 0, o[0]) * bend[i % len(bend)]; L = np.linspace(.04, 1, len(w)); F.append(tube([o * R * q + g * q * q for q in L], w, n=60))
	def body(P):
		P = P * (1, 1 / flat, 1); d = F[0](P)
		for f in F[1:]: d = smin(d, f(P), k)
		return d * flat
	H = [tube([A(*p) - (0, 2, 0), A(*p) + (0, l * .5, 0), A(*p) + (0, l, 0)], [q * 1.25, q, q * .35], n=16) for p, l, q in horns]; hd = lambda P: np.min([f(P) for f in H], 0) if H else np.full(len(P), 99.)
	f = lambda P: smin(body(P), hd(P), 1.4) if H else body(P); out = lambda P: -body(P * (1, 0, 1)) / flat
	def info(P): r = np.hypot(P[:, 0], P[:, 2]); a = (np.arctan2(P[:, 2], P[:, 0]) - np.pi / 2 - np.radians(turn) + np.pi / n) % (2 * np.pi / n) - np.pi / n; return r, a, out(P), hd(P)
	b = R + max(w) + 3 + max(map(abs, bend)); q = solid(f, (-b, -14, -b), (b, 24, b), lambda P, N: col(P, N, *info(P)), h, (lambda P, N: disp(P, N, *info(P))) if disp else None); return tr([mat(q, m)], s, at=at)


def dots(size, s=0):
	"""Loosely even spots over the xz plane: how far a point is from the nearest one, in spot spacings"""
	R = np.random.RandomState(s); n = int(70 / size) + 1; X, Z = np.meshgrid(np.arange(-n, n + 1), np.arange(-n, n + 1)); G_ = np.c_[(X + .5 * (Z % 2)).ravel(), .87 * Z.ravel()] * size + R.uniform(-.2, .2, (X.size, 2)) * size; T = cKDTree(G_); return lambda P: T.query(P[:, [0, 2]])[0] / size


def bluestar(**k):	# a blue linckia: five long smooth fingers
	d = dots(5.2, 2); return sstar(5, 44, [9, 7.6, 6.8, 6.4, 5.6], lambda P, N, r, a, e, q: lerp(lerp((22, 74, 206), (70, 158, 255), ss(-.3, .5, fbm(P * .10, 2) + .5 * N[:, 2])), (176, 226, 255), ss(.27, .15, d(P)) * .8 * (N[:, 1] > .2)), lambda P, N, r, a, e, q: .5 * ss(.3, .1, d(P)) * (N[:, 1] > .2), bend=(7, -8, 6, 9, -7), flat=.9, k=3, **k)
def biscuitstar(c0, c1, rim, **k):	# a biscuit star: broad pointed arms edged with big plates
	d = dots(5.4, 5); w = [21, 18.5, 13.5, 9, 4.6]; hw = lambda r: np.interp(r / 43, np.linspace(.04, 1, 5), w); pl = lambda r, e: ss(1.0, .75, e / np.minimum(4.8, .42 * hw(r)))
	return sstar(5, 43, w, lambda P, N, r, a, e, q: lerp(lerp(lerp(c0, c1, ss(-.5, .6, fbm(P * .1, 2) + .02 * (30 - r))), rim, pl(r, e) * ss(-.9, -.5, np.cos(r * .95)) * .9), rim, ss(.30, .2, d(P)) * (1 - pl(r, e)) * .8), lambda P, N, r, a, e, q: (1.0 * pl(r, e) * ss(-1, -.4, np.cos(r * .95)) + .9 * ss(.34, .1, d(P)) * (1 - pl(r, e))) * (N[:, 1] > -.2), flat=.5, k=7, **k)
def hornedstar(**k):	# a horned sea star: pale sand with dark horns down its arms
	H = [((0, 7, 0), 7, 3.4)]
	for i in range(5):
		t = np.pi / 2 + 2 * np.pi * i / 5 + np.radians(k.get('turn', 0)); H += [((x * np.cos(t), y, x * np.sin(t)), l, w) for x, y, l, w in ((13, 6.5, 6.5, 3.2), (24, 5, 5.5, 2.8), (33.5, 3.6, 4.5, 2.3), (41.5, 2.4, 3.4, 1.8))]
	return sstar(5, 46, [15, 12.6, 9.6, 6.8, 3.4], lambda P, N, r, a, e, q: lerp(lerp(lerp((222, 160, 104), (252, 220, 170), ss(-.4, .5, fbm(P * .1, 2) + .3 * N[:, 2])), (214, 96, 52), ss(4.5, 2.5, e) * .8), (92, 34, 26), ss(1.0, .1, q)), lambda P, N, r, a, e, q: .3 * ss(.6, .3, cells(P, 3, 3)[0]) * ss(1, 3, q), flat=.62, k=5, horns=H, **k)
def sunstar(**k):	# a sun star: eleven slim arms round a broad disc, banded cream and crimson
	d = dots(4.4, 7); return sstar(11, 46, [15, 10.5, 6.6, 5.4, 2.6], lambda P, N, r, a, e, q: lerp(lerp((206, 30, 62), (246, 84, 92), ss(-.4, .5, fbm(P * .1, 2) + .4 * N[:, 2])), (255, 232, 196), np.maximum(ss(24, 25.5, r) * ss(34, 32.5, r), ss(9, 7.5, r))), lambda P, N, r, a, e, q: 1.0 * ss(.36, .1, d(P)) * (N[:, 1] > .1), bend=(2, -2, 3, 0), flat=.6, k=3, **k)
def cushionstar(**k):	# a cushion star: a plump five-sided pillow
	d = dots(10.5, 4); return sstar(5, 41, [25, 21, 16, 11, 6], lambda P, N, r, a, e, q: lerp(lerp((104, 44, 170), (176, 102, 232), ss(-.4, .5, fbm(P * .09, 2) + .5 * N[:, 2])), (255, 184, 74), ss(.27, .21, d(P)) * (N[:, 1] > .15)), lambda P, N, r, a, e, q: 1.3 * ss(.30, .12, d(P)) * (N[:, 1] > .15), flat=.62, k=10, **k)
def pinkstar(**k):	# a small rose star with pale tips
	return sstar(5, 44, [13, 10.4, 8.6, 6.6, 4], lambda P, N, r, a, e, q: lerp((214, 40, 120), (255, 214, 226), np.maximum(ss(34, 44, r), ss(1.2, .3, np.abs(a) * r) * .6)), bend=(6, -5, 7, -6, 5), flat=.8, k=4, **k)


def star4(c, s, col=(255, 255, 255)):
	"""A sparkle"""
	v = [(np.cos(a) * q, np.sin(a) * q) for i in range(8) for a, q in ((np.pi / 4 * i, 1 if i % 4 == 0 else (.40 if i % 2 == 0 else .075)),)]; return lum([tr([slab([(x * 20, z * 20) for x, z in v], 1, col, .2, h=.4)], s / 20, at=c)])


def wave(col=(24, 104, 178), top=(112, 214, 226), foam=(248, 253, 255), s=0, d=20):
	"""A breaking wave, curling to the right: a hollow face streaked with fine foam, a thin lip, and spray flung off it"""
	o = smooth([(-49, -23), (-37, -16), (-23, -1), (-8, 17), (8, 27), (24, 28), (36, 20), (41, 8), (39, -3), (36, 5), (29, 13), (20, 14), (11, 7), (8, -5), (13, -16), (27, -21), (49, -23), (40, -26), (0, -27), (-40, -26)], 170); lip = spline([(-12, 0, 14), (0, 0, 24), (12, 0, 29), (26, 0, 28), (36, 0, 20), (41, 0, 8), (39, 0, -3)], 160); K = cKDTree(lip[:, [0, 2]]); 
	fm = lambda P: ss(4.6, 1.2, K.query(P[:, [0, 2]])[0] + 2.4 * noise(P * .30 + s) + 1.2 * noise(P * .8 + s)); flow = lambda P: np.hypot((P[:, 0] - 25) * .80, P[:, 2] - 3 + .10 * (P[:, 0] - 25)) + 1.2 * noise(P * .05 + s); ln = lambda P: (lambda q: ss(.80, .98, np.cos(q * 1.5 + 1.6 * noise(P * .07 + s))) * ss(-.25, .25, noise(P * .10 + s + 7)))(flow(P)); bub = lambda P: np.clip(1 - (cells(P, 2.6, s)[0] / 2.1) ** 2, 0, 1)
	def disp(P, N): m = fm(P); return (.22 * np.cos(flow(P) * 1.5 + 1.6 * noise(P * .07 + s)) * (np.abs(P[:, 1]) > 5) + .5 * fbm(P * .10 + s, 3)) * (1 - m) + m * (.3 + .9 * bub(P))
	def cl(P, N): m = fm(P); c = lerp(lerp(np.asarray(col, float) * .55, col, ss(-25, -4, P[:, 2])), top, ss(0, 27, P[:, 2] + 3 * noise(P * .12 + s)) * .85); c = lerp(c, foam, ln(P) * .62); return lerp(c, lerp(np.asarray(foam, float) * .82, foam, bub(P)), m)
	R = np.random.RandomState(s + 3); n = 210; i = R.randint(20, 160, n); u = np.abs(R.randn(n)); T = np.gradient(lip, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; S_ = [(*(lip[j] + A(-T[j][2], 0, T[j][0]) * (.4 + 3.4 * q) + T[j] * R.randn() * 2 + (0, R.uniform(-8, 9), 0)), R.uniform(.22, .85) / (1 + .7 * q)) for j, q in zip(i, u)]; B = [(R.uniform(-6, 46), R.uniform(4, 13), -22 + abs(R.randn()) * 1.3, R.uniform(.25, .8)) for _ in range(120)]
	return [mat(slab(o, d, cl, 6, disp=disp, h=.5), 'wet'), beads(S_, foam, 'dull', 10), beads(B, foam, 'dull', 10)]
def plate(c, rx, ry, col, col2=None, h=2.5, rings=0, m='wet', s=0):
	"""A round pool of water, seen from above; rings: fine ripples running out over it"""
	c = A(*c); col2 = np.asarray(col2 if col2 is not None else np.asarray(col) * .6, float); q = lathe([(0, -h), (.93, -h), (1, -h * .3), (.985, h * .2), (.95, h * .4)] + [(t, h * .4) for t in np.linspace(.93, 0, 150)], lambda P, u, v: np.zeros((len(P), 3)), 240); k = np.hypot(q.P[:, 0], q.P[:, 1]); top = q.P[:, 2] >= h * .39; n = rings * 2.2 or 3; w = np.cos((k + .022 * noise(q.P * 3 + s)) * n * 2 * np.pi); q.P[:, 2] += top * (.42 * w * ss(1, .5, k) + .3 * noise(q.P * (6, 9, 0) + s)); q.P = q.P * (rx, ry, 1) + c
	q.C = lerp(col, col2, ss(.1, 1, k)) * (1 + .16 * noise(q.P * .22 + s))[:, None]; q.C = lerp(q.C, (255, 255, 255), top * ss(.80, .99, w) * (.62 if rings else .2) * ss(1.0, .55, k) * (.55 + .45 * ss(-.4, .3, noise(q.P * .12 + s + 4)))); return soft(mat(q, m), lambda P: ss(1.0, .62, k))


def tentacle(pts, r, col=(150, 84, 190), sucker=(244, 206, 230), side=(0, 1, 0), n=16):
	"""A tapering arm with two rows of suckers on one side, its ends rounded off"""
	C = spline(pts, 420); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; s = A(*side) - T * (T @ A(*side))[:, None]; s /= np.linalg.norm(s, axis=1)[:, None]; w = np.cross(T, s); q = PchipInterpolator(np.linspace(0, 1, len(r)), r)(np.linspace(0, 1, 420)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; q = q * np.sqrt(np.clip(1 - np.clip(1 - L / r[0], 0, 1) ** 2, .02, 1)) * np.sqrt(np.clip(1 - np.clip(1 - (L[-1] - L) / max(r[-1], .5), 0, 1) ** 2, .003, 1)); th = np.linspace(0, 2 * np.pi, 120, endpoint=False); K = []; at = L[0] + r[0] * .8
	while at < L[-1] - 2: i = np.searchsorted(L, at); K.append((i, q[i])); at += max(1.0, q[i] * .72)
	S = C[:, None] + q[:, None, None] * (np.cos(th)[None, :, None] * s[:, None] + np.sin(th)[None, :, None] * w[:, None]); c0 = np.array([C[i] + (s[i] * .86 + w[i] * .46 * k) * x for i, x in K for k in (1, -1)]); rr = np.array([x * .29 for i, x in K for k in (1, -1)]); X = cKDTree(c0)
	body_ = loft(S, lambda P, u, v: lerp(np.asarray(col) * (1 + .20 * fbm(P * .3, 3) + .10 * noise(P * 1.6))[:, None], np.asarray(col) * .55, ss(.42, .22, cells(P, 2.6, 5)[0] / 2.6) * .55)); cups = []
	for i, x in K:
		for k in (1, -1): d = s[i] * .86 + w[i] * .46 * k; cups.append(mat(tr([lathe([(1.05, -.5), (1.0, .12), (.86, .34), (.66, .36), (.42, .16), (0, .10)], lambda P, u, v: lerp(lerp(col, sucker, ss(.05, .35, u)), np.asarray(sucker) * .62, ss(.62, .9, u)), 26)], x * .29)[0], 'wet')); q_ = cups[-1]; e = np.cross(d, T[i]); q_.P = q_.P @ np.array([np.cross(e, d) / np.linalg.norm(e), e / np.linalg.norm(e), d / np.linalg.norm(d)]) + C[i] + d * x * .97; q_ = outward(q_); q_.keep = True; cups[-1] = mat(q_, 'wet')
	return [mat(body_, 'wet')] + cups
def note(c, s, col=(150, 226, 255), double=False, tilt=0):
	"""A music note"""
	hd = lambda x, z: tr([ballp((0, 0, 0), (3.7, 2, 2.6), col, 28)], tilt=22, at=(x, 0, z)); L = hd(0, 0) + [rod((3.3, 0, .8), (3.3, 0, 18), .5, col)]
	if double: L += hd(13, 2) + [rod((16.3, 0, 2.8), (16.3, 0, 20), .5, col), slab([(2.9, 16), (16.8, 18), (16.8, 20.4), (2.9, 18.4)], 1.4, col, .3, h=.4)]
	else: L += [swept([(3.3, 0, 18), (4.6, 0, 14.5), (8.6, 0, 11.5), (8.2, 0, 6.5)], [.9, 1.3, .8, .1], col, 12, 40)]
	return lum(tr(L, s / 20, tilt=tilt, at=c))


def fang(a, b, r, col=IVORY): a, b = A(*a), A(*b); return mat(swept([a, (a + b) / 2, b], [r, r * .72, .1], lambda P, t: lerp(np.asarray(col) * .82, (255, 252, 244), ss(0, .5, t)), 18, 14), 'wet')


def run(module, out, names=None):
	"""Renders a module's scenes, S = {key: function}, on every core and writes one PNG each"""
	import importlib
	from multiprocessing import Pool
	os.makedirs(out, exist_ok=True); ks = [k for k in importlib.import_module(module).S if not names or str(k) in names]
	with Pool(min(14, len(ks))) as p: return [x for x in p.map(_one, [(module, k, f'{out}/{k}.png') for k in ks], 1) if x]


def centred(o):
	"""Moves a picture so that its solid art sits in the middle of the tile, as far as its faint edges allow (boon icons stand in a row)"""
	for ax in (0, 1):
		v = np.where((o[..., 3] > 128).any(1 - ax))[0]; e = np.where((o[..., 3] > 4).any(1 - ax))[0]; n = o.shape[ax]; d = int(round((n - 1 - v[0] - v[-1]) / 2)); o = np.roll(o, int(np.clip(d, -e[0], n - 1 - e[-1])), ax)
	return o


def _one(a):
	import importlib, time, traceback; t = time.time(); m, k, p = a
	try: o = vivid(render(importlib.import_module(m).S[k]()), .8, .78); Image.fromarray(centred(o) if str(k)[0] == 'b' else o, 'RGBA').save(p); return None if time.time() - t < 45 else f'{k} {time.time() - t:.0f}s'
	except Exception: print(k, traceback.format_exc()[-600:]); return f'{k} failed'


def contact(files, out, cols=8, cell=256, small=0):
	S = Image.new('RGBA', (cols * cell, -(-len(files) // cols) * cell), (20, 48, 66, 255))
	for i, f in enumerate(files):
		if not os.path.exists(f): continue
		q = Image.open(f).resize((small or cell,) * 2, 3); S.alpha_composite(q, (i % cols * cell + (cell - q.width) // 2, i // cols * cell + (cell - q.width) // 2))
	S.convert('RGB').save(out)


if __name__ == '__main__':	# python iconkit.py <module> <out folder> [key ...]
	import importlib; ks = sys.argv[3:]; print(run(sys.argv[1], sys.argv[2], ks)); ks = ks or [str(k) for k in importlib.import_module(sys.argv[1]).S]; contact([f'{sys.argv[2]}/{k}.png' for k in ks], f'{sys.argv[2]}/sheet.png', 6)
