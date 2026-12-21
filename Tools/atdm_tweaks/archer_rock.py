"""Archerfish towers: a broad mossy boulder on top of the rock pile, so the fish rests on it instead of hovering over a thin post.

python Tools/atdm_tweaks/archer_rock.py <src dir> <dst dir> [Archerfish ArcherfishTwin ArcherfishDeadeye]

The fish (pivot 1) turns about the base's Z axis to aim, so the boulder is shaped from the fish's belly envelope: for each distance from
the axis, the lowest point any fish part reaches at that distance (whatever way it faces). The boulder's top follows that envelope
(a little under it, so the belly just touches), rises into a dome where no fish passes over it, and its sides flare down into the old
pile. Lumps only ever go down, never into the fish. Added to the base mesh (pivot 0) on every level, in the pile's own rock colours."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
import atdm
from comps import comps

ANIM_Z = 46.0	# the fish pivot's height over the base (TDModelData: Anim at 0,0,46 in all three)
SEGS = ((64, 14), (32, 8), (18, 5))	# (around, rings on the top) per level


def noise3(p, seed):
	"""smooth value noise on 3D points (a few sine octaves: enough for rock lumps)"""
	rng = np.random.default_rng(seed); out = np.zeros(len(p))
	for o in range(4):
		k = rng.normal(size=(6, 3)) * (0.16 * 2 ** o); ph = rng.uniform(0, 6.3, 6)
		out += sum(np.sin(p @ k[i] + ph[i]) for i in range(6)) / 6 * 0.55 ** o
	return out


def envelope(ms):
	P = np.vstack([m.lods[0].pos.astype(float) + [0, 0, ANIM_Z] for m in ms if m.pivot == 1 and len(m.lods[0].pos)])
	r = np.hypot(P[:, 0], P[:, 1])
	return lambda q: P[np.abs(r - q) < 2.0, 2].min() if (np.abs(r - q) < 2.0).any() else 999.0


def build(ms, seed):
	env = envelope(ms)
	rs = np.linspace(0, 40, 81); belly = np.array([env(q) for q in rs])
	# the top: under the belly by 0.7 where a fish passes, a low dome elsewhere; reach out to where the belly first lifts away
	clear = belly - 0.7
	top0 = min(clear[rs <= 6].min(), clear[rs <= 22].min() + 6)
	dome = top0 - 0.012 * rs ** 2
	h = np.minimum(dome, clear)
	R = 13.0
	hR = np.interp(R, rs, h)
	profile = []	# (radius, height) from the top centre out and down the side
	for q in np.linspace(0, R, 12): profile.append((q, np.interp(q, rs, h)))
	for dr, dz in ((1.6, -0.5), (3.0, -1.6), (4.3, -3.6), (5.2, -6.2), (5.5, -9.0), (5.1, -11.8), (4.0, -14.4), (2.2, -16.4), (0.5, -17.5)):
		profile.append((R + dr, hR + dz))	# a rounded boulder side, bulging and then tucked into the pile
	profile = np.array(profile)
	return profile, R, (rs, belly)


def colours(ms):
	"""the pile's rock colour: the grey (unmossed) part of the big rock pieces near the axis"""
	L = ms[0].lods[0]; k, lab = comps(L); best = []
	for c in range(k):
		v = lab == c
		if v.sum() < 300: continue
		P = L.pos[v]; ctr = (P.min(0) + P.max(0)) / 2
		if np.hypot(*ctr[:2]) < 8 and P[:, 2].max() > 30: best.append(L.col[v, :3].astype(float))
	C = np.vstack(best); grey = (np.abs(C[:, 0] - C[:, 1]) < 12) & (np.abs(C[:, 1] - C[:, 2]) < 22)
	lum = np.percentile(C[grey] @ [0.3, 0.55, 0.15], 80) * 1.12
	return lum * np.array([1.0, 0.99, 0.93]), C[grey].std(0)	# a cool grey like the pile's lit rocks


