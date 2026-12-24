from kit import *
# peacock mantis shrimp: smooth overlapping back plates, a short shield, oval banded eyes on stalks, paired feelers with red paddles, three pairs of thin walking legs, folded striking arms and a broad tail fan
P_ = dict(back=(20, 206, 160), deep=(10, 140, 190), edge=(255, 140, 40), shield=(70, 236, 150), belly=(255, 226, 150), arm=(255, 100, 180), joint=(70, 110, 255), club=(255, 40, 36), knob=(240, 246, 60), leg=(255, 64, 44), fan=(255, 150, 50), fan2=(60, 130, 255), eye=(230, 246, 150), band=(120, 50, 190), spot=(120, 50, 70)); P_.update(opt('pal', {})); G = type('G', (), {k: A(*v) for k, v in P_.items()}); W = opt('weapon', 'club'); CS = opt('club', 1.0)
PT = [(-40, 0, 9), (-28, 0, 14), (-14, 0, 24), (-2, 0, 36), (8, 0, 47), (18, 0, 53), (27, 0, 54)]; T = tube(PT, [7.0, 9.6, 11, 11.2, 11.2, 10.4, 5.5], (0, 1, 0), [.72, .72, .76, .82, .90, .92, .8], 300)
B = lambda P: T(P)
sh = tube([(2, 0, 42), (12, 0, 50.5), (22, 0, 54), (30, 0, 54.5)], [11.8, 12.6, 11.2, 4.6], (0, 1, 0), [.90, .94, .86, .6], 120)
f = lambda P: smin(B(P), sh(P), .8)
def tn(P): _, i = T.tree.query(P); D = np.cross(T.T[i], A(0, 1, 0)); D *= np.sign(D[:, 2:3] + 1e-9); return i / 299, np.einsum('ij,ij->i', P - T.C[i], D) / T.R[i]
NS = 9.0
def disp(P, N): t, v = tn(P); g = sh(P) < B(P); k = (t / .70 * NS) % 1; up = ss(-.5, -.1, v); return np.where(g, .10 * fbm(P * .3, 2), up * (.55 * ss(.18, .0, k) * ss(-.0, .02, k) + .35 * (1 - k) - .25) * (t < .70))
def col(P, N):
	t, v = tn(P); g = sh(P) < B(P) + .05; k = (t / .70 * NS) % 1; w = fbm(P * .12 + 5, 3); up = ss(-.45, -.1, v + .15 * w); c = lerp(G.back, G.deep, ss(-.15, .3, w) * .8); c = lerp(c, G.edge, ss(.14, .07, k) * ss(.0, .03, k) * .85); c = lerp(c, G.deep * .55, ss(.93, .985, k) * .8); s = lerp(G.shield, G.back, ss(-.05, .35, w) * .7)
	d, _, h = cells(P, 5.0, 3); lo = ss(.35, -.15, v); s = lerp(s, G.spot, ss(1.7, 1.25, d) * (h > .35) * lo * .9); s = lerp(s, (246, 240, 220), ss(.55, .15, np.abs(d - 1.75)) * (h > .35) * lo * .8); c = np.where(g[:, None], s, c); c = lerp(G.belly, c, np.where(g, ss(-.75, -.4, v), up)); return c * (1 + .04 * noise(P * 1.4))[:, None]
out = [mesh(f, (-50, -16, -2), (36, 16, 70), .42, disp, col)]
def seg(pts, r, c, chord=None, flat=1.0, h=.34, n=60):
	t = tube(pts, r, chord, flat, n); lo, hi = t.C.min(0) - max(r) - 1, t.C.max(0) + max(r) + 1; q = mesh(t, lo, hi, h, None, (lambda P, N: c(P, t.tree.query(P)[1] / (n - 1), N)) if callable(c) else (lambda P, N: lerp(c, c * .7, ss(-.1, .4, fbm(P * .4, 2)) * .5))); out.extend([q, flip(q)]); return t
