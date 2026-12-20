"""Add raw detail: split the big surfaces of a model's finest level once (every triangle into 4) and give them fine relief and colour grain."""
import sys, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from comps import comps
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import atdm

def hash3(i, j, k, s):
    h = (i * 374761393 + j * 668265263 + k * 1440662683 + s * 2147483647) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffffff) / 4294967295.0
def vnoise(P, f, s=0):
    X = P * f; I = np.floor(X).astype(np.int64); F = X - I; u = F * F * (3 - 2 * F); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                out = out + w * hash3(I[:, 0] + dx, I[:, 1] + dy, I[:, 2] + dz, s)
    return out * 2 - 1
def cells(P, f):
    """distance to the nearest jittered cell centre: scale-like / pebbly pattern, 0 at centres"""
    X = P * f; I = np.floor(X).astype(np.int64); best = np.full(len(P), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                J = I + np.array([dx, dy, dz]); c = J + np.stack([hash3(J[:, 0], J[:, 1], J[:, 2], k) for k in (1, 2, 3)], 1)
                best = np.minimum(best, np.linalg.norm(X - c, axis=1))
    return best

def subdivide(L, tris):
    """split the given triangles 1->4; midpoints shared by edge (by position, so seams stay closed)"""
    key = lambda p: tuple(np.round(p * 500).astype(np.int64))
    P = list(L.pos); N = list(L.nrm[:, :3].astype(float) / 127); C = list(L.col.astype(float)); mid = {}
    def m(a, b):
        ka, kb = key(L.pos[a]), key(L.pos[b]); k = (min(ka, kb), max(ka, kb), int(L.col[a, 3]))
        if k not in mid:
            mid[k] = len(P); P.append((L.pos[a] + L.pos[b]) / 2); N.append(N[a] + N[b]); c = (C[a] + C[b]) / 2; c[3] = L.col[a, 3]; C.append(c)
        return mid[k]
    new = []
    for t in L.idx[tris]:
        a, b, c = map(int, t); ab, bc, ca = m(a, b), m(b, c), m(c, a)
        new += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
    idx = np.vstack([L.idx[~tris], np.array(new, np.uint32)]) if len(new) else L.idx
    return np.array(P, np.float32), np.array(N), np.array(C), idx

def run(src, dst, target, skip_last=0, amp=0.35, freq=0.55, verbose=True, min_verts=150):
    ms = atdm.read(src); total = sum(len(m.lods[0].idx) for m in ms)
    budget = target - total
    if budget <= 0: atdm.write(dst, ms); print('  already', total); return total
    # candidate surfaces: big components of solid vertex-coloured meshes, largest first
    cand = []
    for mi, m in enumerate(ms[:len(ms) - skip_last]):
        if not m.solid: continue
        L = m.lods[0]; k, lab = comps(L); vc = np.array([lk['vert'] for lk in m.looks])
        tl = lab[L.idx[:, 0]]
        for c in range(k):
            sel = tl == c; nt = sel.sum()
            if nt < min_verts: continue
            if not vc[L.col[L.idx[sel][0, 0], 3]]: continue
            P = L.pos[lab == c]; ext = (P.max(0) - P.min(0)).max()
            cand.append((ext, mi, c, nt))
    cand.sort(reverse=True)
    chosen = {}; used = 0
    for ext, mi, c, nt in cand:
        if used + 3 * nt > budget: continue
        chosen.setdefault(mi, []).append(c); used += 3 * nt
    for mi, cs in chosen.items():
        m = ms[mi]; L = m.lods[0]; k, lab = comps(L); tris = np.isin(lab[L.idx[:, 0]], cs)
        P, N, C, idx = subdivide(L, tris)
        nk = int((~tris).sum()); touched = np.zeros(len(P), bool); touched[np.unique(idx[nk:])] = True
        # smooth normals by position for the touched surface
        Nn = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
        scale = max(1.0, float((L.pos.max(0) - L.pos.min(0)).max()) / 60)
        Pt = P[touched].astype(float)
        cell = cells(Pt, freq / scale); grain = vnoise(Pt, 1.7 / scale, 7)
        bump = (0.5 - np.clip(cell, 0, 1)) * 0.8 + grain * 0.35          # rounded plates / pebbling with fine grain
        P[touched] = (Pt + Nn[touched] * (bump * amp * scale)[:, None]).astype(np.float32)
        # colour: crevices a little darker, tops a little lighter, plus speckle
        shade = 1 + bump * 0.16 + vnoise(Pt, 3.1 / scale, 11) * 0.05
        C[touched, :3] = np.clip(C[touched, :3] * shade[:, None], 0, 255)
        # recompute normals of the touched surface from the new shape, averaged across seams
        T = P[idx].astype(float); fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])   # stored winding is inward
        acc = np.zeros((len(P), 3)); 
        for j in range(3): np.add.at(acc, idx[:, j], fn)
        key = np.round(P * 500).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
        g = np.zeros((inv.max() + 1, 3)); np.add.at(g, inv, acc); nn = -g[inv]; nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        # keep the original normal where looks differ across a seam is fine; blend toward the new normal on touched verts only
        Nn[touched] = nn[touched]
        L.pos = P; L.nrm = np.zeros((len(P), 4), np.int8); L.nrm[:, :3] = np.round(Nn * 127).astype(np.int8); w4 = np.zeros(len(P), np.int8); w4[:len(L.nrm)] = L.nrm[:, 3]; L.nrm[:, 3] = w4
        L.col = np.round(C).astype(np.uint8); L.idx = idx.astype(np.uint32)
    out = sum(len(m.lods[0].idx) for m in ms)
    if verbose: print(f'  {total} -> {out} triangles, split {sum(len(v) for v in chosen.values())} surfaces')
    atdm.write(dst, ms); return out
