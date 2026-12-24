"""The game's logo: a thresher shark swimming out of a porthole. logo(False) is the menu's and the large program icon, logo(True) the small program icon's.
python -B logo.py <out folder>  renders both, and the large one again at 512 px for the splash screen"""
from iconkit import *


TAIL = A(-3, 0, 0)
lerp1 = lambda a, b, t: a + (b - a) * t
_coral, _star = coral, pinkstar


def coral(*a, **k):	# under water, without the wet gloss it has in the other icons
	return mat(_coral(*a, **k), 'matte')


def pinkstar(**k): return mat(_star(**k), 'matte')


def swim(size, at, turn, sweep, tilt, rx, light=1.0):
	"""The thresher bent into a swimming curve: turn is how far its head comes towards the viewer, sweep how far the tail swings back the other way (degrees)"""
	L = animal('Thresher', -90, 0, 100, (0, 0, 0), lod=0); x = np.linspace(-52, 52, 400); a = np.radians(np.where(x > 0, .25 * sweep * (x / 52) ** 2, -sweep * np.abs(x / 52) ** 1.5)); C = np.stack([np.cos(a), np.sin(a)], 1) * (x[1] - x[0]); C = np.cumsum(C, 0)
	for q in L:	# a slimmer, shorter tail than the tower's, so that its curve shows inside the glass
		k = lerp1(1, .74, ss(-1, -11, q.P[:, 0])); q.P = TAIL + (q.P - TAIL) * k[:, None]
		b = np.interp(q.P[:, 0], x, a); c, s = np.cos(b), np.sin(b); X, Y = (np.interp(q.P[:, 0], x, C[:, i]) for i in (0, 1)); y = q.P[:, 1].copy(); q.P = np.stack([X - s * y, Y + c * y, q.P[:, 2]], 1); n = q.Nn; q.Nn = np.stack([c * n[:, 0] - s * n[:, 1], s * n[:, 0] + c * n[:, 1], n[:, 2]], 1)
	L = fit(tr(L, rx=rx, tilt=tilt, rz=turn), size, at)
	for q in L:	# sunlight on its back, and a deeper blue towards the shade
		up = q.Nn[:, 2]; hi = ss(.25, .95, up)[:, None] * (q.C[:, 2:] > q.C[:, :1] + 40) * light; q.C = np.clip(q.C * (1.02 + .22 * hi) + hi * A(26, 44, 14), 0, 255)
	return L


def within(L, R):
	"""Leaves out what would stick out past the rim"""
	for q in L: q.I = q.I[(np.hypot(q.P[q.I][:, :, 0], q.P[q.I][:, :, 2]) < R + 1).all(1)]; q.P[:, 1] = np.minimum(q.P[:, 1], 1.5)
	return L


def behind(L, R):
	"""The tail runs on behind the rim of the porthole"""
	for q in L: h = np.hypot(q.P[:, 0], q.P[:, 2]); q.P[:, 1] -= (q.P[:, 1] + 9) * ss(R - 8, R - 2, h) * (q.P[:, 0] < 0); q.I = q.I[(h[q.I] < R + 1.5).all(1) | (q.P[q.I][:, :, 0] > 0).all(1)]; q.P = np.where(np.isin(np.arange(len(q.P)), q.I)[:, None], q.P, q.P[q.I[0, 0]] if len(q.I) else 0.)
	return L


def water(R, small):
	"""Even teal water, a little lighter towards the surface and with no bright spot, greener than the shark's back so that the two stay apart, light falling in from above, and a far reef in the haze"""
	r, a = np.meshgrid(np.linspace(.001, R, 260), np.linspace(0, 2 * np.pi, 1100), indexing='ij'); q = loft(np.stack([r * np.cos(a), 0 * r - 28, r * np.sin(a)], -1), lambda P, u, v: np.zeros((len(P), 3)), False); x, z = q.P[:, 0], q.P[:, 2]
	c = lerp(lerp((22, 122, 142), (62, 166, 176), ss(-34, 50, z)), (0, 80, 106), ss(38, 62, np.hypot(x, z)) * .6)
	if small: c = lerp(c, (110, 200, 204), .25)
	if not small:
		t = np.arctan2(x - 8, 78 - z); ray = ss(.1, .9, np.sin(t * 34 + 1.2 * np.sin(t * 13 + 1))) * ss(-22, 34, z); c = lerp(c, (200, 244, 236), .20 * ray)
		for k, (h, w, col) in enumerate((((-15), 6, (30, 126, 142)), (-21, 5, (10, 94, 116)))): top = h + w * fbm(np.stack([x * .07 + 9 * k, 0 * x, 0 * x + 4], 1), 3) * 1.6 + 7 * ss(18, 46, np.abs(x)); c = lerp(c, col, ss(.8, -.8, z - top) * .8)
	q.C = c; q.mat = 'glow'; q.Nn = np.tile((0., 0., 1.), (len(q.P), 1)); q.I = q.I if np.cross(q.P[q.I[500, 1]] - q.P[q.I[500, 0]], q.P[q.I[500, 2]] - q.P[q.I[500, 0]])[1] > 0 else q.I[:, ::-1].copy(); q.keep = True; return q


