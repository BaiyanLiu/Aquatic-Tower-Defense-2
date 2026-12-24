from kit import *
# red rock crab: a wide oval shell with a toothed front edge and grooved regions, stalked eyes in notches, jointed claws and four pairs of flat jointed legs
Z = 2.0
def outline(a, k=1.0):	# plan radius of the shell by angle from straight ahead (0) to straight back (pi); k: how much of the teeth and notches show
	a = np.abs(a); r = 1 / np.sqrt((np.cos(a) / np.where(a < np.pi / 2, 24.0, 21.0)) ** 2 + (np.sin(a) / 36.0) ** 2)
	t = ss(0.42, 0.55, a) * ss(1.75, 1.6, a); r = r + k * 1.9 * t * (((a * 7.2) % 1) ** 1.4 * 1.6 - 0.5)	# nine teeth down each front side
	return r - k * (2.4 * np.exp(-((a - 0.30) / 0.075) ** 2) - 0.9 * np.exp(-(a / 0.05) ** 2) - 0.7 * np.exp(-((a - 0.14) / 0.04) ** 2))
def shell(P):
	x, y, z = P[:, 0], P[:, 1], P[:, 2] - Z; a = np.arctan2(np.abs(y), x); R = np.hypot(x, y); q = R / outline(a, 0); q = R / outline(a, ss(0.86, 0.97, q)); top = 10.5 * np.maximum(1 - q ** 2.6, 0) ** 0.62; bot = -5.0 * np.maximum(1 - q ** 3, 0) ** 0.6
	r = R * (1 - 1 / np.maximum(q, 1e-3)); v = np.where(z > 0, z - top, bot - z); return np.where(q < 1, np.maximum(v * np.clip(1.15 - q ** 4, 0.25, 1), r), np.hypot(np.maximum(r, 0), z))
under = ball((-1, 0, -2.0), (17.0, 24.5, 8.0))
def f(P): return smin(shell(P), under(P), 1.0)
def relief(P):	# the swellings and the H-shaped groove of the shell
	x, y = P[:, 0], np.abs(P[:, 1]); g = np.zeros(len(P))
	for c, r, h in (((5, 0), (9, 8), 1.0), ((10, 12), (7, 8), 0.9), ((-11, 0), (7, 8), 0.95), ((1, 23), (9, 10), 1.0), ((-10, 15.5), (7, 9), 0.9), ((16, 0), (4, 4), 0.6), ((13, 25), (5, 6), 0.7)): g += np.exp(5 * h * np.exp(-1.1 * np.hypot((x - c[0]) / r[0], (y - c[1]) / r[1]) ** 3))
	return np.log(g / 7) / 5
def disp(P, N):
	up = ss(0.15, 0.5, N[:, 2]) * (P[:, 2] > Z); d, _, w = cells(P, 1.7, 1); return up * (1.7 * relief(P) - 0.7) + up * (0.12 + 0.30 * w) * ss(0.55, 0.15, d)
V = paint_of(.62); RED, DK, CR, BLU, SUN = V(255, 84, 30), V(222, 30, 44), V(255, 236, 200), V(30, 130, 250), V(255, 206, 50)
def skin(P, z=None):
	c = lerp(RED, DK, ss(-0.15, 0.55, fbm(P * 0.16 + 3, 3)) * 0.85); d, _, w = cells(P, 1.3, 9); return lerp(c, V(250, 160, 84), ss(0.5, 0.2, d) * (w > 0.55) * 0.55)
def col(P, N):
	c = skin(P); g = relief(P); c = lerp(c, SUN, ss(.75, .15, np.hypot((P[:, 0] - 2) / 22, P[:, 1] / 30) + .12 * fbm(P * .12, 2)) * .75); sp, _, sw = cells(P, 6.5, 21); c = lerp(c, BLU, ss(1.9, 1.4, sp) * (sw > .45) * ss(.1, .4, N[:, 2]) * .95); up = ss(0.1, 0.4, N[:, 2]) * (P[:, 2] > Z); d, _, w = cells(P, 1.7, 1); c = lerp(c, DK * 0.85, up * ss(0.45, 0.12, g) * 0.55 * ss(33, 27, np.hypot(P[:, 0] * 1.5, P[:, 1]))); c = lerp(c, V(246, 164, 90), up * ss(0.55, 0.2, d) * (w > 0.4) * 0.5)
	return lerp(c, CR * (0.92 + 0.08 * fbm(P * 0.5))[:, None], ss(1.2, -1.0, P[:, 2]) * ss(0.2, -0.2, N[:, 2]))
