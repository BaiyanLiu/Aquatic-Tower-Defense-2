"""The skill icons: tower * 3 + skill, in the order of TD::Skill"""
from iconkit import *
WATER = (120, 200, 246)
def spray(p, d, n=26, r=.9, s=0, col=WATER, reach=11):
	"""Drops knocked loose where a jet strikes, thrown out in a cone round d"""
	R = np.random.RandomState(s); d = A(*d) / np.linalg.norm(d); o = []
	for i in range(n): v = d + R.randn(3) * (.55, .4, .55); v /= np.linalg.norm(v); q = R.uniform(.25, 1) ** .8; o.append((*(A(*p) + v * reach * q), r * R.uniform(.25, 1) * (1.15 - .7 * q), 1.5, v))
	return [beads(o, col, 'liq', 14)]
def arcs(c, R, col, r=.9, a0=-40, a1=40, k=1): return lum([ring(q, .5 * r * (1 - .12 * i), col, c, a0, a1) for i, q in enumerate(R)])
def mouth(n, at, view, tilt, size): return animal(n, view, tilt, size, at)


def pierce():
	"""A hard straight jet: a clear core with thin threads of water twisting round it, from the archerfish's mouth to where it breaks up"""
	a, b = A(-22, 10.5, -22), A(50, 0, 52); u = (b - a) / np.linalg.norm(b - a); w = A(-u[2], 0, u[0]); y = A(0, 1, 0); P = lambda q, r, f: a + (b - a) * q + (w * np.cos(q * 15 + f) + y * np.sin(q * 15 + f)) * r; t = np.linspace(0, 1, 160); o = stream([a, (a + b) / 2, b], 1.5, WATER, 4, whole=.84, wob=.3, thin=.85, spread=1.4, haze=46)
	for k in range(4): e = .80 + .05 * k; o.append(soft(mat(swept([P(q * e, .8 + 1.5 * q + .5 * np.sin(q * 11 + k) * q, k * 1.6) for q in t], [.34, .42, .40, .34, .05], (170, 224, 250), 10, 200), 'liq')))
	return [q for q in o]
def s3():	# the jet goes in one side of each fish and out of the other
	d = (.69, 0, .72); return Icon(tr(spitter(), .70, at=(-30.8, 0, -23.8)) + fish((9, 10, 4), 50, 8, (84, 156, 230), 250) + fish((30, 5, 32), 50, 8, (236, 128, 66), 250) + pierce() + spray((14, 16, 14), d, 26, .9, 1) + spray((36, 11, 38), d, 26, .9, 2) + spray((2, 16, 2), (-.7, .3, -.4), 12, .65, 3, reach=6) + spray((25, 11, 26), (-.7, .3, -.4), 12, .65, 4, reach=6))
def spitter():
	"""The archerfish, nose up, its mouth open: the lower jaw swung down, with the dark of the mouth between the lips"""
	L = animal('Archerfish', 252, 32, 64, (-15, 0, -14)); cx, cz = 10.2, -2.3; mouth = np.degrees(np.arctan2(10.8, 5.7))
	for q in L:
		x, z = q.P[:, 0] - cx, q.P[:, 2] - cz; t = np.degrees(np.arctan2(z, x)); low = (t < mouth) & (t > -110); d = np.radians(-26) * np.where(low, ss(-110, 0, t), 0) * ss(0, 3, np.hypot(x, z)); g = low[q.I]; gap = (g.any(1) & ~g.all(1)) & (np.hypot(x, z)[q.I].min(1) < 16) & (np.abs(t[q.I] - mouth).max(1) < 40)
		X = q.P.copy(); X[:, 0], X[:, 2] = cx + x * np.cos(d) - z * np.sin(d), cz + x * np.sin(d) + z * np.cos(d); q.P = X
		if gap.any():
			J = q.I[gap]; n = len(q.P); k = J.ravel()
			for a, v in list(vars(q).items()):
				if a != 'I' and isinstance(v, np.ndarray) and len(v) == n: setattr(q, a, np.concatenate([v, v[k]]))
			q.C = q.C.copy(); q.C[n:] = (74, 14, 26)
			q.I = np.vstack([q.I[~gap], np.arange(len(k)).reshape(-1, 3) + n])
	return L


def s4():	# a thin quick jet that arcs up out of the mouth and breaks into beads
	p = [(12.6, 15, 2.6), (22, 11, 13), (35, 6, 23), (52, 0, 29)]; return Icon(spitter() + stream(p, 2.3, WATER, 2, whole=.50, thin=.86, spread=.7, haze=12), frame=spitter() + [ballp((50, 0, 28), 2, (0, 0, 0), 8)])
def s5():	# venom: a thin jet that breaks up and scatters as a mist of drops
	g = (112, 220, 40); p = [(12.6, 15, 2.6), (22, 11, 13), (35, 6, 23), (52, 0, 29)]; return Icon(spitter() + stream(p, 2.4, g, 5, whole=.44, thin=.9, spread=1.5, haze=34), [((38, 0, 23), 17, (90, 220, 50), .45)], frame=spitter() + [ballp((50, 0, 28), 2, (0, 0, 0), 8)])