def seabed(R, top, s=0):
	inside = lambda P: np.hypot(P[:, 0], P[:, 2]) - R; f = lambda P: np.maximum(np.maximum(inside(P), P[:, 2] - top - 2.4 * np.sin(P[:, 0] * .075 + 1.2) + .10 * (P[:, 1] + 10)), np.maximum(P[:, 1] - 1, -27 - P[:, 1]))
	return mat(solid(f, (-R, -28, -R), (R, 3, top + 6), lambda P, N: lerp((222, 178, 112), (255, 232, 178), ss(-.5, .5, fbm(P * .1, 3) + .4 * N[:, 2])) * (1 + .07 * np.sin(P[:, 2] * 1.9 + .5 * np.sin(P[:, 0] * .16) + 4 * noise(P * (.045, 0, .06) + 3)) + .06 * noise(P * 2.6))[:, None] * (1 - .2 * ss(top - 4, -R, P[:, 2]))[:, None], .9, lambda P, N: .30 * np.sin(P[:, 2] * 1.0 + 5 * noise(P * (.05, 0, .05) + 3)) + .5 * fbm(P * (.22, .22, .3), 3)), 'dull')


def sponge(at, tubes, col, tip):
	"""A cluster of tube sponges: (x offset, height, radius, lean) each, open at the top"""
	L = []
	for i, (dx, h, r, lean) in enumerate(tubes):
		pr = [(r * .70, 0), (r * .86, h * .25), (r * .92, h * .6), (r * 1.06, h * .92), (r * .98, h), (r * .70, h * .985), (r * .55, h * .86), (0, h * .80)]
		L += tr([lathe(pr, lambda P, u, v, h=h, r=r: lerp(lerp(np.asarray(col) * .8, tip, ss(h * .3, h, P[:, 2])), np.asarray(col) * .35, ss(r * .86, r * .5, np.hypot(P[:, 0], P[:, 1])) * ss(h * .8, h * .97, P[:, 2])), 40, True)], rx=22, tilt=lean, at=(at[0] + dx, at[1] - i * .8, at[2]))
	return mat(L, 'matte')


def scenery(R):
	"""What lives round the shark, from the far haze to the sand at the front. It stays low or pale, so that the shark keeps the eye"""
	far = lambda c, k: mat(c, 'dull') if k else c
	L = far(_coral((-13, -24, -29), 21, 15, (26, 122, 138), (44, 146, 158), 1.2, 3, 2) + _coral((3, -24, -28), 8, 12, (24, 118, 134), (42, 142, 154), 1.1, 3, 2) + _coral((25, -24, -29), 17, 19, (26, 122, 138), (44, 146, 158), 1.3, 3, 2), 1)
	for x, d, h, w in ((-44, 3, 34, 2.3), (-39.5, -3, 44, 2.4), (-35, 2, 27, 1.9), (45, -3, 38, 2.3), (40.5, 3, 47, 2.4), (36, -2, 26, 1.9)):
		L += mat(flat([kelp([(x, -17, -36), (x + d, -17, -36 + h * .36), (x - d * .8, -17, -36 + h * .7), (x + d * .9, -17, -36 + h)], w, (28, 118, 82), (92, 178, 108))]), 'matte')
	L += sponge((-6.5, -11, -31), ((0, 16, 1.9, -3), (3.9, 11.5, 1.6, 8), (-3.7, 12.5, 1.6, -11), (7.2, 7.5, 1.3, 16)), (120, 74, 190), (206, 160, 240))
	L += _dull(coral((9, -12, -31), 4, 11, (238, 96, 150), (255, 206, 224), 1.2, 4, 2))
	for x, y, z, q, k in ((-24, 3, -39, 2.6, 4), (-19.5, 4, -40.5, 1.5, 9), (12, 4, -41, 1.7, 5), (15.2, 3, -39.4, 2.4, 7), (27, 2, -36, 2.0, 2), (1, 4, -44, 1.3, 8), (-10, 4, -43, 1.0, 6)): L.append(rock((x, y, z), (q * 1.25, q, q * .8), k, (168, 160, 158), (112, 106, 116), .35))
	L += mat(tr(scallop((236, 132, 130), (255, 224, 212)), .115, rx=-24, tilt=16, at=(23.5, 5, -41)), 'matte') + mat(tr(scallop((186, 150, 214), (240, 226, 250)), .08, rx=-30, tilt=-28, at=(-15.5, 5, -43.2)), 'matte')
	for x, z, q, t, c in ((-31, 27, 6.4, -6, 0), (-25.5, 31.5, 5.6, -4, 1), (-35, 21.8, 5.2, -8, 1), (-22, 25.8, 5.2, -5, 0), (-15.5, 31, 4.8, -3, 1), (13, -14.5, 6.0, 5, 0), (19.5, -18, 5.0, 4, 1)):
		L += mat(fish((x, -21, z), q, t, ((246, 142, 84), (250, 170, 110))[c], stripe=(255, 238, 222), belly=(255, 226, 206)), 'matte')
	return within(L, R)


