"""The Coral Wall: a rugged reef rock with a real brain coral on top, and a ridge towards each neighbour carrying staghorn coral, a sea fan or an anemone.
python -B coralwall.py <out folder> [look.png]   writes the pieces the game joins (ATDTower::ShowWallMesh): WallCore0-3, WallArm0-4 along +x and WallCorner0-1"""
from kit import *
from scipy.ndimage import gaussian_filter, map_coordinates
V = paint_of(.74)
ROCK, ROCK2, ROCK3 = V(192, 180, 178), V(150, 145, 146), V(222, 208, 194); TURF, TURF2 = V(112, 176, 88), V(74, 132, 74); CRUST = V(216, 142, 172)
PINK, PALE, DEEP = V(255, 134, 128), V(255, 192, 176), V(222, 80, 90)


def rockdisp(s):
	def g(P, N):
		a, b, w = cells(P + 2.5 * np.stack([noise(P * .13 + s), noise(P * .13 + s + 7), noise(P * .13 + s + 13)], 1), 17, s); c, _, v = cells(P, 4.2, s + 3)
		return 3.4 * fbm(P * .055 + s, 3) + 1.5 * fbm(P * .21 + s, 3) - 2.0 * ss(2.4, 0, b - a) + 1.6 * (w - .5) - 1.0 * ss(1.5, .5, c) * (v > .62) + .9 * fbm(P * .42 + s, 2) + .25 * noise(P * 1.1)
	return g


def rockcol(s):
	d = rockdisp(s)
	def g(P, N):
		h = d(P, N); w = fbm(P * .05 + s + 4, 3); c = lerp(ROCK, ROCK2, ss(-.1, .3, w)); c = lerp(c, ROCK3, ss(1.2, 3.2, h) * .7); c = lerp(c, ROCK2 * .66, ss(-.4, -2.6, h) * .85)
		cr = ss(.20, .32, fbm(P * .075 + s + 21, 3)) * ss(-.2, .4, N[:, 2]) * ss(.35, .6, noise(P * .5) + .8); c = lerp(c, CRUST, cr * .65)
		up = ss(.30, .75, N[:, 2]); t = ss(.02, .16, fbm(P * .06 + s + 40, 3) + .10 * noise(P * .7)) * up; c = lerp(c, lerp(TURF2, TURF, ss(-.3, .5, noise(P * 1.3) + .4 * h)), t * .95)
		return c * (1 + .10 * noise(P * .8))[:, None] * lerp((.62, .60, .66), (1, 1, 1), ss(0, 16, P[:, 2]))
	return g


def union(bs, k=5):
	F = [ball(c, r) for c, r in bs]
	def f(P):
		d = F[0](P)
		for g in F[1:]: d = smin(d, g(P), k)
		return np.maximum(d, -P[:, 2] - 1)
	return f


def labyrinth(s, wave, n=420):
	"""Meandering stripes that branch and never cross, as brain coral grows them: -1 in a valley, 1 on a ridge. Over a square of 2 x 2"""
	u = np.random.RandomState(s).randn(n, n); q = wave * n / 2 / 9.2
	for _ in range(60): u = np.tanh(3.2 * (gaussian_filter(u, q) - gaussian_filter(u, q * 1.65)) / .32)
	return gaussian_filter(u, q * .62) * 1.25


def brain(c, r, s, lobes=(), wave=6.4):
	"""A dome of brain coral with a few swellings: ridges with a fine groove along their crest and deep winding valleys"""
	c, r = A(*c), A(*r); B0 = ball(c, r); Q = [ball(q[:3], (q[3], q[3] * .95, q[3] * .85)) for q in lobes]; T = labyrinth(s, wave / (r[0] * 1.45)); n = len(T)
	def B(P):
		d = B0(P)
		for q in Q: d = smin(d, q(P), 7)
		return d
	f = lambda P: np.maximum(B(P) - 1.8 * fbm((P - c) * .05 + s, 2), -(P[:, 2] - (c[2] - r[2] * .55)) + 1.2 * fbm(P * .12, 2))
	def m(P):
		q = (P - c) / r; l = np.linalg.norm(q, axis=1) + 1e-9; q = q / l[:, None]; k = np.sqrt(np.maximum(2 * (1 - q[:, 2]), 0)) / (np.hypot(q[:, 0], q[:, 1]) + 1e-9) / 2 ** .5 * .72; return map_coordinates(T, [(q[:, 0] * k + 1) * (n - 1) / 2, (q[:, 1] * k + 1) * (n - 1) / 2], order=1, mode='reflect')
	def disp(P, N): h = m(P); return .95 * ss(-1.15, .75, h) - .16 * ss(.80, 1.0, h)
	def col(P, N): h = m(P); k = lerp(DEEP, PINK, ss(-.95, -.15, h)); k = lerp(k, PALE, ss(.25, .8, h) * .75); return k * (1 + .07 * fbm(P * .1 + s, 2) + .04 * noise(P * 1.4))[:, None] * lerp((.60, .55, .62), (1, 1, 1), ss(c[2] - r[2] * .4, c[2] + r[2] * .1, P[:, 2]))
	return mesh(f, c - r - 14, c + r + 12, .46, disp, col)


