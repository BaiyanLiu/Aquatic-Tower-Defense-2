"""python Tools/monsters/build.py <outDir> [name ...]
Builds the sculpted models of the later creatures: Horseshoe Crab, Cleaner Shrimp, Parrotfish and the three milestone bosses
(Elder Nautilus, Gloom Angler, Megalodon). Writes <outDir>/<Name>.atdm (copy into Content/ATDModels) and <outDir>/tables.inl, the
pivot tables and stand-in shapes for TDModelDataMonsters.cpp. Parts are modelled in the Body pivot's space and stored relative to
their own pivot; ATDEnemy::Tick poses the Limb pivots in the order of PIVOTS below."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ('../thresher', '../atdm_tweaks', '../atdm_tweaks/eyes_detail'):
	sys.path.insert(0, os.path.join(HERE, d))
from geom import *
import atdm
from eyes import build_eye, eye_mesh, surface

# Body height above the ground, then the limbs (Body space)
PIVOTS = {
	'HorseshoeCrab': (9, [(-31, 0, 5)] + [(x, s * y, -1) for s in (-1, 1) for x, y in ((15, 19), (3, 22), (-9, 20))]),
	'CleanerShrimp': (17, [(-27, 0, -1), (25, -3, 7), (25, 3, 7)] + [(x, s * 3, 1) for s in (-1, 1) for x in (13, 5, -3)]),
	'Parrotfish': (34, [(-31, 0, 0), (9, -9, -3), (9, 9, -3)]),
	'Nautilus': (72, [(35, 12 * np.cos(a), -33 + 11 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 10, endpoint=False) + 0.3] + [(17, 0, -32), (17, 0, -19)]),	# ten arms, the head, the hood
	'Anglerfish': (56, [(-50, 0, 3), (-8, -29, -10), (-8, 29, -10), (26, 0, 33), (4, 0, -14)]),
	'Megalodon': (52, [(-90.42, 0, 5), (22, -23, -11), (22, 23, -11), (44, 0, -13), (-44.74, 0, 1.5), (-55.65, 0, 2.2), (-75.29, 0, 3.5)]),	# tail fin, side fins, jaw, then the three sections of the rear body from front to back
}


SMOOTH = 8	# TDPartFlag::Smooth: a vertex-coloured look without the model's surface pattern


def lerpc(a, b, t):
	t = np.clip(np.asarray(t, float), 0, 1)[..., None]
	return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def sstep(e0, e1, x):
	t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def grain(P, amt=0.08, f=0.9, seed=0.0):
	return (1.0 + amt * fbm(P * f + seed, 2))[:, None]


def flat(c):
	return lambda P, *a: np.zeros((len(P), 3)) + np.asarray(c, float)


def outward(pc):
	"""Turns a closed piece's triangles to face out"""
	p = pc.P[pc.I]; v = np.einsum('ij,ij->i', p[:, 0], np.cross(p[:, 1], p[:, 2])).sum()
	if v < 0: pc.I = pc.I[:, ::-1].copy()
	return pc


def mirror(pc):
	q = pc.moved(np.diag([1, -1, 1])); q.I = q.I[:, ::-1].copy(); return q


def both(pc):
	return [pc, mirror(pc)]


def n(x, q, lo=4):
	return max(lo, int(round(x * q)))


def blob(c, r, q, color, relief=0.0, seed=0.0, k=22):
	xs = np.cos(np.linspace(np.pi, 0, n(k, q, 6)))
	pc = loft(xs, lambda x: (0, 0, max(0.0, 1 - x * x) ** 0.5 + 0.001, max(0.0, 1 - x * x) ** 0.5 + 0.001, 2.0), n(k * 1.2, q, 7), flat((0, 0, 0)))
	pc = pc.moved(np.diag(r), c)
	if relief: pc.relief(relief, 0.4, seed)
	pc.C = color(pc.P); return pc


def fin_col(a, b, rays=12, tip=0.55):
	return lambda P, uv: lerpc(a, b, sstep(tip, 1.0, uv[:, 1])) * grain(P, 0.05, 1.2) * (1 - 0.13 * np.abs(np.cos(uv[:, 0] * np.pi * rays)) ** 4)[:, None]


