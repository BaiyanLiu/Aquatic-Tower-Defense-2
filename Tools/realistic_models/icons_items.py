"""The item icons, by item type (TD::ItemKind), and the three item slots"""
from iconkit import *
from scipy import ndimage as nd
import vent
def lace(col, col2, k=30, w=.12, s=0): return lambda P, u, v: lerp(col, col2, ss(-w, w, np.sin(u * k * 6.28 + 2 * noise(P * .12 + s)) * .6 + .5 * noise(P * .22 + s)))
def bail(at, col=GOLD): return [mat(ring(3.4, .9, col, at, n=40), 'metal')]
def necklace(at, w=30, h=26): x, y, z = at; return chain([(x - w, y, z + h), (x - w * .55, y, z + h * .55), (x, y, z), (x + w * .55, y, z + h * .55), (x + w, y, z + h)], 2.4, .7)
def barnacle(at, r, d=(0, 1, 0), s=0):
	d = A(*d) / np.linalg.norm(d); q = lathe([(r, 0), (r * .8, r * .55), (r * .52, r * 1.05), (r * .44, r * 1.08), (r * .36, r * .8), (r * .3, r * .35), (0, r * .3)], lambda P, u, v: lerp(lerp((206, 200, 190), (252, 248, 238), .5 + .5 * np.cos(v * 6.28 * 9)), (60, 48, 46), ss(.80, .95, u)), 60); a = np.arctan2(q.P[:, 1], q.P[:, 0]); q.P[:, :2] *= (1 + .10 * np.cos(9 * a))[:, None]; e = np.cross(d, (1, .1, .05)); e /= np.linalg.norm(e); q.P = q.P @ np.array([np.cross(e, d), e, d]) + A(*at); return outward(q)
def crystals(at, C, n, s, r=10, l=(8, 18), k=.17):
	R = np.random.RandomState(s); o = []
	for i in range(n): a = R.uniform(0, 6.28); d = A(np.cos(a) * .55, np.sin(a) * .35, 1); d /= np.linalg.norm(d); H = R.uniform(*l); o.append(mat(vent.crystal(A(*at) + (np.cos(a) * r, np.sin(a) * r * .6, -2), d, H, H * k, i, dict(c1=C)), 'gem'))
	return o
def curl(pts, r): return stream(pts, max(r) * .55, (120, 204, 246), 3, whole=.86, wob=.25, thin=.6)


def cowrie(col, m, lip=(255, 250, 236), blade=False):
	"""One skin: the toothed slit and, for the sharpened one, the filed edge are part of the shell"""
	E = ball((0, 0, 0), (40, 24, 26)); mid = lambda P: P[:, 2] + 12 - 6 * (P[:, 0] / 40) * np.abs(P[:, 0] / 40); fr = lambda P: ss(6, 12, P[:, 1]) * ss(37, 32, np.abs(P[:, 0])); tooth = lambda P: (.5 + .5 * np.cos(P[:, 0] * 1.35)) * ss(8.5, 6, np.abs(mid(P))) * ss(1.4, 3, np.abs(mid(P))) * fr(P); slit = lambda P: ss(2.4, .6, np.abs(mid(P))) * fr(P); up = lambda P: ss(-4, 8, P[:, 2])
	edge = lambda P: smax(ball((0, 0, 1), (46, 40, 34))(P), np.abs(P[:, 1]) - np.interp(np.hypot(P[:, 0] / 46, (P[:, 2] - 1) / 34), [0, .7, 1], [9, 5, .3]), 1)
	f = (lambda P: smin(E(P), np.maximum(edge(P), 2 - P[:, 2]), 4)) if blade else E
	def cl(P, N):
		c = col(P, N); c = lerp(c, lip, np.clip(tooth(P) + .45 * ss(10, 7, np.abs(mid(P))) * fr(P), 0, 1)); c = lerp(c, np.asarray(lip) * .30, slit(P)); return lerp(c, lerp((176, 192, 210), (246, 250, 255), ss(4, 9, P[:, 2] * 0 + E(P))), ss(1.2, 3.2, E(P))) if blade else c
	return [mat(solid(f, (-50, -28, -28), (50, 29, 38), cl, .55, lambda P, N: 1.5 * tooth(P) - 2.6 * slit(P)), m)]
def i1():
	def col(P, N): a, b, w = cells(P, 11, 4); c = lerp((232, 158, 76), (250, 206, 132), ss(-10, 14, P[:, 2] + 5 * noise(P * .1))); c = lerp(c, (112, 54, 24), ss(4.2, 3.0, a) * (w > .35) * ss(-6, 2, P[:, 2])); return lerp(c, (255, 244, 222), ss(-6, -12, P[:, 2] - .10 * P[:, 0]))
	L = cowrie(col, 'wet', blade=True)
	return Icon(tr(L, tilt=16) + [star4((2, 12, 40), 12)])
def i2():	# a faster attack: the whelk spins like a top, thin streaks of current wound round its coils
	L = tr(spiral(knob=.12, canal=.8, col=lace((196, 128, 76), (252, 232, 200), 9))); P = np.vstack([q.P for q in L]); z0, z1 = P[:, 2].min(), P[:, 2].max(); hz = np.linspace(z0, z1, 40); B = [P[np.abs(P[:, 2] - z) < (z1 - z0) / 30][:, :2] for z in hz]; g = lambda v: nd.gaussian_filter1d(np.array(v), 2.5, axis=0); hc = g([(b.max(0) + b.min(0)) / 2 for b in B]); hr = g([np.ptp(b, axis=0) / 2 for b in B]); o = []	# (the shell's middle and half width at each height)
	for f, ph, sp, w, k in ((.13, 215, 270, .55, 4), (.19, 30, 235, .30, 6), (.31, 190, 290, .60, 4), (.37, 10, 220, .28, 6), (.50, 205, 280, .50, 3.5), (.56, 40, 220, .25, 5), (.68, 200, 270, .38, 3), (.82, 210, 260, .28, 2.5)):
		t = np.linspace(0, 1, 70); a = np.radians(ph + sp * t); z = z0 + (z1 - z0) * (f + .07 * t); X, Y, rx, ry = [np.interp(z, hz, h) for h in (*hc.T, *hr.T)]; o.append(soft(lum(swept([tuple(p) for p in np.stack([X + (rx + k) * np.cos(a), Y + (ry + k) * np.sin(a), z], 1)], [.05, w * .5, w, w, .1], (206, 240, 255), 10, 200)), lambda P: 0 * P[:, 0] + .85))
	return Icon(tr(L + o, tilt=-16), [((0, 0, 4), 36, (90, 200, 255), .3)], pitch=-18)
def i3():
	L = [rock((0, 0, 0), (42, 16, 27), 5, (164, 164, 160), (104, 106, 110), .8, .7)]; f = ball((0, 0, 0), (42, 16, 27)); P = [(-24, 9, 7), (-6, 12, 9), (13, 6, 8), (27, 7, 5), (-15, -9, 7), (3, -7, 8.5), (20, -10, 6), (-31, -4, 5), (-14, 19, 4.6), (4, 21, 4.4), (-3, 1, 4), (31, -5, 4.2), (9, -19, 5)]
	for x, z, r in P: p, n = hit(f, (x, 0, z), (0, 1, 0), 40); L.append(barnacle(p + n * -.5, r, n * (1, 1.6, 1)))
	return Icon(L + [kelp([(35, 8, 2), (43, 8, 14), (38, 8, 25), (45, 8, 38)], 4), kelp([(32, 9, 2), (33, 9, 14), (28, 9, 26)], 3.4)])
def i4():	# every blow spreads like a ripple: the fan comes down edge first, and the ring it throws up washes over the fish all round
	c = A(0, 0, -20); S = tr(scallop((240, 90, 128), (255, 206, 210), ribs=19, band=(255, 238, 240)), .92, tilt=180, rx=0, at=(0, 0, 23)); na, nr = 720, 260; r, a = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 2 * np.pi, na, endpoint=False), indexing='ij'); R = 54 * r; hgt = 3.4 * np.cos(R * .50 - 1.2) * np.exp(-R / 34) * ss(0, 5, R) * ss(1, .8, r) + .35 * noise(np.stack([R.ravel() * np.cos(a.ravel()) * .16, R.ravel() * np.sin(a.ravel()) * .16, 0 * R.ravel()], 1)).reshape(R.shape)
	def sea(P, u, v): h = P[:, 2] - c[2]; d = np.hypot(P[:, 0], P[:, 1]); q = lerp((22, 96, 170), (92, 194, 236), ss(-1.8, 2.2, h)); return lerp(q, (240, 252, 255), np.maximum(ss(2.3, 3.3, h * (1 + d / 24) + 1.0 * noise(P * .6) + .5 * noise(P * 1.5)), .7 * ss(.07, .0, np.abs(noise(np.stack([d * .55, np.arctan2(P[:, 1], P[:, 0]) * 3.2, 0 * d], 1)))) * ss(-1, 1, h)) * .9 * ss(52, 40, d))
	w = loft(np.stack([R * np.cos(a), R * np.sin(a) * .92, c[2] + hgt], -1), sea, False); w.I = w.I if w.normals()[:, 2].mean() > 0 else w.I[:, ::-1].copy(); w.a = ss(1, .72, np.hypot(w.P[:, 0], w.P[:, 1] / .92) / 54); w.soft = True; F = []
	for x, y, z, t, col, v in ((-35, 20, 2, 24, (246, 150, 74), 118), (35, 18, 2, -24, (110, 190, 110), 250), (-42, -14, 4, 20, (150, 110, 224), 118), (43, -15, 4, -20, (240, 204, 90), 250)): F += fish((x, y, c[2] + z), 23, t, col, v)
	Q = np.random.RandomState(4); B = [(7 + 5 * q) * np.array([np.cos(z), np.sin(z) * .8, 0]) + A(0, 0, c[2] + 2 + 13 * h * (1 - q * .4)) for z, q, h in zip(Q.uniform(0, 6.28, 46), Q.uniform(0, 2.2, 46), Q.uniform(0, 1, 46))]
	return Icon(S + F + [mat(w, 'wet'), beads([(*p, Q.uniform(.3, .95)) for p in B], (214, 240, 255), 'liq', 14)], pitch=-30)
def i5():	# a war hammer: a heavy whorled shell lashed across a wooden haft
	a, b = A(-30, 0, -48), A(14, 0, 26); u = (b - a) / np.linalg.norm(b - a); w = A(-u[2], 0, u[0]); c = a + (b - a) * .80
	H = mat(solid(tube([a, (a + b) / 2, b], [4.6, 3.9, 4.4], n=60), (-40, -8, -56), (24, 8, 34), lambda P, N: lerp(WOOD2, WOOD, .5 + .6 * noise(P * (.5, .5, .12))), .6), 'matte'); S = tr(spiral(turns=5, H=52, W=9, r=21, g=.085, knob=.30, knobs=7, flare=1.0, col=lace((178, 104, 58), (250, 228, 192), 8)), 1.0, tilt=57, at=c - w * 14 + (0, 3, 0))
	grip = [rope([a + u * (8 + 16 * x / 38) + w * 4.9 * np.cos(x) + (0, 4.9 * np.sin(x), 0) for x in np.linspace(0, 38, 260)], 1.2), rope([c - u * (20 + 9 * x / 25) + w * 5.0 * np.cos(x) + (0, 5.0 * np.sin(x), 0) for x in np.linspace(0, 25, 180)], 1.5)]
	return Icon([H] + S + grip)
