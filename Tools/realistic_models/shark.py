from kit import *
# sharks from real proportions. thresher: short snout, big eye, small closed mouth, a small upright top fin with a round tip, sickle side fins, a tail as long as the body. megalodon: a huge white-shark build with an open jaw of triangular teeth and a crescent tail
BIG = opt('kind', 'thresher') == 'megalodon'; BLUE, DEEP, WHT, IRIS = [A(*c) for c in opt('pal', ((50, 150, 246), (24, 92, 206), (250, 252, 255), (255, 226, 110)))]
if BIG:
	rows = [(-94, 9.5, 5.6, 1.5, 3.4, 2), (-82, 11.5, 5.4, -1, 5.2, 2), (-62, 18, 4.6, -9, 9.5, 2), (-38, 26, 4, -18, 16, 2), (-10, 33.5, 3.4, -25, 22.5, 2), (18, 36, 3, -27.5, 25.5, 2), (44, 33, 3.4, -25, 24.4, 2.05), (64, 27.5, 4.5, -19, 20.5, 2.1), (80, 20.5, 5.6, -8, 14.5, 2.1), (91, 13.5, 6.4, 0, 7.5, 2.1), (97, 7.2, 6.2, 5, .1, 2)]
	tail = [([(-90, 0, 6), (-104, 0, 24), (-122, 0, 50), (-138, 0, 74)], [8.5, 11, 7.5, 1.4], [.2, .15, .16, .4]), ([(-90, 0, 5), (-103, 0, -12), (-117, 0, -32), (-128, 0, -48)], [7.5, 9, 5.5, 1.3], [.2, .16, .18, .4])]
	fins = [([(2, 0, 30), (-8, 0, 46), (-20, 0, 60), (-29, 0, 70)], [19, 14, 8, 1.8], (1, 0, .1), [.17, .15, .16, .4]), ([(-60, 0, 16), (-67, 0, 22), (-72, 0, 25)], [5, 3.6, .8], (1, 0, .1), .2), ([(-60, 0, -6), (-67, 0, -12), (-72, 0, -15)], [5, 3.6, .8], (1, 0, .1), .2)]
	pair = [([(28, 17, -12), (18, 34, -20), (2, 52, -28), (-14, 66, -33)], [13, 12, 8, 1.6], (1, 0, .1), [.18, .15, .17, .4]), ([(-36, 9, -14), (-44, 15, -20), (-51, 20, -23)], [7, 5, .9], (1, 0, .1), .2)]; gx = np.linspace(40, 25, 5); gz, gh = 0, 15; EY, ER = (76, 0, 13.5), 3.4; bx = ((-145, -72, -52), (100, 72, 78)); H = .6; HK = .85; ln = lambda x: -5 + 4 * ss(-40, -90, x) + 6 * ss(60, 85, x); k0 = 5.0
else:
	rows = [(-47, 22.7, 21, 19.3, 1.7, 2), (-40, 23.9, 21, 18, 2.9, 2), (-28, 26.7, 20.6, 14.4, 5.4, 2), (-12, 29.8, 19.6, 10.4, 8.5, 2), (4, 31.2, 19, 8.0, 10.2, 2), (18, 30.6, 18.8, 8.2, 10.0, 2), (30, 28.4, 18.8, 10.2, 8.5, 2), (40, 25.3, 19.2, 13.4, 6.1, 2), (47.5, 22.6, 19.6, 16.6, 3.6, 2), (53, 20.4, 19.6, 18.8, .1, 2)]
	tail = [([(-42, 0, 21.6), (-50, 0, 26.5), (-60, 0, 37), (-73, 0, 48.5), (-90, 0, 58.5), (-108, 0, 65), (-124, 0, 67.5)], [3.0, 5.0, 5.4, 4.7, 3.7, 2.6, .5], (.6, 0, -.8), [.4, .24, .17, .17, .2, .3]), ([(-44, 0, 20.6), (-51, 0, 14.5), (-58, 0, 6.5)], [3.4, 3.6, .5], (.8, 0, .6), .17)]
	fins = [([(.5, 0, 28), (-2.8, 0, 35), (-6.2, 0, 40.4), (-8.6, 0, 43.4)], [6.0, 4.7, 3.2, 1.5], (1, 0, .1), [.22, .2, .2, .34]), ([(-32, 0, 24.6), (-36, 0, 27.4), (-39.5, 0, 28.4)], [2.4, 1.5, .4], (1, 0, .1), .22), ([(-32, 0, 14.6), (-36, 0, 11.6), (-39.5, 0, 10.4)], [2.4, 1.5, .4], (1, 0, .1), .22)]
	pair = [([(18, 7.5, 12.5), (11, 19, 9.5), (-1, 33, 6), (-17, 45, 3.4)], [6.6, 6.0, 4.0, .6], (1, 0, .1), [.2, .16, .16, .4]), ([(-18, 4, 13), (-23, 9, 9.5), (-29, 12.5, 7.6)], [4.0, 2.9, .6], (1, 0, .1), .18)]; gx = np.linspace(27, 17.5, 5); gz, gh = 18.4, 6.2; EY, ER = (40.2, 0, 21.4), 2.25; bx = ((-128, -48, -2), (55, 48, 72)); H = .3; HK = .42; ln = lambda x: 15.4 + 4 * ss(-20, -42, x) + 3.2 * ss(36, 50, x); k0 = 2.2