# ======================================================================= horseshoe crab
def horseshoe(q):
	out = {k: [] for k in range(9)}
	olive = np.array([124, 98, 52.0]); dark = np.array([66, 48, 28.0]); pale = np.array([196, 164, 96.0])
	def dome(outline, height, cx, nr, nt, col, base=0.0):
		"""A shell over a plan outline(angle) -> (radius), height(r, angle) -> z; closed underneath"""
		th = np.linspace(0, 2 * np.pi, nt, endpoint=False); P = [(cx, 0, base + height(0.0, 0.0))]
		rr = np.sin(np.linspace(0, np.pi / 2, nr + 1))[1:]
		for r in rr:
			for t in th:
				R = outline(t); P.append((cx + np.cos(t) * R * r, np.sin(t) * R * r, base + height(r, t)))
		k = len(P)
		for r in (0.9, 0.5):	# folds under the rim
			for t in th:
				R = outline(t); P.append((cx + np.cos(t) * R * r, np.sin(t) * R * r, base - 1.4 + 2.5 * (1 - r)))
		P.append((cx, 0, base + 0.5)); I = []
		rows = nr + 2
		for u in range(nt):
			I.append((0, 1 + u, 1 + (u + 1) % nt))
			for v in range(rows - 1):
				a = 1 + v * nt + u; b = 1 + v * nt + (u + 1) % nt; I += [(a, a + nt, b), (b, a + nt, b + nt)]
			a = 1 + (rows - 1) * nt + u; b = 1 + (rows - 1) * nt + (u + 1) % nt; I.append((a, len(P) - 1, b))
		pc = outward(Piece(np.array(P), np.array(I))); pc.C = col(pc.P); return pc
	def front(t):	# the horseshoe: round in front, drawn back into a spine at each rear corner
		a = abs((t + np.pi) % (2 * np.pi) - np.pi)
		return 31.0 + 11.0 * np.exp(-((a - 2.22) / 0.2) ** 2) - 15.0 * sstep(2.2, 2.75, a)
	def fh(r, t):
		y = np.sin(t) * front(t) * r; x = np.cos(t) * front(t) * r
		z = 21.0 * max(0.0, 1 - r ** 2.4) ** 0.72
		z += (1.6 * np.exp(-(y / 1.6) ** 2) + 1.7 * np.exp(-((abs(y) - 13 - x * 0.05) / 1.6) ** 2)) * max(0.0, 1 - r ** 4) * (1 if x < 22 else 0.4)	# three keels
		return z
	def col(P):
		c = lerpc(dark, olive, sstep(0, 17, P[:, 2] + 3 * fbm(P * 0.12, 2)))
		c = lerpc(c, pale, sstep(0.25, 0.6, fbm(P * 0.22 + 4, 3)) * 0.45)
		c = lerpc(c, pale, sstep(2.6, 0.4, np.abs(P[:, 2] - 1.0)) * 0.7)	# a worn pale rim
		return c * grain(P, 0.12, 1.1)
	out[1].append(dome(front, fh, 4.0, n(26, q), n(96, q, 24), col).relief(0.22, 0.7, 2))
	def rear(t):	# the hinged rear shield, toothed along both sides
		a = abs((t + np.pi) % (2 * np.pi) - np.pi); return 21.0 - 3.0 * np.cos(2 * a) + 2.6 * max(0.0, np.cos(a * 13.0)) ** 3 * sstep(0.9, 1.3, a) * sstep(2.9, 2.6, a)
	out[1].append(dome(rear, lambda r, t: 15.0 * max(0.0, 1 - r ** 2.2) ** 0.7 + 1.5 * np.exp(-(np.sin(t) * 20 * r / 1.8) ** 2) * (1 - r ** 4), -17.0, n(18, q), n(88, q, 24), col, 0.5).relief(0.2, 0.7, 5))
	# movable spines along the rear shield
	for k in range(5):
		x = -14 - k * 4.0; y = 20.5 - k * 1.9
		out[1] += both(cone((x, y - 2, 2.4), (x - 6.5, y + 4.0, 1.6), 1.0, n(8, q, 5), flat(pale * 0.85)))
	# compound eyes on the outer keels, and the little pair in front
	for s in (-1, 1):
		out[1].append(blob((7, s * 15, 17.2), (4.6, 2.2, 2.6), q, lambda P: lerpc([30, 26, 34], [86, 92, 120], sstep(0.2, 0.8, noise(P * 2.4))), k=16))
		out[1].append(blob((21, s * 2.2, 17.2), (1.3, 1.1, 1.0), q, flat((24, 20, 26)), k=9))
	# the tail spine: a long three-edged spike
	tp = np.array([(-28, 0, 5.5), (-40, 0, 6.5), (-54, 0, 6.2), (-68, 0, 4.5)])
	out[2].append(sweep(spline(tp, n(24, q)), 2.7 * (1 - np.linspace(0, 1, n(24, q)) ** 1.4) + 0.2, n(12, q, 6), lambda P: lerpc(olive, dark, sstep(-34, -66, -(-P[:, 0]))) * grain(P, 0.12, 1.4)))
	# legs, mostly hidden, with pale tips
	for i, (x, y, z) in enumerate(PIVOTS['HorseshoeCrab'][1][1:]):
		s = np.sign(y); pts = spline([(x, y * 0.6, 2), (x + 1.0, y + s * 5, 2.5), (x - 1.0, y + s * 11.5, -7.6)], n(12, q))
		out[3 + i].append(sweep(pts, np.linspace(1.9, 0.6, len(pts)), n(9, q, 5), lambda P: lerpc(dark, pale, sstep(0, -7, P[:, 2])) * grain(P, 0.1, 1.5)))
	return out, []


# ======================================================================= cleaner shrimp
def shrimp(q):
	out = {k: [] for k in range(11)}
	red = np.array([214, 34, 40.0]); white = np.array([250, 246, 238.0]); amber = np.array([246, 196, 120.0])
	def back(x):
		return 2.0 + 5.5 * np.exp(-((x + 4) / 16.0) ** 2)
	def prof(x):
		if x > 4:
			d = (x - 4) / 23.0; r = max(0.0, 1 - d ** 2.3) ** 0.6; return 0, back(x) - 1.0 * d, 6.4 * r + 0.3 * d, 7.4 * r + 0.3 * d, 2.2
		d = (4 - x) / 33.0; seg = 1 + 0.07 * np.abs(np.sin((x - 4) / 5.2 * np.pi)) ** 0.6 - 0.05 * sstep(0.0, 0.15, d)
		r = (1 - 0.62 * d ** 1.4) * seg; return 0, back(x) - 5.0 * d ** 2, 6.4 * r, 7.4 * r, 2.2
	def col(P):
		cz = np.array([prof(x)[1] for x in np.clip(P[:, 0], -29, 27)]); a = np.arctan2(np.abs(P[:, 1]), P[:, 2] - cz)
		c = lerpc(red, amber, sstep(1.0, 1.7, a))
		c = lerpc(c, red * 0.6, sstep(0.62, 0.52, a) * 0.5)
		c = lerpc(c, white, sstep(0.3, 0.2, a + 0.05 * fbm(P * 0.5, 2)))	# the white stripe down the back
		return c * grain(P, 0.05, 1.2)
	out[1].append(loft(np.concatenate([np.linspace(-28, 4, n(64, q), endpoint=False), np.linspace(4, 27, n(30, q))]), prof, n(36, q, 9), col))
	out[1].append(cone((22, 0, 6.5), (37, 0, 11), 1.6, n(9, q, 5), flat(red)))	# rostrum
	for s in (-1, 1):	# eye stalks, front claws, short feelers
		out[1].append(sweep(spline([(21, s * 3, 5), (25, s * 6, 7.5)], 5), 1.1, n(8, q, 5), flat(amber)))
		arm = spline([(14, s * 2.5, 0), (18, s * 5, -3.5), (24, s * 9, -6), (33, s * 7, -3), (38, s * 6, -2)], n(16, q))
		out[1].append(sweep(arm, np.linspace(1.1, 1.0, len(arm)), n(8, q, 5), lambda P: lerpc(red, white, sstep(26, 32, P[:, 0]))))
		for z in (-0.8, 1.0):
			out[1].append(cone((37, s * 6, -2 + z * 0.6), (44, s * 5.4, -2 + z * 1.8), 1.0, n(7, q, 5), flat(white)))
		f = spline([(25, s * 1.5, 5), (34, s * 5, 12), (45, s * 9, 15)], n(14, q))
		out[1].append(sweep(f, np.linspace(0.55, 0.15, len(f)), n(6, q, 4), flat(white)))
	# swimmerets under the tail
	for x in np.linspace(-20, -6, 4):
		by = prof(x)[1] - 0.55 * prof(x)[3]; w = 0.45 * prof(x)[2]
		out[1] += both(fin([(x - 1.5, w, by), (x + 1.5, w, by)], [(x - 4, w + 1, by - 7.5), (x - 1, w + 1, by - 7)], n(8, q), n(5, q), 0.8, flat(amber)))
	# the tail fan: five leaves, white tipped
	for k in (-2, -1, 0, 1, 2):
		y = k * 1.3; a = k * 0.42; L = 14.0 if k else 13.0
		d = np.array([-np.cos(a), np.sin(a), -0.12]); side = np.array([np.sin(a), np.cos(a), 0]); b = np.array([-26, y, -1.5 - 0.35 * abs(k)])
		out[2].append(fin([b - side * 1.2, b + side * 1.2], [b + d * L * 0.6 - side * 4.4, b + d * L - side * 2.4, b + d * L * 1.04, b + d * L + side * 2.4, b + d * L * 0.6 + side * 4.4], n(16, q, 6), n(9, q), 1.1,
			lambda P, uv: lerpc(red, white, sstep(0.72, 0.86, uv[:, 1]))))
	# the long white feelers, sweeping up, out and back
	for p, s in ((3, -1), (4, 1)):
		f = spline([(25, s * 3, 7), (36, s * 10, 17), (44, s * 24, 25), (36, s * 38, 29), (18, s * 46, 27)], n(34, q, 8))
		out[p].append(sweep(f, np.linspace(0.85, 0.28, len(f)), n(7, q, 4), flat(white)))
	for i, (x, y, z) in enumerate(PIVOTS['CleanerShrimp'][1][3:]):
		s = np.sign(y); hip = prof(x)[1] - 0.45 * prof(x)[3]	# well inside the belly, which arches up in the middle
		f = spline([(x, s * 2.4, hip), (x + 1.2, s * 7.5, hip + 0.8), (x + 1.5, s * 12.5, 0.5), (x - 1, s * 17, -8), (x - 2, s * 18, -16.5)], n(16, q))
		out[5 + i].append(sweep(f, np.linspace(1.0, 0.45, len(f)), n(8, q, 4), lambda P: lerpc(amber, [250, 236, 206], sstep(-4, -15, P[:, 2]))))
	return out, [dict(at=(26.3, 7.0, 8.2), nrm=(0.5, 1, 0.45), r=2.3, iris=0x283028, cap=(250, 246, 238))]


