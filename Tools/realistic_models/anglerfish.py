from kit import *
# deep-sea anglerfish: a round soft body that is mostly mouth, a jutting lower jaw with long needle teeth, tiny eyes, small fins set far back and a rod growing from the snout with a glowing lure
BR, DK, PL, INN = A(224, 44, 50), A(140, 18, 50), A(255, 150, 80), A(150, 16, 60)
B = ball((-10, 0, 1), (33, 28.5, 31)); H = ball((14, 0, 7), (30, 31, 26)); J = ball((20, 0, -13), (31, 31, 18)); TL = tube([(-30, 0, 2), (-42, 0, 2), (-54, 0, 2)], [16, 8.5, 5.2], (0, 0, 1), .62)
BW = ball((22, 17, 27), (9, 7, 6))
def F(P): Y = np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]); return smin(smin(smin(smin(B(P), H(P), 9), J(P), 8), TL(P), 9), BW(Y), 5)
def gape(P):	# the mouth: a wedge open to the front, sloping up, its corners under the eyes
	x, y, z = P.T; m = -4 + .10 * x + .004 * np.abs(y) ** 2; h = 10.5 * ss(6, 34, x) ** .7 + .3; return np.maximum(np.abs(z - m) - h, 6.0 - x), m, h
def f(P): d = F(P); g, _, _ = gape(P); return smax(d, -np.maximum(g, -d - 9.0), 1.0)
def disp(P, N): d, _, w = cells(P, 6.0, 5); return .9 * ss(1.7, .3, d) * (w > .55) * w * ss(-2, 1, F(P) + 1.2) + .35 * fbm(P * .16, 2)
def col(P, N):
	w = fbm(P * .07, 3); c = lerp(BR, DK, ss(-.2, .3, w)); c = lerp(c, PL, ss(-6, -28, P[:, 2] + 5 * w) * .85); d, _, h = cells(P, 6.0, 5); c = lerp(c, (255, 206, 90), ss(1.8, .9, d) * (h > .55) * .95); d, _, h = cells(P, 2.4, 8); c = lerp(c, DK * .7, ss(.7, .3, d) * (h > .6) * .6); inn = ss(-.9, -2.2, F(P)); c = lerp(c, (255, 90, 110), ss(-.2, -.9, F(P)) * (1 - inn) * .8 * ss(4, 8, P[:, 0])); return lerp(c, INN * (1 - .5 * ss(-3, -8, F(P)))[:, None], inn)
out = [mesh(f, (-58, -36, -36), (54, 36, 38), .75, disp, col)]
rs = np.random.RandomState(5)	# long curved teeth of mixed length that lean inward
for s, n, L in ((1, 19, 9.5), (-1, 17, 13)):
	for i, a in enumerate(np.linspace(-1.28, 1.28, n)):
		d = A(np.cos(a), np.sin(a) * .95, 0); t = np.arange(0, 60, .2); o = A(10, 0, 0); m = -4 + .10 * (o[0] + t * d[0]) + .004 * (t * d[1]) ** 2; Q = np.column_stack([o[0] + t * d[0], t * d[1], m + s * (10.5 * ss(6, 34, o[0] + t * d[0]) ** .7 + 2.2)]); v = F(Q); j = np.where(v < -1.5)[0]
		if not len(j): continue
		p = Q[j[-1]]; l = L * (rs.uniform(.45, 1.0) if i % 2 else rs.uniform(.8, 1.15)) * (1 - .5 * (abs(a) / 1.28) ** 2); b = p + A(0, 0, s * .8); out.append(swept([b, b - A(0, 0, s * l * .55) + d * 1.0, b - A(0, 0, s * l) - d * 1.2], [.95 + .03 * l, .62, .06], lambda P, t: lerp((206, 206, 180), (236, 246, 226), t), 9, 14))
fc = lambda P, u, v, r: lerp(lerp(BR, (255, 110, 50), ss(.1, .6, v)), (255, 190, 60), ss(.75, 1, v) * .9) * (.74 + .36 * r)[:, None]; T = lambda x: hit(F, (x, 0, 0), (0, 0, 1), 60)[0][2]; Bt = lambda x: hit(F, (x, 0, 0), (0, 0, -1), 60)[0][2]
xs = np.linspace(-24, -44, 6); out.append(rayfin([(x, 0, T(x) - 1.5) for x in xs], [(x - 9, 0, T(x) + h) for x, h in zip(xs, (12, 20, 22, 19, 14, 7))], 7, fc, thick=1.4, ray=.6, notch=.28, ripple=.5, close=1)); xs = np.linspace(-32, -45, 5); out.append(rayfin([(x, 0, Bt(x) + 1.5) for x in xs], [(x - 8, 0, Bt(x) - h) for x, h in zip(xs, (9, 14, 14, 11, 6))], 5, fc, thick=1.3, ray=.6, notch=.28, ripple=.4, close=1))
zs = np.linspace(-1, 1, 9); out.append(rayfin([(-52, 0, 2 + 4.4 * z) for z in zs], [(-84 + 7 * abs(z) ** 2, 0, 2 + 23 * z) for z in zs], 9, fc, thick=1.9, ray=.7, notch=.22, ripple=.8, close=1))
p, n = hit(f, (-14, 0, -6), (0, 1, 0)); fin = rayfin([p + A(1, -1.5, 5), p + A(0, -1.5, 0), p + A(-1, -1.5, -5)], [p + A(-11, 9, 11), p + A(-17, 11, 0), p + A(-11, 8, -11)], 11, fc, thick=1.0, ray=.4, notch=.16, close=1); out += [fin, flip(fin)]
p, n = hit(f, (25, 0, 22), (.45, 1, .25), 80); e = eye(p - n * .5, n, 3.7, (150, 236, 180), DK, pupil=.42, rim=(26, 20, 30), dome=.7, lid=.24); out += e + [flip(q) for q in e]
z0 = T(20); rod = [(18, 0, z0 - 1), (17, 0, z0 + 14), (25, 0, z0 + 27), (40, 0, z0 + 31), (54, 0, z0 + 24), (59, 0, z0 + 15)]; out.append(swept(rod, [2.2, 1.6, 1.15, .95, .85, .9], lambda P, t: lerp(BR, (118, 190, 150), ss(.55, 1, t)), 12, 60))
C = A(60, 0, z0 + 9); G = (.40, 1.0, .72); out.append(glow(sphere(C, (5.6, 5.6, 6.4), n=28), G)); out.append(glass(sphere(C, 8.2, n=28), (.40, 1.0, .72, .22)))
for a in np.linspace(0, 2 * np.pi, 7, endpoint=False): d = A(np.cos(a), np.sin(a), 0); out.append(glow(swept([C + d * 3.5 - (0, 0, 4), C + d * 6 - (0, 0, 9), C + d * 5 - (0, 0, 14 + 3 * np.sin(a * 3))], [.55, .4, .12], (0, 0, 0), 7, 14), G))