out = [mesh(f, (-24, -42, -13), (29, 42, 16), 0.46, disp, col)]
def seg(a, b, r0, r1, mid=None, flat=0.6, chord=(0, 0, 1), swell=1.0):
	a, b = A(*a), A(*b); return tube([a, (a + b) / 2 if mid is None else A(*mid), b], [r0, max(r0, r1) * swell, r1], chord, flat)
def limb(parts, h, tip, ridge=0.0):
	"""Joined segments: each reaches into the next, pinched to a soft pale joint"""
	g = lambda P: np.minimum.reduce([p(P) for p in parts]); Cs = np.vstack([p.C for p in parts]); lo, hi = Cs.min(0) - 7, Cs.max(0) + 7; J = [parts[i].C[-1] for i in range(len(parts) - 1)]
	def cc(P, N):
		c = lerp(skin(P + 40), BLU, ss(24, 34, np.abs(P[:, 1])) * .92); j = np.min([np.linalg.norm(P - q, axis=1) for q in J], 0); c = lerp(c, CR, ss(1.9, 1.0, j) * 0.8); c = lerp(c, CR, ss(-0.35, -0.8, N[:, 2]) * 0.6); return lerp(c, (30, 24, 24), tip(P))
	def dd(P, N): d, _, w = cells(P, 1.2, 4); return 0.20 * ss(0.4, 0.1, d) * (w > 0.4)
	return mesh(g, lo, hi, h, dd, cc)
for i, (bx, ang, L) in enumerate(((7, 24, 1.0), (0.5, 2, 1.12), (-6, -20, 1.08), (-11.5, -46, 0.92))):	# walking legs: up and out to the knee, then down to a dark claw
	a = np.radians(ang); o = A(np.sin(a), np.cos(a), 0); up = A(0, 0, 1); b = A(bx, 19.5, -2.5); k = b + o * 21 * L + up * 9.5; c = k + o * 8.5 * L + up * -0.5; p = c + o * 9.5 * L - up * 8.5; t = p + o * 6.5 * L - up * 11.0
	t[2] = -17.6; parts = [seg(b, k, 2.7, 2.3, flat=0.50, swell=1.18), seg(k, c, 2.3, 2.3, flat=0.55, swell=1.05), seg(c, p, 2.4, 1.7, flat=0.5, swell=1.05), seg(p, t, 1.55, 0.12, (p + t) / 2 + o * 1.4, 0.6)]
	q = limb(parts, 0.36, lambda P, p=p, t=t: ss(0.55, 0.85, (P - p) @ (t - p) / ((t - p) @ (t - p)))); out += [q, flip(q)]
	rs = np.random.RandomState(i)
	for s0, s1, m in ((c, p, 9), (p, t, 10)):	# a fringe of bristles
		for u in np.linspace(0.12, 0.85, m):
			e = s0 + (s1 - s0) * u; d = A(rs.normal(0, .3), rs.normal(0, .3), 0) + o * 0.5 - up * 0.9 * (rs.rand() > .4) + up * 0.45; h = swept([e, e + d * 2.0, e + d * 3.0 + o * .6], [0.16, 0.12, 0.03], (196, 150, 92), 5, 5); out += [h, flip(h)]
