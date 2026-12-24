from kit import *
# a giant octopus: the bag of the body hangs behind the head, raised eyes with bar-shaped pupils, a siphon, webbing between the arms and two rows of suckers
rs = np.random.RandomState(4); arms = []; ups = []
for k in range(8):
	# straight and reaching out over the seabed: the game curls them (ATDEnemy::Tick), and a curl sculpted in as well would fold into kinks
	a = np.radians(22.5 + 45 * k); o = A(np.cos(a), np.sin(a), 0); z = A(0, 0, 1); c = A(5, 0, 0); L = (1.0, .95, 1.0, .92, .92, 1.0, .95, 1.0)[k]
	arms.append(tube([c + o * 8 + z * 30, c + o * 24 + z * 27, c + o * 40 + z * 14.5] + [c + o * d * L + z * h for d, h in ((56, 7.5), (72, 5), (87, 4), (101, 3.6), (114, 3.6))], [9.5, 9.0, 7.6, 6.0, 4.5, 3.1, 1.9, 0.5], n=260))
m0, m1 = A(-6, 0, 56), A(-52, 0, 66)
bag = ball((0, 0, 0), (33, 25.5, 23)); ca, sa = np.cos(0.20), np.sin(0.20)
def sac(P): q = P - (-37, 0, 65); q = np.column_stack([q[:, 0] * ca - q[:, 2] * sa, q[:, 1], q[:, 0] * sa + q[:, 2] * ca]); q[:, 1:] *= (1 + 0.10 * np.clip(q[:, 0] / 33, -1, 1))[:, None]; return smin(bag(q), ball(m0, 15)(P), 8.0)
head = ball((9, 0, 47), (18, 18, 17)); browL = ball((13, 13, 59), (8.5, 7.5, 8)); skirt = 34.0
def web(P):	# the skin between the arms: a tent that hangs lowest and shortest midway between two of them
	q = P - (5, 0, 0); r = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 1], q[:, 0]); m = np.abs(np.cos(4 * a)); R = 41 - 13 * m ** 1.5; top = 33 - 0.0125 * r ** 2 - 4.5 * m * ss(8, 26, r); d = np.abs(q[:, 2] - top) - 2.0
	return np.maximum(d * 0.75, r - R)
fun = tube([(3, 17, 36), (12, 23, 35), (21, 24.5, 38)], [5.5, 4.4, 3.4])
def f(P):
	Y = P * (1, 1, 1); Y = np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]); d = smin(sac(P), head(P), 9.0); d = smin(d, browL(Y), 5.0); ar = np.minimum.reduce([a(P) for a in arms]); ar = smin(ar, web(P), 4.0); d = smin(d, ar, 8.0)
	h = np.linalg.norm(P - (21.6, 24.6, 38.2), axis=1) - 2.4; return smin(d, smax(fun(P), -h, 0.8), 2.0)
AC = np.vstack([a.C for a in arms]); AT = cKDTree(AC); AR = np.concatenate([a.R for a in arms]); AU = np.concatenate([np.linspace(0, 1, 260)] * 8)
def warts(P): d, _, w = cells(P, 5.2, 2); return ss(2.3, 0.3, d) * (w > 0.42) * w
def disp(P, N):
	r, i = AT.query(P); on = ss(0.10, 0.25, AU[i]) * (r < AR[i] * 1.5); up = ss(-0.1, 0.4, N[:, 2]); ey = ss(8, 12, np.linalg.norm(np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]) - (16, 19, 61), axis=1))
	return up * ey * (1 - 0.65 * on) * (1.15 * warts(P) + 0.22 * fbm(P * 0.45, 2)) - 0.6 * np.exp(-((P[:, 0] + 2 + 0.35 * (P[:, 2] - 50)) / 1.4) ** 2) * ss(12, 18, np.abs(P[:, 1])) * ss(40, 46, P[:, 2]) * ss(68, 60, P[:, 2])
