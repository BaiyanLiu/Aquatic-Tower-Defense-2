from kit import *
# green sea turtle: a low streamlined shell with five centre plates, four pairs beside them and a rim of small ones, long wing-like front flippers, short rear ones, a beaked head in scales
S = body([(-44, 9.4, 8, 6.4, .8, 2), (-36, 14.5, 8.4, 4.6, 13, 2), (-20, 22.5, 9, 2.6, 25, 2), (0, 27, 9, 1.6, 31, 2), (16, 24.6, 9, 2, 28.5, 2), (27, 17.5, 9, 3.4, 17.5, 2), (33, 11.5, 9, 6, .1, 2)])
H = body([(20, 13, 9, 4, 7, 2), (32, 14.5, 10, 4.6, 6.6, 2), (42, 18.4, 12, 6, 7.8, 2), (50, 19.6, 12.6, 6.6, 8.4, 2.1), (56, 17, 12, 7, 6.6, 2.1), (60.5, 13.2, 11, 7.2, 3.0, 2), (62.5, 10, 9.6, 8.4, .1, 2)])
FF = tube([(18, 20, 8), (25, 34, 8.6), (18, 48, 7.4), (2, 58, 5.6), (-15, 63, 4.4)], [6.8, 8.2, 7.8, 5.6, 1.2], (1, .15, 0), [.42, .27, .2, .17, .3]); RF = tube([(-27, 16, 7), (-36, 25, 5.6), (-45, 32.5, 4.2), (-52, 37, 3.4)], [5.4, 6.4, 5.8, 1.6], (.7, .7, 0), [.42, .27, .2, .3]); TL = tube([(-40, 0, 7), (-50, 0, 5.4)], [2.6, .4])
abs_ = lambda P: np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]])
def limb(P): Y = abs_(P); return np.minimum(np.minimum(H(P), TL(P)), np.minimum(FF(Y), RF(Y)))
f = lambda P: smin(S(P), limb(P), 1.4)
SD = [(25, 0), (12.5, 0), (-2, 0), (-16.5, 0), (-30, 0)] + [(17, 16), (5, 19.5), (-10, 19), (-23.5, 14.5)]; th = np.linspace(.18, np.pi - .12, 12); SD = np.array(SD + [(np.where(np.cos(a) > 0, 33, 44) * np.cos(a) - .5, 32 * np.sin(a) ** .9) for a in th])
def scute(P): Y = np.stack([P[:, 0], np.abs(P[:, 1])], 1); d = np.linalg.norm(Y[:, None] - SD[None], axis=2); d[:, 9:] += 1.5; o = np.sort(d, axis=1); i = d.argmin(1); q = Y - SD[i]; return o[:, 1] - o[:, 0], i, np.arctan2(q[:, 1], q[:, 0]), o[:, 0]
sk = lambda P: ss(.15, -.15, limb(P) - S(P))
def mz(P): return P[:, 2] - (9.2 + .18 * (P[:, 0] - 55))
def disp(P, N):
	e, i, a, r = scute(P); k = sk(P); d1, d2, _ = cells(P, 3.0, 2); up = ss(-.1, .3, N[:, 2]); m = np.exp(-(mz(P) / .32) ** 2) * ss(48.5, 50, P[:, 0]) * k
	return (1 - k) * up * (-.75 * ss(1.5, 0, e) + .28 * ss(0, 8, e)) + k * (-.16 * ss(.7, 0, d2 - d1)) - .7 * m
G1, G2, DK, YL, SK, SKD, PL = A(255, 150, 40), A(224, 84, 34), A(110, 26, 60), A(255, 224, 80), A(150, 246, 190), A(20, 170, 150), A(255, 246, 200)
def col(P, N):
	e, i, a, r = scute(P); k = sk(P); w = fbm(P * .1 + i[:, None] * 7.3, 2); ry = noise(np.column_stack([a * 5 + i * 9, r * .10, i * 3.1])); c = lerp(G1, G2, ss(-.2, .5, ry + w)); c = lerp(c, YL, ss(.12, .5, ry - .2 * w) * .75 * ss(.5, 3, e)); c = lerp(c, lerp((60, 206, 90), (20, 150, 110), ss(-.2, .4, w)), (i >= 9) * .9); c = lerp(c, DK, ss(1.3, .3, e) * .9); c = lerp(c, PL, ss(-.1, -.5, N[:, 2]))
	d1, d2, h = cells(P, 3.0, 2); s = lerp(SKD, lerp(SKD, SK, .45), h); s = lerp(s, lerp(SK, (240, 244, 214), .35), ss(1.0, .25, d2 - d1)); s = lerp(s, PL, ss(-.2, -.7, N[:, 2]) * .9); beak = ss(57.5, 59.5, P[:, 0]); s = lerp(s, (255, 206, 70), beak * .8); s = lerp(s, (50, 60, 40), np.exp(-(mz(P) / .36) ** 2) * ss(48.5, 50, P[:, 0]) * .9); return lerp(c, s, k)
out = [mesh(f, (-58, -66, 0), (64, 66, 30), .55, disp, col)]
p, n = hit(f, (52, 0, 14.6), (.25, 1, .2)); e = eye(p - n * .5, n, 2.5, (255, 206, 60), SKD, pupil=.58, rim=(40, 40, 26), dome=.72, lid=.3); out += e + [flip(q) for q in e]
for q in out: q.P = q.P * (1, .82, 1) + (0, 0, 0) if False else q.P
