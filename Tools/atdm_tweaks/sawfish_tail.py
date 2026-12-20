"""Sawfish tail joint (2026-12-19): the tail fin (pivot 6, 'Tail') wagged about (-48,0,26) in the Anim pivot's space, but the body's
tapered tail tip behind it stayed on the still body, so the fin's root swung out of the tip and looked detached.
This moves the body triangles behind the joint plane onto the tail pivot, so the tip wags with the fin, and adds a body-coloured
joint sleeve on the body that hides the seam when the tail turns.
The fin's root reached 6 units ahead of the old joint, over the still body, so its front corner still swung clear of the tail: the
joint (and the cut) moved forward to the fin's front edge at x=-42, and the baked fin is rebased on it.
Run: python Tools/atdm_tweaks/sawfish_tail.py Saved/ATDModels_before_sawfish_tail Content/ATDModels"""
import sys, os, copy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm

OLD_PIVOT = np.array([-48.0, 0.0, 26.0])	# the Tail pivot the files were baked with, in the Anim pivot's space
PIVOT = np.array([-42.0, 0.0, 26.0])	# where it is now (TDModelData tables, rows marked // tail joint): at the fin's front edge
CUT_X = -42.0
BODY, TAIL = 1, 6
RES = [(28, 16), (18, 10), (12, 6)]	# joint sleeve sides x rings per LOD
SLEEVE_HALF = 4.5	# the sleeve's half length along the body
SLEEVE_PROUD = 1.025
SLEEVE_COLOUR_SAMPLES = 40	# how far it stands out of the body's cross-sections


def sub_mesh(L, tri_mask):
	tris = L.idx[tri_mask]
	used, inv = np.unique(tris.ravel(), return_inverse=True)
	N = atdm.Lod()
	N.pos, N.nrm, N.col = L.pos[used].copy(), L.nrm[used].copy(), L.col[used].copy()
	N.idx = inv.reshape(-1, 3).astype(np.uint32)
	return N


def sleeve(src, sides, rings):
	"""A closed tube around the joint that follows the body's own cross-sections (a bit proud of them), rounded shut at both ends"""
	pos, nrm = [], []
	for r in range(rings + 1):
		t = -1.0 + 2.0 * r / rings
		x = CUT_X + t * SLEEVE_HALF
		near = src.pos[np.abs(src.pos[:, 0] - x) < 0.9]
		lo, hi = np.percentile(near, 1, axis=0), np.percentile(near, 99, axis=0)	# not the little dorsal fin's tip
		taper = max(0.0, 1.0 - abs(t) ** 6) ** (1.0 / 6.0)
		c = np.array([x, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2])
		ry, rz = (hi[1] - lo[1]) / 2 * SLEEVE_PROUD * taper, (hi[2] - lo[2]) / 2 * SLEEVE_PROUD * taper
		for s in range(sides):
			ph = 2 * np.pi * s / sides
			pos.append(c + np.array([0.0, ry * np.cos(ph), rz * np.sin(ph)]))
			n = np.array([np.sign(t) * abs(t) ** 5 * 0.5, np.cos(ph) / max(ry, 1e-3), np.sin(ph) / max(rz, 1e-3)])
			nrm.append(n / np.linalg.norm(n))
	idx = []
	for r in range(rings):
		for s in range(sides):
			a, b = r * sides + s, r * sides + (s + 1) % sides
			c, d = a + sides, b + sides
			idx += [(a, b, c), (b, d, c)]
	N = atdm.Lod()
	N.pos = np.array(pos, np.float32)
	N.nrm = np.zeros((len(pos), 4), np.int8); N.nrm[:, :3] = np.round(np.array(nrm) * 127).astype(np.int8)
	# colour each vertex like the body around it (the mean of the nearest body vertices: one vertex's colour streaks), so the
	# tone and look index carry over
	d = ((src.pos[None, :, :] - N.pos[:, None, :]) ** 2).sum(-1)
	near = np.argsort(d, axis=1)[:, :SLEEVE_COLOUR_SAMPLES]
	N.col = src.col[near[:, 0]].copy()
	N.col[:, :3] = np.round(src.col[near][:, :, :3].astype(float).mean(1)).astype(np.uint8)
	N.idx = np.array(idx, np.uint32)
	# wind the triangles the way the body's are wound (face normal against the vertex normals)
	if winding(N) != winding(src):
		N.idx = N.idx[:, ::-1].copy()
	return N


def winding(L):
	p = L.pos[L.idx].astype(np.float64)
	f = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
	n = L.nrm[L.idx][:, :, :3].astype(np.float64).sum(1)
	return (np.einsum('ij,ij->i', f, n) > 0).mean() > 0.5


def fix(src, dst):
	ms = atdm.read(src)
	body = max((m for m in ms if m.pivot == BODY and m.solid), key=lambda m: len(m.lods[0].pos))
	tail = copy.deepcopy(body); tail.pivot = TAIL; tail.lods = []
	joint = copy.deepcopy(body); joint.lods = []
	# the baked fin is in the old pivot's space: rebase it on the new one
	for m in ms:
		if m.pivot == TAIL:
			for F in m.lods:
				F.pos = (F.pos + OLD_PIVOT - PIVOT).astype(np.float32)
	for li, L in enumerate(body.lods):
		cx = L.pos[L.idx].mean(1)[:, 0]
		back = cx < CUT_X
		T = sub_mesh(L, back); T.pos = (T.pos - PIVOT).astype(np.float32)
		tail.lods.append(T)
		sides, rings = RES[min(li, len(RES) - 1)]
		joint.lods.append(sleeve(sub_mesh(L, np.abs(cx - CUT_X) < SLEEVE_HALF + 2), sides, rings))
		B = sub_mesh(L, ~back)
		body.lods[li] = B
		print(os.path.basename(src), 'lod', li, 'moved tris', back.sum())
	ms += [tail, joint]
	atdm.write(dst, ms)


if __name__ == '__main__':
	a, b = sys.argv[1], sys.argv[2]
	for n in ('Sawfish', 'SawfishRipper', 'SawfishSweeper'):
		fix(os.path.join(a, n + '.atdm'), os.path.join(b, n + '.atdm'))
