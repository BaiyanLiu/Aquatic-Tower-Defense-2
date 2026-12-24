"""The world around the animals: kelp, boulders, seabed rocks, the spawn trench, the goal clam, what the towers throw and the item drops.
python -B world.py <out folder> [picture folder or -] [Name ...]   writes the .atdm files (copy them to Content/ATDModels)"""
from kit import *
import coralwall as cw
from coralwall import union, rockdisp, rockcol, barnacle, scatter, smunion
V = paint_of(.74); ORIG = ROOT + '/Saved/RealisticPreview/original_models/'
lin = lambda *c: tuple(float(x) for x in srgb2lin(np.array(c, float)))


def look_(pc, mat, c, flags=0, a=1.0):
	"""A part with a look of its own. mat 0 painted (keeps its paint; the look only tints it), 1 glow, 2 see-through; flag 1 turns gold on critical hits, flag 2 takes the item rarity's colour"""
	pc.look = (mat, (1., 1., 1., 1.) if mat == 0 else tuple(c) + (a,), flags)
	if mat: pc.C = np.tile(255 * np.clip(np.array(c, float), 0, 1) ** (1 / 2.2), (len(pc.P), 1))
	return pc


def scaled(L, k, at=(0, 0, 0), yaw=0.0): return place(L, k, yaw, at)


# ---------------- kelp ----------------
def blade(p, d, up, l, w, s, c0, c1):
	"""One long blade: ruffled along both edges, a midrib, drawn out to a point and trailing with the water"""
	R = np.random.RandomState(s); n = 15; t = np.linspace(0, 1, n); d = A(*d) / np.linalg.norm(d); up = A(*up); C = p + d * (l * t)[:, None] + up * (l * (.34 * t ** 2 - .50 * t ** 3))[:, None]; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
	b = np.cross(T, up); b /= np.linalg.norm(b, axis=1)[:, None]; N = np.cross(b, T); W = w * np.sin(np.pi * np.clip(t * .93 + .05, 0, 1)) ** .62 * (1 - .30 * t); W[-1] = .15; f0, f1 = R.uniform(5, 7, 2); g0, g1 = R.uniform(0, 6.28, 2); v = np.array([-1, -.55, 0, .55, 1, .55, 0, -.55]); sg = np.array([0, 1, 1.7, 1, 0, -1, -1.7, -1]); S = []
	for i in range(n):
		ruf = np.where(v > 0, np.sin(t[i] * f0 * 3.1 + g0), np.sin(t[i] * f1 * 3.1 + g1)) * np.abs(v) ** 2 * W[i] * .42; S.append(C[i] + b[i] * (v * W[i])[:, None] + N[i] * (ruf + sg * .26 * (1 - .5 * t[i]))[:, None])
	return loft(S, lambda P, u, q: lerp(lerp(c0, c1, ss(.1, 1, u) * .8 + .2 * noise(P * .25)), c0 * .72, .55 * ((np.abs(q - .25) < .02) | (np.abs(q - .75) < .02))) * (1 + .09 * noise(P * .9))[:, None])


def kelp(H, s, stems):
	R = np.random.RandomState(s); L = []; c0, c1, st = V(104, 142, 38), V(188, 190, 66), V(150, 138, 58)
	for i in range(13):	# the holdfast: a tangle of root-like fingers gripping the bottom
		a = i * 2.4 + R.uniform(-.3, .3); r = R.uniform(9, 16); o = A(np.cos(a), np.sin(a), 0); q = A(-o[1], o[0], 0) * R.uniform(-4, 4); L.append(swept([o * 1.5 + (0, 0, 9), o * r * .45 + q * .5 + (0, 0, 5.5), o * r + q + (0, 0, -.6)], [2.0, 1.5, .7], lambda P, t: lerp(st * .85, st * .55, t), 7, 7))
	L.append(mesh(lambda P: ball((0, 0, 5), (6, 6, 7))(P), (-9, -9, -4), (9, 9, 14), 1.2, lambda P, N: .8 * fbm(P * .3, 2), lambda P, N: lerp(st * .6, st * .9, ss(0, 10, P[:, 2]))))
	drift = R.uniform(0, 6.28); dv = A(np.cos(drift), np.sin(drift), 0)
	for k in range(stems):
		h = H * (1 if k == 0 else R.uniform(.52, .80)); a = drift + 2.1 * k + 1; o = A(np.cos(a), np.sin(a), 0); w = A(-o[1], o[0], 0); q = np.linspace(0, 1, 9); pts = [o * 2.5 * min(1, z * 6) + o * (13 * z + 5 * np.sin(z * 5 + k)) * (k > 0) + w * 9 * np.sin(z * 6.5 + k * 2) * z ** .5 + dv * 24 * z ** 2 * H / 220 + (0, 0, 7 + h * z) for z in q]
		C = spline(pts, 90); L.append(swept(pts, [1.9, 1.5, 1.2, .8], lambda P, t: lerp(st, lerp(st, c1, .5), t), 7, 34)); n = int(h / 11)
		for j in range(n):
			u = .10 + .88 * (j + R.uniform(-.2, .2)) / n; i = int(np.clip(u, 0, .985) * 89); p = C[i]; T = C[min(i + 1, 89)] - C[max(i - 1, 0)]; T /= np.linalg.norm(T); b = j * 2.4 + k + R.uniform(-.35, .35); out = A(np.cos(b), np.sin(b), 0); d = out * .80 + T * (.42 + .5 * u) + dv * .30; d /= np.linalg.norm(d); l = R.uniform(38, 54) * (1 - .36 * u) * (.75 + .35 * ss(0, .25, u))
			f = p + d * 3.2; L.append(swept([p, p + d * 1.6, f + d * .3], [.55, .5, .6], st, 6, 5)); g = sphere((0, 0, 0), (1.55, 1.55, 2.5), V(206, 184, 84), 10); ax = np.cross((0, 0, 1), d); sn = np.linalg.norm(ax); ax /= sn + 1e-9; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); M = np.eye(3) + sn * K + (1 - d[2]) * K @ K; g.P = g.P @ M.T + f + d * 1.2; L.append(g)	# (its gas float)
			L.append(blade(f + d * 3.0, d, A(0, 0, 1), l, l * .135, s * 100 + k * 40 + j, c0, c1))
		for j in range(4): d = (C[-1] - C[-4]) / np.linalg.norm(C[-1] - C[-4]) + A(*R.uniform(-.55, .55, 3)); L.append(blade(C[-1], d, A(0, 0, 1), R.uniform(15, 22), 2.6, s + 900 + j, c0, c1))
	return L


