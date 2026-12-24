"""The boon icons, in the order of ETDBoon, the HUD icons (ETDMiscIcon) and the decorations (ETDDecorIcon)"""
from iconkit import *
from scipy import ndimage as nd
from icons_items import sack, tie, cowrie, barnacle, conch, lace, slot2, collar
PINK, PINK2 = rgb(236, 104, 92), rgb(255, 206, 188)


def whirl(c1, c2, foam=(246, 252, 255), arms=5, R=44, sg=1):
	"""A whirlpool seen from above, turned to the viewer: fine threads of foam winding into a dark throat, its rim fading into the sea"""
	nr, na = 260, 1000; r, a = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); ph = a * sg + 16.5 / arms * r ** .7; sp = lambda f, g, k: noise(np.stack([np.cos(ph).ravel() * f, np.sin(ph).ravel() * f, r.ravel() * g + k], 1)); w = np.cos(arms * ph); big = w.ravel() * .55 + .9 * sp(3, 2, 1.); rr = r.ravel()
	fine = ss(.12, .0, np.abs(sp(9, 3, 7.))) * .8 + ss(.09, .0, np.abs(sp(17, 5, 3.))) * .55; z = 15 * ss(0, .62, r) - 15 + (1.1 * w + .7 * fine.reshape(r.shape)) * ss(.02, .3, r) * ss(1.0, .75, r); q = loft(np.stack([R * r * np.cos(a), R * r * np.sin(a), z], -1), lambda P, u, v: np.zeros((len(P), 3)), False)
	q.C = lerp(c2, c1, ss(-.8, .7, big)); q.C = lerp(q.C, foam, np.clip(fine * ss(-.35, .45, big), 0, 1) * ss(.08, .35, rr) * .9); q.C = lerp(np.asarray(c2, float) * .28, q.C, ss(.02, .32, rr))
	if q.normals()[:, 2].mean() < 0: q.I = q.I[:, ::-1].copy()
	q.a = ss(1.0, .78, rr + .10 * (1 - fine) + .06 * sp(5, 1, 9.)); q.soft = True; T = np.random.RandomState(arms); d = [(R * f * np.cos(g), R * f * np.sin(g), 1.5 + T.uniform(0, 3), T.uniform(.2, .75)) for f, g in zip(T.uniform(.72, 1.04, 90), T.uniform(0, 6.28, 90))]; return tr([mat(q, 'wet'), beads(d, foam, 'dull', 10)], rx=-74)
def arcs(R, n, col, r=1.1, span=34, off=0, z=0): return lum([ring(R, r * .5, col, (0, 0, z), 360 / n * i + off, 360 / n * i + off + span) for i in range(n)])
def sword(col=SILVER, g=GOLD, L=52, w=4.4):
	b = [mat(slab([(-w, 0), (-w * .82, L * .8), (0, L), (w * .82, L * .8), (w, 0)], 1.2, col, .5, puff=.8, h=.45), 'metal'), mat(slab([(-11, -3), (-12, 0), (-10, 2.4), (10, 2.4), (12, 0), (11, -3), (0, -4)], 4, g, 1.4, h=.5), 'metal'), mat(ballp((0, 0, -20), 3.6, g, 28), 'metal')]; return b + [mat(rod((0, 0, -3), (0, 0, -18), 2.1, (70, 44, 34)), 'matte')] + [mat(rope([(2.2 * np.cos(a), 2.2 * np.sin(a), -4 - a * .55) for a in np.linspace(0, 24, 90)], .7, g), 'metal')]


def b0():
	t = np.linspace(0, 1, 26); e = [(-(7.4 - 5.6 * q) - (1.3 if k % 2 else 0), 60 * q) for k, q in enumerate(t)]; o = e + [(0, 69)] + [(-x, z) for x, z in e[::-1]]
	L = [mat(slab(o, 2.6, lambda P, N: lerp(lerp((224, 84, 80), PINK2, ss(20, 66, P[:, 2]) * .7), (255, 226, 214), ss(.12, .02, np.abs(noise(P * .16))) * .7), .8, puff=.75, h=.55, disp=lambda P, N: .5 * fbm(P * .25, 2)), 'wet')]; R = np.random.RandomState(1); L += [ballp((R.uniform(-4, 4), 3.6 + R.uniform(0, .6), z), R.uniform(.7, 1.3), PINK2, 12) for z in np.linspace(3, 54, 20)]
	L += [mat(swept([(-17, 0, 3), (-9, 0, -2), (0, 0, -3), (9, 0, -2), (17, 0, 3)], [2, 3.4, 4, 3.4, 2], (206, 62, 66), 20, 50), 'wet'), mat(rod((0, 0, -4), (0, 0, -25), 3, WOOD), 'matte'), rope([(3.2 * np.cos(a), 3.2 * np.sin(a), -6 - a * .72) for a in np.linspace(0, 24, 100)], 1.2), pearl((0, 0, -28), 4.6)]; return Icon(tr(L, tilt=-40) + [star4((44, 6, 53), 14)], [((44, 0, 53), 14, (255, 240, 220), .6)])
def tidepool(c1, c2, foam=(246, 252, 255), r1=(74, 80, 100), r2=(158, 160, 172), moss=(96, 150, 92), arms=4, sg=1):	# a fast whirlpool in a tide pool: the ring of reef rock holds the water, and froth gathers where it runs along the stone
	c1, c2, foam = A(*c1), A(*c2), A(*foam); R = 47; nr, na = 300, 1100; r, a = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); ph = sg * a + 4.6 * np.log(r + .10); sp = lambda f, g, k: noise(np.stack([np.cos(ph).ravel() * f, np.sin(ph).ravel() * f, r.ravel() * g + k], 1)).reshape(r.shape)
	thread = np.clip(ss(.12, .0, np.abs(sp(11, 3, 7.))) * .8 + ss(.09, .0, np.abs(sp(22, 5, 3.))) * .55, 0, 1); arm = np.cos(arms * ph); z = -30 * np.exp(-(r / .23) ** 1.15) + (1.1 * arm + .5 * thread) * ss(.06, .3, r) * ss(1.02, .8, r) + 1.3 * sp(3, 3, 2.) * ss(.3, .7, r); X = np.stack([R * r * np.cos(a), R * r * np.sin(a), z], -1)
	q = loft(X, lambda P, u, v: np.zeros((len(P), 3)), False); m = np.clip(thread * ss(-.5, .6, arm + sp(3, 2, 5.)), 0, 1) * ss(.05, .3, r); C = lerp(c2, c1, ss(-.9, .9, arm + .9 * sp(3, 2, 1.)).ravel()); C = lerp(C, foam, m.ravel() * .92); q.C = lerp(c2 * .30, C, ss(.03, .30, r).ravel())
	if q.normals()[:, 2].mean() < 0: q.I = q.I[:, ::-1].copy()
	T = np.random.RandomState(5)
	def rim(P): h = np.arctan2(P[:, 1], P[:, 0]); e = np.stack([np.cos(h), np.sin(h)], 1); u = noise(np.c_[e * 2.6, 0 * h + 2]); return (np.hypot((np.hypot(P[:, 0], P[:, 1]) - 50.5 - 1.5 * u) / (6.6 + 2.6 * u), (P[:, 2] + 3.5) / (7.4 + 4.5 * noise(np.c_[e * 3.4, 0 * h + 8]))) - 1) * 6
	def dr(P, N): p = P + 2.4 * noise(P * .12)[:, None]; a, c, w = cells(p, 11, 4); a2, c2_, w2 = cells(p, 4.6, 9); return 2.4 * (w - .5) - 1.5 * ss(1.6, 0, c - a) + .8 * (w2 - .5) - .45 * ss(.7, 0, c2_ - a2) + .5 * fbm(P * .5, 3)
	L = [mat(solid(rim, (-68, -68, -20), (68, 68, 14), lambda P, N: lerp(lerp(r1, r2, ss(-2.4, 2.2, dr(P, N) + .9 * N[:, 2])), moss, ss(.05, .35, fbm(P * .10 + 3, 3)) * ss(.2, .8, N[:, 2]) * .7), .6, dr), 'matte')]
	k = 1 - np.abs(T.randn(900)) * .055; h = T.uniform(0, 6.28, 900); fr = [(R * u * np.cos(v), R * u * np.sin(v), 1.6 + T.uniform(-.6, 1.4), T.uniform(.18, .62)) for u, v in zip(k, h) if noise(A(3 * np.cos(v), 3 * np.sin(v), 1.)[None])[0] > -.25 or u > .97]
	return Icon(L + [mat(q, 'wet'), beads(fr, foam, 'dull', 10)], pitch=-50)


