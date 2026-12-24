from kit import *
# chambered nautilus: a true logarithmic spiral that triples each turn, flame stripes that fade to white near the opening, a leathery hood, a pinhole eye and dozens of thin ridged tentacles
C0 = A(-9, 0, 8); R0 = 52.0; a0 = np.radians(-58); th = np.linspace(0, 2 * np.pi * 1.75, 60); RV = lambda t: R0 * 3 ** (-t / (2 * np.pi)); ctr = np.stack([C0[0] + .645 * RV(th) * np.cos(a0 - th), 0 * th, C0[2] + .645 * RV(th) * np.sin(a0 - th)], 1)
N_ = 700; T = tube(ctr, .43 * RV(th), (0, 1, 0), .84, N_); TH = np.interp(np.linspace(0, 1, N_), np.linspace(0, 1, 60), th)
o, tan = T.C[0], -T.T[0]
def whorl(P):	# distance to the nearest turn of the spiral, and how far back along it
	u = P - C0; rho = np.hypot(u[:, 0], u[:, 2]); t0 = (a0 - np.arctan2(u[:, 2], u[:, 0])) % (2 * np.pi); best = np.full(len(P), 1e9); tb = np.zeros(len(P))
	for n in (-1, 0, 1, 2):
		t = t0 + 2 * np.pi * n; tc = np.maximum(t, 0); R = RV(tc); a, b = .355 * R, .43 * R; x, y = rho - .645 * R, P[:, 1]; l = np.hypot(x, y) + 1e-9; d = np.maximum(l - l / (np.sqrt((x / a) ** 2 + (y / b) ** 2) + 1e-9), -a); d = np.where(t < 0, np.hypot(np.maximum(d, 0), np.minimum(-t, 1.6) * rho), d); k = d < best; best = np.where(k, d, best); tb = np.where(k, tc, tb)
	return best, tb
shell = lambda P: whorl(P)[0]
def info(P): t = whorl(P)[1]; u = P - C0; return t, np.hypot(u[:, 0], u[:, 2]) / RV(t), 0
WHT, ST = A(255, 244, 214), A(240, 66, 24)
def scol(P, N):
	t, q, i = info(P); w = fbm(P * .10, 3); s = np.sin(t * 13.0 + 2.6 * np.abs(P[:, 1]) / (.43 * RV(t)) + 2.2 * w); on = ss(.55, 1.5, t + .5 * w) ; c = lerp(WHT, lerp(ST, (170, 30, 170), ss(1.2, 4.6, t)), ss(-.15, .15, s) * on * ss(.36, .5, q + .15 * w)); c = lerp(c, (60, 220, 210), ss(1.1, .1, t) * .7); return c * (1 + .03 * np.sin(t * 90) + .03 * noise(P))[:, None]
out = [mesh(shell, (-60, -26, -54), (36, 26, 44), .6, lambda P, N: .07 * np.sin(info(P)[0] * 60), scol)]
# the body in the opening
inn = tube([o - tan * 6, o + tan * 3, o + tan * 9], [21, 19.5, 15], (0, 1, 0), .84); HD = ball((22, 0, -10), (14, 15.5, 13.5)); HO = ball((0, 0, 0), (22, 16.8, 9.5)); al = -.50
def hood(P): q = P - (15, 0, 4.0); return smax(HO(np.column_stack([q[:, 0] * np.cos(al) + q[:, 2] * np.sin(al), q[:, 1], -q[:, 0] * np.sin(al) + q[:, 2] * np.cos(al)])), -(q[:, 2] - 1.2 * q[:, 0] * 0 + 12), 2)
fun = tube([(20, 0, -26), (30, 0, -30), (38, 0, -30)], [6.0, 4.8, 3.8]); FL, HB, HR = A(255, 160, 190), A(130, 60, 220), A(80, 40, 190)
def bf(P): d = smin(inn(P), HD(P), 6); return smin(d, smax(fun(P), 3.0 - np.linalg.norm(P - (39.5, 0, -30), axis=1), .6), 2.5)
f = lambda P: smin(bf(P), hood(P), 1.0)
def disp(P, N): h = hood(P) < bf(P); d, _, w = cells(P, 4.2, 3); return np.where(h, .95 * ss(1.9, .3, d) * (.4 + .6 * w), .10 * fbm(P * .4, 2))
def col(P, N): h = ss(.3, -.3, hood(P) - bf(P)); w = fbm(P * .14, 3); a = lerp(FL, (250, 110, 170), ss(-.1, .4, w)); d, _, q = cells(P, 4.2, 3); b = lerp(HB, HR, ss(-.1, .3, w)); b = lerp(b, (80, 230, 226), ss(1.5, .5, d) * .6); return lerp(a, b, h)
out.append(mesh(f, (-12, -24, -46), (46, 24, 20), .5, disp, col)); rs = np.random.RandomState(6)
for k in range(17):	# tentacles that slide out of fleshy sheaths
	a = np.linspace(-.25, np.pi + .25, 17)[k] if False else 2 * np.pi * k / 17; b = A(31, 8.6 * np.cos(a), -13 + 8.4 * np.sin(a)); d = A(1, .42 * np.cos(a), .36 * np.sin(a) - .06); L = rs.uniform(30, 44); p = [b, b + d * L * .3, b + d * L * .65 + A(0, rs.normal(0, 1.6), 1.6), b + d * L * (.95, 1, 1) + A(0, rs.normal(0, 3), rs.uniform(-6, 3))]
	out.append(swept(p, [1.9, 1.5, 1.05, .22], lambda P, t: lerp((255, 196, 214), (240, 70, 160), ss(.0, .5, np.sin(t * L * 1.25))), 11, 70)); out.append(swept([b - d * 4, b + d * 3, b + d * 7], [2.9, 2.8, 2.0], FL, 12, 14))
p, n = hit(f, (21, 0, -11), (.18, 1, .02)); e = eye(p - n * .8, n, 5.0, (255, 230, 60), FL, pupil=.30, rim=(120, 70, 40), dome=.55, lid=.24, streak=.2); out += e + [flip(q) for q in e]