# ---------------- rocks ----------------
def boulders():
	s = 6; f = union([((-9, 5, 14), (27, 24, 20)), ((17, -8, 11), (22, 24, 18)), ((8, 22, 9), (19, 17, 14)), ((-22, -18, 8), (17, 15, 12)), ((-4, 3, 28), (15, 14, 11)), ((33, 12, 5), (11, 11, 9)), ((-34, 14, 5), (10, 12, 8)), ((6, -33, 4), (11, 9, 7))], 2.2); d = rockdisp(s)
	L = [mesh(f, (-52, -50, -3), (52, 50, 48), 1.0, d, rockcol(s))]; L += scatter(f, d, 12, s, (0, 0, 14), lambda p: p[2] > 5); R = np.random.RandomState(4)
	for x, y, n in ((-16, 14, 9), (20, -18, 8), (13, 17, 7)):	# tufts of sea grass and red weed in the cracks
		p = cw.topz(f, d, x, y); red = n == 8
		for i in range(n): a = i * 2.4; l = R.uniform(7, 12); o = A(np.cos(a), np.sin(a), 0); L.append(swept([p + o * .8 - (0, 0, 1), p + o * l * .25 + (0, 0, l * .6), p + o * l * .7 + (0, 0, l * .9)], [.75, .65, .12], lambda P, t: lerp(V(150, 44, 74), V(240, 120, 140), t) if red else lerp(V(60, 116, 52), V(150, 200, 90), t), 6, 7))
	return L


def rocks(i):
	R = np.random.RandomState(30 + i); s = 40 + 7 * i; B = [((-14, 4, 5), (24, 19, 15)), ((14, -6, 4), (20, 18, 12)), ((5, 17, 2), (14, 11, 8)), ((-35, -14, 1), (10, 9, 7)), ((36, 12, 1), (9, 10, 6)), ((-2, -26, 0), (8, 7, 5))]; B = [(A(*c) + A(*R.uniform(-6, 6, 2), 0), A(*r) * R.uniform(.82, 1.15)) for c, r in B]; f = union(B, 2); d = rockdisp(s)
	return scaled([mesh(f, (-58, -46, -3), (58, 44, 30), 1.1, d, rockcol(s))] + scatter(f, d, 6, s, (0, 0, 8), lambda p: p[2] > 3), .56)