def s6(): return Icon(fish((3, -6, -20), 52, -8, (150, 176, 200), 250) + animal('Jelly', 215, 0, 74, (0, 2, 8)), [((0, 0, 30), 40, (255, 110, 210), .35)])
def s7():	# stinging arms lie across the fish, and the venom spreads through its skin from where they touch
	J = animal('Jelly', 215, 0, 66, (0, -10, 18), recolor=hue((176, 96, 255), .12, 1.35)); X = np.array([(-19, -19), (-3, -17), (13, -21)], float); L = fish((0, 6, -22), 88, 0, (160, 184, 206), 118); v = (170, 50, 240)
	for q in L:
		if np.ptp(q.P[:, 0]) < 9: continue	# (the eyes stay clear)
		e = np.min([np.hypot(q.P[:, 0] - x, q.P[:, 2] - z) for x, z in X], 0); q.C = lerp(q.C, v, np.clip(ss(13, 2, e + 3 * noise(q.P * .25)) * .85 + ss(.10, .03, np.abs(noise(q.P * .13 + 4))) * ss(27, 9, e) * .9, 0, 1))
	T = [(x + d, z + e, k, w) for k, (x, z) in zip((1, -1, 1), X) for d, e, w in ((0, 0, 1.), (-4.5, 3, .8), (4.5, 2, .85))]; arms = [mat(swept([(x * .62, 0, 40), (x * .66, 5, 27), (x * .75 + 3 * k, 14, 8), (x - 2 * k, 25, -8), (x, 27, z), (x + 3 * k, 25, z - 6)], [1.5 * w, 1.3 * w, 1.05 * w, .9 * w, .75 * w, .12], lambda P, t: lerp(lerp((168, 78, 226), (220, 140, 255), ss(.15, .6, t)), (250, 214, 255), ss(.5, .95, np.sin(t * 190)) * .7), 16, 200), 'wet') for x, z, k, w in T]	# rooted up inside the bell, ringed with stinging cells
	return Icon(L + J + arms, [((x, 20, z), 9, (210, 90, 255), .5, True) for x, z in X] + [((0, 0, -10), 34, (190, 80, 255), .5)])
def s8():
	L = animal('Jelly', 215, 0, 44, (0, 6, 0)); cols = ((255, 120, 190), (180, 130, 255), (255, 150, 150), (150, 150, 255), (255, 130, 220), (200, 120, 255), (255, 160, 190)); C = [(38 * np.sin(a), 0, 36 * np.cos(a)) for a in np.arange(7) * 2 * np.pi / 7]
	return Icon(L + sum([animal('Jelly', 215, 0, 20, c, recolor=hue(q, .3, 1.2), lod=2) for c, q in zip(C, cols)], []), [(c, 13, q, .5) for c, q in zip(C, cols)] + [((0, 0, 0), 28, (255, 110, 210), .4)])
def s9():
	R = np.random.RandomState(1); L = animal('Puffer', 235, 0, 60); c = np.vstack([q.P for q in L]).mean(0); S = []
	for i in range(46): a = i * 2.39996; z = .9 - 1.75 * (i + .5) / 46; d = A(np.cos(a) * (1 - z * z) ** .5, np.sin(a) * (1 - z * z) ** .5, z); S.append(mat(swept([c + d * 17, c + d * 30, c + d * R.uniform(41, 47)], [2.1, 1.3, .12], lambda P, t: lerp((236, 206, 130), (255, 252, 240), t), 12, 10), 'wet')) if d[1] < .5 else None
	return Icon(L + S)
def s10():	# the puffer bursts: its spines shoot out of the skin in every direction, trailing fine bubbles
	R = np.random.RandomState(11); L = animal('Puffer', 235, 0, 60); o, B = [], []; n = 26; c0, c1 = A(206, 170, 96), A(255, 250, 230)
	for i in range(n):
		a = 2 * np.pi * (i + R.uniform(-.25, .25)) / n; d = A(np.cos(a), R.uniform(-.1, .5), np.sin(a)); d /= np.linalg.norm(d); f = (27.5, 41, 33.5)[i % 3] + R.uniform(-1.5, 1.5); l = R.uniform(17, 21) * (1, .92, 1.05)[i % 3]; p = d * f; side = A(-d[2], 0, d[0])
		o.append(mat(swept([p, p + d * l * .12, p + d * l * .5, p + d * l], [.35, .95, .72, .04], lambda P, t: lerp(c0, c1, ss(.02, .45, t)), 16, 50), 'wet'))
		for u in R.uniform(0, 1, 7 if f > 31 else 0): B.append((*(p - d * (1 + u * (f - 27)) + side * R.randn() * .55), R.uniform(.16, .5) * (1 - .5 * u), 1.5, d))
	return Icon(L + o + [beads(B, (190, 228, 250), 'liq', 14)], [((0, 0, 0), 38, (255, 226, 130), .4)])
def s11():	# a stunned fish: stars and bubbles ring its head
	h = (16, 4, 22); return Icon(fish((-2, 0, -10), 78, -22, (84, 178, 168), 246) + [lum(q) for a in np.arange(5) * 1.2566 + .3 for q in [slab([(np.sin(i * np.pi / 5) * (7 if i % 2 == 0 else 3) , np.cos(i * np.pi / 5) * (7 if i % 2 == 0 else 3)) for i in range(10)], 2.4, (255, 208, 70), .7, (24 + 23 * np.cos(a), 6 + 12 * np.sin(a), 21 + 7.5 * np.sin(a) * -1), h=.4)]] + [soft(lum(swept([(24 + 23 * np.cos(a), 6 + 12 * np.sin(a), 21 - 7.5 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 60)], [.35, .35], (255, 206, 80), 10, 160)))])
def s12():	# one discharge leaps from fish to fish to fish
	c = [(-28, 0, 33), (23, 0, 18), (-23, 0, -7), (24, 0, -32)]; q = [(240, 146, 84), (96, 150, 214), (176, 120, 226), (92, 190, 122)]
	return Icon(sum([fish(p, 42, 5, k, 250 if i % 2 == 0 else 118) for i, (p, k) in enumerate(zip(c, q))], []) + sum([bolt([(a[0] * .72, 12, a[2] - 2), (b[0] * .72, 12, b[2] + 2)], 2.0, fork=1, s=i + 3) for i, (a, b) in enumerate(zip(c[:-1], c[1:]))], []), [(p, 23, (255, 214, 50), .5) for p in c])
def s13():
	L = fish((0, 0, 0), 74, 0, (236, 214, 120), 250); E = [[(x * .8, 9, z * .35), (x * 1.3 + 3, 7, z * 1.6), (x * 1.6, 5, z * 2.8)] for x, z in ((-22, 11), (6, 14), (30, 11), (-20, -11), (8, -13), (30, -11))]; return Icon(L + sum([bolt(e, 1.35, s=i, fork=1) for i, e in enumerate(E)], []), [((0, 0, 0), 44, (255, 224, 50), .7)])
