"""whale_fluke_mirror.py <src dir> <dst dir> Model...  -- make the humpback flukes (Tail pivot 4) symmetric.

In HumpbackSonar and HumpbackChorus the +y lobe of the flukes had a filled-in leading edge by the root
(at 5 units behind the joint it reached y 16.5 against 6.9 on the -y side), so that lobe covered ~8% more
area and looked larger. This keeps the -y half of every pivot-4 mesh in every LOD (clipped exactly at y = 0;
cut vertices interpolate position, normal and colour) and mirrors it onto +y with the winding reversed.
Vertices on the centre plane are shared by both halves and get their normal's y zeroed.
Idempotent (mirroring a symmetric mesh gives it back), but run it on the originals to be safe.
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm

TAIL_PIVOT = 4
EPS = 1e-4


def mirror_lod(L):
    P = L.pos.astype(np.float64).copy()
    N = L.nrm.astype(np.float64).copy()
    C = L.col.astype(np.float64).copy()
    P[np.abs(P[:, 1]) < EPS, 1] = 0.0
    pos, nrm, col = list(P), list(N), list(C)
    cut = {}

    def cut_vert(a, b):
        key = (min(a, b), max(a, b))
        if key in cut:
            return cut[key]
        ya, yb = P[a, 1], P[b, 1]
        t = ya / (ya - yb)
        p = P[a] + (P[b] - P[a]) * t
        p[1] = 0.0
        n = N[a] + (N[b] - N[a]) * t
        c = C[a] + (C[b] - C[a]) * t
        c[3] = C[a, 3] if t < 0.5 else C[b, 3]
        pos.append(p); nrm.append(n); col.append(c)
        cut[key] = len(pos) - 1
        return cut[key]

    tris = []
    for tri in L.idx:
        poly = []
        for k in range(3):
            a, b = int(tri[k]), int(tri[(k + 1) % 3])
            ina, inb = P[a, 1] <= 0, P[b, 1] <= 0
            if ina:
                poly.append(a)
            if ina != inb and P[a, 1] != 0 and P[b, 1] != 0:
                poly.append(cut_vert(a, b))
        if len(poly) < 3:
            continue
        for k in range(1, len(poly) - 1):
            t = (poly[0], poly[k], poly[k + 1])
            if len(set(t)) == 3:
                tris.append(t)
    tris = np.array(tris, np.int64)
    used = np.unique(tris)
    pos, nrm, col = np.array(pos), np.array(nrm), np.array(col)
    remap = -np.ones(len(pos), np.int64)
    remap[used] = np.arange(len(used))
    pos, nrm, col, tris = pos[used], nrm[used], col[used], remap[tris]
    on = np.abs(pos[:, 1]) < EPS
    pos[on, 1] = 0.0
    # normals on the centre plane: no sideways part
    n3 = nrm[:, :3]
    n3[on, 1] = 0.0
    n3 /= np.maximum(np.linalg.norm(n3, axis=1, keepdims=True), 1e-9)
    n3 *= 127.0
    nrm[:, :3] = n3
    # mirrored half
    nv = len(pos)
    mi = np.where(on, np.arange(nv), 0)
    off = ~on
    mi[off] = nv + np.arange(off.sum())
    mpos = pos[off].copy(); mpos[:, 1] *= -1
    mnrm = nrm[off].copy(); mnrm[:, 1] *= -1
    mcol = col[off].copy()
    mtris = mi[tris][:, [0, 2, 1]]
    out = atdm.Lod()
    out.pos = np.vstack([pos, mpos]).astype('<f4')
    out.nrm = np.clip(np.round(np.vstack([nrm, mnrm])), -127, 127).astype('i1')
    out.col = np.clip(np.round(np.vstack([col, mcol])), 0, 255).astype('u1')
    out.idx = np.vstack([tris, mtris]).astype('<u4')
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    for name in sys.argv[3:]:
        ms = atdm.read(os.path.join(src, name + '.atdm'))
        for mi, m in enumerate(ms):
            if m.pivot != TAIL_PIVOT:
                continue
            for li, L in enumerate(m.lods):
                if not len(L.pos):
                    continue
                m.lods[li] = mirror_lod(L)
                print(f'{name} mesh {mi} lod {li}: {len(L.pos)} -> {len(m.lods[li].pos)} verts, {len(L.idx)} -> {len(m.lods[li].idx)} tris')
        atdm.write(os.path.join(dst, name + '.atdm'), ms)


if __name__ == '__main__':
    main()
