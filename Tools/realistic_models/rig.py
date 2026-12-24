"""Splits a preview into the parts the game moves. python rig.py <out dir> Name ...  (writes <Name>.atdm with real levels of detail and <Name>.json with its pivots)"""
import sys, os, json, time, traceback, subprocess, tempfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import kit, atdm, tbl
from kit import Piece, vn, A, lerp
from geom import srgb2lin
HERE = os.path.dirname(os.path.abspath(__file__)); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
def cen(q): return (q.P.min(0) + q.P.max(0)) / 2
def sub(q, tri, P=None):
	"""The piece made of some of the triangles of q"""
	u, inv = np.unique(q.I[tri], return_inverse=True); r = Piece((q.P if P is None else P)[u], inv.reshape(-1, 3), q.C[u]); r.N = q.N[u]
	if hasattr(q, 'look'): r.look = q.look
	return r
def comp(I, use, n):
	"""Connected parts of the surface over the vertices in use"""
	t = I[use[I].all(1)]; e = np.vstack([t[:, :2], t[:, 1:]]); g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)); l = connected_components(g, False)[1]; l[~use] = -1; return l
def cut(q, J, t, ax=None, seed=None, field=None, cap=1e9, rw=None, soft=False):
	"""Cuts q at the plane through J, t pointing out into the limb. Both sides reach past the cut and close like a ball joint (ax None),
	like a hinge about ax, or just sink a little under each other (soft). Returns limb, body, the middle of the cut"""
	t = unit(t); J = A(*J); P = q.P; d = (P - J) @ t if field is None else field(P); n = len(P); seed = J + t * 6 if seed is None else A(*seed)
	l = comp(q.I, d > 0, n); ok = np.where(d > 0)[0]; assert len(ok), 'nothing beyond the cut'
	big = np.bincount(l[ok]); good = ok[big[l[ok]] > 20]; L = l == l[good[np.argmin(np.linalg.norm(P[good] - seed, axis=1))]]
	touch = np.zeros(n, bool); s = q.I[L[q.I].any(1)]; touch[s.ravel()] = True; edge = np.where(touch & ~L)[0]
	if not len(edge): return q, None, J
	if soft:
		D = min(cap, 9.0); near = (d <= 0) & (d > -D); m = comp(q.I, L | near, n); a = L | (near & (m == m[np.where(L)[0][0]])); b = ~L | (d < D)
		Pa, Pb = P.copy(), P.copy(); i = a & ~L; Pa[i] -= q.N[i] * (.10 + .10 * -d[i])[:, None]; i = b & L; Pb[i] -= q.N[i] * (.10 + .10 * d[i])[:, None]; Jc = P[edge].mean(0)
	else:
		Jc = P[edge]; Jc = (Jc.min(0) + Jc.max(0)) / 2; e2 = unit(np.cross(t, ax)) if ax is not None else unit(np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (0, 1, 0))); e1 = np.cross(e2, t)	# e2: the way the joint swings
		u, v = (P - Jc) @ e1, (P - Jc) @ e2; r = np.hypot(u, v); hw = np.abs(v[edge]).max() if ax is not None else r[edge].max(); hw = hw if rw is None else rw; D = min(cap, hw * .97)
		hu, hv = np.abs(u[edge]).max() + 1e-6, np.abs(v[edge]).max() + 1e-6; ang = np.arctan2(v / hv, u / hu); rho = np.hypot(u / hu, v / hv); o = np.argsort(ang[edge]); aa, rr = ang[edge][o], rho[edge][o]; w = np.linspace(-np.pi, np.pi, 41); K = np.exp(-(np.angle(np.exp(1j * (w[:, None] - aa[None]))) / .12) ** 2) + 1e-9; prof = (K @ rr) / K.sum(1); lim = np.interp(ang, w, prof)	# the outline of the cut, by angle
		near = (d <= 0) & (d > -D) & (rho < lim * 1.7); m = comp(q.I, L | near, n); a = L | (near & (m == m[np.where(L)[0][0]])); b = ~L | (d < D)
		def close(i):
			s = np.sqrt(np.maximum(1 - (np.abs(d[i]) / hw) ** 2, 0)); X = P.copy(); k = np.minimum(1, .995 * lim[i] / np.maximum(rho[i], 1e-9))
			if ax is None: k = np.minimum(k, s * lim[i] / np.maximum(rho[i], 1e-9)); U, W = u[i] * k, v[i] * k
			else: U, W = u[i] * k * (1 - .06 * np.abs(d[i]) / max(D, 1e-6)), v[i] * k * s
			X[i] = Jc + t * ((P[i] - Jc) @ t)[:, None] + e1 * U[:, None] + e2 * W[:, None]; return X
		Pa, Pb = close(a & ~L), close(b & L)
	return sub(q, a[q.I].all(1), Pa), sub(q, b[q.I].all(1) & ~(L[q.I].all(1) & (d[q.I] > D).any(1)), Pb), Jc