def b1(): return tidepool((64, 178, 240), (10, 78, 160))
def b2():
	leather = lambda P, u, v: lerp((92, 54, 36), (134, 82, 52), ss(-.4, .5, noise(P * .4))); L = [mat(lathe(p, BRASS, 60), 'metal') for p in ([(0, -50), (5, -50), (6, -48), (6, -46), (4.6, -45), (4.6, -26), (0, -26)], [(0, -27), (6.6, -27), (7.2, -25), (6.2, -23), (6.2, -4), (0, -4)], [(0, -5), (9.4, -5), (10, -3), (9.4, -1), (0, -1)], [(0, 27), (9.4, 27), (10, 28), (10.4, 38), (12, 40), (12, 44), (10, 45), (9, 43), (0, 43)])] + [mat(lathe([(0, -1), (8.6, -1), (9.2, 27), (0, 27)], leather, 60), 'dull'), mat(ballp((0, 0, 42.6), (9.4, 9.4, 4), (150, 222, 255), 50), 'gem')]
	return Icon(tr(L, tilt=-48, rx=-16) + [star4((38, 14, 41), 13)], [((34, 0, 34), 22, (160, 226, 255), .5)])
def tome(w, d, h, col, at, rz=0):
	"""A closed old book lying flat, its rounded spine with gold bands to the viewer"""
	box = lambda c, e, r: (lambda P: np.linalg.norm(np.maximum(np.abs(P - A(*c)) - A(*e) + r, 0), axis=1) - r); leather = lambda P, N: np.asarray(col, float) * (1 + .22 * fbm(P * .35, 3) + .10 * noise(P * 1.6))[:, None]
	sp = lambda P: np.maximum(np.maximum(np.hypot((P[:, 1] - d + 3) / 1.15, P[:, 2] * 5.2 / (h + 1.4) * 1.0) - 5.2, np.abs(P[:, 0]) - w), d - 3 - P[:, 1]); L = [mat(solid(lambda P: np.minimum(np.minimum(box((0, 0, h), (w, d, .9), .5)(P), box((0, 0, -h), (w, d, .9), .5)(P)), sp(P)), (-w - 2, -d - 2, -h - 3), (w + 2, d + 7, h + 3), leather, .5), 'wet')]
	L.append(mat(solid(box((0, -.6, 0), (w - 1.6, d - 1.4, h - .6), .4), (-w, -d, -h), (w, d, h), lambda P, N: lerp((246, 234, 204), (186, 164, 124), ss(.2, .9, np.sin(P[:, 2] * 5.5 + .6 * noise(P * .3)))), .4), 'dull')); a = np.linspace(-1.12, 1.12, 40)
	for x in (-.78, -.40, .40, .78): L.append(mat(swept([(x * w, d - 3 + 6.2 * np.cos(t), (h + 1.4) * 1.03 * np.sin(t)) for t in a], [.55, .55], GOLD, 10, 60), 'metal'))
	L += [mat(swept([(-w * .30, d - 3 + 6.05, z), (w * .30, d - 3 + 6.05, z)], [.28, .28], GOLD, 8, 20), 'metal') for z in (h * .45, -h * .45)] + [star for star in tr([mat(slab([(np.cos(t) * r, np.sin(t) * r) for t, r in [(np.pi / 2 + k * np.pi / 5, 2.0 if k % 2 == 0 else .9) for k in range(10)]], .5, GOLD, .15, h=.25), 'metal')], at=(0, d - 3 + 6.0, 0))]
	return tr(L, rz=rz, at=at)


def b3():	# more experience: a scholar's cap on a pile of books, carried in on the tide
	R = np.random.RandomState(6); v, vd = A(112, 70, 190), A(62, 34, 122); cloth = lambda P, N: lerp(vd, v, .55 + .30 * N[:, 2] + .25 * fbm(P * .2, 2)) * (1 + .05 * np.sin(P[:, 0] * 5) * np.sin(P[:, 1] * 5))[:, None]; cl = lambda P, u, w: lerp(vd, v, .5 + .3 * noise(P * .15))
	cap = [mat(lathe([(17.5, 0), (18, .4), (18, 3), (17, 9), (15.5, 12), (0, 12.4)], cl, 100), 'matte'), mat(tr([ring(18.0, .5, GOLD, (0, 0, 0), n=120)], rx=90, at=(0, 0, 1.6))[0], 'metal')]; q = 21.5; sq = [(-q, -q), (q, -q), (q, q), (-q, q)]
	brd = tr(tr([mat(slab(sq, 1.1, cloth, .5, h=.5), 'matte')], rx=90) + [mat(swept([(x0, y0, 0), (x1, y1, 0)], [.5, .5], GOLD, 10, 20), 'metal') for (x0, y0), (x1, y1) in zip(sq, sq[1:] + sq[:1])], rz=38, at=(0, 0, 13.4)); c, s = np.cos(np.radians(38)), np.sin(np.radians(38)); e = A(q * c * 1.0 - q * s * .15, q * s + q * .15 * c, 14.6)
	cord = [mat(swept([(0, 0, 15.2), e * (.5, .5, 1) + (0, 0, .6), e + (0, 0, .1), e + (1.2, .8, -1.6), e + (1.5, 1.0, -9)], [.5, .5], GOLD, 10, 90), 'dull'), mat(ballp((0, 0, 15), (1.9, 1.9, 1.1), GOLD, 24), 'metal'), mat(ballp(e + (1.5, 1.0, -9.6), 1.5, GOLD, 20), 'metal')]; K = e + A(1.5, 1.0, -10.4); cord += [mat(swept([K, K + (np.cos(t) * 1.0, np.sin(t) * 1.0, -2), K + (np.cos(t) * r * 1.5, np.sin(t) * r * 1.5, -11 - .5 * np.sin(t * 5))], [.32, .34, .16], lerp(A(226, 160, 40), A(255, 220, 110), A(R.rand()))[0], 6, 14), 'dull') for t, r in zip(np.linspace(0, 6.28, 26), np.tile((1., .6), 13))]
	L = tome(33, 20, 5.2, (176, 40, 46), (0, 0, -17), 5) + tome(28, 18, 4.4, (26, 120, 112), (1, 0, -4.4), -8) + tr(cap + brd + cord, 1.12, tilt=4, at=(0, 0, 1.6)); k = dict(deep=(8, 44, 110), line=(206, 240, 255), foam=(250, 254, 255), spray=(246, 252, 255))
	return Icon(sunk(flat(L), -25) + sea(-20.5, 8, 53, 52, A(40, 144, 214), 2, **k) + swell(R, -23, -20, 44, .30, 11, A(20, 100, 178), 1, base=-20.5, **k) + swell(R, 31, -20, 46, .62, 11, A(40, 144, 214), 4, base=-20.5, **k) + [star4((-27, 14, 24), 9), star4((31, 10, 38), 6)], [((0, 0, 14), 40, (255, 214, 100), .45)], pitch=-20)
def b4():
	E = lambda a, z, k=1.0: A(30 * k * np.cos(a) * np.sqrt(1 - z * z), 26 * k * np.sin(a) * np.sqrt(1 - z * z), 30 * k * z); R = np.random.RandomState(4); L = [ballp((0, 0, 0), (25, 21, 25), (110, 100, 116), 50)]
	for i in range(150): z = 1 - 2 * (i + .5) / 150; d = E(i * 2.39996, z * .97, .90); L += [pearl(d, 5.0, [(250, 244, 246), (250, 226, 232), (232, 238, 252)][i % 3])] if d[1] > -4 else []
	for s in (1, -1):
		for j in range(9): u = np.linspace(-.985, .93, 40); a = 2 * np.pi * j / 9 + s * 1.5 * u; c = np.array([E(x, y, 1.1) for x, y in zip(a, u)]); L.append(rope(c, .95, (190, 150, 92), .5))
	L += [mat(lathe([(9, 28), (7, 33), (9, 38), (11, 41), (8, 41), (0, 39)], (176, 136, 82), 40), 'dull')] + tie(32, 8) + [rope([(4, 4, 36), (14, 4, 44), (27, 4, 42), (34, 4, 48)], 1.2)] + [mat(ballp((37, 4, 49), (7, 5, 5), (238, 84, 50), 30), 'wet'), mat(ring(5.2, 1, (250, 244, 236), (0, 0, 0)), 'wet')][:1]
	return Icon(L)
