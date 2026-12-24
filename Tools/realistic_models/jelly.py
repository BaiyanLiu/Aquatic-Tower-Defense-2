from kit import *
# true jellyfish: a clear bell with radial canals and a scalloped edge, horseshoe-shaped organs, ruffled mouth-arms and fine stinging tentacles. Box jellies get a squared bell, corner pads and eye spots
K = opt('kind', 'striped'); BELL, INNER, LINE, ARM, TEN, ORG = opt('pal', ((1.0, .30, .66), (1.0, .46, .80), (240, 30, 140), (255, 150, 220), (255, 110, 200), (255, 226, 110))); BOX = K in ('box', 'wasp', 'nail'); rs = np.random.RandomState(7); out = []
AL = opt('alpha', .46)
R, H, Z = dict(striped=(43, 38, -13), box=(27, 54, -24), wasp=(29, 56, -25), nail=(18, 34, -6), moon=(47, 20, -6), crystal=(46, 25, -8), mane=(47, 24, -8))[K]
LOB = dict(striped=32, moon=16, crystal=0, mane=8, box=0, wasp=0, nail=0)[K]; DEP = dict(striped=2.2, moon=1.2, mane=6.5).get(K, 0)
def pr(s):	# bell profile: 0 top, 1 rim
	s = np.asarray(s, float)
	if BOX: a = s * np.pi / 2; return R * np.sin(np.minimum(a * 1.45, np.pi / 2)) ** .72 * (1 - .10 * ss(.75, 1, s)), Z + H * (np.cos(a) ** .8)
	a = s * (1.62 if K == 'striped' else 1.52); return R * np.sin(a) ** (.92), Z + H * (np.cos(a) - np.cos(1.62 if K == 'striped' else 1.52)) / (1 - np.cos(1.62 if K == 'striped' else 1.52))
def sq(t): return (np.abs(np.cos(t - np.pi / 4 * 0)) ** 3.4 + np.abs(np.sin(t)) ** 3.4) ** (-1 / 3.4) if BOX else 1 + 0 * t
def bell(s, t, k=1.0):
	r, z = pr(s); c = ss(.72, 1, s) * (np.abs(np.cos(t * LOB / 2)) ** .7 if LOB else 0); r = r * sq(t) * k * (1 - (.10 * c if K == 'mane' else 0) * 0 - (.16 * ss(.7, 1, s) * (1 - np.abs(np.cos(t * 4))) if K == 'mane' else 0)); return np.stack([r * np.cos(t), r * np.sin(t), Z + (z - Z) * k - DEP * c * k], -1)
def cap(k, n=192, m=48, s1=1.0):
	s, t = np.meshgrid(np.linspace(.002, s1, m), np.linspace(0, 2 * np.pi, n, endpoint=False), indexing='ij'); O = bell(s, t, k); I = bell(s, t, k * .965); P = np.vstack([O.reshape(-1, 3), I.reshape(-1, 3)]); g = grid(n, m, True); q = n * m; e = (m - 1) * n + np.arange(n); f = (m - 1) * n + (np.arange(n) + 1) % n
	pc = Piece(P, np.vstack([g, g[:, ::-1] + q, np.stack([e, f, e + q], 1), np.stack([f, f + q, e + q], 1)])); pc.C = np.full((len(P), 3), 200.0); a = P[pc.I[0]]; 
	if np.cross(a[1] - a[0], a[2] - a[0]) @ (a.mean(0) - A(0, 0, Z)) < 0: pc.I = pc.I[:, ::-1].copy()
	return pc
out += [glass(cap(1.0), (*BELL, AL)), glass(cap(.84, 128, 40, .95), (*INNER, AL * .8))]
def meridian(t, s0, s1, r, c, k=1.004, wide=1.0, n=24): s = np.linspace(s0, s1, 12); out.append(swept(bell(s, np.full(12, t), k), r, c, 8, n, squash=wide, chord=(-np.sin(t), np.cos(t), 0)))
rim = lambda k=1.0, n=384: bell(np.ones(n), np.linspace(0, 2 * np.pi, n), k)
def ring(r, c, k=1.0):
	P = rim(k, 385)[:-1]; T = np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; b = np.cross(T, (0, 0, 1)); b /= np.linalg.norm(b, axis=1)[:, None]; u = np.cross(b, T); th = np.linspace(0, 2 * np.pi, 10, endpoint=False); X = (P[:, None] + r * (np.cos(th)[None, :, None] * b[:, None] + 1.2 * np.sin(th)[None, :, None] * u[:, None])).reshape(-1, 3); n = 384; i, j = np.meshgrid(np.arange(n), np.arange(10), indexing='ij'); a = (i * 10 + j).ravel(); b_ = (i * 10 + (j + 1) % 10).ravel(); c_ = ((i + 1) % n * 10 + j).ravel(); d = ((i + 1) % n * 10 + (j + 1) % 10).ravel(); pc = Piece(X, np.vstack([np.stack([a, c_, b_], 1), np.stack([b_, c_, d], 1)]), np.tile(A(*c), (len(X), 1))); N = pc.normals()
	if np.einsum('ij,ij->i', N, X - np.repeat(P, 10, 0)).sum() < 0: pc.I = pc.I[:, ::-1].copy()
	out.append(pc)