def mesh_for(profile, seg_around, rings, base_col, seed, env):
	# resample the profile: rings on the top part, the side as given
	top = profile[:12]; side = profile[12:]
	ti = np.linspace(0, 11, rings + 1); topr = np.interp(ti, np.arange(12), top[:, 0]); toph = np.interp(ti, np.arange(12), top[:, 1])
	prof = np.vstack([np.stack([topr, toph], 1), side])
	ang = np.linspace(0, 2 * np.pi, seg_around, endpoint=False)
	P = []
	for i, (q, z) in enumerate(prof):
		for a in ang:
			P.append((q * np.cos(a), q * np.sin(a), z))
	P = np.array(P)
	# lumps: radial bulges on the side, only downward dents on the top
	n = noise3(P * [1, 1, 1.3], seed); n2 = noise3(P * 2.7, seed + 7)
	q = np.hypot(P[:, 0], P[:, 1]) + 1e-9; on_top = np.arange(len(P)) < (rings + 1) * seg_around
	P[~on_top, 0] *= 1 + (0.09 * n[~on_top] + 0.03 * n2[~on_top]); P[~on_top, 1] *= 1 + (0.09 * n[~on_top] + 0.03 * n2[~on_top])
	P[on_top, 2] -= (0.5 + 0.5 * n[on_top]) * 0.9 * np.clip(q[on_top] / 6, 0.3, 1) + 0.25 * np.abs(n2[on_top])
	P[~on_top, 2] += 0.6 * n2[~on_top]
	# never into the fish, whichever way it faces
	q = np.hypot(P[:, 0], P[:, 1]); P[:, 2] = np.minimum(P[:, 2], np.interp(q, *env) - 0.6)
	I = []; m = seg_around
	for i in range(len(prof) - 1):
		for j in range(m):
			a = i * m + j; b = i * m + (j + 1) % m; c = a + m; d = b + m
			if i == 0: I.append([a, c, d])	# the centre ring is one point: a fan
			else: I += [[a, c, d], [a, d, b]]
	I = np.array(I)
	# normals
	fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
	if fn[:, 2].sum() < 0: I = I[:, [0, 2, 1]]; fn = -fn
	vn = np.zeros_like(P)
	for k in range(3): np.add.at(vn, I[:, k], fn)
	vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
	# colour: the pile's rock with light/dark lumps and moss on the upward faces
	shade = 1 + 0.16 * noise3(P * 0.9, seed + 3) + 0.06 * n2
	col = base_col[None] * shade[:, None]
	moss = np.clip((noise3(P * 0.5, seed + 11) - 0.15) * 3, 0, 1) * np.clip(vn[:, 2] * 1.6 - 0.4, 0, 1) * (P[:, 2] < profile[0, 1] - 1.5)
	col = col * (1 - moss[:, None] * 0.75) + np.array([52, 98, 42])[None] * moss[:, None] * 0.75
	return P, vn, np.clip(col, 0, 255), I


def run(src, dst, seed=5):
	ms = atdm.read(src)
	profile, R, env = build(ms, seed)
	base_col, _ = colours(ms)
	print('  boulder: top', profile[0, 1].round(1), 'radius', R, 'down to', profile[-1].round(1), 'colour', base_col.astype(int))
	m = ms[0]
	# winding: the sign the base already uses
	L0 = m.lods[0]; T = L0.pos[L0.idx].astype(float); VN = L0.nrm[L0.idx, :3].astype(float).mean(1)
	wsign = np.sign((np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * VN).sum(1).mean())
	for li, L in enumerate(m.lods):
		P, Nn, C, I = mesh_for(profile, *SEGS[min(li, 2)], base_col, seed, env)
		if wsign < 0: I = I[:, [0, 2, 1]]
		n0 = len(L.pos)
		L.pos = np.vstack([L.pos, P.astype(np.float32)])
		nn = np.zeros((len(P), 4), np.int8); nn[:, :3] = np.round(Nn * 127).astype(np.int8); L.nrm = np.vstack([L.nrm, nn])
		cc = np.zeros((len(P), 4), np.uint8); cc[:, :3] = np.round(C); L.col = np.vstack([L.col, cc])
		L.idx = np.vstack([L.idx.astype(np.int64), I + n0]).astype(np.uint32)
	atdm.write(dst, ms)


if __name__ == '__main__':
	src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
	for n in sys.argv[3:] or ['Archerfish', 'ArcherfishTwin', 'ArcherfishDeadeye']:
		print(n); run(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'))