def b5(): return Icon(sack((140, 88, 52)) + tie(17, 10.2) + [pearl((0, 0, 40), 12)] + coin((24, 27, -23), 9, rx=18, rz=20) + coin((36, 20, -27), 9, rx=28, rz=-10) + [rope([(8, 10, 18), (20, 12, 20), (27, 13, 12), (30, 13, 4)], 1.1)])
def b6():
	C = np.array([(240, 128, 116), (246, 158, 128), (232, 110, 120), (250, 178, 136)], float); o = [(-41, -34), (38, -34), (38, -3), (16, -3), (16, 12), (-41, 12)]
	def br(P): row = np.floor((P[:, 2] + 34) / 15.4); x = (P[:, 0] + 41 + 11 * (row % 2)) / 22; i = np.floor(x); d = np.minimum(np.minimum(x - i, i + 1 - x) * 22, np.minimum((P[:, 2] + 34) - row * 15.4, (row + 1) * 15.4 - (P[:, 2] + 34))); return ss(.9, 2.6, d), ((i * 3 + row * 2) % 4).astype(int)
	pr = lambda P: ss(1.5, .6, cells(P, 3.6, 1)[0]); L = [mat(slab(o, 20, lambda P, N: lerp((236, 226, 206), C[br(P)[1]] * (1 - .42 * pr(P))[:, None], br(P)[0]), 1.6, disp=lambda P, N: 1.7 * br(P)[0] - 1.7 - .6 * pr(P) * br(P)[0] + .3 * fbm(P * .15, 2), h=.6), 'dull')] + coral((-28, 0, 10), 4, 34, PINK, PINK2, 2.8, 2, 1)
	T = [mat(slab([(-9, 2), (-7, 10), (0, 27), (7, 10), (9, 2), (0, -1)], 1.4, SILVER, .5, puff=.15, h=.45), 'metal'), mat(swept([(0, 0, 1), (0, 4, -4), (0, 4, -10)], [1.5, 1.5, 1.5], SILVER, 14, 20), 'metal'), mat(lathe([(0, -28), (3.2, -27), (3.8, -22), (2.8, -14), (3, -10), (0, -9)], WOOD, 30, True, (0, 4, 0)), 'wet')]; return Icon(L + tr(T, 1.05, tilt=-62, at=(24, 8, 14)))
def b7():	# a crab's pincer nips a piece out of a coin
	c1, c2 = (232, 66, 44), (255, 206, 170); F = [tube([(16, 0, 4), (2, 0, 13), (-16, 0, 14), (-30, 0, 3)], [10, 8.6, 6, 1.0], n=90), tube([(16, 0, -5), (0, 0, -11), (-16, 0, -10.5), (-28, 0, -3)], [8, 6, 4, .8], n=90), ball((22, 0, 0), (17, 10.5, 14)), tube([(38, 0, -1), (45, 0, -2)], [5, 5], n=30), ball((55, 0, -3), (11, 7.5, 8.5))]; tub = lambda P: np.clip(1 - (cells(P, 4.2, 3)[0] / 1.7) ** 2, 0, 1)
	def f(P): return smin(smin(smin(F[0](P), F[2](P), 4), smin(F[1](P), F[2](P), 4), .6), smin(F[3](P), F[4](P), 2.5), 2)
	g = lambda P, N: lerp(lerp(lerp(lerp(c1, (150, 30, 30), ss(.0, .5, fbm(P * .14, 3))), c2, ss(-3, -13, P[:, 2]) * .7), c2, tub(P) * .6), (52, 24, 30), ss(-15, -22, P[:, 0])); L = [mat(solid(f, (-34, -14, -22), (70, 14, 28), g, .5, lambda P, N: .3 * fbm(P * .3, 3) + .7 * tub(P) * ss(-14, -4, P[:, 0])), 'wet')] + [mat(ballp((x, 1.5, z), r, (255, 240, 214), 16), 'wet') for x, z, r in ((1, 5.0, 1.8), (-5, 6.4, 1.5), (-10.5, 7.8, 1.3), (-16, 7.4, 1.1), (-21, 5.6, .9), (0, -5.2, 1.6), (-6, -6.2, 1.3), (-12, -6.6, 1.1), (-18, -6, .9))]
	R = 30; n = 220; a = np.linspace(0, 2 * np.pi, n, endpoint=False); b = np.radians(38); o = []
	for x in a: d = min(abs((x - b + np.pi) % (2 * np.pi) - np.pi), 9); q = 1 if d > .36 else .70 + .035 * np.cos(d * 40); o.append((np.cos(x) * R * q, np.sin(x) * R * q))
	i = [(x * .88, z * .88) for x, z in o]; C = [mat(slab(o, 4, GOLD, .8, h=.45, disp=lambda P, N: -.9 * ss(0, -.9, sdpoly(P[:, [0, 2]], i)) * (N[:, 1] > .5)), 'metal')] + [q for q in coin((0, 1.0, 0), 26)[1:]]; ch = mat(slab([(-4, -7), (1, -5), (5, -7), (8, 1), (4, 7), (-3, 8), (-7, 2)], 4, GOLD, .8, h=.4), 'metal'); return Icon(tr(C, at=(-16, 0, -14)) + tr(L, .74, tilt=40, at=(20, 8, 18)) + tr([ch], .8, tilt=20, at=(5.5, 9, 6)))
def b8():
	w = lambda P, N=None: lerp((112, 66, 36), (176, 116, 66), .5 + .5 * np.sin(P[:, 0] * .12 + 2.4 * noise(P * (.04, .3, .35)))) * (1 - .45 * ss(.8, .2, np.abs((P[:, 2] + 30) % 9.5 - 4.75) ))[:, None]; box = lambda c, h, r=1.2: (lambda P: np.linalg.norm(np.maximum(np.abs(P - A(*c)) - A(*h), 0), axis=1) - r); L = [mat(solid(lambda P: smax(box((0, 0, -16), (31, 17, 13))(P), -box((0, 0, -6), (28, 14, 13))(P), .6), (-34, -20, -31), (34, 20, 0), w, .75), 'matte')]
	def lid(P): q = P - A(0, -17, -2); y, z = q[:, 1], q[:, 2]; d = np.hypot(np.minimum(y, 0) * 1.0, 0); r = np.hypot(q[:, 1] + 0, q[:, 2] - 18); return r
	a = np.radians(np.linspace(-90, 90, 40)); prof = np.stack([-14 * np.cos(a), 18 * np.sin(a)], 1); x = np.linspace(-32, 32, 40); M = np.stack([np.tile(x, (40, 1)), np.repeat(prof[:, :1], 40, 1) - 17, np.repeat(prof[:, 1:], 40, 1) + 17], -1); L.append(mat(sheet(M, 3, lambda P, u, v, s: lerp((104, 60, 34), (172, 112, 64), .5 + .5 * noise(P * (.05, .4, .4))) * (1 - .5 * ss(.8, .2, np.abs((v * 60) % 10 - 5)))[:, None]), 'matte'))
	L += [mat(slab([(18 * np.cos(q) * .0 - 0 + 0, 0) for q in ()] or [(-14, -18), (0, -18), (0, 18), (-14, 18)], 1, WOOD2, .2, h=.8), 'matte')][:0]
	for s in (-27, 0, 27): L.append(mat(swept([(s, y - 17 - 1.6 * np.cos(b), z + 17 + 1.6 * np.sin(b)) for (y, z), b in zip(prof[::3], a[::3])], [2.4] * 2, BRASS, 10, 50, squash=.6), 'metal')); L.append(mat(rod((s, 18.6, -29), (s, 18.6, -3), 2.4, BRASS), 'metal'))
	for z in (-29, -3): L.append(mat(rod((-32, 18.4, z), (32, 18.4, z), 1.7, BRASS), 'metal'))
	L += [mat(slab([(-5, -12), (5, -12), (5, 1), (-5, 1)], 3, GOLD, 1, (0, 20.5, 0), h=.5), 'metal'), ballp((0, 22.4, -4), 1.6, (30, 22, 20), 14), rod((0, 22.3, -5), (0, 22.3, -9), .8, (30, 22, 20))]; R = np.random.RandomState(2)
	# what the towers find: shells, pearls and charms, more than the chest can hold
	put = lambda q, k, at, **t: tr(q, k, at=at, **t); fan = lambda c, c2: scallop(c, c2, ribs=13); it = put(conch(lace((226, 150, 96), (255, 238, 212), 10), (255, 130, 130)), .46, (-13, 2, 9), tilt=-24, rx=-8) + put(slot2().parts, .42, (14, 6, 17), tilt=14) + put(fan((240, 104, 140), (255, 206, 214)), .40, (1, 9, 5), tilt=-8, rx=-18) + [pearl((-2, -3, 16), 7), pearl((-22, 9, 4), 4.6), pearl((23, 9, 4), 5.2), pearl((9, 13, 3), 3.4), mat(ballp((-9, 14, 3), 3, (226, 40, 70), 24), 'gem')]
	for i in range(60): x, y = R.uniform(-25, 25), R.uniform(-10, 13); it += coin((x, y, -1.5 + 4 * (1 - (x / 27) ** 2) + R.uniform(-1, 1)), 4.4, rx=R.uniform(55, 90), rz=R.uniform(-60, 60), emblem=None)
	k = dict(deep=(8, 44, 110), line=(206, 240, 255), foam=(250, 254, 255), spray=(246, 252, 255)); W_ = np.random.RandomState(8); C = tr(L + it, tilt=-5, at=(0, -4, 3)); afloat = [pearl((-43, 14, -17), 6.4)] + put(fan((250, 170, 80), (255, 232, 190)), .34, (43, 14, -20), tilt=16)
	return Icon(sunk(flat(C) + flat(afloat), -21) + sea(-17, 4, 60, 56, A(40, 144, 214), 2, **k) + swell(W_, -36, -17, 46, .30, 11, A(20, 100, 178), 1, base=-17, **k) + swell(W_, 31, -16.5, 51, .62, 11, A(40, 144, 214), 4, base=-17, **k) + [star4((-6, 14, 34), 7), star4((24, 14, 30), 9)], [((0, 0, 14), 38, (255, 206, 80), .6)], pitch=-20)