# tail fan: a toothed end plate between two pairs of paddles
q = mesh(tube([(-37, 0, 10), (-46, 0, 8), (-55, 0, 7)], [8.5, 8.6, 5.0], (0, 1, 0), [.45, .28, .16], 80), (-64, -11, 0), (-32, 11, 18), .36, lambda P, N: .5 * np.exp(-(np.abs(P[:, 1]) / .8) ** 2) * (N[:, 2] > 0) + .35 * np.exp(-((np.abs(P[:, 1]) - 4) / .7) ** 2) * (N[:, 2] > 0), lambda P, N: lerp(lerp(G.back, G.fan, ss(-44, -52, P[:, 0])), G.fan2, ss(1.6, 1.0, np.hypot((P[:, 0] + 43) / 2, np.abs(P[:, 1]) - 4.5)))); out.append(q)
for y in (1.6, 4.0): s = swept([(-57 + y * .6, y, 7), (-61.5 + y * .7, y * 1.15, 6.4)], [.8, .08], G.edge, 8, 6); out += [s, flip(s)]
fan = lambda P, t, N: lerp(lerp(G.fan, G.fan * .8, ss(0, .3, fbm(P * .4))), G.fan2, ss(.55, .75, t) * ss(.98, .9, t)) 
seg([(-36, 6, 9), (-44, 13, 7.5), (-53, 18, 6.5), (-60, 20, 6)], [2.6, 5.2, 5.4, 2.4], fan, (0, 1, 0), [.6, .2, .16, .2]); seg([(-35, 7, 8), (-41, 17, 6.4), (-47, 24, 5.4), (-52, 28, 5)], [2.4, 4.8, 4.8, 2.0], fan, (.4, 1, 0), [.6, .2, .16, .2])
for x, a in ((-52, 16), (-58, 20), (-47, 22)):
	for k in range(6): b = A(x - k * .9, a + 2.5 - k * .6, 6); s = swept([b, b + A(-4.5, 2.2, -.4)], [.22, .04], G.edge, 5, 4); out += [s, flip(s)]
for i, (u, x2, y2) in enumerate(((.42, -8, 24), (.52, 6, 27), (.62, 20, 26))):	# walking legs
	c = T.C[int(u * 299)]; b = c + A(0, 7.5, -5.5); k = A((b[0] + x2) / 2 + 1, y2 - 3, b[2] - 5); s = swept([b, k, A(x2, y2, 8), A(x2 + 1.5, y2 + .8, -2)], [1.7, 1.35, 1.0, .30], lambda P, t: lerp(G.leg, G.edge, ss(.45, .5, t) * ss(.62, .57, t) + ss(.85, 1, t)), 10, 34); out += [s, flip(s)]
for i in range(5):	# swimmerets under the tail
	c = T.C[int((.10 + .065 * i) * 299)]; s = swept([c + A(0, 5.5, -5), c + A(-1.5, 7.5, -9.5), c + A(-4, 8, -13)], [1.8, 2.2, .6], G.edge, 10, 12, squash=.35, chord=(1, 0, 0)); out += [s, flip(s)]
# eyes: two halves split by a band, on stalks
s = swept([(28, 4.0, 55.5), (30, 6.0, 60), (31, 7.4, 64)], [1.9, 1.6, 2.2], lambda P, t: lerp(G.joint, G.edge, t), 14, 16); out += [s, flip(s)]
ex = A(32.6, 8.2, 67.0); a = A(.15, -.35, .92); a /= np.linalg.norm(a); r_ = A(.78, .60, .1); r_ -= a * (a @ r_); r_ /= np.linalg.norm(r_); b = np.cross(a, r_); e = sphere((0, 0, 0), 1, n=60); L = e.P.copy(); e.P = ex + 4.2 * L[:, :1] * r_ + 4.0 * L[:, 1:2] * b + 5.6 * L[:, 2:] * a; e.C = lerp(G.eye, G.eye * .72, ss(-.2, .5, fbm(L * 4, 2))); e.C = lerp(e.C, G.band, ss(.17, .11, np.abs(L[:, 2]))); 
for z0, r0 in ((.42, .17), (-.42, .17), (0, .10)): e.C = lerp(e.C, (10, 8, 14), ss(r0 + .05, r0, np.linalg.norm((L - A(np.sqrt(1 - z0 ** 2) * .97, .10, z0)) * (1, 1, .75), axis=1)))
e.C = lerp(e.C, (255, 255, 255), ss(.13, .08, np.linalg.norm(L - A(.62, .45, .62), axis=1))); e = outward(e); out += [e, flip(e)]
for p in ([(31, 2.2, 53), (40, 4, 59), (52, 10, 69), (62, 17, 73)], [(31, 2.2, 53), (41, 6, 57), (53, 15, 62), (60, 24, 62)], [(31, 2.2, 53), (42, 3, 56), (55, 6, 60), (66, 9, 60)]): s = swept(p, [.95, .6, .4, .12], lambda P, t: lerp(G.edge, G.leg, np.sin(t * 90) * .5 + .5), 8, 60); out += [s, flip(s)]
s = seg([(29, 5.5, 51), (37, 11, 51), (45, 15, 52)], [1.6, 3.8, 1.8], lambda P, t, N: lerp(G.leg, G.edge, ss(.5, 1, t)), (0, .5, 1), [.8, .22, .25])	# the paddle beside each feeler
for i in range(3):	# small feeding arms tucked under the shield
	s = swept([(16 - 3 * i, 6, 42 - 2 * i), (25 - 2 * i, 9 - i, 35 - 2 * i), (30 - 2 * i, 6 - i, 41 - 2 * i)], [1.6, 1.3, .9], G.arm, 10, 20); out += [s, flip(s)]; q = sphere((30.5 - 2 * i, 5.8 - i, 42 - 2 * i), (2.2, 1.4, 2.4), G.edge, 14); out += [q, flip(q)]