# ======================================================================= parrotfish
FACE = 12.0	# ahead of this the skin is smooth: no scales on the face, lips or beak


def parrotfish(q):
	out = {k: [] for k in range(5)}
	teal = np.array([20, 176, 164.0]); blue = np.array([36, 112, 206.0]); pink = np.array([244, 112, 150.0]); gold = np.array([250, 206, 70.0]); beak = np.array([232, 244, 232.0])
	def prof(x):
		if x > 0:
			d = x / 33.0; r = max(0.0, 1 - d ** 2.5) ** 0.62; return 0, -1.5 * d ** 2, 10.5 * r + 0.3, 17.5 * r + 0.3, 2.1
		d = -x / 37.0; r = max(0.0, 1 - d ** 2.0) ** 0.9; return 0, 0.5 * d, 10.5 * r + 0.3 + 1.7 * d, 17.5 * r + 0.3 + 5.1 * d, 2.1
	def col(P):
		x, z = P[:, 0], P[:, 2]
		c = lerpc(teal, blue, sstep(4, 15, z)); c = lerpc(c, [150, 232, 190], sstep(-3, -14, z))
		# pink-edged scales, as rows of arcs
		row = np.floor((z + 40) / 3.4); u = (x + 60 + 1.9 * (row % 2)) / 3.8; e = np.hypot((u % 1 - 0.75), ((z + 40) / 3.4 % 1 - 0.5) * 0.9)
		c = lerpc(c, pink, sstep(0.44, 0.58, e) * sstep(14, 8, x) * 0.6)
		# the face: gold cheek and pink bands running out from the eye
		c = lerpc(c, gold, sstep(1.0, 0.55, np.hypot((x - 13) / 8, (z + 5) / 6.5)) * 0.85)
		for a, b in ((0.35, 6.0), (-0.32, 0.5)):
			c = lerpc(c, pink, sstep(1.5, 0.7, np.abs(z - b - a * (x - 22))) * sstep(9, 13, x) * sstep(27.5, 24.5, x))
		return c * grain(P, 0.05, 1.0)
	out[1].append(loft(np.concatenate([np.linspace(-35, 0, n(48, q), endpoint=False), np.linspace(0, 33, n(66, q))]), prof, n(72, q, 10), col))
	# the beak: two hard plates that meet in a wavy cutting edge, set in thick lips
	for s, h in ((1, 3.6), (-1, 3.2)):
		def bk(x, s=s, h=h):
			d = (x - 25) / 14.0; r = max(0.0, 1 - d ** 2.4) ** 0.55; return 0, -2.6 + s * (0.25 + h * 0.5 * r), 5.0 * r + 0.2, h * 0.52 * r + 0.15, 2.6
		out[1].append(loft(np.linspace(25, 39, n(18, q, 6)), bk, n(24, q, 8), lambda P: lerpc(beak, [150, 214, 206], sstep(33, 26, P[:, 0]))))
	lip = [(28.6, 6.0 * np.cos(a), -2.6 + 5.2 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, n(26, q, 9))]
	out[1].append(sweep(lip, 1.5, n(9, q, 5), flat(pink)))
	top = lambda x: prof(x)[1] + prof(x)[3] - 0.8
	bot = lambda x: prof(x)[1] - prof(x)[3] + 0.8
	dx = np.linspace(-28, 13, 12)
	out[1].append(fin([(x, 0, top(x)) for x in dx], [(x - 3, 0, top(x) + 7.0 * np.sin(np.pi * (x + 31) / 48) ** 0.5) for x in dx], n(48, q, 10), n(9, q), 1.3, lambda P, uv: lerpc(lerpc(pink, gold, sstep(0.3, 0.6, uv[:, 1])), blue, sstep(0.75, 0.9, uv[:, 1])), ray_n=14, ray_depth=0.2, smooth=True))
	ax = np.linspace(-27, -6, 8)
	out[1].append(fin([(x, 0, bot(x)) for x in ax], [(x - 3, 0, bot(x) - 6.0 * np.sin(np.pi * (x + 29) / 25) ** 0.5) for x in ax], n(30, q, 8), n(8, q), 1.2, lambda P, uv: lerpc(pink, blue, sstep(0.65, 0.85, uv[:, 1])), ray_n=8, ray_depth=0.2, smooth=True))
	out[1] += both(fin([(3, 3, bot(3) + 1), (8, 3, bot(8) + 1)], [(-5, 6, bot(0) - 5), (0, 7, bot(2) - 6), (8, 4, bot(8) - 0.5)], n(14, q, 6), n(7, q), 0.9, fin_col(pink, blue, 5), smooth=True))
	# tail: a crescent with trailing tips
	out[2].append(loft(np.linspace(-40, -29, n(12, q)), lambda x: (0, 0.5, 2.2 + 0.05 * (x + 40), 5.6 + 0.12 * (x + 40), 2.1), n(30, q, 8), col))
	out[2].append(fin([(-38, 0, z) for z in np.linspace(-5, 6, 7)], [(-43, 0, -8), (-57, 0, -18), (-52, 0, -9), (-50, 0, 0.5), (-52, 0, 10), (-57, 0, 19), (-43, 0, 9)], n(44, q, 10), n(12, q), 1.6,
		lambda P, uv: lerpc(lerpc(teal, gold, sstep(0.25, 0.5, uv[:, 1])), pink, sstep(0.72, 0.9, uv[:, 1]) + sstep(0.8, 1, np.abs(uv[:, 0] * 2 - 1))), ray_n=12, ray_depth=0.25, smooth=True))
	for p, s in ((3, -1), (4, 1)):
		out[p].append(fin([(10, s * 9, -7), (9, s * 9.4, -3), (10, s * 9, 1)], [(3, s * 16, -13), (-8, s * 23, -8), (-9, s * 24, 0), (2, s * 18, 4)], n(24, q, 8), n(10, q), 1.1, fin_col(gold, pink, 9), smooth=True))
	return out, [dict(ray=(20, 0, 5.5), nrm=(0.15, 1, 0.15), r=3.4, iris=0xf0a030)]


