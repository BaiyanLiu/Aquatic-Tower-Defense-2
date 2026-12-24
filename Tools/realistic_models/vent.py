"""The Acid Vent and its forms: hot smokers (sulfide chimneys grown from flanges and knobs) and cold seeps (pitted carbonate and hydrate ice), with giant tube worms.
python -B vent.py <look folder or -> <out folder> [Name ...]   writes <Name>.atdm with three levels of detail for Content/ATDModels, and <Name>.json for icons.py"""
import json
from kit import *
V = paint_of(.74)
WORMS = [(26.2, 22.7, 43.8), (19.7, 26.7, 49.6), (13.8, 17.2, 47.0), (19.3, 23.3, 38.7), (29.2, 20.8, 35.3), (26.3, 21.6, 50.0), (-20.7, -17.8, 51.7), (-26.6, -13.8, 36.8), (-28.9, -15.4, 42.4), (-31.0, -22.9, 33.7), (-26.7, -24.2, 32.5), (-20.4, -12.5, 38.3), (32.4, 7.4, 44.3), (26.8, -.7, 49.4), (38.7, 6.7, 45.8)]
HOT = dict(cold=0, rock=V(132, 116, 150), rock2=V(80, 70, 108), body=V(176, 124, 96), dark=V(74, 68, 74), c1=V(255, 116, 20), c2=V(255, 214, 40), mat=V(240, 236, 214), tube=V(238, 236, 224), tube2=V(176, 186, 184), plume=V(255, 30, 60), plume2=V(255, 130, 120), hot=(1.9, .62, .10))
ICE = dict(cold=1, rock=V(146, 184, 216), rock2=V(98, 138, 186), body=V(140, 184, 220), dark=V(84, 128, 180), c1=V(150, 196, 226), c2=V(206, 230, 242), mat=V(244, 250, 252), tube=V(214, 226, 230), tube2=V(140, 164, 184), plume=V(190, 212, 230), plume2=V(246, 226, 246), hot=None)
FORMS = {
	'AcidVent': dict(HOT, rock=V(84, 78, 92), rock2=V(48, 45, 58), body=V(74, 64, 68), dark=V(40, 36, 44), mat=V(168, 156, 146), sul=.4),
	'AcidVentBlack': dict(HOT, body=V(120, 96, 150), dark=V(62, 50, 86), c1=V(230, 84, 40), c2=V(255, 150, 60), sul=.35, twins=1, crack=.26),
	'AcidVentChimney': dict(HOT, body=V(156, 74, 84), dark=V(78, 36, 60), c1=V(236, 60, 34), c2=V(255, 140, 60), sul=.3, twins=1, crack=.36, hot=(2.1, .32, .08), tall=1),
	'AcidVentSulfur': dict(HOT, rock=V(160, 156, 80), rock2=V(104, 110, 54), body=V(206, 172, 50), dark=V(120, 104, 36), c1=V(244, 180, 20), c2=V(255, 236, 40), sul=1.5, twins=1, crack=.14, plume=V(232, 104, 40), plume2=V(255, 176, 104)),
	'AcidVentCold': dict(ICE),
	'AcidVentBrine': dict(ICE, rock=V(112, 60, 190), rock2=V(62, 28, 128), body=V(140, 78, 214), dark=V(60, 26, 120), c1=V(178, 110, 240), c2=V(214, 170, 255), pool=1),
	'AcidVentMethane': dict(ICE, rock=V(60, 200, 180), rock2=V(16, 130, 134), body=V(50, 206, 180), dark=V(12, 110, 120), c1=V(130, 246, 206), c2=V(210, 255, 232), plume=V(255, 150, 220), ice=1)}


