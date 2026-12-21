"""rock_tone.py <src dir> <dst dir> Model:gamma:gain:contrast[:ao] ...  -- lighten and add contrast to vertex-coloured rocks.

Per vertex luminance L (0..1): L1 = gain * L**gamma, then L2 = med + (L1 - med) * contrast, where med is the
median of L1, then a height shade (AO: darker low down, brighter up top, and on
up-facing surfaces) adds form contrast; the colour is scaled by L2/L (hue kept), clamped. Only meshes whose looks are vertex-coloured.
"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm

def fix(src, dst, gamma, gain, contrast, ao=0.0):
    ms = atdm.read(src)
    for m in ms:
        if not m.looks or not all(lk['vert'] == 1 for lk in m.looks):
            continue
        for L in m.lods:
            if not len(L.col):
                continue
            c = L.col[:, :3].astype(np.float64) / 255.0
            lum = np.maximum(c @ [0.3, 0.55, 0.15], 1e-4)
            l1 = gain * lum ** gamma
            med = np.median(l1)
            l2 = med + (l1 - med) * contrast
            if ao:
                z = L.pos[:, 2].astype(np.float64); h = (z - z.min()) / max(np.ptp(z), 1e-6)
                up = L.nrm[:, 2].astype(np.float64) / 127.0
                l2 = l2 * (1 - ao + ao * (0.55 * np.sqrt(h) + 0.45 * (0.5 + 0.5 * up)) * 1.6)
            l2 = np.clip(l2, 0.02, 1.0)
            c2 = np.clip(c * (l2 / lum)[:, None], 0, 1)
            col = L.col.copy(); col[:, :3] = np.round(c2 * 255).astype(col.dtype); L.col[:] = col
    atdm.write(dst, ms)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    for a in sys.argv[3:]:
        n, *v = a.split(':')
        fix(os.path.join(src, n + '.atdm'), os.path.join(dst, n + '.atdm'), *map(float, v))
        print('done', n)