def s14():	# armour is no shelter: the current runs all over the horseshoe crab's plates
	L = flat(animal('HorseshoeCrab', 225, 0, 92, (0, 0, -6))); V = np.vstack([q.P for q in L]); cs, sn = np.cos(np.radians(36)), np.sin(np.radians(36)); K = cKDTree(V[:, :2]); R = np.random.RandomState(8); g = (255, 222, 70)
	def on(x, y): k = K.query((x, y), 14)[1]; q = V[k]; return A(x, y, q[:, 2].max() + 1.2)
	top = V[V[:, 2].argmax()]; c = V.mean(0); hit = on(*(top[:2] * .7 + c[:2] * .3)); o = bolt([tuple(hit + A(12, 0, 58)), tuple(hit + A(3, 0, 36)), tuple(hit + A(8, 0, 20)), tuple(hit)], 1.5, g, fork=0, s=3)
	for m, a in enumerate(np.linspace(0, 2 * np.pi, 9, endpoint=False) + .3):
		p = [hit]; e = a
		for st in range(5):
			e += R.uniform(-.45, .45); r = R.uniform(5.5, 8); q = p[-1][:2] + r * np.array([np.cos(e), np.sin(e)])
			if K.query(q)[0] > 2.5: break
			p.append(on(*q))
		if len(p) > 2: o += bolt([tuple(z) for z in p], .95, g, s=m + 10)
	return Icon(L + o, [(tuple(hit), 24, (255, 226, 60), .8, True), (tuple(c), 46, (255, 206, 60), .45)], pitch=-36)
def s15():	# a mantis shrimp's jointed arm swings its great club into a shell and cracks it
	a, b, c = A(-40, 0, -44), A(-42, 0, 4), A(-4, 3, 8); gr = lambda P: lerp((22, 112, 104), (70, 190, 150), ss(-.4, .5, noise(P * .10) + .02 * P[:, 0] + .8)); v = (c - b) / np.linalg.norm(c - b)
	cl = lambda P: lerp(lerp((250, 150, 60), (226, 60, 40), ss(12, 34, (P - b) @ v)), (255, 226, 170), ss(6, 13, P[:, 2] - c[2]) * .55)
	bl = lambda P: lerp((58, 84, 200), (110, 146, 240), ss(-6, 8, P[:, 2] - b[2]))
	F = [(tube([a, (a + b) / 2 + (-5, 0, 0), b + (0, 0, -6)], [6.5, 10.5, 7.5], n=70), gr), (ball(b, (9, 8.4, 9)), bl), (tube([b + v * 5, b + v * 18, c], [7.5, 9.5, 15], n=60), cl), (ball(c + (2, 0, -1), (17, 15, 18)), cl), (tube([c + (4, 5, -13), c + (-8, 7, -21), c + (-22, 5, -19)], [6, 3.8, .8], n=50), (255, 206, 120))]
	sg_ = lambda P: ss(.5, .1, np.abs(P[:, 2] + 6 + .05 * (P[:, 0] + 42) ** 2)) * (P[:, 0] < -28) + ss(.5, .1, np.abs((P - b) @ v - 12 - .04 * (P[:, 2] - 4) ** 2)) * (P[:, 0] > -40); pit = lambda P: ss(.36, .14, cells(P, 2.9, 5)[0] / 2.9); arm = mat(fuse(F, (-60, -18, -56), (24, 24, 34), 4, .5, lambda P, N: .5 * fbm(P * .13, 3) - .45 * pit(P) - .9 * sg_(P)), 'wet'); arm.C = arm.C * (1 + .16 * fbm(arm.P * .35, 3) - .30 * pit(arm.P) - .45 * sg_(arm.P))[:, None]; h = A(29, -4, 12); hit_ = A(14, 8, 10)
	crk = lambda P: ss(.075, .02, np.abs(noise(P * .085 + 11) + .4 * noise(P * .2))) * ss(36, 22, np.linalg.norm(P - hit_, axis=1)); rib = lambda P: np.cos(np.arctan2(P[:, 0] - h[0] + 4, P[:, 2] - h[2] + 34) * 24)
	sh = mat(solid(ball(h, (21, 15, 27)), h - (24, 18, 30), h + (24, 18, 30), lambda P, N: lerp(lerp((214, 170, 150), (252, 236, 218), .5 + .5 * rib(P)), (50, 30, 36), crk(P)), .55, lambda P, N: .7 * rib(P) - 1.8 * crk(P)), 'wet')
	return Icon([sh, arm, star4((15, 26, 16), 13)], [((15, 0, 14), 34, (255, 226, 120), .85)])


def s16():	# an empty, see-through moult
	g = lambda C, P: lerp((150, 210, 196), (236, 252, 246), np.clip((C @ A(.35, .5, .15)) / 190, 0, 1)); L = animal('Mantis', 240, 20, 78, (0, 0, 8), recolor=g); mat(L, 'smoke'); return Icon(L + [sand((0, -4, -34), 46, 20, 5)] + [pearl((x, 8, -31 + z), q) for x, z, q in ((8, 0, 4.4), (16, -1, 3.4), (1, -1.5, 3))] + [star4((9, 13, -26), 7)])