def i6():
	o = smooth([(-46, 5), (-20, 8.5), (18, 9), (44, 7), (48, 0), (47, -8), (30, -11), (-30, -12), (-49, -9), (-50, 0)], 140); cv = lambda P: P[:, 2] + 5.6 - 1.4 * (P[:, 0] / 48) ** 2; shell = lambda P: lerp(lerp((196, 164, 96), (120, 104, 58), .5 + .5 * np.sin(P[:, 0] * .30 - .5 * P[:, 2] + 1.5 * noise(P * .05))), (244, 236, 214), ss(-20, -44, P[:, 0]) * .8)
	L = [mat(slab(o, 9, lambda P, N: lerp(shell(P) * (1 - .30 * ss(.55, .98, np.sin(np.hypot(P[:, 0] + 26, (P[:, 2] - 6) * 2.4) * 1.5 + 1.2 * noise(P * .12))))[:, None], lerp((168, 184, 204), (248, 251, 255), ss(0, -5, cv(P))), ss(.6, -.6, cv(P))), 3.5, h=.45, puff=.8, disp=lambda P, N: -3.6 * ss(3, -5, cv(P)) * np.abs(N[:, 1])), 'wet')]	# the ground edge is the same shell, worn thin
	return Icon(tr(L, tilt=38) + [star4((26, 10, 10), 13), star4((-22, 10, -26), 8)])
def i7():	# an empty nautilus shell plated in riveted iron
	T, g, W_, r = 2.6, .172, 21, 13.2; n = int(T * 60); th = np.linspace(0, T * 2 * np.pi, n); s = np.exp(-g * (th[-1] - th)); an = th - th[-1] + np.pi * .35; band = lambda t: .5 + .5 * np.cos(t * 9)
	def col(P, u, v): t = u * th[-1]; b = ss(.80, .90, band(t)); return lerp(lerp((150, 164, 186), (214, 224, 238), .5 + .5 * np.sin(v * 2 * np.pi)), (74, 82, 100), b)
	L = spiral(turns=T, H=0, W=W_, r=r, g=g, col=col, lip=(226, 190, 120), flare=1.12); mat(L, 'metal'); o = []
	for j in range(2, 40):
		t = 2 * np.pi * j / 9; i = int(t / th[-1] * (n - 1))
		if i < n - 3 and s[i] > .28: e = A(np.cos(an[i]), np.sin(an[i]), 0); o += [mat(ballp(A(W_ * s[i] * np.cos(an[i]), W_ * s[i] * np.sin(an[i]), 0) + e * r * s[i] * np.cos(z) + A(0, 0, r * s[i] * 1.05 * np.sin(z)), 2.1 * s[i] ** .6, (246, 206, 120), 18), 'metal') for z in (.5, 1.25, 2.0)]
	return Icon(tr(L + o, 1.3, rx=-90, tilt=0) + [star4((4, 34, 27), 10)])
def giantclam():
	o = []; t = np.linspace(-1, 1, 161); v = np.linspace(0, 1, 40)
	def half(sy, lift):
		V, T = np.meshgrid(v, t, indexing='ij'); fl = np.cos(T * np.pi * 4.5); X = 46 * T * (.35 + .65 * V ** .6); Z = -22 + V ** .9 * (34 * (1 - .35 * T ** 2) + 7 * fl * V ** 2) + lift; Y = sy * (3 + 21 * np.sin(np.pi * np.clip(V * .72 + .02, 0, 1)) * (1 - .5 * T ** 4) + 4 * fl * V); M = np.stack([X, Y, Z], -1); return mat(sheet(M, 3, lambda P, u, w, side: lerp((250, 244, 226), (178, 166, 140), np.clip(.5 - .5 * np.cos((u * 2 - 1) * np.pi * 4.5), 0, 1) * .7 + .25 * np.sin(w * 60))), 'wet')
	V, T = np.meshgrid(np.linspace(-1, 1, 41), t, indexing='ij'); fl = np.cos(T * np.pi * 4.5); X = 41 * T; Y = V * (17 * (1 - .45 * T ** 4) + 4 * fl); Z = 8 - 34 * .35 * T ** 2 + 6.5 * fl * np.abs(V) + 2.2 * np.cos(V * 9) + 2; b = mat(sheet(np.stack([X, Y, Z], -1), 4, lambda P, u, w, s: lerp(lerp((22, 70, 190), (40, 200, 226), ss(-.3, .5, noise(P * .35))), (16, 24, 92), ss(.10, .03, np.abs(w - .5)) * ss(.7, .4, np.abs(u * 2 - 1)))), 'wet'); return [half(1, 0), half(-1, 0), b]
def titanclam():
	"""A giant clam, hinge down. The whole shell is one skin round both halves: their folded lips run into each other at the corners, one's peaks in the other's dips, and the flesh swells up between them"""
	na = 900; f = np.linspace(0, 2 * np.pi, na, endpoint=False); x_ = np.where(f < np.pi, 1 - 2 * f / np.pi, 2 * f / np.pi - 3); sx = np.sin(x_ * np.pi / 2) * .35 + x_ * .65; sy = np.where(f < np.pi, 1, -1) * np.cos(x_ * np.pi / 2) ** .85; env = np.clip(np.abs(sy), 0, 1) ** .8; w = np.where(f < np.pi, 1, -1) * np.cos(x_ * np.pi * 4.5) * env; amp = 6.6; back = np.clip(-sy, 0, 1); S = []	# (seen from above the opening is a long lens, sharp at both corners)
	def ring_(k, z, wk, rib, yk=1.0): r = 1 + rib * w; return np.stack([50 * k * (1 + .4 * rib * w) * sx, (21 + 5 * back) * k * yk * r * sy, z + wk * (amp * w + 8 * back - 3 * np.abs(sx) ** 3)], 1)
	T = np.linspace(1, 0, 150); saw = lambda t: (t * 7.5) % 1
	for t in T: S.append(ring_((1 - t ** 2.3) ** .62 * .985 + .012 + .016 * (1 - saw(t)) ** 2.0 * (1 - t) ** .3 * ss(-.5, .8, w), 8 - 43 * t, (1 - t) ** 1.0, .20 * (1 - .35 * t), .92 + .22 * np.sin(np.pi * min(1, t * 1.15))))	# from the hinge up, each year's growth a raised frill
	for k, z in ((.985, 8.7), (.965, 8.9), (.945, 8.4), (.93, 6.5), (.91, 3), (.88, -3)): S.append(ring_(k, z, 1, .20, .92))
	n = len(S); groove = lambda v: np.minimum(np.abs(((v * 2) % 1) - 0), np.abs(((v * 2) % 1) - 1))
	def sh(P, u, v):
		t = np.clip(1 - u * (n - 1) / 149, 0, 1); q = np.interp(v, np.linspace(0, 1, na), w); c = lerp((150, 124, 96), (255, 250, 236), ss(-.75, .45, q) * .85 + .15 * ss(1, .3, saw(t))); c = lerp(c, (150, 128, 100), .5 * ss(.10, .0, saw(t)) * ss(-.4, .6, q) + .35 * ss(.5, 1, t)); return lerp(c, (128, 104, 84), ss(.012, .002, groove(v)) * .8 * ss(.02, .10, t)) * (1 + .10 * fbm(P * .25, 3))[:, None]
	out = lambda q, c: (setattr(q, 'I', q.I if (q.normals() * (q.P - c)).sum(1).mean() > 0 else q.I[:, ::-1].copy()), q)[1]
	shell = mat(out(loft(S, sh), A(0, 0, -14)), 'wet'); M = []
	for p in np.linspace(1, .0, 90): q = p ** 4; M.append(np.stack([50 * .945 * p ** .9 * (1 + .068 * w * q) * sx, (21 + 5 * back) * .92 * .945 * p * (1 + .20 * w * q) * sy, 5.5 + (amp * w * 1.02 - 3 * np.abs(sx) ** 3) * q + 8 * back * p + 4.5 * np.sin(np.pi * p ** 1.3) * env + .7 * np.sin(31 * f) * ss(.5, .9, p) * ss(1, .93, p) * env - 2.5 * (1 - p) ** 2], 1))
	def fl(P, u, v):
		p = 1 - u; g = cells(P * (1, 1.5, .6), 3.0, 4)[0] / 3.0; c = lerp((18, 40, 150), (30, 110, 232), ss(-.4, .5, fbm(P * .10, 3))); c = lerp(c, (70, 236, 236), ss(.34, .12, g) * .85 * ss(.25, .6, p)); c = lerp(c, (120, 60, 214), .55 * ss(.55, .15, p)); c = lerp(c, (150, 255, 240), ss(.90, .96, p) * .7); return lerp(c, (12, 8, 44), ss(1.0, .55, np.hypot(P[:, 0] / 24, P[:, 1] / 2.2)))
	flesh = loft(M, fl, False); flesh.I = flesh.I if flesh.normals()[:, 2].mean() > 0 else flesh.I[:, ::-1].copy(); return [shell, mat(flesh, 'wet')]
def i8(): return Icon(titanclam(), [((0, 0, 12), 30, (60, 190, 255), .35)], pitch=-24)
def i9():	# the call leaves the trumpet and leaps from one creature to the next, and the next
	k, sh = .74, A(17, 0, -16); L = tr(tr(spiral(turns=8, H=96, r=16, W=9, g=.055, canal=.45, flare=1.25, col=lace((150, 78, 42), (252, 230, 192), 14, .10), lip=(244, 132, 70)), tilt=-128, rz=0, at=(-8, 0, 10)), k, at=tuple(sh)); m = A(-24, 14, 14) * k + sh
	F = [A(-37, 0, 2), A(-17, 0, 36), A(27, 0, 31)]; q = [(96, 164, 226), (246, 150, 74), (150, 110, 224)]; fs = sum([fish(tuple(p), z, t, c, v) for p, c, z, t, v in zip(F, q, (31, 31, 31), (0, 0, 0), (118, 250, 250))], []); o = []; gold = (255, 206, 84)
	m = m + A(5, 0, -5); hit = [m, F[0] + A(6, 9, 3), F[1] + A(-3, 9, 0), F[2] + A(-6, 9, 1)]; up = [A(-3, 0, 13), A(-16, 0, 6), A(4, 0, 15)]
	for a, b_, u in zip(hit[:-1], hit[1:], up):	# each leap: a bright thread with finer ones waving beside it
		t = np.linspace(0, 1, 90)[:, None]; C = a * (1 - t) + b_ * t + u * 4 * t * (1 - t) * .8; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; n = np.stack([-T[:, 2], 0 * T[:, 0], T[:, 0]], 1); e = np.sin(np.pi * t)
		o.append(lum(swept([tuple(p) for p in C[::4]] + [tuple(C[-1])], ([.03, .22, .42, .46, .42, .36, .3] if a is m else [.46, .42, .36, .28]), gold, 10, 140)))
		for s_, g in ((1, 0.), (-1, 1.6)): o.append(soft(lum(swept([tuple(p) for p in (C + n * s_ * e * (2.3 + .55 * np.sin(t * 22 + g)))[::2]], [.04, .17, .17, .04], (255, 232, 160), 8, 200)), lambda P: 0 * P[:, 0] + .85))
	for h in hit[1:]: o += [lum(swept([tuple(h + A(np.cos(z), 0, np.sin(z)) * 2.0), tuple(h + A(np.cos(z), 0, np.sin(z)) * (5.6 if i_ % 2 else 4.0))], [.42, .05], (255, 240, 190), 8, 12)) for i_, z in enumerate(np.linspace(0, 2 * np.pi, 10, endpoint=False) + .2)] + [lum(ballp(h, 1.1, (255, 250, 226), 16))]
	return Icon(L + fs + o, [(tuple(m), 15, (255, 214, 90), .55, True)] + [(tuple(p), 15, (255, 206, 80), .45) for p in F])