# the claws: upper arm, wrist with a spine, a deep swollen palm, one fixed finger and one that closes on it
b, el, wr, pl, fx = A(12, 17, -2.5), A(24, 29.5, 1.5), A(32, 27.0, 1.0), A(43.5, 18.0, -1.0), A(55, 9.0, -3.6); d = (pl - wr) / np.linalg.norm(pl - wr); sd = A(d[1], -d[0], 0)
palm = tube([wr + d * 0.5, wr + d * 6, wr + d * 12, pl + d * 3.5], [3.2, 6.6, 6.8, 4.0], (0, 0, 1), 0.62); fix = tube([pl - d * 1 - A(0, 0, 2.2), pl + d * 6 - A(0, 0, 4.4), pl + d * 12.5 - A(0, 0, 2.2)], [3.4, 2.3, 0.35], (0, 0, 1), 0.72)
mov = tube([pl - d * 0.5 + A(0, 0, 3.4), pl + d * 6.5 + A(0, 0, 5.4), pl + d * 13 + A(0, 0, 0.3)], [2.6, 2.1, 0.35], (0, 0, 1), 0.72); arm = lambda P: np.minimum(tube([b, (b + el) / 2 + A(0, 0, .8), el], [3.2, 4.2, 3.6], (0, 0, 1), 0.8)(P), smin(ball((el + wr) / 2 + A(0, 0, .4), (5.0, 4.6, 4.3))(P), tube([el, wr], [2.8, 2.8])(P), 1.0))
teeth = [ball(pl + d * u + A(0, 0, z), 0.75 - 0.03 * i) for i, (u, z) in enumerate(((2.6, -.6), (4.6, -1.5), (6.6, -1.9), (8.6, -1.9), (10.3, -1.6), (3.4, 2.5), (5.4, 3.2), (7.4, 3.2), (9.4, 2.3)))]
g = lambda P: np.minimum(np.minimum(arm(P), smin(palm(P), fix(P), 1.6)), smin(mov(P), np.minimum.reduce([t(P) for t in teeth]), 0.4))
def cc(P, N):
	u = (P - pl) @ d; c = skin(P + 90); c = lerp(c, BLU, ss(-9, -3, u) * .95); c = lerp(c, V(255, 190, 90), ss(0.6, 0.2, cells(P, 1.5, 5)[0]) * 0.45 * (N[:, 2] > -0.2)); c = lerp(c, CR, ss(-0.3, -0.8, N[:, 2]) * 0.75); j = np.minimum(np.linalg.norm(P - wr, axis=1), np.linalg.norm(P - el, axis=1)); c = lerp(c, CR, ss(3.6, 2.8, j) * 0.4); c = lerp(c, SUN, ss(3.6, 6.2, u)); return lerp(c, CR, np.max([ss(0.35, 0.0, t(P)) for t in teeth], 0) * 0.8)
def dd(P, N): dd_, _, w = cells(P, 1.5, 5); return 0.34 * ss(0.55, 0.12, dd_) * ss(5, 2, (P - pl) @ d) * (N[:, 2] > -0.5)
q = mesh(g, (6, 2, -14), (62, 38, 12), 0.40, dd, cc); out += [q, flip(q)]
for p, v in ((el + A(3, 3.4, 2.8), (2.4, 2.2, 1.4)), ((el + wr) / 2 + A(1.2, -1.5, 3.6), (2.2, -1.6, 1.8)), (el + A(-6, -1.0, 3.6), (1.6, 1.6, 1.6))): s = swept([p - A(*v) * .4, p + A(*v) * .5, p + A(*v)], [1.0, .6, .05], V(243, 214, 164), 10, 8); out += [s, flip(s)]
# eyes on short stalks in their notches, two pairs of feelers, and the plated mouth
s = swept([(20.5, 7.0, 2.6), (22.6, 7.8, 4.6), (23.8, 8.3, 6.0)], [1.35, 1.15, 1.35], lambda P, t: skin(P), 16, 14); out += [s, flip(s)]
e = Piece(*(lambda m: (m.P, m.I))(mesh(ball((24.1, 8.4, 6.9), (1.75, 1.75, 2.0)), (21, 5, 4), (27, 12, 10), 0.16, None, lambda P, N: P * 0))); e.C = lerp((14, 12, 16), (74, 40, 40), ss(0.35, 0.2, cells(e.P, 0.42)[0]) * 0.5); e.C[np.linalg.norm(vn(e.P, e.I) - A(.55, .2, .81), axis=1) < 0.25] = (255, 250, 240); out += [e, flip(e)]
for (y, L, r) in ((2.0, 5.0, .42), (4.6, 14.0, .36)): s = swept([(22.5, y, 1.8), (22.5 + L * .5, y + L * .12, 3.8), (22.5 + L, y + L * .35, 3.0 + L * .12)], [r, r * .7, .08], lambda P, t: lerp((206, 110, 66), (120, 40, 30), np.sin(t * 60) * .5 + .5), 9, 30); out += [s, flip(s)]
q = mesh(lambda P: smin(ball((18.0, 2.6, -3.6), (2.6, 2.45, 4.0))(P), ball((18.4, 5.8, -3.6), (1.8, 1.0, 3.6))(P), .4), (12, -1, -12), (26, 10, 2), 0.32, None, lambda P, N: lerp(RED * .9, CR, ss(-0.1, .6, fbm(P * .5)) * .45)); out += [q, flip(q)]
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (180, -12), (90, -12), (180, -80))); save(sys.argv[2] + '/Crab.atdm', {1: (out, (0, 0, 0))}, scale=0.9, shift=(-3, 0, -1.8), lift=0.62)