# ======================================================================= elder nautilus
def nautilus(q):
	out = {k: [] for k in range(14)}
	E1, A1 = 62.0, np.radians(-78)	# the opening: outer radius and angle; the shell grows threefold each turn
	W = 3.0
	cream = np.array([246, 232, 208.0]); rust = np.array([196, 78, 32.0]); hood = np.array([186, 92, 50.0]); skin = np.array([240, 190, 150.0])
	def ring(t):	# t in turns back from the opening
		e = E1 * W ** (-t); a = A1 - 2 * np.pi * t; return e, a
	nt, na = n(210, q, 40), n(56, q, 12)
	T = np.linspace(1.6, 0.0, nt); ang = np.linspace(0, 2 * np.pi, na, endpoint=False); P, UV = [], []
	for t in T:
		e, a = ring(t); d = np.array([np.cos(a), 0, np.sin(a)]); flare = 1 + 0.05 * sstep(0.03, 0.0, t)
		ribs = 1 + 0.006 * np.sin(t * 2 * np.pi * 34)	# growth lines
		for u in ang:
			rad = 0.57 * e + 0.43 * e * np.cos(u) * flare * ribs; P.append(d * rad + np.array([0, 0.50 * e * np.sin(u) * flare * ribs, 0])); UV.append((t, u))
	P, UV = np.array(P), np.array(UV)
	I = grid_tris(na, nt, True)
	# the inside of the opening: a thick lip and a hollow behind it, facing out of the shell
	k = len(P); base = k - na; e, a = ring(0.0); c0 = np.array([np.cos(a), 0, np.sin(a)]) * 0.57 * e; tan = np.array([-np.sin(a), 0, np.cos(a)])
	P = np.vstack([P, c0 + (P[base:k] - c0) * 0.93 - tan * 1.0, [c0 - tan * 16.0]]); UV = np.vstack([UV, np.tile([[-1, 0]], (na + 1, 1))])
	I = outward(Piece(P, I)).I; J = np.array([t for u in range(na) for v in [(u + 1) % na] for t in ((base + u, k + u, base + v), (base + v, k + u, k + v), (k + u, k + na, k + v))])
	away = np.einsum('ij,j->i', np.cross(P[J[:, 1]] - P[J[:, 0]], P[J[:, 2]] - P[J[:, 0]]), tan) < 0; J[away] = J[away][:, ::-1]
	sh = Piece(P, np.vstack([I, J]))
	t, u = UV[:, 0], UV[:, 1]; out_side = np.cos(u)
	c = np.zeros((len(P), 3)) + cream
	wob = 0.55 * fbm(P * 0.07 + 3, 3)
	flame = sstep(0.05, 0.4, np.sin(t * 2 * np.pi * 13 + wob * 4 + 1.3 * np.abs(np.sin(u))) + 0.25 * out_side - 0.1)	# rust flames over the coil, fading towards the opening
	c = lerpc(c, rust * (0.85 + 0.15 * out_side)[:, None], flame * sstep(0.16, 0.34, t + 0.10 * out_side + 0.05 * wob) * sstep(-0.95, -0.5, out_side + 0.3 * wob))
	c = lerpc(c, [120, 74, 54], sstep(-0.5, -0.95, out_side) * sstep(0.02, 0.12, t) * 0.6)
	c *= (1 - 0.07 * (np.sin(t * 2 * np.pi * 34) > 0.5))[:, None]
	c[t < 0] = [214, 186, 168]
	sh.C = c * grain(P, 0.05, 0.5); out[1].append(sh)
	out[1].append(blob((0, 0, 0), (21, 17, 21), q, lambda P: lerpc([232, 206, 176], [150, 96, 68], sstep(11, 20, np.hypot(P[:, 0], P[:, 2]))) * grain(P, 0.05, 0.6), k=26))	# a smooth plug closes the eye of the coil
	# the mantle: flesh that fills the opening from lip to lip
	mantle = blob((0, 0, 0), (11, 0.5 * e * 0.95, 0.43 * e * 0.95), q, lambda P: lerpc(skin, [206, 122, 88], sstep(0.45, 0.95, np.hypot(P[:, 1] / 29, P[:, 2] / 25))) * grain(P, 0.08, 0.8), 0.5, 2.0, 34)
	out[1].append(mantle.moved(np.array([[tan[0], 0, c0[0] / np.linalg.norm(c0) * -1], [0, 1, 0], [tan[2], 0, c0[2] / np.linalg.norm(c0) * -1]]), c0 - tan * 3.0))
	# the head fills the opening: a mass of flesh under a warty leather hood
	H = c0 + np.array([10.0, 0, 3.0])
	out[12].append(blob(H + (3, 0, -2), (25, 20, 20), q, lambda P: lerpc(skin, [214, 132, 96], sstep(0.0, 0.5, fbm(P * 0.12, 3))) * grain(P, 0.08, 0.9), 1.0, 1.0, 34))
	out[13].append(blob(H + (0, 0, 13), (30, 21, 12), q, lambda P: lerpc(lerpc(hood, hood * 0.55, sstep(0.0, 0.4, fbm(P * 0.16 + 7, 3))), cream, sstep(0.62, 0.72, noise(P * 0.42)) * 0.85) * grain(P, 0.08, 0.8), 1.6, 4.0, 40))
	# a crowd of short feelers inside the ring of arms
	rs = np.random.RandomState(5)
	for i in range(26):
		a = rs.uniform(0, 2 * np.pi); r = 11.5 * rs.uniform(0, 1) ** 0.5; b = np.array([31, r * np.cos(a), -33 + r * np.sin(a)]); L = rs.uniform(12, 20)
		f = spline([b, b + (L * 0.6, np.cos(a) * 2, np.sin(a) * 2), b + (L, np.cos(a) * 6 + rs.normal(0, 1.5), np.sin(a) * 6 - 2)], n(10, q))
		out[12].append(sweep(f, np.linspace(1.7, 0.6, len(f)), n(8, q, 5), lambda P: skin * grain(P, 0.08, 1.0)))
	for i, p in enumerate(PIVOTS['Nautilus'][1][:10]):
		p = np.array(p); d = np.array([0, p[1] / 12, (p[2] + 33) / 11]); L = 44 + 7 * np.sin(i * 2.4)
		f = spline([p - (6, 0, 0), p + (L * 0.3, 0, 0) + d * 4, p + (L * 0.65, 0, -2) + d * 11, p + (L * 0.88, 0, -5) + d * 11, p + (L, 0, -9) + d * 7], n(40, q, 8))
		rr = np.linspace(3.1, 0.8, len(f)) * (1 + 0.10 * np.sin(np.linspace(0, 60, len(f))))	# ringed like a rope
		out[2 + i].append(sweep(f, rr, n(14, q, 6), lambda P, d=d: lerpc(skin, [206, 104, 70], 0.55 * sstep(0.0, 0.6, np.sin(P[:, 0] * 1.35))) * grain(P, 0.07, 1.0)))
	return out, [dict(pivot=12, ray=(18, 0, -30), nrm=(0.25, 1, 0.1), r=7.4, iris=0xe8c060, slit=True)]


