"""Blue-ringed Octopus: electric blue rings with dark outlines, painted flush on a cleaner yellow-tan skin.

python Tools/atdm_tweaks/blue_rings.py <src OctopusBlueRinged.atdm> <dst OctopusBlueRinged.atdm>

The old rings were low-poly glowing tori (mesh look 0.1,0.55,1 glow) half sunk in the skin, which the glow washed out to white and
grey. Each one is replaced, on every level of detail, by a decal laid on the skin (each vertex cast onto the skin along the ring's
normal, a little above it): a dark centre, a black inner line, the blue band and a black outer line, with hard edges between them.
The decal keeps the old ring's mesh (its pivot) but with three plain lit looks. The skin's own colours (the big shell pieces of
every solid mesh off the base) are pulled to one clean yellow-tan, keeping a little of their light and dark."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
import atdm
from comps import comps
from eye_seat import raycast

s2l = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
BLUE, BLACK, CENTRE = np.array([20, 128, 255]), np.array([14, 12, 20]), np.array([118, 84, 34])
SKIN = np.array([224, 182, 92])	# yellow-tan
# bands out from the centre, in old-ring radii: (inner, outer, colour index 0 blue / 1 black / 2 centre)
BANDS = [(0.0, 0.46, 2), (0.46, 0.60, 1), (0.60, 0.94, 0), (0.94, 1.10, 1)]
SIZE = 1.12	# the decals a little bigger than the old rings, to read at game zoom
LIFT = 0.22
SEGS = (32, 18, 10)


def rings_of(L):
	k, lab = comps(L); out = []
	for c in range(k):
		P = L.pos[lab == c].astype(float)
		if len(P) < 6: continue
		ctr = P.mean(0); w, V = np.linalg.eigh(np.cov((P - ctr).T))
		out.append((ctr, V[:, 0], np.linalg.norm(P - ctr, axis=1).max()))
	return out


def skin_tris(ms, pivot, li):
	T = []; N = []
	for m in ms:
		if m.pivot != pivot or not m.solid or len(m.lods) <= li or not len(m.lods[li].idx): continue
		L = m.lods[li]; T.append(L.pos[L.idx].astype(float)); N.append(L.nrm[L.idx, :3].astype(float).mean(1))
	return np.vstack(T), np.vstack(N)


def decal(T, TN, ctr, n, R, seg):
	"""vertices, normals, look per vertex, triangles of one ring decal on the skin T"""
	near = np.linalg.norm(T.mean(1) - ctr, axis=1) < 3 * R + 2; T, TN = T[near], TN[near]
	# which way is out: the skin lies under the ring
	ts, ids = raycast(T, ctr + n * 4 * R, -n)
	if not len(ts) or np.abs(ts - 4 * R).min() > 2 * R: n = -n
	ts, ids = raycast(T, ctr + n * 4 * R, -n)
	h0 = (4 * R - ts[np.argmin(np.abs(ts - 4 * R))]) if len(ts) else 0.0
	t = np.cross(n, [0, 0, 1.0]);
	if np.linalg.norm(t) < 1e-3: t = np.cross(n, [1.0, 0, 0])
	t /= np.linalg.norm(t); b = np.cross(n, t)
	ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
	P, Nn, look, I = [], [], [], []
	hcache = {}; misses = [0]

	def at(rho, a):
		key = (round(rho, 4), round(a, 5))
		if key in hcache: return hcache[key]
		d = np.cos(a) * t + np.sin(a) * b; p = ctr + d * rho * R * SIZE
		o = p + n * 4 * R; ts, ids = raycast(T, o, -n); hts = 4 * R - ts
		ok = np.abs(hts - h0) < 1.2 * R
		if ok.any():	# the outermost layer near the ring's own height (over the skin's bumps)
			j = np.where(ok)[0][np.argmax(hts[ok])]; q = o - n * ts[j]; nn = TN[ids[j]]; nn = nn / (np.linalg.norm(nn) + 1e-9)
		else:	# off the edge of a thin arm: hold the last height
			q = p + n * h0; nn = n; misses[0] += 1
		hcache[key] = (q + nn * LIFT, nn); return hcache[key]

	for (r0, r1, lk) in BANDS:
		rows = [r0, (r0 + r1) / 2, r1] if r1 - r0 > 0.25 else [r0, r1]
		base = len(P)
		for rho in rows:
			for a in ang:
				if rho == 0: q, nn = at(0.0, 0.0)
				else: q, nn = at(rho, a)
				P.append(q); Nn.append(nn); look.append(lk)
		for k in range(len(rows) - 1):
			for j in range(seg):
				a0 = base + k * seg + j; a1 = base + k * seg + (j + 1) % seg; b0 = a0 + seg; b1 = a1 + seg
				I += [[a0, b0, b1], [a0, b1, a1]]
	P, Nn, I = np.array(P), np.array(Nn), np.array(I)
	fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
	keep = np.linalg.norm(fn, axis=1) > 1e-10; I = I[keep]; fn = fn[keep]
	if (fn @ n).sum() < 0: I = I[:, [0, 2, 1]]
	# a ring that falls off the skin in many places (over a fold or a joint) is left out rather than shown torn
	if misses[0] > 0.12 * len(hcache): return None
	return P, Nn, np.array(look), I


def run(src, dst):
	ms = atdm.read(src)
	# the winding the file uses (sign of the face normal against the vertex normals), from the body
	L = ms[1].lods[0]; T = L.pos[L.idx].astype(float); VN = L.nrm[L.idx, :3].astype(float).mean(1)
	wsign = np.sign((np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * VN).sum(1).mean())
	all_rings = []
	ring_meshes = [mi for mi, m in enumerate(ms) if not m.solid and m.pivot != 0 and any(abs(lk['color'][2] - 1.0) < 1e-3 and lk['mat'] == 1 for lk in m.looks)]
	for mi in ring_meshes: all_rings += [(ms[mi].pivot, r) for r in rings_of(ms[mi].lods[0])]
	# the old rings' raised dark centres and the blotches round them would poke through the decals: take them off first
	for m in ms:
		if not m.solid or m.pivot == 0 or len(m.looks) > 1: continue
		mine = [r for p, r in all_rings if p == m.pivot]
		if not mine: continue
		for L in m.lods:
			k, lab = comps(L); cnt = np.bincount(lab, minlength=k); kill = np.zeros(len(L.pos), bool); gone = 0
			for c in range(k):
				if cnt[c] == 0 or cnt[c] >= 0.25 * cnt.max(): continue
				v = lab == c; P = L.pos[v].astype(float); cc = P.mean(0); ext = (P.max(0) - P.min(0)).max()
				for ctr, n, R in mine:
					if np.linalg.norm(cc - ctr) < 1.3 * R * SIZE and ext < 2.2 * R * SIZE:
						kill[v] = True; gone += 1; break
			keep = ~kill[L.idx].any(1); I = L.idx[keep].astype(np.int64)
			used = np.unique(I); remap = -np.ones(len(L.pos), np.int64); remap[used] = np.arange(len(used))
			L.pos, L.nrm, L.col, L.idx = L.pos[used], L.nrm[used], L.col[used], remap[I].astype(np.uint32)
		print('  pivot', m.pivot, 'took off', gone, 'small pieces under the rings (coarsest level)')
	for mi in ring_meshes:
		m = ms[mi]; rings = [r for p, r in all_rings if p == m.pivot]
		print('  mesh', mi, 'pivot', m.pivot, 'rings', len(rings))
		for li, L in enumerate(m.lods):
			T, TN = skin_tris(ms, m.pivot, li)
			Ps, Ns, Ls, Is = [], [], [], []; base = 0
			for ctr, n, R in rings:
				d = decal(T, TN, ctr, n, R, SEGS[0])
				if d is None:
					if li == 0: print('    left out the ring at', ctr.round(1))
					continue
				P, Nn, lk, I = decal(T, TN, ctr, n, R, SEGS[min(li, 2)])
				Ps.append(P); Ns.append(Nn); Ls.append(lk); Is.append(I + base); base += len(P)
			P, Nn, lk, I = np.vstack(Ps), np.vstack(Ns), np.concatenate(Ls), np.vstack(Is)
			if wsign < 0: I = I[:, [0, 2, 1]]
			L.pos = P.astype(np.float32)
			L.nrm = np.zeros((len(P), 4), np.int8); L.nrm[:, :3] = np.round(Nn / np.linalg.norm(Nn, axis=1, keepdims=True) * 127).astype(np.int8)
			L.col = np.zeros((len(P), 4), np.uint8); L.col[:, :3] = np.array([BLUE, BLACK, CENTRE])[lk]; L.col[:, 3] = lk
			L.idx = I.astype(np.uint32)
		m.looks = [{'color': list(map(float, s2l(c / 255.0))) + [1.0], 'mat': 0, 'flags': 0, 'vert': 0, 'pad': 0} for c in (BLUE, BLACK, CENTRE)]
		m.palette = []
	# cleaner skin: the shell pieces of the solid meshes off the base go to one yellow-tan, keeping 35% of their light and dark
	for m in ms:
		if not m.solid or m.pivot == 0 or len(m.looks) > 1: continue	# not the eyes
		for L in m.lods:
			if not len(L.pos): continue
			k, lab = comps(L); cnt = np.bincount(lab); big = cnt >= 0.25 * cnt.max()
			sel = big[lab] & (L.col[:, 3] == 0)
			c = L.col[sel, :3].astype(float); lum = c @ [0.3, 0.55, 0.15]; rel = lum / max(np.median(lum), 1)
			L.col[sel, :3] = np.clip(SKIN[None] * (1 + (rel[:, None] - 1) * 0.35), 0, 255).astype(np.uint8)
		if m.palette: m.palette = [list(map(float, s2l(SKIN / 255.0 * f))) for f in (1.0, 0.92, 1.06, 0.85)]
	atdm.write(dst, ms)


if __name__ == '__main__':
	run(sys.argv[1], sys.argv[2])
