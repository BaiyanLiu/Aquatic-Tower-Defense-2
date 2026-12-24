from kit import *
# humpback whale: flat knobbly snout over a wider bowed lower jaw, throat grooves back to the navel, eye just above the mouth corner, flippers a third of the body long with bumps on the front edge, small back fin on a hump, notched flukes
BZ = lambda x: 80 + 0.0042 * np.minimum(x + 4, 0) ** 2 - 0.0022 * np.maximum(x - 4, 0) ** 2	# the tail lifts, the head dips a little
T = body([(-70, 2.0, 0, -2.0, 1.5, 2), (-60, 4.4, 0, -4.8, 2.3, 2), (-46, 8.0, 0, -8.8, 4.8, 2), (-28, 13.2, 0, -14.0, 10.2, 2), (-10, 17.2, 0, -19.5, 16.2, 2), (8, 18.6, 0, -23.0, 19.6, 2), (24, 16.0, -1, -23.5, 19.6, 2.1), (38, 11.0, -3, -20.5, 17.2, 2.15), (50, 5.0, -5, -15.2, 12.8, 2.2), (57, 0.6, -6, -11.2, 8.0, 2.2), (60.5, -4.2, -7, -9.0, 0.1, 2.1)])
zm = lambda x: -4.2 - 7.8 * ss(37, 20, x) ** 1.3 + 0.02 * (x - 40)	# mouth line: straight along the snout, then dropping to its corner under the eye
flip_c = [(23, 14.5, -11), (20, 25, -15), (13, 38, -20), (3, 50, -25), (-6, 57, -29)]
FL = tube(flip_c, [5.6, 6.2, 5.6, 4.2, 1.0], (1, 0, 0.1), [0.42, 0.27, 0.24, 0.22, 0.25])
fl = tube([(-66, 0, 0), (-73, 7, 0.5), (-79, 17, 0.9), (-88, 27.5, 0.6)], [6.6, 7.6, 5.4, 1.1], (1, 0.25, 0), [0.24, 0.18, 0.17, 0.5])
dors = tube([(-17, 0, 13.0), (-24.5, 0, 17.4), (-30.5, 0, 18.4)], [5.5, 3.6, 0.6], (1, 0, 0.2), [0.4, 0.34, 0.3])
LE = FL.C[np.linspace(34, 150, 10).astype(int)] + np.array([1, 0, 0.1]) * (FL.R[np.linspace(34, 150, 10).astype(int)] * 0.93)[:, None]	# bumps along the front edge of the flipper
def un(P): Q = P.copy(); Q[:, 2] -= BZ(P[:, 0]); return Q
def g(Q):
	x, z = Q[:, 0], Q[:, 2]; y = np.abs(Q[:, 1]); up = ss(-1.0, 0.8, z - zm(x)) * ss(18, 34, x); W = Q.copy(); W[:, 1] = y * (1 + 0.20 * up); d = T(W); Y = np.column_stack([x, y, z])
	d = smax(d, -np.maximum(np.abs(z - zm(x)) - 0.45, 19.5 - x) - 0.0 * d + np.where(d < -1.6, -9, 0), 0.6); d = smin(d, dors(Q), 3.5); fp = FL(Y)
	for c in LE: fp = smin(fp, np.linalg.norm(Y - c, axis=1) - 1.25, 1.4)
	return smin(smin(d, fp, 4.0), fl(Y), 3.5)
def f(P): return g(un(P))
# the knobs on the head, each with a hair: a row down the middle of the snout, rows along its edges and along the lower jaw
K = [(x, 0.0, 1) for x in np.linspace(33, 57, 8)] + [(x, a, 1) for x in np.linspace(34, 56, 8) for a in (0.62, )] + [(x, 0.95, 1) for x in np.linspace(37, 57, 7)] + [(x, a, -1) for x, a in zip(np.linspace(36, 58, 8), [1.32] * 8)] + [(55, 1.8, -1), (57, 2.1, -1), (52, 1.75, -1)]
KP = []
for x, a, s in K:
	o = A(x, 0, BZ(x) - 5.5); p, n = hit(f, o, (0, np.sin(a), np.cos(a)), 40); KP.append(p)
KP = np.array(KP); KP = np.vstack([KP, KP * (1, -1, 1)]); KT = cKDTree(KP)
def ang(Q): return np.arctan2(np.abs(Q[:, 1]), -(Q[:, 2] + 3.0))
def pleat(Q):
	x, z = Q[:, 0], Q[:, 2]; a = ang(Q); m = ss(-12, 0, x + 6 * (a - .4)) * ss(59, 55, x) * ss(1.62, 1.45, a) * ss(-0.4, -2.4, z - zm(np.maximum(x, 20))) * ss(24, 20, np.abs(Q[:, 1])); return m, np.abs(np.sin(a * 15.0 + 0.25 * np.sin(x * 0.11)))