def sponges(at, out, s, n=4):
	"""A clump of tube sponges: open pipes of different heights with thin rims"""
	R = np.random.RandomState(s); o = A(*out); side = A(-o[1], o[0], 0); L = []
	for i in range(n):
		b = A(*at) + side * (i - (n - 1) / 2) * 5.2 + o * R.uniform(-1.5, 2.5); H = R.uniform(13, 25); t = b + (A(0, 0, 1) + o * R.uniform(.15, .4) + side * (i - (n - 1) / 2) * .13) * H; r = R.uniform(2.9, 3.9); md = (b + t) / 2 + o * 1.2
		d = t - md; d /= np.linalg.norm(d); O = tube([b - (0, 0, 4), md, t], [r * .75, r * .95, r * 1.05], n=60); I = tube([t - d * 9, t - d * 3, t + d * 6], [r * .5, r * .70, r * .78], n=40)
		f = lambda P, O=O, I=I, t=t, d=d: smax(np.maximum(O(P), (P - t) @ d), -I(P), .5)
		cl = lambda P, N, t=t, d=d, I=I, b=b: lerp(lerp(V(248, 160, 70), V(255, 216, 122), ss(b[2], t[2], P[:, 2])), V(104, 42, 20), ss(.9, .1, np.abs(I(P))) * ss(-.6, -2.5, (P - t) @ d)) * (1 + .13 * noise(P * .9))[:, None]
		L.append(mesh(f, np.minimum(b, t) - 9, np.maximum(b, t) + 7, .5, lambda P, N: .35 * fbm(P * .5, 2), cl))
	return L


def staghorn(at, s, H=27, n=5):
	"""Forking antlers of staghorn coral, set with small cups, pale at the growing tips"""
	R = np.random.RandomState(s); L = []; ends = []
	def grow(p, d, l, r, depth):
		m = p + d * l * .5 + A(*R.randn(3)) * l * .05; d2 = d + A(0, 0, .22); d2 /= np.linalg.norm(d2); q = m + d2 * l * .5; tip = depth == 0; c0, c1 = V(250, 160, 74), V(255, 234, 190)
		L.append(swept([p - d * r, m, q], [r, r * .88, r * (.42 if tip else .8)], lambda P, t: lerp(c0, c1, ss(.35, 1, t) if tip else 0 * t) * (1 + .12 * noise(P * 1.1))[:, None], 9, 9))
		for k in range(int(l * 1.1)):	# the cups
			t = R.uniform(.05, .97); a = (p + (m - p) * 2 * t) if t < .5 else m + (q - m) * (2 * t - 1); v = R.randn(3); v -= d * (v @ d); v /= np.linalg.norm(v); L.append(swept([a + v * r * .6, a + v * r * .95 + d * .5, a + v * (r + .75) + d * 1.3], [.62, .5, .3], lerp(c0, c1, .35 + (.5 * t if tip else 0)), 5, 4))
		if not tip:
			w = R.randn(3); w -= d2 * (w @ d2); w /= np.linalg.norm(w)
			for sg in (1, -1): e = d2 + w * sg * R.uniform(.45, .75); e /= np.linalg.norm(e); grow(q, e, l * R.uniform(.7, .95), r * .8, depth - 1)
	for i in range(n):
		a = 2 * np.pi * (i + R.uniform(-.25, .25)) / n; d = A(.55 * np.cos(a), .55 * np.sin(a), 1); d /= np.linalg.norm(d); grow(A(*at) + A(2.4 * np.cos(a), 2.4 * np.sin(a), 0), d, H * R.uniform(.36, .46), 1.75, 2 if i % 2 == 0 else 1)
	return L