def b9(): return Icon(tr(cowrie(lambda P, N: lerp(GOLD, (255, 236, 160), ss(.3, .5, noise(P * .22)) * .5), 'metal', (255, 240, 190)), tilt=14, at=(0, 0, 8)) + [sand((0, 0, -21), 50, 26, 8), star4((14, 22, 36), 13), star4((-30, 22, 16), 8)], [((0, 0, 8), 46, (255, 206, 80), .5)])
def b10(): return Icon([rock((0, 0, -30), (38, 18, 9), 7, (156, 160, 166), (100, 106, 118))] + coral((-22, -2, -26), 3, 66, PINK, PINK2, 4, 2, 2, -.10) + coral((22, -2, -26), 11, 66, (246, 146, 74), (255, 224, 180), 4, 2, 2, .10) + heart((0, 8, 3), 50, (236, 44, 76)) + [barnacle((-9, 15, -26), 3.4, (0, 1, .4)), barnacle((11, 15, -28), 3, (0, 1, .4))])
def b11(): return Icon(sea(-36, 6, 34, 30, A(40, 144, 214), 3, ox=-28) + [collar(-30, 1, -36, 10.4, 1)] + sunk(flat(tentacle([(-30, 0, -50), (-30, 1, -36), (-30, 2, -22), (-16, 2, -12), (-2, 2, -4), (8, 7, 4), (10, 7, 11), (3, 6, 12), (-1, -4, 8), (8, -6, 3)], [10.6, 10, 9, 7.6, 6, 4.4, 3.6, 3, 2.4, .8], (196, 74, 160), (252, 206, 232))), -37) + tr(sword(L=54), tilt=-34, at=(12, 0, 14)) + [star4((42, 6, 58), 9)], pitch=-20)
def b12():
	p1, p2, g = (120, 62, 190), (206, 150, 255), (130, 240, 70); L = [rock((0, 0, -40), (26, 20, 9), 4, (128, 122, 146), (76, 70, 96)), mat(lathe([(16, -40), (13, -34), (11, -18), (12, -4), (15, 6), (12, 10), (0, 11)], lambda P, u, v: lerp(p1, p2, .35 + .25 * np.cos(v * 6.28 * 14)), 80, True), 'wet')]
	for ring_, (n, H, z, r) in enumerate(((22, 36, 5, 1.7), (18, 29, 8, 1.6), (14, 21, 10, 1.5), (9, 13, 11, 1.4))):
		for i in range(n): a = 2 * np.pi * i / n + ring_ * .3; d = A(np.cos(a), .55 * np.sin(a), 0); up = (.75, 1.2, 1.8, 2.8)[ring_]; q = A(0, 0, z) + d * (13, 10, 7, 3)[ring_]; e = q + (d + A(0, 0, up)) * H * .5; f = q + (d * 1.1 + A(0, 0, up * .7)) * H * (.92 + .1 * np.sin(i * 2.3)); L += [mat(swept([q, e, f], [r, r * .85, r * .5], lambda P, t: lerp(p1, p2, t), 14, 30), 'wet'), mat(ballp(f, r * .85, g, 16), 'gem')]
	return Icon(L, [((0, 0, 24), 44, (120, 240, 60), .5)], pitch=-20)