def i10(): return Icon(tr(spiral(turns=6, H=58, W=11, r=15, g=.075, canal=2.6, spine=26, knobs=6, ribs=.03, col=lambda P, u, v: lerp((122, 62, 132), (222, 160, 214), .5 + .5 * np.sin(v * 44)), lip=(250, 150, 200)), tilt=-10), aura=((190, 60, 220), 16, .55))
def i11():	# a beating heart, its great vessels growing out of the muscle
	H = [tube([(-13, 0, 6), (-8, 0, -14), (6, 0, -38)], [20, 19, 5], n=120), tube([(14, 0, 4), (12, 0, -12), (6, 0, -36)], [18, 16, 5], n=120)]; ar = lambda P: lerp((206, 62, 64), (246, 132, 116), ss(-.5, .5, noise(P * .10))); ve = lambda P: lerp((92, 80, 176), (150, 140, 226), ss(-.5, .5, noise(P * .10))); mu = lambda P: lerp(lerp((146, 20, 40), (226, 58, 64), ss(-.4, .5, fbm(P * .06, 3) + .010 * P[:, 2])), (250, 190, 120), ss(.45, .75, noise(P * .10 + 9)) * ss(-6, 8, P[:, 2]) * .5); up = lambda p, r: tube(p, r, n=60)
	V = [[(4, 2, 4), (4, 4, 26), (-8, 4, 38), (-22, 0, 33), (-27, -3, 16)], [(14, 7, 8), (20, 9, 24), (31, 4, 34)], [(-13, 3, 32), (-17, 3, 48)], [(-4, 4, 34), (-4, 4, 50)], [(5, 3, 30), (9, 3, 47)]]; Rr = [[9.5, 9, 8.6, 7.4, 6.4], [8.4, 7.2, 6.4], [4, 3.4], [4.2, 3.6], [4, 3.4]]; ves = [tube(v, r, n=60) for v, r in zip(V, Rr)]
	L = [(H[0], mu), (H[1], mu)] + [(g, ve if i == 1 else ar) for i, g in enumerate(ves)]; surf = lambda P: smin(H[0](P), H[1](P), 5); W = lambda pts: np.array([hit(surf, (x, 0, z), (0, 1, 0), 40)[0] for x, z in spline([(a, 0, b) for a, b in pts], 14)[:, [0, 2]]])
	R_ = np.random.RandomState(4); tw = []
	for p in ([(3, 2), (0, -10), (4, -24), (6, -32)], [(0, -9), (-9, -14), (-14, -24)], [(12, 2), (15, -10), (11, -22)], [(-24, 8), (-22, -8), (-12, -22)], [(-8, 6), (-14, -4), (-20, -10)]):	# fine vessels branching off the great ones
		c_ = spline([(a, 0, b) for a, b in p], 40)[:, [0, 2]]; tw.append(c_)
		for i in range(4, 38, 5): h_ = c_[min(i + 1, 39)] - c_[i]; g_ = np.arctan2(h_[1], h_[0]) + R_.choice((-1, 1)) * R_.uniform(.5, .9); l_ = R_.uniform(5, 11); tw.append(np.array([c_[i] + l_ * q * A(np.cos(g_ + .5 * np.sin(q * 5)), np.sin(g_ + .5 * np.sin(q * 5)))[:2] for q in np.linspace(0, 1, 24)]))
	TW = cKDTree(np.vstack(tw)); fine = lambda P: ss(.75, .25, TW.query(P[:, [0, 2]])[0]) * (P[:, 1] > 3)
	for p, c in (([(3, 2), (0, -10), (4, -24), (6, -32)], ar), ([(0, -9), (-9, -14), (-14, -24)], ar), ([(12, 2), (15, -10), (11, -22)], ve)): L.append((tube(W(p), [1.7, 1.4, 1.0, .4], n=60), c))
	ends = [(V[1][-1], 4.4), (V[2][-1], 2.3), (V[3][-1], 2.5), (V[4][-1], 2.3)]; q = mat(fuse(L, (-42, -26, -46), (44, 28, 56), 3.4, .5, lambda P, N: .5 * fbm(P * .12, 2) + .5 * fine(P), cut=[ball(p, r) for p, r in ends]), 'wet'); q.C = lerp(q.C, (255, 150, 132), fine(q.P) * .55)
	for p, r in ends: q.C = lerp(q.C, (66, 8, 20), ss(r * 1.15, r * .7, np.linalg.norm(q.P - A(*p), axis=1)))
	return Icon(q, aura=((255, 40, 50), 16, .7))
def i12():	# one sheet of gold with ten points
	na = 720; a = np.linspace(0, 2 * np.pi, na, endpoint=False); u = (a * 10 / (2 * np.pi)) % 1; big = (np.floor(a * 10 / (2 * np.pi) + .5) % 2 == 0); near = np.abs((u + .5) % 1 - .5) * 2; H = np.where(big, 31, 21); top = 6 + H * (1 - near) ** 1.7; prof = [(-14, 33), (-15, 37), (-12.5, 38.6), (-10, 36.6), (-8, 35.4), (3, 35.4), (4.6, 36.6), (6.4, 36.6), (7.4, 35.2)]; S = []
	def row(z, r): S.append(np.stack([r * np.cos(a), r * np.sin(a), z * np.ones(na)], 1))
	for z, r in prof: row(z, r)
	for q in np.linspace(.08, 1, 14): row(7.4 + (np.maximum(top, 7.8) - 7.4) * q, 35.2 + 3.4 * q * (top - 6) / 31)
	for q in np.linspace(1, 0, 14): row(7.4 + (np.maximum(top, 7.8) - 7.4) * q - .2, 33.4 + 3.4 * q * (top - 6) / 31 - .4 * (1 - q))
	row(-14, 32.6); L = [mat(loft(np.array(S), lambda P, u, v: np.tile(GOLD, (len(P), 1)), False), 'metal')]; L[0] = mat(outward(L[0]) if False else L[0], 'metal'); J = [(60, 130, 255), (50, 220, 170), (230, 50, 110)]; o = []
	for i in range(10): t = i * np.pi / 5; d = A(np.cos(t), np.sin(t), 0); b = i % 2 == 0; o.append(pearl(d * (38.4 if b else 37.4) + (0, 0, 9 + (31 if b else 21) - 2), 4.4 if b else 3.4)); d = A(np.cos(t + np.pi / 10), np.sin(t + np.pi / 10), 0); e = tr([mat(ring(5, 1.1, GOLD, n=40), 'metal')], rz=np.degrees(t) + 18 - 90, at=d * 35.6 + (0, 0, -2.4)); o += e + [mat(ballp(d * 34.8 + (0, 0, -2.4), 4.5, J[i % 3], 36), 'gem')]
	return Icon(tr(L + o, rz=9), pitch=-20)
def i13():	# a brass ship's lantern with a glowing pearl for its flame
	b = [mat(lathe([(0, -42), (25, -42), (26, -40.5), (25, -39), (23.4, -38.4), (23.4, -37), (24.4, -36.4), (23, -35), (20.5, -34), (20.5, -33), (21.4, -32.4), (21, -31), (0, -31)], GOLD, 120), 'metal'), mat(lathe([(0, 19), (21, 19), (21.6, 20), (21, 21), (23.4, 22), (24.4, 23.4), (23.4, 24.6), (21, 25.6), (15.4, 30), (15.4, 31), (14, 31.6), (9.4, 37), (9.4, 38), (6, 39.4), (4, 41.4), (0, 42)], GOLD, 120), 'metal'), mat(ring(6.4, .95, GOLD, (0, 0, 47.6)), 'metal')]
	for a in np.radians(np.arange(12, 372, 30)): b.append(mat(rod((20 * np.cos(a), 20 * np.sin(a), -32), (20 * np.cos(a), 20 * np.sin(a), 20), .62, GOLD), 'metal'))
	b += tr([mat(ring(20, .6, GOLD, (0, 0, 0), n=120), 'metal')], rx=90, at=(0, 0, 12)) + tr([mat(ring(20, .6, GOLD, (0, 0, 0), n=120), 'metal')], rx=90, at=(0, 0, -24)) + [mat(ballp((22.4 * np.cos(a), 22.4 * np.sin(a), z), .85, GOLD, 12), 'metal') for z in (-37.7, 21.6) for a in np.linspace(0, 2 * np.pi, 44, endpoint=False)]
	b.append(mat(lathe([(0, -31), (9, -31), (9.6, -30), (7, -28.6), (4, -26), (7, -23), (8, -22), (0, -21)], GOLD, 60), 'metal')); return Icon(b + [pearl((0, 0, -6), 16.5, (255, 246, 214))], [((0, 0, -5), 50, (255, 206, 90), .95), ((0, 8, -6), 21, (255, 214, 110), .85, True)])
def i14(): return Icon(oyster(inner=(176, 170, 206), rim=(84, 80, 94)) + [pearl((2, 6, 15), 15, (52, 58, 70))], [((2, 0, 14), 36, (90, 230, 50), .8), ((2, 22, 6), 20, (100, 240, 50), .35, True)], pitch=-24)
def i15(): c = (150, 218, 250); return Icon([rock((0, 0, -26), (39, 26, 10), 6, (140, 150, 170), (84, 94, 118)), pearl((0, 0, 6), 26, (226, 242, 255))] + crystals((-27, 6, -20), c, 7, 3, 9, (14, 30)) + crystals((27, 6, -20), c, 7, 8, 9, (12, 28)) + crystals((0, 20, -22), c, 6, 5, 11, (7, 13)) + bubbles([(-29, 0, 27, 3), (30, 0, 17, 2.4), (30, 0, 28, 3.4), (25, 0, 36, 2)]), [((0, 0, 4), 42, (130, 214, 255), .45)])
def i16():	# light as foam, it goes after whatever swims above: the pearl shoots up at a ray on a rising trail of foam
	R = np.random.RandomState(6); p = A(-6, 6, 2); M = animal('Manta', 222, -14, 78, (6, -6, 34), recolor=lambda C, P: np.clip(C * 1.5 + (18, 30, 52), 0, 255)); C = spline([(-22, 0, -48), (-19, 2, -32), (-12, 4, -14), tuple(p)], 200); B, D = [], []
	T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
	for u in R.uniform(0, 1, 5200) ** .8:	# froth, packed close behind the pearl, loose and wide lower down
		k = int(u * 199); w = 2.6 + 7.0 * (1 - u) ** .8 * (.55 + .45 * np.sin(u * 9 + 1)) + 6.0 * u ** 3; a = R.uniform(0, 6.28); q = np.sqrt(R.uniform(0, 1)) * w; n = A(-T[k][2], 0, T[k][0]); B.append((*(C[k] + n * q * np.cos(a) + A(0, 1, 0) * q * np.sin(a)), (.16 + .62 * R.uniform(0, 1) ** 3) * (1.25 - .7 * q / w)))
	for _ in range(46): u = R.uniform(0, .95); k = int(u * 199); n = A(-T[k][2], 0, T[k][0]); D.append((*(C[k] + n * R.choice((-1, 1)) * R.uniform(7, 13) * (1.2 - .5 * u)), R.uniform(.25, .7)))
	return Icon(M + [soft(mat(swept([tuple(c) for c in C[::20]] + [tuple(p)], [5.4, 3.6, 2.4, 1.9, 1.9, 2.3, 3, 3.6], lambda P, t: lerp(lerp((60, 150, 214), (176, 226, 246), t), (244, 252, 255), ss(-.05, .3, noise(P * (1.3, 1.3, .14))) * .8), 40, 160), 'fluid')), beads(B, (244, 252, 255), 'dull', 7), beads(D, (200, 236, 250), 'liq', 12), pearl(tuple(p), 11, (238, 250, 250))] + splash((-22, 0, -47), 13, s=2), [(tuple(p), 20, (190, 240, 255), .5)], pitch=-12)
def i17():
	f = lambda P: smin(smin(ball((0, 0, 0), (21, 17, 23))(P), ball((-9, 3, 9), (14, 13, 13))(P), 5), smin(ball((10, 2, 8), (12, 12, 13))(P), ball((4, 5, -14), (12, 11, 12))(P), 5), 4); L = [mat(solid(f, (-28, -20, -30), (28, 22, 28), (244, 236, 240), .7, lambda P, N: 1.1 * fbm(P * .09, 2)), 'pearl')] + [mat(q, 'metal') for q in [lathe([(0, 19), (9, 19), (8, 22), (4, 26), (3, 29), (0, 29)], GOLD, 60)] + [swept([(4 * np.cos(a), 4 * np.sin(a), 27), (11 * np.cos(a), 11 * np.sin(a), 21), (14.5 * np.cos(a), 14 * np.sin(a), 13)], [1.6, 1.8, .4], GOLD, 12, 20) for a in np.arange(6) * np.pi / 3 + .4]]
	return Icon(L + bail((0, 0, 31)) + necklace((0, 0, 34)))