BAS, BAS2, BAS3 = V(158, 150, 148), V(108, 104, 108), V(202, 190, 178)
def trench():
	"""A cleft in the reef: a rim of broken basalt round a hole that falls away into the dark, and scree spilling off the board's edge down to the seafloor"""
	R = np.random.RandomState(8); bs = []
	for i, a in enumerate(np.linspace(-np.pi + .62, np.pi - .62, 13)):
		r = 39 + R.uniform(-2.5, 3); q = R.uniform(8.5, 12.5); bs.append(((r * np.cos(a), r * np.sin(a), 1 + R.uniform(0, 3)), (q * R.uniform(.9, 1.2), q * R.uniform(.9, 1.2), q * R.uniform(.7, 1.25))))
	for i in range(26):	# broken pieces fallen about it
		a = R.uniform(-np.pi + .75, np.pi - .75); r = R.uniform(35, 47); q = R.uniform(3.5, 10); bs.append(((r * np.cos(a), r * np.sin(a), R.uniform(-1, 6)), (q * R.uniform(.8, 1.5), q * R.uniform(.8, 1.5), q * R.uniform(.7, 1.7))))
	for i in range(64):	# the scree
		t = (i + R.uniform(0, 1)) / 64; x = -46 - 104 * t + R.uniform(-6, 6); z = 0 - 84 * ss(.30, 1.0, t) * .98 - 2; w = 36 + 16 * t; q = R.uniform(6, 14); bs.append(((x, R.uniform(-w, w), z), (q * 1.1, q * 1.1, q * .85)))
	for t in np.linspace(0, 1, 10): bs.append(((-52 - 84 * t, 0, -11 - 80 * ss(.22, 1, t)), (18, 38 + 10 * t, 13)))
	F = [ball(c, r) for c, r in bs]; hole = lambda P: np.hypot(P[:, 0], P[:, 1]) - 27 - 3 * noise(np.stack([np.arctan2(P[:, 1], P[:, 0]) * 1.3, 0 * P[:, 0], 0 * P[:, 0]], 1) + 3)
	def f(P):
		d = F[0](P)
		for g in F[1:]: d = smin(d, g(P), 1.6)
		d = smax(d, -np.maximum(hole(P), -P[:, 2] - .2), 1.5); return np.where(P[:, 0] > -48, np.maximum(d, -P[:, 2] - 1), np.maximum(d, -P[:, 2] - 87))
	dd = rockdisp(17); dsp = lambda P, N: dd(P, N) * .95
	def col(P, N): h = dd(P, N); c = lerp(BAS, BAS2, ss(-.1, .3, fbm(P * .05 + 9, 3))); c = lerp(c, BAS3, ss(1.2, 3.2, h) * .6); c = lerp(c, BAS2 * .5, ss(-.4, -2.6, h) * .9); t = ss(.10, .24, fbm(P * .06 + 50, 3)) * ss(.4, .8, N[:, 2]); c = lerp(c, V(92, 150, 86), t * .7); r = np.hypot(P[:, 0], P[:, 1]); return lerp(c * (1 + .1 * noise(P * .8))[:, None], (8, 12, 28), ss(33, 25, r) * .9)
	L = [mesh(f, (-172, -66, -90), (60, 60, 26), 1.35, dsp, col)]
	a = np.linspace(0, 2 * np.pi, 72, endpoint=False); e = 1 + .06 * np.sin(3 * a + 1) + .04 * np.sin(7 * a); S = [np.stack([r * e * np.cos(a), r * e * np.sin(a), 0 * a + z], 1) for r, z in ((38, -.8), (37, 2.2), (30, 2.3), (24, 2.3), (17, 2.3), (9, 2.3), (1, 2.3))]; L.append(loft(S, lambda P, u, v: lerp((3, 6, 18), BAS2 * .55, ss(12, 36, np.hypot(P[:, 0], P[:, 1]) + 4 * noise(P * .12))), True))	# (the dark going down)
	return L + scatter(f, dsp, 8, 5, (0, 0, 6), lambda p: p[2] > 4 and np.hypot(p[0], p[1]) > 36)


# ---------------- the goal ----------------
def valve(R0, H, s, flip_=False):
	"""One half of a giant clam: deep folds that meet the other half's, frilled growth ridges outside, white porcelain inside"""
	n = 200; a = np.linspace(0, 2 * np.pi, n, endpoint=False); front = .5 + .5 * np.cos(a); fold = np.cos(a * 5 + (np.pi if flip_ else 0)) * (.25 + .75 * front); S = []; tag = []
	def rim(u, off):
		g = u ** 2.2; saw = (u * 11) % 1; rr = R0 * u * (1 + .055 * fold * g) + off * .9 + (.0 if off < 0 else 1.5 * saw ** 2 * ss(.15, .5, u)); z = H * u ** 2.6 + 5.2 * fold * g - off * (1 - .6 * u); return np.stack([rr * np.cos(a) * 1.0, rr * np.sin(a) * 1.10, z], 1)
	for u in np.linspace(.04, 1, 70): S.append(rim(u, 1.6)); tag.append(u)
	for u in np.linspace(.995, .04, 40): S.append(rim(u, -1.4)); tag.append(-u)
	tag = np.array(tag)
	def col(P, u, v): k = np.interp(u * (len(tag) - 1), np.arange(len(tag)), tag); o = lerp(V(226, 208, 178), V(168, 146, 126), ss(.3, 1, (np.abs(k) * 11) % 1) * .6 + .3 * fbm(P * .07, 3)); o = lerp(o, V(116, 158, 96), .55 * ss(.12, .3, fbm(P * .05 + 7, 3))); i = lerp(V(252, 248, 240), V(236, 214, 206), ss(.5, 1, np.abs(k))); return np.where((k > 0)[:, None], o, i) * (1 + .05 * noise(P * .7))[:, None]
	return loft(S, col)


def mantle(R0, H, flip_=False, w=8.5):
	"""The clam's living lip: a thick, waving blue frill along the folds, with darker eye-spots along its edge"""
	n = 240; a = np.linspace(0, 2 * np.pi, n, endpoint=False); front = .5 + .5 * np.cos(a); fold = np.cos(a * 5 + (np.pi if flip_ else 0)) * (.25 + .75 * front); wav = np.sin(a * 23 + 2 * np.sin(a * 3)); S = []
	for q in np.linspace(0, 2 * np.pi, 16, endpoint=False):
		x, y = np.cos(q), np.sin(q); rr = R0 * (1 + .055 * fold) - w * .42 + w * .62 * x; S.append(np.stack([rr * np.cos(a), rr * 1.10 * np.sin(a), H + 5.2 * fold + 2.2 * y + (1.3 + .9 * x) * wav * (.4 + .6 * (x > -.2))], 1))
	S.append(S[0]); S = np.array(S)
	def col(P, u, v): r = np.cos(u * 2 * np.pi); c = lerp(V(18, 92, 176), V(44, 196, 214), ss(-.6, .5, noise(P * (.35, .35, .2)) + .5 * r)); c = lerp(c, V(16, 34, 92), ss(.42, .62, noise(P * .62 + 3)) * .9); return lerp(c, V(150, 246, 220), ss(.82, .98, r) * .9)
	return loft(S, col, False)