def s17():	# a mantis shrimp's face: two banded eyes on stalks, all one skin
	T = np.array([(255, 96, 86), (255, 170, 60), (250, 236, 90), (96, 220, 120), (70, 170, 250), (170, 110, 240)], float); E = [(A(s * 23, 6, 17), s) for s in (1, -1)]
	def eye_(c):
		def g(P): p = P - c; a, b, _ = cells(P, 2.6, 2); q = lerp((20, 110, 124), (110, 236, 226), ss(.05, .8, b - a)); k = np.clip((p[:, 2] + 5.4) / 10.8 * 6, 0, 5.99).astype(int); q = np.where((np.abs(p[:, 2]) < 5.4)[:, None], T[k], q); return lerp(q, (10, 14, 22), ss(6.6, 5.6, np.hypot(p[:, 0] * 1.25, p[:, 2])) * (p[:, 1] > 4))
		return g
	sk = lambda P: lerp(lerp((24, 122, 98), (92, 206, 140), ss(-.4, .5, fbm(P * .07, 3))), (240, 130, 60), ss(-20, -36, P[:, 2]) * .7); F = [(ball(c, (19, 17, 18)), eye_(c)) for c, _ in E] + [(tube([(s * 9, 0, -26), (s * 15, 2, -10), (s * 21, 4, 4)], [9, 7, 8], n=40), sk) for s in (1, -1)] + [(ball((0, 0, -32), (31, 20, 14)), sk)]
	F += [(tube([(s * 8, 10, -30), (s * 24, 14, -30), (s * 42, 8, -12), (s * 47, 2, 26)], [3.6, 2.6, 1.8, .7], n=70), (226, 84, 70)) for s in (1, -1)]
	return Icon([mat(fuse(F, (-50, -24, -50), (50, 28, 38), 2.2, .7), 'wet')] + [star4((c[0] - 8, 26, c[2] + 9), 7) for c, _ in E], pitch=-8)
def s18():	# a stone broken to sharp points, gripped by the arm that throws it
	R = np.random.RandomState(8); c = A(3, 0, 12); D = R.randn(34, 3); D /= np.linalg.norm(D, axis=1)[:, None]; H = R.uniform(.84, 1.0, 34) * 21; K = [A(np.cos(a), e, np.sin(a)) for a, e in zip(np.linspace(0, 2 * np.pi, 12)[:-1] + R.uniform(-.12, .12, 11), R.uniform(-.1, .45, 11))] + [A(np.cos(a) * .55, .8, np.sin(a) * .55) for a in (.5, 2.0, 3.4, 5.2)]; Z = R.uniform(30, 38, 15)
	def f(P):
		p = P - c; g = np.max(p @ D.T - H, 1)
		for i, k in enumerate(K):
			k = k / np.linalg.norm(k); u = np.cross(k, (0, .3, 1)); u /= np.linalg.norm(u); w = np.cross(k, u); h = p @ k; l = Z[i] - (5 if i > 10 else 0); o = np.max(np.stack([p @ (u * np.cos(z) + w * np.sin(z)) * q for z, q in zip(np.arange(5) * 2 * np.pi / 5 + i * 1.7, (1, 1.2, .9, 1.1, 1))]), 0); g = smin(g, np.maximum((o - .40 * (l - h)) * .92, -h), 1.2)
		return g
	col = lambda P, N: lerp(lerp((92, 94, 110), (170, 174, 188), ss(-.5, .6, fbm(P * .09, 3) + .5 * N[:, 2])), (236, 240, 246), ss(26, 35, np.linalg.norm(P - c, axis=1)) * .85); st = mat(solid(f, c - 42, c + 42, col, .6, lambda P, N: .5 * fbm(P * .16, 3)), 'matte')
	arm = tentacle([(-34, -6, -48), (-32, 4, -30), (-14, 24, -20), (12, 29, -8), (24, 22, 6), (16, 26, 18), (6, 25, 13)], [10, 9, 7.4, 5.8, 4.4, 3, 1.6], (226, 104, 52), (250, 214, 190), side=(.2, -.2, 1)); return Icon([st] + arm + [star4((-17, 30, 34), 9)])
def s19():	# eight arms and nothing else: they fan up out of the water, each curled round a stone to throw
	L, F = [], []; cols = [(230, 108, 54), (214, 92, 48), (238, 122, 62), (222, 100, 50)]
	for i, (x, y, lean, n, turn) in enumerate(((-22, 5, 56, 72, 1), (-15, -5, 34, 90, 1), (-7, 7, 20, 66, 1), (-5, -7, 9, 104, 1), (5, -7, -11, 99, -1), (8, 7, -22, 63, -1), (15, -5, -36, 87, -1), (22, 5, -58, 70, -1))):
		t = np.linspace(0, 1, 60); h = np.radians(90 + lean * (.35 + .9 * t) + turn * 330 * np.clip((t - .56) / .44, 0, 1) ** 1.5 - turn * 14 * np.sin(np.pi * np.clip(t / .6, 0, 1))); st = n / 60 * (1 - .52 * ss(.5, 1, t)); p = np.cumsum(np.stack([np.cos(h) * st, 0 * t, np.sin(h) * st], 1), 0) + A(x, y, -44); p[:, 1] += 5 * ss(.5, 1, t)
		c = p[42:].mean(0); L += tentacle([tuple(q) for q in p[::4]] + [tuple(p[-1])], [5.0, 4.5, 3.7, 2.8, 1.9, 1.2, .5], cols[i % 4], (252, 218, 196)); L.append(rock(tuple(c + A(0, -2.6, 0)), 4.4, i, (176, 178, 190), h=.4)); F += splash((x, y, -42), 4.2, s=i)
	return Icon(L + F, pitch=-14)
def s20():
	from icons_boons import sea, sunk, collar
	L = tentacle([(-32, 0, -52), (-32, 0, -38), (-31, 0, -20), (-34, 2, 4), (-20, 2, 25), (-2, 2, 27), (5, 2, 21)], [10.4, 10, 9, 7, 5, 3.4, 2.2], (226, 104, 52), (250, 214, 190)); t = np.linspace(0, 1, 30); C = lambda q: np.stack([4 + 25 * t, 0 * t, 26 + q + 40 * t * (1 - t) - (14 + q * .3) * t], 1)
	L = sunk(flat(L), -39); return Icon(L + sea(-38, 5, 32, 29, A(40, 144, 214), 6, ox=-31) + [collar(-32, 0, -38, 10.4, 2)] + [rock((36, 0, 8), 14, 2, (176, 178, 188), h=.55)] + [soft(lum(swept(C(q), [.1, .5, .7], (196, 234, 255), 10, 60)), lambda P: ss(0, 16, P[:, 0]) * .9) for q in (-5, 1, 7)], frame=L + [ballp((36, 0, 8), 15, (0, 0, 0), 12), ballp((-44, 0, -40), 14, (0, 0, 0), 12)], pitch=-20)
