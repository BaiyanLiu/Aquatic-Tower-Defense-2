"""Seat archerfish-style eyes (eyes_detail and the Archerfish builder) flush into the skin.

python Tools/atdm_tweaks/eye_seat.py <src dir> <dst dir> Model [Model ...]

Each eye is found by its black pupil. The raised socket ring (a flat torus that stood proud of curved skin) is taken out, the eyeball
is pushed into the head until it shows only about 0.3 of its radius, and a lid skirt is added in its place: an inner lip tucked into
the eyeball, a soft rim, and an outer edge that follows the skin (ray cast per vertex on the same level of detail) and sinks just
under it, painted with the skin's own colours. Done on every level of detail. Run it on models that still have their socket rings
(it is not meant to run twice on its own output)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
import atdm
from comps import comps

TOP = 0.30	# how far the eyeball shows above the skin, in eye radii
# (radius in eye radii, height rule): 'e' = over the eyeball's surface, 's' = over the skin
RINGS = [(0.84, 'e', -0.07, 0.62), (0.91, 'e', 0.05, 0.72), (1.00, 'c', 0.13, 0.86), (1.18, 's', 0.07, 0.95), (1.40, 's', 0.02, 1.0), (1.66, 's', -0.04, 1.0)]
SEGS = (48, 26, 16)
OUTER = 1.0	# how far the lid's outer rings reach past the eye (1 = as listed; less for eyes on a bump)


def find_eyes(L):
	"""eye groups of a level: list of (vertex ids of the whole eye without its ring, ring vertex ids)"""
	k, lab = comps(L)
	info = []
	for c in range(k):
		v = np.where(lab == c)[0]
		if not len(v): continue
		P = L.pos[v].astype(float); lo, hi = P.min(0), P.max(0)
		info.append((c, v, (lo + hi) / 2, (hi - lo).max(), L.col[v, :3].astype(float).mean(0)))
	eyes = []
	for c, v, ctr, size, col in info:
		if not (len(v) >= 20 and col.max() < 12 and size < 8): continue
		r0 = size / 0.9
		near = [(c2, v2, ctr2, s2) for c2, v2, ctr2, s2, _ in info if np.linalg.norm(ctr2 - ctr) < 1.3 * r0 and s2 < 3.0 * r0]
		# the ring is the piece reaching furthest from its own centre
		reach = [np.linalg.norm(L.pos[v2] - L.pos[v2].mean(0), axis=1).max() for _, v2, _, _ in near]
		ring = near[int(np.argmax(reach))]
		r = max(reach) / 1.22
		parts = [n for n in near if n[0] != ring[0] and np.linalg.norm(n[2] - ring[2]) < 1.2 * r and n[3] < 2.3 * r]
		eyes.append(dict(r=r, ring=ring[1], parts=np.concatenate([p[1] for p in parts]), sclera=max(parts, key=lambda p: p[3])[1], pupil=v))
	return eyes


def frame_of(L, e):
	R = L.pos[e['ring']].astype(float); c = R.mean(0)
	w, V = np.linalg.eigh(np.cov((R - c).T)); N = V[:, 0]
	if (L.pos[e['pupil']].mean(0) - L.pos[e['sclera']].mean(0)) @ N < 0: N = -N
	t = np.array([1.0, 0, 0]) - N * N[0]
	if np.linalg.norm(t) < 1e-3: t = np.array([0, 0, 1.0]) - N * N[2]
	t /= np.linalg.norm(t); b = np.cross(N, t)
	return c, N, t, b


def raycast(T, o, d):
	"""all hits (t) of the ray o + t d with triangles T (n,3,3); returns t array and triangle ids"""
	e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1)
	ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - T[:, 0]
	u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d).sum(1) * inv; t = (e2 * qv).sum(1) * inv
	hit = ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
	return t[hit], np.where(hit)[0]


def seat(ms, li, mesh_ids, verbose):
	"""seat every eye on level li of the given meshes"""
	for mi in mesh_ids:
		m = ms[mi]; L = m.lods[li]; eyes = find_eyes(L)
		if verbose and li == 0: print('  mesh', mi, 'eyes', len(eyes), 'r', [round(e['r'], 2) for e in eyes])
		# the skin: solid triangles on this pivot and level, minus the eyes themselves
		eye_v = np.zeros(len(L.pos), bool)
		for e in eyes: eye_v[e['ring']] = eye_v[e['parts']] = True
		skinT, skinC, skinN, skinL, sizes = [], [], [], [], []; off = 0
		for mj, m2 in enumerate(ms):
			if m2.pivot != m.pivot or not m2.solid or len(m2.lods) <= li or not len(m2.lods[li].idx): continue
			L2 = m2.lods[li]; I = L2.idx.astype(np.int64); k2, lab2 = comps(L2)
			if mj == mi: I = I[~eye_v[I].any(1)]
			if not len(I): continue
			skinT.append(L2.pos[I].astype(float)); skinC.append(L2.col[I, :3].astype(float).mean(1)); skinN.append(L2.nrm[I, :3].astype(float).mean(1))
			skinL.append(lab2[I[:, 0]] + off); sizes.append(np.bincount(lab2, minlength=k2)); off += k2
		skinT, skinC, skinN, skinL, sizes = np.vstack(skinT), np.vstack(skinC), np.vstack(skinN), np.concatenate(skinL), np.concatenate(sizes)
		# the shell: pieces at least a quarter the size of the biggest (stripes, spots and fins are smaller)
		skinShell = sizes[skinL] >= 0.25 * sizes.max()
		# winding the file uses: sign of (e1 x e2) . normal on the skin
		wsign = np.sign(((np.cross(skinT[:, 1] - skinT[:, 0], skinT[:, 2] - skinT[:, 0])) * skinN).sum(1).mean())
		addP, addN, addC, addI = [], [], [], []; base = len(L.pos) - 0
		kill = np.zeros(len(L.pos), bool)
		for e in eyes:
			r = e['r']; c, N, t, b = frame_of(L, e)
			near = np.linalg.norm(skinT.mean(1) - c, axis=1) < 3.2 * r
			T, TC, TN, TL, TS = skinT[near], skinC[near], skinN[near], skinL[near], skinShell[near]
			geo = np.ones(len(T), bool); TCen = T.mean(1)

			def skin_at(p, expect):
				"""the skin under p along N: of all the layers there (stripes, fins), the one whose height is nearest expect"""
				ts, ids = raycast(T[geo], p + N * 3.0 * r, -N); ids = np.where(geo)[0][ids]
				keep = (ts > 0) & (ts < 6 * r)
				if not keep.any(): return None
				hts = ((p + N * 3.0 * r - np.outer(ts, N)) - c) @ N
				j = np.where(keep)[0][np.argmin(np.abs(hts[keep] - expect))]
				q = p + N * 3.0 * r - N * ts[j]
				# colour from the shell only, so spots and stripes don't smear onto the lid
				sh = np.where(TS)[0]; cj = sh[np.argmin(np.linalg.norm(TCen[sh] - q, axis=1))] if len(sh) else ids[j]
				return q, TC[cj], TN[ids[j]], hts[j], TL[ids[j]]

			def walk(p_dir, fracs, start):
				"""heights of the skin walking out from the eye's centre along one direction, each layer chosen next to the last"""
				out = []; h = start
				for f in fracs:
					hit = skin_at(c + p_dir * f * r, h)
					if hit is None: out.append(None); continue
					h = hit[3]; out.append(hit)
				return out

			# lay the lid on the shell and on whatever the eye itself sits on (an eye bump), not on spots or fins round it
			h0 = skin_at(c, 0.0)
			if h0 is not None: geo = TS | (TL == h0[4])
			# the skin's plane round the eye: turn the eye to face square out of it, about the eyeball's centre
			ring_pts = []
			for a in np.linspace(0, 2 * np.pi, 16, endpoint=False):
				h = walk(np.cos(a) * t + np.sin(a) * b, (0.3, 0.6, 0.9, 1.15), 0.0)[-1]
				if h is not None: ring_pts.append(h[0])
			ring_pts = np.array(ring_pts); w, V = np.linalg.eigh(np.cov((ring_pts - ring_pts.mean(0)).T)); Ns = V[:, 0]
			if Ns @ N < 0: Ns = -Ns
			ax = np.cross(N, Ns); sn = np.linalg.norm(ax); cs = N @ Ns
			if sn > 1e-6:
				ax /= sn; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + sn * K + (1 - cs) * K @ K
				mv = e['parts']; ec = L.pos[e['sclera']].astype(float).mean(0)
				L.pos[mv] = ((L.pos[mv].astype(float) - ec) @ Rm.T + ec).astype(np.float32)
				nn = L.nrm[mv, :3].astype(float) @ Rm.T; L.nrm[mv, :3] = np.clip(np.round(nn), -127, 127).astype(np.int8)
				c = (c - ec) @ Rm.T + ec; N = Ns; t = t @ Rm.T; b = b @ Rm.T
			if verbose and li == 0: print('   turned the eye', round(float(np.degrees(np.arctan2(sn, cs))), 1), 'deg to the skin')
			hitc = skin_at(c, 0.0)
			S = hitc[0] if hitc else c
			sc = L.pos[e['sclera']].astype(float); scc = sc.mean(0)
			top = ((sc - S) @ N).max(); shift = max(0.0, top - TOP * r)
			mv = e['parts']; L.pos[mv] = (L.pos[mv].astype(float) - N * shift).astype(np.float32)
			kill[e['ring']] = True
			scc = scc - N * shift; an = ((sc - N * shift - scc) @ N).max(); at = np.linalg.norm((sc - scc) - np.outer((sc - scc) @ N, N), axis=1).max()
			cn = (scc - S) @ N
			if verbose and li == 0: print('   eye at', c.round(1), 'r', round(r, 2), 'pushed in', round(shift, 2), 'normal', N.round(2))
			zc = lambda rho: cn + an * np.sqrt(max(0.0, 1 - (rho / at) ** 2))
			nseg = SEGS[min(li, 2)]; ang = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
			grid = np.zeros((len(RINGS), nseg, 3)); gcol = np.zeros((len(RINGS), nseg, 3)); gn = np.zeros((len(RINGS), nseg, 3))
			for j, a in enumerate(ang):
				d = np.cos(a) * t + np.sin(a) * b; prev = None; col0 = None
				pre = [h for h in walk(d, (0.3, 0.6, 0.85), (S - c) @ N) if h is not None]
				hexp = pre[-1][3] if pre else (S - c) @ N
				for k, (rho, kind, h, shade) in enumerate(RINGS):
					if rho > 1: rho = 1 + (rho - 1) * OUTER
					p0 = S + d * rho * r
					if kind == 'e':
						grid[k, j] = p0 + N * (zc(rho * r) + h * r)
					else:
						hit = skin_at(c + (p0 - c) - N * ((p0 - c) @ N), hexp)
						if hit is not None: hexp = hit[3]
						if hit is None:
							sh = (prev if prev is not None else 0.0) - 0.2 * r
							q = p0 + N * sh; col, nn = (col0 if col0 is not None else hitc[1]), N
						else:
							q, col, nn = hit[:3]; sh = (q - S) @ N
						prev = sh
						hgt = h * r
						if kind == 'c': hgt = max(hgt, (zc(RINGS[1][0] * r) + RINGS[1][2] * r + 0.04 * r) - sh)
						grid[k, j] = q + N * hgt; gcol[k, j] = col; gn[k, j] = nn
						if col0 is None: col0 = col
				for k, (rho, kind, h, shade) in enumerate(RINGS):
					gcol[k, j] = (col0 if kind == 'e' else gcol[k, j]) * shade
			# each ring takes its average colour, so the lid shades smoothly instead of copying the skin's blotches
			gcol[:] = gcol.mean(1, keepdims=True)
			# triangles: rings k and k+1, segments j and j+1
			P = grid.reshape(-1, 3); idx = lambda k, j: k * nseg + (j % nseg)
			tris = []
			for k in range(len(RINGS) - 1):
				for j in range(nseg):
					tris += [[idx(k, j), idx(k + 1, j), idx(k + 1, j + 1)], [idx(k, j), idx(k + 1, j + 1), idx(k, j + 1)]]
			tris = np.array(tris)
			fn = np.cross(P[tris[:, 1]] - P[tris[:, 0]], P[tris[:, 2]] - P[tris[:, 0]])
			if (fn @ N).sum() < 0: tris = tris[:, [0, 2, 1]]; fn = -fn
			vn = np.zeros_like(P)
			for q in range(3): np.add.at(vn, tris[:, q], fn)
			vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
			# outer ring shades like the skin it sinks into
			sk = gn.reshape(-1, 3); last = np.arange((len(RINGS) - 1) * nseg, len(RINGS) * nseg)
			skn = sk / (np.linalg.norm(sk, axis=1, keepdims=True) + 1e-9)
			for k, wgt in ((3, 0.45), (4, 0.8), (5, 1.0)):
				rows = np.arange(k * nseg, (k + 1) * nseg); vn[rows] = vn[rows] * (1 - wgt) + skn[rows] * wgt
			vn /= np.linalg.norm(vn, axis=1, keepdims=True)
			if wsign < 0: tris = tris[:, [0, 2, 1]]
			addP.append(P); addN.append(vn); addC.append(gcol.reshape(-1, 3)); addI.append(tris)
		# rebuild the level: drop the rings, append the lids
		keepT = ~kill[L.idx].any(1); I = L.idx[keepT].astype(np.int64)
		used = np.unique(I); remap = -np.ones(len(L.pos), np.int64); remap[used] = np.arange(len(used))
		pos, nrm, col, I = L.pos[used], L.nrm[used], L.col[used], remap[I]
		for P, Nn, C, T in zip(addP, addN, addC, addI):
			n0 = len(pos)
			pos = np.vstack([pos, P.astype(np.float32)])
			nn = np.zeros((len(Nn), 4), np.int8); nn[:, :3] = np.round(Nn * 127).astype(np.int8); nrm = np.vstack([nrm, nn])
			cc = np.zeros((len(C), 4), np.uint8); cc[:, :3] = np.clip(np.round(C), 0, 255); col = np.vstack([col, cc])
			I = np.vstack([I, T + n0])
		L.pos, L.nrm, L.col, L.idx = pos, nrm, col, I.astype(np.uint32)


def run(src, dst, verbose=True):
	ms = atdm.read(src)
	ids = [mi for mi, m in enumerate(ms) if m.lods and len(m.lods[0].pos) and find_eyes(m.lods[0])]
	for li in range(3):
		seat(ms, li, ids, verbose)
	atdm.write(dst, ms)


if __name__ == '__main__':
	src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
	for n in sys.argv[3:]:
		OUTER = 0.55 if n.startswith('Octopus') else 0.6 if n.startswith('Archerfish') else 1.0
		print(n); run(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'))
