"""whale_tail.py <src dir> <dst dir> Model...  -- taper the humpback tail stock into the flukes; tuck the Chorus calf in.

The baked whale body ended in a tall round bulb under the flukes (a "lump" where the body meets the fins).
For every vertex on the body pivot (pivot 1) behind x0 this maps each cross-section toward a slim tail stock
centred on the fluke plane:
    z' = zc_t(x) + (z - zc(x)) * s_z(x),  y' = yc_t(x) + (y - yc(x)) * s_y(x)
where zc/yc/hz/hy are the original body section centre and half sizes (from the biggest body piece),
t = smoothstep from x0 to x1 and the targets blend from the original section to (z_fluke, hz_end).
Normals go through the inverse-transpose of the numeric Jacobian of the map.

HumpbackChorus: the calf (mesh-2 pieces with centroid y < -23, plus mesh 9, its eyes) gets the same taper
in its own frame, then moves rigidly down and in so it rides against the mother's flank.
Not idempotent: run it on the original models only.
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
from comps import comps

BODY_PIVOT = 1
MOTHER = dict(x0=-6.0, x1=-42.0, zf=84.0, yf=0.0, hz_end=5.0, hy_end=5.5, power=0.8)
CALF = dict(x0=-22.0, x1=-42.0, zf=112.3, yf=-42.0, hz_end=2.6, hy_end=2.8, power=0.8)
CALF_MOVE = np.array([4.0, 10.0, -20.0])


def section_stats(P, lo, hi, step=1.5):
    xs = np.arange(lo, hi + step, step)
    zc, yc, hz, hy = [], [], [], []
    for x in xs:
        s = np.abs(P[:, 0] - x) < step
        if s.sum() < 6:
            zc.append(np.nan); yc.append(np.nan); hz.append(np.nan); hy.append(np.nan); continue
        q = P[s]
        zc.append((q[:, 2].min() + q[:, 2].max()) / 2); hz.append((q[:, 2].max() - q[:, 2].min()) / 2)
        yc.append((q[:, 1].min() + q[:, 1].max()) / 2); hy.append((q[:, 1].max() - q[:, 1].min()) / 2)
    a = [np.array(v) for v in (zc, yc, hz, hy)]
    for v in a:  # fill gaps toward the ends with the nearest known value
        ok = ~np.isnan(v)
        v[:] = np.interp(xs, xs[ok], v[ok])
    k = np.array([1, 2, 3, 2, 1.0]); k /= k.sum()
    a = [np.convolve(np.pad(v, 2, mode='edge'), k, 'valid') for v in a]
    return xs, a


def make_map(body, prm):
    x0, x1 = prm['x0'], prm['x1']
    xs, (zc, yc, hz, hy) = section_stats(body, body[:, 0].min() - 2, x0 + 4)
    i0 = np.searchsorted(xs, x0)
    hz0, hy0 = hz[min(i0, len(xs) - 1)], hy[min(i0, len(xs) - 1)]

    def f(p):
        x = p[..., 0]
        u = np.clip((x0 - x) / (x0 - x1), 0, 1)
        t = (u * u * (3 - 2 * u)) ** prm['power']
        zcx, ycx = np.interp(x, xs, zc), np.interp(x, xs, yc)
        hzx, hyx = np.maximum(np.interp(x, xs, hz), 1e-3), np.maximum(np.interp(x, xs, hy), 1e-3)
        hz_t = hzx * (1 - t) + np.minimum(prm['hz_end'], hzx) * t
        hy_t = hyx * (1 - t) + np.minimum(prm['hy_end'], hyx) * t
        # keep the stock no taller than the blend of the front section and the end size
        hz_t = np.minimum(hz_t, hz0 * (1 - t) + prm['hz_end'] * t)
        hy_t = np.minimum(hy_t, hy0 * (1 - t) + prm['hy_end'] * t)
        q = p.copy()
        q[..., 2] = zcx * (1 - t) + prm['zf'] * t + (p[..., 2] - zcx) * np.minimum(1, hz_t / hzx)
        q[..., 1] = ycx * (1 - t) + prm['yf'] * t + (p[..., 1] - ycx) * np.minimum(1, hy_t / hyx)
        return q
    return f


def apply(L, sel, f, W):
    """Deform verts sel (bool) of lod L, given in pivot space with world offset W."""
    if not sel.any():
        return
    p = L.pos[sel].astype(np.float64) + W
    q = f(p)
    e = 0.05
    J = np.zeros((len(p), 3, 3))
    for k in range(3):
        d = np.zeros(3); d[k] = e
        J[:, :, k] = (f(p + d) - f(p - d)) / (2 * e)
    n = L.nrm[sel, :3].astype(np.float64) / 127.0
    Jit = np.linalg.inv(J).transpose(0, 2, 1)
    n2 = np.einsum('nij,nj->ni', Jit, n)
    n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
    L.pos[sel] = (q - W).astype(L.pos.dtype)
    nn = L.nrm.copy()
    nn[sel, :3] = np.clip(np.round(n2 * 127), -127, 127).astype(nn.dtype)
    L.nrm[:] = nn


def calf_masks(ms, L, mi):
    if mi == 9:
        return np.ones(len(L.pos), bool)
    if mi != 2:
        return np.zeros(len(L.pos), bool)
    k, lab = comps(L)
    cy = np.zeros(k)
    cnt = np.bincount(lab, minlength=k)
    np.add.at(cy, lab, L.pos[:, 1])
    cy /= np.maximum(cnt, 1)
    return cy[lab] < -23


def fix(src, dst, name):
    import tbl
    W = tbl.pivot_world(name)
    ms = atdm.read(src)
    chorus = name == 'HumpbackChorus'
    for lod in range(3):
        # body = biggest piece on the body pivot (mother only)
        best = None
        masks = {}
        for mi, m in enumerate(ms):
            if m.pivot != BODY_PIVOT or len(m.lods) <= lod or not len(m.lods[lod].pos):
                continue
            L = m.lods[lod]
            calf = calf_masks(ms, L, mi) if chorus else np.zeros(len(L.pos), bool)
            masks[mi] = calf
            if not m.solid:
                continue
            k, lab = comps(L)
            cnt = np.bincount(lab, minlength=k)
            for c in np.argsort(-cnt)[:3]:
                s = (lab == c) & ~calf
                if s.sum() and (best is None or s.sum() > best[0]):
                    best = (s.sum(), mi, s)
        body = ms[best[1]].lods[lod].pos[best[2]].astype(np.float64) + W[BODY_PIVOT]
        f = make_map(body, MOTHER)
        if chorus:
            cm = masks[2]
            L2 = ms[2].lods[lod]
            k, lab = comps(L2)
            cnt = np.bincount(lab, minlength=k)
            cb = max(set(lab[cm]), key=lambda c: cnt[c])
            calf_body = L2.pos[lab == cb].astype(np.float64) + W[BODY_PIVOT]
            g = make_map(calf_body, CALF)
            gm = lambda p, g=g: g(p) + CALF_MOVE
        for mi, calf in masks.items():
            L = ms[mi].lods[lod]
            apply(L, ~calf, f, W[BODY_PIVOT])
            if chorus and calf.any():
                apply(L, calf, gm, W[BODY_PIVOT])
    atdm.write(dst, ms)


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    src, dst = sys.argv[1], sys.argv[2]
    for n in sys.argv[3:]:
        fix(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'), n)
        print('done', n)