def goal():
	lo = valve(44, 25, 1); L = [lo, mantle(43.5, 25)]; up = [valve(44, 25, 2, True), mantle(43.5, 25, True, 6.5)]; t = np.radians(-68)	# the upper half: turned over, then opened about the hinge at the back
	for q in up:
		P = q.P * (1, 1, -1); P[:, 2] += 50; P[:, 0] += 0; h = A(-44, 0, 25); P -= h; P = np.stack([P[:, 0] * np.cos(t) + P[:, 2] * np.sin(t), P[:, 1], -P[:, 0] * np.sin(t) + P[:, 2] * np.cos(t)], 1) + h + (3, 0, 1); q.P = P * (.98, .98, .98); q.I = q.I[:, ::-1].copy(); L.append(q)
	L.append(mesh(lambda P: ball((-41, 0, 23), (7, 20, 9))(P), (-52, -26, 8), (-28, 26, 36), 1.0, lambda P, N: .8 * fbm(P * .2, 2), lambda P, N: lerp(V(120, 84, 60), V(176, 136, 96), ss(-.3, .4, fbm(P * .2, 2)))))	# (the hinge)
	f = union([((A(np.cos(a), np.sin(a), 0) * 36 + (0, 0, 2)), (12, 12, 8)) for a in np.linspace(0, 6.28, 11)] + [((0, 0, 0), (38, 38, 7))], 3); d = rockdisp(61); L.append(mesh(lambda P: np.maximum(f(P), np.where(np.hypot(P[:, 0], P[:, 1] / 1.1) < 43, P[:, 2] - 27 * (np.hypot(P[:, 0], P[:, 1] / 1.1) / 45) ** 2.6 + 5.5, -99)), (-54, -54, -3), (54, 54, 16), 1.1, lambda P, N: .7 * d(P, N), rockcol(61)))	# (it sits in a bed of rock)
	return L