# ======================================================================= gloom angler
def jawed(body, zm, x0, inner, lip_c):
	"""Cuts the underside of a head away along the mouth line zm(x) for x > x0, leaving the roof of the mouth"""
	P = body.P; roof = zm(P[:, 0]); w = np.maximum(np.abs(P[:, 1]).max(), 1)
	cut = (P[:, 0] > x0) & (P[:, 2] < roof)
	arch = 5.0 * np.clip(1 - (P[:, 1] / (w * 0.75)) ** 2, 0, 1) * sstep(x0, x0 + 14, P[:, 0])
	P[cut, 2] = (roof + arch * 0.8)[cut]
	body.C[cut] = lerpc(body.C[cut], np.asarray(inner, float) * grain(P[cut], 0.15, 0.4), sstep(x0 + 2, x0 + 9, P[cut, 0]))	# skin at the corner, so no red ring shows at the hinge
	near = (P[:, 0] > x0 - 2) & ~cut & (P[:, 2] - roof < 2.2)
	body.C[near] = lerpc(lip_c, body.C[near], sstep(0.8, 2.2, (P[:, 2] - roof)[near])); return body


def lower_jaw(body, zm, x0, x1, inner, lip_c, sink=5.0):
	"""The part of a head below the mouth line, hollowed on top"""
	P = body.P; lip = zm(P[:, 0]) - 0.6; w = np.maximum(np.abs(P[:, 1]).max(), 1)
	cut = P[:, 2] > lip
	bowl = sink * np.clip(1 - (P[:, 1] / (w * 0.8)) ** 2, 0, 1) * sstep(x1, x1 - 14, P[:, 0])
	P[cut, 2] = (lip - bowl)[cut]
	body.C[cut] = lerpc(body.C[cut], np.asarray(inner, float) * grain(P[cut], 0.15, 0.4), sstep(x0 + 12, x0 + 19, P[cut, 0]))
	near = ~cut & (lip - P[:, 2] < 2.2)
	body.C[near] = lerpc(lip_c, body.C[near], sstep(0.8, 2.2, (lip - P[:, 2])[near])); return body


def teeth(prof, zm, xs, up, q, L, r, col, inset=0.9, lean=0.0, jitter=None):
	"""A row of teeth along both sides of a jaw whose outline is prof's width at each x"""
	out = []; rs = np.random.RandomState(9)
	for i, x in enumerate(xs):
		cy, cz, w, h, e = prof(x); dz = np.clip((zm(np.array([x]))[0] - cz) / h, -0.98, 0.98); y = w * (1 - dz * dz) ** 0.5 * inset
		l = L * (1 + (rs.uniform(-jitter, jitter) if jitter else 0)); z = zm(np.array([x]))[0]
		for s in (-1, 1):
			b = np.array([x, s * y, z - up * 1.2]); t = b + np.array([lean * l, -s * 0.12 * l, up * l]); m = (b + t) / 2 + np.array([0.12 * l, s * 0.1 * l, 0])
			pts = spline([b, m, t], n(8, q)); out.append(sweep(pts, r * (1 - np.linspace(0, 1, len(pts)) ** 1.5) + 0.05, n(8, q, 5), lambda P: lerpc(col, [255, 255, 246], sstep(0, l, np.abs(P[:, 2] - z)))))
	return out


