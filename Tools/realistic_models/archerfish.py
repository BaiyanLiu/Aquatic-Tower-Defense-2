from kit import *
# archerfish: a deep flat-sided body with a nearly straight back, a pointed snout with a big upturned mouth, large eyes near the front, and the spiny back fin set far to the rear over a long anal fin
SL = opt('slim', 1.0); pat = opt('pattern', 'bars'); TOPC, SIDE, BEL, DARK, FIN, IRIS = [A(*c) for c in opt('pal', ((150, 138, 56), (198, 180, 96), (238, 240, 234), (62, 58, 44), (202, 184, 92), (232, 190, 84)))]
Z0 = 22.5; r = lambda x, t, m, b, w, e=2: (x, Z0 + (t - Z0) * SL, Z0 + (m - Z0) * SL, Z0 + (b - Z0) * SL, w, e)
F = body([r(-40, 27.5, 23.4, 19.4, 1.3), r(-32, 29, 23.4, 17.8, 2.2), r(-20, 36, 22.6, 9.5, 4.8), r(-4, 41.5, 21.6, 2.0, 7.8), r(10, 41.5, 21.2, -0.8, 9.2), r(24, 38.4, 21.8, 1.6, 9.0), r(36, 34.4, 23.4, 8.0, 7.4), r(45, 31.0, 24.6, 14.8, 5.2), r(51.5, 28.2, 25.4, 20.6, 2.9), r(54.6, 26.3, 25.4, 24.4, .1)])
MZ = Z0 + (25.6 - Z0) * SL; zm = lambda x: MZ + 0.62 * SL * (x - 54)
def f(P):
	x, y, z = P.T; d = F(P); return smax(d, -np.maximum(np.abs(z - zm(x)) - 0.42, 38.5 - x) + np.where(d < -1.6, -9, 0), 0.4)
EX = 38.0; EZ = Z0 + (28.6 - Z0) * SL
gill = lambda P: np.hypot(P[:, 0] - 38, (P[:, 2] - EZ + 6) * .8) - 14.0
def disp(P, N):
	x, z = P[:, 0], P[:, 2]; s = np.abs(N[:, 1]); g = gill(P); m = ss(36, 32, x) * ss(Z0 + 16 * SL, Z0 + 11 * SL, z); r, _ = fishscale(P, 2.6); return (-.6 * np.exp(-((g - .3) / .45) ** 2) + .3 * np.exp(-((g + 1) / .9) ** 2)) * m * ss(.3, .7, s) + .13 * r * s * ss(1, 3, g) * ss(34, 30, x)
def col(P, N):
	x, z = P[:, 0], P[:, 2]; s = np.abs(N[:, 1]); w = 1.4 * fbm(P * .13, 2); q = (z - Z0) / SL; c = lerp(SIDE, TOPC, ss(8, 17, q + w)); c = lerp(c, BEL, ss(4, -4, q + w)); g = gill(P); r, h = fishscale(P, 2.6); bd = ss(1, 3, g) * ss(34, 30, x); c = c * (1 + bd * s * (.22 * (r - .6) + .07 * (h - .5)))[:, None]
	if pat == 'bars':
		for bx, bw, lo in ((29.5, 2.6, 6), (15, 3.4, 3), (-1, 3.5, 3), (-16, 3.0, 4), (-29, 2.0, -9)): c = lerp(c, DARK, ss(bw + .7, bw - .5, np.abs(x - bx + .12 * (z - 30) + w * .8)) * ss(lo - 1.5, lo + 3, q + w * 1.5) * .92)
	elif pat == 'spots':
		for bx, bz, br in ((26, 9, 2.9), (14, 11, 3.4), (1, 11, 3.5), (-12, 10, 3.0), (-23, 6, 2.3), (8, 3, 2.2), (-5, 3, 2.1), (20, 2, 1.8)): c = lerp(c, DARK, ss(br + .5, br - .5, np.hypot((x - bx) / 1.15, q - bz) + w * .3) * .9)
	elif pat == 'stripe': c = lerp(c, DARK, ss(5.5, 7, q + w * .5) * .96); c = lerp(c, SIDE, ss(1, 2, q) * ss(6.5, 5.5, q) * .7)
	elif pat == 'lines': c = lerp(c, (216, 255, 244), ss(.62, .9, np.sin(q * 1.25 + .25 * np.sin(x * .22))) * bd * .95)
	c = lerp(c, DARK, ss(.25, .55, noise(P * .55 + 4)) * ss(30, 36, x) * ss(-3, 3, q) * ss(50, 44, x) * .45); c = lerp(c, c * .45, np.exp(-((g - .3) / .45) ** 2) * ss(36, 32, x) * ss(16, 11, q)); return lerp(c, (74, 34, 30), ss(.7, .42, np.abs(z - zm(x))) * ss(38.5, 39.8, x)) * (1 + .04 * noise(P * 1.7))[:, None]