class Rig:
	def __init__(s, name, out, g, sc, sh, script):
		s.n, s.g, s.sc, s.sh = name, g, sc, np.asarray(sh, float); s.out = list(out)
		for q in s.out: q.N = q.normals()
		s.to = [1] * len(s.out); base = name
		if name not in open(HERE + '/tables.txt').read().split(): base = json.load(open(HERE + '/adv.json'))[name]
		s.T = [[a, p, list(L)] for a, p, L in tbl.pivots(base)]; s.old = [list(r[2]) for r in s.T]; s.inv = {}
		if name == 'ArcherfishCrossfire': s.old[4] = [-30.9, -21.4, 23.2]; s.old[5] = [-36.9, 22.9, 16.5]	# where the game had moved these fish
	def L(s, J): return [float(x) for x in A(*J) * s.sc + s.sh]
	def at(s, i, J): s.T[i][2] = s.L(J)
	def new(s, name, J): s.T.append([name, 1, s.L(J)]); s.old.append(s.T[-1][2]); return len(s.T) - 1
	def give(s, i, k): s.to[k] = i
	def where(s, i, fn):
		for k, q in enumerate(s.out):
			if s.to[k] == 1 and k not in s.skins and fn(cen(q), q): s.to[k] = i
	skins = (0,)
	def cut(s, i, k, J, t, ax=None, at=True, **kw):
		"""Cuts skin k at J and gives the limb to pivot i"""
		a, b, c = cut(s.out[k], J, t, ax, **kw); assert b is not None, (s.n, 'the limb is not joined on'); s.out[k] = b; s.out.append(a); s.to.append(i)
		if at: s.at(i, c)
		return c
Y, X_, Z_ = (0, 1, 0), (1, 0, 0), (0, 0, 1); BACK = (-1, 0, 0)
def tail(r, i, x, z, fin, k=0, ax=Z_, t=BACK): c = r.cut(i, k, (x, 0, z), t, ax); r.where(i, lambda c, q: c[0] < fin); return c


def archerfish(r):
	g = r.g; Z0, SL = g['Z0'], g['SL']; p = kit.hit(g['f'], (22, 0, Z0 - 3 * SL), (0, 1, 0))[0]; N0 = g['N0']; S = kit.OPTS.get('school', ((1.0, (0, 0, 0), 0.0),)); two = len(S) > 1
	r.skins = tuple(i * N0 for i in range(len(S)))
	for i, (sc, at, yaw) in enumerate(S):
		M = lambda q: A(*q) * sc + A(0, 0, Z0) * (1 - sc) + A(*at); m = M((54.6, 0, g['MZ']))
		if i == 2: tl, f1, f2 = r.new('Tail3', m), r.new('Tentacle', m), r.new('Tentacle', m); r.new('Muzzle3', m)
		else: tl, f1, f2 = ((4, 6, 7) if i == 0 else (5, 8, 9)) if two else (3, 4, 5); r.at((2, 3)[i], m) if two or i == 0 else None
		r.cut(tl, i * N0, M((-36.5, 0, g['zc'])), BACK, Z_); r.give(tl, i * N0 + 3); r.give(f2, i * N0 + 4); r.give(f1, i * N0 + 5); r.at(f2, M(p - A(0, .6, 0))); r.at(f1, M((p - A(0, .6, 0)) * (1, -1, 1)))
def shark(r):
	if r.g['BIG']: return megalodon(r)
	r.cut(6, 0, (-42.5, 0, 21), BACK)
	for i, s in ((4, -1), (5, 1)): r.cut(i, 0, (16.0, 11.2 * s, 11.5), (0, s, 0), X_)
