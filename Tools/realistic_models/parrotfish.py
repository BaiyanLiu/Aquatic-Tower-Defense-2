from kit import *
# parrotfish: a blunt oval body in big scales, teeth fused into a beak, one long low back fin, a crescent tail and side fins it rows with
F = body([(-34, 4.4, .6, -3.4, 1.5, 2), (-26, 6.6, .5, -5.8, 2.7, 2), (-12, 14.4, .2, -14, 6.8, 2), (3, 18.6, 0, -18.2, 9.6, 2), (16, 17.4, 0, -17, 10, 2), (26, 13, -.4, -12.6, 8.4, 2.1), (33, 7.4, -.8, -8.0, 5.8, 2.1), (37, 3.4, -1.0, -4.8, 3.8, 2.1), (39, -.4, -1, -1.8, .1, 2)])
f = lambda P: smax(F(P), -(np.linalg.norm((P - (39.2, 0, -1)) / (4.6, 4.0, 2.7), axis=1) - 1) * 2.6, .7)
gill = lambda P: np.hypot(P[:, 0] - 26, (P[:, 2] + .5) * .85) - 11.5
B1, B2, GR, PK, YL = A(58, 124, 190), A(38, 156, 184), A(120, 206, 176), A(236, 110, 140), A(240, 200, 74)
def bd(P): return ss(1, 3, gill(P)) * ss(24, 20, P[:, 0]) * ss(-33, -29, P[:, 0])
def disp(P, N): r, _ = fishscale(P, 5.0); s = np.abs(N[:, 1]); g = gill(P); return .34 * r * ss(.1, .4, s) * bd(P) + (-.5 * np.exp(-((g - .3) / .45) ** 2) + .25 * np.exp(-((g + .9) / .8) ** 2)) * ss(24, 20, P[:, 0]) * ss(.3, .7, s) * ss(13, 9, np.abs(P[:, 2]))
def col(P, N):
	x, z = P[:, 0], P[:, 2]; w = 2.4 * fbm(P * .1, 3); c = lerp(B2, B1, ss(1, 10, z + w)); c = lerp(c, GR, ss(-4, -12, z + w)); r, h = fishscale(P, 5.0); b = bd(P); c = lerp(c, lerp(PK, (120, 80, 170), ss(4, 12, z)), (1 - r) * b * .72); c = lerp(c, YL, ss(.80, .95, h) * r * b * ss(8, 2, np.abs(z + 2)) * .55)
	a = np.arctan2(z - 5, x - 23.5); rr = np.hypot(x - 23.5, z - 5); hd = 1 - ss(0, 2, gill(P))
	for t, wd in ((-.45, .10), (.35, .10), (2.75, .13), (-2.6, .12)): c = lerp(c, PK, ss(wd * 1.5, wd * .7, np.abs(np.angle(np.exp(1j * (a - t))) + .02 * np.sin(rr))) * ss(3.5, 5, rr) * ss(17, 12, rr) * hd * .9)
	m = np.linalg.norm((P - (38, 0, -1)) / (4.6, 5.4, 4.6), axis=1); c = lerp(c, PK, ss(1.28, 1.02, m)); c = lerp(c, (90, 40, 60), ss(.75, .55, m)); return c * (1 + .04 * noise(P * 1.5))[:, None]
out = [mesh(f, (-36, -12, -20), (41, 12, 20), .4, disp, col)]
fc = lambda P, u, v, r: lerp(lerp(lerp(B2, YL, ss(.10, .2, v)), PK, ss(.62, .72, v)), B1, ss(.82, .88, v)) * (.76 + .32 * r)[:, None]; T, B = F.top, F.bot
xs = np.linspace(17, -25, 12); out.append(rayfin([(x, 0, T(x) - 1.2) for x in xs], [(x - 3 - .3 * i, 0, T(x) + h) for i, (x, h) in enumerate(zip(xs, (3, 5.6, 6.2, 6.4, 6.4, 6.4, 6.6, 6.8, 7, 6.8, 6, 3.4)))], 26, fc, thick=.9, ray=.24, notch=.06, ripple=.2, close=1))
xs = np.linspace(-2, -25, 8); out.append(rayfin([(x, 0, B(x) + 1.2) for x in xs], [(x - 3 - .3 * i, 0, B(x) - h) for i, (x, h) in enumerate(zip(xs, (3, 5.4, 5.8, 5.8, 5.8, 5.6, 5, 3)))], 16, fc, thick=.9, ray=.24, notch=.06, ripple=.2, close=1))
zs = np.linspace(-1, 1, 9); out.append(rayfin([(-32.5, 0, .6 + 3.6 * z) for z in zs], [(-47 - 8.5 * abs(z) ** 2.4, 0, .6 + 17 * z) for z in zs], 19, fc, thick=1.3, ray=.3, notch=.04, close=1))
p, n = hit(f, (11, 0, -2), (0, 1, 0)); fin = rayfin([p + A(1, -.9, 3), p + A(0, -.9, 0), p + A(-.8, -.9, -2.8)], [p + A(-12, 8, 6.5), p + A(-15.5, 9.5, 0), p + A(-9.5, 7, -6.5)], 14, lambda P, u, v, r: lerp(lerp(YL, (250, 224, 120), v), PK, ss(.8, .95, v) * .8 + ss(12.2, 13, u)) * (.78 + .3 * r)[:, None], thick=.7, ray=.22, notch=.04, close=1); out += [fin, flip(fin)]
fin = rayfin([(10, 2.4, B(10) + 1.8), (7.5, 2.4, B(7.5) + 1.8), (5.5, 2, B(5.5) + 1.8)], [(3, 4.8, B(8) - 6.5), (-1, 4.6, B(6) - 5), (-2, 3, B(2) - 1.2)], 7, fc, thick=.7, ray=.24, close=1); out += [fin, flip(fin)]
for s, L in ((1, 1.0), (-1, .86)): out.append(mesh(lambda P: smax(smax(body([(32, 2.4, 0, -2.4, 3.2, 2), (37, 3.3, 0, -3.3, 3.5, 2.2), (41 * L + 5.6 * (1 - L) * 7, 2.0, -.2, -2.4, 2.2, 2.2), (44 * L + 6.1 * (1 - L) * 7, .1, -.2, -.5, .1, 2)])(P + (0, 0, 1.1)), -s * (P[:, 2] + 1.3) + .14, .35), .28 - np.hypot(P[:, 1], .0), .2), (30, -5, -6), (45, 5, 4), .2, None, lambda P, N: lerp((250, 250, 236), (150, 214, 200), ss(38.5, 35, P[:, 0]))))
p, n = hit(f, (23.5, 0, 5.4), (.12, 1, .1)); e = eye(p - n * .3, n, 2.9, (246, 170, 90), (60, 130, 170), pupil=.5, rim=(200, 80, 100), dome=.66, lid=.16); out += e + [flip(q) for q in e]