def stack(pts, r, s, flanges, cold=0, knob=1.0, bore=.55):
	"""A chimney: a crooked stem with knobs stuck to its sides and flanges, the ledges where hot water pooled and grew outward, open at the top"""
	R = np.random.RandomState(s); T = tube(pts, r, n=120); C, D = T.C, T.T; K = []
	for i in range(int(26 * knob)):
		t = R.uniform(.02, .93); j = int(t * 119); a = R.uniform(0, 2 * np.pi); q = T.R[j]; K.append(ball(C[j] + A(np.cos(a), np.sin(a), 0) * q * .82, A(1, 1, R.uniform(1.0, 2.1)) * q * R.uniform(.26, .46)))
	for t, w, h in flanges:
		j = int(t * 119); a = R.uniform(0, 6.28); K.append(ball(C[j] + A(np.cos(a), np.sin(a), 0) * T.R[j] * .30, (T.R[j] * w, T.R[j] * w * R.uniform(.85, 1), h)))
	e, n = C[-1], D[-1]; rt = T.R[-1]; I = tube([e - n * rt * 1.9, e - n * rt * .3, e + n * rt * 1.6], [rt * bore * .55, rt * bore, rt * bore * 1.35], n=40)
	def f(P):
		d = T(P)
		for k in K: d = smin(d, k(P), 1.5)
		return smax(smax(d, (P - e) @ n - .5 - 1.6 * fbm(P * .25 + s, 2), 1), -I(P), .8)
	f.mouth, f.dir, f.rt = e, n, rt * bore; f.stem = T; return f


def crust(s, cold):
	"""Pitted, runny mineral growth, stretched up the stem; carbonate is more eaten away"""
	def g(P, N):
		Q = P * (1, 1, .42); a, b, w = cells(Q + 1.5 * fbm(P * .12 + s, 2)[:, None], 5.2, s); c, _, v = cells(P, 3.0, s + 5)
		return 1.15 * ss(2.8, .3, a) * w + 1.1 * fbm(P * .22 + s, 3) - .9 * ss(1.0, 0, b - a) - (1.3 if cold else .7) * ss(1.25, .5, c) * (v > (.5 if cold else .68)) + .22 * noise(P * 1.6)
	return g


def skin(k, s, top, mouth=None):
	d = crust(s, k['cold']); S = k.get('sul', 1.0)
	def g(P, N):
		h = d(P, N); w = fbm(P * (.09, .09, .05) + s, 3); c = lerp(k['dark'], k['body'], ss(-.7, .9, h) * .8 + ss(-.2, .3, w) * .35)
		c = lerp(c, k['c1'], ss(-.10, .16, fbm(P * (.10, .10, .045) + s + 30, 3)) * .9 * min(1, S + .1)); y = ss(.14, .34, fbm(P * .085 + s + 60, 3) + .12 * N[:, 2]) * ss(-.5, .4, N[:, 2]); c = lerp(c, k['c2'], y * .9 * min(1, S)); c = lerp(c, k['mat'], ss(.24, .38, fbm(P * .11 + s + 90, 3)) * ss(.1, .6, N[:, 2]) * .85)
		if k.get('crack'): v = vein(P, s, k['crack']); c = lerp(c, V(255, 96, 22) if k['hot'][1] < .5 else V(255, 150, 40), ss(-1.1, -.2, v) * .85 * ss(-.04, .1, v + 1.1))
		if mouth is not None: q = np.linalg.norm(P - mouth, axis=1); c = lerp(c, lerp(k['c2'], k['mat'], .35 * k['cold']), ss(11, 6, q) * ss(-.4, .5, h) * .8 * min(1, S)); 
		return c * (1 + .12 * noise(P * .9))[:, None] * lerp((.62, .62, .68), (1, 1, 1), ss(0, 14, P[:, 2]))
	return g


def vein(P, s, amt):
	"""How deep inside a hot crack each point is (above 0 = in it)"""
	Q = P * (1, 1, .5) + 2.6 * fbm(P * .11 + s, 3)[:, None]; a, b, _ = cells(Q, 9.5, s + 40); return .75 * amt * ss(-.05, .2, fbm(P * .06 + s + 9, 2) + .05) * ss(8, 16, P[:, 2]) - .04 - (b - a)


def plume(at, s, k, n=54):
	"""A giant tube worm's plume: a blade-like red brush of fine gills round a pale core. Built about its own hinge"""
	R = np.random.RandomState(s); L = [swept([(0, 0, -1), (0, 0, 5), (0, 0, 11.5)], [1.0, 1.25, .35], lambda P, t: lerp(k['plume'], k['plume2'], ss(.2, .9, t)), 8, 8)]; f = R.uniform(0, 3.14); u = A(np.cos(f), np.sin(f), 0); w = A(-u[1], u[0], 0)
	for i in range(n):
		t = (i + .5) / n; a = i * 2.39996; o = u * np.cos(a) + w * np.sin(a) * .6; z = 1 + 9.2 * t; l = 4.6 * np.sin(np.pi * (.16 + .74 * t)) ** .8 * R.uniform(.85, 1.1)
		L.append(swept([o * .6 + (0, 0, z), o * l * .62 + (0, 0, z + 1.5), o * l + (0, 0, z + 3.8)], [.50, .46, .12], lambda P, q: lerp(lerp(k['plume'] * .72, k['plume'], ss(0, .4, q)), k['plume2'], ss(.6, 1, q) * .7), 5, 6))
	return L


