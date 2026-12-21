"""Take the fish skeleton prop (five grey rib arches and a skull, pivot 0) off the Thresher Shark bases, on every level.

python Tools/atdm_tweaks/thresher_skeleton.py <src dir> <dst dir> [Sawfish SawfishRipper SawfishSweeper]

The shark (pivot 1) turns to aim and its body passed through the ribs, which sat on the base's front-right (x 17..41, y 7..29)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
import atdm
from comps import comps

SKULL = np.array([34.5, 20.0, 13.3])


def bone(P, col):
	ctr = (P.min(0) + P.max(0)) / 2; ext = P.max(0) - P.min(0)
	grey = col.max() - col.min() < 16 and col.max() > 120
	if not (grey and 14 < ctr[0] < 46 and 4 < ctr[1] < 33 and 4 < ctr[2] < 19): return False
	return ext.max() > 15 or np.linalg.norm(ctr - SKULL) < 5.5	# a rib arch, or the skull and its bits


def run(src, dst):
	ms = atdm.read(src)
	for m in ms:
		if m.pivot != 0: continue
		for li, L in enumerate(m.lods):
			if not len(L.idx): continue
			k, lab = comps(L); kill = np.zeros(len(L.pos), bool); n = 0
			for c in range(k):
				v = np.where(lab == c)[0]
				if len(v) < 3: continue
				if bone(L.pos[v].astype(float), L.col[v, :3].astype(float).mean(0)): kill[v] = True; n += 1
			keep = ~kill[L.idx].any(1); I = L.idx[keep].astype(np.int64)
			used = np.unique(I); remap = -np.ones(len(L.pos), np.int64); remap[used] = np.arange(len(used))
			L.pos, L.nrm, L.col, L.idx = L.pos[used], L.nrm[used], L.col[used], remap[I].astype(np.uint32)
			print('  level', li, 'removed', n, 'bone pieces,', int((~keep).sum()), 'triangles')
	atdm.write(dst, ms)


if __name__ == '__main__':
	src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
	for n in sys.argv[3:] or ['Sawfish', 'SawfishRipper', 'SawfishSweeper']:
		print(n); run(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'))