def megalodon(r):
	g = r.g; MC = g['MC']; a = -.10
	def zz(P): q = P - MC; return q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)
	t = unit((.97, 0, -.25)); jaw(r, 5, (44, 0, -13), lambda P: (P - A(61, 0, -8)) @ t, lambda P: -zz(P), g['bx'], .8)
	r.where(5, lambda c, q: c[0] > 60 and zz(c[None])[0] < 0 and len(q.P) < 200)
	for i, s in ((3, -1), (4, 1)): r.cut(i, 0, (24, 26.5 * s, -15), (0, s, -.15), X_)
	k = 0
	for i, x, z in ((6, -53.5, 2.1), (7, -58.5, 2.4), (8, -76, 3.6), (2, -90.42, 5)): r.cut(i, k, (x, 0, z), BACK, Z_, cap=8); r.T[i][2] = [x, 0, z]; k = len(r.out) - 1
def jaw(r, i, J, plane, below, bx, h):
	"""Two closed halves for a mouth that opens: the jaw reaches back under the skin of the head, sinking in as it goes"""
	g = r.g; f = g['f']; ov = 9.0
	up = lambda P: kit.smax(f(P), np.minimum(plane(P), below(P)), .4)
	def low(P): p = plane(P); return kit.smax(f(P) + .2 * kit.ss(.5, -1.5, p) + .2 * np.maximum(-p, 0), -np.minimum(p + ov, below(P)), .4)
	q = kit.mesh(up, *bx, h, g['disp'], g['col']); q.N = q.normals(); r.out[0] = q; lo = A(*bx[0]); lo[0] = J[0] - 16; hi = A(*bx[1]); hi[2] = 12; q = kit.mesh(low, lo, hi, h, g['disp'], g['col']); q.N = q.normals(); r.out.append(q); r.to.append(i); r.T[i][2] = r.L(J)
def parrotfish(r): tail(r, 2, -30.0, .5, -40); fins(r, 3, 4, kit.hit(r.g['f'], (11, 0, -2), (0, 1, 0))[0], lambda c, q: abs(c[1]) > 11 and abs(c[2]) < 8 and c[0] < 8)
def fins(r, a, b, p, fn): p = A(p[0], p[1] - .6, p[2]); r.at(b, p); r.at(a, p * (1, -1, 1)); r.where(b, lambda c, q: fn(c, q) and c[1] > 0); r.where(a, lambda c, q: fn(c, q) and c[1] < 0)
def piranha(r): tail(r, 2, -27.5, .6, -38)
def anglerfish(r):
	m = lambda P: -4 + .10 * P[:, 0] + .004 * P[:, 1] ** 2; t = unit((.97, 0, -.25)); z0 = r.g['z0']
	jaw(r, 6, (4, 0, -14), lambda P: (P - A(7.5, 0, -4)) @ t, lambda P: m(P) - P[:, 2], ((-58, -36, -36), (54, 36, 38)), .85)
	r.where(6, lambda c, q: c[0] > 9 and c[2] < m(c[None])[0] and len(q.P) < 200); tail(r, 2, -46.5, 2, -62); fins(r, 3, 4, kit.hit(r.g['f'], (-14, 0, -6), (0, 1, 0))[0], lambda c, q: abs(c[1]) > 28 and c[0] < -10); r.at(5, (18, 0, z0)); r.where(5, lambda c, q: c[0] > 0 and c[2] > z0 + 1)
def eel(r): r.at(2, (39, 0, 110))
def shockeel(r):
	xs = [r.T[i][2][0] for i in range(2, 14)]; h = 4.25; last = {0: 0}; skins = [k for k, q in enumerate(r.out) if q.P[:, 0].min() < 15 and np.ptp(q.P[:, 0]) > 40]; r.skins = tuple(skins)
	for k in skins:
		j = k
		for i, x in enumerate(xs):
			if (r.out[j].P[:, 0].max() > x + h + 1) and r.out[j].P[:, 0].min() < x + h - 1: r.cut(i + 2, j, (x + h, 0, 0), BACK, Z_, at=False, cap=7.0); j = len(r.out) - 1
	for i, x in enumerate(xs): r.where(i + 2, lambda c, q: q.P[:, 0].max() < 20 and (c[0] <= x + h) and (c[0] > x - h or i == 11))
