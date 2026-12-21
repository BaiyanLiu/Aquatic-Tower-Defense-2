"""kelp_full.py <src dir> <dst dir> Model...  -- fuller kelp: thicker stems, wider and slightly longer leaves.

Pieces are classified by shape (PCA standard deviations s0>=s1>=s2):
  stem segment : s0 > 12, s1 < 3         -> radius x STEM about its own axis
  node bulb    : all s in 1.3..4.5, z > 15 -> x NODE about its centre (keeps wrapping the thicker stem)
  leaf blade   : s1 > 1.8, s2 < 1.0       -> width x LEAF_W about its midline, length x LEAF_L from its base,
                                             pushed out by the stem growth so it still meets the stem
  midrib line  : s1 < 0.6, s0 > 8         -> same transform as its blade
  holdfast     : z < 9, s0 < 4.5, s2 > 2  -> x HOLD about its centre
Roots stay. Normals use the inverse-transpose. Not idempotent.
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
from comps import comps

STEM, NODE, LEAF_W, LEAF_L, HOLD = 1.75, 1.5, 1.55, 1.3, 1.3


def pca(P):
    c = P.mean(0)
    w, v = np.linalg.eigh(np.cov((P - c).T) if len(P) > 3 else np.eye(3))
    o = np.argsort(-w)
    return c, np.sqrt(np.maximum(w[o], 0)), v[:, o]


def xform(L, sel, A, o, t=np.zeros(3)):
    p = L.pos[sel].astype(np.float64)
    L.pos[sel] = ((p - o) @ A.T + o + t).astype(L.pos.dtype)
    n = L.nrm[sel, :3].astype(np.float64) / 127.0
    n2 = n @ np.linalg.inv(A)  # (A^-T n) as row vectors
    n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
    nn = L.nrm.copy()
    nn[sel, :3] = np.clip(np.round(n2 * 127), -127, 127).astype(nn.dtype)
    L.nrm[:] = nn


def fix_lod(L):
    k, lab = comps(L)
    info = []
    for c in range(k):
        s = lab == c
        if not s.any():
            info.append(None); continue
        info.append((s,) + pca(L.pos[s].astype(np.float64)))
    kind = {}
    for c, it in enumerate(info):
        if it is None:
            continue
        s, cen, sd, V = it
        if sd[0] > 12 and sd[1] < 3:
            kind[c] = 'stem'
        elif sd[1] > 1.8 and sd[2] < 1.0 and s.sum() > 20:
            kind[c] = 'leaf'
        elif sd[1] < 0.6 and sd[0] > 8:
            kind[c] = 'rib'
        elif cen[2] < 9 and sd[0] < 4.5 and sd[2] > 2:
            kind[c] = 'hold'
        elif cen[2] > 15 and sd.min() > 1.3 and sd.max() < 4.5:
            kind[c] = 'node'
    stems = [c for c in kind if kind[c] == 'stem']
    axes = [(info[c][1], info[c][3][:, 0], info[c][2][1]) for c in stems]  # centre, dir, radius-ish

    def stem_hit(p):
        best = None
        for cen, d, r in axes:
            v = p - cen
            a = np.clip(v @ d, -30, 30)
            q = cen + a * d
            dist = np.linalg.norm(p - q)
            if best is None or dist < best[0]:
                best = (dist, q, d)
        return best

    # leaves first (they read the unchanged stems), ribs follow their blade
    leafT = {}
    for c in [c for c in kind if kind[c] == 'leaf']:
        s, cen, sd, V = info[c]
        P = L.pos[s].astype(np.float64)
        hits = [stem_hit(p)[0] for p in P]
        b = P[int(np.argmin(hits))]
        _, q, d = stem_hit(b)
        a1, a2, a3 = V[:, 0], V[:, 1], V[:, 2]
        # base on the blade's midline
        base = cen + ((b - cen) @ a1) * a1
        A = LEAF_L * np.outer(a1, a1) + LEAF_W * np.outer(a2, a2) + np.outer(a3, a3)
        out = b - q - ((b - q) @ d) * d
        out = out / max(np.linalg.norm(out), 1e-6)
        t = out * (STEM - 1) * 1.6
        leafT[c] = (A, base, t, cen)
        xform(L, s, A, base, t)
    for c in [c for c in kind if kind[c] == 'rib']:
        s, cen, sd, V = info[c]
        if not leafT:
            continue
        lc = min(leafT, key=lambda l: np.linalg.norm(leafT[l][3] - cen))
        A, base, t, _ = leafT[lc]
        xform(L, s, A, base, t)
    for c in stems:
        s, cen, sd, V = info[c]
        d = V[:, 0]
        A = np.outer(d, d) + STEM * (np.eye(3) - np.outer(d, d))
        xform(L, s, A, cen)
    for c in [c for c in kind if kind[c] in ('node', 'hold')]:
        s, cen, sd, V = info[c]
        xform(L, s, np.eye(3) * (NODE if kind[c] == 'node' else HOLD), cen)
    return {v: sum(1 for c in kind if kind[c] == v) for v in ('stem', 'leaf', 'rib', 'node', 'hold')}


def fix(src, dst):
    ms = atdm.read(src)
    for m in ms:
        if not m.solid:
            continue
        for li, L in enumerate(m.lods):
            if len(L.pos):
                print('  lod', li, fix_lod(L))
    atdm.write(dst, ms)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    for n in sys.argv[3:]:
        print(n)
        fix(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'))
