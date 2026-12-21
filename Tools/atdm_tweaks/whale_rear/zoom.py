"""zoom.py <model.atdm> <name> <out.png> <xmin> <xmax> -- side/top/three/below of the tail region at rest and at both swing ends"""
import sys, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wrender, atdm
a = sys.argv
ms = atdm.read(a[1]); name = a[2]; x0, x1 = float(a[4]), float(a[5])
poses = [float(v) for v in (a[6].split(',') if len(a) > 6 else ['0', '0.22', '-0.37'])]
views = a[7].split(',') if len(a) > 7 else ['side', 'top', 'three', 'below']
tiles = []
for v in views:
    row = []
    for t in poses:
        P, N, C, I = wrender.gather(ms, name, t)
        keep = (P[I].mean(1)[:, 0] > x0) & (P[I].mean(1)[:, 0] < x1)
        I2 = I[keep]; u, inv = np.unique(I2, return_inverse=True)
        wrender.render(P[u], N[u], C[u], inv.reshape(-1, 3), 'tmp_zoom.png', v, 420)
        row.append(Image.open('tmp_zoom.png').copy())
    tiles.append(row)
os.remove('tmp_zoom.png')
o = Image.new('RGB', (420 * len(poses), 420 * len(views)))
for r, row in enumerate(tiles):
    for c, im in enumerate(row): o.paste(im, (c * 420, r * 420))
o.save(a[3])