def jelly(r):
	g = r.g; K = g['K']; r.T = r.T[:2]; r.old = r.old[:2]; Z = g['Z']; ang = lambda c: np.arctan2(c[1], c[0]); R, H = g['R'], g['H']; r.skins = ()
	P0 = lambda q: q.P[:7].mean(0); near = lambda a, b: abs(np.angle(np.exp(1j * (a - b))))
	def groups(ks, n, off=0.0):
		for j in range(n):
			t = 2 * np.pi * (j + off) / n; mine = [k for k in ks if near(ang(P0(r.out[k])), t) <= np.pi / n + 1e-6 and r.to[k] == 1]
			if mine:
				i = r.new('Tentacle', np.mean([P0(r.out[k]) for k in mine], 0))
				for k in mine: r.give(i, k)
	tents = [k for k, q in enumerate(r.out) if len(q.P) == 44 * 7 + 2]; frills = [k for k, q in enumerate(r.out) if len(q.P) == 220 * 13 * 2]
	if K in ('box', 'wasp', 'nail'):
		k_ = g['k']; ms = max((k for k, q in enumerate(r.out) if not hasattr(q, 'look')), key=lambda k: len(r.out[k].P))
		for t in g['cs']:
			p = g['bell'](1.0, np.array(t), .97); d = A(np.cos(t), np.sin(t), 0); i = r.new('Tentacle', p); r.cut(i, ms, p + d * 1.6 * k_ - A(0, 0, 3.4 * k_), (d[0] * .45, d[1] * .45, -.9))
			for k in tents:
				if near(ang(cen(r.out[k])), t) < .7: r.give(i, k)
	elif K != 'moon':
		groups(tents, dict(striped=12, crystal=20, mane=8)[K], 0.0 if K != 'crystal' else .5)
	for k in frills: r.give(r.new('Tentacle', r.out[k].P[:13].mean(0)), k)
def octopus(r):
	g = r.g; arms = g['arms']; c0 = g['c0']; N_ = 200; ngr = 6; up = g['up']; cutat = []; order = {round(np.degrees(np.arctan2(a.C[60][1], a.C[60][0] - 8))): i for i, a in enumerate(arms[:ngr])}
	free = [3, 4, 5, 6, 7, 8]; angs = [np.arctan2(L[1], L[0]) for _, _, L in r.T[3:9]]
	for i, a in enumerate(arms):
		if i < ngr: o = unit((a.C[45] - c0) * (1, 1, 0)); s = (a.C - c0) @ o; j = int(np.argmax(s > 26)); th = np.arctan2(o[1], o[0]); pv = min(free, key=lambda k: abs(np.angle(np.exp(1j * (angs[k - 3] - th))))); free.remove(pv); c = r.cut(pv, 0, a.C[j], o, X_ if False else None, seed=a.C[j + 12], cap=4)
		else:
			b = (i - ngr) // 2; side = 1 if (i - ngr) % 2 == 0 else -1; j = (62, 52, 62)[b]; pv = (10 if side > 0 else 9) if b == 0 else r.new('Tentacle', a.C[j]); r.cut(pv, 0, a.C[j], a.T[j], seed=a.C[j + 14])
		cutat.append((pv, j))
	AT, n = g['AT'], N_
	for k, q in enumerate(r.out[:g_n(r)]):
		if k == 0 or hasattr(q, 'look'): continue
		c = cen(q); dd, w = AT.query(c); a, u = divmod(int(w), n); pv, j = cutat[a]
		if len(q.P) == 84 and u > j: r.give(pv, k)
	for i, tp in enumerate(g['tips']):
		for k, q in enumerate(r.out[:g_n(r)]):
			if len(q.P) > 300 and k and not hasattr(q, 'look') and np.linalg.norm(cen(q) - (tp + A(1, 0, 6.2))) < 1.5: r.give(cutat[ngr + i][0], k)
g_n = lambda r: r.n0
def kraken(r):
	g = r.g; c0 = A(5, 0, 0); at = []
	for i, a in enumerate(g['arms']):
		o = A(np.cos(np.radians(22.5 + 45 * i)), np.sin(np.radians(22.5 + 45 * i)), 0); j = int(np.argmax((a.C - c0) @ o > 36.5)); r.cut(i + 2, 0, a.C[j], o, seed=a.C[j + 20]); at.append(j); r.inv[i + 2] = -np.radians(22.5 + 45 * i)
	for k, q in enumerate(r.out[:r.n0]):
		if len(q.P) == 98: a, u = divmod(int(g['AT'].query(cen(q))[1]), 260); r.give(a + 2, k) if u > at[a] else None