def coneshell():
	"""A textile cone, spire up: a smooth cone under a low stepped spire, a long slit of a mouth down its front, covered in fine tent marks"""
	th = np.linspace(0, 2 * np.pi, 480, endpoint=False); S = []; Z = np.r_[np.linspace(-40, 14, 200), np.linspace(14.4, 27, 110)]
	for z in Z:
		if z < 14.2: q = (z + 40) / 54; r = 3.2 + 16.6 * q ** .80 * (1 - .05 * q ** 6)
		else: q = (z - 14.2) / 12.8; r = 19.0 * (1 - q) ** 1.12 + .3; r = r + .55 * np.sin(q * 6 * 2 * np.pi + .8) * (1 - q)
		d = (th - np.pi / 2 - .30 + np.pi) % (2 * np.pi) - np.pi; k = ss(-41, -36, z) * ss(15, 10, z); cut = np.exp(-(d / .115) ** 2) * k; lip = np.exp(-((d - .26) / .13) ** 2) * k; rr = r * (1 - .34 * cut + .07 * lip); S.append(np.stack([rr * np.cos(th), rr * np.sin(th), 0 * th + z], 1))
	def col(P, u, v):
		a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]; r = np.hypot(P[:, 0], P[:, 1]); s = a * 12.; R = np.random.RandomState(5); t = np.full(len(P), 9.)	# tents: white triangles edged in dark brown, each row hiding part of the last
		c = lerp((206, 128, 52), (240, 176, 92), .5 + .5 * fbm(P * (.12, .12, .3), 3)); c = lerp(c, (130, 66, 26), .75 * ss(.25, .6, noise(np.stack([a * 1.5, 0 * a, z * .13], 1)) + .55 * np.exp(-((z - 2) / 3.5) ** 2) + .55 * np.exp(-((z + 17) / 3.) ** 2) - .15))
		for m in range(520): x0, z0, h = R.uniform(-38, 38), R.uniform(-42, 15), R.choice((1.7, 2.6, 4.2), p=(.5, .35, .15)); dx = (s - x0 + 37.7) % 75.4 - 37.7; w = dx / (.62 * h); y = (z - z0) / h; e = np.minimum(1 - y - np.abs(w) * 1.0, y + .02); c = np.where((e > .0)[:, None], np.where((e > .13)[:, None], A(255, 246, 226), A(92, 42, 20)), c)
		c = np.where((z > 14.2)[:, None], lerp((248, 226, 188), (140, 72, 32), ss(-.05, .25, noise(np.stack([a * 5, r * .3, 0 * a], 1)))), c); d = (a - np.pi / 2 - .30 + np.pi) % (2 * np.pi) - np.pi; k = ss(-41, -37, z) * ss(14, 10, z); return lerp(lerp(c, (255, 240, 222), .85 * np.exp(-((d - .24) / .07) ** 2) * k), (70, 28, 30), np.exp(-(d / .085) ** 2) * k)
	q = loft(S, col); return outward(q) if hasattr(q, 'normals') else q


def i18():	# the deadliest venom on the reef: the cone snail sinks its harpoon into the pearl, and the venom runs down over it
	at, k, tl = A(-9, -4, 9), .84, 118; S = tr([mat(coneshell(), 'wet')], k, tilt=tl, at=tuple(at)); tip = tr([ballp((0, 0, -40), .5, (0, 0, 0), 8)], k, tilt=tl, at=tuple(at))[0].P.mean(0); g = A(118, 236, 40); p, r = A(19, 11, -17), 17.; n0 = A(.34, .42, .84); n0 /= np.linalg.norm(n0); hit = p + n0 * r
	flesh = lambda P, t: lerp(lerp((238, 150, 128), (250, 204, 178), t), (190, 84, 72), .45 * ss(.1, .4, noise(P * 1.1))); T = [tuple(tip - A(7, 0, 3.7)), tuple(tip + A(4, 1, 1.6)), tuple(tip * .35 + hit * .65 + A(9, 3, 7)), tuple(hit + n0 * 7)]
	L = [mat(swept(T, [2.6, 2.2, 1.6, 1.0], flesh, 24, 140), 'wet'), mat(swept([tuple(hit + n0 * 7.6), tuple(hit + n0 * 3), tuple(hit - n0 * 1)], [.7, .5, .12], (255, 250, 236), 12, 30), 'wet')]
	run = []	# the venom: a puddle round the sting, and drips that follow the pearl straight down, each ending in a fat bead
	for x, z0, z1, w in ((-.08, .74, -.16, 1.2), (.17, .74, .36, .9), (.43, .70, -.02, 1.1), (.66, .62, .26, .9)):
		z = np.linspace(z0, z1, 24); y = np.sqrt(np.clip(1 - x * x - z * z, .02, 1)); C = p + np.stack([x + 0 * z, y, z], 1) / np.sqrt(x * x + y * y + z * z)[:, None] * (r + .1); run.append((tube(C, list(w * np.interp(np.linspace(0, 1, 24), [0, .4, .8, .93, 1], [.5, .95, .85, 1.5, 1.3])), n=90), tuple(g)))
	pud = lambda P: smax(np.linalg.norm(P - p, axis=1) - (r + .95), np.linalg.norm(P - hit, axis=1) - 10.6 - 1.2 * noise(P * .22), 1.2); q = mat(fuse([(pud, tuple(g))] + run, p - (r + 3), p + (r + 3), 1.6, .42), 'fluid')
	return Icon(S + L + [pearl(tuple(p), r, (244, 246, 236)), q], [(tuple(p), 26, (120, 236, 50), .5)], pitch=-10)
def i19():	# the pearl a torpedo ray charges: its shock leaps to a fish and leaves it dazed. The ray, its fins and its tail are one skin
	def col(P): a, b, w = cells(P, 7, 2); c = lerp((150, 98, 60), (222, 176, 124), ss(-.35, .45, fbm(P * .09, 4))); c = lerp(c, (250, 222, 176), .5 * ss(.06, .0, np.abs(noise(P * .16 + 2)))); return lerp(c, (88, 52, 36), ss(2.6, 1.9, a) * (w > .4) * .85)
	F = [(ball((8, 0, 0), (32, 35, 6)), col), (tube([(-14, 0, 0), (-34, 0, 1), (-56, 0, 2)], [8, 5, 2], n=80), col), (ball((-24, 0, -.5), (13, 17, 2.6)), col), (ball((-57, 0, 5), (7, 1.6, 10)), col), (ball((-36, 0, 7), (5, 1.4, 6)), col), (ball((-45, 0, 7), (4, 1.3, 5)), col)] + [(ball((28, y, 5), (4, 4, 3.4)), col) for y in (8, -8)]
	RX, at = -24, (-11, 0, -17); L = [mat(fuse(F, (-68, -40, -9), (44, 40, 18), 4, .75), 'wet')] + [mat(ballp((30, y, 7), 2.1, (14, 12, 14), 20), 'wet') for y in (8, -8)]; P0 = [pearl((2, 0, 13), 14, (214, 234, 255))]; pose = lambda q: tr(tr(q, .74, rz=66, tilt=-8), rx=RX, at=at); L = pose(L); P0 = pose(P0); c = P0[0].P.mean(0); r = 14 * .74; b_ = (120, 214, 255); o = []; R = np.random.RandomState(7)
	fc = A(25, 4, 25); f = fish(tuple(fc), 50, 24, (236, 150, 70), 118); hit = fc + A(-5, 6, -3)
	for m, (a, e, bow) in enumerate(((A(.55, .5, .75), A(-6, 0, -5), A(-9, 0, 5)), (A(.85, .5, .3), A(5, 0, -5), A(8, 0, -5)))): s = c + a / np.linalg.norm(a) * r; t = hit + e; o += bolt([tuple(s), tuple(s * .62 + t * .38 + bow), tuple(s * .28 + t * .72 + bow * .5), tuple(t)], 1.25, b_, fork=0, s=m + 3)
	for m in range(6):	# little sparks creeping over the pearl
		n = R.randn(3); n[1] = abs(n[1]) + .7; n /= np.linalg.norm(n); u = np.cross(n, R.randn(3)); u /= np.linalg.norm(u); o += bolt([tuple(c + (n * np.cos(z) + u * np.sin(z)) * (r + .5)) for z in (-.45, -.15, .15, .45)], .55, b_, s=m + 20)
	h = fc + A(-15, 0, 19); st = [(np.sin(i * np.pi / 5) * (3.6 if i % 2 == 0 else 1.55), np.cos(i * np.pi / 5) * (3.6 if i % 2 == 0 else 1.55)) for i in range(10)]
	o += [lum(slab(st, 1.2, (255, 212, 80), .35, tuple(h + A(13 * np.cos(a), 6 * np.sin(a), -4 * np.sin(a))), h=.25)) for a in np.arange(5) * 1.2566 + .3] + [soft(lum(swept([tuple(h + A(13 * np.cos(a), 6 * np.sin(a), -4 * np.sin(a))) for a in np.linspace(0, 2 * np.pi, 50)], [.18, .18], (255, 206, 80), 8, 140)))]
	return Icon(L + P0 + f + o, [(tuple(c), 24, (70, 190, 255), .6), (tuple(fc), 24, (70, 190, 255), .5)], pitch=-24)
def moonpearl(c, r):
	"""A pearl with the face of the moon: soft grey seas, and craters with raised rims"""
	R = np.random.RandomState(12); q = ballp((0, 0, 0), 1, (0, 0, 0), 260); D = q.P / np.linalg.norm(q.P, axis=1)[:, None]; h = np.zeros(len(D)); lt = np.zeros(len(D)); K = R.randn(70, 3); K[:, 1] = np.abs(K[:, 1]); K /= np.linalg.norm(K, axis=1)[:, None]
	for m, k in enumerate(K): s = (.17, .13, .11)[m] if m < 3 else R.uniform(.025, .085); d = np.arccos(np.clip(D @ k, -1, 1)) / s; h += s * (-.22 * ss(1, .55, d) + .13 * np.exp(-((d - 1.08) / .17) ** 2)); lt += .5 * np.exp(-((d - 1.05) / .2) ** 2) - .32 * ss(1, .7, d) + (.25 * ss(3.4, 1, d) * ss(1, 1.1, d) if m < 3 else 0)
	sea = ss(-.02, .26, fbm(D * 1.5 + 5, 4)); q.C = lerp(lerp((246, 246, 252), (142, 154, 190), .8 * sea), (255, 255, 255), np.clip(lt, 0, 1)); q.C = lerp(q.C, (120, 130, 166), np.clip(-lt, 0, 1)); q.P = A(*c) + D * (r * (1 + h))[:, None]
	if hasattr(q, 'Nn'): del q.Nn
	return mat(q, 'pearl')


def i20():	# it pulls on hits as the moon pulls the tide: every harpoon bends round the pearl into the same weak spot
	c, r = A(-9, 0, 10), 23.; f = fish((29, 2, -31), 50, 0, (232, 110, 74), 118); x = A(27, 12, -28); o = []
	for P in ([(-46, -2, -14), (-44, 2, 22), (-20, 6, 43), (8, 9, 34), (19, 13, 6), x + A(-1.4, 3, 5)], [(-14, -4, 54), (24, 0, 50), (47, 5, 26), (43, 11, -2), x + A(3.4, 3, 4)], [(-50, 4, 10), (-47, 9, -20), (-27, 13, -44), (2, 16, -50), x + A(-3.6, 5, -4)]):
		C = spline([tuple(p) for p in P], 400); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; k = int(np.searchsorted(L, L[-1] - 21)); d = C[-1] - C[k]; d /= np.linalg.norm(d); n = A(-d[2], 0, d[0]); a = C[-1] - d * 21
		o += [mat(swept([tuple(a), tuple(C[-1] - d * 5)], [.8, .8], (168, 116, 66), 14, 20), 'wet'), mat(slab([tuple(A(*q)[[0, 2]]) for q in (C[-1], C[-1] - d * 8.4 + n * 3.2, C[-1] - d * 6 + n * .9, C[-1] - d * 8 , C[-1] - d * 6 - n * .9, C[-1] - d * 8.4 - n * 3.2)], 1.4, (226, 234, 246), .35, (0, C[-1][1], 0), h=.2), 'metal')]
		for s_, w in ((0, .34), (1.1, .17), (-1.1, .17)): T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N_ = np.stack([-T[:, 2], 0 * T[:, 0], T[:, 0]], 1); q = lum(swept([tuple(p) for p in (C + N_ * s_)[:k:8]], [.03, w * .6, w, w], (206, 224, 255), 8, 200)); u = cKDTree(C[:k]).query(np.vstack([z.P for z in flat([q])]))[1] / k; q = flat([q])[0]; q.a = ss(0, .8, u) * .9; q.soft = True; o.append(q)
	b_ = [lum(swept([tuple(x + A(np.cos(t), .1, np.sin(t)) * 1.5), tuple(x + A(np.cos(t), .1, np.sin(t)) * (6.5 if m % 2 else 4.2))], [.34, .04], (255, 236, 150), 8, 12)) for m, t in enumerate(np.linspace(0, 2 * np.pi, 14, endpoint=False) + .15)]
	return Icon([moonpearl(c, r)] + f + o + b_, [(tuple(c), 38, (184, 206, 255), .55), (tuple(x), 9, (255, 120, 60), .7, True)], pitch=-8)
