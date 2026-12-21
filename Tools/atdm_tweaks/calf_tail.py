"""calf_tail.py <src HumpbackChorus.atdm> <dst HumpbackChorus.atdm>  -- give the Chorus calf a scaled copy of its mother's tail.

Run it after whale_fluke_mirror.py, on a file whose calf still has its two old fluke lobes (not idempotent).

T(p) = S * (p - A_m) + A_c maps the mother's frame onto the calf's: S is the calf/mother body size ratio and
the anchors are the centres of matching body sections (mother x = XM0, calf x = XC0), so the two sections line up.
Per LOD:
  * the calf's old fluke lobes and the skin bumps on its rear (behind XC0) are removed;
  * every calf body vertex behind XC0 + BLEND (LOD 2 copies LOD 1's move) is moved section by section onto T(mother's rear body): the calf's
    [tip, XC0] runs over the mother's [tip, XM0], each section's centre and half height/width become the mother's
    (scaled); a smoothstep blends to the untouched calf body over BLEND. Normals follow the map's Jacobian and the
    colours are blended to the mother's (matched by section coordinates);
  * the mother's rear skin bumps are copied through T and re-seated on the calf's new skin;
  * the mother's flukes (Tail pivot mesh) are copied through T, in the pose the game holds them at rest
    (pitch REST_PITCH about the Tail pivot), as a new mesh on the body pivot: the calf's tail does not wag.
"""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'eyes_detail'))
import atdm, tbl
from comps import comps

NAME = 'HumpbackChorus'
BODY, TAIL = 1, 4
BODY_MESH = 2
REST_PITCH = -0.6         # TDTower: FQuat(Y, -0.6 + wag)
XM0, XC0 = -30.0, -31.0   # matching sections
BLEND = 5.0
CALF_Y = -23.0            # calf pieces have centroid y below this


