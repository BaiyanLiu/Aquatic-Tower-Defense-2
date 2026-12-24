from kit import *
# red lionfish: thirteen free venomous back spines each trailing a strip of skin, feathery side fins of separate banded rays, clear spotted rear fins, an upturned mouth, horns over the eyes and frilled lips
F = body([(-36, 4.4, 0, -4.2, 0.9, 2), (-31, 4.9, 0, -4.6, 1.8, 2), (-22, 7.6, 0, -6.8, 3.6, 2), (-10, 12.4, 0, -11.2, 6.2, 2), (4, 15.0, 0, -14.4, 8.2, 2), (14, 13.4, -1, -14.6, 8.8, 2.05), (22, 9.6, -2.4, -13.2, 8.0, 2.1), (29, 5.6, -3.4, -10.6, 6.2, 2.1), (34.5, 1.6, -4.0, -7.6, 3.9, 2.1), (37.4, -2.0, -4.4, -5.6, 0.1, 2.1)])
zm = lambda x: -8.6 + 0.44 * (x - 25)	# the wide mouth slopes up
def f(P):
	x, y, z = P.T; Y = np.column_stack([x, np.abs(y), z]); d = smin(F(P), ball((30.8, 0, -7.0), (6.4, 5.0, 3.6))(P), 2.0); d = smin(d, ball((22.6, 6.2, 5.6), (4.8, 3.6, 4.2))(Y), 3.0); return smax(d, -np.maximum(np.abs(z - zm(x)) - 0.55, 24.5 - x) + np.where(d < -2.2, -9, 0), 0.5)
gill = lambda P: np.hypot(P[:, 0] - 23.0, (P[:, 2] + 2.5) * 0.85) - 11.0
V = paint_of(.74); RB, RR, CRM = V(158, 50, 42), V(208, 108, 62), V(250, 241, 222); GRN = V(120, 238, 84)
def bands(P):	# upright bars, broad and narrow in turn, bending into spokes round the eye on the head
	x, z = P[:, 0], P[:, 2]; w = 1.1 * fbm(P * 0.10 + 6, 2); hd = ss(10, 16, x); a = np.arctan2(z - 5, x - 24); s = (x + 0.10 * z + w) / 7.4; b = np.cos(2 * np.pi * s) * .8 + .1; t = np.cos(4 * np.pi * s + 0.3) ; s2 = np.cos(a * 8 + 1.2 + w * .5) * .8 + .15
	return ss(-0.15, 0.15, np.where(True, b * (1 - hd) + s2 * hd, 0)), ss(0.93, 0.99, -b * (1 - hd) - s2 * hd + .22)
def scale(P):
	S = 1.15; v = P[:, 2] / (S * .62); row = np.floor(v); u = P[:, 0] / S + .5 * (row % 2); return 1 - ss(.32, .55, np.hypot(u % 1 - .5, (v % 1 - .5) * .8))
def disp(P, N):
	x, z = P[:, 0], P[:, 2]; s = np.abs(N[:, 1]); g = gill(P); m = ss(22, 18, x) * ss(9, 5, z); return (-0.6 * np.exp(-((g - .3) / .42) ** 2) + .3 * np.exp(-((g + .9) / .8) ** 2)) * m * ss(.3, .7, s) + .10 * scale(P) * ss(1, 3, g) * ss(24, 20, x) * s - 0.25 * np.exp(-((z + 3.2 - 0.12 * (x - 22)) / .5) ** 2) * ss(12, 15, x) * ss(28, 25, x) * s
def col(P, N):
	b, l = bands(P); x, z = P[:, 0], P[:, 2]; c = lerp(CRM, lerp(RB, RR, ss(-.2, .4, fbm(P * .25))), b); c = lerp(c, RR, l * .8); c = lerp(c, CRM, ss(-9, -14, z) * ss(10, 16, x) * .5); g = gill(P); c = c * (1 + .16 * (scale(P) - .6) * ss(1, 3, g) * ss(24, 20, x))[:, None]; c = lerp(c, c * .4, np.exp(-((g - .3) / .45) ** 2) * ss(22, 18, x) * ss(9, 5, z)); c = lerp(c, (60, 20, 20), ss(.75, .45, np.abs(z - zm(x))) * ss(24.5, 25.5, x)); return c * (1 + .05 * noise(P * 1.6))[:, None]