# striking arms
armc = lambda P, t, N: lerp(lerp(G.arm, G.arm * .75, ss(0, .35, fbm(P * .35, 2))), G.joint, np.maximum(ss(.85, .97, t), ss(.12, .03, t)))
seg([(17, 8, 43), (27, 13, 36), (38, 16, 31)], [3.6, 5.2, 3.6], armc, (0, 0, 1), [.8, .62, .7]); seg([(38, 16, 31), (41, 16, 34), (43, 16, 37)], [3.4, 3.6, 2.9], lambda P, t, N: lerp(G.joint, G.arm, ss(.4, .9, t)))
if W == 'club':
	k = CS; e0 = A(43, 16, 37); e1 = A(54 + 4 * k, 15, 37 + 2 * k); seg([e0, (e0 + e1) / 2 + A(0, 0, 1.6), e1], [2.7, 3.0 + .4 * k, 2.6 + .5 * k], armc, (0, 0, 1), .8); h = e1 + A(1.5 * k, 0, -5.0 * k)
	g = lambda P: smin(ball(h, (5.4 * k, 4.9 * k, 6.4 * k))(P), tube([e1 + A(.5, 0, 0), h], [2.8 * k ** .5, 4 * k], n=40)(P), 1.6 * k); q = mesh(g, h - 8.5 * k - 2, h + 8.5 * k + A(3, 3, 6), .36 * max(1, k * .75), lambda P, N: .08 * fbm(P * .6, 2), lambda P, N: lerp(lerp(G.club, G.club * .72, ss(0, .4, fbm(P * .2, 2))), G.knob, ss(.35, .75, ((P - h) / k / A(5.4, 4.9, 6.4)) @ A(.80, 0, -.6)))); out += [q, flip(q)]
	s = swept([h + A(-1, 0, -5 * k), h + A(-3.5 * k, 0, -8.4 * k), h + A(-7 * k, 0, -9.0 * k)], [2.0 * k, 1.2 * k, .15], G.knob, 10, 14); out += [s, flip(s)]
else:
	L = opt('reach', 1.0); e0 = A(43, 16, 37); e1 = A(43 + 21 * L, 14, 44); seg([e0, (e0 + e1) / 2 + A(0, 0, 1.4), e1], [2.7, 3.3, 2.1], armc, (0, 0, 1), .7); D = [e1, e1 + A(13 * L, -1, 1.5), e1 + A(26 * L, -2, -2), e1 + A(37 * L, -2.5, -8)]; s = swept(D, [2.0, 1.8, 1.3, .08], lambda P, t: lerp(G.club, G.knob, ss(.35, .95, t)), 14, 50, squash=.6); out += [s, flip(s)]; C = spline(D, 40)
	for i in range(7 if W == 'spear' else 5):	# the row of long barbs that spear fish
		j = 6 + i * (4 if W == 'spear' else 6); b = C[j]; l = (7.5 - .7 * i) if W == 'spear' else 6.5; d = A(.75, 0, -1) if W == 'spear' else A(-.9, 0, -.7); s = swept([b, b + d * l * .5 + A(-.3, 0, -.3), b + d * l], [.95, .6, .05], G.knob, 9, 9); out += [s, flip(s)]
		if W != 'spear': s = swept([b, b + A(-.5, 0, .6) * l], [.9, .05], G.knob, 9, 6); out += [s, flip(s)]