def mantis(r):
	k = kit.OPTS.get('weapon', 'club'); r.cut(3, 0, (-32.5, 0, 11.6), (-1, 0, -.35), Y); r.where(3, lambda c, q: c[0] < -40)
	for i, s in ((4, -1), (5, 1)): r.at(i, (28.6, 4.5 * s, 56.6)); r.where(i, lambda c, q: c[1] * s > 3 and c[2] > 57 and c[2] < 70 and 27 < c[0] < 36 and np.ptp(q.P[:, 0]) < 14)
	for i, s in ((6, -1), (7, 1)): r.at(i, (43, 16 * s, 36.4)); r.where(i, lambda c, q: c[1] * s > 10.5 and c[0] > 45 and 12 < c[2] < 49.5)
def lionfish(r):
	g = r.g; tail(r, 5, -32.5, .2, -44); F = g['fan']; k0 = next(k for k, q in enumerate(r.out) if q is F[0]); p = g['p0'] - A(0, .8, 0)
	for j in range(len(F)): r.give(4, k0 + j); r.give(3, k0 + len(F) + j)
	r.at(4, p); r.at(3, p * (1, -1, 1)); r.at(2, (36.5, 0, -4.5))
def stonefish(r):
	tail(r, 5, -34.0, -17, -42); p = kit.hit(r.g['f'], (12, 0, -16), (0, 1, 0))[0]; fins(r, 3, 4, p, lambda c, q: abs(c[1]) > 18 and len(q.P) > 1500); r.at(2, (39, 0, -8))
def puffer(r): c = tail(r, 3, -33.5, 7, -43)
def humpback(r):
	bz = lambda x: float(r.g['BZ'](x))
	for i, s in ((2, -1), (3, 1)): r.cut(i, 0, (20.5, 22.4 * s, bz(20) - 13.6), (0, s, -.25), X_, seed=(5, 50 * s, bz(4) - 25)); r.where(i, lambda c, q: c[1] * s > 40 and c[0] > -30)
	r.cut(4, 0, (-54, 0, bz(-54)), (-1, 0, .42), Y)
def crab(r):
	k = 1
	for i, x in enumerate((7, .5, -6, -11.5)):
		for s in (-1, 1): r.at((2 if s < 0 else 6) + i, (x, 19.5 * s, -2.5))
		for j in range(40): r.give(6 + i if j % 2 == 0 else 2 + i, k); k += 1
def turtle(r):
	for i, s in ((2, 1), (3, -1)): r.cut(i, 0, (22, 32.5 * s, 8.5), (.25, .97 * s, 0), Z_)
	for i, s in ((4, 1), (5, -1)): r.cut(i, 0, (-37, 24 * s, 5.6), (-.7, .7 * s, 0), Z_)
def manta(r):
	for i, s in ((2, -1), (3, 1)): r.cut(i, 0, (0, 20 * s, 1), (0, s, 0), X_)
def cuttlefish(r):
	n = 2 + 0; k = next(i for i, q in enumerate(r.out) if i > 2 and len(q.P) == 40 * 12 + 2); i = 2
	for y, z in ((1.9, 2.4), (4.6, 1.0), (5.4, -1.4), (3.2, -3.2)):
		for s in (1, -1): r.at(i, (34, y * s, z)); r.give(i, k); i += 1; k += 1
	for s in (1, -1): r.at(i, (34.5, 1.4 * s, -1.6)); r.give(i, k); r.give(i, k + 2); i += 1; k += 1
def horseshoe(r):
	r.at(2, (-37, 0, 3.5)); r.where(2, lambda c, q: c[0] < -50); xs = (16, 9, 2, -5, -12); ks = [k for k, q in enumerate(r.out) if len(q.P) == 26 * 10 + 2]; assert len(ks) == 10
	for a, b in ((0, (0, 1)), (1, (2,)), (2, (3, 4))):
		for s in (-1, 1):
			i = (3 if s < 0 else 6) + a; r.at(i, (np.mean([xs[j] for j in b]), 11 * s, 1))
			for j in b: r.give(i, ks[2 * j + (0 if s > 0 else 1)])