out = [mesh(f, (-42, -11, Z0 - 26 * SL), (56, 11, Z0 + 21 * SL), .4, disp, col)]
T, B = F.top, F.bot; fc = lambda P, u, v, r: lerp(lerp(FIN, TOPC, .25 + .4 * v), DARK, ss(.72, .95, v) * .75) * (.74 + .34 * r)[:, None]
sp = np.linspace(2, -13, 5)
xs = np.linspace(3, -27, 9); out.append(rayfin([(x, 0, T(x) - 1.2) for x in xs], [(x - 5 - .7 * i, 0, T(x) + h * (.6 + .4 * SL)) for i, (x, h) in enumerate(zip(xs, (5, 11.5, 15, 14.5, 13, 11.5, 9.5, 7, 4)))], 17, fc, thick=1.0, ray=.3, notch=.10, ripple=.2, close=1))
xs = np.linspace(-3, -29, 9); out.append(rayfin([(x, 0, B(x) + 1.2) for x in xs], [(x - 4.5 - .5 * i, 0, B(x) - h * (.6 + .4 * SL)) for i, (x, h) in enumerate(zip(xs, (4, 9, 11, 11.5, 11, 9.5, 8, 6, 3.5)))], 18, fc, thick=.9, ray=.28, notch=.05, ripple=.2, close=1))
zc = Z0 + (23.4 - Z0) * SL; zs = np.linspace(-1, 1, 9); out.append(rayfin([(-38.5, 0, zc + 3.3 * z) for z in zs], [(-57 - 1.2 * abs(z), 0, zc + 14.5 * z * (.6 + .4 * SL)) for z in zs], 19, fc, thick=1.3, ray=.32, notch=.04, close=1))
p, n = hit(f, (22, 0, Z0 - 3 * SL), (0, 1, 0)); fin = rayfin([p + A(.8, -.9, 2.2), p + A(0, -.9, 0), p + A(-.6, -.9, -2.0)], [p + A(-11, 5.5, 5.6), p + A(-14.5, 6.6, 0), p + A(-9, 5, -5.4)], 13, fc, thick=.7, ray=.22, notch=.04, close=1); out += [fin, flip(fin)]
fin = rayfin([(12, 2.2, B(12) + 2), (9.5, 2.2, B(9.5) + 2), (7.5, 2, B(7.5) + 2)], [(4, 4.6, B(8) - 6), (0, 4.4, B(6) - 4.5), (-.5, 3, B(2) - .8)], 7, fc, thick=.7, ray=.24, close=1); out += [fin, flip(fin)]
p, n = hit(f, (EX, 0, EZ), (.1, 1, .06)); e = eye(p - n * .5, n, 4.3, IRIS, SIDE * .8, pupil=.50, rim=(60, 48, 26), dome=.62, lid=.13); out += e + [flip(q) for q in e]
p, n = hit(f, (47.5, 0, F.mid(47.5) + .45 * (F.top(47.5) - F.mid(47.5))), (.2, 1, .3)); ns = swept([p - n * .3, p + n * .1], [.55, .4], (40, 34, 26)); out += [ns, flip(ns)]
N0 = len(out); fish = out; out = []
for sc, at, yaw in opt('school', ((1.0, (0, 0, 0), 0.0),)): out += place(fish, sc, yaw, at, (0, 0, Z0))