def seafan(at, along, s, R0=30):
	"""A sea fan: one flat, finely forking lace of twigs from a single stem, grown towards points spread over the fan"""
	R = np.random.RandomState(s); along = A(*along); a = np.arccos(R.uniform(-1, 1, 1500)) * .84 + .08 * np.pi; rr = R0 * np.sqrt(R.uniform(.03, 1, 1500)) * (1 - .10 * np.sin(3 * a + s)); T = np.stack([rr * np.cos(a) * .95, rr * np.sin(a) + 2], 1); X = [A(0, 0), A(0, 2), A(0, 4)]; par_ = [-1, 0, 1]
	for _ in range(60):
		if not len(T): break
		Q = np.array(X); D, j = cKDTree(Q).query(T); g = {}
		for k in np.where(D < 9)[0]: v = T[k] - Q[j[k]]; g.setdefault(j[k], []).append(v / (np.linalg.norm(v) + 1e-9))
		if not g: break
		new = [(i, Q[i] + 1.5 * (np.mean(v, 0) / (np.linalg.norm(np.mean(v, 0)) + 1e-9))) for i, v in g.items()]
		for i, p in new: X.append(p); par_.append(i)
		T = T[cKDTree(np.array(X)).query(T)[0] > 1.7]
	X = np.array(X); par_ = np.array(par_); W = np.ones(len(X)); kids = [[] for _ in X]
	for i in range(len(X) - 1, 0, -1): W[par_[i]] += W[i]; kids[par_[i]].append(i)
	rad = np.minimum(.30 + .055 * W ** .55, 1.7); up = A(0, 0, 1); nrm = np.cross(along, up); P3 = A(*at) + X[:, :1] * along + X[:, 1:] * up + (1.6 * np.sin(X[:, :1] * .13 + s) + .03 * X[:, 1:] ** 1.3) * nrm; L = []; st = [(0, None)]; c0, c1 = V(176, 70, 196), V(246, 150, 236)
	while st:	# one tube per run, following the thickest twig on
		i, p = st.pop(); run = [i] if p is None else [p, i]
		while kids[run[-1]]: k = sorted(kids[run[-1]], key=lambda q: -W[q]); st += [(q, run[-1]) for q in k[1:]]; run.append(k[0])
		if len(run) > 1: r = rad[run].copy(); r[0] = min(r[0], r[1]) if p is not None else r[0]; h = X[run][:, 1]; L.append(swept(P3[run], r, lambda P, t: lerp(c0, c1, ss(at[2] + 2, at[2] + R0, P[:, 2]) * .75 + .2 * noise(P * .6)), 6, max(3, len(run))))
	return L


def anemone(at, s, n=70):
	"""A sea anemone: a short column under a crown of soft tapering tentacles"""
	R = np.random.RandomState(s); at = A(*at); c0, c1 = V(146, 78, 172), V(250, 186, 244); f = smunion(ball(at + (0, 0, 3), (7.2, 7.2, 6)), ball(at + (0, 0, 7), (8, 8, 3.2)), 2)
	L = [mesh(f, at - 11, at + 13, .5, lambda P, N: .22 * np.cos(np.arctan2(P[:, 1] - at[1], P[:, 0] - at[0]) * 22), lambda P, N: lerp(c0, V(168, 88, 176), ss(at[2], at[2] + 9, P[:, 2])))]
	for i in range(n):
		q = (i + .5) / n; r = 7.4 * q ** .5; a = i * 2.39996; o = A(np.cos(a), np.sin(a), 0); l = R.uniform(9, 13) * (.8 + .3 * q); p = at + o * r + (0, 0, 9.4 - 1.6 * q ** 3); b = o * (.25 + 1.0 * q); sw = A(*R.uniform(-.25, .25, 2), 0)
		L.append(swept([p - (0, 0, 1), p + (b * .3 + sw * .2 + (0, 0, .5)) * l, p + (b * .75 + sw + (0, 0, .85 - .25 * q)) * l], [1.05, .85, .55], lambda P, t: lerp(lerp(c0, V(204, 104, 214), ss(0, .6, t)), c1, ss(.72, .95, t)), 7, 9))
	return L