def shrimp(r):
	r.at(2, (-26, 0, -3.7)); [r.give(2, k) for k in range(4, 9)]
	for j, x in enumerate((11, 5, -1)): r.at(8 + j, (x, 3.4, 1)); r.at(5 + j, (x, -3.4, 1)); r.give(8 + j, 9 + 2 * j); r.give(5 + j, 10 + 2 * j)
	r.at(4, (27.4, 1.7, 9)); r.at(3, (27.4, -1.7, 9)); ks = [k for k, q in enumerate(r.out) if len(q.P) == 60 * 8 + 2]; assert len(ks) == 6
	for k in ks: r.give(4 if cen(r.out[k])[1] > 0 else 3, k)
def nautilus(r):
	g = r.g; r.out[1:2] = []; r.to[1:2] = []
	for f, lo, hi, i in ((g['bf'], (-12, -24, -46), (46, 24, 14), 12), (g['hood'], (-14, -24, -20), (44, 24, 24), 13)): q = kit.mesh(f, lo, hi, .5, g['disp'], g['col']); q.N = q.normals(); r.out.append(q); r.to.append(i)
	r.skins = (0,); m = np.arange(34) + 1; al = 2 * np.pi * np.arange(17) / 17
	for j in range(10): b = [k for k in range(17) if k * 10 // 17 == j]; r.at(2 + j, np.mean([(31, 8.6 * np.cos(al[k]), -13 + 8.4 * np.sin(al[k])) for k in b], 0)); [r.give(2 + j, 1 + 2 * k) for k in b]; [r.give(12, 2 + 2 * k) for k in b]
	r.at(12, (18, 0, -10)); r.at(13, (15, 0, 4)); r.where(12, lambda c, q: 10 < c[0] < 32 and abs(c[1]) > 8 and len(q.P) < 9000)
def seastar(r): pass


# ---------------- levels of detail ----------------
def reduce_(P, N, C, G, I, targets):
	a, b = tempfile.mktemp('.bin'), tempfile.mktemp('.bin')
	with open(a, 'wb') as f: f.write(np.array([len(P), len(I)], '<u4').tobytes()); [f.write(np.asarray(v, '<f4').tobytes()) for v in (P, N, C / 255)]; f.write(np.asarray(G, '<u4').tobytes()); f.write(np.asarray(I, '<u4').tobytes())
	subprocess.run([HERE + '/decim.exe', a, b] + [str(int(t)) for t in targets], check=True); d = open(b, 'rb').read(); os.remove(a); os.remove(b); at = 0; L = []
	for _ in targets:
		m, t = np.frombuffer(d, '<u4', 2, at); at += 8; R = []
		for w, ty in ((3, '<f4'), (3, '<f4'), (3, '<f4'), (1, '<u4')): R.append(np.frombuffer(d, ty, m * w, at).reshape(m, w)); at += 4 * int(m) * w
		R.append(np.frombuffer(d, '<u4', t * 3, at).reshape(-1, 3)); at += 12 * int(t); L.append(R)
	return L
def lit(ms):
	"""Decorations whose glow mesh also holds plain parts showed those black: they become solid painted meshes of their own"""
	out = []
	for m in ms:
		mats = np.array([k['mat'] for k in m.looks]); used = {int(x) for L in m.lods for x in np.unique(L.col[:, 3])}
		if m.solid or not any(mats[u] == 0 for u in used): out.append(m); continue
		for want in (True, False):
			lods = []
			for L in m.lods:
				t = L.idx[(mats[L.col[L.idx[:, 0], 3]] == 0) == want]
				if not len(t): continue
				u, inv = np.unique(t, return_inverse=True); n = atdm.Lod(); n.pos, n.nrm, n.col = L.pos[u], L.nrm[u], L.col[u].copy(); n.idx = inv.reshape(-1, 3).astype(np.uint32)
				if want:
					for k in np.unique(n.col[:, 3]):
						if not m.looks[k]['vert']: x = np.clip(np.array(m.looks[k]['color'][:3], float), 0, 1); n.col[n.col[:, 3] == k, :3] = np.round(255 * np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055))
					n.col[:, 3] = 0
				lods.append(n)
			if not lods: continue
			q = atdm.Mesh(); q.pivot = m.pivot; q.lods = lods; q.solid = 1 if want else 0; q.looks = [{'color': [1.0] * 4, 'mat': 0, 'flags': 8, 'vert': 1, 'pad': 0}] if want else m.looks; q.palette = [list(map(float, srgb2lin(x))) for x in np.unique(lods[0].col[:, :3], axis=0)[:8].astype(float)] if want else m.palette; out.append(q)
	return out