# ---------------- what the towers throw ----------------
def polyd(Q, o):
	"""Signed distance to a polygon in the plane: negative inside"""
	a = o; b = np.roll(o, -1, 0); d = np.full(len(Q), 1e9); ins = np.zeros(len(Q), bool)
	for p, q in zip(a, b):
		e = q - p; w = Q - p; t = np.clip((w @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(w - t[:, None] * e, axis=1)); c = ((p[1] > Q[:, 1]) != (q[1] > Q[:, 1])) & (Q[:, 0] < (q[0] - p[0]) * (Q[:, 1] - p[1]) / (q[1] - p[1] + 1e-12) + p[0]); ins ^= c
	return np.where(ins, -d, d)


def split(pc, inside, mat, c, flags):
	"""Gives the faces inside a zone a flat look of their own (for the parts that turn gold on critical hits)"""
	m = inside(pc.P)[pc.I].all(1); out = []; N = pc.normals()
	for k, F in ((0, pc.I[~m]), (1, pc.I[m])):
		u, inv = np.unique(F, return_inverse=True); q = Piece(pc.P[u], inv.reshape(-1, 3)); q.C = pc.C[u]; q.Nfix = N[u]; out.append(look_(q, mat, c, flags) if k else q)
	return out


def tooth():
	"""A shark's tooth: a leaning serrated blade on a two-lobed root"""
	R = np.random.RandomState(1); up = np.array([(-12, -5), (-9.5, 2), (-5, 9), (1, 15), (6, 19.5)], float); dn = np.array([(6, 19.5), (5.6, 13), (6.2, 6), (8.5, 0), (13, -5)], float); e = np.vstack([spline(up, 60), spline(dn, 60)[1:]]); T = np.gradient(e, axis=0); n = np.stack([-T[:, 1], T[:, 0]], 1); n /= np.linalg.norm(n, axis=1)[:, None]; k = np.arange(len(e)); e = e + n * (.34 * (k % 3 == 1) * ((k > 4) & (k < 114)))[:, None]
	bl = np.vstack([e, [(13, -7), (0, -4.5), (-12, -7)]]); rt = np.vstack([spline(np.array([(-13, -4), (-15.5, -9), (-12.5, -14), (-7, -13), (-3, -9.5), (0, -8.6), (3.5, -9.5), (8, -13), (13.5, -13.5), (16, -9), (13.5, -4), (6, -2.6), (0, -1.5), (-6, -2.6), (-13, -4)], float), 90)])
	fb = lambda P: np.maximum(polyd(P[:, :2], bl), np.abs(P[:, 2]) - 2.5 * np.sqrt(np.clip(-polyd(P[:, :2], bl) / 6.5, 0.004, 1))) * .7; fr = lambda P: np.maximum(polyd(P[:, :2], rt), np.abs(P[:, 2]) - 3.4 * np.sqrt(np.clip(-polyd(P[:, :2], rt) / 4.5, .004, 1))) * .7
	EN = (244, 238, 214); B = mesh(fb, (-15, -9, -4), (16, 22, 4), .34, None, lambda P, N: lerp(V(214, 202, 172), V(*EN), ss(-6, 3, P[:, 1]))); r = mesh(fr, (-18, -17, -5), (19, 1, 5), .38, lambda P, N: .28 * fbm(P * .5, 2) - .3 * ss(.5, .7, noise(P * .8)), lambda P, N: lerp(V(150, 112, 84), V(206, 170, 130), ss(-.3, .4, fbm(P * .25, 2))))
	return split(B, lambda P: P[:, 1] > 3.5, 0, lin(*EN), 1) + [r]


def spine():
	"""A lionfish spine in flight: a slim banded needle with a scrap of fin still on it and venom at the point"""
	p = [(-25, 0, -.8), (-8, 0, .5), (8, 0, .5), (25, 0, -.4)]; RD, WH = V(190, 42, 34), V(252, 238, 220); band = lambda x: ss(-.25, .25, np.sin(x * .62 + .4 * np.sin(x * .31)))
	L = [swept(p, [1.7, 2.3, 2.1, 1.6, .9, .12], lambda P, t: lerp(WH, RD, band(P[:, 0])) * (1 - .22 * (np.abs(P[:, 1]) < .5) * (P[:, 2] < 0))[:, None], 16, 70)]
	L.append(rayfin([(-25, 0, .6), (-14, 0, 1.6), (0, 0, 2.2), (9, 0, 2)], [(-33, 0, 7), (-24, 0, 11), (-10, 0, 9), (6, 0, 3.4)], 8, lambda P, u, v, r: lerp(lerp(V(226, 92, 70), V(255, 206, 178), ss(-.2, .3, np.sin(P[:, 0] * .9 + P[:, 2] * .6))), RD, r * .5), thick=.35, ray=.30, notch=.30, ripple=.5, close=1))
	L.append(sphere((-25, 0, -.8), (2.6, 2.1, 2.1), V(206, 74, 60), 14)); g = loft([np.stack([0 * a + x, r * np.cos(a), r * np.sin(a) - .3], 1) for a in [np.linspace(0, 2 * np.pi, 16, endpoint=False)] for x, r in ((15.5, .9), (17.5, 1.5), (20, 1.75), (22.5, 1.5), (25, .9), (28, .15))], lambda P, u, v: 0 * P); return L + [look_(g, 1, (.40, 1, .23), 1)]


def stone():
	f = union([((0, 0, 0), (8.2, 7.6, 7)), ((2.6, 1.8, 1.8), (5.4, 5, 4.6)), ((-2.8, -1.5, -1.6), (5.4, 5.2, 4.4))], 1); f0 = lambda P: np.minimum(ball((0, 0, 0), (8.2, 7.6, 7))(P), 9); K = 4.6; g = lambda P: smin(ball((0, 0, 0), (8, 7.4, 6.8))(P), smin(ball((2.8, 2, 2), (5.6, 5.2, 4.8))(P), ball((-3, -1.6, -1.6), (5.6, 5.4, 4.6))(P), 1.4), 1.4); d = rockdisp(73); dsp = lambda P, N: d(P * K, N) / K * 1.15; c = rockcol(73)
	B = mesh(g, (-12, -12, -11), (12, 12, 11), .30, dsp, lambda P, N: lerp(c(P * K + (0, 0, 60), N), V(206, 204, 200), .18)); zone = lambda P: np.abs(P @ A(.55, .35, .76) - 1.2 + 1.3 * noise(P * .35)) < .75 + .35 * noise(P * .7 + 4); L = split(B, zone, 0, lin(226, 218, 204), 1); R = np.random.RandomState(3)	# (a vein of quartz)
	for i in range(8): v = A(*R.randn(3)); v /= np.linalg.norm(v); p, n = hit(g, (0, 0, 0), v, 20); L.append(barnacle(p, n, R.uniform(.8, 1.35), i))
	return L


def bomb(form=None):
	"""The puffer in miniature; a form's one wears the form's colours (forms.py)"""
	from forms import FORMS
	src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'puffer.py'), encoding='utf-8').read(); g = {'__name__': 'bomb'}
	for x, y in FORMS['Puffer' + form]['edit'] if form else (): assert x in src, x; src = src.replace(x, y)
	exec(compile(src, 'puffer.py', 'exec'), g); return scaled(g['out'], .43, (1, 0, 1))


