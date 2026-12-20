"""python Tools/sawfish_replace/raster.py <model.atdm> <out.png> [yaw] [pitch] [xmin] [pivots]
A quick software render of a baked model's LOD0 (orthographic, z-buffered, lambert plus a little rim light) from any angle,
for close-ups the in-game gallery's high camera can't give, such as a shark's mouth from below and to the side.
Pivots (default 1,3,4,5) are drawn at their rest pose in Anim space; xmin crops to parts in front of that x."""
import os, sys, numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'atdm_tweaks'))
import atdm

PIVOTS = {0: (0, 0, -16), 1: (0, 0, 0), 3: (32, 0, 10), 4: (6, -15, 7), 5: (6, 15, 7), 6: (-42, 0, 26)}
# other models: ATD_PIVOTS='2:0,-14,0;3:0,14,0' gives pivot offsets in the Body's space
if os.environ.get('ATD_PIVOTS'):
	PIVOTS = {1: (0, 0, 0)}
	for kv in os.environ['ATD_PIVOTS'].split(';'):
		k, v = kv.split(':'); PIVOTS[int(k)] = tuple(float(t) for t in v.split(','))


def render(path, out, yaw=30.0, pitch=-15.0, xmin=-999.0, pivots=(1, 3, 4, 5), size=900):
	P, N, C, I = [], [], [], []; base = 0
	for m in atdm.read(path):
		if m.pivot not in pivots: continue
		L = m.lods[0]
		p = L.pos.astype(float) + PIVOTS.get(m.pivot, (0, 0, 0))
		keep = p[L.idx].mean(1)[:, 0] > xmin
		P.append(p); N.append(L.nrm[:, :3].astype(float) / 127); C.append(L.col[:, :3].astype(float)); I.append(L.idx[keep].astype(np.int64) + base); base += len(p)
	P, N, C, I = np.vstack(P), np.vstack(N), np.vstack(C), np.vstack(I)
	# camera: looking along -view, yaw about z, pitch (negative = from below)
	y, t = np.radians(yaw), np.radians(pitch)
	f = np.array([np.cos(t) * np.cos(y), np.cos(t) * np.sin(y), np.sin(t)])	# from the camera to the model
	r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
	sx, sy, sz = P @ r, P @ u, P @ f
	used = np.unique(I)
	lo = np.array([sx[used].min(), sy[used].min()]); hi = np.array([sx[used].max(), sy[used].max()])
	scale = (size - 40) / (hi - lo).max()
	X = (sx - lo[0]) * scale + 20; Y = size - ((sy - lo[1]) * scale + 20)
	light = -f * 0.5 + u * 0.7 + r * 0.3; light /= np.linalg.norm(light)
	shade = np.clip(N @ light, 0, 1) * 0.75 + 0.3 + 0.25 * (1 - np.abs(N @ f)) ** 3
	col = C * shade[:, None]
	img = np.zeros((size, size, 3)) + [30, 60, 75]; zb = np.full((size, size), np.inf)
	for a, b, c in I:
		xs = np.array([X[a], X[b], X[c]]); ys = np.array([Y[a], Y[b], Y[c]])
		x0, x1 = int(max(0, np.floor(xs.min()))), int(min(size - 1, np.ceil(xs.max())))
		y0, y1 = int(max(0, np.floor(ys.min()))), int(min(size - 1, np.ceil(ys.max())))
		if x1 < x0 or y1 < y0: continue
		gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
		d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
		if abs(d) < 1e-9: continue
		w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
		w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
		w2 = 1 - w0 - w1
		inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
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
	render(a[1], a[2], float(a[3]) if len(a) > 3 else 30.0, float(a[4]) if len(a) > 4 else -15.0, float(a[5]) if len(a) > 5 else -999.0,
		tuple(int(v) for v in a[6].split(',')) if len(a) > 6 else (1, 3, 4, 5))