def build(name):
	k = FORMS[name]; cold = k['cold']; s = 7; L = []; H = k['hot']; R = np.random.RandomState(s)
	# the ground: pillow lava, or a mound of cemented seep rock
	bs = [((0, 0, 3), (40, 40, 9)), ((-2, 0, 14), (24, 23, 14))]
	for i in range(15): a = i / 15 * 6.283 + R.uniform(-.15, .15); q = R.uniform(28, 35); z = R.uniform(8, 13); bs.append(((q * np.cos(a), q * np.sin(a), z * .55), (R.uniform(8, 12), R.uniform(8, 12), z)))
	B = [ball(c, r) for c, r in bs]; pool = A(-31, 14, 0)
	def G(P):
		d = B[0](P)
		for b in B[1:]: d = smin(d, b(P), 4 if cold else 1.6)
		d = np.maximum(d, -P[:, 2] - 2.5)
		if k.get('pool'): q = np.hypot((P[:, 0] - pool[0]) / 14, (P[:, 1] - pool[1]) / 12); d = smin(d, smax((q - 1.18) * 12, np.abs(P[:, 2] - 4) - 7.5, 3), 3); d = smax(d, -smax((q - .9) * 12, 6.5 - P[:, 2], 1), 1.2)
		return d
	gd = lambda P, N: (crust(s + 50, 1)(P, N) if cold else 1.3 * fbm(P * .16 + 3, 3) - .8 * ss(.9, .1, np.subtract(*cells(P + 2 * fbm(P * .1, 2)[:, None], 7.5, 5)[1::-1])) + .45 * fbm(P * .5, 3) + .22 * noise(P * 1.3))
	def gc(P, N):
		w = fbm(P * .08 + 12, 3); c = lerp(k['rock2'], k['rock'], ss(-.3, .3, w) * .7 + .3 * ss(0, .8, N[:, 2])); c = lerp(c, k['c2'], ss(.10, .30, fbm(P * .075 + 41, 3) + .1 * noise(P * .5)) * ss(.2, .7, N[:, 2]) * min(1, k.get('sul', 1.0)) * .9); c = lerp(c, k['mat'], ss(.20, .32, fbm(P * .10 + 77, 3)) * ss(.3, .8, N[:, 2]) * .85)
		if k.get('pool'): q = np.hypot((P[:, 0] - pool[0]) / 14, (P[:, 1] - pool[1]) / 12); c = lerp(c, V(255, 255, 255), ss(1.25, 1.05, q) * ss(.8, .95, q) * .7)
		return c * (1 + .10 * noise(P * .9))[:, None] * lerp((.6, .6, .66), (1, 1, 1), ss(-2, 9, P[:, 2]))
	L.append(mesh(G, (-56, -52, -4), (52, 52, 32), .95, gd, gc))
	# chimneys: the tall one, two small ones under the side plumes, and for the hot forms two more
	top = 128 if k.get('tall') else 84; C = [([(1, 1, 4), (-3, 2, top * .33), (1, -2, top * .66), (-2, 0, top)], [17, 13, 9.6, 6.6] if not k.get('tall') else [17, 13, 9.5, 5.4], 3, [(.22, 1.35, 4), (.45, 1.5, 3.4), (.66, 1.55, 3), (.86, 1.5, 2.6)]), ([(21, -14, 4), (25, -18, 24), (24, -17, 44)], [8.5, 6.4, 4.6], 11, [(.4, 1.5, 2.4), (.8, 1.45, 2)]), ([(-20, 19, 4), (-24, 23, 20), (-23, 22, 34.5)], [8, 6, 4.4], 19, [(.5, 1.5, 2.2)])]
	if k.get('twins'): C += [([(4, 25, 4), (6, 29, 36), (3, 30, 74)], [9, 7, 4.8], 23, [(.35, 1.6, 2.4), (.62, 1.7, 2.2), (.85, 1.5, 2)]), ([(-6, -25, 4), (-4, -30, 28), (-7, -29, 57)], [8.6, 6.6, 4.6], 31, [(.45, 1.6, 2.3), (.78, 1.6, 2)])]
	for pts, r, sd, fl in C:
		f = stack(pts, r, sd, fl, cold); p = np.array(pts); q = mesh(f, p.min(0) - r[0] * 1.5 - 3, p.max(0) + r[0] * 1.5 + 3, .72 if r[0] > 12 else .6, crust(sd, cold), skin(k, sd, pts[-1][2], f.mouth)); L.append(q)
		if H: L.append(glow(sphere(f.mouth - f.dir * f.rt * .75, (f.rt * 1.0, f.rt * 1.0, f.rt * .5), n=18), H))
	# giant tube worms: white flexible pipes, a little crooked, ringed where they grew
	W = []
	for i, w in enumerate(WORMS):
		t = A(*w); r = np.random.RandomState(100 + i); o = A(t[0], t[1], 0); o /= np.linalg.norm(o); c = A(23.5, 19, 0) if i < 6 else A(-25, -17, 0) if i < 12 else A(32.5, 4, 0); b = c + (t * (1, 1, 0) - c) * .55; b = b * (1, 1, 0) + (0, 0, max(hit(G, (b[0], b[1], 0), (0, 0, 1), 40)[0][2] - 2.5, 1)); m = (b + t) / 2 + A(*r.uniform(-2.2, 2.2, 2), 0) + o * 1.0; rr = r.uniform(1.4, 1.85); sd = r.uniform(0, 9)
		q = swept([b, (b + m) / 2 + A(*r.uniform(-.8, .8, 2), 0), m, t - (0, 0, .5)], [rr * .8, rr * .92, rr, rr * 1.12], lambda P, u, sd=sd: lerp(lerp(k['tube2'], k['tube'], ss(.05, .7, u)), k['c1'], ss(.05, .25, fbm(P * .2 + sd, 2)) * ss(.5, .0, u) * .7) * (.90 + .10 * np.cos(P[:, 2] * 1.9 + sd))[:, None], 14, 46); L.append(q); W.append((plume(t, i, k), t))
	# life on the rocks: beds of mussels and white clams, limpets, and two pale vent crabs
	def bed(x, y, n, sd, c0, c1, r0):
		r = np.random.RandomState(sd); O = []
		for _ in range(n):
			X, Y = x + r.normal(0, 5), y + r.normal(0, 4)
			P, N = hit(G, (X, Y, 0), (0, 0, 1), 40)
			if P[2] < 1.5 or P[2] > 24: continue
			P = P + N * gd(P[None], N[None])[0]; a = r.uniform(0, 6.28); z = r.uniform(.75, 1.15) * r0; t = A(np.cos(a), np.sin(a), r.uniform(.2, .7)); t /= np.linalg.norm(t); g = np.cross(t, (0, 0, 1)); g /= np.linalg.norm(g); h = np.cross(g, t); u = sphere((0, 0, 0), 1, n=14); q = u.P; x_ = q[:, 0]; wd = .42 * (1 - .35 * x_); ht = .34 * (1 + .25 * x_)
			u.P = P + z * (x_[:, None] * t * 1.25 + (q[:, 1] * wd + .05 * np.sign(q[:, 1]))[:, None] * h + (q[:, 2] * ht + .25)[:, None] * g); u.C = np.clip(lerp(c0, c1, ss(.2, 1, np.abs(np.sin(x_ * 7)) * .5 + .5 * ss(-.6, .8, x_))), 0, 255); O.append(u)
		return O
	L += bed(6, 36, 16, 1, V(86, 70, 60) if not cold else V(70, 84, 120), V(190, 160, 120) if not cold else V(190, 206, 226), 3.0) + bed(-37, -2, 14, 2, V(206, 200, 186), V(250, 248, 238), 2.8) + bed(3, -36, 14, 3, V(86, 70, 60) if not cold else V(70, 84, 120), V(190, 160, 120) if not cold else V(190, 206, 226), 3.0)
	for x, y, yaw, z in ((-32, 8, 3.0, .8), (30, -17, -.6, .8)) if not k.get('pool') else ((30, -17, -.6, .8), (-14, -31, 4.4, .85)):
		q = 1.0
		while float(G(np.array([[x * q, y * q, 3.]]))[0]) > -4 and q > .6: q -= .04	# step in from the rim until there is rock underneath
		P, N = hit(G, (x * q, y * q, 3), (0, 0, 1), 40); L += place(crab(k), z, yaw, P + (0, 0, 2.4))
	if cold:	# clear hydrate ice growing in blades
		r = np.random.RandomState(4); n = 26 if k.get('ice') else 15
		for i in range(n):
			a = r.uniform(0, 6.283); q = r.uniform(27, 38); P, N = hit(G, (q * np.cos(a), q * np.sin(a), 0), (0, 0, 1), 40)
			if not 2 < P[2] < 24 or (k.get('pool') and np.hypot(*(P - pool)[:2]) < 16): continue
			d = A(np.cos(a) * .5, np.sin(a) * .5, 1) + r.uniform(-.35, .35, 3); d /= np.linalg.norm(d); L.append(crystal(P - d * 1.5, d, r.uniform(5, 11), r.uniform(1.1, 2.1), r.uniform(0, 1), k))
	if k.get('pool'): L.append(glow(sphere(pool + (0, 0, 8.6), (12.6, 10.8, .5), n=40), (.02, .16, .62)))
	return L, W


