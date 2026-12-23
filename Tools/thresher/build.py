"""python Tools/thresher/build.py <outDir> [--game]
Preview models for a tower to replace the Sawfish (same pivots, so the same animation code and stats): a blue surgeonfish (its
scalpel spines cut), a thresher shark (its scythe tail whips) and a barracuda (its fangs tear). Each sits on the Sawfish's own
stone base (pivot 0 of Content/ATDModels/Sawfish.atdm) and gets archerfish-style eyes (Tools/atdm_tweaks/eyes_detail).
Writes <outDir>/<Name>.atdm in the Sawfish's pivot layout: 1 Anim (body), 3 Blade, 4/5 the pectoral fins (Tentacle), 6 Tail.
With --game it writes Thresher, ThresherRipper and ThresherSweeper.atdm, each on its old sawfish base from bases/ (copy them into
Content/ATDModels)."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'atdm_tweaks')); sys.path.insert(0, os.path.join(HERE, '..', 'atdm_tweaks', 'eyes_detail'))
from geom import *
import atdm
from eyes import build_eye, eye_mesh
from humpback_eyes import ray_hit
from detail import run as detail

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
# the Sawfish's pivots in the Anim pivot's space (TDModelData tables; Anim sits at (0,0,16) on the root)
DZ = -3.0	# every part sits this much lower than built, nearer the base
PIVOTS = {1: (0, 0, 0), 3: (32, 0, 10), 4: (6, -15, 7), 5: (6, 15, 7), 6: (-42, 0, 26)}


def lerpc(a, b, t):
	t = np.clip(np.asarray(t, float), 0, 1)[..., None]
	return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def sstep(e0, e1, x):
	t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def grain(P, amt=0.08, f=0.9, seed=0.0):
	return 1.0 + amt * fbm(P * f + seed, 2)


def mirror_y(pc):
	q = pc.moved(np.diag([1, -1, 1])); q.I = q.I[:, ::-1].copy(); return q


def solid(c):
	return lambda P, *a: np.zeros((len(P), 3)) + np.asarray(c, float)


# ======================================================================= barracuda
def barracuda(q):
	out = {1: [], 3: [], 4: [], 5: [], 6: []}
	X0, X1, CZ = -44.0, 50.0, 14.0
	def prof(x):
		if x >= -2:
			d = (x + 2) / 52.0; h = 9.0 * max(0.0, 1 - d ** 2.2) ** 0.55 + 0.4; w = 7.2 * max(0.0, 1 - d ** 2.0) ** 0.6 + 0.3
		else:
			d = (-2 - x) / 46.0; h = 9.0 * max(0.0, 1 - d ** 2.4) ** 0.7 + 2.6 * d; w = 7.2 * max(0.0, 1 - d ** 2.4) ** 0.7 + 1.8 * d
		cz = CZ + (1.2 * sstep(20, 50, x) if x > 20 else 0.0)
		return 0.0, cz, w, h, 2.3
	def body_col(P):
		zr = (P[:, 2] - CZ) / 9.0
		back = np.array([52, 68, 82.0]); flank = np.array([182, 194, 200.0]); belly = np.array([236, 238, 236.0])
		c = lerpc(flank, back, sstep(0.15, 0.75, zr))
		c = lerpc(c, belly, sstep(-0.1, -0.6, zr))
		# dark slanted bars on the upper flank, from behind the head to the tail
		wob = 0.25 * fbm(P * 0.3 + 9, 2)
		bars = sstep(0.35, 0.75, np.sin((P[:, 0] + P[:, 2] * 0.7) * 0.55 + wob * 3))
		zone = sstep(-0.15, 0.05, zr) * sstep(0.95, 0.7, zr) * sstep(28, 22, P[:, 0]) * sstep(-42, -36, P[:, 0])
		c = c * (1 - 0.42 * bars * zone)[:, None]
		# a few black spots low on the rear flank
		spots = sstep(0.55, 0.68, noise(P * 0.5 + 3.3)) * sstep(0.05, -0.1, zr) * sstep(-0.65, -0.5, zr) * sstep(-2, -8, P[:, 0])
		c = lerpc(c, [30, 32, 36], spots)
		# silver sheen
		c *= grain(P, 0.06, 1.3)[:, None]
		# mouth line
		mouth = (P[:, 0] > 34) & (np.abs(P[:, 2] - (CZ - 1.2 + 0.03 * (P[:, 0] - 34))) < 0.45)
		c[mouth] = [40, 20, 22]
		return c
	xs = np.concatenate([np.linspace(-40, 46, int(96 * q)), np.linspace(46.5, X1, max(3, int(8 * q)))])
	body = loft(xs, prof, max(10, int(44 * q)), body_col).relief(0.18, 0.9, 1.0)
	out[1].append(body)
	# lower jaw: juts past the snout, on the Blade pivot (it snaps sideways when it strikes)
	def jaw(x):
		d = (x - 30) / 26.0; return 0.0, CZ - 2.6 + 1.0 * d, 3.6 * (1 - d ** 2) ** 0.5 + 0.2, 1.7 * (1 - d ** 1.6) ** 0.5 + 0.2, 2.2
	jx = np.linspace(30, 55.5, int(30 * q) + 4)
	out[3].append(loft(jx, jaw, max(8, int(24 * q)), lambda P: lerpc([220, 222, 222], [120, 128, 132], sstep(CZ - 2.5, CZ - 1, P[:, 2])) * grain(P, 0.05, 2)[:, None]))
	# fangs: long ones at the front of both jaws, short ones behind
	teeth = []
	for k, x in enumerate(np.linspace(36, 51, 9)):
		for s in (-1, 1):
			wy = 3.1 * (1 - ((x - 30) / 26) ** 2) ** 0.5
			ln = 2.8 if k in (7, 8) else 1.4 + 0.15 * k
			teeth.append((3, cone((x, s * wy * 0.8, CZ - 1.2), (x + 0.3, s * wy * 0.75, CZ - 1.2 + ln), 0.42, max(5, int(8 * q)), solid([246, 244, 236]))))
			teeth.append((1, cone((x - 0.6, s * (prof(x)[2] * 0.82), CZ - 0.6), (x - 0.3, s * prof(x)[2] * 0.8, CZ - 0.6 - ln * 0.9), 0.4, max(5, int(8 * q)), solid([246, 244, 236]))))
	for p, t in teeth: out[p].append(t)
	# fins
	def fcol(base, edge):
		return lambda P, uv: lerpc(base, edge, sstep(0.55, 1.0, uv[:, 1])) * (0.92 + 0.1 * (np.cos(uv[:, 0] * 60) > 0))[:, None]
	dark = [58, 70, 80]; edgec = [24, 30, 36]
	nu, nv = max(8, int(28 * q)), max(4, int(10 * q))
	top = lambda x: CZ + prof(x)[3] - 0.6
	bot = lambda x: CZ - prof(x)[3] + 0.6
	# first dorsal: spiny, swept back
	out[1].append(fin([(x, 0, top(x)) for x in np.linspace(-6, 8, 6)], [(-8, 0, top(-6) + 0.5), (-6, 0, top(-4) + 6), (-1, 0, top(0) + 8.5), (4, 0, top(4) + 7), (9, 0, top(8) + 0.4), (8.5, 0, top(8))],
		nu, nv, 0.9, fcol(dark, edgec), ray_n=5, ray_depth=0.25))
	out[1].append(fin([(x, 0, top(x)) for x in np.linspace(-32, -24, 5)], [(-34, 0, top(-32) + 0.3), (-31, 0, top(-31) + 6), (-27, 0, top(-27) + 4.5), (-24, 0, top(-24))],
		nu, nv, 0.8, fcol(dark, edgec)))
	out[1].append(fin([(x, 0, bot(x)) for x in np.linspace(-33, -25, 5)], [(-35, 0, bot(-33) - 0.3), (-32, 0, bot(-32) - 5.5), (-28, 0, bot(-28) - 4), (-25, 0, bot(-25))],
		nu, nv, 0.8, fcol([200, 206, 208], [120, 130, 136])))
	for s in (-1, 1):
		out[1].append(fin([(x, s * prof(x)[2] * 0.55, bot(x) + 1.2) for x in np.linspace(-6, -1, 4)], [(-7, s * 3, bot(-6) - 0.3), (-6, s * 5, bot(-5) - 3.5), (-2, s * 4, bot(-2) - 2.5), (-1, s * 2.5, bot(-1) + 0.6)],
			nu // 2 + 2, nv, 0.6, fcol([210, 214, 214], [150, 156, 160])))
	# pectoral fins on the Tentacle pivots
	for piv, s in ((4, -1), (5, 1)):
		r0 = [(x, s * (prof(x)[2] * 0.9), CZ - 3.2) for x in np.linspace(19, 24, 4)]
		e0 = [(17, s * 7.5, CZ - 3.8), (13, s * 11.5, CZ - 5.5), (15, s * 12.5, CZ - 6.4), (21, s * 9, CZ - 4.6), (24.5, s * 7.2, CZ - 3.3)]
		out[piv].append(fin(r0, e0, nu // 2 + 2, nv, 0.6, fcol([170, 180, 184], [90, 100, 108])))
	# tail: peduncle and a deeply forked caudal fin, on the Tail pivot
	out[6].append(loft(np.linspace(-46, -38, max(4, int(10 * q))), lambda x: (0.0, CZ, 2.0 + 0.04 * (x + 46), 2.8 + 0.05 * (x + 46), 2.3), max(10, int(32 * q)), body_col).relief(0.12, 0.9, 2.0))
	tc = lambda P, uv: lerpc([70, 84, 96], [28, 34, 40], sstep(0.6, 1.0, uv[:, 1])) * (0.92 + 0.12 * (np.cos(uv[:, 0] * 80) > 0))[:, None]
	out[6].append(fin([(-45, 0, CZ + z) for z in np.linspace(-2.4, 2.4, 6)],
		[(-50, 0, CZ - 2.5), (-59, 0, CZ - 9.5), (-64, 0, CZ - 13), (-58.5, 0, CZ - 6), (-55, 0, CZ), (-58.5, 0, CZ + 6), (-64, 0, CZ + 13), (-59, 0, CZ + 9.5), (-50, 0, CZ + 2.5)],
		max(10, int(36 * q)), nv, 1.0, tc, ray_n=8, ray_depth=0.2))
	eye = dict(x=33.0, z=CZ + 2.6, r=3.0, iris=0xd8c070)
	return out, body, eye


# ======================================================================= thresher shark
def mouth(body, prof, form, q):
	"""Carves the shark's mouth into the body loft and returns its teeth. The mouth line runs round the underside of the head:
	at angle th (0 under the chin, +-90 on the flanks) it sits at x = MX - SWEEP * (th / THC) ** 1.7, and ends at the corners
	(th = +-THC) a little behind and below the eye."""
	MX, SWEEP, THC = 38.5, 9.0, 58.0
	P = body.P; N = body.normals()
	cz = np.array([prof(x)[1] for x in P[:, 0]])
	th = np.degrees(np.arctan2(P[:, 1], -(P[:, 2] - cz)))
	at = np.abs(th) / THC
	xm = MX - SWEEP * np.clip(at, 0, 1) ** 1.7
	hw = (1.35 if form == 1 else 1.15) * (0.95 * (1 - np.clip(at, 0, 1) ** 2) ** 0.5 + 0.15)	# gape half width along x
	u = (P[:, 0] - xm) / hw	# -1 at the lower jaw's lip, +1 at the upper jaw's
	inside = (np.abs(u) < 1) & (at < 1) & (P[:, 0] > 26)
	depth = (1.6 if form == 1 else 1.2) * (1 - u ** 2) * (1 - at ** 4)
	P[inside] -= N[inside] * depth[inside, None]
	gum = np.array([196, 96, 108.0]); throat = np.array([70, 20, 28.0])
	body.C[inside] = lerpc(throat, gum, sstep(0.45, 0.95, np.abs(u[inside])))
	# a dark lip line just outside the gape
	lip = (np.abs(u) >= 1) & (np.abs(u) < 1.5) & (at < 1.06) & (P[:, 0] > 26)
	body.C[lip] *= 0.6
	# teeth on both jaws, pointing across the gape: upper ones down and back, lower ones up and forward
	teeth = []
	n = (15, 19, 15)[form]; L = (1.1, 1.7, 1.1)[form]; r = (0.38, 0.5, 0.38)[form]
	for jaw in (1, -1):
		for t in np.linspace(-0.9, 0.9, n if jaw == 1 else n - 2):
			sel = np.abs(th - t * THC) < 4.0
			sel &= np.abs(u - jaw * 0.92) < 0.3
			if not sel.any():
				continue
			k = np.where(sel)[0]; k = k[np.argmin(np.abs(u[k] - jaw * 0.92))]
			base = P[k] - N[k] * 0.15
			if jaw == 1:	# upper teeth hang down out of the gape, raked a little back
				tip = base + N[k] * 0.85 * L + np.array([-0.3, 0, 0]) * L
			else:		# lower teeth are short and lean up into the gape
				tip = base + np.array([0.55, 0, 0]) * L + N[k] * 0.1 * L
			teeth.append(cone(base, tip, r * (1 - 0.3 * abs(t)), max(5, int(7 * q)), solid([246, 242, 230])))
	return teeth



GILLS = np.linspace(21, 29, 5)


def gills(body, CZ):
	"""Cuts the five gill slits into the body: narrow grooves leaning back toward the top, each with a slightly raised
	trailing flap, so they catch the light instead of being painted lines"""
	P = body.P; N = body.normals()
	for gx in GILLS:
		sd = P[:, 0] - gx + 0.25 * (P[:, 2] - CZ)
		on = sstep(5.2, 4.2, np.abs(P[:, 2] - CZ + 1)) * (np.abs(P[:, 1]) > 4)
		P -= N * (0.45 * sstep(0.55, 0.1, np.abs(sd)) * on)[:, None]
		P += N * (0.14 * sstep(0.45, 0.7, -sd) * sstep(1.4, 0.9, -sd) * on)[:, None]


def thresher(q, form=0):
	"""form 0: the Thresher Shark tower; 1: Ripper (a scarred, bronze, bigger-toothed brute); 2: Sweeper (steel grey, white-tipped fins, an even longer scythe)"""
	out = {1: [], 3: [], 4: [], 5: [], 6: []}
	CZ = 15.0
	TAIL = (1.0, 1.0, 1.18)[form]
	def prof(x):
		if x >= 6:
			# a pointed, conical snout: full depth behind the head, tapering to a point that rides up over the mouth
			d = min(1.0, (x - 6) / 42.0)
			h = 11.75 * max(0.0, 1 - d ** 2) ** 0.5 * (1 - d * d) ** 0.35 + 0.25; w = 10.75 * max(0.0, 1 - d ** 2) ** 0.5 * (1 - d * d) ** 0.3 + 0.25	# 0.25 + 11.75 = the 12 behind x 6: no step	# (1 - d^2) keeps the join at x 6 free of a crease
			cz = CZ + 3.2 * d ** 2.2
		else:
			# (powers of d^2 on both sides of x 6, so the widest point is smooth, with no ring around the body)
			d = (6 - x) / 50.0; h = 12.0 * max(0.0, 1 - d ** 2) ** 0.9 + 3.0 * d * d; w = 11.0 * max(0.0, 1 - d ** 2) ** 0.9 + 2.4 * d * d
			cz = CZ + 1.0 * d * d
		return 0.0, cz, w, h, 2.15
	top_c = np.array([(92, 96, 122.0), (118, 90, 76.0), (110, 118, 126.0)][form]); belly_c = np.array([238, 236, 232.0])
	tip_c = np.array([(60, 62, 80.0), (60, 34, 30.0), (246, 246, 240.0)][form])	# fin tips
	rs = np.random.RandomState(31)
	scars = [(rs.uniform(-30, 30), rs.uniform(-2, 9), rs.uniform(4, 9), rs.uniform(-0.6, 0.6), rs.choice([-1, 1])) for _ in range(9)] if form == 1 else []
	def body_col(P):
		X = P[:, 0]
		pr = np.array([prof(x) for x in np.round(X, 2)])	# (cy, cz, w, h, n) at each vertex's x
		zr = (P[:, 2] - CZ) / 12.0
		# a ragged line between the dark back and the white belly; the thresher's white reaches up in a lobe over the pectoral
		lobe = 0.32 * np.exp(-((X - 12) / 6.5) ** 2) + 0.12 * np.exp(-((X + 20) / 9.0) ** 2)
		edge = -0.15 + 0.18 * fbm(P * 0.18 + 5, 2) + lobe
		c = lerpc(belly_c, top_c, sstep(edge - 0.06, edge + 0.06, zr))
		# countershading: the back darkest along the spine, a faint blue-violet sheen on the upper flank
		c = c * (1 - 0.16 * sstep(0.45, 1.0, zr))[:, None] * (1 + np.outer(0.06 * sstep(0.0, 0.5, zr) * (1 - sstep(0.5, 0.9, zr)), [-0.4, 0.0, 1.0]))
		c *= grain(P, 0.07, 0.8)[:, None] * grain(P, 0.035, 3.0, 4.0)[:, None]
		dark = sstep(edge + 0.02, edge + 0.25, zr)
		# fine darker freckles on the back
		c *= (1 - 0.16 * sstep(0.64, 0.74, noise(P * 1.3 + 11)) * dark)[:, None]
		# the lateral line, a fine pale seam from behind the gills to the tail
		lz = pr[:, 1] + 0.36 * pr[:, 3] + 0.25 * np.sin(X * 0.35)
		ll = sstep(0.45, 0.1, np.abs(P[:, 2] - lz)) * sstep(-42, -36, X) * sstep(20, 16, X)
		c = lerpc(c, c * 1.3 + 14, ll * 0.5)
		# sensory pores freckling the snout, and the two nostrils under it
		c *= (1 - 0.45 * sstep(0.68, 0.76, noise(P * 2.6 + 7)) * sstep(31, 36, X))[:, None]
		for sy in (-1, 1):
			nos = ((X - 42.5) / 1.3) ** 2 + ((P[:, 1] - sy * 2.7) / 0.5) ** 2
			c = lerpc(c, [44, 34, 40], sstep(1.0, 0.6, nos) * (P[:, 2] < pr[:, 1]))
		# old scars: pale raked lines, in sets of three like claw marks
		for sx, sz, ln, ang, side in scars:
			d = np.array([np.cos(ang), np.sin(ang)])
			for k in (-1, 0, 1):
				rel = np.stack([P[:, 0] - sx, P[:, 2] - CZ - sz - k * 1.3], 1)
				along = rel @ d; across = np.abs(rel @ np.array([-d[1], d[0]]))
				on = (np.abs(along) < ln * 0.5) & (P[:, 1] * side > 0)
				w = sstep(0.55, 0.15, across) * sstep(ln * 0.5, ln * 0.3, np.abs(along)) * on
				c = lerpc(c, [214, 196, 184], w * 0.85)
		# gill slits
		for gx in GILLS:
			sd = P[:, 0] - gx + 0.25 * (P[:, 2] - CZ)
			on = sstep(5.2, 4.2, np.abs(P[:, 2] - CZ + 1)) * (np.abs(P[:, 1]) > 4)
			c = lerpc(c, [(46, 40, 52), (120, 30, 34), (50, 46, 56)][form], sstep(0.5, 0.3, np.abs(sd)) * on)
			c = lerpc(c, c * 1.25 + 10, sstep(0.5, 0.75, -sd) * sstep(1.3, 0.9, -sd) * on * 0.6)	# the pale trailing rim
		return c
	# denser rings over the head, where the gills, pores and mouth need them
	xs = np.concatenate([np.linspace(-42, 17, int(66 * q), endpoint=False), np.linspace(17, 48, int(66 * q))])
	body = loft(xs, prof, max(10, int(56 * q)), body_col, cap=(False, True)).relief(0.05, 0.5, 3.0)	# shark skin: smooth, only a faint unevenness
	gills(body, CZ)
	out[1].append(body)
	nu, nv = max(8, int(28 * q)), max(4, int(10 * q))
	top = lambda x: prof(x)[1] + prof(x)[3] - 0.7
	bot = lambda x: prof(x)[1] - prof(x)[3] + 0.7
	def fc(P, uv, rays=14):
		# the fin's colour toward a darker (Sweeper: white) tip, faint rays, and a dark thin trailing margin
		c = lerpc(top_c * 1.02, tip_c, sstep(0.5, 1.0, uv[:, 1]) * (0.85 if form == 2 else 0.6)) * grain(P, 0.05, 1.2)[:, None]
		c *= (1 - 0.07 * np.abs(np.cos(uv[:, 0] * np.pi * rays)) ** 6 * (1 - uv[:, 1]))[:, None]
		margin = sstep(0.22, 0.02, uv[:, 0]) * sstep(0.25, 0.7, uv[:, 1])
		return lerpc(c, c * 0.62, margin * (0.0 if form == 2 else 0.8))
	out[1].append(fin([(x, 0, top(x)) for x in np.linspace(-6, 12, 7)], [(-10, 0, top(-6) + 0.6), (-8, 0, top(-6) + 7), (-4, 0, top(-2) + 13 * (1.2 if form == 1 else 1)), (-1, 0, top(2) + 12.5 * (1.2 if form == 1 else 1)), (4, 0, top(6) + 6), (12, 0, top(12) + 0.3)],
		nu, nv, 1.6, fc, bulge=0.4, ray_n=7, ray_depth=0.05, smooth=True))
	out[1].append(fin([(x, 0, top(x)) for x in np.linspace(-33, -29, 4)], [(-35, 0, top(-33) + 0.3), (-34, 0, top(-33) + 2.5), (-31, 0, top(-30) + 2.2), (-29, 0, top(-29))], nu // 2 + 2, nv, 0.7, fc, smooth=True))
	for s in (-1, 1):
		out[1].append(fin([(x, s * prof(x)[2] * 0.6, bot(x) + 1.5) for x in np.linspace(-26, -21, 4)], [(-28, s * 3, bot(-26) - 0.2), (-27, s * 5, bot(-25) - 3.5), (-23, s * 5, bot(-23) - 2.5), (-21, s * 3, bot(-21) + 0.8)],
			nu // 2 + 2, nv, 0.8, fc, smooth=True))
	# long scythe pectorals on the Tentacle pivots
	for piv, s in ((4, -1), (5, 1)):
		r0 = [(x, s * prof(x)[2] * 0.8, CZ - 6) for x in np.linspace(14, 22, 5)]
		e0 = [(12, s * 9, CZ - 7), (4, s * 18, CZ - 10), (-2, s * 26, CZ - 13), (2, s * 24, CZ - 12), (12, s * 16, CZ - 9), (20, s * 10, CZ - 7), (22.5, s * 8, CZ - 6.2)]
		out[piv].append(fin(r0, e0, nu, nv, 1.2, fc, bulge=-0.6, ray_n=9, ray_depth=0.05, smooth=True))
	# tail: peduncle, a small lower lobe and the long scythe of the upper lobe, all on the Tail pivot
	# the tail joint is a ball: the body ends at the Tail pivot (x -42) and a spheroid there turns in place inside it, so the
	# body never shows a gap or a step as the tail swings; the peduncle runs back from the ball's centre
	JX = -42.0
	_, jz, jw, jh, jn = prof(JX)
	# the peduncle narrows on from the body's taper and closes in a rounded point, out of which the scythe and the lower lobe grow
	pt = lambda x: (1 - 0.06 * (JX - x)) * (1 - ((JX - x) / 11.0) ** 6) ** 0.5
	pw = lambda x: (0.0, jz + 0.08 * (JX - x), jw * max(0.05, pt(x)), jh * max(0.05, pt(x)), 2.2)
	out[6].append(loft(np.linspace(JX - 11, JX, max(4, int(16 * q))), pw, max(10, int(48 * q)), body_col, cap=(True, False)).relief(0.05, 0.5, 3.0))	# the body's relief, so the two match at the joint
	bx = JX + jw * np.sin(np.linspace(-np.pi / 2, np.pi / 2, max(6, int(16 * q))))
	out[6].append(loft(bx, lambda x: (0.0, jz, jw * 0.97 * max(0.02, 1 - ((x - JX) / jw) ** 2) ** 0.5, jh * 0.97 * max(0.02, 1 - ((x - JX) / jw) ** 2) ** 0.5, 2.0), max(10, int(32 * q)), body_col))
	path = np.array([(-46, 0, CZ + 1.0), (-55, 0, CZ + 5.5), (-64, 0, CZ + 13), (-71, 0, CZ + 21), (-76, 0, CZ + 30), (-79, 0, CZ + 39), (-80, 0, CZ + 46)])
	path = path[:1] + (path - path[:1]) * TAIL
	if form == 2:	# the tip curls forward like a sickle
		path[-2:] += [(3, 0, 0), (9, 0, -1)]
	t = np.linspace(0, 1, len(path))
	ii = np.linspace(0, len(path) - 1, max(8, int(40 * q)))
	pts = np.array([np.interp(ii, np.arange(len(path)), path[:, k]) for k in range(3)]).T
	pts = np.array([np.convolve(np.pad(pts[:, k], 2, mode='edge'), np.ones(5) / 5, 'valid') for k in range(3)]).T
	rr = 2.9 * (1 - np.linspace(0, 1, len(pts)) ** 1.3) + 0.15	# starts inside the peduncle, so no knob where the scythe leaves it
	tip_w = 0.9 if form == 2 else (0.5 if form == 1 else 0.3)
	out[6].append(sweep(pts, rr, max(8, int(20 * q)), lambda P: lerpc(lerpc(top_c, top_c * 0.65, sstep(CZ + 10, CZ + 44, P[:, 2])), tip_c, sstep(CZ + 38 * TAIL, CZ + 46 * TAIL, P[:, 2]) * tip_w) * grain(P, 0.05, 1)[:, None], flat=0.35))
	# the scythe's trailing membrane
	edge = pts + np.array([-1, 0, -1]) * (np.sin(np.linspace(0, np.pi, len(pts))) * 4.5)[:, None] * np.array([0.4, 0, 1.0])
	out[6].append(fin(pts[:, :] + [0, 0, -0.5], edge, max(10, int(40 * q)), max(3, nv // 2), 0.6, lambda P, uv: lerpc(top_c * 0.9, top_c * 0.55, uv[:, 1])))
	out[6].append(fin([(-48, 0, CZ + z) for z in np.linspace(-1, 2, 4)], [(-50, 0, CZ - 1.5), (-55, 0, CZ - 6), (-58, 0, CZ - 9), (-54, 0, CZ - 4), (-50, 0, CZ + 1)], nu // 2 + 2, nv, 0.8, fc, smooth=True))
	# a small anal fin under the peduncle
	out[6].append(fin([(x, 0, jz - jh * pt(x) * 0.9 + 0.6) for x in np.linspace(-47, -44, 4)], [(-48.5, 0, jz - jh * pt(-47) + 0.4), (-48, 0, jz - jh * pt(-47) - 2.2), (-45.5, 0, jz - jh * pt(-45) - 2.0), (-44, 0, jz - jh * pt(-44) + 0.6)],
		nu // 2 + 2, nv, 0.6, fc, smooth=True))
	# the mouth: a crescent under the overhanging snout whose corners sweep back and down the sides, cut into the head,
	# lined with gums and rows of triangular teeth (more and bigger on the Ripper)
	for pc in mouth(body, prof, form, q):
		out[1].append(pc)
	eye = dict(x=34.0, z=CZ + 2.6, r=2.6, iris=0x2a2a30)
	return out, body, eye


# ======================================================================= surgeonfish
def surgeonfish(q):
	out = {1: [], 3: [], 4: [], 5: [], 6: []}
	CZ = 24.0
	blue = np.array([30, 78, 205.0]); deep = np.array([18, 40, 120.0]); black = np.array([14, 16, 26.0]); yellow = np.array([252, 206, 30.0])
	def prof(x):
		if x >= 2:
			d = (x - 2) / 28.0; h = 19.0 * max(0.0, 1 - d ** 2.6) ** 0.55 + 0.6; cz = CZ - 2.5 * d ** 1.5
		else:
			d = (2 - x) / 36.0; h = 19.0 * max(0.0, 1 - d ** 1.9) ** 0.75 + 3.2 * d; cz = CZ
		w = 5.6 * max(0.0, 1 - ((x + 2) / 34.0) ** 2) ** 0.5 + 0.9
		return 0.0, cz, w, h, 2.0
	def body_col(P):
		c = np.zeros((len(P), 3)) + blue
		c *= (0.85 + 0.25 * sstep(-10, 14, P[:, 2] - CZ))[:, None]
		# the black "palette" mark: from the eye back along the upper body, with a loop down to the tail
		x, z = P[:, 0], P[:, 2] - CZ
		lower = 2 + 0.12 * (x - 20) - 4 * np.exp(-((x + 8) / 10) ** 2); upper = 12 - 0.18 * np.abs(x + 4)
		band = sstep(-0.7, 0.7, z - lower) * sstep(-0.7, 0.7, upper - z) * sstep(-31, -28, x) * sstep(25, 22, x)
		hole = sstep(1.2, 0.8, ((x + 6) / 9) ** 2 + ((z - 7.5) / 3.6) ** 2)
		ring = np.sqrt(((x + 22) / 9) ** 2 + ((z + 1) / 8) ** 2)
		loop = sstep(0.42, 0.26, np.abs(ring - 1)) * sstep(-12, -16, x)
		c = lerpc(c, black, np.maximum(band * (1 - hole), loop))
		c *= grain(P, 0.08, 1.4)[:, None]
		return c
	xs = np.linspace(-34, 30, int(90 * q))
	body = loft(xs, prof, max(10, int(48 * q)), body_col).relief(0.12, 1.0, 5.0)
	out[1].append(body)
	nu, nv = max(8, int(34 * q)), max(4, int(10 * q))
	top = lambda x: prof(x)[1] + prof(x)[3] - 0.8
	bot = lambda x: prof(x)[1] - prof(x)[3] + 0.8
	fc = lambda P, uv: lerpc(blue * 0.9, black, sstep(0.72, 0.95, uv[:, 1])) * (0.9 + 0.12 * (np.cos(uv[:, 0] * 90) > 0))[:, None]
	dx = np.linspace(-30, 20, 12)
	out[1].append(fin([(x, 0, top(x)) for x in dx], [(x - 3, 0, top(x) + 5.5 * np.sin(np.pi * min(1, (x + 31) / 50)) ** 0.4 + 0.3) for x in dx], nu, nv, 1.0, fc, ray_n=12, ray_depth=0.15))
	ax = np.linspace(-29, 4, 9)
	out[1].append(fin([(x, 0, bot(x)) for x in ax], [(x - 3, 0, bot(x) - 4.8 * np.sin(np.pi * min(1, (x + 30) / 35)) ** 0.4 - 0.3) for x in ax], nu, nv, 1.0, fc, ray_n=9, ray_depth=0.15))
	for piv, s in ((4, -1), (5, 1)):
		r0 = [(x, s * prof(x)[2] * 0.95, CZ - 3 + (x - 12) * 0.3) for x in np.linspace(10, 14, 4)]
		e0 = [(9, s * 7, CZ - 4), (3, s * 10, CZ - 6), (1, s * 10.5, CZ - 5), (5, s * 9.5, CZ - 2), (13, s * 7, CZ - 1.2)]
		out[piv].append(fin(r0, e0, nu // 2 + 2, nv, 0.6, lambda P, uv: lerpc([90, 150, 240], [250, 214, 60], sstep(0.4, 1.0, uv[:, 1]))))
	# tail: peduncle with the scalpel spines, and a yellow lunate caudal fin edged black, on the Tail pivot
	out[6].append(loft(np.linspace(-40, -30, max(4, int(12 * q))), lambda x: (0.0, CZ, 1.6 + 0.08 * (x + 40), 3.6 + 0.12 * (x + 40), 2.2), max(10, int(32 * q)),
		lambda P: (np.zeros((len(P), 3)) + yellow * 0.92) * grain(P, 0.06, 1.5)[:, None]).relief(0.08, 1.0, 6.0))
	for s in (-1, 1):
		# the scalpel: a forward-pointing blade in a black socket
		out[6].append(loft(np.linspace(-37, -33, 6), lambda x: (s * 2.1, CZ + 0.4, 0.5, 1.0, 2.0), 12, solid(black)))
		out[6].append(cone((-37.2, s * 2.3, CZ + 0.4), (-31.2, s * 2.9, CZ + 0.8), 0.85, max(6, int(10 * q)), solid([255, 228, 90])))
	tc = lambda P, uv: lerpc(yellow, black, sstep(0.82, 0.97, uv[:, 1]) + sstep(0.86, 1.0, np.abs(uv[:, 0] - 0.5) * 2)) * (0.92 + 0.1 * (np.cos(uv[:, 0] * 70) > 0))[:, None]
	out[6].append(fin([(-39, 0, CZ + z) for z in np.linspace(-3.2, 3.2, 7)],
		[(-42, 0, CZ - 3.5), (-48, 0, CZ - 9), (-52, 0, CZ - 13.5), (-49, 0, CZ - 6), (-48, 0, CZ), (-49, 0, CZ + 6), (-52, 0, CZ + 13.5), (-48, 0, CZ + 9), (-42, 0, CZ + 3.5)],
		max(10, int(36 * q)), nv, 1.0, tc, ray_n=10, ray_depth=0.18))
	# the small pursed mouth
	out[1].append(loft(np.linspace(28.5, 31.5, 5), lambda x: (0.0, CZ - 3.6, 1.6 * (1 - ((x - 28.5) / 3.2) ** 4) ** 0.5 + 0.1, 1.2 * (1 - ((x - 28.5) / 3.2) ** 4) ** 0.5 + 0.1, 2.0), 16, solid([28, 36, 90])))
	eye = dict(x=21.0, z=CZ + 4.5, r=3.0, iris=0x18181c)
	return out, body, eye


def strip_spike(m):
	"""Drops the sawfish base's long pale blades (shed saw teeth): the one along +x (16 to 44) pokes out past the shark's
	snout like a horn from most views, and the rest only made sense next to a sawfish"""
	from comps import comps
	for L in m.lods:
		k, lab = comps(L); drop = np.zeros(len(L.pos), bool)
		for c in range(k):
			sel = lab == c; P = L.pos[sel]; e = np.sort(P.max(0) - P.min(0))
			col = L.col[sel, :3].astype(float).mean(0)
			if e[2] > 12 and (e[2] > 2.4 * e[1] or e[0] < 1.5) and col.mean() > 150 and col[0] >= col[1]:	# pale bone-coloured blades (long, or flat on the sand), not the pale green weed
				drop |= sel
		keep = ~drop[L.idx].any(1)
		L.idx = L.idx[keep]
	return m


FORMS = {'Thresher': 0, 'ThresherRipper': 1, 'ThresherSweeper': 2}	# the thresher shark in each of its tower's model slots
CREATURES = {'SawfishPreviewSurgeon': surgeonfish, 'SawfishPreviewThresher': thresher, 'SawfishPreviewBarracuda': barracuda}


# ======================================================================= the thresher's base dressing
def rot(yaw=0.0, tilt=0.0):
	"""Rotation: tilt about x, then yaw about z (radians)"""
	cy, sy, ct, st = np.cos(yaw), np.sin(yaw), np.cos(tilt), np.sin(tilt)
	return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])


def rock(c, r, yaw, seed, q):
	"""A lumpy stone, grey with green moss on its top"""
	def prof(x):
		d = x / r[0]; k = max(0.0, 1 - d * d) ** 0.5
		return 0.0, 0.0, r[1] * k + 0.02, r[2] * k + 0.02, 2.2
	pc = loft(np.linspace(-r[0], r[0], max(6, int(18 * q))), prof, max(8, int(22 * q)), lambda P: np.zeros((len(P), 3)))
	pc.relief(min(r) * 0.16, 0.45, seed)
	pc = pc.moved(rot(yaw), c)
	def col(P):
		up = (P[:, 2] - c[2]) / r[2]
		g = lerpc([176, 176, 168], [132, 136, 136], 0.5 + 0.5 * fbm(P * 0.5 + seed, 2))
		moss = sstep(0.1, 0.45, up + 0.3 * fbm(P * 0.6 + seed + 3, 2)) * sstep(0.35, 0.5, noise(P * 0.45 + seed + 9))
		return lerpc(g, lerpc([58, 150, 52], [120, 190, 70], noise(P * 1.5 + seed)), moss) * grain(P, 0.08, 2.0)[:, None]
	pc.C = col(pc.P); return pc


def coral(c, seed, q, ca, cb, size=1.0):
	"""A branching coral: tubes that fork twice, darker at the base and pale at the tips"""
	rs = np.random.RandomState(seed); out = []
	def branch(p, d, L, r, depth):
		pts = [np.array(p, float)]; dd = np.array(d, float)
		for k in range(4):
			dd = dd + rs.normal(0, 0.25, 3); dd[2] = abs(dd[2]) + 0.3; dd /= np.linalg.norm(dd)
			pts.append(pts[-1] + dd * L / 4)
		path = spline(np.array(pts), max(4, int(10 * q)))
		col = lambda P: lerpc(ca, cb, sstep(c[2], c[2] + 13 * size, P[:, 2])) * grain(P, 0.08, 1.5, seed)[:, None]
		out.append(sweep(path, np.linspace(r, r * 0.65, len(path)), max(5, int(9 * q)), col))
		if depth < 2:
			for k in range(2 + (depth == 0)):
				nd = dd + rs.normal(0, 0.7, 3); nd[2] = abs(nd[2]) + 0.2
				branch(path[int(len(path) * rs.uniform(0.5, 0.9))], nd / np.linalg.norm(nd), L * 0.68, r * 0.62, depth + 1)
	branch(c, (0, 0, 1), 7.0 * size, 0.9 * size, 0)
	return out


def sea_fan(c, yaw, q, ca, cb, h=11.0):
	"""A flat sea fan on a short stalk, its lattice of fine branches painted on"""
	rs = np.random.RandomState(int(h * 10))
	a = np.linspace(-1, 1, 7)
	root = [(x * 1.2, 0, 0.6) for x in np.linspace(-1, 1, 4)]
	edge = [(np.sin(t * 1.3) * h * 0.6, 0, h * (0.3 + 0.7 * np.cos(t * 1.1))) for t in a]
	pc = fin(root, edge, max(8, int(26 * q)), max(4, int(12 * q)), 0.35, lambda P, uv: lerpc(ca, cb, sstep(0.0, 1.0, uv[:, 1])), smooth=True)
	pc = pc.moved(rot(yaw), c)
	P = pc.P - c
	lat = np.abs(np.sin(P[:, 0] * 2.2 + P[:, 2] * 0.9)) * np.abs(np.sin(P[:, 0] * 2.2 - P[:, 2] * 0.9))
	pc.C = pc.C * (0.62 + 0.45 * sstep(0.08, 0.3, lat))[:, None]
	return [pc, sweep([c, c + [0, 0, 1.5]], [0.55, 0.45], max(5, int(8 * q)), lambda P: np.zeros((len(P), 3)) + np.asarray(ca) * 0.7)]


def shark_tooth(c, yaw, size, q):
	"""A shed tooth lying on the sand: a flat, ivory triangle"""
	pc = cone((0, 0, 0), (0, 0, size), size * 0.5, max(6, int(10 * q)), lambda P: np.zeros((len(P), 3)))
	pc = pc.moved(np.diag([1.0, 0.32, 1.0]))
	pc = pc.moved(rot(yaw, -1.35), c)
	pc.C = lerpc([250, 246, 232], [214, 200, 172], sstep(0, size, np.linalg.norm(pc.P - c, axis=1)))
	return pc


def kelp(c, seed, q, h=14.0):
	"""A ribbon of kelp swaying up from the sand"""
	rs = np.random.RandomState(seed)
	ph = rs.uniform(0, 6)
	pts = [np.array(c) + [1.2 * np.sin(t * 2.4 + ph), 1.2 * np.cos(t * 2.0 + ph), t * h] for t in np.linspace(0, 1, 6)]
	path = spline(np.array(pts), max(5, int(16 * q)))
	w = 0.9 * np.sin(np.linspace(0.15, np.pi * 0.9, len(path))) + 0.2
	return sweep(path, w, max(5, int(8 * q)), lambda P: lerpc([62, 92, 40], [138, 150, 60], sstep(c[2], c[2] + h, P[:, 2])) * grain(P, 0.1, 1.2, seed)[:, None], flat=0.18)


def dress_base(base, form):
	"""Extra dressing on the base (pivot 0), so it is as busy as the other towers' bases: mossy rocks, coral, a sea fan,
	kelp and shed shark teeth, set on the sand ring where nothing stands yet"""
	L = base.lods[0]
	from comps import comps
	k, lab = comps(L)
	size = np.bincount(lab)
	# props already there (stones, bones, weed, urchin, starfish): everything but the ground and the scattered pebbles
	big = np.array([np.ptp(L.pos[lab == i, :2], 0).max() > 3.5 if size[i] else False for i in range(k)])
	busy = L.pos[(size[lab] < 1200) & big[lab]]
	def ground(x, y):
		from humpback_eyes import ray_hit
		try:
			S, _ = ray_hit(L, np.array([x, y, 80.0]), np.array([0, 0, -1.0]))
		except ValueError:
			return None
		return S
	rs = np.random.RandomState(7 + form)
	spots = []
	for a in np.radians(np.arange(0, 360, 15) + 7):
		for rad in (35.0, 29.0, 23.0):
			x, y = rad * np.cos(a), rad * np.sin(a)
			if len(busy) and (np.hypot(busy[:, 0] - x, busy[:, 1] - y) < 4.5).any():
				continue
			if any(np.hypot(sx - x, sy - y) < 8 for sx, sy, _ in spots):
				continue
			S = ground(x, y)
			if S is None or S[2] > 20:
				continue
			spots.append((x, y, S[2]))
	kinds = ['rocks', 'coral', 'teeth', 'fan', 'kelp', 'rocks', 'coral2', 'teeth', 'kelp', 'fan', 'teeth', 'rocks']
	lods = []
	for q in (1.0, 0.45, 0.25):
		pcs = []
		for i, (x, y, z) in enumerate(spots[:len(kinds)]):
			k = kinds[i]; c = np.array([x, y, z - 0.3]); yaw = np.arctan2(y, x)
			if k == 'rocks':
				pcs.append(rock(c + [0, 0, 1.6], (5.0, 3.8, 3.4), yaw + 0.4, 10 + i, q))
				pcs.append(rock(c + np.array([2.8 * np.cos(yaw + 1.6), 2.8 * np.sin(yaw + 1.6), 0.8]), (2.6, 2.2, 1.8), yaw - 0.6, 20 + i, q))
				pcs.append(rock(c + np.array([-2.5 * np.cos(yaw + 0.9), -2.5 * np.sin(yaw + 0.9), 0.5]), (1.8, 1.5, 1.3), yaw + 1.2, 30 + i, q))
			elif k == 'coral':
				pcs += coral(c, 40 + i, q, [196, 72, 58], [255, 170, 140], 1.5)
			elif k == 'coral2':
				pcs += coral(c, 50 + i, q, [214, 130, 40], [255, 224, 140], 1.2)
			elif k == 'fan':
				pcs += sea_fan(c, yaw + np.pi / 2, q, [120, 40, 120], [220, 110, 200], 14.0)
			elif k == 'kelp':
				for j in range(3):
					pcs.append(kelp(c + [rs.uniform(-1.5, 1.5) if q == 1.0 else 0, 0, 0] if False else c + [1.4 * np.cos(j * 2.1), 1.4 * np.sin(j * 2.1), 0], 60 + i * 3 + j, q, 11 + 4 * j))
			elif k == 'teeth':
				for j in range(3):
					off = np.array([2.2 * np.cos(j * 2.4 + i), 2.2 * np.sin(j * 2.4 + i), 0.15])
					pcs.append(shark_tooth(c + off * 1.3, yaw + j * 1.9, 3.0 - 0.4 * j, q))
		lods.append(pcs)
	print('  base dressing:', [kinds[i] for i in range(min(len(spots), len(kinds)))])
	return make_mesh(0, lods)


def build(name, fn, base_mesh, outdir, res=LOD_RES, detail_pass=True):
	per_lod = [fn(q) for q in res]
	meshes = list(base_mesh) if isinstance(base_mesh, list) else [base_mesh]
	for piv in (1, 3, 4, 5, 6):
		lods = []
		for out, _, _ in per_lod:
			o = np.array(PIVOTS[piv], float)
			lods.append([pc.moved(t=-o + [0, 0, DZ]) for pc in out[piv]])
		if any(len(l) for l in lods):
			meshes.append(make_mesh(piv, lods))
	# eyes on the body's skin, archerfish style
	out, body, e = per_lod[0]
	L = atdm.Lod(); L.pos = body.P.astype(np.float32); L.idx = body.I.astype(np.uint32)
	eyes = []
	for s in (1, -1):
		S, N = ray_hit(L, np.array([e['x'], s * 40.0, e['z']]), np.array([0, -s, 0.0])); S = S + [0, 0, DZ]
		near = np.linalg.norm(body.P - S, axis=1) < 3.0
		eyes.append(build_eye(S, N, e['r'], body.C[near].mean(0) * 0.78, e['iris']))
	meshes.append(eye_mesh(1, eyes))
	if not detail_pass:
		atdm.write(os.path.join(outdir, name + '.atdm'), meshes)
		print(name, 'LOD0 tris', sum(len(m.lods[0].idx) for m in meshes), [sum(len(m.lods[l].idx) for m in meshes) for l in range(3)])
		return
	tmp = os.path.join(outdir, name + '.smooth.atdm'); atdm.write(tmp, meshes)
	# fine pebbly relief and colour grain on the big surfaces, like the other creature towers (eyes_detail/detail.py)
	detail(tmp, os.path.join(outdir, name + '.atdm'), 150000, skip_last=1, verbose=False)
	os.remove(tmp); meshes = atdm.read(os.path.join(outdir, name + '.atdm'))
	print(name, 'LOD0 tris', sum(len(m.lods[0].idx) for m in meshes), [sum(len(m.lods[l].idx) for m in meshes) for l in range(3)])


if __name__ == '__main__':
	outdir = sys.argv[1]; os.makedirs(outdir, exist_ok=True)
	src = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, 'bases', 'Sawfish.atdm')
	if sys.argv[2:3] == ['--game']:
		# the thresher in the game's slots, each on its own form's base: python build.py <outDir> --game
		for n, f in FORMS.items():
			base = [strip_spike(m) for m in atdm.read(os.path.join(HERE, 'bases', n.replace('Thresher', 'Sawfish') + '.atdm')) if m.pivot == 0]
			base.append(dress_base(base[0], f))
			# no pebbly detail pass (a shark's skin is smooth): the budget goes into a finer body instead
			build(n, lambda q, f=f: thresher(q, f), base, outdir, res=(2.0, 0.55, 0.3), detail_pass=False)
		sys.exit(0)
	base = [m for m in atdm.read(src) if m.pivot == 0][0]
	for n, fn in CREATURES.items():
		if len(sys.argv) > 3 and n not in sys.argv[3:]: continue
		build(n, fn, base, outdir)
