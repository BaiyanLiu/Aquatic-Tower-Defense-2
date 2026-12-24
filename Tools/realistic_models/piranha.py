from kit import *
# red-bellied piranha: a deep, narrow body, a blunt bulldog head with a heavy jutting lower jaw, two back fins (one small and fleshy) and a long anal fin
#        x    top   mid   bot   half-width exponent
F = body([(-31, 2.6, 0.6, -1.6, 1.3, 2), (-26, 4.0, 0.6, -3.2, 1.7, 2), (-18, 9.0, 0.4, -10.0, 3.6, 1.9), (-6, 16.0, 0, -17.5, 6.6, 1.85), (6, 18.2, -0.5, -20.0, 8.2, 1.9), (16, 15.6, -1.5, -18.8, 8.4, 2), (24, 11.0, -3.0, -15.6, 7.4, 2.1), (30, 6.2, -4.4, -12.6, 6.0, 2.2), (34.0, 1.0, -5.6, -10.4, 4.0, 2.3), (36.2, -4.6, -6.6, -8.8, 0.1, 2.2)])
zm = lambda x: -7.6 + 0.33 * (x - 25.0) + 0.012 * (x - 25) ** 2	# the short mouth, sloping up to the front
def f(P):
	x, y, z = P.T; d = F(P); y = np.abs(y)
	jaw = ball((29.6, 0, -9.3), (8.2, 5.9, 4.3))(P); d = smin(d, jaw, 2.0)	# the heavy lower jaw, a little ahead of the upper
	gape = np.maximum(np.abs(z - zm(x)) - 0.95 * ss(23.0, 29, x), 23.0 - x); d = smax(d, -np.maximum(gape, -d - 2.0), 0.5)
	g = np.hypot((x - 12.0) / 0.95, (z + 3) / 1.0); return d
def gill(P):	# signed distance behind the edge of the gill cover: an arc round the cheek
	return np.hypot((P[:, 0] - 22.0), (P[:, 2] + 3.5) * 0.80) - 10.6
def disp(P, N):
	x, z = P[:, 0], P[:, 2]; side = np.abs(N[:, 1]); g = gill(P); m = ss(24, 20, x) * ss(9, 4, z)
	d = -0.75 * np.exp(-((g - 0.35) / 0.45) ** 2) * m * ss(0.35, 0.7, side) + 0.35 * np.exp(-((g + 0.9) / 0.9) ** 2) * m * ss(0.35, 0.7, side)
	e = np.hypot(x - 25.5, (z + 1.6) * 1.0); d += -0.35 * np.exp(-((e - 6.4) / 0.5) ** 2) * (z < 1) * side	# bone under the eye
	u, r = scale(P); d += 0.13 * r * ss(1.0, 3.0, g) * ss(24, 20, x) * side
	return d
def scale(P):
	S = 1.25; v = (P[:, 2] + 0.02 * P[:, 0] ** 2 * 0.3) / (S * 0.62); row = np.floor(v); u = P[:, 0] / S + 0.5 * (row % 2); a = u % 1 - 0.5; b = v % 1; e = np.hypot(a, (b - 0.5) * 0.8); return np.sin(np.floor(u) * 12.9 + row * 78.2) * 43758.5 % 1, 1 - ss(0.32, 0.55, e)
V = paint_of(.7); RED, FIN = V(218, 104, 88), V(182, 84, 74)
def col(P, N):
	x, z = P[:, 0], P[:, 2]; side = np.abs(N[:, 1]); w = 1.6 * fbm(P * 0.12, 3); g = gill(P)
	c = lerp(V(172, 176, 188), V(206, 208, 216), ss(13, 2, z + w)); c = lerp(c, RED, ss(-3.0, -10.5, z + 0.16 * (x - 6) + w * 1.3)); c = lerp(c, RED, ss(18, 28, x) * ss(-4.5, -8, z)); c = lerp(c, V(170, 174, 186), ss(24, 32, x) * ss(-5, 1, z) * 0.6)
	h, r = scale(P); body_ = ss(0.5, 2.5, g) * ss(24, 20, x); c = c * (1 + body_ * side * (0.32 * (r - 0.6) + 0.10 * (h - 0.5)))[:, None]; c = lerp(c, V(244, 242, 236), (h > 0.86) * r * body_ * ss(9, 3, z) * ss(-13, -7, z) * 0.75)	# glinting scales
	c = lerp(c, V(140, 146, 158), ss(2.6, 0.9, np.hypot((x - 9.5) / 1.3, (z - 1.5) / 2.0)) * side * 0.6); d1, _, _ = cells(P, 3.4, 3); c = lerp(c, V(152, 158, 170), ss(0.9, 0.4, d1) * body_ * ss(-4, 3, z) * 0.45)	# dark flank spots
	c = lerp(c, c * 0.35, np.exp(-((g - 0.35) / 0.5) ** 2) * ss(24, 20, x) * ss(9, 4, z) * ss(0.35, 0.7, side)); lat = np.abs(z - 1.2 - 0.004 * (x + 10) ** 2) ; c = lerp(c, V(160, 166, 178), ss(0.45, 0.15, lat) * (np.sin(x * 3.2) > -0.3) * body_ * 0.7)
	c = lerp(c, (52, 14, 14), ss(1.1, 0.8, np.abs(z - zm(x))) * ss(23.0, 24.2, x)); c = lerp(c, FIN, ss(-27, -31, x) * 0.7); return c * (1 + 0.05 * noise(P * 1.7))[:, None]