def crystal(p, d, l, r, a, k):
	"""A six-sided blade of ice with a slanted point"""
	u = np.cross(d, (1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(d, u); th = a + np.arange(6) * np.pi / 3; ring = np.cos(th)[:, None] * u + np.sin(th)[:, None] * w * .7; S = [p + ring * r * q + d * l * z for q, z in ((1, 0), (.92, .72), (.10, 1.0))]; F = []
	for i in range(6):	# each facet has its own corners, so its edges stay sharp
		j = (i + 1) % 6; F += [(S[0][i], S[0][j], S[1][j]), (S[0][i], S[1][j], S[1][i]), (S[1][i], S[1][j], S[2][j]), (S[1][i], S[2][j], S[2][i])]
	P = np.array(F).reshape(-1, 3); q = outward(Piece(P, np.arange(len(P)).reshape(-1, 3))); t = np.clip((P - p) @ d / l, 0, 1); q.C = lerp(k['c1'], V(250, 254, 255), t); return q


def crab(k):
	"""A blind white vent crab"""
	c0, c1 = V(236, 228, 212), V(255, 250, 240); f = lambda P: smin(ball((0, 0, 0), (4.0, 4.9, 1.9))(P), ball((2.2, 0, .1), (2.2, 3.4, 1.4))(P), 1); L = [mesh(f, (-6, -7, -4), (7, 7, 4), .35, lambda P, N: .18 * fbm(P * .8, 2), lambda P, N: lerp(c0, c1, ss(-.5, .8, N[:, 2])) * (1 - .10 * ss(.2, .5, noise(P * .8)))[:, None])]
	for sg in (1, -1):
		for i, x in enumerate((1.4, 0, -1.4, -2.6)):
			y = 9.6 - .5 * abs(i - 1); dx = (1.8, .3, -1.4, -3.2)[i]; L.append(swept([(x, sg * 4.0, 0), (x + dx * .5, sg * 6.6, 2.0), (x + dx * .9, sg * y, -.6), (x + dx * 1.1, sg * (y + 1.0), -2.4)], [.62, .55, .42, .12], c0, 7, 14))
		L.append(swept([(2.6, sg * 3.6, 0), (5.0, sg * 5.4, .8), (7.0, sg * 4.6, .3)], [.65, .75, .8], c0, 8, 12))
		for e, z in ((.75, .9), (-.65, .7)): L.append(swept([(6.8, sg * 4.6, .3), (8.8, sg * (4.4 + e), .4), (10.6, sg * (3.6 + e * .3), .2)], [.95 * z, .8 * z, .12], c1, 8, 10))
	return L


def lighter(m, targets):
	"""Gives a mesh that only has its full detail its lighter levels too. Each level leaves out the smallest loose bits it has no room for"""
	import atdm as _a
	from rig import reduce_
	from scipy.sparse import coo_matrix
	from scipy.sparse.csgraph import connected_components
	L = m.lods[0]; m.lods = []; I = L.idx.astype(np.int64); k = len(L.pos); lab = connected_components(coo_matrix((np.ones(2 * len(I)), (np.r_[I[:, 0], I[:, 1]], np.r_[I[:, 1], I[:, 2]])), (k, k)), directed=False)[1][I[:, 0]]
	size = np.bincount(lab, minlength=k); order = np.argsort(-size)
	def level(t):
		J = I[np.isin(lab, order[:max(t // 40, 8)])]; u, inv = np.unique(J, return_inverse=True); return reduce_(L.pos[u], L.nrm[u, :3] / 127, np.ones((len(u), 3)) * 255, L.col[u, 3], inv.reshape(-1, 3), [min(t, len(J))])[0]
	for p, n, c, g, i in map(level, targets):
		q = _a.Lod(); q.pos = p.astype(np.float32); q.nrm = np.zeros((len(p), 4), np.int8); q.nrm[:, :3] = np.round(n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None] * 127)
		q.col = np.zeros((len(p), 4), np.uint8); q.col[:, 3] = g[:, 0]; q.idx = i.astype(np.uint32); m.lods.append(q)
	return m


def light_cracks(path, H, lift):
	"""Lights up the rock's own faces wherever the cracks are painted, so they stay joined up at every level of detail"""
	import atdm as _a
	ms = _a.read(path); T = V(255, 96, 22) if H[1] < .5 else V(255, 150, 40); rock = [m for m in ms if m.pivot == 0 and m.solid][0]; g = _a.Mesh(); g.pivot = 0; g.solid = 0; g.palette = []; g.lods = []
	g.looks = [{'color': [float(x) for x in H] + [1.0] * (4 - len(H)), 'mat': 1, 'flags': 0, 'vert': 0, 'pad': 0}]
	def part(L, I, plain):
		u, inv = np.unique(I, return_inverse=True); q = _a.Lod(); q.pos, q.nrm, q.col = L.pos[u], L.nrm[u], L.col[u] if plain else np.zeros((len(u), 4), np.uint8); q.idx = inv.reshape(-1, 3).astype(np.uint32); return q
	for l, L in enumerate(rock.lods):
		c = 255 * (L.col[L.idx, :3].astype(float) / 255).mean(1) ** (1 / lift); on = (np.linalg.norm(c - T, axis=1) < 66) & (c[:, 1] < .69 * c[:, 0]); g.lods.append(part(L, L.idx[on], False)); rock.lods[l] = part(L, L.idx[~on], True)
	print('  lit', path[-20:], [len(l.idx) for l in g.lods]); _a.write(path, ms + [g])


def one(a):
	import atdm as _a
	n, look_, od = a; L, W = build(n)
	if look_ != '-':
		full = L + [q.moved(np.eye(3), t) for pc, t in W for q in pc]
		look(full, f'{look_}/{n}.png', views=((215, -25), (35, -20)), size=820)
	# the smoke, bubbles and hinges stay the game's own
	from rig import write
	keep = [m for m in _a.read(ROOT + f'/Saved/RealisticPreview/original_models/{n}.atdm') if m.pivot >= 16 or (m.pivot == 0 and not m.solid and all(q['mat'] == 2 for q in m.looks))]
	for m in keep:
		if len(m.lods) == 1: t = len(m.lods[0].idx); lighter(m, (t, t // 4, t // 8))
	G = {}
	for i, pc in [(0, L)] + [(i + 1, pc) for i, (pc, t) in enumerate(W)]:
		for q in pc: q.N = q.normals(); G.setdefault((i, getattr(q, 'look', None)), []).append(q)
	json.dump([['Root', -1, [0, 0, 0]]] + [['Tentacle', 0, list(w)] for w in WORMS], open(f'{od}/{n}.json', 'w'))
	big = 1.25 if FORMS[n].get('twins') else 1; T = write(n, G, keep, od, .74, [int(big * x) for x in (110000, 46000, 18000)])
	if FORMS[n].get('crack'): light_cracks(f'{od}/{n}.atdm', FORMS[n]['hot'], .74)
	return n, T


if __name__ == '__main__':
	from multiprocessing import Pool
	with Pool(7) as p:
		for r in p.imap_unordered(one, [(n, sys.argv[1], sys.argv[2]) for n in (sys.argv[3:] or FORMS)], 1): print(*r)