def jet():
	"""A spat jet of water: one smooth, clear body that swells at the head, thins out behind and breaks up into drops"""
	a = np.linspace(0, 2 * np.pi, 28, endpoint=False); X = np.linspace(-46, 45, 60); t = (X + 46) / 91; r = .5 + 6.6 * t ** 1.5 * np.sqrt(np.clip((1 - t) * 9, 0, 1)) + .55 * np.sin(t * 21) * (1 - t) * ss(0, .2, t); cy, cz = 1.3 * np.sin(t * 9) * (1 - t), 1.1 * np.cos(t * 8) * (1 - t); r[0] = r[-1] = .08
	def skin(k, dx=0): return loft([np.stack([0 * a + x + dx, y + k * q * (1 + .06 * np.sin(2 * a + x * .16)) * np.cos(a), z + k * q * (1 + .06 * np.sin(2 * a + x * .16)) * np.sin(a)], 1) for x, q, y, z in zip(X, r, cy, cz)], lambda P, u, v: lerp(lerp(V(150, 220, 250), V(70, 164, 232), ss(0, .8, u)), V(236, 250, 255), .75 * ss(.18, .5, np.sin(v * 2 * np.pi * 3 + u * 9) + .8 * noise(P * (.10, .5, .5))) * (.35 + .65 * (1 - u))))
	W_ = V(196, 232, 252)
	core = skin(.80, -1); core.C = lerp(core.C, W_, ss(5, 32, core.P[:, 0])); L = split(core, lambda P: P[:, 0] > 33, 0, lin(112, 196, 246), 1) + [look_(skin(1.18), 2, (.78, .93, 1), 0, .30)]; R = np.random.RandomState(6)
	for i in range(9): x = -53 + 26 * R.uniform(0, 1); q = R.uniform(.4, 1.2); L.append(sphere((x, *(R.randn(2) * 1.5)), (q * 1.5, q, q), V(190, 234, 252), 10))
	return L


def quill():
	"""A porcupinefish spine stuck in the sand on its splayed root"""
	c0, c1 = V(172, 132, 72), V(250, 236, 190); L = [swept([(0, 0, -1), (.2, 0, 6), (1.0, 0, 15.5)], [1.75, 1.35, .75, .3], lambda P, t: lerp(lerp(c0, c1, ss(.05, .5, t)), V(120, 84, 50), ss(.72, .95, t) * .5) * (1 + .06 * noise(P * 1.2))[:, None], 10, 16)]
	for a in (0.4, 2.5, 4.6): L.append(swept([(0, 0, 1.6), (1.7 * np.cos(a), 1.7 * np.sin(a), .8), (3.7 * np.cos(a), 3.7 * np.sin(a), -.5)], [1.2, .9, .3], c0, 8, 7))
	return L + [look_(swept([(.85, 0, 13), (1.0, 0, 15.2), (1.15, 0, 18)], [.55, .8, .05], (0, 0, 0), 8, 7), 1, (.33, .70, .16))]


def splat():
	"""Spilled venom: a soft puddle with a few beads beside it"""
	a = np.linspace(0, 2 * np.pi, 32, endpoint=False); e = 1 + .16 * np.sin(2 * a + 1) + .09 * np.sin(3 * a); S = [np.stack([4.3 * k * e * np.cos(a), 4.3 * k * e * np.sin(a), 0 * a + z], 1) for k, z in ((1, .1), (.96, .45), (.8, .85), (.5, 1.1), (.05, 1.2))]; L = [look_(loft(S, lambda P, u, v: 0 * P), 2, (.30, .78, .21), 0, .5)]
	for x, y, q in ((4.9, 2.6, .8), (-4.6, 3.6, .6), (1.6, -5.2, .7)): L.append(look_(sphere((x, y, .3), (q, q, q * .6), n=10), 2, (.30, .78, .21), 0, .5))
	return L


# ---------------- the fish beyond the board ----------------
def fusilier():
	"""A small schooling reef fish: a slim blue body with a yellow back and tail, a silver belly, low fins and a deeply forked tail"""
	F = body([(-27, 1.7, .4, -1.0, .9, 2), (-20, 3.0, .3, -2.4, 1.6, 2), (-8, 6.6, 0, -6.4, 3.7, 2), (5, 8.2, 0, -8.0, 4.8, 2), (16, 7.0, 0, -7.0, 4.6, 2), (24, 4.2, -.3, -4.6, 3.2, 2), (29, .3, -.6, -1.4, .3, 2)]); B, BL, Y, SV = V(24, 120, 226), V(16, 84, 176), V(255, 208, 40), V(222, 238, 250)
	def disp(P, N): g = np.hypot(P[:, 0] - 23, P[:, 2] * .9) - 7.5; return -.3 * np.exp(-(g / .4) ** 2) * ss(22, 18, P[:, 0]) * ss(.3, .7, np.abs(N[:, 1]))
	def col(P, N):
		x, z = P[:, 0], P[:, 2] + .5 * noise(P * .3); c = lerp(SV, B, ss(-3.6, -1.6, z)); c = lerp(c, BL, .6 * np.exp(-((z - 1.2) / .6) ** 2)); c = lerp(c, Y, ss(3.8, 5.4, z - .30 * (x + 2)) * ss(17, 8, x)); return lerp(c, Y, ss(-15, -21, x + .5 * z))
	L = [mesh(F, (-29, -6, -10), (31, 6, 10), .34, disp, col)]; T, Bt = F.top, F.bot; fc = lambda c: (lambda P, u, v, r: c * (.8 + .28 * r)[:, None])
	xs = np.linspace(11, -19, 11); L.append(rayfin([(x, 0, T(x) - .9) for x in xs], [(x - 3, 0, T(x) + h) for x, h in zip(xs, (1.6, 3.8, 4.2, 4, 3.8, 3.6, 3.4, 3.2, 3, 2.6, 1.4))], 14, fc(Y), thick=.7, ray=.2, close=1))
	xs = np.linspace(-5, -19, 6); L.append(rayfin([(x, 0, Bt(x) + .9) for x in xs], [(x - 3, 0, Bt(x) - h) for x, h in zip(xs, (2, 3.6, 3.4, 3, 2.5, 1.4))], 9, fc(SV), thick=.7, ray=.2, close=1))
	zs = np.linspace(-1, 1, 9); L.append(rayfin([(-25.5, 0, .3 + 1.5 * z) for z in zs], [(-31 - 11 * abs(z) ** 1.3, 0, .3 + 11.5 * z) for z in zs], 17, fc(Y), thick=2.2, ray=.22, close=1))
	p, n = hit(F, (13, 0, -1.5), (0, 1, 0)); q = rayfin([p + A(.6, -.7, 1.2), p + A(0, -.7, 0), p + A(-.4, -.7, -1.2)], [p + A(-8, 3.5, 2), p + A(-9, 4, -.6), p + A(-5.5, 3, -3)], 9, fc(lerp(SV, B, .3)), thick=.5, ray=.18, close=1); L += [q, flip(q)]
	p, n = hit(F, (22.5, 0, .9), (.1, 1, .05)); e = eye(p - n * .3, n, 1.7, (236, 240, 244), (90, 120, 150), pupil=.6, rim=(30, 60, 110), dome=.6, lid=.1); return scaled(L + e + [flip(k) for k in e], .36, (1.2, 0, 0))