def s21():	# stronger venom: a heavy drop, dark with poison, with death sunk in it
	pr = [(0, -34), (10, -32.6), (19, -28), (25, -20), (26, -11), (22.4, 0), (15.6, 11), (9, 22), (4.6, 32), (1.9, 42), (.7, 50), (0, 52)]; pr = spline([(r, 0, z) for r, z in pr], 160)[:, [0, 2]]; pr[:, 0] = np.maximum(pr[:, 0], 0); o = np.argsort(pr[:, 1]); rad = lambda z: np.interp(z, pr[o, 1], pr[o, 0])
	def venom(P, u, v):	# clear and bright at the skin, black-green in the middle, streaked where it swirls, light gathered at the foot
		e = np.abs(P[:, 0]) / np.maximum(rad(P[:, 2]), .5); X = P * (.055, .055, .040); X = X + .55 * np.stack([noise(X * 1.3 + 3), 0 * e, noise(X * 1.3 + 9)], 1); w = noise(X * 1.6); f = ss(.30, .0, np.abs(w)) * .42
		c = lerp((12, 84, 14), (88, 220, 30), ss(.25, .95, e) * .8 + .25 * ss(5, 40, P[:, 2])); c = lerp(c, (150, 246, 60), f * (1 - .5 * e)); return lerp(c, (214, 255, 120), .85 * ss(1, .25, np.hypot((P[:, 0] - 7) / 15, (P[:, 2] + 27) / 6)) + .55 * ss(.90, 1., e) * ss(38, 20, P[:, 2]))
	E = lambda c, r: ball(c, r); q = 15.5; m = lambda P: np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)
	def bone(P):
		M = m(P); d = smin(E((0, 0, .36 * q), (.80 * q, .72 * q, .70 * q))(P), E((0, .16 * q, -.34 * q), (.42 * q, .44 * q, .40 * q))(P), .16 * q); d = smin(d, E((.48 * q, .34 * q, -.10 * q), (.24 * q, .24 * q, .13 * q))(M), .12 * q); d = smin(d, E((.30 * q, .60 * q, .42 * q), (.30 * q, .12 * q, .09 * q))(M), .10 * q); d = smin(d, E((0, .24 * q, -.74 * q), (.36 * q, .36 * q, .20 * q))(P), .08 * q)
		cut = lambda d, h, k: -smin(-d, h, k); d = cut(d, E((.32 * q, .66 * q, .16 * q), (.215 * q, .42 * q, .20 * q))(M), .05 * q); d = cut(d, E((.05 * q, .66 * q, -.17 * q), (.075 * q, .30 * q, .13 * q))(M), .03 * q); return d + .22 * ss(.7, 1., np.cos(P[:, 0] / q * 40)) * ss(.16, .10, np.abs(P[:, 2] / q + .56)) * (P[:, 1] > 0) + .5 * ss(.035, .0, np.abs(P[:, 2] / q + .56)) * (P[:, 1] > 0)
	def bc(P, N): M = m(P); h = np.maximum(ss(.27, .15, np.hypot(M[:, 0] / q - .32, P[:, 2] / q - .16)) * ss(.62, .50, P[:, 1] / q), ss(.16, .09, np.hypot(M[:, 0] / q, (P[:, 2] / q + .17) * .8)) * ss(.58, .46, P[:, 1] / q)); c = lerp((104, 176, 54), (226, 255, 172), ss(-.8, .75, P[:, 2] / q + .5 * N[:, 1]) + .12 * fbm(P * .3, 3)); return lerp(c, (6, 40, 8), h * .95)
	sk = tr([mat(solid(bone, (-q, -q, -1.2 * q), (q, q, 1.25 * q), bc, .42), 'matte')], at=(0, 22, -10)); R = np.random.RandomState(5)
	shine = [soft(lum(swept([(x * (rad(z) - .4), np.sqrt(max(0, 1 - x * x)) * rad(z) + 8, z) for z in np.linspace(z0, z1, 26)], [.1, w, w, .1], (244, 255, 232), 8, 70)), lambda P: 0 * P[:, 0] + .8) for x, z0, z1, w in ((-.80, 14, -17, 1.0), (-.62, 18, 5, .42), (.84, -8, -20, .4), (-.45, 38, 24, .4))]
	b = [(x * rad(z), np.sqrt(max(0, 1 - x * x)) * rad(z) + 4, z, e) for x, z, e in ((-.86, -21, .9), (.72, 3, .8), (.86, -5, .5), (.66, 9, .45), (-.3, 17, .8), (.25, 13, .5), (.1, 24, .55), (-.55, -28, .6), (.35, -30, .7), (.9, -13, .8), (-.1, 31, .4))]
	return Icon([mat(lathe([tuple(p) for p in pr], venom, 160), 'matte')] + sk + shine + [beads(b, (206, 255, 130), 'liq', 16)], [((0, 0, -10), 38, (90, 230, 50), .5)], margin=.42)
