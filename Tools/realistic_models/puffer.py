from kit import *
# an inflated porcupinefish: a stretched pale belly under a broad blunt head, big side-set eyes, a parrot-like beak, long two-rooted spines that point back, small fins set far to the rear
B = ball((-3, 0, -4), (27, 26, 25)); H = ball((13, 0, 5), (18.5, 20.5, 14.5)); PD = tube([(-22, 0, 6), (-31, 0, 7), (-40, 0, 7)], [10, 5.2, 3.6], (0, 0, 1), 0.72); SN = ball((27, 0, 4.5), (7.5, 8.5, 6.8))
def f(P):
	d = smin(smin(B(P), H(P), 8), PD(P), 7); d = smin(d, SN(P), 6); x, y, z = P.T; m = np.sqrt(((x - 36.5) / 5.5) ** 2 + (y / 4.4) ** 2 + ((z - 4.2) / 2.1) ** 2); d = smax(d, -(m - 1) * 2.4, 0.9); br = ball((14, 0, 11), (6, 23.5, 7)); return smin(d, br(P), 6)
V = paint_of(.74); OL, DK, WH, YE = V(214, 191, 84), V(172, 138, 58), V(246, 240, 216), V(230, 208, 98)
def blot(P):	# the dark saddles: over the eyes, behind the head, on the back and round the back fin
	x, y, z = P.T; y = np.abs(y); b = 0.0; w = 2.6 * fbm(P * 0.14, 3)
	for c, r in (((14, 13, 17), (4.0, 8, 9)), ((-3, 0, 21), (6.5, 7.5, 8)), ((-5, 19, 13), (6, 7, 8)), ((-21, 0, 16), (7, 8, 8))): b = np.maximum(b, ss(1.15, 0.85, np.sqrt(((x - c[0]) / r[0]) ** 2 + ((y - c[1]) / r[1]) ** 2 + ((z - c[2]) / r[2]) ** 2) + w * 0.09))
	return b
def paint(P, N):
	z = P[:, 2]; w = 3 * fbm(P * 0.11 + 4, 3); c = lerp(OL, YE, ss(8, -4, z + w)); c = lerp(c, WH, ss(-1, -10, z + w)); c = lerp(c, DK, blot(P) * 0.9); d, _, q = cells(P, 2.6, 3); return lerp(c, DK * 0.8, ss(0.75, 0.45, d) * (q > 0.35) * ss(-8, 0, z) * 0.7)
def col(P, N):
	c = paint(P, N); m = np.linalg.norm((P - (34.5, 0, 4.2)) / (4.5, 6.2, 4.6), axis=1); c = lerp(c, V(240, 168, 98), ss(1.25, 0.95, m)); c = lerp(c, (60, 24, 24), ss(0.62, 0.45, m) * (np.abs(P[:, 2] - 4.2) < 2)); return c * (1 + 0.06 * noise(P * 0.9))[:, None]
# spines: evenly spread over the skin, none on the face, lips or tail stalk
n = 420; k = np.arange(n) + .5; ph = np.arccos(1 - 2 * k / n); th = np.pi * (1 + 5 ** .5) * k; D = np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph)], 1); S = []
for d in D:
	p, nn = hit(f, (-1, 0, 0), d, 70)
	if p[0] > 27.5 or p[0] < -29 or np.linalg.norm(p * (1, 0, 1) - (17.5, 0, 11.5)) < 8.2 and abs(p[1]) > 11 or (np.abs(p * (1, 0, 1) - (3, 0, 0)).max() < 4.6 and abs(p[1]) > 16): continue
	S.append((p, nn))
SP = np.array([s[0] for s in S]); ST = cKDTree(SP)
def disp(P, N): d, _ = ST.query(P); return 0.75 * np.exp(-(d / 1.25) ** 2) - 0.10 * ss(3.2, 4.2, d) + 0.08 * fbm(P * .8, 2)
out = [mesh(f, (-46, -32, -33), (40, 32, 27), 0.55, disp, col)]
for p, nn in S:
	v = nn + A(-0.38, 0, 0.0); v /= np.linalg.norm(v); L = 8.6 * (0.8 + 0.25 * ss(10, -20, p[0])) * (1 - 0.35 * ss(16, 27, p[0])); base = paint(p[None], None)[0]
	out.append(swept([p - nn * .5, p + v * L * .5, p + v * L + A(-0.25, 0, 0)], [0.85, 0.50, 0.05], lambda P, t, b=base: lerp(lerp(b, V(250, 240, 200), ss(0.05, 0.3, t)), (150, 116, 74), ss(0.75, 1.0, t) * 0.5), 8, 9))
fc = lambda P, u, v, r: lerp(V(226, 168, 78), V(246, 200, 104), v) * (0.74 + 0.32 * r)[:, None]
p, nn = hit(f, (3, 0, -0.5), (0, 1, 0)); fin = rayfin([p + A(1, -1, 4.2), p + A(0, -1, 0), p + A(-.6, -1, -4.4)], [p + A(-6, 8.5, 9.5), p + A(-11.5, 10.0, 4), p + A(-12, 9.6, -3), p + A(-6.5, 8.0, -9)], 19, fc, thick=0.8, ray=0.24, notch=0.06, ripple=0.4, close=1); out += [fin, flip(fin)]
out.append(rayfin([(-23, 0, 14.0), (-26, 0, 12.6), (-29.5, 0, 10.6)], [(-27, 0, 25), (-34, 0, 25.5), (-38, 0, 19), (-36, 0, 12.5)], 14, fc, thick=1.0, ray=0.25, notch=0.05, close=1)); out.append(rayfin([(-24, 0, 0), (-27, 0, 1.6), (-30.5, 0, 3.0)], [(-29, 0, -9), (-35, 0, -9.5), (-38, 0, -4), (-36.5, 0, 1.6)], 13, fc, thick=1.0, ray=0.25, notch=0.05, close=1))
out.append(rayfin([(-38.5, 0, 7 + 3.0 * z) for z in np.linspace(-1, 1, 5)], [(-47, 0, -1.5), (-53, 0, 2), (-55, 0, 7), (-53, 0, 12), (-47, 0, 15.5)], 10, fc, thick=1.3, ray=0.3, notch=0.05, close=1))
for s, z in ((1, 5.6), (-1, 2.9)):	# the beak: one hard plate above, one below
	out.append(mesh(lambda P: np.maximum(ball((31.2, 0, z), (3.6, 3.5, 1.9))(P), np.abs(P[:, 2] - z) - 1.15), (26, -5, z - 3), (37, 5, z + 3), 0.2, None, lambda P, N: lerp((246, 240, 220), (206, 186, 146), ss(33.8, 31.5, P[:, 0]))))
p, nn = hit(f, (17.5, 0, 11.3), (0.22, 1, 0.12)); e = eye(p - nn * .6, nn, 6.1, V(236, 160, 66), V(196, 168, 76), pupil=0.55, rim=(66, 54, 26), dome=0.72, streak=0.18, lid=0.17); out += e + [flip(q) for q in e]
p, nn = hit(f, (29.5, 0, 9.5), (0.5, 0.75, 0.6)); t = swept([p - nn * .4, p + nn * 1.3], [0.75, 0.55], (150, 112, 70), 10, 6); out += [t, flip(t)]
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (90, -8), (180, -10), (215, -8))); base = [m for m in atdm.read(ROOT + '/Content/ATDModels/Puffer.atdm') if m.pivot == 0]; save(sys.argv[2] + '/Puffer.atdm', {1: (out, (0, 0, 0))}, base, scale=1.12, shift=(0, 0, 2))
