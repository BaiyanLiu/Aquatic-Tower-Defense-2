"""Soften bumpy skin on baked ATDM models.
 - relief(): undoes most of the pebbly relief that eyes_detail/detail.py baked into tower skins (it is deterministic in position,
   so it can be subtracted exactly), keeping `keep` of it.
 - soften(): for other lumpy skins (the sculpted creatures), pulls the surface toward a low-pass (Taubin) version of itself,
   keeping `keep` of the small-scale relief. Open borders stay put.
Normals of every changed surface are recomputed and averaged across seams; colours are left as they are."""
import os, sys; _h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_h, os.path.join(_h, '..'), os.path.join(_h, '..', 'eyes_detail')]
import numpy as np, atdm
from comps import comps
from detail import cells, vnoise
from scipy.sparse import coo_matrix, diags

def bumpfield(P, scale, freq=0.55):
    return (0.5 - np.clip(cells(P, freq / scale), 0, 1)) * 0.8 + vnoise(P, 1.7 / scale, 7) * 0.35

def _weld(P):
    key = np.round(P * 500).astype(np.int64)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return first, inv.ravel()

def _W(n, I):
    e = np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]])
    A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); A.data[:] = 1
    return diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A

def _border(n, I):
    e = np.sort(np.vstack([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1)
    ue, cnt = np.unique(e, axis=0, return_counts=True); b = np.zeros(n, bool); b[ue[cnt == 1].ravel()] = True
    return b

def _taubin(P, W, fixed, iters, lam=0.6, mu=-0.62):
    for _ in range(iters):
        for f in (lam, mu):
            d = f * (W @ P - P); d[fixed] = 0; P = P + d
    return P

def _fnorm(P, I):
    fn = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); N = np.zeros_like(P)
    for k in range(3): np.add.at(N, I[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

class Comp:
    """one welded surface of a LOD"""
    def __init__(self, L, tris):
        self.L = L; self.vid = np.unique(tris); P = L.pos[self.vid].astype(float)
        self.first, self.inv = _weld(P); self.P = P[self.first]
        rm = np.full(len(L.pos), -1); rm[self.vid] = np.arange(len(self.vid)); I = self.inv[rm[tris]]
        self.I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]
        self.W = _W(len(self.P), self.I); self.fixed = _border(len(self.P), self.I)
        # outward: agree with the stored normals
        n0 = np.zeros((len(self.P), 3)); np.add.at(n0, self.inv, L.nrm[self.vid, :3].astype(float))
        self.sign = 1.0 if (_fnorm(self.P, self.I) * n0).sum() > 0 else -1.0
    def normals(self, P): return _fnorm(P, self.I) * self.sign
    def residual(self, iters=15):
        S = _taubin(self.P, self.W, self.fixed, iters); return ((self.P - S) * self.normals(S)).sum(1)
    def soften_colour(self, keep=0.4, iters=20):
        """tone down blotchy small-scale shading baked into the vertex colours (crevice darkening, grain), keeping the broad colouring"""
        L = self.L; C = np.zeros((len(self.P), 3)); cnt = np.zeros(len(self.P))
        np.add.at(C, self.inv, L.col[self.vid, :3].astype(float)); np.add.at(cnt, self.inv, 1); C /= cnt[:, None]
        S = C.copy()
        for _ in range(iters): S = 0.5 * S + 0.5 * (self.W @ S)
        out = S + keep * (C - S)
        # each original vertex keeps its own offset from the welded mean (seams between looks stay as they were)
        own = L.col[self.vid, :3].astype(float) - C[self.inv]
        L.col[self.vid, :3] = np.clip(np.round(out[self.inv] + own), 0, 255).astype(L.col.dtype)
    def store(self, P):
        L = self.L; N = self.normals(P)
        L.pos[self.vid] = P[self.inv].astype(L.pos.dtype)
        L.nrm[self.vid, :3] = np.clip(np.round(N[self.inv] * 127), -127, 127).astype(L.nrm.dtype)

def relief(c, scale, keep=0.15, amp=0.35):
    """subtract (1-keep) of detail.py's relief from comp c"""
    Pobs = c.P; S = _taubin(Pobs, c.W, c.fixed, 20); n = c.normals(S)
    Pt = Pobs.copy()
    for _ in range(4): Pt = Pobs - n * (bumpfield(Pt, scale) * amp * scale)[:, None]
    h = bumpfield(Pt, scale) * amp * scale
    P = Pt + n * (keep * h)[:, None]; P[c.fixed] = Pobs[c.fixed]
    return P

def soften(c, keep=0.3, iters=25):
    S = _taubin(c.P, c.W, c.fixed, iters)
    return S + keep * (c.P - S)

def components(L, min_tris):
    k, lab = comps(L); I = L.idx.astype(np.int64); tl = lab[I[:, 0]]; nt = np.bincount(tl, minlength=k)
    return [(cc, I[tl == cc]) for cc in np.nonzero(nt >= min_tris)[0]]
