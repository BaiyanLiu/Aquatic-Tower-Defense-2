"""Take the two yellow spiked balls (a static ammo pile on the base, pivot 0, never animated) off the Puffer Lobber, on every level.

python Tools/atdm_tweaks/lobber_ammo.py <src PufferLobber.atdm> <dst PufferLobber.atdm>

Removes the pile itself and its loose spine tips; the dark base fittings stay."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
import atdm
from comps import comps

LO, HI = np.array([-46.5, 20.5, -3.0]), np.array([-18.5, 48.5, 17.0])	# the pile's box in the base's space


def run(src, dst):
	ms = atdm.read(src)
	for m in ms:
		if m.pivot != 0: continue
		for li, L in enumerate(m.lods):
			if not len(L.idx): continue
			k, lab = comps(L); kill = np.zeros(len(L.pos), bool); n = 0
			for c in range(k):
				v = np.where(lab == c)[0]
				if not len(v): continue
				P = L.pos[v]; ctr = (P.min(0) + P.max(0)) / 2; col = L.col[v, :3].astype(float).mean(0)
				if not ((ctr > LO).all() and (ctr < HI).all()): continue
				yellow = col[2] < 0.62 * col[0] and col[0] > 100
				pile = yellow and (P.max(0) - P.min(0)).max() > 10
				spine = col.max() > 90	# the balls' pale spine tips and grains (the dark base fittings stay)
				if pile or (spine and (P.max(0) - P.min(0)).max() < 4):
					kill[v] = True; n += 1
			keep = ~kill[L.idx].any(1); I = L.idx[keep].astype(np.int64)
			used = np.unique(I); remap = -np.ones(len(L.pos), np.int64); remap[used] = np.arange(len(used))
			L.pos, L.nrm, L.col, L.idx = L.pos[used], L.nrm[used], L.col[used], remap[I].astype(np.uint32)
			print('  level', li, 'removed', n, 'pieces,', int((~keep).sum()), 'triangles')
	atdm.write(dst, ms)


if __name__ == '__main__':
	run(sys.argv[1], sys.argv[2])