def angler(q):
	out = {k: [] for k in range(7)}
	deep = np.array([58, 44, 66.0]); brown = np.array([112, 78, 84.0]); belly = np.array([146, 112, 108.0]); inner = np.array([120, 30, 44.0]); glow = np.array([150, 255, 214.0])
	def prof(x):
		if x > 2:
			d = (x - 2) / 50.0; r = max(0.0, 1 - d ** 2.3) ** 0.55; return 0, 2.0 + 1.0 * d, 33 * r + 0.5, 35 * r + 0.5, 2.1
		d = (2 - x) / 58.0; r = max(0.0, 1 - d ** 1.7) ** 0.95; return 0, 2.0 + 1.5 * d, 33 * r + 5 * d, 35 * r + 8.5 * d, 2.1
	zm = lambda x: -10.0 + 0.34 * (np.asarray(x, float) - 4)	# the grim upturned mouth
	def col(P):
		c = lerpc(deep, brown, sstep(-0.25, 0.45, fbm(P * 0.07 + 2, 3))); c = lerpc(c, belly, sstep(-8, -30, P[:, 2]) * 0.7)
		c = lerpc(c, deep * 0.55, sstep(0.55, 0.75, noise(P * 0.28)) * 0.7)
		return c * grain(P, 0.10, 0.6)
	xs = np.concatenate([np.linspace(-54, 2, n(60, q), endpoint=False), np.linspace(2, 52, n(70, q))])
	body = loft(xs, prof, n(76, q, 14), col).relief(1.7, 0.16, 6); out[1].append(jawed(body, zm, 4, inner, belly))
	jaw = loft(np.linspace(-6, 56, n(66, q)), lambda x: (lambda p: (0, p[1] - 1, p[2] * 1.03, p[3] * 0.99, 2.1))(prof(min(x * 0.93, 51.9))), n(68, q, 14), col).relief(1.4, 0.16, 8)
	out[6].append(lower_jaw(jaw, zm, -6, 56, inner, belly, 11.0))
	ivory = [214, 226, 206]
	out[1] += teeth(prof, zm, np.linspace(14, 50.5, 9), -1, q, 12.0, 1.7, ivory, 0.93, -0.10, 0.4)
	out[6] += teeth(lambda x: (lambda p: (0, p[1] - 1, p[2] * 1.03, p[3], 2.1))(prof(min(x * 0.93, 51.9))), zm, np.linspace(16, 54, 10), 1, q, 15.0, 1.9, ivory, 0.93, -0.12, 0.4)
	# warts and ragged skin flaps
	rs = np.random.RandomState(3)
	for i in range(46):
		x = rs.uniform(-40, 34); a = rs.uniform(-0.1, np.pi + 0.1); _, cz, w, h, _ = prof(x); p = np.array([x, w * np.cos(a), cz + h * np.sin(a)])
		if x > 2 and p[2] < zm(x) + 4: continue
		r = rs.uniform(1.0, 2.5); out[1].append(blob(p, (r, r, r), q, lambda P: lerpc(brown, belly, noise(P * 0.8) * 0.5 + 0.5), 0, 0, 9))
	for s in (-1, 1):
		for x in np.linspace(12, 46, 6):
			_, cz, w, h, _ = prof(min(x * 0.93, 51)); y = s * w * 0.72; z = cz - h * 0.72
			f = spline([(x, y, z + 1), (x - 2, y * 1.12, z - 4), (x - 5, y * 1.14, z - 9)], n(8, q)); out[6].append(sweep(f, np.linspace(1.5, 0.3, len(f)), n(7, q, 5), flat(brown)))
	top = lambda x: prof(x)[1] + prof(x)[3] - 1.5
	fc = fin_col(brown * 1.35, brown * 0.95, 9, 0.5)	# lighter than the body: dark fins read as holes from above
	dx = np.linspace(-46, -14, 9)
	# a tall ragged sail with spines standing out of it, pale at the edge: a low dark one reads as a slot in the back from above
	sail = lambda P, uv: lerpc(brown * 0.95, [226, 168, 150], sstep(0.35, 1.0, uv[:, 1])) * grain(P, 0.06, 1.0)
	up = [0, 16, 13, 25, 19, 29, 20, 24, 0]
	out[1].append(fin([(x, 0, top(x)) for x in dx], [(x - 0.45 * h, 0, top(x) + h) for x, h in zip(dx, up)], n(65, q, 17), n(12, q), 2.8, sail))
	for x, h in zip(dx[1::2], up[1::2]):
		f = spline([(x, 0, top(x) - 1), (x - 0.24 * h, 0, top(x) + 0.55 * h), (x - 0.5 * h, 0, top(x) + 1.18 * h)], n(12, q)); out[1].append(sweep(f, np.linspace(1.7, 0.35, len(f)), n(8, q, 5), lambda P: np.zeros((len(P), 3)) + [236, 196, 172]))
	dx = np.linspace(-46, -24, 7)
	out[1].append(fin([(x, 0, prof(x)[1] - prof(x)[3] + 1.5) for x in dx], [(x - 7, 0, prof(x)[1] - prof(x)[3] - 9 * np.sin(np.pi * (x + 49) / 28) ** 0.6) for x in dx], n(30, q, 8), n(9, q), 2.0, fc, ray_n=7, ray_depth=0.5, smooth=True))
	out[2].append(loft(np.linspace(-66, -46, n(16, q)), lambda x: (0, 3.4, 4.6 * (1 - ((-46 - x) / 20) ** 3) ** 0.5 + 0.3, 8.4 + 0.02 * x, 2.1), n(30, q, 8), col))
	out[2].append(fin([(-61, 0, z) for z in np.linspace(-4.5, 11, 7)], [(-68, 0, -11), (-84, 0, -19), (-90, 0, -8), (-92, 0, 4), (-90, 0, 16), (-84, 0, 27), (-68, 0, 18)], n(48, q, 10), n(13, q), 3.0, fc, ray_n=9, ray_depth=0.8, smooth=True))
	for p, s in ((3, -1), (4, 1)):
		out[p].append(fin([(-2, s * 28, -14), (-8, s * 29, -10), (-13, s * 27, -5)], [(-10, s * 44, -26), (-24, s * 54, -22), (-32, s * 52, -10), (-24, s * 38, -2)], n(30, q, 8), n(11, q), 2.4, fc, ray_n=8, ray_depth=0.6, smooth=True))
	# the lure: a jointed rod arching over the mouth to a glowing bulb with trailing threads
	rod = spline([(23, 0, 30), (24, 0, 48), (38, 0, 61), (58, 0, 60), (68, 0, 49)], n(40, q, 9))
	out[5].append(sweep(rod, np.linspace(2.5, 1.1, len(rod)), n(11, q, 6), lambda P: lerpc(brown, glow * 0.7, sstep(52, 68, P[:, 0])) * grain(P, 0.1, 0.8)))
	for k in range(5):
		a = k * 2 * np.pi / 5; f = spline([(68, 0, 42), (69 + 4 * np.cos(a), 5 * np.sin(a), 35), (68 + 7 * np.cos(a), 8 * np.sin(a), 27)], n(10, q)); out[5].append(sweep(f, np.linspace(0.8, 0.25, len(f)), n(6, q, 4), flat(glow * 0.8)))
	return out, [dict(ray=(26, 0, 17), nrm=(0.5, 1, 0.45), r=4.8, iris=0x90ffd0)]


