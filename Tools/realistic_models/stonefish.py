from kit import *
# reef stonefish: a squat lumpy body lying on the rock, a broad head with an upturned mouth and small raised eyes, thick short venom spines in warty sheaths and big fan-shaped side fins
B1, B2, PL, OR = A(158, 130, 96), A(122, 98, 70), A(200, 182, 158), A(200, 134, 80)
F = body([(-38, -13, -17, -21, 2.6, 2), (-28, -9, -16, -24, 5.4, 2), (-14, -1, -14, -29, 12, 2), (2, 7, -13, -31, 18, 2), (16, 7, -13, -31, 20, 2), (28, 2, -13, -29, 16.5, 2.1), (36, -5, -13, -24, 11, 2.1), (40, -10, -14, -18, .1, 2)]); BR = ball((23, 9.5, 5), (7, 5.6, 6)); CH = ball((30, 0, -14), (11, 13, 9))
Y_ = lambda P: np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])
def mth(P): y = np.abs(P[:, 1]); return P[:, 2] - (-5.6 - .040 * y ** 2 + .55 * (P[:, 0] - 36) * 0)
def f(P): d = smin(smin(F(P), BR(Y_(P)), 5), CH(P), 5); return smax(d, -np.maximum(np.abs(mth(P)) - .8, 27 - P[:, 0]) + np.where(d < -3, -9, 0), .8)
def lump(P): d, _, w = cells(P, 7.5, 2); e, _, v = cells(P, 3.2, 5); return 2.0 * ss(4.0, .4, d) * w, .75 * ss(1.5, .2, e) * (v > .35) * v
def disp(P, N): a, b = lump(P); m = ss(1, 3, np.abs(mth(P)) + 9 * (P[:, 0] < 27)); return ss(-.6, 0, N[:, 2]) * (a + b) * m + .3 * fbm(P * .35, 3)
def col(P, N):
	a, b = lump(P); w = fbm(P * .09 + 3, 3); c = lerp(B1, B2, ss(-.15, .25, w)); c = lerp(c, PL, ss(.5, 1.6, a) * .6 + ss(.1, .3, fbm(P * .16 + 8, 3)) * .5); c = lerp(c, OR, ss(.1, .5, b) * .45); c = lerp(c, (84, 52, 44), ss(1.0, .5, np.abs(mth(P))) * ss(27, 29, P[:, 0])); return c * (1 + .08 * noise(P * .9))[:, None]
out = [mesh(f, (-41, -24, -34), (44, 24, 15), .45, disp, col)]
for i, x in enumerate(np.linspace(14, -20, 13)):	# thirteen thick spines, each in a sheath of warty skin
	z = float(F.top(x)); L = (8, 12, 14, 14, 13, 13, 12, 12, 11, 11, 10, 9, 8)[i]; y = 1.4 * (-1) ** i; t = A(x - 4.5, y * 1.6, z + L); b = A(x, y * .4, z - 2); q = mesh(tube([b, (b + t) / 2 + A(.8, 0, 0), t], [3.0, 2.3, 1.2], n=50), np.minimum(b, t) - 4, np.maximum(b, t) + 4, .4, lambda P, N: .5 * lump(P * 1.4)[1], lambda P, N: lerp(B1, PL, ss(-.1, .3, fbm(P * .3)))); out.append(q); out.append(swept([t - (0, 0, 1), t + A(-1.6, 0, 4.6)], [.75, .06], (240, 230, 206), 8, 7))
fc = lambda P, u, v, r: lerp(lerp(B1, B2, ss(-.1, .3, fbm(P * .22, 2))), lerp(OR, PL, ss(.0, .3, noise(P * .3))), ss(.35, .55, np.sin(v * 13 + .5 * np.sin(u))) * .8 + ss(.88, .96, v) * .6) * (.76 + .3 * r)[:, None]
a = np.linspace(1.25, -1.15, 9); p, n = hit(f, (12, 0, -16), (0, 1, 0)); fin = rayfin([p + A(2 * np.cos(q) + 2, -1.6, 9 * np.sin(q)) for q in a], [p + A(-10 + 20 * np.sin(q) * -.35, 19 + 6 * np.cos(q), 13 * np.sin(q) - 4) for q in a], 16, fc, thick=2.2, ray=.7, notch=.10, ripple=.8, close=1); fin.P[:, 2] = np.maximum(fin.P[:, 2], -31); out += [fin, flip(fin)]
xs = np.linspace(-21, -32, 5); out.append(rayfin([(x, 0, float(F.top(x)) - 1) for x in xs], [(x - 6, 0, float(F.top(x)) + h) for x, h in zip(xs, (8, 11, 11, 9, 5))], 8, fc, thick=1.5, ray=.5, notch=.12, close=1))
out.append(rayfin([(-36.5, 0, -17 + 4 * z) for z in np.linspace(-1, 1, 7)], [(-54 + 4 * z * z, 0, -16 + 13 * z) for z in np.linspace(-1, 1, 7)], 11, fc, thick=1.8, ray=.6, notch=.10, ripple=.5, close=1))
p, n = hit(f, (24, 0, 4.0), (.30, 1, .35), 40); e = eye(p - n * .4, n, 2.6, (226, 176, 90), B2, pupil=.46, rim=(50, 36, 24), dome=.72, lid=.34); out += e + [flip(q) for q in e]
rs = np.random.RandomState(1)
for i in range(16):	# skin flaps round the mouth
	y = rs.uniform(1, 12); p, n = hit(f, (28, y, -9 - .04 * y * y + rs.uniform(-3, 5)), (1, .3, 0), 40); s = swept([p - n * .3, p + n * 1.8 + A(0, 0, -.6), p + n * 3 + A(0, 0, -1.8)], [.7, .6, .1], lerp(OR, PL, rs.rand()), 7, 8); out += [s, flip(s)]