def s22():	# poison that lasts: an hourglass of venom, letting it through one drop at a time
	g, gd, BR = A(124, 248, 30), A(28, 140, 8), A(226, 168, 62); prof = [(20.5, 35), (21.6, 31), (21.8, 26), (20.4, 20), (16.4, 13.5), (10.4, 8), (5, 4), (2.3, 1.4), (1.9, 0), (2.3, -1.4), (5, -4), (10.4, -8), (16.4, -13.5), (20.4, -20), (21.8, -26), (21.6, -31), (20.5, -35)]
	pr = spline([(r, 0, z) for r, z in prof], 160)[:, [0, 2]]; rad = lambda z: np.interp(z, pr[::-1, 1], pr[::-1, 0]); wood = lambda P, u, v: lerp((70, 34, 26), (142, 78, 48), .5 + .5 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 3 + P[:, 0] * .5 + 3 * noise(P * (.08, .08, .6)))) * (1 + .2 * noise(P * (.4, .4, 2.)))[:, None]
	L = []
	for k in (1, -1):
		cap = [(0, 35.4), (22.5, 35.4), (24, 36), (24.4, 37), (23.6, 38), (27, 38.4), (29.6, 39.6), (30.4, 41.4), (29.8, 43.2), (27.6, 44.2), (26.4, 45.4), (24, 46), (0, 46)]; q = mat(lathe(cap, wood, 140), 'wet'); r = np.hypot(q.P[:, 0], q.P[:, 1]); q.C = np.where(((q.P[:, 2] < 38.2) & (r > 20))[:, None], BR, q.C); L += tr([q], (1, 1, k)) + [mat(tr([ring(30.3, .55, BR, (0, 0, 0), n=160)], rx=90, at=(0, 0, k * 41.4))[0], 'metal')]
		L += [mat(ballp((27.6 * np.cos(a), 27.6 * np.sin(a), k * 44.3), .8, BR, 12), 'metal') for a in np.linspace(0, 2 * np.pi, 36, endpoint=False)] + [mat(tr([ring(21.6, .8, BR, (0, 0, 0), n=140)], rx=90, at=(0, 0, k * 34.6))[0], 'metal')]
	hp = [(2.3, -36), (2.5, -34), (1.5, -32.6), (2.2, -31), (2.2, -30), (1.2, -28.6), (1.5, -24), (2.1, -15), (1.9, -9), (1.2, -3.4), (1.2, -2.6), (2.3, -1.4), (2.6, 0)]; hp = hp + [(r, -z) for r, z in hp[-2::-1]]
	for a in np.radians((28, 152, 208, 332)):	# slim turned posts
		x, y = 26 * np.cos(a), 26 * np.sin(a); L += [mat(lathe([tuple(p) for p in spline([(r, 0, z) for r, z in hp], 200)[:, [0, 2]]], wood, 30, at=(x, y, 0)), 'wet')] + [mat(tr([ring(R, .42, BR, (0, 0, 0), n=40)], rx=90, at=(x, y, z))[0], 'metal') for z, R in ((-30.5, 2.2), (-3, 1.3), (3, 1.3), (30.5, 2.2))] + [mat(lathe([(0, -1.4), (2.6, -1.4), (3.1, 0), (2.6, 1.4), (0, 1.4)], BR, 30, at=(x, y, z)), 'metal') for z in (-37, 37)]
	top = np.linspace(20, 1.2, 60); lv = -19.; bot = np.linspace(-34.4, lv, 40); vc = lambda P, u, v: lerp(lerp(gd, g, ss(-.9, .5, noise(P * (.10, .10, .16)) + .5 * noise(P * .3 + 4))), (226, 255, 150), ss(.09, .0, np.abs(noise(P * (.13, .13, .10) + 8))) * .55)
	A1 = [(0, 18.4)] + [(rad(19.6) * f, 18.4 + 1.3 * f ** 5) for f in (.2, .4, .6, .8, .92)] + [(rad(z) - .7, z) for z in top] + [(0, 1)]; A2 = [(0, -34.8)] + [(rad(z) - .7, z) for z in bot] + [(rad(lv) * f - .7 * f, lv + .55 * np.cos(f * 21) * (1 - f) - .5 * (1 - f)) for f in np.linspace(.97, 0, 50)]
	up = mat(lathe(A1, lambda P, u, v: lerp(vc(P, u, v) * 1.12, lerp(gd, g, .85) * .98, ss(13, 1, P[:, 2])).clip(0, 255), 120), 'dull'); N = up.normals(); N = np.where((N[:, 2] < 0)[:, None], N * (1, 1, -.35), N); N = lerp(N, A(0, .85, .53), ss(16, 1, up.P[:, 2])); up.Nn = N / np.linalg.norm(N, axis=1)[:, None]	# lit like the pool below, so the venom is one colour all the way down
	L += [up, mat(lathe(A2, vc, 120), 'wet')] + stream([(0, 0, 3.2), (0, 0, -8), (0, 0, lv + 1)], 1.0, lerp(gd, g, .60), 3, whole=.38, wob=.5, spread=.05, thin=.9, m='fluid')
	R = np.random.RandomState(4); B = [(x * (rad(z) - 1.5), np.sqrt(max(0, 1 - x * x)) * (rad(z) - .6), z, e) for x, z, e in [(R.uniform(-.75, .75), z, R.uniform(.35, 1.0)) for z in np.r_[R.uniform(8, 17.5, 11), R.uniform(-33, -21, 14)]]]; L.append(beads(B, (206, 255, 130), 'liq', 16)); L.append(beads([((rad(z) - 1.6) * np.cos(h) * f, (rad(z) - 1.6) * np.sin(h) * f, z + .5, R.uniform(.3, .75)) for z, h, f in [(q, R.uniform(0, 6.28), R.uniform(.86, .97)) for q in [lv] * 34 + [19.2] * 34]], (228, 255, 170), 'liq', 12))
	gl = mat(lathe([tuple(p) for p in pr], lambda P, u, v: lerp((214, 244, 250), (104, 232, 20), np.maximum(ss(19.6, 18.8, P[:, 2]) * ss(-1, 2, P[:, 2]), ss(lv + .4, lv - .4, P[:, 2]))), 150, True), 'glass'); shine = [soft(lum(swept([(-np.sin(b) * (rad(z) + .25), np.cos(b) * (rad(z) + .25), z) for z in np.linspace(z0, z1, 24)], [.1, w, w, .1], (236, 252, 255), 8, 60)), lambda P: 0 * P[:, 0] + .75) for z0, z1, b, w in ((30, 12, .95, .75), (28, 17, .74, .3), (-14, -31, .95, .75), (-19, -29, .74, .3))]
	return Icon(L + [gl] + shine + [wisp([(-3, 6, 20), (3, 6, 24), (-2, 6, 28), (2, 6, 33)], [3, 5, 5, 3], (180, 246, 110), 2, .55)], [((0, 0, -27), 27, (110, 230, 50), .6), ((0, 0, 14), 24, (110, 230, 50), .4)], pitch=-13)