out = [mesh(f, (-38, -12, -17), (40, 12, 18), 0.38, disp, col)]
def banded(k, ph=0.0, tip=None): return lambda P, t: lerp(lerp(CRM, RB, ss(-.1, .25, np.sin(t * 2 * np.pi * k + ph))), RB if tip is None else tip, ss(.86, .90, t) * (tip is not None))
def quill(b, t, n, k, w, bow, r=.55, tip=None):
	"""One free ray: a stiff banded spine with a strip of skin along its back edge"""
	b, t = A(*b), A(*t); m = (b + t) / 2 + A(*bow); C = spline([b, m, t], 40); out.append(swept([b, m, t], [r, r * .7, .10], banded(k, tip=tip), 9, 40)); n = A(*n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; v = np.linspace(0, 1, 40); W = w * (np.clip(1.25 - v, 0, 1) ** .7) * (0.80 + .20 * np.cos(v * 2 * np.pi * k)) * ss(1.0, .93, v) + .05
	E = C + (n - T * (T @ n)[:, None]) * W[:, None]; u = np.linspace(0, 1, 7); M = C[:, None] * (1 - u[None, :, None]) + E[:, None] * u[None, :, None]; nn = np.cross(np.gradient(M, axis=0), np.gradient(M, axis=1)); nn /= np.linalg.norm(nn, axis=2)[..., None] + 1e-9; th = (.16 * (1 - u) + .05)[None, :, None]; I = grid(7, 40); a = np.concatenate([(M + nn * th).reshape(-1, 3), (M - nn * th).reshape(-1, 3)]); ed = np.arange(40) * 7 + 6; k0 = 280
	rim = np.vstack([np.stack([ed[:-1], ed[1:], ed[:-1] + k0], 1), np.stack([ed[1:], ed[1:] + k0, ed[:-1] + k0], 1)]); pc = Piece(a, np.vstack([I, I[:, ::-1] + k0, rim])); V_ = np.tile(np.repeat(v, 7), 2); U = np.tile(np.tile(u, 40), 2); pc.C = lerp(lerp(V(246, 226, 196), RB, ss(-.1, .25, np.sin(V_ * 2 * np.pi * k)) * .85), RR, ss(.75, 1, U) * .35); pc.C = lerp(pc.C, GRN, ss(.86, .90, V_) * (tip is not None)); p = a[I]; s = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); s = np.einsum('ij,ij->i', s, nn.reshape(-1, 3)[I[:, 0]]).sum()
	if s < 0: pc.I = pc.I[:, ::-1].copy()
	out.append(pc)
