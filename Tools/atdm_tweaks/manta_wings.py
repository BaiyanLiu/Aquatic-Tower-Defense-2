"""python Tools/atdm_tweaks/manta_wings.py <src dir> <dst dir>
The baked Manta kept its whole body, wings included, on the Body pivot, so in the game its wings never flapped (the Limb pivots
2 and 3, which the flap animation turns, had no mesh). This moves each wing onto its Limb pivot (hinged at y -14 / +14 in the
Body's space, as in TDModelDataMonsters.cpp) and repaints the back:

- the cut runs along y = +-14 behind the head and swings out round the head (eyes, cephalic fins) so they stay on the body;
  the wing and the body overlap by a band each side of the cut, so no gap opens as the wing turns;
- the back gets the manta's white shoulder chevrons, a dark leading edge, fine pale speckles and colour grain, the belly a few
  dark spots, replacing the old soft white blotches.

Run it on the originals (Saved/ATDModels_before_manta_wings); it is not meant to run twice on its own output."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "eyes_detail")); from detail import vnoise, run as detail_run
from comps import comps

HINGE = 14.0


def cut_y(x):
	"""|y| where the wing starts: the hinge line behind the head, swinging out round it"""
	return HINGE + np.maximum(0.0, x - 8.0) * 1.3


def sstep(e0, e1, x):
	t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)


def repaint(L):
	P = L.pos.astype(float); N = L.nrm[:, :3].astype(float) / 127
	C = L.col[:, :3].astype(float)
	top = N[:, 2] > -0.1
	ay = np.abs(P[:, 1]); x = P[:, 0]
	k, lab = comps(L); big = np.bincount(lab)[lab] > 2000	# the skin, not the small parts (spots, eyes, fins)
	# the back skin, plus the small dark parts (tail, wing tips, cephalic fins) so they match it
	cm = np.zeros(lab.max() + 1); np.add.at(cm, lab, C.mean(1)); cm /= np.maximum(np.bincount(lab), 1)
	back = (top & big & (P[:, 2] > -1.5)) | (~big & (cm[lab] < 150))
	dark = ~(big & (N[:, 2] < 0) & (P[:, 2] < 1.0))
	# a deep blue-black back with grain
	g = 1 + 0.10 * vnoise(P, 0.15, 3) + 0.05 * vnoise(P, 0.6, 4)
	C[back] = (np.array([30, 36, 52.0]) * g[back, None])
	# the white shoulder chevrons: a band sweeping back and out from behind the head
	u = x + 0.55 * ay	# along the chevron
	chev = sstep(4.2, 3.0, np.abs(u - 12.0 - 1.5 * vnoise(P, 0.2, 7))) * sstep(12, 16, ay) * sstep(36, 28, ay) * sstep(-14, -6, x)
	C[back] = C[back] * (1 - chev[back, None]) + np.array([214, 222, 228.0]) * chev[back, None]
	# fine pale speckles over the back, and a dark leading edge
	spk = sstep(0.5, 0.62, vnoise(P, 0.7, 11)) * (1 - chev)
	C[back] = C[back] * (1 - 0.5 * spk[back, None]) + np.array([96, 112, 136.0]) * 0.5 * spk[back, None]
	lead = sstep(-14, -6, x - (24 - ay * 0.68)) * sstep(14, 20, ay)
	C[back] *= (1 - 0.35 * lead[back])[:, None]
	# a few dark spots on the pale belly, between the gill slits
	belly = ~dark & (N[:, 2] < 0)
	spots = sstep(0.6, 0.72, vnoise(P, 0.35, 21)) * sstep(24, 12, ay) * sstep(-20, -10, x) * sstep(14, 6, x)
	C[belly] = C[belly] * (1 - 0.8 * spots[belly, None]) + np.array([40, 44, 54.0]) * 0.8 * spots[belly, None]
	L.col[:, :3] = np.clip(C, 0, 255).astype(np.uint8)


def split(m):
	"""-> body mesh, left wing (pivot 2, y < 0), right wing (pivot 3, y > 0)"""
	out = {1: [], 2: [], 3: []}
	for L in m.lods:
		P = L.pos.astype(float); I = L.idx.astype(np.int64)
		cen = P[I].mean(1); ay = np.abs(cen[:, 1]); cy = cut_y(cen[:, 0])
		band = 2.5
		parts = {1: ay < cy + band, 2: (cen[:, 1] < 0) & (ay > cy - band), 3: (cen[:, 1] > 0) & (ay > cy - band)}
		for piv, sel in parts.items():
			tri = I[sel]; used = np.unique(tri); remap = np.full(len(P), -1); remap[used] = np.arange(len(used))
			K = atdm.Lod(); K.pos = L.pos[used].copy(); K.nrm = L.nrm[used].copy(); K.col = L.col[used].copy(); K.idx = remap[tri].astype(np.uint32)
			if piv != 1:
				K.pos[:, 1] -= (-HINGE if piv == 2 else HINGE)	# into the Limb pivot's space
			out[piv].append(K)
	meshes = []
	for piv in (1, 2, 3):
		n = atdm.Mesh(); n.pivot = piv; n.solid = m.solid; n.looks = [dict(l) for l in m.looks]; n.palette = list(m.palette); n.lods = out[piv]
		meshes.append(n)
	return meshes


def main(src, dst):
	# finer skin first (split once, a faint relief), so the new pattern has the vertices to show at
	tmp = os.path.join(dst, 'Manta.fine.atdm')
	detail_run(os.path.join(src, 'Manta.atdm'), tmp, 60000, amp=0.12, verbose=False)
	ms = atdm.read(tmp); os.remove(tmp)
	out = []
	for m in ms:
		for L in m.lods:
			if m.solid: repaint(L)
		if m.pivot == 1 and m.solid:
			out += split(m)
		else:
			out.append(m)
	atdm.write(os.path.join(dst, 'Manta.atdm'), out)
	for m in out:
		print('pivot', m.pivot, 'solid', m.solid, [len(L.idx) for L in m.lods])


if __name__ == '__main__':
	main(sys.argv[1], sys.argv[2])