out = [mesh(f, (-33, -11, -23), (40, 11, 21), 0.42, disp, col)]
red = lambda edge: lambda P, u, v, r: lerp(lerp(V(224, 112, 94), FIN, v * 0.6), V(130, 56, 52), ss(*edge, v)) * (0.72 + 0.38 * r)[:, None]
grey = lambda P, u, v, r: lerp(V(206, 104, 90), V(158, 70, 64), v) * (0.66 + 0.45 * r)[:, None]
xs = np.linspace(7, -10, 8); out.append(rayfin([(x, 0, F.top(x) - 1.6) for x in xs], [(x - 3.5 - 0.42 * i, 0, F.top(x) + h) for i, (x, h) in enumerate(zip(xs, (5.5, 11.5, 13.5, 12.5, 10.8, 9.0, 7.0, 4.0)))], 17, grey, thick=0.9, ray=0.28, notch=0.05, close=1))
xs = np.linspace(-18.5, -22, 4); out.append(rayfin([(x, 0, F.top(x) - 1) for x in xs], [(x - 2.6, 0, F.top(x) + h) for x, h in zip(xs, (2.4, 3.6, 3.4, 1.6))], 5, grey, thick=0.9, ray=0.05, close=1))	# the adipose fin
xs = np.linspace(-6, -24, 9); out.append(rayfin([(x, 0, F.bot(x) + 1.4) for x in xs], [(x - 3.6, 0, F.bot(x) - h) for x, h in zip(xs, (3.5, 7.8, 8.2, 7.2, 6.2, 5.4, 4.6, 3.8, 2.4))], 26, red((0.72, 0.95)), thick=0.9, ray=0.24, notch=0.04, close=1))
zs = np.linspace(-1, 1, 9); out.append(rayfin([(-29.0 - 0.6 * (1 - z * z), 0, 0.6 + 2.1 * z) for z in zs], [(-45.0 - 5.5 * abs(z) ** 1.6 + (3.0 if abs(z) > 0.99 else 0), 0, 0.6 + 16.5 * z) for z in zs], 23, lambda P, u, v, r: lerp(lerp(V(200, 110, 98), FIN, ss(0.1, 0.4, v)), V(130, 56, 52), ss(0.66, 0.86, v)) * (0.7 + 0.4 * r)[:, None], thick=1.3, ray=0.3, notch=0.05, close=1))
p, n = hit(f, (10.0, 0, -11.5), (0, 1, -0.1)); fin = rayfin([p + A(0.6, -0.8, 1.5), p + A(0, -0.8, 0), p + A(-0.8, -0.8, -1.5)], [p + A(-10.5, 3.6, 1.6), p + A(-11.0, 4.4, -2.6), p + A(-6.5, 3.4, -5.6)], 12, red((0.9, 1.1)), thick=0.7, ray=0.2, notch=0.05, close=1); out += [fin, flip(fin)]
fin = rayfin([(-1.5, 1.6, F.bot(-1.5) + 1.8), (-3.5, 1.6, F.bot(-3.5) + 1.8), (-5, 1.4, F.bot(-5) + 1.8)], [(-6.5, 3.6, F.bot(-3) - 4.6), (-9.5, 3.4, F.bot(-5) - 3.8), (-10, 2.4, F.bot(-8) - 0.6)], 8, red((0.9, 1.1)), thick=0.6, ray=0.2, close=1); out += [fin, flip(fin)]
p, n = hit(f, (25.4, 0, 2.4), (0.1, 1, 0.1)); e = eye(p, n, 2.45, V(240, 178, 70), V(196, 198, 204), pupil=0.56, rim=(60, 30, 20), dome=0.7); out += e + [flip(q) for q in e]
p, n = hit(f, (32.2, 0, 1.0), (0.4, 1, 0.5)); ns = swept([p - n * 0.3, p + n * 0.12], [0.6, 0.45], (18, 16, 16)); out += [ns, flip(ns)]
# triangular blades that interlock along both lips
for s, x0, x1, gap, L in ((-1, 27.0, 35.6, 1.55, 1.9), (1, 26.4, 36.9, 1.7, 2.3)):
	xs = np.linspace(x0, x1, 160); Q = []; o = np.arange(0, 12, 0.05)
	for x in xs:
		v = f(np.stack([np.full(len(o), x), o, np.full(len(o), zm(x) - s * 1.5)], 1)) < -0.5
		if v.any(): Q.append((x, o[v].max(), zm(x) - s * 1.5))
	Q = np.array(Q + [(Q[-1][0], y, Q[-1][2]) for y in np.linspace(Q[-1][1], 0, 40)[1:]]); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :2], axis=0), axis=1))]
	for u in np.arange(a[-1] - gap / 2, 0, -gap):	# from the middle of the jaw to its corner
		p = A(*[np.interp(u, a, Q[:, k]) for k in range(3)]); q = A(*[np.interp(u - 0.3, a, Q[:, k]) for k in range(3)]); ch = (p - q) * (1, 1, 0); l = L * (0.65 + 0.35 * u / a[-1]); w = gap * 0.52
		t = swept([p, p + (0, 0, s * (0.7 + l * 0.45)), p + (0, 0, s * (0.7 + l))], [w, w * 0.62, 0.06], (240, 234, 214), 10, 8, squash=0.42, chord=ch); out += [t, flip(t)]
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (90, -8), (180, -10), (215, -5))); save(sys.argv[2] + '/Piranha.atdm', {1: (out, (0, 0, 0))}, scale=0.92, lift=0.7)
