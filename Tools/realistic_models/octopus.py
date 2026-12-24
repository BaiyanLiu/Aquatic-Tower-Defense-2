from kit import *
# a real octopus: the bag of the body behind and above a small head, raised eyes with bar pupils, a siphon, webbed arm roots, eight tapering arms with two rows of suckers
TOP, DEEP, PALE, WART, IRIS = [A(*c) for c in opt('pal', ((222, 104, 50), (170, 70, 36), (240, 190, 150), (246, 160, 86), (240, 208, 90)))]; CROWN = opt('crown', (238, 158, 58)); up = opt('raised', 1); rings = opt('rings'); N_ = 200
rs = np.random.RandomState(4); arms = []; tips = []; z = A(0, 0, 1); c0 = A(8, 0, 0)
def ground(a, L, s): o = A(np.cos(a), np.sin(a), 0); s = A(-np.sin(a), np.cos(a), 0) * s; return tube([c0 + o * 6 + z * 20, c0 + o * 15 + z * 18, c0 + o * 24 * L + z * 9 - s * 2, c0 + o * 34 * L + z * 3.5 + s * 5, c0 + o * 43 * L + z * 1.5 - s * 5, c0 + o * 50 * L + z * 2 - s * 1, c0 + o * 49 * L + z * 5 + s * 5, c0 + o * 43 * L + z * 6.5 + s * 4], [6.2, 6.0, 5.2, 4.1, 3.0, 2.0, 1.2, .35], n=N_)
for k, a in enumerate(np.radians((78, 118, 158))): arms += [ground(a, (1.0, 1.0, .98)[k], (1, -1, 1)[k]), ground(-a, (1.0, 1.0, .98)[k], (-1, 1, -1)[k])]
R_ = [[(12, 8, 21), (20, 18, 19), (24, 28, 24), (24, 34, 38), (19, 34, 54), (17, 30, 68), (20, 27, 78), (23, 26, 84)], [(14, 6, 20), (26, 12, 17), (37, 20, 24), (42, 25, 38), (40, 26, 53), (38, 23, 66), (41, 20, 75), (45, 18, 80)], [(2, 10, 21), (0, 24, 20), (-4, 38, 27), (-8, 45, 42), (-10, 44, 58), (-8, 39, 72), (-4, 37, 82), (0, 37, 88)]]
for q in R_[:up]:
	for s in (1, -1): t = tube([A(*p) * (1, s, 1) for p in q], [6.0, 5.6, 4.8, 3.9, 3.0, 2.4, 2.0, 1.7], n=N_); arms.append(t); tips.append(t.C[-1])
if up == 1 and not opt('nofront'): pass
ax = A(-.60, 0, .80); BC = A(-9, 0, 53); sd = A(.80, 0, .60)
def sac(P): q = P - BC; u, v, y = q @ ax, q @ sd, q[:, 1]; k = 1 - .10 * np.clip(u / 26, -1, 1); return smin(ball((0, 0, 0), (27, 20, 18))(np.column_stack([u, y * k, v * k])), ball((3, 0, 33), 11.5)(P), 6.0)
head = ball((9, 0, 28), (13, 13.5, 12)); brow = ball((12, 10, 36), (6.2, 5.5, 6))
def web(P): q = P - c0; r = np.hypot(q[:, 0], q[:, 1]); return np.maximum((np.abs(q[:, 2] - (22 - .021 * r ** 2)) - 1.5) * .75, r - 24)
fun = tube([(0, 13, 21), (6, 17.5, 20), (13, 19, 22)], [4, 3.2, 2.5])
def f(P):
	Y = np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]); d = smin(sac(P), head(P), 7.0); d = smin(d, brow(Y), 3.6); ar = np.minimum.reduce([a(P) for a in arms]); ar = smin(ar, web(P), 3.0); d = smin(d, ar, 5.0); return smin(d, smax(fun(P), 1.7 - np.linalg.norm(P - (13.4, 19.1, 22.2), axis=1), .6), 1.5)