def b13():	# electric eels chain to one more target: a coiled moray whose discharge leaps to a fish, and on to another
	# the neck carries on the way the coil is already turning, round the left end and up: no bend tighter than the body allows
	t = np.linspace(0, 1, 60); a = np.pi * (.60 - 3.28 * t); rr = 23 - 1.5 * t; C = np.stack([rr * np.cos(a) - 14, rr * .82 * np.sin(a), -37 + 24 * t], 1)
	C = spline(np.vstack([C[:-2:4], [(-38, -7, -9), (-41, 3, -1), (-40, 9, 10), (-34, 11, 21), (-25, 11, 30), (-14, 10, 34.5), (-8, 10, 35)]]), 400); C = np.vstack([C[:1], nd.gaussian_filter1d(C, 9, axis=0, mode='nearest')[4:-4], C[-1:]]); C = spline(C[::6], 700)
	K = cKDTree(C); u = np.linspace(0, 1, len(C)); rad = np.interp(u, [0, .05, .14, .24, .34, .6, .8, .93, 1], [.7, 1.7, 3.6, 5.5, 6.6, 7.2, 7.0, 6.6, 7.0]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
	h = C[-1]; d = A(.95, .10, -.16); d /= np.linalg.norm(d); up = A(.16, 0, .98); sd = np.cross(d, up)
	bk = np.stack([-T[:, 2], 0 * u, T[:, 0]], 1); bk /= np.maximum(np.linalg.norm(bk, axis=1), 1e-6)[:, None]; fh = 2.8 * ss(.70, .84, u) * ss(1.0, .90, u)
	nt = int((u < .33).sum()); K2 = cKDTree(C[:nt, :2]); H = PchipInterpolator([0, .02, .06, .11, .17, .25, .34], [.9, 2.3, 4.2, 5.4, 5.9, 5.9, 5.6])(u[:nt])	# an eel's tail is a flat ribbon: the back and belly fins run on and meet round its tip
	def f(P):
		k, q = K.query(P, 3); body = (k - rad[q]).min(1); o = P - C[q[:, 0]]; b = bk[q[:, 0]]; v = (o * b).sum(1); w = np.linalg.norm(o - v[:, None] * b, axis=1); fin = np.maximum(w - .8, np.maximum(v - rad[q[:, 0]] - fh[q[:, 0]], -v)); body = np.where(fh[q[:, 0]] > .1, smin(body, fin, 1.2), body)
		w, g = K2.query(P[:, :2]); body = smin(body, np.maximum(w - .75, np.abs(P[:, 2] - C[g, 2]) - H[g]), 1.8)
		x = P - h; L = np.stack([x @ d, x @ sd, x @ up], 1); skull = ball((3, 0, 1.4), (10, 6.6, 6.6))(L); snout = tube([(4, 0, 1.6), (12, 0, 1.0), (17, 0, .6)], [5.6, 4.2, 2.6], n=30)(L); jaw = tube([(2, 0, -3.4), (10, 0, -5.4), (15.5, 0, -6.2)], [4.2, 2.9, 1.8], n=30)(L)
		return smin(smin(body, smin(skull, snout, 3), 4), jaw, 1.4)
	def col(P, N):
		k, q = K.query(P); x = P - h; w2, g = K2.query(P[:, :2]); vz = np.abs(P[:, 2] - C[g, 2]); on = ss(.24, .13, u[g]) * (vz < H[g] + 1.5) * (w2 < rad[g] + 1.5); ray = ss(-.4, 1.4, vz - rad[g]) * on; l = x @ d; z = x @ up; m = noise(P * .20) + .6 * noise(P * .47 + 5); c = lerp((158, 222, 48), (44, 128, 44), ss(-.15, .45, m)); bl = lerp((0, 0, -1), -bk[q], ss(.68, .84, u[q])); pale = ss(.25, .85, (N * bl).sum(1) + .15 * m) * np.where(l > 2, 0, 1); c = lerp(c, (250, 246, 150), .85 * pale * (1 - ray)); c = lerp(c, (190, 232, 70), ray * (.40 + .16 * np.sin(u[g] * 700))); c = lerp(c, (252, 244, 120), .8 * ss(1.3, .3, H[g] - vz) * on)
		c = lerp(c, (250, 246, 160), ss(-1.8, -4.2, z) * ss(-2, 4, l) * ss(26, 20, np.linalg.norm(x, axis=1)) * .8); return lerp(c, (120, 28, 40), ss(3, 5, l) * ss(1.5, .4, np.abs(z + 2.4 + .16 * (l - 2))) * (np.linalg.norm(x, axis=1) < 22))
	L = [mat(solid(f, C.min(0) - 12, C.max(0) + (26, 12, 14), col, .55, lambda P, N: .25 * fbm(P * .35, 2)), 'wet')]
	for s_ in (1,): L += [mat(ballp(h + d * 6.5 + up * 4.2 + sd * -5.2 * s_, 2.3, (246, 206, 70), 24), 'wet'), ballp(h + d * 7.0 + up * 4.4 + sd * -7.0 * s_, 1.1, (10, 10, 14), 16)]
	for i in range(8): p = h + d * (6.5 + 1.25 * i); y = np.sqrt(max(0, 1 - (i / 11) ** 2)) * 3.4; L.append(rod(p - sd * y - up * (1.0 + .1 * i), p - sd * y - up * (3.1 + .1 * i), .55, (250, 248, 236), .08, 10))
	F1, F2 = A(34, 4, 19), A(34, 8, -20); tip = h + d * 17 - up * 2
	def over(i0, i1, n, z):	# current creeping over the front of a coil
		g = [int(v) for v in np.linspace(i0, i1, n)]; return [C[k] + A(C[k][0] + 14, C[k][1], 0) / np.hypot(C[k][0] + 14, C[k][1]) * (rad[k] * .8 + 1.2) + (0, 1.5, z + (1.6 if m % 2 else -1.6)) for m, k in enumerate(g)]
	fr = [k for k in range(len(C)) if u[k] > .30 and u[k] < .66 and C[k][1] > 6]; runs = np.split(np.array(fr), np.where(np.diff(fr) > 1)[0] + 1); runs = [q for q in runs if len(q) > 12]
	L += sum([bolt(over(q[2], q[-3], 5, 3.5), 1.15, s=20 + n) for n, q in enumerate(runs)], [])
	return Icon(L + fish(F1, 34, 8, (240, 146, 84), 118) + fish(F2, 36, -6, (96, 150, 214), 118) + bolt([tip, (F1[0] - 8, 14, F1[2] + 1)], 2.0, fork=1, s=4) + bolt([(F1[0] + 1, 14, F1[2] - 3), (F2[0] - 1, 16, F2[2] + 3)], 2.0, fork=1, s=8), [(tuple(F1), 22, (255, 214, 50), .5), (tuple(F2), 22, (255, 214, 50), .5), (tuple(tip), 12, (255, 224, 90), .5)], pitch=-12)
def sea(z, cy, rx, ry, col, s, deep=(8, 44, 110), line=(206, 240, 255), foam=(250, 254, 255), ox=0., **k):
	"""The water the waves stand in: a rippled surface that spreads towards the viewer and ends in a thin, uneven lace of foam"""
	u = np.linspace(0, 1, 150); a = np.linspace(0, 2 * np.pi, 420); U, T = np.meshgrid(u, a); e = 1 + .05 * noise(np.stack([np.cos(T.ravel()) * 2.6, np.sin(T.ravel()) * 2.6, 0 * T.ravel() + s], 1)).reshape(T.shape) + .016 * noise(np.stack([np.cos(T.ravel()) * 7, np.sin(T.ravel()) * 7, 0 * T.ravel() + s], 1)).reshape(T.shape)
	X = rx * U * e * np.cos(T); Y = cy + ry * U * e * np.sin(T); F = np.stack([X.ravel() * .10, Y.ravel() * .17, 0 * X.ravel() + s], 1); H = (.9 * np.sin(Y.ravel() * .62 + 2.4 * noise(F)) + .7 * fbm(F * 2.2, 3)).reshape(X.shape) * (1 - U ** 6); M = np.stack([X, Y, z + H], -1); n, m = M.shape[:2]
	i = np.arange(n * m).reshape(n, m); I = np.vstack([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)]); q = ballp((0, 0, 0), 1, (0, 0, 0), 8); q.P = M.reshape(-1, 3); q.I = I; r = U.ravel(); h = H.ravel()
	N = np.cross(q.P[I[:, 1]] - q.P[I[:, 0]], q.P[I[:, 2]] - q.P[I[:, 0]])[:, 2].mean(); q.I = I if N > 0 else I[:, ::-1]
	for t in ('Nn', 'N'):
		if hasattr(q, t): delattr(q, t)
	lace = ss(.09, .01, np.abs(noise(q.P * (.13, .20, 0) + s) + .35 * noise(q.P * (.4, .6, 0) + s))) * ss(.66, .97, r); c = lerp(lerp(A(*deep), col, .45 + .4 * ss(-1, 1.1, h)), line, .55 * ss(.75, 1.25, h) + .25 * ss(.7, 1, r)); q.C = lerp(c, foam, np.clip(.6 * lace + .75 * ss(.955, .985, r), 0, 1)); q.a = ss(1.0, .97, r) * (1 - .35 * ss(.6, .95, r) * (1 - lace)); q.soft = True
	q.P[:, 0] += ox; return [mat(q, 'wet')]


def sunk(L, z):
	"""Leaves out what lies deeper than z, where the water in front has faded"""
	for q in L: q.I = q.I[(q.P[q.I][:, :, 2] > z).any(1)]; k = np.unique(q.I); q.P = np.where(np.isin(np.arange(len(q.P)), k)[:, None], q.P, q.P[k[0]] if len(k) else 0.)
	return [q for q in L if len(q.I)]


def swell(R, y, z, hw, ph, h, col, s, deep=(74, 2, 14), line=(255, 176, 176), foam=(255, 236, 234), spray=(255, 226, 224), base=None):	# a row of small breaking waves: hollow faces streaked with foam, crests leaning over to the right
	t = np.linspace(-1, 1, 260); f = (t * 1.9 + ph) % 1; up = np.where(f < .72, (f / .72) ** 1.9, (1 - (f - .72) / .28) ** 1.5) * ss(1.0, .80, np.abs(t)); hs = nd.gaussian_filter1d(z + h * up, 9); top = [(hw * q + 4.6 * e ** 3, z + h * e * (1 - .55 * abs(q) ** 3)) for q, e in zip(t, up)]; bot = [(hw * q, z - 26) for q in np.linspace(1, -1, 60)]; o = top + bot; K = cKDTree(np.array(top)); dp = lambda P: K.query(P[:, [0, 2]])[0]
	ln = lambda P: (lambda d: ss(.86, .99, np.cos(d * 1.9 + 2.2 * noise(P * .09 + s))) * ss(-.3, .3, noise(P * .13 + s + 6)) * ss(17, 5, d))(np.interp(P[:, 0], hw * t, hs) - P[:, 2]); crest = np.array([p for p, e in zip(top, up) if e > .55]); Q = cKDTree(crest); fm = lambda P: ss(2.3, .7, Q.query(P[:, [0, 2]])[0] + 1.2 * noise(P * .5 + s))
	q = mat(slab(o, 9, lambda P, N: lerp(lerp(lerp(col, A(*deep), ss(3, 20, dp(P))), line, ln(P) * .6), foam, fm(P)), 2.2, (0, y, 0), h=.45, disp=lambda P, N: .3 * fbm(P * .2, 3) + .3 * ln(P) + .5 * fm(P)), 'wet'); d = z + 1 - q.P[:, 2]; e = np.abs(q.P[:, 0]) / hw; w = noise(np.stack([q.P[:, 0] * .10, 0 * d + s, q.P[:, 2] * .9], 1)); lim = 2 + 17 * (1 - np.clip(e, 0, 1) ** 2); q.a = ss(1.0, .12, (d + 1.6 * w) / lim) * ss(1.0, .80, e + .04 * w); q.soft = True	# below the surface the water thins out to nothing
	if base is not None: q.a = ss(1.0, .80, e + .04 * w) * ss(base - .6, base + 2.0, q.P[:, 2] + .9 * w); q.I = q.I[(q.P[q.I][:, :, 2] > base - 1.5).all(1)]	# (it stands in the sea)
	c = crest[R.randint(0, len(crest), 80)]; return [q, beads([(x + R.randn() * 1.2 + .8, y + R.uniform(-3, 5), v + abs(R.randn()) * 1.7, R.uniform(.2, .6)) for x, v in c], spray, 'dull', 10)]