def farmanta():
	import manta
	return scaled(manta.out, 1.36, (-14, 0, -2))


# ---------------- item drops ----------------
def bubble(): return [look_(sphere((0, 0, 0), 18, n=48), 2, (.64, .71, .75), 2, .16), look_(sphere((-7.5, 7.5, 12.2), (2.6, 1.6, 1.2), n=16), 1, (1, 1, 1))]


def droppearl():
	n = 120; a = np.linspace(0, 2 * np.pi, n, endpoint=False); k = .5 + .5 * np.cos(a); rib = np.cos(a * 17) * k; S = []; tg = np.r_[np.linspace(.05, 1, 26), -np.linspace(1, .05, 18)]
	for u in tg: q = abs(u); o = .5 if u > 0 else -.4; rr = 11.5 * q * (.86 + .14 * k) * (1 + .03 * rib * q); S.append(np.stack([rr * np.cos(a), rr * np.sin(a), -10 + 5.5 * q ** 2.2 + .35 * rib * q ** 2 - o], 1))
	sh = loft(S, lambda P, u, v: lerp(lerp(V(214, 168, 150), V(246, 218, 196), .5 + .5 * np.sin(np.hypot(P[:, 0], P[:, 1]) * 2.2)), V(252, 244, 246), (u > 26 / 44) * 1.0)); q = sphere((0, 0, -1.2), 6.6, n=40); N = q.normals(); q.C = lerp(lerp(V(255, 250, 244), V(255, 214, 226), ss(-.2, .9, N[:, 0] * .6 - N[:, 2] * .5 + .3 * noise(q.P * .2))), V(206, 226, 252), ss(.1, 1, -N[:, 0] * .5 + N[:, 1] * .6)); return [sh, q]


def keepn(n, fn):
	return [m for i, m in enumerate(atdm.read(ORIG + n + '.atdm')) if fn(i, m)]


# name: (builder {pivot: pieces}, triangles of the painted part on each level, meshes kept from the old model)
def old(n, piv): return lambda: keepn(n, lambda i, m: m.pivot in piv)
MODELS = {
	'KelpShort': (lambda: {0: kelp(128, 3, 2)}, (12000, 6000, 2200), None), 'KelpMid': (lambda: {0: kelp(180, 5, 3)}, (18000, 8500, 3000), None), 'KelpTall': (lambda: {0: kelp(238, 9, 3)}, (22000, 10000, 3600), None),
	'Boulders': (lambda: {0: boulders()}, (36000, 14000, 5000), None), 'DecorRocks0': (lambda: {0: rocks(0)}, (27000, 10300, 4000), None), 'DecorRocks1': (lambda: {0: rocks(1)}, (27000, 10300, 4000), None), 'DecorRocks2': (lambda: {0: rocks(2)}, (27000, 10300, 4000), None),
	'DecorFish': (lambda: {0: fusilier()}, (11600, 4500, 1800), None), 'DecorManta': (lambda: {0: farmanta()}, (15200, 5900, 2400), None),
	'Trench': (lambda: {0: trench()}, (44000, 18000, 7000), None), 'Goal': (lambda: {0: goal()}, (60000, 24000, 9000), old('Goal', (1,))),
	'ShotArcherfish': (lambda: {0: jet()}, (6000, 4000, 2000), None), 'ShotRock': (lambda: {0: stone()}, (20000, 9000, 3500), None), 'ShotLionfish': (lambda: {0: spine()}, (9000, 5000, 2400), None), 'ShotThresher': (lambda: {0: tooth()}, (16000, 8000, 3500), None), 'ShotBomb': (lambda: {0: bomb()}, (38000, 15000, 6000), None),
	'Spines': (lambda: {0: quill(), 2: splat()}, (900, 420, 200), old('Spines', (1,))), 'DropPearl': (lambda: {0: droppearl() + bubble()}, (14000, 7000, 3000), None),
	'DropShell': (lambda: {0: bubble()}, None, old('DropShell', (0,))), 'DropCharm': (lambda: {0: bubble()}, None, old('DropCharm', (0,)))}