def i21():	# creatures stop to listen: the tear sings, and the fish round it hang still, facing it
	d = flat([mat(tr([lathe([(0, -10), (5.5, -8.6), (8.2, -4.5), (8, 0), (5.6, 5), (2.6, 11), (.6, 17), (0, 18)], (70, 180, 240), 110, True)], 1.55, at=(0, 0, -4))[0], 'glow')])[0]; q = clearwater(d, 99.); q.C = lerp(q.C, (72, 186, 255), .34)
	cap = tr([mat(lathe([(0, 23), (6.4, 23), (7.4, 25), (5, 29), (3, 33), (0, 34)], GOLD, 60), 'metal')], .78, at=(0, 0, 1.5)); F = fish((-37, 4, -14), 31, 8, (240, 150, 72), 250) + fish((37, 4, -12), 31, -8, (170, 110, 220), 118) + fish((-30, 4, 15), 24, -12, (236, 104, 120), 250) + fish((31, 4, 15), 24, 12, (104, 200, 150), 118)
	S = [soft(lum(swept([(s * r * np.cos(t), 6, -5 + r * np.sin(t)) for t in np.linspace(-w, w, 30)], [.06, .55, .06], (150, 222, 255), 8, 60))) for s in (1, -1) for r, w in ((16.5, .62), (20, .46))]
	return Icon([q] + cap + bail((0, 0, 29)) + necklace((0, 0, 32), 26, 18) + F + S + [note((-14, 8, 27), 11), note((15, 8, 30), 12, double=True), star4((-5, 20, 6), 7)], [((0, 0, -4), 32, (80, 200, 255), .6)])

def i22():	# a red tide: the marbled pearl bleeds rust into the blue water around it
	from icons_boons import sea
	c, r, z = A(0, 0, 9), 25., -9.; q = mat(ballp(tuple(c), r, (0, 0, 0), 260), 'wet'); D = (q.P - c) / r; w = D + .55 * np.stack([fbm(D * 1.3 + k, 3) for k in (2, 7, 13)], 1); m = np.sin(13 * w[:, 2] + 5 * w[:, 0] + 3 * fbm(w * 1.7 + 4, 4)); q.C = lerp(lerp((138, 8, 22), (222, 34, 36), ss(-.9, .5, m)), (255, 158, 104), ss(.72, 1.0, m) * .8); q.C = lerp(q.C, (84, 2, 14), .5 * ss(.22, .0, np.abs(m + .25))); q.C = lerp(q.C, (255, 214, 206), .45 * ss(.55, .05, D[:, 1]))	# (veins of iron and blood)
	S = sea(z, 4, 36, 34, A(40, 144, 214), 12, ox=0)
	for s in S:
		X = s.P - A(c[0], 4, z); d = np.hypot(X[:, 0], X[:, 1] * 1.05); a = np.arctan2(X[:, 1], X[:, 0]) + d * .045; T = np.stack([np.cos(a) * 2.4, np.sin(a) * 2.4, d * .035], 1); f = d + 9 * noise(T + 3) + 5 * noise(T * 2.7 + 9); rim = np.tile(np.linspace(0, 1, 150), 420); red = ss(37, 29, f) * ss(.90, .74, rim + .07 * noise(T * 2.2 + 5))	# (never out to the rim: without its blue water and foam the pool looks cut off)
		rr = np.sqrt(r * r - (z - c[2]) ** 2); e = np.hypot(s.P[:, 0] - c[0], s.P[:, 1] - c[1]) - rr
		streak = ss(-.1, .5, noise(np.stack([np.cos(a) * 6, np.sin(a) * 6, d * .05], 1)))
		k = lerp(lerp((158, 14, 18), (232, 54, 34), streak), (255, 138, 84), .5 * ss(.35, .8, noise(s.P * (.22, .34, 0) + 2)) * ss(12, 30, d)); L_ = s.C.max(1) / 214.; s.a = np.maximum(s.a, .97 * red * (s.a > .5)); s.C = lerp(s.C, np.clip(k * (.80 + .30 * L_[:, None]), 0, 255), red); s.C = lerp(s.C, (120, 10, 16), .55 * ss(7, 0, e)); s.C = lerp(s.C, (255, 176, 150), .55 * np.exp(-((e - 1.2) / .7) ** 2))
	q.C = lerp(q.C, (96, 6, 14), .6 * ss(z + 7, z, q.P[:, 2]))	# (the pearl darkens softly into the water: a ring of foam beads looked grainy)
	return Icon([q] + S, [(tuple(c), 34, (255, 60, 40), .45)], pitch=-24)
def i23():
	q = mat(ballp((0, 0, 10), 28, (62, 54, 92), 300), 'pearl'); p = q.P - A(0, 0, 10); a = np.arctan2(p[:, 2], p[:, 0]); r = np.hypot(p[:, 0], p[:, 2]) / 28; w = np.cos(3 * a - 9 * r) * (p[:, 1] > 0); q.C = lerp(q.C, (190, 104, 255), ss(.35, .95, w) * ss(1, .5, r) * ss(.06, .25, r)); q.C = lerp(q.C, (8, 4, 18), ss(.24, .14, r) * (p[:, 1] > 0)); return Icon([q, rock((0, -6, -24), (38, 24, 13), 8, (92, 84, 112), (46, 40, 64))] + crystals((-24, 6, -20), (150, 90, 240), 5, 2, 7, (9, 18)) + crystals((25, 6, -20), (150, 90, 240), 5, 9, 7, (8, 16)), [((0, 22, 10), 16, (170, 70, 255), .5, True)], aura=((140, 60, 255), 20, .8))
def i24():
	k = lambda P, N: lerp((122, 44, 104), (190, 84, 146), ss(-.4, .5, fbm(P * .09, 3))); f = lambda P: smax(ball((0, -8, 0), (46, 24, 34))(P), -ball((0, 17, -1), (31, 18, 17))(P), 5); L = [mat(solid(f, (-48, -34, -36), (48, 18, 36), k, .8, lambda P, N: 1.3 * fbm(P * .10, 3) + 1.4 * np.maximum(noise(P * .22), 0) ** 2), 'wet')]
	def iris(P, N): x, z = P[:, 0], P[:, 2]; r = np.hypot(x, z * 1.1); c = lerp((255, 214, 70), (222, 120, 24), ss(6, 24, r)) * (.80 + .28 * np.abs(np.sin(np.arctan2(z, x) * 24 + 2 * noise(P * .3))))[:, None]; b = np.minimum(np.hypot(np.maximum(np.abs(x) - 10, 0), z) - 4.6 - .9 * np.cos(x * .5), 99); return lerp(lerp(c, (110, 40, 20), ss(23, 27, r)), (8, 6, 10), ss(1.0, -.4, b))
	E = L + [mat(solid(ball((0, -2, 0), (28, 19, 21)), (-30, -22, -23), (30, 20, 23), iris, .55), 'wet')] + [mat(ballp((38 * np.cos(a), 5, 28 * np.sin(a)), 3.2, (226, 140, 190), 16), 'wet') for a in np.linspace(.35, 2.8, 7)]; R = np.random.RandomState(9)
	Q = []	# ink: billows thick round the eye, thinning outwards into ragged wisps
	for m in range(74): a = m * 2.39996; h = np.sqrt((m + .5) / 74); Q.append((A(54 * h * np.cos(a), -16 - 10 * h + 4 * R.randn(), 40 * h * np.sin(a)) + R.randn(3) * (2, 1, 2), R.uniform(5, 11) * (1.45 - .55 * h)))
	ink = lambda P, N: lerp(lerp((16, 9, 38), (66, 40, 116), ss(-.6, .7, N[:, 2] * .8 + .8 * fbm(P * .09, 4))), (146, 108, 206), .5 * ss(.45, 1, N[:, 2]) * ss(-.2, .4, fbm(P * .14 + 3, 3)))
	def cloud(P):
		d = np.full(len(P), 99.); w_ = P + 3.4 * np.stack([fbm(P * .07 + k, 3) for k in (1, 6, 11)], 1)
		for c_, r_ in Q: d = smin(d, np.linalg.norm(w_ - c_, axis=1) - r_, 2.2)
		return d
	K = mat(solid(cloud, (-72, -50, -60), (72, 12, 60), ink, 1.0, lambda P, N: 2.4 * fbm(P * .13, 4) + 1.1 * np.abs(noise(P * .4))), 'dull'); rho = np.hypot(K.P[:, 0] / 60, K.P[:, 2] / 46); K.a = ss(1.02, .66, rho + .55 * fbm(K.P * (.075, .02, .075) + 8, 4)); K.soft = True
	D = [(s * R.uniform(48, 60), 4, R.uniform(-32, 32), R.uniform(.4, 1.3)) for s in (1, -1) for _ in range(16)]
	return Icon([K] + tr(E, .70, at=(0, 6, 0)) + fish((-50, 6, 13), 30, 14, (236, 150, 70), 118) + fish((50, 6, -9), 30, 12, (90, 190, 200), 250) + [beads(D, (44, 28, 84), 'wet', 14)], [((0, -10, 0), 52, (110, 60, 190), .45)])

def i25():
	w = lambda P, N: lerp((116, 86, 64), (196, 160, 122), .5 + .5 * np.sin(P[:, 0] * 1.1 + 4 * noise(P * (.12, .12, .03)))) * (1 + .1 * noise(P * .6))[:, None]; f = tube([(0, 0, -44), (0, 0, 0), (0, 0, 44)], [15, 14, 13], n=90); E = []
	def g(P):
		d = np.maximum(f(P), np.abs(P[:, 2]) - 42)
		for z in (26, -2, -28):
			for s in (1, -1): d = smax(d, -ball((s * 6, 14, z + 3), (4.2, 5, 3.6))(P), .8)
			d = smin(d, ball((0, 14, z - 1.5), (2.6, 5, 5))(P), 1); d = smax(d, -ball((0, 15, z - 9.5), (7.5 if z else 5, 5, 2.4))(P), .8)
		for z in (12, -15): d = smax(d, -(np.abs(P[:, 2] - z) - 1.5), 1)
		for q in wings: d = smin(d, q(P), 2.5)
		return d
	wings = [slabf(smooth([(s * 8, 31), (s * 22, 38), (s * 36, 47), (s * 47, 48), (s * 44, 41), (s * 40, 37), (s * 41, 33), (s * 34, 31), (s * 34, 27), (s * 26, 26), (s * 24, 22), (s * 8, 20)][::s], 90), 5, .1, 2) for s in (1, -1)]
	L = [mat(solid(g, (-50, -18, -46), (50, 22, 51), w, .75), 'matte')] + [ballp((s * 6, 11.6, z + 3), 2.6, (250, 236, 200), 18) for z in (26, -2, -28) for s in (1, -1)] + [ballp((s * 6, 13.6, z + 3), 1.2, (30, 20, 16), 12) for z in (26, -2, -28) for s in (1, -1)]
	return Icon(L + [rope([(16 * np.cos(a), 16 * np.sin(a), z + a * .25) for a in np.linspace(0, 12, 60)], 1.3) for z in (10, -17)] + [sand((0, 0, -44), 34, 20, 5)])
