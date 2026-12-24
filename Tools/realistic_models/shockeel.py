from kit import *
# electric eel: a long round body with the gut packed in the front fifth, a broad flat head with a wide mouth and tiny eyes, small round side fins and one fin rippling under the body to the tail tip
MAIN, DEEP, BEL, YL = A(92, 160, 176), A(68, 124, 144), A(196, 226, 216), A(238, 196, 60)
F = body([(-88, 2.0, 0, -2.0, 1.0, 2), (-76, 4.4, .2, -4.0, 2.4, 2), (-50, 7.2, .2, -6.6, 5.4, 2), (-20, 9.6, .2, -8.8, 8.2, 2), (8, 10.8, .2, -10, 10, 2), (26, 10.8, .4, -9.6, 11, 2.05), (38, 9.4, .6, -8.4, 10.8, 2.1), (47, 6.6, .4, -6.2, 8.4, 2.2), (53, 1.8, -.6, -3, .1, 2.1)])
zm = lambda x: -1.0 - .10 * (52 - x)
f = lambda P: smax(F(P), -np.maximum(np.abs(P[:, 2] - zm(P[:, 0])) - .55 - .05 * np.maximum(P[:, 0] - 40, 0), 36 - P[:, 0]) + np.where(F(P) < -2.4, -9, 0), .5)
SX = np.arange(20, -76, -12.0)
def col(P, N):
	x, z = P[:, 0], P[:, 2]; w = fbm(P * .10, 3); c = lerp(MAIN, DEEP, ss(-.1, .3, w) * .6 + .45 * ss(.4, 1, N[:, 2])); c = lerp(c, BEL, ss(-1, -7, z + 3 * w) * .85); y = np.abs(P[:, 1])
	for i, s in enumerate(SX): h = F.top(s); c = lerp(c, YL, ss(1.12, .92, np.hypot((x - s) / 3.9, (z - h * .72) / (h * .55)) + w * .25) * ss(.35, .6, N[:, 2]) * .95)
	d, _, h = cells(P, 2.2, 3); c = lerp(c, DEEP, ss(.6, .25, d) * (h > .55) * .5); return lerp(c, (84, 27, 40), ss(.9, .55, np.abs(z - zm(x))) * ss(36, 37.5, x)) * (1 + .04 * noise(P * 1.3))[:, None]
out = [mesh(f, (-90, -13, -12), (55, 13, 13), .5, lambda P, N: .12 * fbm(P * .3, 2), col)]
xs = np.linspace(18, -86, 24); hh = 6.6 * np.sin(np.linspace(.08, 1, 24) * np.pi * .72) ** .5; out.append(rayfin([(x, 0, F.bot(x) + 1.2) for x in xs], [(x - 3.4, 1.3 * np.sin(x * .30), F.bot(x) - h) for x, h in zip(xs, hh)], 80, lambda P, u, v, r: lerp(DEEP, (150, 214, 222), v) * (.78 + .3 * r)[:, None], sub=4, thick=1.0, ray=.22, notch=.04, close=2))
p, n = hit(f, (24, 0, -1), (0, 1, 0)); fin = rayfin([p + A(.8, -.9, 2.4), p + A(0, -.9, 0), p + A(-.6, -.9, -2.4)], [p + A(-6, 6, 6), p + A(-10, 7.6, 0), p + A(-6, 6, -6)], 12, lambda P, u, v, r: lerp(MAIN, (160, 220, 226), v) * (.78 + .3 * r)[:, None], thick=.7, ray=.2, notch=.04, close=1); out += [fin, flip(fin)]
p, n = hit(f, (43.5, 0, 4.2), (.2, 1, .55)); e = eye(p - n * .3, n, 2.2, (244, 220, 120), DEEP, pupil=.44, rim=(30, 40, 50), dome=.7, lid=.2); out += e + [flip(q) for q in e]
for x, z in ((50, .8), (46.5, 5.2)): p, n = hit(f, (x, 0, z), (.6, 1, .4)); t = swept([p - n * .3, p + n * .9], [.6, .45], DEEP, 9, 5); out += [t, flip(t)]
for s in (1, -1):
	for x in np.arange(37, 51, 1.7):
		w = np.interp(x, F.x, F.w) * .86; z = zm(x) + s * .8
		if w > 1: t = swept([A(x, w, z + s * .4), A(x, w * .98, z - s * .9)], [.42, .06], (248, 246, 236), 7, 5); out += [t, flip(t)]
for x in np.arange(26, -84, -6.0):	# the lateral line of light organs
	p, n = hit(f, (x, 0, 1.0), (0, 1, 0)); r = .45 + .07 * F.top(x)
	for s in (1, -1): out.append(glow(sphere(p * (1, s, 1), r, n=14), (1.0, 1.0, .51)))
def wave(P): x = P[:, 0]; return P + np.column_stack([0 * x, 5.0 * np.sin((x - 30) / 20.0) * ss(30, -30, x), 0 * x])	# a gentle swimming curve
for q in out: q.P = wave(q.P)