def smunion(a, b, k): return lambda P: smin(a(P), b(P), k)


def barnacle(p, n, r, s):
	"""An acorn barnacle: six ribbed plates round a dark mouth"""
	n = A(*n) / np.linalg.norm(n); a = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0)); a /= np.linalg.norm(a); b = np.cross(n, a); th = np.linspace(0, 2 * np.pi, 30, endpoint=False); rb = 1 + .07 * np.cos(6 * th + s) + .05 * np.cos(18 * th); S = []
	for q, z in ((1.08, -.25), (1, 0), (.82, .42), (.60, .80), (.52, .86), (.42, .76), (.30, .35)): S.append(p + r * (q * rb[:, None] * (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b) + z * n))
	return loft(S, lambda P, u, v: lerp(lerp(V(196, 184, 164), V(240, 234, 216), ss(.1, .5, u)), V(52, 42, 44), ss(.68, .84, u)) * (.9 + .1 * np.cos(v * 2 * np.pi * 18))[:, None])


def scatter(f, d, n, s, zone, keep):
	"""Barnacles in small colonies on the flanks of the rock"""
	R = np.random.RandomState(s); L = []; k = 0
	while len(L) < n and k < 400:
		k += 1; a = R.uniform(0, 2 * np.pi); c = A(*zone); o = c + (0, 0, R.uniform(-8, 8)); v = A(np.cos(a), np.sin(a), R.uniform(-.1, .7))
		try: p, m = hit(f, o, v, 60)
		except Exception: continue
		if not keep(p) or m[2] < -.1: continue
		for _ in range(R.randint(2, 5)):
			q = p + np.cross(m, R.randn(3)) * 3; g = grad(f, q[None])[0]; g /= np.linalg.norm(g); q = q - g * f(q[None])[0]; q = q + g * (d(q[None], g[None])[0] - .2); L.append(barnacle(q, g, R.uniform(1.4, 2.7), R.uniform(0, 6)))
	return L


def topz(f, d, x, y): p, n = hit(f, (x, y, 12), (0, 0, 1), 60); return p + n * d(p[None], n[None])[0] - (0, 0, 1.2)


CORES = [dict(s=3, yaw=.4, lobes=((15, 9, 47, 13), (-13, -12, 46, 12)), sp=2.3), dict(s=11, yaw=2.0, lobes=((-14, 12, 47, 13),), sp=.7), dict(s=19, yaw=4.1, lobes=((4, 18, 45, 11), (13, -13, 47, 13)), sp=3.6), dict(s=27, yaw=5.3, lobes=((-17, 2, 46, 12),), sp=5.2)]


def core(i):
	k = CORES[i % 4]; s = k['s']; R = np.random.RandomState(s); j = lambda q: R.uniform(-q, q)
	f = union([((j(1), j(1), 13), (31, 29.5, 17)), ((2 + j(2), -2 + j(2), 31), (27, 26, 14)), ((15, 13, 29), (12, 11, 9)), ((-9, -17, 27), (13, 11, 10)), ((17, -11, 24), (12, 11, 9)), ((-14 + j(3), 13 + j(3), 20), (15, 14, 14)), ((18 + j(3), 14 + j(3), 10), (13, 12, 11)), ((12 + j(3), -19 + j(3), 14), (14, 12, 13)), ((-17 + j(3), -15 + j(3), 9), (13, 12, 11))])
	d = rockdisp(s); L = [mesh(f, (-40, -40, -3), (40, 40, 56), 1.0, d, rockcol(s)), brain((0, 0, 45), (25.5, 24, 20), s, k['lobes'])]
	a = k['sp']; o = A(np.cos(a), np.sin(a), 0); p, n = hit(f, (0, 0, 30), o, 80); L += sponges(p - o * 2.0 + (0, 0, 1), o, s + 5, 4); return L + scatter(f, d, 14, s, (0, 0, 16), lambda p: p[2] > 5 and p[2] < 34)


