from kit import *
# a moray-shaped electric eel rising from the rocks: thick flat-sided neck, a hump behind small high eyes, long jaws of needle teeth, tube nostrils, a round gill hole, one fin from the nape down the whole back and no side fins
MAIN, DARK, BEL, IRIS, LT = [A(*c) for c in opt('pal', ((112, 130, 66), (66, 82, 42), (198, 194, 124), (236, 200, 90), (2.09, 2.09, .82)))]; GZ = opt('halo', .28)
PTS = [(4, 0, -6), (9, 0, 14), (9, 0, 34), (1, 0, 55), (-10, 0, 76), (-13, 0, 95), (-6, 0, 109), (7, 0, 114.5), (17, 0, 114)]
NK = tube(PTS, [15, 15.2, 14.8, 14.2, 13.4, 13, 12.8, 11.4, 9.5], (0, 1, 0), .999, 400) if False else tube(PTS, [14.2, 14.6, 14.6, 14.2, 13.4, 13.0, 12.6, 11.4, 9.6], n=400)
SN = body([(6, 124, 114, 105, 9, 2), (16, 122.4, 113.5, 106.6, 8.6, 2.1), (25, 118.6, 113, 109, 6.8, 2.2), (33, 115.4, 112.4, 110, 4.9, 2.2), (38.5, 112.8, 111.8, 110.8, .1, 2)]); JW = body([(8, 110, 106.5, 101.5, 7.6, 2), (18, 109, 105.6, 101.4, 7, 2.1), (28, 107.8, 105.4, 102.6, 5.4, 2.2), (35.5, 106.4, 105.6, 104.8, .1, 2)])
def f(P): d = NK(P * (1, 1.14, 1)); h = smin(SN(P), JW(P), .8); return smin(d, h, 4.0)
def side(P): _, i = NK.tree.query(P); D = np.column_stack([-NK.T[:, 2], 0 * NK.T[:, 0], NK.T[:, 0]]); return i / 399, np.einsum('ij,ij->i', P - NK.C[i], D[i]) / NK.R[i], i
def disp(P, N): t, v, _ = side(P); g = np.linalg.norm(np.column_stack([P[:, 0] + 9, np.abs(P[:, 1]) - 11, P[:, 2] - 92]) / (2.6, 4, 2.6), axis=1); return -1.0 * ss(1.1, .3, g) + .30 * np.exp(-(g - 1.3) ** 2 * 8) + .10 * fbm(P * .3, 2)
def col(P, N):
	t, v, _ = side(P); w = fbm(P * .11, 3); c = lerp(MAIN, DARK, ss(-.1, .35, w) * .75 + .35 * ss(.2, .9, v)); c = lerp(c, BEL, ss(-.35, -.85, v + .3 * w) * .85); d, _, h = cells(P, 3.4, 4); c = lerp(c, lerp(MAIN, BEL, .5), ss(1.0, .4, d) * (h > .5) * .45); g = np.linalg.norm(np.column_stack([P[:, 0] + 9, np.abs(P[:, 1]) - 11, P[:, 2] - 92]) / (2.6, 4, 2.6), axis=1); c = lerp(c, DARK * .4, ss(1.0, .6, g))
	lip = ss(1.2, .2, np.abs(P[:, 2] - 109.4)) * ss(9, 14, P[:, 0]) ; ins = lip * (SN(P) > -.2) * (JW(P) > -.2); c = lerp(c, (150, 44, 52), ss(.25, -.4, N[:, 2] * np.sign(P[:, 2] - 109.3) ) * ss(3.2, 1.6, np.abs(P[:, 2] - 109.3)) * ss(9, 13, P[:, 0])); return c * (1 + .05 * noise(P * 1.1))[:, None]
out = [mesh(f, (-31, -17, -8), (41, 17, 130), .5, disp, col)]
D = np.column_stack([-NK.T[:, 2], 0 * NK.T[:, 0], NK.T[:, 0]]); ii = np.linspace(355, 12, 22).astype(int); hs = 7.0 * np.sin(np.linspace(.12, 1, 22) * np.pi * .62) ** .6
out.append(rayfin([NK.C[i] + D[i] * (NK.R[i] - 1.4) for i in ii], [NK.C[i] + D[i] * (NK.R[i] + h) - NK.T[i] * 3 for i, h in zip(ii, hs)], 58, lambda P, u, v, r: lerp(lerp(DARK, MAIN, .3 + .4 * noise(P * .2)), BEL, ss(.82, .95, v) * .8) * (.80 + .26 * r)[:, None], sub=5, thick=1.6, ray=.26, notch=.05, ripple=.5, close=2))
for s, g, L in ((-1, SN, 2.7), (1, JW, 2.4)):	# needle teeth along both jaws
	for k, x in enumerate(np.arange(17, 35.5, 1.9) + (0 if s < 0 else .9)):
		w = np.interp(x, g.x, g.w) * .74; z = 110.4 if s < 0 else 107.4
		if w > .8:
			l = L * (1.25 if k % 3 == 0 else .8); t = swept([A(x, w, z - s * 1.2), A(x + .3, w, z + s * l * .5), A(x - .3, w * .96, z + s * l)], [.62, .40, .05], (246, 242, 222), 8, 9); out += [t, flip(t)]
p, n = hit(f, (22.5, 0, 116.4), (.15, 1, .42), 60); e = eye(p - n * .4, n, 3.3, IRIS, lerp(MAIN, DARK, .4), pupil=.42, rim=(34, 30, 20), dome=.68, lid=.17); out += e + [flip(q) for q in e]
for x, z, d in ((35.2, 113.6, (.9, .5, .3)), (25, 118.0, (.3, .5, 1))): p, n = hit(f, (x, 0, z - 1), d, 40); t = swept([p - n * .4, p + n * 1.2, p + n * 2.4], [.95, .8, .65], lambda P, t: lerp(MAIN, (230, 190, 90), ss(.4, .9, t)), 10, 9); out += [t, flip(t)]
def lamp(c, r): out.append(glow(sphere(c, r, n=18), LT)); out.append(glass(sphere(c, r * 1.35, n=18), (*np.minimum(LT, 1), GZ)))
for u in np.linspace(.10, .82, 9):	# light organs down both sides
	i = int(u * 399); p, n = hit(f, NK.C[i], (0, 1, 0), 40)
	for s in (1, -1): lamp(p * (1, s, 1) - n * (1, s, 1) * .9, 2.2)
if opt('dots'):
	rs = np.random.RandomState(3)
	for k in range(opt('dots')):
		i = rs.randint(20, 370); a = rs.uniform(-1.2, 1.25) * np.pi / 2; d = A(0, np.cos(a), 0) - D[i] * np.sin(a) * .9; p, n = hit(f, NK.C[i], d, 40)
		for s in (1, -1): out.append(glow(sphere(p * (1, s, 1), 1.25, n=12), LT))
if opt('horns'):
	for s in (1, -1): p, n = hit(f, (12, 0, 116), (0, .5 * s, 1), 40); t = p + A(-3, 3 * s, 11); out.append(swept([p - n, p + n * 4, t], [1.3, .8, .5], DARK, 10, 12)); lamp(t, 2.3)
sc = opt('grow', 1.0)
if sc != 1: out = place(out, sc, 0, (0, 0, 0), (0, 0, -6))
