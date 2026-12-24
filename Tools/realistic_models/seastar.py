from kit import *
# sea star: five tapering arms, a net of small plates with rows of blunt knobs, a sieve plate off centre, tube feet along the undersides
rs = np.random.RandomState(3); AN = [2 * np.pi * k / 5 for k in range(5)]; arms = []
for k, a in enumerate(AN): o = A(np.cos(a), np.sin(a), 0); s = A(-o[1], o[0], 0) * (1.8, -1.6, 1.4, -2.0, 1.2)[k]; arms.append(tube([o * 3, o * 17 + s * .3, o * 32 + s * 1.2, o * 43 + s * .6 + A(0, 0, 1.4), o * 50 - s * .6 + A(0, 0, 4.2)], [12.4, 10.2, 7.6, 5.4, 2.7], None))
D = ball((0, 0, 0), (17, 17, 10)); f = lambda P: smax(smin(_sm(P), D(P), 6), -(P[:, 2] + 6.2 - .055 * np.maximum(np.hypot(P[:, 0], P[:, 1]) - 34, 0) ** 1.4), 2.2)
def _sm(P):
	d = arms[0](P)
	for a in arms[1:]: d = smin(d, a(P), 3.5)
	return d
KN, KR, KC = [], [], []	# knobs: a row down the middle of each arm, one along each side, and a ring in the centre
for k, t in enumerate(arms):
	for j, i in enumerate(np.linspace(28, 150, 12).astype(int)):
		c = t.C[i]; s = np.cross(t.T[i], (0, 0, 1)); s /= np.linalg.norm(s)
		for q, r, red in ((A(0, 0, 1), 1.0, j % 3 != 2), (s * .74 + A(0, 0, .68), .85, j % 2 == 0), (-s * .74 + A(0, 0, .68), .85, j % 2 == 1), (s + A(0, 0, .02), .8, False), (-s + A(0, 0, .02), .8, False)): p, n = hit(f, c, q, 30); KN.append(p + n * .15); KR.append(r * (.45 + .11 * t.R[i])); KC.append(red)
for a in np.linspace(0, 2 * np.pi, 10, endpoint=False): p, n = hit(f, (9 * np.cos(a), 9 * np.sin(a), 0), (0, 0, 1), 30); KN.append(p); KR.append(1.3); KC.append(False)
KN, KR, KC = np.array(KN), np.array(KR), np.array(KC); KT = cKDTree(KN); MD, _ = hit(f, (5, -5.5, 0), (0, 0, 1), 30)
def kn(P): d, i = KT.query(P); return ss(1.15, .35, d / KR[i]), KC[i], KR[i]
def disp(P, N): k, _, r = kn(P); d1, d2, h = cells(P, 2.6, 4); u = ss(-.3, .1, N[:, 2]); return u * (.24 * ss(.1, 1.0, d2 - d1) + 1.05 * k * r) 
def col(P, N):
	w = fbm(P * .09 + 2, 3); r = np.hypot(P[:, 0], P[:, 1]); c = lerp((255, 120, 50), (250, 70, 80), ss(-.15, .35, w)); c = lerp(c, (255, 214, 50), ss(19, 5, r)); c = lerp(c, (200, 40, 190), ss(22, 44, r) * .95); d1, d2, h = cells(P, 2.6, 4); c = lerp(c, (255, 190, 130), ss(.5, 1.2, d2 - d1) * .35); c = lerp(c, (90, 90, 255), ss(45.5, 49.5, r) * .9); k, red, _ = kn(P); kc = np.where(red[:, None], A(40, 220, 226), A(255, 240, 170)); c = lerp(c, kc, ss(.12, .4, k)); m = np.linalg.norm(P - MD, axis=1); c = lerp(c, lerp((250, 232, 200), (220, 170, 120), ss(0, .5, np.sin(np.arctan2(P[:, 1] - MD[1], P[:, 0] - MD[0]) * 14))), ss(2.6, 2.2, m)); return lerp(c, (244, 214, 176), ss(-.3, -.7, N[:, 2]))
out = [mesh(f, (-50, -56, -11), (60, 56, 16), .42, disp, col)]
for t in arms:
	for i in np.linspace(44, 140, 7).astype(int):
		s = np.cross(t.T[i], (0, 0, 1)); s /= np.linalg.norm(s)
		for g in (1, -1): b = t.C[i] + s * g * t.R[i] * .30 + A(0, 0, -4); q = b + s * g * 1.6 + A(0, 0, -3.4); q[2] = max(q[2], -8.0); out.append(swept([b, (b + q) / 2 + A(0, 0, .4), q], [.62, .5, .85], (255, 220, 160), 8, 9))