def i26():
	def pet(P): x, z = P[:, 0], P[:, 1]; a = np.arctan2(z, x) - np.pi / 2; r = np.hypot(x, z); q = np.abs(((a / (2 * np.pi / 5)) + .5) % 1 - .5) * 2 * np.pi / 5; return r, r * np.sin(q), r * np.cos(q)
	def h(P): r, u, v = pet(P); w = 5.2 * np.sin(np.pi * np.clip((v - 3) / 19, 0, 1)) ** .7; e = np.abs(np.abs(u) - w); return ss(1.1, .3, e) * ((v > 3) & (v < 22)) * (.6 + .4 * np.sin(v * 3.4)), ss(1.5, .8, np.maximum(np.abs(u), np.abs(v - 29) - 3.4))
	f = ball((0, 0, 0), (37, 37, 7)); q = mat(solid(f, (-39, -39, -9), (39, 39, 9), lambda P, N: lerp(lerp((222, 208, 184), (252, 246, 232), ss(-.4, .5, noise(P * .5))), (146, 118, 96), np.clip(h(P)[0] * .7 + h(P)[1], 0, 1) * (N[:, 2] > 0)), .6, lambda P, N: (-.5 * h(P)[0] - 1.6 * h(P)[1]) * (N[:, 2] > 0) + .12 * noise(P * 2)), 'matte')
	return Icon(tr([q], rx=-66, at=(-2, 2, 6)) + [sand((0, -6, -26), 48, 26, 8)] + coin((31, 22, -18), 9, rx=12, rz=-24), pitch=-20)
def i27(): return Icon(bluestar(turn=8) + [star4((-9, 14, 13), 9)], pitch=-8)
def i28():
	th = np.linspace(0, 2 * np.pi, 240); L = []
	for k in range(3): p = th * 5 + k * 2.094; r = 30 + 3.6 * np.cos(p); L.append(mat(swept(np.stack([r * np.cos(th + np.pi / 2), 2.6 * np.sin(2 * p), r * np.sin(th + np.pi / 2)], 1), [4.2, 4.2], lambda P, t, k=k: lerp(((62, 124, 40), (96, 164, 58), (126, 150, 44))[k], (190, 214, 110), .35 + .35 * np.sin(t * 90)), 16, 720), 'wet'))
	return Icon(L + [mat(swept([(x * .4, 3, 32), (x, 4, 41), (x * 2.2, 3, 47)], [2.6, 3.4, .3], (110, 160, 60), 12, 30, squash=.3), 'wet') for x in (-7, -2, 4, 8)] + tr(spiral(col=lace((214, 150, 100), (255, 240, 214), 8)), .26, tilt=180, at=(0, 6, -36)) + bail((0, 5, -34)))
def sack(c=(130, 88, 54), s=2):
	def f(P): a = np.arctan2(P[:, 1], P[:, 0]); z = P[:, 2]; R = np.maximum(PchipInterpolator([-31, -29, -21, -8, 4, 13, 18, 22, 27, 34], [2, 16, 26.5, 29, 23, 13, 8.4, 8.4, 13, 16])(np.clip(z, -31, 34)), .1); return (np.hypot(P[:, 0], P[:, 1] * 1.15) - R * (1 + .05 * np.sin(9 * a + s) * ss(-14, 16, z))) * .72
	g = lambda P: smax(np.maximum(f(P), np.abs(P[:, 2] - 1) - 31), -smax(f(P) + 3, 20 - P[:, 2], 1), 1); return [mat(solid(g, (-33, -30, -32), (33, 30, 34), lambda P, N: lerp(np.asarray(c) * .62, c, ss(-.4, .5, fbm(P * .07 + s, 3) + .4 * N[:, 2])) * (1 + .1 * noise(P * 1.1))[:, None], .75, lambda P, N: 1.4 * fbm(P * .06 + s, 2) + .15 * noise(P * .9)), 'matte')]
def tie(z, r, col=(214, 178, 110)): return [rope([(r * np.cos(a), r * np.sin(a) * .9, z + a * .22) for a in np.linspace(0, 12.6, 60)], 1.5, col)]
def i29(): return Icon(tr(sack((122, 82, 58)) + tie(16, 10.5), at=(-12, 0, 6)) + [sand((0, 0, -26), 48, 24, 6)] + sum([coin(p, 9, rx=x, rz=z, tilt=k) for p, x, z, k in (((22, 8, -20), 72, 0, 0), ((36, 8, -21), 74, 40, 0), ((29, 2, -14), 66, 20, 8), ((26, 16, -12), 24, -24, 0), ((38, 17, -18), 30, 20, -12), ((14, 24, -21), 70, 30, 0))], []) + [barnacle((-28, 21, -2), 4.4, (-.5, 1, .1)), kelp([(-36, 18, -25), (-41, 18, -10), (-35, 20, 2), (-41, 18, 15)], 4)])
def book(cover=(44, 84, 156), w=44, d=30):
	t = np.linspace(0, 1, 160); L = []; z = lambda t: 3 + 8 * np.sin(np.pi * np.clip(t * .86 + .06, 0, 1)) ** .8 * (1 - .35 * t); v = np.linspace(-1, 1, 220)
	for s in (1, -1):
		T, V = np.meshgrid(t, v); M = np.stack([s * w * T, -V * d, z(T)], -1); L.append(mat(sheet(M, 1, lambda P, u, q, e: lerp((250, 240, 212), (120, 100, 84), ss(.35, .8, np.sin(P[:, 1] * 2.6)) * ss(.1, .16, u) * ss(.92, .86, u) * ss(.08, .12, q) * ss(.92, .88, q) * ss(-.25, -.12, noise(np.stack([P[:, 0] * 1.1, 0 * u, np.round(P[:, 1] * 2.6 / 6.283) * 3.1], 1))) * .85)), 'dull'))
		for k in range(4): L.append(mat(sheet(np.stack([s * w * (T + .012 * k), -V * (d + .3 * k), z(T) * (.82 - k * .2) - .3], -1), 1.3, lambda P, u, q, e: np.tile((236, 222, 190), (len(P), 1)) * (.9 + .1 * np.sin(P[:, 2:3] * 9))), 'dull'))
		L.append(mat(sheet(np.stack([s * (w + 3) * T, -V * (d + 3), 0 * T - 1.4], -1), 3, lambda P, u, q, e: np.tile(cover, (len(P), 1))), 'wet'))
	return L
def i30(): return Icon(tr(book(), rx=-12, at=(0, 0, -20)) + coral((0, 0, -14), 6, 62, (240, 110, 130), (255, 222, 214), n=3, r=3.4) + coral((-16, 12, -12), 2, 26, (244, 170, 80), n=2, r=2.2, depth=1), pitch=-38)
def lens(R=26, col=GOLD): return [mat(ring(R + .5, 3, col, n=120, na=20), 'metal')] + [mat(tr([ballp((0, 0, 0), (R - 1, 4, R - 1), (200, 236, 250), 80)], 1), 'glass')[0]]
def i31(): return Icon(tr(lens() + [mat(rod((0, 0, -29), (0, 0, -38), 3.2, GOLD), 'metal'), mat(lathe([(0, -74), (4.5, -73), (6, -68), (5, -56), (4.2, -44), (5.2, -39), (4.4, -37), (0, -37)], lambda P, u, v: lerp(WOOD2, WOOD, .5 + .5 * noise(P * (.4, .4, .06))), 40), 'wet')], tilt=42, at=(-14, 14, 14)) + [rock((-6, -10, -6), (30, 14, 24), 11, (150, 176, 168), (92, 120, 122), moss=.8)] + tr(spiral(col=lace((220, 120, 90), (255, 238, 214), 8)), .34, tilt=-30, at=(-18, 7, 2)) + [star4((-26, 26, 28), 11)])
def i32(): return Icon(coin((0, 0, 0), 42, rx=-10, rz=16, emblem='skull') + [star4((-26, 12, 28), 11)], [((0, 0, 0), 52, (255, 190, 60), .3)], pitch=-8)
def i33():
	o = smooth([(0, -30), (4.4, -16), (5.5, 0), (12, 9), (26, 15), (42, 15), (40, 23), (24, 27), (8, 24), (0, 20), (-8, 24), (-24, 27), (-40, 23), (-42, 15), (-26, 15), (-12, 9), (-5.5, 0), (-4.4, -16)], 170); L = tr([mat(slab(o, 4, lambda P, N: lerp((222, 204, 166), (252, 244, 222), ss(-.4, .5, fbm(P * .09, 3))), 1.6, puff=.8, h=.6), 'wet')], (1, 1, -1), at=(0, 0, -4))
	c = (WOOD2 + 20); return Icon(L + [mat(swept([(-34, 0, 46), (-14, 0, 36), (0, 3, 27), (14, 0, 36), (34, 0, 46)], [1.2, 1.2], c, 10, 80), 'matte'), mat(ballp((0, 2, 27), 4.2, (70, 150, 230), 30), 'gem')] + [note((-34, 4, 4), 18), note((36, 4, 6), 20, double=True)] + arcs2(), [((0, 0, -6), 36, (90, 200, 255), .3)])
def arcs2(): return lum([ring(R, .9, (150, 226, 255), (0, 0, -14), a, b) for R in (42, 48) for a, b in ((-28, 14), (166, 208))])
def i34():
	b = body([(46, 1, 0, -1, 1, 2), (40, 4.5, .5, -4, 3.6, 2), (24, 7.4, .5, -7.4, 6, 2), (0, 7, .5, -7.5, 6, 2), (-24, 5.0, .5, -4.9, 3.8, 2), (-36, 3.3, .3, -3.1, 2.2, 2), (-43, 3.0, .2, -2.8, 1.0, 2)])
	def cl(P, N): e, h = fishscale(P, 2.8); return lerp((238, 244, 250), lerp((70, 150, 226), (26, 66, 160), ss(1, 6, P[:, 2])), ss(-3, 1.5, P[:, 2])) * (.86 + .14 * e)[:, None]
	fc = lambda P, u, v, r: lerp((90, 170, 236), (216, 240, 255), r * .75 + .15 * v); L = [mat(solid(b, (-46, -8, -10), (48, 8, 10), cl, .6), 'wet')]
	for y in (1, -1): L += [rayfin([(24, y * 6, 3), (18, y * 6.4, 2), (10, y * 6.2, 0)], [(10, y * 50, 22), (-12, y * 48, 18), (-22, y * 24, 6)], 13, fc, thick=.5, ray=.4, notch=.06), rayfin([(-1, y * 3.0, -6), (-8, y * 2.8, -5.6)], [(-11, y * 4.2, -15), (-19, y * 3.4, -9.5)], 10, fc, thick=.35, ray=.3, notch=.03)] + eye((37, y * 4.0, 2.6), (.2, y, .1), 2.7, (240, 214, 110), (40, 90, 180), .55)
	L += [rayfin([(-39, 0, -2.7), (-41, 0, 0), (-39, 0, 2.9)], [(-63, 0, -23), (-51, 0, -1), (-58, 0, 15)], 22, fc, thick=.5, ray=.3, notch=.02), rayfin([(-23, 0, -4.4), (-33, 0, -3.0)], [(-30, 0, -9.5), (-38, 0, -4.6)], 10, fc, thick=.35, ray=.3, notch=.03), rayfin([(-12, 0, 6.5), (-24, 0, 5)], [(-20, 0, 15), (-31, 0, 8)], 8, fc, thick=.4)]; F = tr(L, .86, rz=22, tilt=40, rx=24, at=(4, 0, 6))
	V = np.vstack([q.P for q in F]); v = V[V[:, 2].argmin()]; return Icon(F + splash(v + (0, 0, .6), 8, (110, 200, 246)))