def tent(p, L, r, sway=5, c=TEN, wig=1.0):
	p = A(*p); d = p * (1, 1, 0); d /= np.linalg.norm(d) + 1e-9; q = A(-d[1], d[0], 0); u = np.linspace(0, 1, 9); a, b = rs.uniform(0, 6.3, 2); X = np.array([p + d * (sway * v * .8 + wig * 2.2 * np.sin(5 * v + a) * v) + q * wig * 3.0 * np.sin(4.4 * v + b) * v - A(0, 0, L * v) for v in u]); X[:, 2] = np.maximum(X[:, 2], -88); out.append(swept(X, [r, r * .8, r * .55, r * .2], lambda P, t: lerp(c, lerp(c, (255, 255, 255), .45), .5 + .5 * np.sin(t * L * 1.1)), 7, 44))
def frill(a, L, w, c=ARM, r0=5.0, z0=None, amp=2.6, lean=4):	# a mouth-arm: a thick midrib with two heavily ruffled edges
	n, m = 220, 13; u = np.linspace(0, 1, n); v = np.linspace(-1, 1, m); d = A(np.cos(a), np.sin(a), 0); q = A(-d[1], d[0], 0); z0 = Z + H * .30 if z0 is None else z0; ph = rs.uniform(0, 6.3, 3); C = np.array([d * (r0 + lean * np.sin(2.6 * x + ph[0] * .2) * x + 3 * x) + q * 3.0 * np.sin(3.6 * x + ph[1]) * x + A(0, 0, z0 - L * x) for x in u]); C[:, 2] = np.maximum(C[:, 2], -80); W = w * np.sin(np.pi * np.clip(u * .86 + .14, 0, 1)) ** .6 + .15; tw = 1.1 * u + ph[2]
	S = np.cos(tw)[:, None] * q + np.sin(tw)[:, None] * d; N = -np.sin(tw)[:, None] * q + np.cos(tw)[:, None] * d; rf = np.abs(v)[None] ** 1.6 * amp * (np.sin(u[:, None] * L * .62 + np.sign(v)[None] * 1.3 + ph[0]) + .45 * np.sin(u[:, None] * L * 1.37 + ph[1])) * (W / w)[:, None]
	M = C[:, None] + S[:, None] * (v[None] * W[:, None])[..., None] + N[:, None] * rf[..., None] + A(0, 0, 1) * (np.abs(v)[None] ** 2 * .8 * np.sin(u[:, None] * L * .9))[..., None]; nn = np.cross(np.gradient(M, axis=0), np.gradient(M, axis=1)); nn /= np.linalg.norm(nn, axis=2)[..., None] + 1e-9; th = (.35 + 1.1 * np.exp(-(v / .25) ** 2))[None, :, None] * np.minimum(1, W / w + .1)[:, None, None]
	P = np.concatenate([(M + nn * th).reshape(-1, 3), (M - nn * th).reshape(-1, 3)]); I = grid(m, n); k = n * m; e = np.arange(n) * m; E = []
	for x, s in ((e, 1), (e + m - 1, -1)): a1, a2 = x[:-1], x[1:]; t = np.vstack([np.stack([a1, a2, a1 + k], 1), np.stack([a2, a2 + k, a1 + k], 1)]); E.append(t if s < 0 else t[:, ::-1])
	pc = Piece(P, np.vstack([I, I[:, ::-1] + k] + E)); g = P[I]; f = np.cross(g[:, 1] - g[:, 0], g[:, 2] - g[:, 0])
	if np.einsum('ij,ij->i', f, nn.reshape(-1, 3)[I[:, 0]]).sum() < 0: pc.I = pc.I[:, ::-1].copy()
	pc.C = lerp(A(*c) * .86, lerp(c, (255, 255, 255), .5), np.tile(np.tile(np.abs(v) ** 1.5, n), 2)); out.append(pc)