for f_ in ('Cluster', 'Lobber', 'Urchin', 'ChainBurst', 'DepthCharge', 'Barrage'): MODELS['ShotBomb' + f_] = (lambda f_=f_: {0: bomb(f_)}, (38000, 15000, 6000), None)


def bake(j):
	from rig import reduce_
	n, od, pd = j; f, tg, kp = MODELS[n]; G = f(); ms = []; allp = []
	for piv, L in G.items():
		allp += L; solid = [q for q in L if not hasattr(q, 'look')]; by = {}
		for q in L:
			if hasattr(q, 'look'): by.setdefault(q.look, []).append(q)
		def stack(L): b = np.cumsum([0] + [len(p.P) for p in L]); return np.vstack([p.P for p in L]), np.vstack([getattr(p, 'Nfix', None) if hasattr(p, 'Nfix') else p.normals() for p in L]), np.vstack([p.C for p in L]), np.vstack([p.I + o for p, o in zip(L, b)])
		def lods(P, N, C, I, T, raw):
			lv = [(P, N, C / 255, None, I)] * 3 if raw else reduce_(P, N, C, np.zeros(len(P)), I, [min(t, len(I)) for t in T]); o = []
			for p, n_, c, _, i in lv: l = atdm.Lod(); l.pos = p.astype(np.float32); n_ = n_ / np.maximum(np.linalg.norm(n_, axis=1), 1e-9)[:, None]; l.nrm = np.zeros((len(p), 4), np.int8); l.nrm[:, :3] = np.round(n_ * 127); l.col = np.zeros((len(p), 4), np.uint8); l.col[:, :3] = np.round(np.clip(c * 255, 0, 255)); l.idx = np.asarray(i)[:, ::-1].astype(np.uint32); o.append(l)
			return o
		if solid:
			P, N, C, I = stack(solid); C = 255 * (np.clip(C, 0, 255) / 255) ** .74; m = atdm.Mesh(); m.pivot = piv; m.solid = 1; m.looks = [{'color': [1.0] * 4, 'mat': 0, 'flags': 8 if n[:4] in ('Goal', 'Drop', 'Shot', 'Spin', 'Kelp') or n in ('DecorFish', 'DecorManta') else 0, 'vert': 1, 'pad': 0}]; q = np.unique(np.round(C / 48) * 48, axis=0); m.palette = [list(map(float, srgb2lin(x))) for x in q[np.linspace(0, len(q) - 1, 6).astype(int)]]; m.lods = lods(P, N, C, I, tg, len(I) <= tg[0] and n == 'Spines'); ms.append(m)
		for lk, Q in by.items():
			P, N, C, I = stack(Q); m = atdm.Mesh(); m.pivot = piv; m.solid = int(lk[0] == 0); m.looks = [{'color': list(map(float, lk[1])), 'mat': lk[0], 'flags': lk[2], 'vert': 0, 'pad': 0}]; m.palette = []; m.lods = lods(P, N, 255 * (np.clip(C, 0, 255) / 255) ** .74 if lk[0] == 0 else 0 * C, I, None if len(I) < 3000 else (len(I), len(I) // 2, len(I) // 4), len(I) < 3000); ms.append(m)
	keep = kp() if kp else []
	if n in ('DropShell', 'DropCharm'):	# the old bubble and its glints go (looks 0 and 1 of the mesh that isn't solid); the charm's gem is in the same mesh and stays
		for m in keep:
			if m.solid: continue
			for l in m.lods: l.idx = l.idx[l.col[l.idx[:, 0], 3] > 1]; use = np.unique(l.idx); to = np.zeros(len(l.pos), int); to[use] = np.arange(len(use)); l.idx = to[l.idx].astype(np.uint32); l.pos, l.nrm, l.col = l.pos[use], l.nrm[use], l.col[use]; l.col[:, 3] -= 2
			m.looks = m.looks[2:]
		keep = [m for m in keep if m.looks]
	atdm.write(f'{od}/{n}.atdm', keep + ms); al = np.vstack([q.P for q in allp]); txt = f'{n}: ' + ' '.join(str(sum(len(m.lods[k].idx) for m in keep + ms)) for k in range(3)) + f'  {al.min(0).round()} {al.max(0).round()}'
	if pd != '-': look([q for q in allp if not (hasattr(q, 'look') and q.look[0] == 2)], f'{pd}/{n}.png', views=((225, -35), (200, -12)), size=600)
	return txt


if __name__ == '__main__':
	from multiprocessing import Pool
	od, pd = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '-'; names = sys.argv[3:] or list(MODELS)
	with Pool(6) as p:
		for r in p.imap_unordered(bake, [(n, od, pd) for n in names], 1): print(r, flush=True)