def s23(): return Icon([sand((0, 0, -26), 48, 24, 7), rock((-26, -4, -22), 10, 3)] + coral((-26, -4, -20), 3, 62, (236, 104, 92), n=3) + coral((27, -6, -22), 5, 50, (176, 110, 226), (240, 216, 255), n=2) + [pearl((2, 8, -8), 16)] + coin((27, 16, -19.5), 6, rx=-55) + coin((-21, 19, -20), 5, rx=-60), pitch=-16)
def s24():
	a = np.radians(np.linspace(200, 340, 7)); L = []; J = lambda t: A(52 * np.cos(t), 16 * np.sin(t) * -.5, 24 + 46 * np.sin(t)); T = np.linspace(np.radians(192), np.radians(348), 30); C = np.array([J(t) for t in T]); g = [(tube(C, [5] + [9.5] * 6 + [5], n=140), lambda P: lerp(lerp((150, 44, 66), (240, 122, 130), ss(-.5, .6, fbm(P * .08, 2) + .2)), (150, 26, 52), ss(.05, .015, np.abs(noise(P * .17 + 3))) * .6))]
	for t in a: g.append((ball(J(t) + (0, 3, 5.5), (7.4, 7, 6)), (240, 130, 136)))
	L.append(mat(fuse(g, C.min(0) - 13, C.max(0) + (13, 14, 16), 4, .75), 'wet'))
	for i, t in enumerate(a):
		H = 36 - 5 * abs(i - 3) ; w = 7.2 - .5 * abs(i - 3); o = [(-w, -4), (-w * .92, 2)] + [(-w * (1 - q) ** .85 * .92 - (.55 if k % 2 else 0), 2 + (H - 2) * q) for k, q in enumerate(np.linspace(.05, .95, 17))] + [(0, H)] + [(w * (1 - q) ** .85 * .92 + (.55 if k % 2 else 0), 2 + (H - 2) * q) for k, q in list(enumerate(np.linspace(.05, .95, 17)))[::-1]] + [(w * .92, 2), (w, -4)]
		L += tr([mat(slab(o, 2.4, lambda P, N: lerp(lerp((236, 176, 164), (255, 253, 246), ss(5, 12, P[:, 2])), (206, 20, 34), ss(H * .60, H * .80, P[:, 2] + 1.6 * np.sin(P[:, 0] * 1.4))), .8, h=.45, puff=.5), 'wet')], tilt=(i - 3) * -7, at=J(t) + (0, 3, 6))
	return Icon(L + [], pitch=-6)
def tooth(h, at, tilt=0, rz=0, rx=0):
	"""A shark's tooth, point up before the turn: a flat blade with sawn edges, its neck and a forked root"""
	n = 11; e = [(.40 * (1 - q) ** .80 + (.034 if k % 2 else 0), .02 + .98 * q) for k, q in enumerate(np.linspace(0, .97, 2 * n))]; o = [(x * h, z * h) for x, z in e] + [(0, h)] + [(-x * h, z * h) for x, z in e[::-1]] + [(x * h, z * h) for x, z in ((-.46, -.04), (-.47, -.16), (-.36, -.27), (-.20, -.22), (0, -.10), (.20, -.22), (.36, -.27), (.47, -.16), (.46, -.04))]
	def col(P, N): z = P[:, 2] / h + .05 * np.cos(P[:, 0] / h * 7); r = .10 * fbm(P * (3. / h), 3); return lerp(lerp((158, 122, 84), (206, 176, 132), .5 + 3 * r), lerp((226, 212, 184), (255, 254, 250), ss(.02, .55, z) + r + .10 * np.sin(P[:, 0] / h * 34) * ss(.6, .1, z)), ss(-.03, .05, z))
	dome = lambda P: smax(sdpoly(P[:, [0, 2]], np.array(o)), np.abs(P[:, 1]) - h * (.03 + .13 * np.sqrt(np.clip(1 - (P[:, 0] / (.50 * h * np.clip(1.06 - P[:, 2] / h, .06, 1.1))) ** 2, 0, 1)) * np.clip(1.08 - P[:, 2] / h, .1, 1) ** .6), .025 * h)
	return tr([mat(solid(dome, (-.56 * h, -.3 * h, -.36 * h), (.56 * h, .3 * h, 1.08 * h), col, max(h * .018, .16)), 'wet')], tilt=tilt, rz=rz, rx=rx, at=at)


def s25():	# a mouthful of teeth, flung out in a widening spray that comes at the viewer
	R = np.random.RandomState(3); S = flat(animal('Thresher', 214, 40, 96, (-14, 0, 18), recolor=lambda C, P: np.clip(C * 1.55 + 22, 0, 255))); P = np.vstack([q.P for q in S]); tip = P[(P[:, 0] - P[:, 2] * .6 - 60 * (P[:, 1] < np.median(P[:, 1]))).argmax()]; m = tip + A(-2, 2, -1); L = []; B = []
	for a, f, h in ((-8, 13, 8), (-44, 12, 8.5), (-84, 14, 8), (8, 30, 13), (-26, 29, 14), (-62, 29, 14), (-98, 31, 13), (-8, 51, 19), (-44, 50, 21), (-80, 51, 19)):
		t = np.radians(a); d = A(np.cos(t), .25, np.sin(t)); L += tooth(h, m + d * f, a - 90, R.uniform(-28, 28)); s_ = A(-d[2], 0, d[0]); B += [(*(m + d * (f - h * .35 - u * f * .30) + s_ * R.randn() * h * .12), R.uniform(.2, .55) * (1 - .5 * u), 1.6, d) for u in R.uniform(0, 1, 8)]
	return Icon(S + L + [beads(B, (196, 230, 250), 'liq', 12)])