def horseshoe(a, r, s, th, c, z):	# the four horseshoe organs seen through the top of the bell
	d = A(np.cos(a), np.sin(a), 0); q = A(-d[1], d[0], 0); t = np.linspace(-2.35, 2.35, 13); out.append(swept([d * (r - s * np.cos(x) * -1) + q * s * np.sin(x) + A(0, 0, z) for x in t], [th * .7, th, th, th, th * .7], c, 10, 60, squash=.7))
dome = lambda r: float(np.interp(r, *(lambda s: (pr(s)[0], pr(s)[1]))(np.linspace(0, 1, 100))))
if K == 'striped':
	for i in range(16): t = np.pi / 8 * i + .1; meridian(t, .22, .97, [.25, 1.5, 1.1, .5], LINE, 1.0, .35)
	for i in range(LOB): meridian(np.pi * 2 * i / LOB, .84, 1.0, [.2, .45, .5], LINE, 1.0, .5, 10)
	ring(1.0, lerp(ARM, (255, 255, 255), .2))
	for i in range(4): horseshoe(np.pi / 2 * i + .78, 12, 6.0, 1.5, ORG, dome(18) - 8)
	for i in range(24): t = 2 * np.pi * (i + .5) / 24; tent(bell(1.0, np.array(t)), rs.uniform(52, 72), .85)
	for i in range(4): frill(np.pi / 2 * i + .2, 62, 7.5)