def fin(pts, r, chord, flat, n=160):
	"""A tube() blade that runs on straight into the body, as far as it is wide. Its root is square to its swept-back line, so without that the front corner would stand off the skin"""
	C = spline(pts, n); t = np.linspace(0, 1, n); R = PchipInterpolator(np.linspace(0, 1, len(r)), r)(t); Fl = np.interp(t, np.linspace(0, 1, np.size(flat)), np.atleast_1d(flat)); d = C[0] - C[1]; h = np.linalg.norm(d); m = int(r[0] / h) + 1
	C = np.vstack([C[0] + d * np.arange(m, 0, -1)[:, None], C]); R, Fl = np.r_[np.full(m, R[0]), R], np.r_[np.full(m, Fl[0]), Fl]; n += m; T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; tree = cKDTree(C); c = np.asarray(chord, float); c = c - T * (T @ c)[:, None]; c /= np.linalg.norm(c, axis=1)[:, None]; w = np.cross(T, c)
	def f(P):
		_, i = tree.query(P); q = P - C[i]; al = np.einsum('ij,ij->i', q, T[i]); a = np.where((i == 0) | (i == n - 1), al, 0); th = Fl[i] * R[i]; l = np.linalg.norm(q, axis=1) + 1e-9
		rho = np.sqrt((np.einsum('ij,ij->i', q, c[i]) / R[i]) ** 2 + (np.einsum('ij,ij->i', q, w[i]) / th) ** 2 + (a / np.maximum(th, .2)) ** 2) + 1e-9; return np.maximum(l - l / rho, -th)
	return f
F = body(rows); Tl = [tube(q[0], q[1], q[2] if len(q) > 3 else ((.8, 0, .6) if i == 0 else (.8, 0, -.6)), q[-1]) for i, q in enumerate(tail)]; Fi, Pa = ([fin(*q) for q in L] for L in (fins, pair))
if BIG: jaw = ball((65, 0, -15), (21, 15.5, 8.5)); MC, MR = A(64, 0, -8), A(27, 18.5, 7.6)
def f(P):
	Y = P * (1, 1, 1); Y[:, 1] = np.abs(P[:, 1]); d = F(P)
	if BIG:
		d = smin(d, jaw(P), 5); q = P - MC; a = -.10; X = q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a); Zz = q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a); h = MR[2] * ss(-4, 20, X); d = smax(d, np.minimum(h - np.abs(Zz), X + 2), 1.0) if False else smax(d, -np.maximum(np.abs(Zz) - h, -d - 7.5), .8)
	elif 0: zz = 13.2 + .55 * np.abs(P[:, 1]) * 0; d = smax(d, -np.maximum(np.abs(P[:, 2] - (12.4 + .28 * (P[:, 0] - 36))) - .5, np.abs(P[:, 0] - 35.5 + .10 * P[:, 1] ** 2) - 3.6) + np.where(d < -1.4, -9, 0), .4)
	for g in Tl + Fi: d = smin(d, g(P), k0)
	for g in Pa: d = smin(d, g(Y), k0)
	return d
def gl(P):
	x, z = P[:, 0], P[:, 2]; s = 0
	for i, g in enumerate(gx): s = np.maximum(s, np.exp(-((x - g + .10 * (z - gz) + .02 / HK * .4 * (z - gz) ** 2 * .3) / (.55 * HK / .42)) ** 2) * ss(gh, gh * .75, np.abs(z - gz)))
	return s