V = paint_of(.62); TOP, DEEP, PALE, CROWN, MIDA, TIP, SPOT = V(160, 70, 236), V(104, 36, 196), V(255, 176, 150), V(250, 60, 150), V(30, 120, 250), V(40, 246, 214), V(255, 196, 50)
def col(P, N):
	c = lerp(TOP, DEEP, ss(-0.2, 0.45, fbm(P * 0.055 + 1, 3))); d1, d2, w = cells(P, 7.0, 6); r, i = AT.query(P); on = ss(0.08, 0.2, AU[i]) * (r < AR[i] * 1.7); c = lerp(c, lerp(MIDA, TIP, ss(.45, .85, AU[i])), ss(.18, .5, AU[i] + .05 * fbm(P * .1, 2)) * on); c = lerp(c, lerp(CROWN, V(255, 130, 60), ss(-48, -70, P[:, 0])), ss(-12, -44, P[:, 0] + 8 * fbm(P * .06 + 4, 2)) * ss(44, 54, P[:, 2]) * .92); c = lerp(c, V(214, 130, 250), ss(0.4, 4.5, d2 - d1) * (w > 0.55) * 0.3 * (1 - on)); s1, _, sw = cells(P, 11.0, 12); s1 = s1 + .5 * noise(P * .5); big = 1.5 + 1.5 * sw; c = lerp(c, SPOT, ss(big + .5, big - .3, s1) * (sw > .3) * ss(-.1, .3, N[:, 2]) * ss(.62, .4, AU[i] * on)); c = lerp(c, DEEP * .7, ss(.8, .3, np.abs(s1 - big - .6)) * (sw > .3) * ss(-.1, .3, N[:, 2]) * ss(.62, .4, AU[i] * on) * .8); c = lerp(c, DEEP, ss(1.6, 0.0, d2 - d1) * 0.16)
	c = lerp(c, V(255, 200, 240), warts(P) * 0.35 * ss(-0.1, 0.4, N[:, 2])); h, _, w = cells(P, 1.5, 8); c = lerp(c, DEEP * 0.6, ss(0.45, 0.2, h) * (w > 0.5) * 0.45); r, i = AT.query(P); un = ss(-0.15, -0.65, N[:, 2]) * (P[:, 2] < 40); c = lerp(c, PALE, un * 0.85); return c * (1 + 0.05 * noise(P * 1.3))[:, None]
out = [mesh(f, (-112, -118, -3), (122, 118, 102), 0.95, disp, col)]
for a in arms:	# suckers: soft cups in two rows down the inner face, shrinking to the tip
	n = 260; al = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a.C, axis=0), axis=1))]; s = 26.0; side = 1; dn = A(0, 0, -1.0); D = np.zeros((n, 3)); v = dn - a.T[0] * (a.T[0] @ dn); D[0] = v / np.linalg.norm(v)
	for i in range(1, n): v = D[i - 1] - a.T[i] * (a.T[i] @ D[i - 1]); D[i] = v / np.linalg.norm(v)
	while s < al[-1] - 1:
		i = min(int(np.searchsorted(al, s)), n - 1); R = a.R[i]; cr = 0.36 * R + 0.12; b = np.cross(a.T[i], D[i]); q = D[i] * 0.84 + b * side * 0.54; q /= np.linalg.norm(q); p = a.C[i] + q * R; prof = [(cr * .7, -.5 * cr), (cr * 1.0, .10 * cr), (cr * .98, .42 * cr), (cr * .78, .52 * cr), (cr * .55, .30 * cr), (cr * .28, .06 * cr), (0.02, .02 * cr)]
		t = np.linspace(0, 2 * np.pi, 14, endpoint=False); T2 = np.cross(q, a.T[i]); T2 /= np.linalg.norm(T2); T1 = np.cross(T2, q); X = np.vstack([p + r * (np.cos(t)[:, None] * T1 + np.sin(t)[:, None] * T2) + h * q for r, h in prof]); C = np.repeat(np.array([V(255, 150, 130), V(255, 196, 160), V(255, 230, 200), V(255, 214, 180), V(255, 150, 130), V(226, 80, 120), V(160, 40, 120)], float), 14, 0)
		out.append(outward2(Piece(X, grid(14, len(prof), True), C), q)); s += 2 * cr * 0.62 + 0.15; side = -side
p, n = hit(f, (14, 0, 61.5), (0.42, 1, 0.12)); e = eye(p - n * 0.8, n, 5.6, V(255, 226, 50), TOP, rim=(70, 30, 40), slit=(0.62, 0.20), dome=0.75, lid=0.2, streak=0.35)
g = np.asarray(n); up = A(0, 0, 1) - g * g[2]; up /= np.linalg.norm(up); lid = mesh(lambda P: np.maximum(np.maximum(np.linalg.norm(P - (p - n * 0.8), axis=1) - 6.7, 5.4 - np.linalg.norm(P - (p - n * 0.8), axis=1)), -((P - p) @ up - 2.3 + 0.10 * ((P - p) @ np.cross(up, g)) ** 2 * 0.35)), p - 9, p + 9, 0.35, None, lambda P, N: lerp(TOP, DEEP, 0.3 + fbm(P * .3)))
out += e + [lid] + [flip(q) for q in e] + [flip(lid)]
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (110, -10), (180, -10), (215, -8))); save(sys.argv[2] + '/Kraken.atdm', {1: (out, (0, 0, 0))}, scale=1.62, lift=0.62)
