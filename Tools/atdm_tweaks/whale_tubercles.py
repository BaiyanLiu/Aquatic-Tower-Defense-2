"""whale_tubercles.py <src dir> <dst dir> Model...  -- seat the humpbacks' head tubercles on the skin.

The ten head tubercles (two rows of five spheres, r ~1.6, on the body pivot) were baked at one height (z 91-92) while the
head's top falls away behind the blowhole and rises toward the snout, so the back pair floated ~2.5 units above the
skin and the middle pairs sank in (on Sonar and Chorus nearly to their tops).
For every LOD this:
  * finds the spheres (small round pieces of the body mesh on top of the head) and the skin (the biggest piece);
  * respaces each row (the spheres on one side of the centre line, which runs slantwise toward the snout) evenly by
    arc length along the skin's top under the row's (x, y) line, keeping the first and last sphere's (x, y) (LOD 0 picks the places; every LOD uses them);
  * moves each sphere to the closest skin point there and lifts it along the interpolated skin normal so that a third
    of its radius is buried, turning it so its flat (shortest) axis follows the normal.
Small flecks stuck on a sphere move with it. Sizes, colours and count are unchanged. Idempotent in effect (re-running re-seats the same places).
"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'eyes_detail'))
import atdm
from comps import comps

BODY = 1
EMBED = 1.0 / 3.0


def closest_on_tris(p, A, B, C):
    """closest point on each triangle (A,B,C rows) to point p; returns points and barycentrics"""
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    n = len(A)
    bary = np.zeros((n, 3))
    den = np.where(np.abs(va + vb + vc) < 1e-12, 1e-12, va + vb + vc)
    v = vb / den; w = vc / den
    bary[:] = np.stack([1 - v - w, v, w], 1)
    # regions
    m = (d1 <= 0) & (d2 <= 0); bary[m] = [1, 0, 0]
    m2 = (d3 >= 0) & (d4 <= d3); bary[m2 & ~m] = [0, 1, 0]
    m3 = (d6 >= 0) & (d5 <= d6); bary[m3 & ~m & ~m2] = [0, 0, 1]
    done = m | m2 | m3
    m4 = (vc <= 0) & (d1 >= 0) & (d3 <= 0) & ~done
    t = d1 / np.where(np.abs(d1 - d3) < 1e-12, 1e-12, d1 - d3); bary[m4] = np.stack([1 - t, t, 0 * t], 1)[m4]; done |= m4
    m5 = (vb <= 0) & (d2 >= 0) & (d6 <= 0) & ~done
    t = d2 / np.where(np.abs(d2 - d6) < 1e-12, 1e-12, d2 - d6); bary[m5] = np.stack([1 - t, 0 * t, t], 1)[m5]; done |= m5
    m6 = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0) & ~done
    t = (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-12, 1e-12, (d4 - d3) + (d5 - d6))
    bary[m6] = np.stack([0 * t, 1 - t, t], 1)[m6]
    q = A * bary[:, :1] + B * bary[:, 1:2] + C * bary[:, 2:3]
    return q, bary


class Skin:
    def __init__(self, P, N, tris):
        self.P, self.N, self.T = P, N, tris
        self.A, self.B, self.C = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]
        self.cen = (self.A + self.B + self.C) / 3

    def closest(self, p):
        near = np.where(np.linalg.norm(self.cen - p, axis=1) < 12)[0]
        q, bary = closest_on_tris(p, self.A[near], self.B[near], self.C[near])
        d = np.linalg.norm(q - p, axis=1); j = d.argmin()
        t = self.T[near[j]]
        n = (self.N[t] * bary[j][:, None]).sum(0)
        fn = np.cross(self.B[near[j]] - self.A[near[j]], self.C[near[j]] - self.A[near[j]])
        fn /= max(np.linalg.norm(fn), 1e-12)
        if np.dot(fn, n) < 0:   # files wind clockwise about the outward normal
            fn = -fn
        if np.linalg.norm(n) < 1e-6:
            n = fn
        return q[j], n / np.linalg.norm(n)

    def top(self, x, y):
        """highest skin point on the vertical line (x, y)"""
        A, B, C = self.A, self.B, self.C
        sel = (np.minimum(np.minimum(A[:, 0], B[:, 0]), C[:, 0]) <= x) & (np.maximum(np.maximum(A[:, 0], B[:, 0]), C[:, 0]) >= x) & \
              (np.minimum(np.minimum(A[:, 1], B[:, 1]), C[:, 1]) <= y) & (np.maximum(np.maximum(A[:, 1], B[:, 1]), C[:, 1]) >= y)
        a, b, c = A[sel][:, :2], B[sel][:, :2], C[sel][:, :2]
        d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
        ok = np.abs(d) > 1e-12
        l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / np.where(ok, d, 1)
        l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / np.where(ok, d, 1)
        l3 = 1 - l1 - l2
        ins = ok & (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
        if not ins.any():
            return None
        z = l1 * A[sel][:, 2] + l2 * B[sel][:, 2] + l3 * C[sel][:, 2]
        return z[ins].max()


def find(L):
    k, lab = comps(L)
    P = L.pos.astype(np.float64)
    cnt = np.bincount(lab, minlength=k)
    cen = np.stack([np.bincount(lab, weights=P[:, j], minlength=k) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    skin = max((c for c in range(k) if cen[c, 1] > -23), key=lambda c: cnt[c])
    pieces = []
    for c in range(k):
        if c == skin or cnt[c] < 4 or not (cen[c, 0] > 12 and cen[c, 2] > 85 and 3 < abs(cen[c, 1]) < 14):
            continue
        pieces.append(c)
    # a sphere may be stored as several pieces (unwelded seams): group pieces whose centres are close
    groups = []
    for c in pieces:
        for g in groups:
            if np.linalg.norm(cen[g[0]] - cen[c]) < 1.0:
                g.append(c); break
        else:
            groups.append([c])
    spheres = []
    for g in groups:
        sel = np.isin(lab, g)
        q = P[sel]; cc = q.mean(0)
        r = np.linalg.norm(q - cc, axis=1)
        sv = np.linalg.svd(q - cc, compute_uv=False)
        if 1.2 < r.max() < 2.0 and r.std() / r.mean() < 0.15 and sv[2] / sv[0] > 0.6:
            spheres.append(g)
    return lab, P, skin, spheres


def run(src, dst, name):
    ms = atdm.read(src)
    mi = [i for i, m in enumerate(ms) if m.pivot == BODY and m.solid and len(m.lods[0].pos) > 5000][0]
    m = ms[mi]
    targets = None
    for lod, L in enumerate(m.lods):
        lab, P, skin_c, spheres = find(L)
        sm = lab == skin_c
        idx = np.where(sm)[0]
        remap = -np.ones(len(P), np.int64); remap[idx] = np.arange(len(idx))
        tri = L.idx.astype(np.int64)
        tri = remap[tri[np.all(sm[tri], axis=1)]]
        skin = Skin(P[idx], L.nrm[idx, :3].astype(np.float64) / 127.0, tri)
        spheres = [tuple(g) for g in spheres]
        if targets is not None:
            # coarser LODs: the pieces whose centres sit where LOD 0's spheres were (low-poly spheres are less round)
            k = lab.max() + 1
            cnt = np.bincount(lab, minlength=k)
            cc_all = np.stack([np.bincount(lab, weights=P[:, j], minlength=k) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
            spheres = []
            for o in orig:
                g = tuple(int(c) for c in np.where(np.linalg.norm(cc_all - o, axis=1) < 1.0)[0] if c != skin_c)
                assert g, (lod, o)
                spheres.append(g)
        cen = {c: P[np.isin(lab, c)].mean(0) for c in spheres}
        if targets is None:
            # rows: one per side, ordered by x; evenly spaced by arc length along the top line at the row's mean y
            targets = []
            for side in (-1, 1):
                row = sorted([c for c in spheres if np.sign(cen[c][1]) == side], key=lambda c: cen[c][0])
                if len(row) < 2:
                    continue
                # the row runs along the polyline of its spheres' (x, y); sample the skin's top along it
                xy = np.array([cen[c][:2] for c in row])
                seg = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))])
                u = np.linspace(0, seg[-1], 500)
                px, py = np.interp(u, seg, xy[:, 0]), np.interp(u, seg, xy[:, 1])
                zs = np.array([skin.top(a, b) for a, b in zip(px, py)], dtype=float)
                ok = ~np.isnan(zs)
                u, px, py, zs = u[ok], px[ok], py[ok], zs[ok]
                s = np.concatenate([[0], np.cumsum(np.sqrt(np.diff(px) ** 2 + np.diff(py) ** 2 + np.diff(zs) ** 2))])
                for i, c in enumerate(row):
                    st = s[-1] * i / (len(row) - 1)
                    targets.append((side, i, np.array([np.interp(st, s, px), np.interp(st, s, py), np.interp(st, s, zs)])))
            orig = [cen[c] for c in spheres]
            rows0 = {side: sorted([c for c in spheres if np.sign(cen[c][1]) == side], key=lambda c: cen[c][0]) for side in (-1, 1)}
            print(f'{name}: {len(spheres)} spheres, rows of ' + ', '.join(str(len(r)) for r in rows0.values()))
        rows = {side: sorted([c for c in spheres if np.sign(cen[c][1]) == side], key=lambda c: cen[c][0]) for side in (-1, 1)}
        assert sum(len(r) for r in rows.values()) == len(targets), (lod, len(spheres), len(targets))
        pos = L.pos.astype(np.float64).copy(); nrm = L.nrm.copy()
        # small pieces stuck on a sphere (Sonar and Chorus have a pale fleck on each one's front) go with it
        k = lab.max() + 1
        cnt = np.bincount(lab, minlength=k)
        cc_all = np.stack([np.bincount(lab, weights=P[:, j], minlength=k) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
        taken = set(c for g in spheres for c in g) | {skin_c}
        moved_extra = 0
        for side, i, tp in targets:
            c = rows[side][i]
            q = P[np.isin(lab, c)]; cc = cen[c]
            extra = [e for e in range(k) if e not in taken and cnt[e] < 60 and np.linalg.norm(cc_all[e] - cc) < 1.7
                     and np.ptp(P[lab == e], 0).max() < 1.3]
            moved_extra += len(extra)
            sel = np.isin(lab, list(c) + extra)
            # radius along the sphere's shortest axis (it is a little flattened) and its axes
            u, sv, vt = np.linalg.svd(q - cc, full_matrices=False)
            short = vt[2]
            if short[2] < 0:
                short = -short
            rad_n = np.abs((q - cc) @ short).max()
            sp, sn = skin.closest(tp)
            # turn the flat axis onto the normal
            v = np.cross(short, sn); s_ = np.linalg.norm(v); co = np.dot(short, sn)
            if s_ < 1e-9:
                R = np.eye(3)
            else:
                K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]) / s_
                ang = np.arctan2(s_, co)
                R = np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K
            newc = sp + sn * rad_n * (1 - EMBED)
            pos[sel] = (P[sel] - cc) @ R.T + newc
            n = L.nrm[sel, :3].astype(np.float64) @ R.T
            nrm[sel, :3] = np.clip(np.round(n), -127, 127).astype(nrm.dtype)
            if lod == 0:
                dz = np.dot(cc - skin.closest(cc)[0], skin.closest(cc)[1])
                print(f'  lod0 sphere ({cc[0]:.2f}, {cc[1]:.2f}, {cc[2]:.2f}) centre {dz:+.2f} off skin -> ({newc[0]:.2f}, {newc[1]:.2f}, {newc[2]:.2f}), '
                      f'r {rad_n:.2f}, lift {rad_n * (1 - EMBED):.2f}')
        L.pos = pos.astype('<f4'); L.nrm = nrm
        print(f'  lod {lod}: moved {len(spheres)} spheres and {moved_extra} flecks on them')
    atdm.write(dst, ms)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    for name in sys.argv[3:]:
        run(os.path.join(src, name + '.atdm'), os.path.join(dst, name + '.atdm'), name)