U = lambda P: np.hypot((P[:, 0] - 39) / 5.6, P[:, 1] / 4.3)	# the thresher's mouth: small and closed, a short crescent under the snout with no teeth showing
us = lambda P, w, N: np.exp(-((U(P) - 1) / w) ** 2) * ss(37.4, 39, P[:, 0]) * ss(.15, -.15, N[:, 2])
def disp(P, N): return (0 if BIG else -.6 * us(P, .13, N) + .2 * np.exp(-((U(P) - .72) / .16) ** 2) * ss(37.4, 39.4, P[:, 0]) * ss(.1, -.2, N[:, 2])) - 1.1 * HK / .42 * .7 * gl(P) * ss(.35, .7, np.abs(N[:, 1])) + .05 * fbm(P * .4, 2)
def col(P, N):
	x, z = P[:, 0], P[:, 2]; y = np.abs(P[:, 1]); w = fbm(P * (.05 if BIG else .13) + 3, 3); L = 3 if BIG else 1.3; c = lerp(BLUE, DEEP, ss(-.1, .4, fbm(P * .06 + 9, 3)) * .6 + .3 * ss(.3, 1, N[:, 2])); wl = ss(L * .5, -L * .5, z - ln(x) + w * L * 2.6)
	tb = Tl[0](P) < (2 if BIG else .8); wl = wl * (1 - (tb & (x < rows[0][0] + 6))); wl = np.where((Tl[1](P) < .8) & (x < rows[0][0]), wl * .3, wl)
	pf = np.minimum(Pa[0](np.column_stack([x, y, z])), Pa[1](np.column_stack([x, y, z]))) < .7; out_ = pf & (y > (24 if BIG else 9.5)); wl = np.where(out_, ss(.1, -.3, N[:, 2]) * .95, wl); c = lerp(c, WHT, wl)
	c = lerp(c, DEEP * .55, ss(.55, 1, y / (66 if BIG else 37)) * out_ * .8); c = lerp(c, c * .30, gl(P) * ss(.35, .7, np.abs(N[:, 1])) * .9)
	if BIG:
		q = P - MC; inn = ss(.3, -.6, F0(P)); c = lerp(c, (150, 44, 54), inn)
		st = np.sin(x * .20 + 1.6 * np.sin(z * .10) + 2.0 * w); c = lerp(c, (130, 222, 255), ss(.55, .8, st) * ss(ln(x) + 3, ln(x) + 13, z) * (1 - out_) * (1 - inn) * (y > -1)); c = lerp(c, (130, 222, 255), ss(.6, .95, y / 66) * out_ * .9); c = lerp(c, (130, 222, 255), ss(46, 66, np.abs(z)) * .9); sc = np.abs((x + .8 * z) % 41 - 20) < .5; c = lerp(c, WHT * .8, (sc & (noise(P * .06 + 2) > .25) & (z > 4)) * .4)
	else: c = lerp(c, (84, 58, 72), us(P, .10, N))
	mk = opt('mark')
	if mk: c = lerp(c, A(*mk), ss(.05, .3, fbm(P * .09 + 20, 3)) * ss(ln(x) + 6, ln(x) - 1, z) * ss(-44, -36, x) * ss(46, 40, x) * (1 - out_) * .95)
	return c * (1 + .05 * noise(P * (.5 if BIG else 1.2)))[:, None]
if BIG: F1 = lambda P: smin(F(P), jaw(P), 5); F0 = lambda P: F1(P) + .8
out = [mesh(f, *bx, H, disp, col)]
if BIG:	# rows of triangular serrated teeth on both jaws, standing in the gums
	ga = F1
	for s, n, L in ((1, 23, 6.2), (-1, 21, 5.4)):
		for a in np.linspace(-1.02, 1.02, n):
			d = A(np.cos(a), np.sin(a) * .86, 0); d /= np.linalg.norm(d); t = np.arange(0, 60, .2); Q = A(58, 0, -7) + t[:, None] * d; j = np.argmax(ga(Q) > -1.0); p = Q[j]; q = reach(f, p, (0, 0, s), 16)
			if q is None: continue
			l = L * (1 - .42 * abs(a) / 1.02); tw = np.cross(d, (0, 0, 1)); w = l * .42; tp = q - A(0, 0, s * l) - d * .3 * (0.5) ; out.append(swept([q + A(0, 0, s * .8), (q + tp) / 2, tp], [w, w * .62, .08], lambda P, t: lerp((226, 214, 190), (252, 250, 244), t), 10, 8, squash=.34, chord=tw))
p, n = hit(f, EY, (.12, 1, .04)); e = eye(p - n * ER * (.30 if BIG else .10), n, ER, (30, 30, 36) if BIG and not opt('iris') else lerp(IRIS, (40, 42, 54), .72), lerp(BLUE, DEEP, .5), pupil=.46 if BIG else .62, rim=(24, 24, 30) if BIG else BLUE * .7, dome=.62, lid=.12); out += e + [flip(q) for q in e]
p, n = hit(f, (90, 0, 4) if BIG else (45, 0, 18), (.5, 1, -.25)); ns = swept([p - n * .3, p + n * .1], [1.0, .7] if BIG else [.5, .36], (26, 26, 34)); out += [ns, flip(ns)]