def tail_rot(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def sections(P, lo, hi, step=1.0, yc_fixed=None):
    xs = np.arange(lo, hi + step, step)
    zc, yc, hz, hy = [], [], [], []
    for x in xs:
        q = P[np.abs(P[:, 0] - x) < step * 0.75]
        if len(q) < 4:
            zc.append(np.nan); yc.append(np.nan); hz.append(np.nan); hy.append(np.nan); continue
        zc.append((q[:, 2].min() + q[:, 2].max()) / 2); hz.append((q[:, 2].max() - q[:, 2].min()) / 2)
        yc.append((q[:, 1].min() + q[:, 1].max()) / 2); hy.append((q[:, 1].max() - q[:, 1].min()) / 2)
    a = [np.array(v) for v in (zc, yc, hz, hy)]
    for v in a:
        ok = ~np.isnan(v)
        v[:] = np.interp(xs, xs[ok], v[ok])
    k = np.array([1, 2, 3, 2, 1.0]); k /= k.sum()
    a = [np.convolve(np.pad(v, 2, mode='edge'), k, 'valid') for v in a]
    if yc_fixed is not None:
        a[1][:] = yc_fixed
    return xs, a


def nearest(A, B):
    """index into B of the nearest point to each row of A (chunked brute force)"""
    out = np.empty(len(A), np.int64)
    for i in range(0, len(A), 2048):
        d = ((A[i:i + 2048, None, :] - B[None, :, :]) ** 2).sum(-1)
        out[i:i + 2048] = d.argmin(1)
    return out


def comp_info(L, W):
    k, lab = comps(L)
    P = L.pos.astype(np.float64) + W
    cnt = np.bincount(lab, minlength=k)
    cen = np.stack([np.bincount(lab, weights=P[:, j], minlength=k) for j in range(3)], 1) / np.maximum(cnt, 1)[:, None]
    return k, lab, P, cnt, cen


def run(src, dst):
    W = np.array(tbl.pivot_world(NAME), np.float64)
    ms = atdm.read(src)
    tail_mesh = [m for m in ms if m.pivot == TAIL][0]
    bm = ms[BODY_MESH]
    assert bm.pivot == BODY
    new_tail = atdm.Mesh()
    new_tail.pivot, new_tail.solid = BODY, tail_mesh.solid
    new_tail.looks = [dict(l) for l in tail_mesh.looks]
    new_tail.palette = [list(p) for p in tail_mesh.palette]
    new_tail.lods = []
    log = []
    S = None
    for lod, L in enumerate(bm.lods):
        k, lab, P, cnt, cen = comp_info(L, W[BODY])
        order = np.argsort(-cnt)
        mom = [c for c in order if cen[c, 1] > CALF_Y][0]
        calf = [c for c in order if cen[c, 1] < CALF_Y][0]
        Pm = P[lab == mom]; Pc = P[lab == calf]
        yc_calf = (Pc[Pc[:, 0] < -25, 1].min() + Pc[Pc[:, 0] < -25, 1].max()) / 2
        tip_m, tip_c = Pm[:, 0].min(), Pc[:, 0].min()
        if lod < 2:
            # section stats of this LOD (LOD 2 is too sparse for clean slices: it copies LOD 1's move below)
            tip_m0, tip_c0 = tip_m, tip_c
            xm, (zcm, _, hzm, hym) = sections(Pm, tip_m, -10.0, yc_fixed=0.0)
            xc, (zcc, ycc, hzc, hyc) = sections(Pc, tip_c, -12.0)
        if S is None:
            # body size ratio: length and height of the body behind the flippers' roots
            Lm = Pm[np.abs(Pm[:, 1]) < 2, 0]; Lc = Pc[np.abs(Pc[:, 1] - yc_calf) < 2, 0]
            Hm = Pm[np.abs(Pm[:, 1]) < 2, 2]; Hc = Pc[np.abs(Pc[:, 1] - yc_calf) < 2, 2]
            S = 0.5 * (np.ptp(Lc) / np.ptp(Lm) + np.ptp(Hc) / np.ptp(Hm))
            A_m = np.array([XM0, 0.0, np.interp(XM0, xm, zcm)])
            A_c = np.array([XC0, yc_calf, np.interp(XC0, xc, zcc)])
            log.append(f'scale {S:.4f}  mother anchor {A_m.round(2)}  calf anchor {A_c.round(2)}')
        T = lambda p: S * (p - A_m) + A_c
        # this LOD's tip runs to the mother's tip; its sections are looked up at the matching LOD 0 place
        stretch = (XM0 - tip_m0) / (XC0 - tip_c)
        to0 = (XC0 - tip_c0) / (XC0 - tip_c)

        def f(p):
            x = p[..., 0]
            behind = x < XC0
            x_m = np.where(behind, XM0 + (x - XC0) * stretch, XM0 + (x - XC0) / S)
            x0 = np.where(behind, XC0 + (x - XC0) * to0, x)
            zcx, ycx = np.interp(x0, xc, zcc), np.interp(x0, xc, ycc)
            hzx, hyx = np.maximum(np.interp(x0, xc, hzc), 0.6), np.maximum(np.interp(x0, xc, hyc), 0.6)
            tz = A_c[2] + S * (np.interp(x_m, xm, zcm) - A_m[2])
            q = np.empty_like(p)
            q[..., 0] = np.where(behind, A_c[0] + S * (x_m - A_m[0]), x)
            q[..., 2] = tz + (p[..., 2] - zcx) * S * np.interp(x_m, xm, hzm) / hzx
            q[..., 1] = A_c[1] + (p[..., 1] - ycx) * S * np.interp(x_m, xm, hym) / hyx
            u = np.clip((XC0 + BLEND - x) / BLEND, 0, 1)
            w = (u * u * (3 - 2 * u))[..., None]
            return p * (1 - w) + q * w

        # --- which vertices: calf body behind the blend start; calf rear bumps; old lobes
        is_calf = cen[:, 1] < CALF_Y
        lobes = [c for c in range(k) if is_calf[c] and c != calf and cnt[c] > 60 and cen[c, 0] < XC0]
        bumps_rm = [c for c in range(k) if is_calf[c] and c != calf and c not in lobes and cen[c, 0] < XC0]
        bumps_mv = [c for c in range(k) if is_calf[c] and c != calf and c not in lobes and XC0 <= cen[c, 0] < XC0 + BLEND + 1]
        body_sel = (lab == calf) & (P[:, 0] < XC0 + BLEND)
        p = P[body_sel]
        q = f(p)
        e = 0.03
        J = np.zeros((len(p), 3, 3))
        for a in range(3):
            d = np.zeros(3); d[a] = e
            J[:, :, a] = (f(p + d) - f(p - d)) / (2 * e)
        n = L.nrm[body_sel, :3].astype(np.float64) / 127.0
        n2 = np.einsum('nij,nj->ni', np.linalg.inv(J).transpose(0, 2, 1), n)
        n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
        # colours: mother's at the same section coordinates
        def sec_coords_m(r):
            xr = r[:, 0]
            return np.stack([xr / 4.0, r[:, 1] / np.interp(xr, xm, hym), (r[:, 2] - np.interp(xr, xm, zcm)) / np.interp(xr, xm, hzm)], 1)
        back = (q - A_c) / S + A_m  # T^-1
        rear_m = Pm[:, 0] < XM0 + 12
        mi_all = np.where(lab == mom)[0][rear_m]
        nn = nearest(sec_coords_m(back), sec_coords_m(Pm[rear_m]))
        u = np.clip((XC0 + BLEND - p[:, 0]) / BLEND, 0, 1)
        wcol = (u * u * (3 - 2 * u))[:, None]
        cm = L.col[mi_all[nn], :3].astype(np.float64)
        cc = L.col[body_sel, :3].astype(np.float64)
        newcol = np.clip(np.round(cc * (1 - wcol) + cm * wcol), 0, 255)
        if lod < 2:
            lod0 = (p.copy(), q - p, n2.copy(), newcol.copy())
        else:
            # LOD 2: too few vertices for clean section slices, so it follows LOD 1's move
            # (inverse-distance blend of the 4 nearest LOD 1 vertices), and takes its normals and colours
            p0, d0, n0, c0 = lod0
            dd = ((p[:, None, :] - p0[None, :, :]) ** 2).sum(-1)
            nb = np.argsort(dd, 1)[:, :4]
            wt = 1.0 / (np.take_along_axis(dd, nb, 1) + 1e-4)
            wt /= wt.sum(1, keepdims=True)
            q = p + (d0[nb] * wt[..., None]).sum(1)
            nt = (n0[nb] * wt[..., None]).sum(1)
            n2 = n * (1 - wcol) + nt * wcol
            n2 /= np.maximum(np.linalg.norm(n2, axis=1, keepdims=True), 1e-9)
            newcol = np.clip(np.round(cc * (1 - wcol) + (c0[nb] * wt[..., None]).sum(1) * wcol), 0, 255)

        pos = L.pos.astype(np.float64).copy(); nrm = L.nrm.copy(); col = L.col.copy()
        pos[body_sel] = q - W[BODY]
        nrm[body_sel, :3] = np.clip(np.round(n2 * 127), -127, 127).astype(nrm.dtype)
        col[body_sel, :3] = newcol.astype(col.dtype)
        # bumps in the blend zone ride with their nearest body vertex
        disp = q - p
        for c in bumps_mv:
            s_ = lab == c
            j = nearest(cen[c][None], p)[0]
            pos[s_] += disp[j]
        # deformed calf body (for seating copied bumps)
        Pc_new = pos[lab == calf] + W[BODY]
        Nc_new = nrm[lab == calf, :3].astype(np.float64) / 127.0
        Nm = L.nrm[lab == mom, :3].astype(np.float64) / 127.0
        # mother's rear bumps through T
        add_P, add_N, add_C, add_I = [], [], [], []
        base = len(pos)
        m_bumps = [c for c in range(k) if not is_calf[c] and c != mom and cnt[c] < 200 and cen[c, 0] < XM0]
        for c in m_bumps:
            idx = np.where(lab == c)[0]
            jm = nearest(cen[c][None], Pm)[0]
            dm = np.dot(cen[c] - Pm[jm], Nm[jm])
            tc = T(cen[c])
            jc = nearest(tc[None], Pc_new)[0]
            tc_seat = Pc_new[jc] + Nc_new[jc] * dm * S
            # keep the tangential place from T, the height off the skin from the mother
            off = tc_seat - tc
            off = Nc_new[jc] * np.dot(off, Nc_new[jc])
            vp = T(P[idx]) + off
            remap = {int(v): base + i for i, v in enumerate(idx)}
            tri = L.idx[np.all(np.isin(L.idx, idx), axis=1)]
            add_P.append(vp - W[BODY]); add_N.append(L.nrm[idx]); add_C.append(L.col[idx])
            add_I.append(np.vectorize(remap.get)(tri) if len(tri) else np.zeros((0, 3), np.int64))
            base += len(idx)
        # drop the old lobes and rear bumps
        drop = np.isin(lab, lobes + bumps_rm)
        keep = ~drop
        newidx = -np.ones(len(pos), np.int64); newidx[keep] = np.arange(keep.sum())
        tri = L.idx.astype(np.int64)
        tri = tri[np.all(keep[tri], axis=1)]
        tri = newidx[tri]
        off = keep.sum() - len(pos)
        out = atdm.Lod()
        out.pos = np.vstack([pos[keep]] + add_P).astype('<f4')
        out.nrm = np.vstack([nrm[keep]] + add_N).astype('i1')
        out.col = np.vstack([col[keep]] + add_C).astype('u1')
        out.idx = np.vstack([tri] + [a + off for a in add_I]).astype('<u4')
        bm.lods[lod] = out
        log.append(f'lod {lod}: removed {len(lobes)} lobes + {len(bumps_rm)} bumps ({drop.sum()} verts), moved {body_sel.sum()} body verts, '
                   f'copied {len(m_bumps)} bumps; calf tip {tip_c:.2f}, mother tip {tip_m:.2f}, calf y {yc_calf:.2f}')
        # flukes
        TL = tail_mesh.lods[min(lod, len(tail_mesh.lods) - 1)]
        R = tail_rot(REST_PITCH)
        tp = TL.pos.astype(np.float64) @ R.T + W[TAIL]
        tn = TL.nrm[:, :3].astype(np.float64) @ R.T
        NL = atdm.Lod()
        NL.pos = (T(tp) - W[BODY]).astype('<f4')
        nrm4 = TL.nrm.copy(); nrm4[:, :3] = np.clip(np.round(tn), -127, 127).astype(nrm4.dtype)
        NL.nrm = nrm4; NL.col = TL.col.copy(); NL.idx = TL.idx.copy()
        new_tail.lods.append(NL)
        fp = NL.pos.astype(np.float64) + W[BODY]
        log.append(f'        flukes {len(fp)} verts, x {fp[:, 0].min():.2f}..{fp[:, 0].max():.2f} y {fp[:, 1].min():.2f}..{fp[:, 1].max():.2f} z {fp[:, 2].min():.2f}..{fp[:, 2].max():.2f}')
    ms.append(new_tail)
    atdm.write(dst, ms)
    print('\n'.join(log))


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
