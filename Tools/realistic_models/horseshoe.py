from kit import *
# horseshoe crab: a smooth domed front shield drawn back into two points, eyes on its ridges, a hinged rear shield with movable side spines, a long tail spike and jointed legs underneath
def ell(c, r): return ball(c, r)
T1 = ell((1, 0, -2), (34, 34, 23)); CUT = ell((-31, 0, 6), (27, 25.5, 60)); rg = tube([(20, 13, 12), (8, 18.5, 16), (-6, 19, 15), (-16, 17, 9)], [1.6, 2.6, 2.4, 1.0]); mr = tube([(24, 0, 13.5), (10, 0, 19.6), (-2, 0, 20.5)], [1.2, 2.0, 1.6])
Y_ = lambda P: np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])
def fr(P): d = smin(smin(T1(P), rg(Y_(P)), 4), mr(P), 3); return smax(smax(d, -(P[:, 2] + 1.0), 1.2), -CUT(P), 1.6)
R1 = body([(-39, 6, 2, -.4, 5, 2.2), (-34, 9, 2, -.6, 12, 2.2), (-22, 13, 2, -.8, 19, 2.1), (-10, 16.5, 2, -.8, 21.5, 2.1), (-2, 16.5, 2, -.8, 18, 2.1)])
def f(P): return np.minimum(fr(P), R1(P))
P6 = [(-8 - 5 * i, 6.5 - .8 * i) for i in range(6)]
def disp(P, N):
	rear = R1(P) < fr(P); x, y = P[:, 0], np.abs(P[:, 1]); d = np.min([np.hypot(x - a, y - b) for a, b in P6], 0); rim = np.exp(-((np.hypot(P[:, 0] - 1, P[:, 1]) - 32.3) / .8) ** 2) * (P[:, 2] < 5); return np.where(rear, -.6 * ss(1.4, .5, d) * (N[:, 2] > .3) + .5 * np.exp(-(y / 1.5) ** 2), 0) + .10 * fbm(P * .3, 2)
C1, C2, HI = A(222, 116, 40), A(150, 50, 60), A(255, 206, 90)
def col(P, N):
	w = fbm(P * .07 + 4, 3); c = lerp(C1, C2, ss(-.15, .35, w)); c = lerp(c, HI, np.maximum(ss(2.6, 0, rg(Y_(P))), ss(2.2, 0, mr(P))) * .55); d, _, h = cells(P, 3.0, 2); c = lerp(c, C2 * .6, ss(.6, .3, d) * (h > .6) * .5); q = np.hypot(P[:, 0] - 1, P[:, 1]); c = lerp(c, (20, 190, 180), ss(20, 31, q + 3 * w) * (R1(P) >= fr(P)) * .9); c = lerp(c, (130, 70, 220), ss(9, 19, np.abs(P[:, 1]) + 3 * w) * (R1(P) < fr(P)) * .85); c = lerp(c, HI, ss(3, 0, P[:, 2]) * .8); gap = ss(1.6, .3, np.abs(fr(P) - R1(P))); c = lerp(c, C2 * .5, gap * .7); return lerp(c, C2 * .7, ss(-.4, -.8, N[:, 2])) * (1 + .05 * noise(P))[:, None]
out = [mesh(f, (-46, -37, -4), (38, 37, 26), .45, disp, col)]
for i in range(6): x = -13 - 4.4 * i; y = float(R1.wid(x)) - .6; s = swept([(x, y, 2.0), (x - 3.2, y + 3.6, 2.2), (x - 7.2, y + 5.0, 2.0)], [1.2, .8, .08], lambda P, t: lerp(C1, HI, t), 9, 12); out += [s, flip(s)]
out.append(swept([(-36, 0, 3.4), (-50, 0, 5), (-66, 0, 6.6), (-80, 0, 7.6)], [2.6, 1.9, 1.2, .08], lambda P, t: lerp(HI, (130, 70, 220), t), 12, 60, squash=.8))
p, n = hit(f, (4, 0, 14), (.1, 1, .22)); 
e = sphere((0, 0, 0), 1, (24, 20, 22), 40); L = e.P.copy(); b = np.cross(n, (1, 0, 0)); b /= np.linalg.norm(b); a = np.cross(b, n); e.P = p + n * 1.3 * L[:, 2:] + a * 4.0 * L[:, :1] + b * 2.1 * L[:, 1:2]; e.C = lerp((30, 26, 30), (96, 78, 70), ss(.32, .18, cells(e.P, .6)[0]) * .6); e.C = lerp(e.C, (255, 255, 255), ss(.22, .14, np.linalg.norm(L - A(.3, .35, .88), axis=1))); e = outward(e); out += [e, flip(e)]
for x in (30.0,):
	for y in (1.4,): p, n = hit(f, (26, y, 6), (.8, 0, .7)); s = sphere(p, .5, (24, 20, 22), 12); out += [s, flip(s)]
for i, x in enumerate((16, 9, 2, -5, -12)): s = swept([(x, 9, 1), (x + 2, 21, 2.6 - 1.2), (x + 1 - i, 28 - i, -3.2), (x - 1 - i, 30 - i, -8.6)], [2.0, 1.7, 1.2, .35], lambda P, t: lerp(C1, HI, ss(.4, 1, t)), 10, 26); out += [s, flip(s)]