def b14():	# more damage, paid for in lives: a sword driven through a heart, which bleeds into a red tide
	red, dk = (206, 16, 34), (120, 6, 20); H = heart((0, 0, 8), 50, lambda P, N: lerp((196, 22, 50), (250, 70, 92), ss(-.5, .7, fbm(P * .07, 2) + .4 * N[:, 2])), lambda P, N: .35 * fbm(P * .12, 3), 'gem')
	S = tr(sword(L=84, w=4.6), tilt=-128, at=(-41, 0, 39)); u = A(np.sin(np.radians(128)), 0, np.cos(np.radians(128))); T = A(-41, 0, 39) + u * 84; V = H[0].P; f = cKDTree(V[:, [0, 2]][V[:, 1] > 0]); Y = V[V[:, 1] > 0]; on = lambda x, z: Y[f.query([x, z])[1]] + (0, .5, 0); W_ = np.array([np.interp(q, [0, 1], [0, 84]) for q in np.linspace(0, 1, 200)])
	line = A(-41, 0, 39) + u * W_[:, None]; ins = cKDTree(V[:, [0, 2]]).query(line[:, [0, 2]])[0] < 1.2; i0, i1 = np.where(ins)[0][[0, -1]]; a, c = line[i0], line[i1]
	for h in H:	# the wound: the flesh is dark and wet round the blade, painted on the heart itself (a trickle down it read as a loose thread)
		d = np.hypot(h.P[:, 0] - a[0], h.P[:, 2] - a[2]) + 2.2 * noise(h.P * .35); h.C = lerp(h.C, dk, .8 * ss(11, 3, d))
	R = np.random.RandomState(3); L = H + S
	L += [soft(drop((T[0] - 1, 0, T[2] - 7 - k), s, red, m='fluid')) for k, s in ((0, 6), (10, 4.6))] + [soft(drop((x, 4, z), s, red, m='fluid')) for x, z, s in ((0, -21, 7), (.6, -31, 5))]
	L = [q for q in flat(L) if q.P[:, 2].max() > -8]
	return Icon(sunk(flat(L), -25) + swell(R, -15, -18, 44, .30, 11, A(150, 10, 28), 1) + swell(R, 17, -20, 49, .62, 12, A(206, 18, 38), 4) + [star4((-33, 6, 40), 8)], [((0, 0, 6), 44, (255, 40, 50), .40)], pitch=-10)


def b15():
	u = np.linspace(0, 1, 60); z = np.linspace(-30, 30, 60); z = np.linspace(-30, 30, 240); x = np.linspace(-23, 23, 200); X, Z = np.meshgrid(x, z); ink = lambda P, u, v, s: lerp(lerp((236, 212, 160), (252, 240, 206), ss(-.4, .5, fbm(P * .08, 2))), (96, 66, 50), ss(.25, .75, np.sin(P[:, 2] * 2.1)) * ss(.10, .16, u) * ss(.90, .84, u) * ss(.30, .36, v) * ss(.95, .9, v) * ss(-.25, -.12, noise(np.stack([P[:, 0] * .9, 0 * P[:, 0], np.round(P[:, 2] * 2.1 / 6.283) * 3.1], 1))) * (.62 + .38 * noise(P * (2.6, 0, 2.6))) * .95); S = [mat(sheet(np.stack([X, 1.5 * np.sin(Z * .07), Z], -1), 1, ink), 'dull')]
	for s in (1, -1): S += [mat(swept([(-24, 1, 31 * s), (0, 1, 31 * s), (24, 1, 31 * s)], [4, 4], lambda P, t: lerp((214, 186, 130), (248, 232, 192), .5 + .5 * np.sin(P[:, 2] * 3)), 24, 20), 'dull')] + [mat(ballp((k * 26, 1, 31 * s), 3.2, GOLD, 20), 'metal') for k in (1, -1)]
	seal = [mat(lathe([(0, -1.6), (8, -1.6), (9, 0), (8, 1.8), (6, 1.8), (5.4, 1.1), (0, 1.1)], (196, 24, 44), 60), 'wet')]; a = np.arctan2(seal[0].P[:, 1], seal[0].P[:, 0]); seal[0].P[:, :2] *= (1 + .06 * np.sin(5 * a) + .04 * np.sin(9 * a))[:, None]; seal.append(mat(ballp((0, 0, 1.6), (3.2, 3.2, 1.2), (222, 44, 60), 20), 'wet'))
	return Icon(tr(S, tilt=8, at=(4, 0, 4)) + tentacle([(-48, 8, -38), (-28, 12, -29), (6, 12, -22), (32, 9, -6), (36, 2, 20), (24, -3, 38), (14, -4, 44)], [7.5, 7, 6, 4.8, 3.4, 2.2, .7], (146, 74, 196)) + tr(seal, rx=-90, at=(-1, 20, -14)))
def b16():	# slim engraved cuffs on a fine chain
	L = []
	for s in (1, -1):
		x = s * 24; L += [mat(ring(17, 2.3, GOLD, (x, 0, 12), n=140, ez=1.12), 'metal')] + [mat(ring(R, .5, GOLD, (x, 1.9, 12), n=140, ez=1.12), 'metal') for R in (15.6, 18.4)] + [mat(ballp((x + 17 * np.cos(a), 2.3, 12 + 19 * np.sin(a)), .62, GOLD, 12), 'metal') for a in np.linspace(0, 2 * np.pi, 40, endpoint=False)]
		L += [mat(slab([(x - 5.4, -13.4), (x + 5.4, -13.4), (x + 5.4, -4), (x - 5.4, -4)], 6.4, GOLD, 1.0, h=.4), 'metal'), mat(slab([(x - 4.2, -12.2), (x + 4.2, -12.2), (x + 4.2, -5.2), (x - 4.2, -5.2)], 7.4, GOLD, .5, h=.35), 'metal'), ballp((x, 3.6, -7.6), 1.15, (36, 24, 16), 16), rod((x, 3.8, -8.2), (x, 3.8, -11), .5, (36, 24, 16)), mat(rod((x + s * 17, 0, 7), (x + s * 17, 0, 17), 3.0, GOLD), 'metal')] + [mat(rod((x + s * 17, 0, z), (x + s * 17, 0, z + .8), 3.5, GOLD), 'metal') for z in (6.6, 9.6, 13.6, 16.6)] + [mat(ring(2.8, .7, GOLD, (x, 0, -16), n=40), 'metal')]
	return Icon(L + chain([(-24, 0, -18), (-15, 0, -32), (0, 0, -37), (15, 0, -32), (24, 0, -18)], 3.3, .72, n=15) + [star4((-33, 6, 28), 10)], [((0, 0, 4), 44, (255, 200, 70), .35)])