def _dull(L): return mat(L, 'matte')


def porthole(R, w, pearls):
	"""A deep teal rim between two pale lips, the colours of the game's panels, set with pearls on the large one"""
	c = (200, 244, 250); L = [mat(ring(R + w * .55, w, (22, 118, 158) if pearls else (40, 150, 186), (0, 0, 0), n=300, na=40), 'metal'), mat(ring(R + w * 1.42, w * (.24 if pearls else .4), c, (0, .5, 0), n=300, na=20), 'wet')]
	if pearls:
		L.append(mat(ring(R - w * .5, w * .22, (150, 232, 240), (0, -.5, 0), n=300, na=20), 'wet'))
		L += [mat(ballp(((R + w * .5) * np.cos(t), w * .8, (R + w * .5) * np.sin(t)), (w * .75,) * 3, (250, 244, 246), 48), 'pearl') for t in np.arange(pearls) * 2 * np.pi / pearls + np.pi / pearls]
	return L


def logo(small):
	if small: R, w = 49.4, 2.1; L = [water(R, True), seabed(R, -33)] + behind(swim(131, (-12.5, 14, 5), 38, 34, 6, 20), R)
	else:
		R, w = 49.6, 1.55
		L = [water(R, False), seabed(R, -28)] + scenery(R) + within(coral((-29, -8, -32), 3, 33, (250, 70, 116), (255, 206, 214), 2.3, 3, 2) + coral((31, -8, -32), 5, 32, (255, 128, 44), (255, 226, 170), 2.3, 3, 2) + coral((18, -9, -30), 9, 14, (170, 90, 232), (236, 206, 255), 1.7, 3, 1), R)
		L += [rock((-15, -10, -28), (7, 5, 5), 3)] + pinkstar(turn=20, s=.13, at=(-4, 3, -36)) + behind(swim(126, (-10.5, 14, 7), 38, 34, 6, 20), R) + bubbles([(-26, 4, 27, 3.4), (-19, 4, 34, 2.1), (27, 4, 27, 2.6), (22, 4, 34, 1.6), (33, 4, 20, 1.5), (-29, 4, 5, 1.0), (-27.6, 4, 9, .7), (30, 4, -4, 1.1), (31.4, 4, .5, .8), (30.4, 4, 4.4, .6)])
	P = porthole(R, w, 0 if small else 12); return Icon(L + P, pitch=0, margin=.482, ink=1.4, shadow=0, frame=P)


def big():
	"""The large logo at twice the size"""
	import iconkit; g = iconkit.G; iconkit.G = 2 * g
	try: i = logo(False); i.ink *= 2; return vivid(render(i), .8, .78)
	finally: iconkit.G = g


S = {'m4': lambda: logo(False), 'logo_small': lambda: logo(True)}


def _big(p): Image.fromarray(big(), 'RGBA').save(p)


if __name__ == '__main__':
	from multiprocessing import Process
	od = sys.argv[1]; os.makedirs(od, exist_ok=True); p = Process(target=_big, args=(f'{od}/logo_big.png',)); p.start(); print('trouble:', run('logo', od)); p.join()