def arm(kind, s, diag=False):
	"""The ridge from the middle of a tile along +x to just past its edge (or its corner), where the neighbour's own ridge meets it"""
	R = np.random.RandomState(s); j = lambda q: R.uniform(-q, q); e = 20 if diag else 0; w = .82 if diag else 1
	bs = [((29, j(2), 14), (19, 22 * w, 17)), ((45, 2 + j(3), 14), (17, 21 * w, 16)), ((36, -3 + j(3), 33), (16, 15 * w, 13)), ((51, 3 + j(2), 31), (13, 14 * w, 12)), ((40, 15 * w, 11), (11, 9, 11)), ((33, -17 * w, 9), (11, 9, 10))]
	if diag: bs += [((60, j(2), 14), (17, 17, 15)), ((66, j(2), 28), (12, 12, 11))]
	f = union(bs); d = rockdisp(s); L = [mesh(f, (6, -32, -3), (84 if diag else 68, 32, 52), 1.0, d, rockcol(s))]; x, y = (38 + j(2) + e * .5, j(3)); p = topz(f, d, x, y)
	if kind == 'stag': L += staghorn(p, s, 20 if diag else 27)
	elif kind == 'fan': L += seafan(p, (np.cos(.5 + j(.5)), np.sin(.5 + j(.5)), 0), s)
	elif kind == 'anem': L += anemone(p, s); L += anemone(topz(f, d, x + 13, y + 5) - (0, 0, .5), s + 1, 46)
	return L + scatter(f, d, 9, s, (42, 0, 16), lambda p: p[0] > 24 and p[2] > 5 and p[2] < 34)


PIECES = {'WallCore0': (core, 0), 'WallCore1': (core, 1), 'WallCore2': (core, 2), 'WallCore3': (core, 3), 'WallArm0': (arm, 'fan', 5), 'WallArm1': (arm, 'stag', 8), 'WallArm2': (arm, 'anem', 13), 'WallArm3': (arm, 'fan', 34), 'WallArm4': (arm, 'stag', 21), 'WallCorner0': (arm, 'stag', 41, True), 'WallCorner1': (arm, 'anem', 58, True)}
SIZE = {'WallCore': (90000, 44000, 18000), 'WallArm': (34000, 21000, 8500), 'WallCorner': (30000, 15000, 6500)}


def bake(a):
	"""One piece with its three levels of detail"""
	import atdm
	from rig import reduce_, srgb2lin
	n, od = a; f, *q = PIECES[n]; L = f(*q); b = np.cumsum([0] + [len(p.P) for p in L]); P = np.vstack([p.P for p in L]); N = np.vstack([p.normals() for p in L]); C = 255 * (np.clip(np.vstack([p.C for p in L]), 0, 255) / 255) ** .74; I = np.vstack([p.I + o for p, o in zip(L, b)])
	m = atdm.Mesh(); m.pivot = 0; m.solid = 1; m.lods = []; m.looks = [{'color': [1.0] * 4, 'mat': 0, 'flags': 8, 'vert': 1, 'pad': 0}]; m.palette = [list(map(float, srgb2lin(c))) for c in (ROCK, ROCK2, TURF, PINK, DEEP)]
	for p, n_, c, _, i in reduce_(P, N, C, np.zeros(len(P)), I, SIZE[n.rstrip('0123456789')]):
		l = atdm.Lod(); l.pos = p.astype(np.float32); n_ = n_ / np.maximum(np.linalg.norm(n_, axis=1), 1e-9)[:, None]; l.nrm = np.zeros((len(p), 4), np.int8); l.nrm[:, :3] = np.round(n_ * 127); l.col = np.zeros((len(p), 4), np.uint8); l.col[:, :3] = np.round(np.clip(c * 255, 0, 255)); l.idx = i[:, ::-1].astype(np.uint32); m.lods.append(l)
	atdm.write(f'{od}/{n}.atdm', [m]); return n, len(I), [len(l.idx) for l in m.lods], L


if __name__ == '__main__':
	from multiprocessing import Pool
	with Pool(6) as p: r = {x[0]: x for x in p.imap_unordered(bake, [(n, sys.argv[1]) for n in PIECES], 1)}
	for n in PIECES: print(*r[n][:3])
	if len(sys.argv) > 2:	# a run of three walls along y
		at = lambda n, x, y, a: place(r[n][3], 1, a, (x, y, 0)); h = np.pi / 2
		look(at('WallCore0', 0, -100, 0) + at('WallArm0', 0, -100, h) + at('WallArm1', 0, 0, -h) + at('WallCore1', 0, 0, h) + at('WallArm2', 0, 0, h) + at('WallArm3', 0, 100, -h) + at('WallCore2', 0, 100, 0), sys.argv[2], views=((225, -35), (200, -30)), size=1100)
