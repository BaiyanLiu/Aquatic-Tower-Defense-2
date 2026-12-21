"""Quick software render of a whale .atdm with the Tail pivot posed (pitch in radians, as TDTower poses it).
python wrender.py <model.atdm> <name> <out.png> [view=side|top|rear|three|below] [tail_rad] [size]"""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import atdm, tbl

VIEWS = {'side': (90, 0), 'top': (0, 89), 'rear': (0, 12), 'three': (140, 25), 'below': (110, -30), 'game': (200, 50)}


def tail_rot(a):
    # FQuat(FVector::YAxisVector, a): x' = x cos a + z sin a ; z' = -x sin a + z cos a  (as UE's quat math)
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def gather(ms, name, tail=0.0, pivots=(1, 2, 3, 4), lod=0, tail_at=None):
    W = [list(w) for w in tbl.pivot_world(name)]
    if tail_at is not None: W[4] = list(tail_at)
    P, N, C, I = [], [], [], []; base = 0
    for m in ms:
        if m.pivot not in pivots or len(m.lods) <= lod or not len(m.lods[lod].pos): continue
        L = m.lods[lod]
        p = L.pos.astype(float); n = L.nrm[:, :3].astype(float) / 127
        if m.pivot == 4:
            R = tail_rot(tail); p = p @ R.T; n = n @ R.T
        p = p + W[m.pivot]
        P.append(p); N.append(n); C.append(L.col[:, :3].astype(float)); I.append(L.idx.astype(np.int64) + base); base += len(p)
    return np.vstack(P), np.vstack(N), np.vstack(C), np.vstack(I)


def render(P, N, C, I, out, view='side', size=900, box=None):
    yaw, pitch = VIEWS[view] if isinstance(view, str) else view
    y, t = np.radians(yaw), np.radians(-pitch)
    f = np.array([np.cos(t) * np.cos(y), np.cos(t) * np.sin(y), np.sin(t)])
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    sx, sy, sz = P @ r, P @ u, P @ f
    if box is None:
        lo = np.array([sx.min(), sy.min()]); hi = np.array([sx.max(), sy.max()])
    else:
        lo, hi = np.array(box[0]), np.array(box[1])
    scale = (size - 40) / (hi - lo).max()
    X = (sx - lo[0]) * scale + 20; Y = size - ((sy - lo[1]) * scale + 20)
    light = -f * 0.5 + u * 0.7 + r * 0.3; light /= np.linalg.norm(light)
    shade = np.clip(N @ light, 0, 1) * 0.75 + 0.3 + 0.25 * (1 - np.abs(N @ f)) ** 3
    col = C * shade[:, None]
    img = np.zeros((size, size, 3)) + [30, 60, 75]; zb = np.full((size, size), np.inf)
    # cull triangles fully outside
    for a, b, c in I:
        xs = np.array([X[a], X[b], X[c]]); ys = np.array([Y[a], Y[b], Y[c]])
        x0, x1 = int(max(0, np.floor(xs.min()))), int(min(size - 1, np.ceil(xs.max())))
        y0, y1 = int(max(0, np.floor(ys.min()))), int(min(size - 1, np.ceil(ys.max())))
        if x1 < x0 or y1 < y0: continue
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any(): continue
        z = w0 * sz[a] + w1 * sz[b] + w2 * sz[c]
        zz = zb[y0:y1 + 1, x0:x1 + 1]
        win = inside & (z < zz)
        if not win.any(): continue
        zz[win] = z[win]
        cc = w0[..., None] * col[a] + w1[..., None] * col[b] + w2[..., None] * col[c]
        img[y0:y1 + 1, x0:x1 + 1][win] = cc[win]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)


if __name__ == '__main__':
    a = sys.argv
    ms = atdm.read(a[1])
    P, N, C, I = gather(ms, a[2], float(a[5]) if len(a) > 5 else 0.0)
    render(P, N, C, I, a[3], a[4] if len(a) > 4 else 'side', int(a[6]) if len(a) > 6 else 700)