# ======================================================================= megalodon
def megalodon(q):
	out = {k: [] for k in range(9)}
	back = np.array([72, 90, 108.0]); belly = np.array([232, 232, 224.0]); inner = np.array([150, 44, 52.0])
	def prof(x):
		if x < -86:	# the stalk of the tail
			_, z, w, h, e = prof(-86.0); k = min((-86 - x) / 20, 1.0); return 0, z, w * (1 - 0.8 * k * k), h * (1 - 0.45 * k * k), e
		if x > 10:
			d = (x - 10) / 86.0; r = max(0.0, 1 - d ** 2.0) ** 0.62; return 0, 5.0 * d ** 1.6, 26 * r + 0.4, 27 * r + 0.4, 2.15
		d = (10 - x) / 106.0; r = max(0.0, 1 - d ** 2.0) ** 1.05; return 0, 5.0 * d * d, 26 * r + 0.4 + 6.6 * d * d, 27 * r + 0.4 + 8.6 * d * d, 2.15
	zm = lambda x: -11.0 + 0.19 * (np.asarray(x, float) - 44)	# ends below the tip, so the snout overhangs
	rs = np.random.RandomState(12); scars = [(rs.uniform(-55, 50), rs.uniform(2, 19), rs.uniform(16, 28), rs.uniform(-0.7, 0.5), rs.choice([-1, 1])) for _ in range(6)]
	def col(P):
		x, y, z = P.T; edge = -5 + 5 * fbm(P * 0.06 + 5, 3) + 0.05 * x
		c = lerpc(belly, back, sstep(edge - 1.3, edge + 1.3, z)); c = lerpc(c, back * 0.68, sstep(12, 27, z) * 0.8)
		c = lerpc(c, back * 1.3, sstep(0.2, 0.55, fbm(P * 0.09 + 11, 3)) * sstep(edge, edge + 4, z) * 0.4)
		for sx, sz, ln, a, side in scars:
			for k in (0,):	# (one broad scar each: finer ones break up between vertices)
				rx, rz = x - sx, z - sz; al = rx * np.cos(a) + rz * np.sin(a); ac = np.abs(-rx * np.sin(a) + rz * np.cos(a))
				c = lerpc(c, [176, 176, 178], sstep(2.0, 0.6, ac) * sstep(ln * 0.5, ln * 0.2, np.abs(al)) * (y * side > 4) * 0.7)
		for gx in np.linspace(20, 38, 5):	# gills
			c = lerpc(c, [34, 34, 44], sstep(0.95, 0.45, np.abs(x - gx + 0.22 * z)) * sstep(13, 10, np.abs(z - 1)) * (np.abs(y) > 8))
		return c * grain(P, 0.07, 0.5)
	xs = np.concatenate([np.linspace(-49, 10, n(50, q), endpoint=False), np.linspace(10, 96, n(100, q))])
	body = loft(xs, prof, n(72, q, 14), col, cap=(False, True)).relief(0.25, 0.2, 3)
	P = body.P; N = body.normals()
	for gx in np.linspace(20, 38, 5):
		P -= N * (1.0 * sstep(1.1, 0.2, np.abs(P[:, 0] - gx + 0.22 * P[:, 2])) * sstep(13, 10, np.abs(P[:, 2] - 1)) * (np.abs(P[:, 1]) > 8))[:, None]
	out[1].append(jawed(body, zm, 44, inner, [196, 150, 150]))
	jp = lambda x: (lambda p: (0, p[1], p[2] * (0.985 - 0.0012 * max(0, x - 44)), p[3] * 0.985, 2.15))(prof(min(max(x, x + (x - 44) * 0.12), 95.9)))
	jaw = loft(np.linspace(34, 88, n(56, q)), jp, n(60, q, 14), col).relief(0.2, 0.2, 4)
	out[5].append(lower_jaw(jaw, zm, 34, 88, inner, [196, 150, 150], 7.0))
	for row, (ins, L) in enumerate(((0.95, 7.0), (0.84, 5.0))):
		out[1] += teeth(prof, zm, np.linspace(52, 91, 12) - row * 1.5, -1, q, L, 1.9, [226, 222, 206], ins, -0.15)
		out[5] += teeth(jp, zm, np.linspace(52, 85, 11) - row * 1.5, 1, q, L * 0.95, 1.7, [226, 222, 206], ins, -0.05)
	top = lambda x: prof(x)[1] + prof(x)[3] - 1.5
	bot = lambda x: prof(x)[1] - prof(x)[3] + 1.5
	fc = lambda P, uv: lerpc(back * 0.95, back * 0.5, sstep(0.45, 1.0, uv[:, 1])) * grain(P, 0.07, 0.6)
	out[1].append(fin([(x, 0, top(x)) for x in np.linspace(-20, 18, 8)], [(-29, 0, top(-20) + 1), (-26, 0, top(-20) + 16), (-20, 0, top(-10) + 33), (-12, 0, top(-6) + 35), (-2, 0, top(4) + 20), (18, 0, top(18) + 0.5)], n(44, q, 10), n(16, q), 4.4, fc, bulge=0.0, smooth=True))
	out[7].append(fin([(x, 0, top(x)) for x in np.linspace(-72, -62, 4)], [(-79, 0, top(-72) + 2), (-79, 0, top(-72) + 13), (-70, 0, top(-66) + 11), (-62, 0, top(-62))], n(18, q, 6), n(8, q), 1.8, lambda P, uv: lerpc(back * 1.5, back * 1.05, sstep(0.45, 1.0, uv[:, 1])) * grain(P, 0.07, 0.6), smooth=True))
	out[7].append(fin([(x, 0, bot(x)) for x in np.linspace(-72, -62, 4)], [(-78, 0, bot(-72) - 1), (-75, 0, bot(-72) - 7), (-68, 0, bot(-66) - 6), (-62, 0, bot(-62))], n(18, q, 6), n(8, q), 1.8, fc, smooth=True))
	out[1] += both(fin([(-48, 9, bot(-48) + 3), (-36, 11, bot(-36) + 3)], [(-56, 16, bot(-50) - 5), (-50, 21, bot(-46) - 8), (-38, 14, bot(-38) - 1)], n(20, q, 6), n(9, q), 2.0, fc, smooth=True))
	for p, s in ((3, -1), (4, 1)):
		out[p].append(fin([(10, s * 21, -12), (22, s * 22, -12), (32, s * 20, -11)], [(4, s * 33, -14), (-16, s * 62, -18), (-12, s * 69, -18.5), (7, s * 49, -16), (30, s * 25, -12)], n(44, q, 10), n(14, q), 4.0, fc, bulge=-1.2, smooth=True))
	# the rear body is cut into sections that each turn a little, so it bends in a curve instead of hinging at one ring. A section
	# reaches into the one before it as a ball that carries on its surface, and it turns about the middle of that ball: the
	# part of the ball under the rim ahead always looks the same, so no step or gap opens however far it turns
	jz = prof(-88)[1]
	for p, x0, x1 in ((6, -49, -60), (7, -60, -79), (8, -79, -93), (2, -93, -106)):
		_, bz, bw, bh, be = prof(x0); slope = (prof(x0 + 0.5)[2] - prof(x0 - 0.5)[2]); c = x0 + bw * slope; R = np.hypot(bw, x0 - c)
		assert abs(PIVOTS['Megalodon'][1][p - 2][0] - c) < 0.1, (p, c)
		def shape(x):
			if x <= x0: return prof(x)
			k = max(0.02, 1 - ((x - c) / R) ** 2) ** 0.5 * R / bw; return 0, bz, bw * k, bh * k, be
		a = np.linspace(np.arcsin((x0 - c) / R), np.pi / 2, n(14, q, 6))
		out[p].append(loft(np.concatenate([np.linspace(x1, x0, max(4, n(abs(x1 - x0) * 0.9, q)), endpoint=False), c + R * np.sin(a)]), shape, n(72, q, 14), col, cap=(p == 2, True)).relief(0.25, 0.2, 3))
	out[2].append(fin([(-99, 0, jz + z) for z in np.linspace(-6.5, 6.5, 7)], [(-107, 0, jz - 17), (-122, 0, jz - 40), (-133, 0, jz - 52), (-131, 0, jz - 34), (-122, 0, jz + 1), (-134, 0, jz + 38), (-151, 0, jz + 71), (-134, 0, jz + 56), (-109, 0, jz + 20)], n(76, q, 12), n(20, q), 4.4, fc, smooth=True))
	return out, [dict(ray=(66, 0, 9), nrm=(0.25, 1, 0.2), r=3.6, iris=0x202026, sclera=(46, 48, 56))]