def b17(): return tidepool((246, 82, 78), (132, 10, 34), (255, 226, 222), (44, 34, 44), (124, 108, 116), (150, 44, 44), 6, -1)
def b18():	# walls for a single pearl, but the coral is brittle: a branch snaps off and nothing will hold on it
	crack = lambda P, k=0: ss(.045, .012, np.abs(noise(P * .10 + 7 + k))); p0, n = A(15, 0, 11), A(.72, 0, .69); cut = lambda P: (P - p0) @ n + 1.5 * noise(P * .5) + .8 * noise(P * 1.1); fresh = lambda P: ss(.9, .25, np.abs(cut(P))) * (P[:, 0] > 9)
	col = lambda P, N: lerp(lerp(lerp((214, 96, 88), (255, 188, 168), ss(-24, 40, P[:, 2]) * .8 + .2 * noise(P * .4)), (70, 28, 32), crack(P)) * (1 - .30 * ss(.26, .10, cells(P, 2.5, 2)[0] / 2.5))[:, None], (255, 240, 222), fresh(P)); dots = lambda P: ss(.42, .16, cells(P, 2.5, 2)[0] / 2.5); dp = lambda P, N: (-1.2 * crack(P) + .45 * dots(P)) * (1 - fresh(P))
	arm = tube([(-1, 0, -8), (12, 0, 6), (24, 0, 20), (37, 0, 26), (45, 0, 38)], [6.4, 5.6, 5, 4.2, 3.2], n=60); twig = tube([(24, 0, 20), (28, 0, 31), (25, 0, 42)], [4.2, 3.4, 2.8], n=40)
	F = [tube(p, r, n=50) for p, r in (([(0, 0, -46), (1, 0, -26), (-1, 0, -6)], [9, 7.4, 6.6]), ([(-1, 0, -8), (-14, 0, 8), (-24, 0, 32)], [6.4, 5.4, 4]), ([(-15, 0, 9), (-28, 0, 14), (-40, 0, 26)], [4.8, 4.2, 3.2]), ([(-3, 0, -4), (1, 0, 16), (-3, 0, 38)], [5.4, 4.6, 3.4]), ([(-20, 0, 22), (-30, 0, 33), (-31, 0, 42)], [3.8, 3.2, 2.6]), ([(1, 0, 16), (9, 0, 28), (10, 0, 38)], [3.8, 3.2, 2.6]))]
	def main(P):
		d = F[0](P)
		for g in F[1:]: d = smin(d, g(P), 2.5)
		return smin(d, np.maximum(arm(P), cut(P)), 2.2)
	off = lambda P: np.maximum(smin(arm(P), twig(P), 2.5), -cut(P)); R = np.random.RandomState(5)
	L = [mat(solid(main, (-48, -12, -50), (26, 12, 48), col, .5, dp), 'wet')] + tr(tr([mat(solid(off, (6, -10, 2), (52, 10, 48), col, .5, dp), 'wet')], at=tuple(-p0)), tilt=24, at=tuple(p0 + A(7, 0, -3)))
	bits = [rock((x, y, z), (s, s * .8, s * .75), k, (250, 176, 156), (206, 96, 88)) for k, (x, y, z, s) in enumerate(((17, 5, 3, 2.6), (22, 4, -6, 1.9), (13, 6, -7, 1.5), (25, 6, -16, 2.4), (18, 7, -24, 1.6), (-20, 15, -38, 3), (4, 17, -39, 2.4), (12, 16, -38, 3.4)))]
	return Icon(L + bits + [rock((0, -2, -45), (38, 22, 8), 9, (150, 156, 166), (92, 100, 116), moss=.5), pearl((25, 14, -33), 8.5), star4((21, 24, -28), 6)], pitch=-12)
def b19():	# the deep itself opens: a ring of teeth round a dark throat, swallowing treasure
	R = np.random.RandomState(4); t = np.linspace(0, 2 * np.pi, 80, endpoint=False); fl = lambda P, N: lerp((58, 32, 84), (150, 84, 168), ss(-.4, .6, fbm(P * .07, 3) + .012 * (P[:, 1]))); rg = lambda P: np.hypot((np.hypot(P[:, 0], P[:, 2]) - 35) * 1.0, P[:, 1] * .9) - 10.5 - 1.3 * np.sin(np.arctan2(P[:, 2], P[:, 0]) * 9)
	th = lathe([(0, -44), (8, -40), (16, -28), (23, -14), (29, -2)], lambda P, u, v: np.zeros((len(P), 3)), 90); th.I = th.I[:, ::-1].copy(); th = tr([th], rx=-90)[0]; d = np.hypot(th.P[:, 0], th.P[:, 2]); th.C = lerp((4, 8, 20), (112, 34, 66), ss(12, 29, d)); L = [mat(solid(rg, (-49, -14, -49), (49, 14, 49), fl, .8, lambda P, N: .8 * fbm(P * .12, 2)), 'wet'), mat(th, 'dull')]
	for n, r0, r1, y0, y1, w, o in ((16, 30, 14.5, 8, 9, 3.5, 0), (14, 25, 14, -8, -5, 2.7, .2)):
		for i in range(n): a = 2 * np.pi * i / n + o; e = A(np.cos(a), 0, np.sin(a)); k = r1 + (3 if i % 2 else 0); L.append(mat(swept([e * r0 + (0, y0 - 2, 0), e * (r0 + k) / 2 + (0, y0 + 3, 0), e * k + (0, y1, 0)], [w, w * .7, .1], lambda P, q: lerp((206, 176, 140), (255, 252, 240), ss(0, .4, q)), 16, 16), 'wet'))
	return Icon(L + coin((1, -6, 0), 9.5, tilt=18, rx=-14, rz=18), [((0, 0, 0), 52, (60, 210, 220), .5), ((0, 0, 0), 20, (40, 190, 210), .35, True)])


def b20():	# the siren's tail sweeps up out of the sea, with the coin that is owed chained to it
	p = [(-9, 0, -52), (-15, 0, -34), (-11, 0, -14), (3, 0, 3), (12, 0, 19), (9, 0, 34), (3, 0, 43)]; w = [13.4, 13, 11, 8, 5.2, 3.5, 2.7]; C = spline(p, 1400); X = cKDTree(C); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; rw = PchipInterpolator(np.linspace(0, 1, 7), w)(np.linspace(0, 1, 1400))
	tl = np.radians(15); ro = A(3.6, 41); M = np.array([[np.cos(tl), np.sin(tl)], [-np.sin(tl), np.cos(tl)]]); half = [(2.2, -4), (3.4, 3), (8, 10), (18, 14), (31, 15), (43, 13), (54, 12), (51, 21), (43, 30), (32, 36), (20, 36), (10, 30), (3.5, 22)]; fl = smooth([tuple(A(*q) @ M + ro) for q in half + [(0, 17)] + [(-x, z) for x, z in half[::-1]]], 220)
	loc = lambda P: (P[:, [0, 2]] - ro) @ M.T
	def fan(P): q = loc(P); x = np.abs(q[:, 0]); a = np.arctan2(x, q[:, 1] + 6 + .004 * x ** 2); return q, x, a	# rays spread from the root out to the edge
	inf = lambda P: ss(1, 9, loc(P)[:, 1] + .25 * np.abs(loc(P)[:, 0])); ray = lambda P: ss(.55, 1, np.cos(fan(P)[2] * 46))
	def col(P):
		i = X.query(P)[1]; q = P - C[i]; v = q[:, 0] * -T[i, 2] + q[:, 2] * T[i, 0]; g = rw[i] * np.arcsin(np.clip(v / rw[i], -1, 1)); e, h = fishscale(np.stack([-s[i], 0 * v, g], 1), 4.2, .62); u = i / 1400
		c = lerp(lerp((58, 44, 170), (176, 96, 236), ss(-9, 9, v) * .6 + .4 * u), (110, 210, 236), .35 * ss(.4, 1, h)); c = c * (.62 + .46 * e)[:, None]; q, x, a = fan(P); d = ss(4, 34, np.hypot(q[:, 0], q[:, 1])); f = lerp(lerp((128, 74, 214), (240, 176, 255), d), (255, 232, 255), .55 * ray(P)); f = lerp(f, (90, 44, 170), .30 * ss(.7, 1, -np.cos(a * 46))); return lerp(c, f, inf(P))
	def disp(P, N): i = X.query(P)[1]; q = P - C[i]; v = q[:, 0] * -T[i, 2] + q[:, 2] * T[i, 0]; e, h = fishscale(np.stack([-s[i], 0 * v, rw[i] * np.arcsin(np.clip(v / rw[i], -1, 1))], 1), 4.2, .62); return .30 * (e - .5) * (1 - inf(P)) + .28 * ray(P) * inf(P)
	q = mat(fuse([(tube(C[::20], list(rw[::20]), n=160), col), (slabf(fl, 1.0, .16, .5), col)], (-56, -14, -54), (64, 16, 82), 3.5, .55, disp, cut=[lambda P: P[:, 2] + 43]), 'wet')
	k = int(np.argmin(np.abs(C[:, 2] - 20))); c, t = C[k], T[k]; r = rw[k] + .9; e = A(t[2], 0, -t[0]); lk = [c + (e * np.cos(z) + A(0, 1, 0) * np.sin(z)) * r - t * 1.5 * np.sin(z) for z in np.linspace(0, 2 * np.pi, 40)]; h = c + e * (r + .6) + A(0, 1.5, 0); co = A(h[0] + 2.5, 5, -15)
	L = chain([tuple(z) for z in lk], 1.25, .36) + chain([tuple(h), tuple(h * .5 + co * .5 + A(1, 1, 7)), tuple(co + A(0, 0, 15.6))], 1.25, .36); return Icon([q] + L + splash((-13, 0, -43), 14, (90, 110, 220)) + coin(tuple(co), 14, rx=6, rz=-14), pitch=-10)