def compact(m):
	"""Only looks in use, and every one on every level: the engine shifts a mesh's materials past a look without triangles"""
	U = sorted({int(x) for L in m.lods for x in np.unique(L.col[L.idx.reshape(-1), 3])}); t = np.zeros(256, np.uint8); t[U] = range(len(U)); m.looks = [m.looks[u] for u in U]
	for L in m.lods:
		L.col = L.col.copy(); L.col[:, 3] = t[L.col[:, 3]]; have = set(np.unique(L.col[L.idx.reshape(-1), 3]).tolist())
		for u in range(len(U)):
			if u in have: continue
			b = len(L.pos); c = np.zeros((3, 4), np.uint8); c[:, 3] = u; L.pos = np.vstack([L.pos, np.repeat(L.pos[:1], 3, 0)]); L.nrm = np.vstack([L.nrm, np.repeat(L.nrm[:1], 3, 0)]); L.col = np.vstack([L.col, c]); L.idx = np.vstack([L.idx, np.array([[b, b + 1, b + 2]], L.idx.dtype)])
	return m
def write(name, groups, keep, od, lift, floor):
	"""groups: {(pivot, look): pieces in the game's units about their pivot}"""
	ks = list(groups); P, N, C, G, I = [], [], [], [], []; b = 0
	for gi, k in enumerate(ks):
		for q in groups[k]: P.append(q.P); N.append(q.N); C.append(q.C); G.append(np.full(len(q.P), gi)); I.append(q.I + b); b += len(q.P)
	P, N, C, G, I = np.vstack(P), np.vstack(N), np.vstack(C), np.concatenate(G), np.vstack(I); C = 255 * (np.clip(C, 0, 255) / 255) ** lift; orig = atdm.read(f'{HERE}/../../Saved/RealisticPreview/original_models/{name}.atdm'); tg = []
	for l in range(3): o = sum(len(m.lods[min(l, len(m.lods) - 1)].idx) for m in orig); kp = sum(len(m.lods[min(l, len(m.lods) - 1)].idx) for m in keep); cap = (130000, 43000, 20000) if name == 'JellyFingernail' else (200000, 62000, 27000); tg.append(max(min(o, cap[l]) - kp, floor[l]))
	tg[1] = min(tg[1], tg[0]); tg[2] = min(tg[2], tg[1]); lv = reduce_(P, N, C, G, I, tg); ms = [compact(m) for m in lit(keep) if len(m.lods[0].idx)]; seen = {}
	for l, (p, n, c, g, i) in enumerate(lv):
		p, n, c, i = p.astype(float), n.astype(float), c.astype(float) * 255, i.astype(np.int64); fn = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]]); vg = g[i[:, 0], 0]
		for gi, k in enumerate(ks):
			t = i[vg == gi]
			if not len(t):
				if gi in seen: seen[gi].lods.append(seen[gi].lods[-1])
				continue
			u, inv = np.unique(t, return_inverse=True); L = atdm.Lod(); L.pos = p[u].astype(np.float32); nn = n[u]; nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]; L.nrm = np.zeros((len(u), 4), np.int8); L.nrm[:, :3] = np.round(nn * 127); L.col = np.zeros((len(u), 4), np.uint8); L.idx = inv.reshape(-1, 3)[:, ::-1].astype(np.uint32)
			if k[1] is None: L.col[:, :3] = np.round(np.clip(c[u], 0, 255))
			if gi not in seen:
				m = atdm.Mesh(); m.pivot = k[0]; m.lods = []; seen[gi] = m
				if k[1] is None: m.solid = 1; m.looks = [{'color': [1.0] * 4, 'mat': 0, 'flags': 8, 'vert': 1, 'pad': 0}]; q = np.unique(np.round(c[u] / 32) * 32, axis=0); w = q[np.argsort([-(np.abs(c[u] - x).sum(1) < 48).sum() for x in q])][:8]; m.palette = [list(map(float, srgb2lin(x))) for x in w]
				else: m.solid = 0; m.looks = [{'color': list(map(float, k[1][1])), 'mat': {'glow': 1, 'glass': 2}[k[1][0]], 'flags': 0, 'vert': 0, 'pad': 0}]; m.palette = []
			seen[gi].lods.append(L)
	ms += [seen[g] for g in sorted(seen)]; atdm.write(f'{od}/{name}.atdm', ms); return [sum(len(m.lods[min(l, len(m.lods) - 1)].idx) for m in ms) for l in range(3)]


