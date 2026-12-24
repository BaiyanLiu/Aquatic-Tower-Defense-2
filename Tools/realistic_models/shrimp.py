from kit import *
# scarlet cleaner shrimp: a clear-yellow body with a scarlet back and one white stripe, a toothed beak, an arched tail of overlapping rings, six long white feelers and thin jointed legs
RED, WH, YL = A(222, 38, 40), A(252, 248, 240), A(248, 200, 118)
T = tube([(28, 0, 7.4), (20, 0, 7), (8, 0, 6.4), (-4, 0, 7.6), (-14, 0, 5.4), (-22, 0, 0), (-28, 0, -4.4)], [2.0, 6.4, 7.6, 7.0, 5.7, 4.2, 2.6], n=300); RO = tube([(18, 0, 12.6), (27, 0, 12.0), (37, 0, 14.4)], [1.9, 1.3, .15], (0, 0, 1), .5)
Q = lambda P: P * (1, 1.28, 1); f = lambda P: smin(T(Q(P)) / 1.12, RO(P), 1.6)
def tv(P): _, i = T.tree.query(Q(P)); D = np.column_stack([-T.T[:, 2], 0 * T.T[:, 0], T.T[:, 0]]); D *= np.sign(D[:, 2:3]); return i / 299, np.einsum('ij,ij->i', Q(P) - T.C[i], D[i]) / T.R[i]
S0 = .43
def seg(t): k = (t - S0) / (.97 - S0) * 6; return k % 1, (t > S0) & (t < .97)
def disp(P, N): t, v = tv(P); k, on = seg(t); return np.where(on, .38 * (k - .5) , 0) * ss(-.9, -.5, v) + np.where(on, 0, -.35 * np.exp(-((t - .40) / .01) ** 2))
def col(P, N):
	t, v = tv(P); y = np.abs(P[:, 1]); w = .1 * fbm(P * .4, 2); k, on = seg(t); c = lerp(YL, lerp(YL, WH, .35), ss(-.5, -1, v)); c = lerp(c, RED, ss(.10, .26, v + w)); st = ss(1.75, 1.35, y + 4 * w) * ss(.4, .6, v); c = lerp(c, WH, np.where(RO(P) < .3, ss(13.4, 14.6, P[:, 2]) * 0, st)); c = lerp(c, c * .72, on * ss(.90, .99, k) * .7); return c
out = [mesh(f, (-33, -9, -10), (39, 9, 18), .27, disp, col)]
for x in (24, 27.5, 31): s = swept([(x, 0, RO.C[np.argmin(np.abs(RO.C[:, 0] - x))][2] + .8), (x + 2, 0, RO.C[np.argmin(np.abs(RO.C[:, 0] - x))][2] + 2.6)], [.5, .05], RED, 7, 5); out.append(s)
fc = lambda P, t: lerp(lerp(RED, (232, 70, 60), t), WH, ss(.80, .88, t))
out.append(swept([(-26, 0, -3.6), (-33, 0, -6.4), (-40, 0, -8.2)], [2.4, 2.3, .8], fc, 14, 20, squash=.4, chord=(0, 1, 0)))
for a, L in ((.35, 14), (.75, 13)): d = A(-np.cos(a) * .92, np.sin(a), -.36 * np.cos(a)); b = A(-26, 1, -3.8); s = swept([b, b + d * L * .55, b + d * L], [1.5, 3.0, 1.5], fc, 14, 20, squash=.18, chord=(np.sin(a), np.cos(a), 0)); out += [s, flip(s)]
j = lambda c, tip: lambda P, t: lerp(c, tip, ss(.45, .5, t))
for i, x in enumerate((11, 5, -1)):	# walking legs: up and out, then a long thin shin
	s = swept([(x, 3.6, 1), (x + 1 - i, 12, 4.5), (x - 1 - 2.4 * i, 17, -5), (x - 2 - 3.4 * i, 18.5, -16.8)], [.95, .75, .55, .16], lambda P, t: lerp(YL, lerp(YL, RED, .55), ss(.34, .40, t) * ss(.46, .40, t)), 9, 40); out += [s, flip(s)]
for i, (y, z) in enumerate(((5.5, -5), (9.5, -9))):	# two pairs of slim arms with small pincers
	h = A(39 - 5 * i, y, z); s = swept([(17 - 3 * i, 3.4, 1), (26 - 4 * i, 6 + 3 * i, -5 - 2 * i), (33 - 5 * i, y, z + 1.5), h], [1.1, 1.0, .9, 1.0], j(RED, WH), 9, 30); out += [s, flip(s)]
	for q in (1, -1): s = swept([h, h + A(3, .9 * q, .4 * q), h + A(6, .2 * q, 0)], [.85, .55, .06], WH, 8, 9); out += [s, flip(s)]
for i in range(5): k = int((.50 + .085 * i) * 299); c = T.C[k]; b = c - A(0, 0, T.R[k] * .75); s = swept([b + A(0, 2.4, 0), b + A(-1.2, 3.2, -3), b + A(-3.2, 3.2, -5.6)], [1.3, 1.7, .4], lerp(YL, WH, .2), 10, 12, squash=.35, chord=(1, 0, 0)); out += [s, flip(s)]
for p in ([(27, 2.2, 8), (42, 6, 20), (56, 18, 27), (62, 34, 24), (56, 48, 14)], [(28, 1.6, 9), (44, 4, 18), (62, 10, 20), (78, 20, 12)], [(28, 1.4, 9.6), (40, 2.5, 24), (50, 6, 36), (52, 12, 46)]): s = swept(p, [.62, .45, .32, .09], WH, 8, 60); out += [s, flip(s)]
s = swept([(24, 2.6, 9), (26, 4.2, 10), (27, 5.2, 10.6)], [1.0, .9, 1.2], lerp(YL, RED, .5), 12, 12); out += [s, flip(s)]; e = sphere((27.8, 6.0, 11.0), 2.0, (20, 18, 24), 28); e.C = lerp(e.C, (255, 255, 255), ss(.7, .5, np.linalg.norm(e.P - A(28.7, 7.1, 12.4), axis=1))); out += [e, flip(e)]