hs = (11, 18, 24, 27, 28.5, 29, 28.5, 27, 25, 22, 18, 13, 11)
for i, h in enumerate(hs): x = 17.5 - i * 2.15; lean = .10 + .035 * i; quill((x, 0, F.top(x) - 1), (x - h * lean - 1.5, (.5 if i % 2 else -.5), F.top(x) + h), (-1, 0, 0), 5 + h // 7, 2.5, (.4, 0, 0))
low = np.linspace(17.5, -8.5, 9); out.append(rayfin([(x, 0, F.top(x) - 1.2) for x in low], [(x - 1.6, 0, F.top(x) + 5.4) for x in low], 13, lambda P, u, v, r: lerp(RR, CRM, ss(.2, .7, noise(P * .5))), thick=.5, ray=.12, notch=.55, close=1))	# the low skin that ties the spines together
def clear(P, u, v, r): c = lerp(lerp(V(222, 140, 78), V(248, 232, 204), ss(.05, .55, v)), V(252, 244, 228), v); k = ss(-.25, .15, np.sin(v * 21 + 1.5 * np.sin(u * 2.1)) * .7 + .35 * r - .45); return lerp(c, RB, k * ss(.08, .18, v) * .95) * (.86 + .16 * r)[:, None]
xs = np.linspace(-9, -25, 6); out.append(rayfin([(x, 0, F.top(x) - 1) for x in xs], [(x - 5 - i * 1.0, 0, F.top(x) + h) for i, (x, h) in enumerate(zip(xs, (12, 16.5, 17, 15, 11.5, 6)))], 12, clear, thick=.7, ray=.24, notch=.10, ripple=.3, close=1)); xs = np.linspace(-10, -24, 6); out.append(rayfin([(x, 0, F.bot(x) + 1) for x in xs], [(x - 5 - i * .9, 0, F.bot(x) - h) for i, (x, h) in enumerate(zip(xs, (9, 14, 15, 13, 9.5, 5)))], 10, clear, thick=.7, ray=.24, notch=.10, ripple=.3, close=1))
out.append(rayfin([(-34.5, 0, 3.6 * z) for z in np.linspace(-1, 1, 7)], [(-45, 0, -12), (-53, 0, -10.5), (-57, 0, -5.5), (-58.3, 0, 0), (-57, 0, 5.5), (-53, 0, 10.5), (-45, 0, 12)], 15, clear, thick=1.0, ray=.28, notch=.08, ripple=.4, close=1))
nq = 13; a = np.linspace(1.18, -1.05, nq)	# side fins: a joined fan at the root, then free feathers
p0, n0 = hit(f, (11.5, 0, -4), (0, 1, 0)); k = len(out)
bs = [p0 + A(.9 * np.cos(q) - .5, -1.0, 5.6 * np.sin(q)) for q in a]; tp = [p0 + A(-24 - 6 * np.cos(q * 1.2), 23 - 3.5 * abs(np.sin(q)), 33 * np.sin(q) + 1) for q in a]
sp = [b + (t - b) * .52 + A(3.0, 3.6, 0) for b, t in zip(bs, tp)]; out.append(rayfin(bs, sp, nq, lambda P, u, v, r: lerp(lerp(V(226, 146, 82), CRM, ss(.1, .7, v)), RB, ss(-.15, .2, np.sin(v * 15.5) + .1 * r)) * (.84 + .18 * r)[:, None], sub=10, thick=.7, ray=.10, notch=.12, close=.5))
for b, t, q in zip(bs, tp, a): quill(b, t, (.25, 0, -np.cos(q) + .15), 6, 2.2, A(3.4, 4.0, 0), .5, GRN)
fan = out[k:]; out += [flip(q) for q in fan]; k = len(out)
xs = np.linspace(0, 1, 5); out.append(rayfin([(9 - 3 * u, 2.6, F.bot(9 - 3 * u) + 1.4) for u in xs], [(4 - 12 * u, 5.5 + 2 * np.sin(u * 3), F.bot(5) - 14.5 + 6.5 * u ** 1.5) for u in xs], 7, lambda P, u, v, r: lerp(lerp(RR, RB, v), (244, 232, 220), ss(.65, .8, noise(P * .55 + 3)) * ss(.2, .4, v)) * (.8 + .3 * r)[:, None], thick=.8, ray=.26, notch=.14, close=1)); out.append(flip(out[-1]))
def flap(b, t, w, c=RB): s = swept([b, (A(*b) + A(*t)) / 2 + A(-.6, 0, .3), t], [w * .55, w, .10], lambda P, q: lerp(c, CRM, (np.sin(q * 16) > .35) * .85), 9, 16, squash=.35, chord=(1, 0, .2)); out.extend([s, flip(s)])
e0, en = hit(f, (23.6, 0, 6.2), (.12, 1, .18)); e = eye(e0 - en * .3, en, 2.9, V(214, 200, 74), RB, pupil=.52, rim=(50, 16, 14), dome=.72, lid=.2, streak=.3); out += e + [flip(q) for q in e]
flap(e0 + A(-.6, -1.4, 2.3), e0 + A(-3.2, 1.2, 12.0), .95, V(206, 122, 56))	# the horns over the eyes
flap((35.6, 2.0, -1.4), (39.2, 3.6, 1.6), .55); 
for x, y, z, l in ((33, 3.6, -8.6, 4.0), (29, 4.6, -10.4, 5.0), (24.5, 5.4, -11.6, 4.6), (19.5, 6.0, -12.6, 4.0)): flap((x, y, z), (x + 1.0, y + 1.8, z - l), .7)
if __name__ == '__main__':
	look(out, sys.argv[1], views=((200, -35), (90, -8), (180, -10), (215, -8))); base = [m for m in atdm.read(ROOT + '/Content/ATDModels/Lionfish.atdm') if m.pivot == 0]; save(sys.argv[2] + '/Lionfish.atdm', {1: (out, (0, 0, 0))}, base, scale=1.18, shift=(0, 0, 1))