MODELS = {'HorseshoeCrab': horseshoe, 'CleanerShrimp': shrimp, 'Parrotfish': parrotfish, 'Nautilus': nautilus, 'Anglerfish': angler, 'Megalodon': megalodon}


def glow_mesh(pivot, c, r, rgb):
	"""A small self-lit ball. Not solid: glowing parts are drawn as components of their own (the crowd instances only draw lit ones)"""
	m = atdm.Mesh(); m.pivot = pivot; m.solid = 0; m.palette = [[0.3, 1.0, 0.7]]
	m.looks = [{'color': list(map(float, srgb2lin(rgb))) + [1.0], 'mat': 1, 'flags': 0, 'vert': 0, 'pad': 0}]
	m.lods = [to_lod([blob(c, (r, r, r), q, flat(rgb), 0, 0, 20)]) for q in LOD_RES]
	for L in m.lods: L.col[:, 3] = 0
	return m


def build(name):
	z, limbs = PIVOTS[name]; at = [np.zeros(3), np.zeros(3)] + [np.array(p, float) for p in limbs]
	levels = [MODELS[name](q) for q in LOD_RES]; meshes = []
	for p in sorted(levels[0][0]):
		if levels[0][0][p]:
			meshes.append(make_mesh(p, [[pc.moved(t=-at[p]) for pc in L[0][p]] for L in levels]))
	eyes = []; ep = 1
	for e in levels[0][1]:
		ep = e.get('pivot', 1)
		for s in (-1, 1):
			f = np.array([1, s, 1.0]); d = np.array(e['nrm'], float) * f; d /= np.linalg.norm(d)
			if 'ray' in e: S, N, c = surface(meshes, ep, np.array(e['ray'], float) - at[ep], d); c = c * 0.75
			else: S, N, c = np.array(e['at'], float) * f, d, np.array(e['cap'], float)
			eye = build_eye(S, N, e['r'], np.clip(c, 0, 255), e['iris'], slit=e.get('slit', False), cap=np.array(e['cap'], float) if 'cap' in e else None)
			if 'sclera' in e:
				for part in eye: part[2][(np.abs(part[2][:, :3] - [0xf4, 0xe6, 0xb0]) < 2).all(1), :3] = e['sclera']
			eyes.append(eye)
	if name == 'Parrotfish':
		m = next(m for m in meshes if m.pivot == 1); m.looks.append(dict(m.looks[0], flags=SMOOTH))
		for L in m.lods: L.col[L.pos[:, 0] > FACE, 3] = 1
	if eyes:
		meshes.append(eye_mesh(ep, eyes)); meshes[-1].looks[0]['flags'] = SMOOTH
	if name == 'Anglerfish': meshes.append(glow_mesh(5, np.array([68, 0, 45.0]) - at[5], 6.5, (170, 255, 220)))
	return meshes, z, limbs


def tables(name, meshes, z, limbs):
	"""The model's pivot table and one ellipsoid per pivot, which stands in when the .atdm file is missing"""
	f = lambda v: ('%.2f' % v).rstrip('0').rstrip('.') + ('.f' if '.' not in ('%.2f' % v).rstrip('0').rstrip('.') else 'f')
	v3 = lambda v: '{ %s }' % ', '.join(f(x + 0.0) for x in v)
	o = ['\tconst FTDModelPivot %sPivots[] =' % name, '\t{', '\t\t{ TEXT("Root"), -1, { 0.f, 0.f, 0.f }, { 0.f, 0.f, 0.f, 1.f } },', '\t\t{ TEXT("Body"), 0, %s, { 0.f, 0.f, 0.f, 1.f } },' % v3((0, 0, z))]
	o += ['\t\t{ TEXT("Limb"), 1, %s, { 0.f, 0.f, 0.f, 1.f } },' % v3(p) for p in limbs] + ['\t};', '\tconst FTDModelPart %sParts[] =' % name, '\t{']
	for m in meshes:
		L = m.lods[0]; lo, hi = L.pos.min(0), L.pos.max(0)
		if any(k['mat'] == 1 for k in m.looks) and m.pivot == 1: continue
		o.append('\t\t{ %d, 1, 0, 0, %s, %s, { 0.f, 0.f, 0.f, 1.f }, %s },' % (m.pivot, v3((lo + hi) / 2), v3(hi - lo), v3(list(srgb2lin(L.col[:, :3].astype(float).mean(0))) + [1.0])))
	return '\n'.join(o + ['\t};', ''])


if __name__ == '__main__':
	out = sys.argv[1]; os.makedirs(out, exist_ok=True); text = []
	for name in (sys.argv[2:] or MODELS):
		meshes, z, limbs = build(name); atdm.write(os.path.join(out, name + '.atdm'), meshes); text.append(tables(name, meshes, z, limbs))
		print(name, [sum(len(m.lods[l].idx) for m in meshes) for l in range(3)], np.vstack([m.lods[0].pos + ([(0, 0, 0)] * 2 + limbs)[m.pivot] for m in meshes]).min(0).round(), np.vstack([m.lods[0].pos + ([(0, 0, 0)] * 2 + limbs)[m.pivot] for m in meshes]).max(0).round(), 'body z', z)
	if len(sys.argv) == 2: open(os.path.join(out, 'tables.inl'), 'w', newline='\n').write('\n'.join(text))
