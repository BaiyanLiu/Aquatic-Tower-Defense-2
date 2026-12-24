from kit import *
# manta ray: one wide wing from nose to tail, curved back tips, two rolled lobes beside a broad front mouth, eyes on the sides of the head, a small back fin and a whip tail
SP = 74.0; xl = PchipInterpolator([0, 9, 14, 26, 42, 58, 68, 74], [31, 31, 27, 22, 15, 4, -7, -19]); xt = PchipInterpolator([0, 8, 20, 36, 52, 66, 74], [-32, -27, -15, -12, -14.5, -18.5, -20.5]); zc = lambda t: 9 * (t / SP) ** 2 + 2.0 * np.sin(t / SP * np.pi)
def wing(P):
	x, t, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]; T = np.minimum(t, SP); a, b = xl(T), xt(T); L = np.maximum(a - b, .6); c = np.clip((a - x) / L, 0, 1); h0 = 1.0 + 7.6 * np.exp(-(T / 19) ** 1.7) + 2.2 * (1 - T / SP); h = h0 * 2.35 * np.sqrt(c) * (1 - c) ** .9 + .42 * np.sqrt(np.clip(c * 30, 0, 1)); d = np.abs(z - zc(T)) - h; e = np.maximum(np.maximum(x - a, b - x) * .8, t - SP); return np.where(e > 0, np.hypot(np.maximum(d, 0), e), np.maximum(d * .85, e))
LB = tube([(26, 10.5, 1), (35, 12.5, .4), (43, 12, -1.6), (48, 9.6, -3.4)], [4.6, 4.8, 3.6, 1.0], (0, .25, 1), [.6, .36, .34, .5]); TA = tube([(-26, 0, .6), (-44, 0, 1), (-72, 0, 2.4), (-104, 0, 5)], [2.4, 1.3, .85, .25]); DF = tube([(-25, 0, 2.4), (-30, 0, 6), (-34, 0, 7.4)], [4, 2.8, .6], (1, 0, .1), .22)
def f(P): Y = np.column_stack([P[:, 0], np.abs(P[:, 1]), P[:, 2]]); d = smin(wing(P), LB(Y), 2.2); d = smin(smin(d, TA(P), 1.8), DF(P), 1.2); m = np.sqrt(((P[:, 0] - 33) / 9) ** 2 + (P[:, 1] / 9.0) ** 2 + ((P[:, 2] - .3) / 2.5) ** 2); return smax(d, -(m - 1) * 2.4, .7)
def disp(P, N):
	g = 0
	for i in range(5): g = g + np.exp(-((P[:, 0] - (16 - 4.4 * i) - .12 * (np.abs(P[:, 1]) - 11)) / .5) ** 2)
	return -.7 * g * ss(4.5, 5.5, np.abs(P[:, 1])) * ss(17, 16, np.abs(P[:, 1])) * (N[:, 2] < -.3) + .06 * fbm(P * .3, 2)
B1, B2, W = A(50, 70, 230), A(90, 30, 180), A(255, 240, 170)
def col(P, N):
	x, y, z = P[:, 0], np.abs(P[:, 1]), P[:, 2]; w = fbm(P * .10 + 3, 3); c = lerp(B1, B2, ss(-.2, .3, w)); s = x - (9 + .10 * (y - 8)) ; pt = ss(-6, -2, s + 5 * w) * ss(8.5, 5, s + 3 * w) * ss(5, 9, y + 3 * w) * ss(37, 24, y + 5 * w); c = lerp(c, W, pt * .95 * (N[:, 2] > 0)); c = lerp(c, lerp(B1, (0, 220, 240), .85), ss(34, 62, y + 8 * w)); sp, _, sw = cells(P, 6.5, 9); c = lerp(c, (120, 246, 255), ss(1.5, 1.0, sp) * (sw > .55) * (N[:, 2] > 0) * ss(66, 50, y))
	u = ss(.05, -.2, N[:, 2]) * (x > -30) * (1 - (LB(np.column_stack([x, y, z])) < .6) * (x > 31)); be = lerp(W, B1, ss(58, 68, y + 6 * w) * .85 + ss(-8, -15, x) * ss(20, 30, y) * .5); d, _, h = cells(P, 8, 4); be = lerp(be, B2, ss(1.9, 1.4, d) * (h > .72) * (x < 2) * (y < 22)); c = lerp(c, be, u); m = np.sqrt(((x - 33) / 9) ** 2 + (y / 9.0) ** 2 + ((z - .3) / 2.5) ** 2); return lerp(c, (255, 90, 140), ss(1.0, .7, m)) * (1 + .05 * noise(P * .9))[:, None]
out = [mesh(f, (-106, -76, -10), (51, 76, 16), .5, disp, col)]
p, n = hit(f, (26.5, 0, 1.6), (.10, 1, .35)); e = eye(p - n * .3, n, 2.0, (255, 220, 90), B1, pupil=.55, rim=(16, 18, 28), dome=.75, lid=.3); out += e + [flip(q) for q in e]