def s26():	# sharks feel the faint current of living things: it crackles from a far fish into the lit pores of the snout
	R = np.random.RandomState(4); b = (110, 214, 255); S = flat(animal('Thresher', 222, 16, 104, (-8, 0, 16), recolor=lambda C, P: np.clip(C * 1.55 + 22, 0, 255))); P = np.vstack([q.P for q in S]); tip = P[P[:, 0].argmax()]; H = P[(P[:, 0] > tip[0] - 9.5) & (np.abs(P[:, 2] - tip[2]) < 9)]; pores = []
	for _ in range(400):	# the pores lie on the side of the head turned to us
		p = H[R.randint(len(H))]; k = H[np.hypot(H[:, 0] - p[0], H[:, 2] - p[2]) < 1.2]; p = A(p[0], k[:, 1].max() + .3, p[2])
		if len(pores) < 16 and all(np.hypot(p[0] - q[0], p[2] - q[2]) > 1.5 for q in pores): pores.append(p)
	F = A(37, 0, -42); f = fish(tuple(F), 36, 0, (250, 176, 70), 118); dots = lum([ballp(p, R.uniform(.26, .42), (190, 240, 255), 10) for p in pores]); o = []
	for i, (a, m, e, w) in enumerate((((-11, 8, 5), -9, (-7, -3), .7), ((-3, 8, 8), 0, (-3.5, -2), 1.0), ((5, 8, 8), 9, (-.5, -.5), .7))): p = F + A(*a); q = tip + A(e[0], 6, e[1]); o += bolt([tuple(p), tuple(p * .67 + q * .33 + A(m, 0, 0) * .8), tuple(p * .33 + q * .67 + A(m, 0, 0) * .8), tuple(q)], w, b, s=i + 2)
	return Icon(S + f + [dots] + o, [(tuple(tip + A(-5, 0, 0)), 15, (70, 200, 255), .3, True), (tuple(F), 22, (70, 200, 255), .6)])
def s27(): return Icon(animal('Humpback', 246, 12, 86, (4, 0, -12), recolor=lambda C, P: np.clip(C * 1.35 + 12, 0, 255)) + [note((-30, 4, 18), 22), note((-8, 4, 28), 26, (255, 220, 110), True), note((20, 4, 32), 18)] + arcs((26, 2, -6), (21, 27), (150, 220, 255), 1, -28, 28), [((-8, 0, 32), 24, (255, 214, 90), .4), ((-28, 0, 24), 18, (100, 210, 255), .4)])
def s28(): return Icon([plate((0, 0, -10), 48, 40, (62, 178, 240), (12, 62, 140), rings=4)] + animal('Humpback', 226, 8, 66, (0, 0, 4), recolor=lambda C, P: np.clip(C * 1.35 + 12, 0, 255)) , [((0, 0, -8), 50, (60, 180, 255), .5)], pitch=-32)
def s29(): return Icon(animal('Humpback', 236, 14, 78, (-4, 0, 14)) + animal('Humpback', 236, 14, 42, (20, 12, -24), lod=0) + [note((-22, 6, -18), 17, (255, 220, 110)), note((-34, 6, -4), 13, (255, 220, 110))], [((-26, 0, -12), 18, (255, 214, 90), .5)])
def s30():
	g = (132, 214, 36); hole = lambda P: ss(.32, .22, cells(P, 7, 3)[0] / 7); R = np.random.RandomState(6); fz = [(36 * q * np.cos(a), 25 * q * np.sin(a), -15.6, e) for a, q, e in zip(R.uniform(0, 6.28, 150), .74 + .20 * R.rand(150), R.uniform(.25, .95, 150))]
	L = [rock((0, 0, -24), (46, 34, 10), 3, (140, 136, 146), (80, 76, 90)), plate((0, 0, -16.4), 39, 28, (150, 232, 46), (74, 150, 18), rings=2)] + animal('Crab', 200, 0, 56, (0, 3, -3), rx=0, recolor=lambda C, P: lerp(C, (54, 70, 14), hole(P) * .95))
	return Icon(L + [beads(fz, (214, 250, 130), 'liq', 12)] + [wisp([(x, -10 + k, -10), (x + 5, -10 + k, 8), (x - 4, -10 + k, 24), (x + 5, -10 + k, 44)], [4, 7, 8, 10], (178, 244, 96), k, 1.15) for k, x in enumerate((-27, -2, 25))], [((0, 0, -16), 44, (140, 240, 40), .35)], pitch=-26)
def s31():
	V = [q for q in animal('AcidVent', 215, 0, 46, (0, 0, -24), lod=0, stand=True)]; B = [(0, -4, 2, 8), (-4, -4, 12, 11), (7, -4, 16, 11), (-15, -4, 23, 13), (2, -4, 27, 15), (19, -4, 25, 12), (-24, -4, 33, 9), (-6, -4, 38, 12), (13, -4, 39, 11), (28, -4, 34, 8)]; return Icon([smoke(B, (206, 178, 132), 2, 'dull')] + V + fish((31, 6, -8), 36, 0, (110, 170, 230), 118), pitch=-12)
def s32():
	import vent; k = dict(c1=(120, 200, 236)); C = [((170, 226, 250), (-15, 6, -4), (-.8, .2, .6), 20), ((250, 206, 110), (-22, 8, -20), (-.7, .3, .7), 15), ((196, 150, 250), (12, 6, 2), (.75, .2, .7), 22), ((140, 236, 190), (24, 8, -18), (.7, .3, .7), 16), ((250, 170, 210), (1, 4, 22), (.1, .1, 1), 20)]
	L = animal('AcidVent', 215, 0, 78, (0, 0, -8), lod=0, stand=True)
	V = cKDTree(np.vstack([q.P for q in L]))
	for c, p, d, l in C:
		p = V.data[V.query(p)[1]]	# rooted in the rock
		d = A(*d) / np.linalg.norm(d)
		for j, (e, z) in enumerate(((0, 1), (.35, .7), (-.35, .6))): q = d + A(-d[2], 0, d[0]) * e; q /= np.linalg.norm(q); g = vent.crystal(A(*p) - q * 3, q, l * z, l * z * .19, j, dict(c1=c)); L.append(mat(g, 'gem'))
	return Icon(L + [star4((2, 12, 40), 9), star4((26, 14, 18), 7)], [((0, 0, 30), 18, (250, 180, 230), .4), ((20, 0, 12), 18, (200, 160, 255), .4), ((-24, 0, 4), 18, (160, 226, 255), .4)])


S = {k: globals()[f's{k}'] for k in range(3, 33)}