def b21():	# totality as it really looks: a black moon, a hair of light at its rim, and a faint pearly corona drawn out in long fine streamers
	C = A(0, 0, 0); r0, r1 = 29., 53.; nr, na = 150, 1440; r, a = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); q = loft(np.stack([(r0 - 1.5 + (r1 - r0 + 1.5) * r) * np.cos(a), 0 * r - 6, (r0 - 1.5 + (r1 - r0 + 1.5) * r) * np.sin(a)], -1), lambda P, u, v: np.zeros((len(P), 3)), False)
	d = np.hypot(q.P[:, 0], q.P[:, 2]); k = np.clip((d - r0) / (r1 - r0), 0, 1); th = np.arctan2(q.P[:, 2], q.P[:, 0]); S = np.zeros(len(d)); wrap = lambda x: (x + np.pi) % (2 * np.pi) - np.pi
	for c, w, l in ((.30, .34, 1.0), (-.42, .24, .72), (2.72, .30, .92), (3.62, .32, 1.0), (1.25, .20, .46), (-1.75, .22, .42), (2.05, .16, .36)): S = np.maximum(S, l * np.exp(-(wrap(th - c) / (w * (1.15 - .75 * k))) ** 2))	# helmet streamers: broad at the foot, drawn to a point
	tw = th + .10 * np.sin(2 * th) * k; e = np.stack([np.cos(tw), np.sin(tw), 0 * tw], 1); fi = .5 * noise(e * 14 + 2) + .5 * noise(e * 34 + 7); al = .80 * np.exp(-k / .055) + .42 * np.exp(-k / (.07 + .10 * S)) + .30 * S * np.exp(-(k / (.20 + .50 * S)) ** 1.6); al = al * np.clip(1 + .85 * fi * ss(.02, .2, k), .1, 2) * ss(1, .80, k)
	q.C = lerp((255, 252, 244), (186, 208, 240), ss(.02, .55, k)); q.I = q.I if q.normals()[:, 1].mean() > 0 else q.I[:, ::-1].copy(); q = lum(q); q.a = np.clip(al, 0, .92)
	m = mat(solid(ball(C, r0), (-r0 - 2,) * 3, (r0 + 2,) * 3, lambda P, N: lerp((9, 10, 16), (24, 26, 36), ss(-.4, .6, fbm(P * .08, 4)) * ss(0, .8, N[:, 1])), .8), 'dull')
	return Icon([m, q, lum(ring(r0 + .05, .26, (255, 252, 242), (0, 1, 0), n=300))], [(C, 40, (150, 180, 226), .22)], frame=[ballp(C, 48, (0, 0, 0), 24)], pitch=0)

def m0(): return Icon([pearl((0, 0, 0), 20)])
def m1(): return Icon(heart((0, 0, 0), 60, (250, 70, 104)))
def m2(): return Icon(wave())
def m3(): return Icon(biscuitstar((226, 146, 22), (255, 208, 62), (255, 236, 140)), [((0, 0, 0), 46, (255, 214, 60), .85)], pitch=-8)
def bigshark(k, o, size=116, at=(-13, 6, 11), view=226, tilt=2):
	"""The shark fills the porthole; the tail runs on behind the rim of the glass"""
	L = animal('Thresher', view, tilt, size, at, lod=0, recolor=lambda C, P: np.clip(C * k + o, 0, 255))
	for q in L: h = np.hypot(q.P[:, 0], q.P[:, 2]); q.P[:, 1] -= (q.P[:, 1] + 9) * ss(43, 48, h) * (q.P[:, 0] < 0); q.I = q.I[(h[q.I] < 51).all(1)]; q.P = np.where(np.isin(np.arange(len(q.P)), q.I)[:, None], q.P, q.P[q.I[0, 0]] if len(q.I) else 0.)
	return L


def logo(small):
	R = 50; q = lathe([(0, -4), (R, -4), (R, -2), (0, -2)], (0, 0, 0), 160); q = tr([q], rx=-90)[0]; z = q.P[:, 2]; W = ballp((0, -22, 0), (R, 20, R), (0, 0, 0), 120); W = solid(lambda P: np.maximum(np.maximum(np.hypot(P[:, 0], P[:, 2]) - R, -30 - P[:, 1]), P[:, 1] + 27), (-R - 1, -32, -R - 1), (R + 1, -25, R + 1), lambda P, N: lerp(lerp((240, 252, 246), (150, 232, 232), ss(6, 34, np.hypot(P[:, 0], (P[:, 2] - 10) * 1.15))), (0, 150, 178), ss(30, 52, np.hypot(P[:, 0], P[:, 2] - 8))), 1.2); W.mat = 'glow'	# bright water behind the blue shark, so it stands out; it shows its colour whatever the light
	inside = lambda P: np.hypot(P[:, 0], P[:, 2]) - R + .5; S = solid(lambda P: np.maximum(np.maximum(inside(P), P[:, 2] + 28 - 2.2 * np.sin(P[:, 0] * .09 + 1)), np.maximum(P[:, 1] - 8, -26 - P[:, 1])), (-R, -28, -R), (R, 10, -22), lambda P, N: lerp((214, 180, 124), (250, 226, 176), ss(-.4, .4, fbm(P * .1, 2) + .3 * N[:, 2])), 1.0)
	L = [W, mat(S, 'dull')] + (bigshark(1.05, 8) if small else []) + ([] if small else coral((-29, -2, -31), 3, 34, (246, 96, 124), (255, 210, 214), 2.3, 2, 2) + coral((28, -2, -31), 5, 30, (250, 146, 70), (255, 226, 180), 2.1, 2, 2) + [rock((3, 2, -31), (9, 6, 5), 3)] + pinkstar(turn=20, s=.12, at=(-8, 12, -34)) + bigshark(1.05, 8) + bubbles([(-28, 4, 22, 4), (-20, 4, 31, 2.4), (-32, 4, 32, 2), (30, 4, 27, 2.4), (24, 4, 33, 1.6)]))
	return Icon(L + [mat(ring(R + (.5 if small else 1), 3.0 if small else 1.9, (188, 238, 250), (0, -2, 0), n=200, na=24), 'wet')] + ([] if small else [mat(ring(R - 1.2, .5, (120, 196, 220), (0, 0, 0), n=200), 'wet')]), pitch=0, margin=.482, ink=1.4, shadow=0)
def m4(): return logo(False)
def mlogo_small(): return logo(True)
def d0(): return Icon(hornedstar(turn=8), pitch=-8)
def d1(): return Icon(scallop((240, 146, 116), (255, 218, 194)))
def d2(): return Icon(coral((0, 0, 0), 14, 84, (244, 92, 128), (255, 206, 214), 6.4, 1, 2, -.08, .5))
def d3(): return Icon(sunstar(turn=6), pitch=-8)
def d4(): return Icon(cushionstar(turn=8), pitch=-8)


S = {k: v for k, v in list(globals().items()) if k[0] in 'bmd' and k[1:].isdigit()}
S['logo_small'] = mlogo_small	# the program icon at small sizes