FIRST = {'Lionfish': dict(script='lionfish', scale=1.18, shift=(0, 0, 1)), 'Humpback': dict(script='humpback', scale=.84, shift=(4, 0, -4), lift=.66), 'Puffer': dict(script='puffer', scale=1.12, shift=(0, 0, 2)), 'Piranha': dict(script='piranha', scale=.92, lift=.7), 'Crab': dict(script='crab', scale=.9, shift=(-3, 0, -1.8), lift=.62), 'Kraken': dict(script='kraken', scale=1.62, lift=.62)}
for k_, v_ in FIRST.items():
	v_.setdefault('lift', .74); v_['keep'] = [(k_, (lambda i, m: m.pivot in (0, 5)) if k_ == 'Humpback' else (lambda i, m: m.pivot == 0))] if k_ in ('Lionfish', 'Humpback', 'Puffer') else []
MON = ('Crab', 'Piranha', 'Turtle', 'Manta', 'Kraken', 'SeaStar', 'Cuttlefish', 'ShockEel', 'HorseshoeCrab', 'CleanerShrimp', 'Parrotfish', 'Nautilus', 'Anglerfish', 'Megalodon')
def one(a):
	n, od = a; t0 = time.time()
	try:
		from forms import FORMS
		fm = FIRST.get(n) or FORMS[n]; kit.OPTS.clear(); kit.OPTS.update(fm.get('opt', {})); g = {'__name__': 'preview'}; src = open(f'{HERE}/{fm["script"]}.py', encoding='utf-8').read()
		for x, y in fm.get('edit', ()): assert x in src, x; src = src.replace(x, y)
		if fm['script'] == 'shockeel': src = src.replace('for q in out: q.P = wave(q.P)', '')
		exec(compile(src, fm['script'] + '.py', 'exec'), g); out = g['out']; sc, sh, lf = fm.get('scale', 1), A(*fm.get('shift', (0, 0, 0))), fm.get('lift', 1); more = []
		if 'post' in fm: more = fm['post'](out, g)[len(out):]
		for q in (fm['extra']() if 'extra' in fm else ()): q.P = (q.P - sh) / sc; q.C = 255 * (np.clip(q.C, 0, 255) / 255) ** (1 / lf); more.append(q)
		r = Rig(n, out, g, sc, sh, fm['script']); r.n0 = len(out); globals()[fm['script']](r)
		for q in more: q.N = q.normals(); r.out.append(q); r.to.append(1)
		gr = {}
		for q, i in zip(r.out, r.to):
			w = Piece(q.P * sc + sh - (A(*r.T[i][2]) if i > 1 else 0), q.I, q.C); w.N = q.N
			if i in r.inv: c, s = np.cos(r.inv[i]), np.sin(r.inv[i]); M = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); w.P = w.P @ M.T; w.N = w.N @ M.T
			gr.setdefault((i, getattr(q, 'look', None)), []).append(w)
		keep = sum([kit.kept(a_, f_) for a_, f_ in fm.get('keep', ())], [])
		for m in keep:
			if m.pivot > 1 and m.pivot < len(r.old):
				for L in {id(l): l for l in m.lods}.values(): L.pos = (L.pos + np.array(r.old[m.pivot]) - np.array(r.T[m.pivot][2])).astype(np.float32)
		boss = n in ('Kraken', 'Megalodon', 'Anglerfish', 'Nautilus'); cnt = write(n, gr, keep, od, lf, (70000, 22000, 8000) if boss else (42000, 13000, 5000) if n in MON else (60000, 20000, 9000))
		json.dump(r.T, open(f'{od}/{n}.json', 'w')); return n, round(time.time() - t0), ' '.join(map(str, cnt)), len(r.T)
	except Exception: return n, round(time.time() - t0), traceback.format_exc()[-1100:]
if __name__ == '__main__':
	from multiprocessing import Pool
	os.environ.setdefault('OPENBLAS_NUM_THREADS', '2'); L = [(n, sys.argv[1]) for n in sys.argv[2:]]
	with Pool(min(6, len(L))) as p:
		for x in p.imap_unordered(one, L, 1): print(*x, flush=True)