def conch(col, lip, **k): return spiral(**{**dict(turns=6, H=64, W=11, r=17, g=.072, canal=.95, knob=.55, knobs=8, flare=1.4, col=col, lip=lip), **k})
def i35():	# the shell itself is the spring: water wells up in its throat, fills the mouth from lip to lip, runs down the spout and falls into a pool
	L = tr(conch(lace((226, 166, 112), (255, 238, 212), 10), (255, 130, 130)), tilt=-42, at=(0, 0, 6)); m = 44; rim = flat(L)[0].P[363 * m:364 * m]; at = lambda f: np.stack([np.interp(f % (2 * np.pi), np.linspace(0, 2 * np.pi, m + 1), np.r_[rim[:, i], rim[:1, i]]) for i in range(3)], -1)
	lv = np.linspace(.80, -.93, 80); C, H = [], []
	for s in lv: a, c = at(np.arcsin(s)), at(np.pi - np.arcsin(s)); C.append((a + c) / 2); H.append((a - c) / 2)	# straight across the mouth, spout end last
	C, H = np.array(C), np.array(H); tip = at(-np.pi / 2); d = (tip - C[-1]) / np.linalg.norm(tip - C[-1]); e = tip + d * 1.5 + (0, 3.0, .8); g = e + (-3.6, 1.2, -3.6); bed = -54.; n2 = 110
	path = spline([C[-1], (C[-1] + e) / 2 + (0, 1.6, .5), e, g, g + (-1.8, .4, -9), (g[0] - 2.6, g[1] + .6, bed)], n2)[1:]; f = np.linspace(0, 1, n2)[1:]; w0 = np.linalg.norm(H[-1]); h0 = H[-1] / w0; side = A(.93, .36, 0); o = []
	for q in f: v = lerp(h0[None], side[None] * np.sign(h0 @ side), ss(0, .35, A(q)))[0]; o.append(v / np.linalg.norm(v) * (w0 + (4.3 - w0) * float(ss(0, .3, A(q))[0])) * (1 - .18 * q))
	Cc = np.vstack([C, path]); Hh = np.vstack([H, o]); Hh = np.stack([nd.gaussian_filter1d(Hh[:, i], 9, mode='nearest') for i in range(3)], 1); Cc = np.stack([nd.gaussian_filter1d(Cc[:, i], 7, mode='nearest') for i in range(3)], 1); k = np.r_[np.zeros(len(C)), f]; r = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Cc, axis=0), axis=1))]; T = np.gradient(Cc, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; Nn = np.cross(T, Hh); Nn /= np.linalg.norm(Nn, axis=1)[:, None]; Nn *= np.where(Nn[:, 1:2] + .3 * Nn[:, 2:3] < 0, -1, 1); Nn = np.stack([nd.gaussian_filter1d(Nn[:, i], 9, mode='nearest') for i in range(3)], 1); Nn /= np.linalg.norm(Nn, axis=1)[:, None]; th = .7 + 2.3 * ss(-26, 26, r - r[len(C) - 1]); ph = np.linspace(0, 2 * np.pi, 120, endpoint=False)
	S = Cc[:, None] + np.cos(ph)[None, :, None] * Hh[:, None] + (np.sin(ph)[None] * th[:, None])[..., None] * Nn[:, None]; q = loft(S, lambda P, u, v: np.zeros((len(P), 3)), False); X = np.repeat(np.cos(ph)[None], len(Cc), 0).ravel(); Y = np.repeat(np.sin(ph)[None], len(Cc), 0).ravel(); D = np.repeat(r, 120); K = np.repeat(k, 120)
	nz = lambda a, c, z: noise(np.stack([X * a + .25 * np.sin(D * .16 + X * 2), Y * .4 + z, D * c], 1)); thr = ss(.13, .0, np.abs(nz(5, .045, 2.))) * .7 + ss(.10, .0, np.abs(nz(10, .07, 7.))) * .5; body = nz(2.4, .05, 4.); q.P = q.P + q.normals() * ((.30 * thr + .55 * body) * (.35 + .65 * ss(0, .3, K)))[:, None]
	if ((q.P - np.repeat(Cc, 120, 0)) * q.normals()).sum(1).mean() < 0: q.I = q.I[:, ::-1].copy()
	q.C = lerp(lerp((24, 104, 184), (104, 200, 246), ss(-.5, .5, body + .25 * ss(0, .3, K))), (246, 252, 255), np.clip(thr * ss(-.4, .3, body) + .5 * ss(.82, 1, K), 0, 1) * .9); q.C = lerp((8, 34, 70), q.C, ss(0, 26, D)); q.a = ss(-1, 12, D); q.soft = True; F = Cc[-1]
	R = np.random.RandomState(2); dr = [(F[0] + R.choice((-1, 1)) * (4.4 + abs(R.randn()) * 1.0), F[1] + R.uniform(-1, 2), bed + z, R.uniform(.25, .7), 1.4, (0, 0, 1)) for z in R.uniform(2, 20, 16)]
	return Icon(L + [mat(q, 'wet'), beads(dr, (150, 214, 248), 'liq', 14)] + splash((F[0], F[1], bed), 10, (90, 190, 240)), frame=L + [q, ballp((F[0], F[1], bed), (13, 2, 3), (0, 0, 0), 12)])

def locketheart(): t = np.linspace(0, 2 * np.pi, 120, endpoint=False); return [(16 * np.sin(a) ** 3 * 1.4, (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) * 1.4) for a in t]
def i36():
	o = locketheart(); i = [(x * .82, z * .82 + .4) for x, z in o]; H = lambda c: [mat(slab(o, 6, GOLD, 1.6, puff=.4, holes=[i]), 'metal'), mat(slab(i, 3, c, .8, (0, -.5, 0)), 'wet')]
	a = tr(H((170, 40, 90)), at=(24, 0, -8)) + [pearl((24, 5, -6), 9.5)]; b = tr([mat(slab(o, 6, GOLD, 1.6, puff=.8, disp=lambda P, N: -1.0 * ss(1.0, .3, np.abs(sdpoly(P[:, [0, 2]], i) + 2.5))), 'metal')], rz=-34, at=(-19.5, 6, -8)); return Icon(a + b + [mat(rod((0, 1, -13), (0, 1, 5), 2.2, GOLD), 'metal')] + bail((24, 1, 3)) + necklace((24, 1, 6), 26, 28) + [star4((36, 14, 10), 9)])
def trident(col=GOLD):	# cast in one piece
	F = [tube([(0, 0, -58), (0, 0, 14)], [2.6, 2.6], n=90), ball((0, 0, -59), (4, 4, 4.6)), tube([(0, 0, 4), (0, 0, 30), (0, 0, 50)], [3.4, 2.6, 2.1], n=60), ball((0, 0, 9), (5, 4.4, 5))] + [tube([(0, 0, 8), (s * 10, 0, 12), (s * 16.5, 0, 24), (s * 15, 0, 42)], [3.2, 3, 2.5, 2], n=90) for s in (1, -1)] + [slabf([(x - 5.4 * k, z - 3), (x, z + 19 * k), (x + 5.4 * k, z - 3), (x, z + 1)], 1.6, .5, .6) for x, z, k in ((0, 47, 1.15), (15, 38, 1), (-15, 38, 1))]
	return [mat(fuse([(g, col) for g in F], (-24, -7, -66), (24, 7, 72), 2.4, .5), 'metal'), mat(ballp((0, 3, 9), 4.4, (60, 210, 230), 40), 'gem')]
def i37(): return Icon(tr(trident(), tilt=-32) + [star4((28, 8, 47), 11)], [((18, 0, 30), 34, (255, 196, 60), .5)])
def jaw():
	L = [mat(swept([(-44, 0, 16), (-34, 14, -6), (0, 24, -20), (34, 14, -6), (44, 0, 16)], [6, 8, 9, 8, 6], lambda P, t: lerp((186, 166, 128), (240, 228, 198), ss(-.4, .5, fbm(P * .08, 3))) * (1 - .35 * ss(.05, .0, np.abs(noise(P * .09 + 3))))[:, None], 30, 110), 'matte')]; C = spline([(-44, 0, 16), (-34, 14, -6), (0, 24, -20), (34, 14, -6), (44, 0, 16)], 200)
	for i in np.linspace(14, 186, 13).astype(int): p = C[i]; k = 1 - .35 * abs(i - 100) / 100; L.append(tr([mat(slab([(-5.5, 0), (-2.6, 12), (0, 24), (2.6, 12), (5.5, 0), (0, -3)], 2, lambda P, N: lerp((222, 200, 156), (255, 252, 242), ss(0, 12, P[:, 2])), .7, puff=.5, h=.5), 'wet')], k, tilt=-(i - 100) * .22, at=p + (0, 0, 5))[0])
	return L
def i38(): return Icon(jaw() + [barnacle((-22, 28, -14), 4, (-.2, 1, -.2)), barnacle((20, 29, -16), 3.4, (.2, 1, -.2))], [((0, 0, 0), 42, (255, 180, 60), .5)], pitch=-14)
def i39():	# one iron casting, rusting
	c = (120, 126, 152); T = np.radians(np.linspace(200, 340, 40)); arc = np.stack([34 * np.cos(T), 0 * T, 32 * np.sin(T) + 4], 1); rg = lambda P: np.hypot(np.hypot(P[:, 0], P[:, 2] - 39) - 7, P[:, 1]) - 2.3
	F = [tube(arc, [2.6, 5, 6.2, 5, 2.6], n=160), tube([(0, 0, -29), (0, 0, 0), (0, 0, 32)], [6, 4.4, 4.2], n=90), tube([(-23, 0, 20), (0, 0, 22), (23, 0, 20)], [3.4, 4, 3.4], n=90), ball((-24, 0, 20), 5), ball((24, 0, 20), 5), rg] + [slabf(smooth([(s * 24, -17), (s * 21, -5), (s * 25, 2), (s * 39, 17), (s * 44, 1), (s * 42, -7), (s * 34, -13)][::s], 60), 4, .25, 1.6) for s in (1, -1)]
	q = mat(fuse([(g, c) for g in F], (-48, -8, -38), (48, 8, 52), 3, .6, lambda P, N: .5 * fbm(P * .16, 2)), 'metal'); q.C = lerp(q.C, (190, 108, 66), ss(.02, .30, fbm(q.P * .07, 3)) * .85); return Icon([q] + chain([(0, 0, 45), (4, 0, 54), (-2, 0, 66)], 4.4, 1.5, (160, 166, 188)) + [kelp([(14, 6, -30), (22, 7, -18), (15, 7, -6), (21, 6, 8)], 4)], aura=((120, 70, 230), 14, .6))
def fullmoon(c, r):
	"""The real full moon: grey highlands, dark smooth seas, hundreds of small craters and a few young ones with bright rays"""
	R = np.random.RandomState(4); q = ballp((0, 0, 0), 1, (0, 0, 0), 420); D = q.P / np.linalg.norm(q.P, axis=1)[:, None]; h = np.zeros(len(D)); lt = np.zeros(len(D)); ry = np.zeros(len(D)); K = R.randn(230, 3); K[:, 1] = np.abs(K[:, 1]); K /= np.linalg.norm(K, axis=1)[:, None]; w = D + .30 * np.stack([fbm(D * 3.4 + k, 5) for k in (3, 9, 17)], 1)
	sea = np.zeros(len(D))
	for x, z, s in ((-.38, .42, .30), (.12, .50, .22), (.36, .26, .24), (-.55, .02, .30), (.52, -.02, .17), (-.24, -.30, .19), (.70, .36, .10)): k = A(x, np.sqrt(1 - x * x - z * z), z); sea += np.exp(-1.1 * (np.arccos(np.clip((w @ k) / np.linalg.norm(w, axis=1), -1, 1)) / s) ** 2.6)
	sea = ss(.22, .62, sea + .22 * fbm(D * 8 + 1, 3))
	for m, k in enumerate(K):
		s = R.uniform(.012, .034) if m > 26 else R.uniform(.035, .075); d = np.arccos(np.clip(D @ k, -1, 1)) / s; f = 1 - .75 * ss(.2, .8, sea[np.argmin(d)]); h += f * s * (-.16 * ss(1, .5, d) + .10 * np.exp(-((d - 1.08) / .2) ** 2)); lt += f * (.30 * np.exp(-((d - 1.05) / .22) ** 2) - .20 * ss(1, .6, d))
	for k, s in (((.16, .62, -.70), .055), ((-.34, .92, .10), .032), ((.60, .72, -.34), .028)):	# rays
		k = A(*k) / np.linalg.norm(k); d = np.arccos(np.clip(D @ k, -1, 1)) / s; u = np.cross(k, (0, 1, .2)); u /= np.linalg.norm(u); a = np.arctan2(D @ np.cross(k, u), D @ u); ry += ss(9, 1, d) * ss(.9, 1.2, d) * ss(-.05, .45, noise(np.stack([np.cos(a) * 3.4, np.sin(a) * 3.4, d * .06], 1))) * .8; h += s * (-.18 * ss(1, .5, d) + .12 * np.exp(-((d - 1.08) / .2) ** 2)); lt += .5 * np.exp(-((d - 1.05) / .25) ** 2)
	C = lerp((206, 208, 214), (232, 233, 238), .5 + .5 * fbm(D * 7, 4)); C = lerp(C, (118, 124, 142), sea * (.80 + .15 * fbm(D * 9 + 2, 3))); C = lerp(C, (252, 252, 255), np.clip(lt + ry * (1 - .4 * sea), 0, .9)); q.C = lerp(C, (96, 100, 118), np.clip(-lt, 0, 1) * .8); q.P = A(*c) + D * (r * (1 + h))[:, None]
	if hasattr(q, 'Nn'): del q.Nn
	return mat(q, 'dull')


def clearwater(q, edge):
	"""Paints a body of water as a lens: it shows the scene upside down (dark above, moonlit below), with a thin dark rim and one small hard glint. Above the height `edge` it is a film that lets the ground show through"""
	N = np.zeros_like(q.P); f = np.cross(q.P[q.I[:, 1]] - q.P[q.I[:, 0]], q.P[q.I[:, 2]] - q.P[q.I[:, 0]])
	for t in range(3): np.add.at(N, q.I[:, t], f)
	N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; N = N * np.sign((N * (q.P - q.P.mean(0))).sum(1).mean()); x, y, z = N.T; hang = ss(edge + 5, edge - 6, q.P[:, 2]); lo = q.P[:, 2].min(); v = .45 * z + .55 * (2 * np.clip((q.P[:, 2] - lo) / 15, 0, 1) - 1)
	lens = lerp(lerp((62, 94, 136), (142, 176, 210), ss(.75, -.35, v)), (240, 248, 255), ss(.0, -.95, v - .25 * x) * ss(.08, .5, y)); lens = lerp(lens, (30, 52, 88), .8 * ss(.42, .08, y)); film = lerp(lerp((150, 172, 200), (60, 78, 112), ss(.1, .8, x - .3 * z)), (255, 255, 255), ss(.35, .75, -x + .4 * z))
	c = lerp(film, lens, hang); g = np.maximum(ss(.955, .985, N @ (A(-.42, .76, .50) / np.linalg.norm((-.42, .76, .50)))), .7 * ss(.985, .995, N @ (A(.40, .80, -.45) / np.linalg.norm((.40, .80, -.45))))); g = g * ss(edge - 5, edge - 8, q.P[:, 2]); q.C = lerp(c, (255, 255, 255), g); q.a = np.clip(lerp1(.34 + .5 * ss(.35, .8, np.abs(x)), .93, hang) + g, 0, 1); q.soft = True; return mat(q, 'glow')


def lerp1(a, b, t): return a + (b - a) * t


def i40():	# the moon weeps: water beads along its lower edge and sags into one drop about to fall (no strand down its face)
	c, r, g = A(0, 0, 12), 33., (112, 196, 255); e = c + A(0, .30, -.954) * r; z0 = e[2]; from scipy.interpolate import PchipInterpolator
	pr = np.array([(4, 11.5), (2, 9.2), (0, 7.2), (-2, 5.7), (-4, 4.9), (-6, 4.9), (-8.5, 5.9), (-11, 7.3)] + [(-14.6 + 8.2 * np.sin(t), 8.2 * np.cos(t)) for t in np.linspace(.14, -1.57, 24)])[::-1]; pz = np.linspace(pr[0, 0], 4, 600); pr = np.stack([pz, nd.gaussian_filter1d(PchipInterpolator(pr[:, 0], pr[:, 1])(pz), 9, mode='nearest')], 1)	# (radius by height: it clings wide to the moon, necks in and fattens under its own weight)
	pend = lambda Q: np.maximum(np.maximum((np.hypot(Q[:, 0] - e[0], Q[:, 1] - e[1]) - np.interp(Q[:, 2] - z0, pr[:, 0], pr[:, 1])) * .8, Q[:, 2] - z0 - 4), np.linalg.norm(Q - (e + A(0, 0, -14.6)), axis=1) - np.where(Q[:, 2] < z0 - 14.6, 8.2, 99))
	k = c + A(0, .62, -.785) * r; wet = lambda Q: smax(np.linalg.norm(Q - c, axis=1) - (r + .7), np.linalg.norm((Q - k) * (.8, 1, 1), axis=1) - 11, .8); q = clearwater(fuse([(pend, g), (wet, g)], A(-18, -8, z0 - 24), A(18, 40, z0 + 18), 3.0, .4), c[2] - r * .97); q.a = q.a * ss(z0 + 8.5, z0 + 1.5, q.P[:, 2] + .02 * q.P[:, 0] ** 2)	# (upwards it thins into a damp sheen)
	return Icon([fullmoon(tuple(c), r), q], [(tuple(c), 48, (170, 200, 255), .6)], pitch=-6)
def i41(): f = lambda P: cells(P, 5.4, 3); return Icon(heart((0, 0, -10), 60, lambda P, N: lerp((255, 176, 150), (226, 70, 74), ss(.8, 2.2, f(P)[0])), lambda P, N: .8 * ss(2.4, .8, f(P)[0]) + .8 * fbm(P * .09, 2), 'matte', .7) + coral((-15, -2, 12), 4, 38, (240, 104, 92), n=2, r=3.2, lean=-.25) + coral((15, -2, 12), 9, 38, (240, 104, 92), n=2, r=3.2, lean=.25), aura=((255, 90, 90), 12, .45))
def i42(): return Icon(wave((40, 62, 70), (90, 220, 130), (196, 236, 210)) + [pearl((10, 0, 42), 14, (50, 104, 84))], [((10, 0, 42), 28, (60, 240, 120), .6), ((0, 0, 0), 46, (40, 200, 90), .3)])
def i43():
	R = 31; dial = lambda P, u, v: np.tile((250, 244, 226), (len(P), 1)); L = [mat(tr([lathe([(0, -5), (R + 2, -5), (R + 4, -2), (R + 4, 2), (R + 2, 5), (R - 1, 5), (R - 2, 2.4)], GOLD, 110)], rx=-90)[0], 'metal'), tr([lathe([(R - 1.6, 2.3), (R - 1.7, 2.7), (0, 2.8)], dial, 90)], rx=-90)[0]]
	for i in range(32): a = i * np.pi / 16; k = 5 if i % 8 == 0 else 3 if i % 4 == 0 else 1.6; d = A(np.sin(a), 0, np.cos(a)); L.append(rod(d * (R - 3) + (0, 3, 0), d * (R - 3 - k) + (0, 3, 0), .55, (70, 60, 60), na=8))
	for i in range(8): a = i * 45; k = 19 if i % 2 == 0 else 11; L += tr([slab([(-3, 3), (0, k), (0, 0)], 1, (54, 110, 190), .2, h=.4), slab([(0, 0), (0, k), (3, 3)], 1, (150, 196, 236), .2, h=.4)], tilt=-a, at=(0, 3.2, 0))
	n = tr([mat(slab([(-3.6, 0), (0, 24), (3.6, 0)], 1.4, (226, 50, 46), .4, h=.45), 'wet'), mat(slab([(-3.6, 0), (0, -24), (3.6, 0)], 1.4, (240, 244, 250), .4, h=.45), 'wet'), mat(ballp((0, 1, 0), 3, GOLD, 24), 'metal')], tilt=-28, at=(0, 5, 0)); lid = tr([mat(lathe([(0, -2), (R + 1, -2), (R + 3, 0), (R + 1, 2.4), (R - 2, 2.4), (R - 5, .6), (0, .6)], GOLD, 110), 'metal')], rx=-10, at=(0, -14, 35))
	return Icon(tr(L + n, at=(0, 0, -10)) + lid + [mat(rod((-9, -2, 25), (9, -2, 25), 3.6, GOLD), 'metal')] + [mat(ballp((0, 7, -10), (R - 2, 3, R - 2), (220, 240, 255), 70), 'glass')] , [((0, 0, 0), 48, (255, 196, 70), .35)], pitch=-14)
def i44(): L = conch(lambda P, u, v: np.tile(GOLD, (len(P), 1)), GOLD, knob=.38); mat(L, 'metal'); return Icon(tr(L, tilt=62, at=(4, 2, -8)) + [sand((0, 0, -26), 50, 24, 7)] + coin((-24, 20, -20), 9, rx=26, rz=18) + coin((-36, 12, -22), 9, rx=70) + coin((30, 20, -21), 9, rx=70, rz=30) + [pearl((-10, 24, -19), 4.6), star4((8, 28, 10), 11)], [((0, 0, 4), 46, (255, 196, 60), .5)], pitch=-14)
def collar(x, y, z, r, s=0, n=150):
	"""A ring of fine froth where something round breaks the surface"""
	R = np.random.RandomState(s); return beads([(x + (r + abs(R.randn()) * .9) * np.cos(t), y + (r + abs(R.randn()) * .9) * np.sin(t), z + R.uniform(.2, 1.3), R.uniform(.25, .8)) for t in R.uniform(0, 6.28, n)], (246, 252, 255), 'dull', 9)


def i45():	# the kraken's arms rise out of one clear pool and hold its heart
	from icons_boons import sea, sunk
	z = -36.; L = heart((0, 0, 8), 58, lambda P, N: lerp((130, 18, 50), (214, 48, 82), ss(-.4, .5, noise(P * .09) + .3 * N[:, 2])), lambda P, N: .8 * fbm(P * .1, 2), 'gem', .7); c = (132, 76, 180)
	a = tentacle([(-33, 8, -50), (-34, 9, -36), (-33, 16, -14), (-10, 24, -5), (16, 23, 9), (34, 6, 19), (30, -8, 33), (14, -10, 41)], [8.4, 8, 7.6, 7, 5.6, 4.4, 3, .8], c, side=(.1, 1, -.2)) + tentacle([(33, 8, -50), (34, 9, -36), (32, 13, -20), (12, 22, -16), (-12, 20, -1), (-30, 10, 13), (-36, 0, 31), (-26, 0, 39)], [7.8, 7.4, 7, 6, 5, 4, 2.6, .8], c, side=(.1, 1, .2))
	return Icon(L + sunk(flat(a), z - 1) + sea(z, 10, 58, 40, A(40, 144, 214), 3) + [collar(-34, 9, z, 8.2, 1), collar(34, 9, z, 7.6, 2)], [((0, 0, 8), 40, (230, 40, 110), .55)], pitch=-22)
def slot0(): return Icon(scallop())
def slot1(): return Icon(oyster() + [pearl((2, 6, 14), 14)], pitch=-24)
def slot2():
	q = mat(solid(ball((0, 0, -4), (27, 17, 36)), (-29, -19, -42), (29, 19, 34), lambda P, N: lerp((30, 150, 140), (120, 236, 210), ss(-.4, .5, fbm(P * .06, 3) + .012 * P[:, 2])), .7), 'gem'); f = ball((0, 0, -4), (27, 17, 36)); L = [q]
	for z in (13, -4, -21): L.append(mat(swept([hit(f, (x, 0, z + 3 * np.sin(x * .22)), (0, 1, 0), 40)[0] for x in np.linspace(-24, 24, 30) if (x / 27) ** 2 + ((z + 7) / 36) ** 2 < .93], [.55, .55], GOLD, 12, 90), 'metal'))
	return Icon(L + [mat(lathe([(0, 28), (9, 28), (8, 32), (4, 35), (0, 35)], GOLD, 50), 'metal'), mat(ring(6.5, 1.9, GOLD, (0, 0, 41), n=60), 'metal')], aura=((50, 230, 200), 10, .45))


S = {f'i{k}': globals()[f'i{k}'] for k in range(1, 46)}
S.update({'slot0': slot0, 'slot1': slot1, 'slot2': slot2})