def disp(P, N):
	Q = un(P); m, r = pleat(Q); d, _ = KT.query(P); x, y, z = Q.T; kn = 0.0
	for i, c in enumerate(np.linspace(-34, -60, 7)): kn = kn + 0.55 * np.exp(-((x - c) / 1.5) ** 2 - (y / 1.6) ** 2) * (z > 0)	# knuckles down the tail stock
	bl = 0.0
	for s in (-1, 1): bl = bl - 0.7 * np.exp(-((y - s * (1.2 + 0.10 * (28.5 - x))) / 0.42) ** 4) * ss(25.2, 26, x) * ss(31.5, 30.5, x) * (z > 5)
	bl = bl + 0.9 * np.exp(-(np.hypot(x - 29, y * 0.9) - 4.2) ** 2 / 1.6) * ss(27, 31, x) * (z > 5)	# the two nostrils of the blowhole and the splash guard ahead of them
	return -0.85 * m * (1 - r) ** 1.6 + 0.10 * m + 0.95 * np.exp(-(d / 1.15) ** 2) + kn + bl + 0.10 * fbm(P * 0.35, 2)
V = paint_of(.66); BK, MID, WH = V(40, 112, 226), V(84, 178, 250), V(243, 246, 247)
def col(P, N):
	Q = un(P); x, z = Q[:, 0], Q[:, 2]; y = np.abs(Q[:, 1]); w = fbm(P * 0.09 + 2, 3); c = lerp(BK, MID, ss(-0.1, 0.5, w) * 0.65); c = lerp(c, BK * 0.8, ss(8, 17, z)); m, r = pleat(Q)
	be = ss(-7, -14, z + 5 * w) * ss(-40, -20, x) * ss(24, 20, y); c = lerp(c, WH, be * 0.95); c = lerp(c, lerp(WH, V(206, 214, 222), ss(0, .5, fbm(P * .2))), m * ss(-5, -11, z + 4 * w) * 0.95); c = lerp(c, c * 0.42, m * ss(0.42, 0.08, r))
	df = FL(np.column_stack([x, y, z])); on = ss(2.2, 0.4, df) * ss(20, 25, y); fw = lerp(WH, BK, ss(-.25, .25, N[:, 2]) * (0.8 + 0.2 * ss(-.3, .1, fbm(P * 0.13 + 9, 3)))); c = lerp(c, fw, on * ss(21, 30, y + 3 * w))
	tl = ss(-68, -73, x) * ss(-0.2, -0.6, N[:, 2]); c = lerp(c, lerp(WH, BK, ss(0.0, 0.25, fbm(P * .16 + 5, 3))), tl * 0.9)
	d, _ = KT.query(P); c = lerp(c, MID * 1.25, ss(1.5, 0.7, d) * 0.6); d1, _, q = cells(P * (0.35, 1, 1), 5.0, 11); c = lerp(c, MID * 1.35, ss(0.55, 0.25, d1) * (q > 0.72) * ss(-6, 0, z) * 0.45)	# old scars
	bl = sum(np.exp(-((Q[:, 1] - s * (1.2 + 0.10 * (28.5 - x))) / 0.5) ** 4) for s in (-1, 1)) * ss(25.2, 26, x) * ss(31.5, 30.5, x) * (z > 5); c = lerp(c, (14, 16, 20), bl * .9); c = lerp(c, (16, 18, 24), ss(0.75, 0.4, np.abs(z - zm(x))) * ss(19, 21, x) * (y > 1)); return c * (1 + 0.06 * noise(P * 0.8))[:, None]
out = [mesh(f, (-96, -62, 40), (64, 62, 122), 0.62, disp, col)]
p, n = hit(f, (19.5, 0, float(BZ(19.5)) - 6.6), (0.10, 1, 0.0)); lid = lerp(BK, MID, .55); e = eye(p - n * .25, n, 1.45, (70, 46, 34), lid, pupil=0.55, dome=0.75, lid=0.34, streak=.2); out += e + [flip(q) for q in e]
rs = np.random.RandomState(2)	# acorn barnacles in little crowds: chin, flipper tips and edge
for o, d, k, sp in ((A(56, 0, float(BZ(56)) - 9), (0.55, 0.45, -1), 9, 3.0), (A(48, 0, float(BZ(48)) - 9), (0, 1, -0.75), 5, 2.4), (A(4, 49.5, float(BZ(4)) - 24.6), (0, 0, 1), 5, 2.2), (A(57, 0, float(BZ(57)) - 8), (0.6, 0.8, -0.5), 4, 2.0)):
	for i in range(k):
		v = f(o[None])[0]; q = o + rs.normal(0, sp * 0.5, 3) * (1, 1, .3); p, n = hit(f, q, d, 40); r = rs.uniform(.45, .8); s = swept([p - n * .3, p + n * r * .55, p + n * r * 1.0], [r * 1.25, r, r * .62], lambda P, t: lerp((214, 208, 190), (90, 84, 78), ss(.93, 1, t)) * (0.85 + 0.15 * np.sin(np.arange(len(P)) * 2.1))[:, None], 9, 5, chord=(1, .3, 0)); out += [s, flip(s)]
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (90, -8), (215, -5), (60, 25))); base = [m for m in atdm.read(ROOT + '/Content/ATDModels/Humpback.atdm') if m.pivot in (0, 5)]; save(sys.argv[2] + '/Humpback.atdm', {1: (out, (0, 0, 0))}, base, scale=0.84, shift=(4, 0, -4), lift=0.66)