elif BOX:
	cs = [np.pi / 4 + np.pi / 2 * i for i in range(4)]; per, Lp = {'box': (4, 58), 'wasp': (9, 62), 'nail': (1, 74)}[K]; k = R / 27; PC = lerp(TEN, (255, 255, 255), .35); rc = rim(.985, 361)[:-1]; RT = cKDTree(rc); pads = []; roots = []
	for t in cs:	# a fleshy pad flows out of each corner of the rim and ends in a rounded foot that holds the roots of its tentacles
		p = bell(1.0, np.array(t), .97); d = A(np.cos(t), np.sin(t), 0); e = p + d * 5.5 * k - A(0, 0, 11 * k); pads.append(tube([p + A(0, 0, 2.5 * k) - d * .6 * k, p + d * 3.0 * k - A(0, 0, 3 * k), e, e - A(0, 0, 11 * k)], [2.6 * k, 3.0 * k, 2.3 * k, .5 * k], A(-d[1], d[0], 0), [.7, .7, .85, .9], 80)); roots.append(e)
	stems = []; X0 = float(roots[0][2])
	for t, e in zip(cs, roots):
		meridian(t, .3, .98, [.3, .8, .9], LINE, .985, .6); d = A(np.cos(t), np.sin(t), 0)
		for j in range(per):	# the roots start deep inside the pad's foot
			a = 2.4 * j; o = 0 if per == 1 else np.sqrt((j + .5) / per); r0 = 1.15 if per < 6 else .85; b = e + (A(-d[1], d[0], 0) * np.cos(a) * 1.9 + d * np.sin(a) * 1.4) * k * o + A(0, 0, 1.2 * k); tent(b, Lp * rs.uniform(.85, 1.05), r0, 6, TEN, .9)
			q = out[-1]; m = len(q.P) // 7 * 7; h = ss(-9 * k, -20 * k, q.P[:, 2] - e[2]); q.C = lerp(PC, q.C, h); cn = q.P[:44 * 7].reshape(44, 7, 3).mean(1); n_ = max(6, int(np.searchsorted(-(cn[:, 2] - e[2]), 15 * k))); fr = r0 * (1 - .2 * 3 * n_ / 43)
			stems.append(tube(np.vstack([e + A(0, 0, 3 * k) + (cn[0] - e) * (.3, .3, 0), cn[[n_ // 3, 2 * n_ // 3, n_]]]), [2.0 * k * (1.0 if per == 1 else .5), 1.5 * k * (1.1 if per == 1 else .62), fr * 1.4, fr * .6], n=60)); n3 = n_ // 3; q.P[:n3 * 7] = np.tile(q.P[n3 * 7:n3 * 7 + 7], (n3, 1)); q.P[44 * 7] = cn[n3]	# the tentacle itself starts inside its stem
	pf = lambda P: smin(smin(RT.query(P)[0] - 1.0, np.minimum.reduce([q(P) for q in pads]), 2.4 * k), np.minimum.reduce([q(P) for q in stems]), 2.2 * k)
	X_ = float(np.abs(np.vstack([rc] + [q.C for q in pads + stems])[:, :2]).max()) + 5; pc_ = lambda P, N: lerp(PC, PC * .86, ss(-.2, .4, fbm(P * .3, 2)) * ss(-9 * k, -2 * k, P[:, 2] - X0))
	out.append(mesh(pf, (-X_, -X_, min(q.C[:, 2].min() for q in stems) - 3), (X_, X_, rc[:, 2].max() + 8), .36, None, pc_))
	for t in cs:
		u = t + np.pi / 4; q = bell(.80, np.array(u), 1.0); m = A(np.cos(u), np.sin(u), 0); out.append(sphere(q, 1.5 * k, lerp(TEN, (255, 255, 255), .6))); out.append(sphere(q + m * 1.0 * k, 1.05 * k, (20, 16, 24)))	# an eye cluster on each side
		for s in (-1, 1): out.append(swept([bell(x, np.array(t), .86) + A(-d[1], d[0], 0) * s * (1.5 + 3 * np.sin((x - .3) * 4)) * k for x in np.linspace(.35, .9, 6)], [.5 * k, 1.5 * k, 1.7 * k, .4 * k], ORG, 9, 26, squash=.5, chord=(d[1], -d[0], 0)))	# leaf-shaped organs along each corner
	out.append(swept([(0, 0, Z + H * .80), (0, 0, Z + H * .6), (0, 0, Z + H * .38), (0, 0, Z + H * .24)], [R * .34, R * .30, R * .15, R * .20], lerp(ARM, (255, 255, 255), .2), 16, 30))
	if K == 'nail':
		for i in range(90): q = bell(np.array(rs.uniform(.15, .95)), np.array(rs.uniform(0, 6.283))); out.append(sphere(q, rs.uniform(.35, .65), LINE, 8))
elif K == 'moon':
	for i in range(64): meridian(2 * np.pi * i / 64, .50, .98, [.12, .30, .22], LINE, .985, .6, 12)
	for i in range(4): horseshoe(np.pi / 2 * i + .78, 11.5, 7.0, 2.0, ORG, dome(18) - 3.0)
	ring(.8, lerp(ARM, (255, 255, 255), .4)); 
	for i in range(120): tent(bell(1.0, np.array(2 * np.pi * i / 120)), rs.uniform(14, 22), .42, 1.5, TEN, .35)
	for i in range(4): frill(np.pi / 2 * i, 58, 6.0, amp=2.0)
elif K == 'crystal':
	for i in range(56): meridian(2 * np.pi * i / 56, .28, .98, [.15, .55, .35], LINE, .97, .6, 14)
	ring(.8, lerp(ARM, (255, 255, 255), .4))
	for i in range(56): out.append(glow(sphere(bell(1.0, np.array(2 * np.pi * i / 56)), 1.1, n=10), (.5, 1.25, 1.35)))	# the glowing dots round the rim
	for i in range(40): tent(bell(1.0, np.array(2 * np.pi * (i + .5) / 40)), rs.uniform(30, 60), .5, 4, TEN, .7)
	out.append(swept([(0, 0, dome(4) - 4), (0, 0, dome(4) - 9), (0, 0, Z - 6), (0, 0, Z - 13)], [13, 9, 5.5, 7], lerp(ARM, (255, 255, 255), .15), 24, 30))
	for i in range(4): frill(np.pi / 2 * i, 26, 4.0, r0=4, z0=Z - 8, amp=1.6)
else:	# lion's mane: eight big lobes, each with a thick curtain of hair-fine tentacles, and heavy curtains of mouth-arms
	for i in range(16): meridian(np.pi / 8 * i, .35, .97, [.3, 1.6, 1.0], LINE, .985, .4)
	for i in range(8):
		t = np.pi / 4 * i + np.pi / 8 * 0 
		for j in range(30): q = bell(np.array(rs.uniform(.70, .92)), np.array(t + rs.normal(0, .13)), .93); tent(q, rs.uniform(55, 84), rs.uniform(.42, .62), rs.uniform(-1, 6), lerp(TEN, LINE, rs.rand() * .6), 1.0)
	for i in range(10): frill(2 * np.pi * i / 10, rs.uniform(38, 56), 7.5, lerp(ARM, LINE, rs.rand() * .25), r0=rs.uniform(5, 13), amp=3.0)