AC = np.vstack([a.C for a in arms]); AT = cKDTree(AC); AR = np.concatenate([a.R for a in arms]); AU = np.tile(np.linspace(0, 1, N_), len(arms)); BM = opt('warts', 1.0)
def warts(P): d, _, w = cells(P, 3.6, 2); return ss(1.6, .2, d) * (w > .45) * w
def disp(P, N): r, i = AT.query(P); on = ss(.1, .25, AU[i]) * (r < AR[i] * 1.5); return ss(-.1, .4, N[:, 2]) * ss(5, 9, np.linalg.norm(np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]) - (14, 13.5, 37), axis=1)) * (1 - .65 * on) * BM * (.65 * warts(P) + .12 * fbm(P * .6, 2))
def col(P, N):
	c = lerp(TOP, DEEP, ss(-.1, .45, fbm(P * .075 + 1, 3)) * .85); r, i = AT.query(P); on = ss(.10, .22, AU[i]) * (r < AR[i] * 1.6); u = (P - BC) @ ax; c = lerp(c, CROWN, ss(4, 24, u + 6 * fbm(P * .1, 2)) * .8); d1, d2, w = cells(P, 4.6, 6); c = lerp(c, WART, ss(.3, 3, d2 - d1) * (w > .6) * .30); c = lerp(c, WART, warts(P) * .8 * ss(-.1, .4, N[:, 2]) * BM)
	if opt('stripes'): S = A(*opt('stripes')); hd = np.cos(u * .52 + .8 * fbm(P * .1, 2)); st = np.where(on > .4, np.cos(AU[i] * 46), hd); c = lerp(c, S, ss(-.12, .12, st) * .96)
	if rings:
		rr, inn = A(*rings[0]), A(*rings[1]); d, _, w = cells(P, rings[2] if len(rings) > 2 else 8.5, 3); q = rings[2] / 8.5 if len(rings) > 2 else 1; rad = (1.5 + 1.1 * w) * q; c = lerp(c, inn, ss(rad + 1.2 * q, rad + .7 * q, d)); c = lerp(c, rr, ss(.62 * q, .34 * q, np.abs(d - rad)))
	un = ss(-.15, -.65, N[:, 2]) * (P[:, 2] < 26) * (1 - .5 * on * (AU[i] > 2)); return lerp(c, PALE, un * .85) * (1 + .05 * noise(P * 1.8))[:, None]
out = [mesh(f, (-52, -60, -6), (62, 60, 94), .62, disp, col)]
for a in arms:
	n = N_; al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a.C, axis=0), axis=1))]; s = 15.0; side = 1; D = np.zeros((n, 3)); dn = A(0, 0, -1.0) if a.C[-1][2] < 20 else A(*(c0 + A(0, 0, 40) - a.C[60])); v = A(0, 0, -1.) - a.T[0] * (a.T[0] @ A(0, 0, -1.)); D[0] = v / np.linalg.norm(v)
	for i in range(1, n): v = D[i - 1] - a.T[i] * (a.T[i] @ D[i - 1]); D[i] = v / np.linalg.norm(v)
	while s < al[-1] - 1:
		i = min(int(np.searchsorted(al, s)), n - 1); R = a.R[i]; cr = .36 * R + .10; b = np.cross(a.T[i], D[i]); q = D[i] * .84 + b * side * .54; q /= np.linalg.norm(q); p = a.C[i] + q * R; prof = [(cr * .7, -.5 * cr), (cr, .10 * cr), (cr * .98, .42 * cr), (cr * .78, .52 * cr), (cr * .55, .30 * cr), (cr * .28, .06 * cr), (.02, .02 * cr)]
		t = np.linspace(0, 2 * np.pi, 12, endpoint=False); T2 = np.cross(q, a.T[i]); T2 /= np.linalg.norm(T2); T1 = np.cross(T2, q); X = np.vstack([p + r * (np.cos(t)[:, None] * T1 + np.sin(t)[:, None] * T2) + h * q for r, h in prof]); L = lerp(PALE, (255, 250, 240), .5); C = np.repeat(np.array([PALE, PALE, L, L, PALE, DEEP, DEEP * .8]), 12, 0); out.append(outward2(Piece(X, grid(12, len(prof), True), C), q)); s += 2 * cr * .62 + .12; side = -side
f0 = lambda P: smin(smin(sac(P), head(P), 7.0), brow(np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])), 3.6)
p, n = hit(f0, (12.5, 0, 37.5), (.42, 1, .12)); e = eye(p - n * .5, n, 4.1, IRIS, TOP, rim=(60, 30, 30), slit=(.62, .20), dome=.75, lid=.22, streak=.35); out += e + [flip(q) for q in e]
bc = opt('balls', ((198, 201, 206), (178, 183, 192)))
if bc:
	for i, q in enumerate(tips): p = q + A(1, 0, 6.2); w = sphere(p, 6.6, n=32); w.C = lerp(bc[i % len(bc)], A(*bc[i % len(bc)]) * .72, ss(-.1, .4, fbm(w.P * .3, 2))); out.append(w)
	for i, (y, h) in enumerate(opt('air', ())): w = sphere((14, y, h), 6.6, n=32); w.C = lerp(bc[(i + 2) % len(bc)], A(*bc[(i + 2) % len(bc)]) * .72, ss(-.1, .4, fbm(w.P * .3, 2))); out.append(w)
if opt('ink'):
	for x, y, h, r in ((-34, -8, 62, 9), (-42, 6, 70, 11), (-50, -6, 80, 12), (-38, 14, 82, 9), (-58, 10, 92, 13), (-46, -14, 96, 9), (-30, 4, 88, 7)): out.append(glass(sphere((x, y, h), r, n=26), (.03, .02, .05, .55)))
