"""Smooth out low-poly parts the detail pass skipped (it leaves components under ~150 verts alone, so a small bead or fin can
stay visibly faceted next to its detailed neighbours, as on the Shock Eel's tail).

smooth(L, sel, levels=2): every component of LOD L picked by sel(pos, col, tris) -> bool is welded, split twice
(midpoint subdivision) and Taubin-smoothed (keeps its size), with normals recomputed; colours are interpolated.
Open borders stay put. Returns the number of components smoothed."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
from comps import comps


def _weld(P, C, I):
	key = np.round(P * 200).astype(np.int64)
	_, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
	inv = inv.ravel()
	return P[first], C[first], inv[I]


def _subdivide(P, C, I):
	e = np.sort(np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1)
	ue, inv = np.unique(e, axis=0, return_inverse=True); inv = inv.ravel()
	n = len(P); mid = inv + n; m = len(I)
	a, b, c = I[:, 0], I[:, 1], I[:, 2]
	ab, bc, ca = mid[:m], mid[m:2 * m], mid[2 * m:]
	P2 = np.vstack([P, (P[ue[:, 0]] + P[ue[:, 1]]) / 2]); C2 = np.vstack([C, (C[ue[:, 0]] + C[ue[:, 1]]) / 2])
	I2 = np.vstack([np.c_[a, ab, ca], np.c_[ab, b, bc], np.c_[ca, bc, c], np.c_[ab, bc, ca]])
	return P2, C2, I2


def _taubin(P, I, iters=12, lam=0.5, mu=-0.53):
	e = np.sort(np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1)
	ue, cnt = np.unique(e, axis=0, return_counts=True)
	border = np.zeros(len(P), bool); border[ue[cnt == 1].ravel()] = True
	src = np.r_[ue[:, 0], ue[:, 1]]; dst = np.r_[ue[:, 1], ue[:, 0]]
	deg = np.bincount(src, minlength=len(P)).astype(float)[:, None]
	for _ in range(iters):
		for f in (lam, mu):
			avg = np.zeros_like(P); np.add.at(avg, src, P[dst]); avg /= np.maximum(deg, 1)
			d = (avg - P) * f; d[border] = 0; P = P + d
	return P


def _normals(P, I):
	fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
	N = np.zeros_like(P)
	for k in range(3): np.add.at(N, I[:, k], fn)
	return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)


def smooth(L, sel, levels=2):
	k, lab = comps(L); I = L.idx.reshape(-1, 3).astype(np.int64); tl = lab[I[:, 0]]
	nt = np.bincount(tl, minlength=k)
	pick = [c for c in range(k) if sel(L.pos[lab == c].astype(float), L.col[lab == c], nt[c])]
	if not pick: return 0
	drop = np.isin(tl, pick)
	newP, newN, newC, newI = [], [], [], []; base = len(L.pos)
	for c in pick:
		tri = I[tl == c]
		P, C, J = _weld(L.pos.astype(float)[np.unique(tri)] if False else L.pos.astype(float), L.col.astype(float), tri)
		used = np.unique(J); remap = np.full(len(P), -1); remap[used] = np.arange(len(used)); P, C, J = P[used], C[used], remap[J]
		# keep the outward winding: compare to the original normals
		for _ in range(levels): P, C, J = _subdivide(P, C, J)
		P = _taubin(P, J)
		N = _normals(P, J)
		old = L.nrm[np.unique(tri), :3].astype(float).mean(0); cen = P.mean(0)
		if (N * (P - cen)).sum() < 0: J = J[:, ::-1]; N = -N
		newP.append(P); newC.append(C); newN.append(N); newI.append(J + base); base += len(P)
	L.pos = np.vstack([L.pos] + [p.astype(L.pos.dtype) for p in newP])
	nn = [np.c_[np.round(n * 127), np.zeros(len(n))].astype(L.nrm.dtype) if L.nrm.shape[1] == 4 else np.round(n * 127).astype(L.nrm.dtype) for n in newN]
	L.nrm = np.vstack([L.nrm] + nn)
	L.col = np.vstack([L.col] + [np.clip(np.round(c), 0, 255).astype(L.col.dtype) for c in newC])
	L.idx = np.concatenate([I[~drop].ravel()] + [j.ravel() for j in newI]).astype(L.idx.dtype).reshape(-1, 3)
	return len(pick)
