"""python icons.py <rig dir> <out dir>  pictures of the Coral Wall (WallCore0.atdm from coralwall.py) and the animals for their icons: 256 px, clear background, dark outline, soft drop shadow"""
import io, sys, json, os, zlib, struct, numpy as np
from multiprocessing import Pool
import kit, atdm
from kit import Piece, A, ROOT
from pose import R
from PIL import Image
from scipy import ndimage as nd
# id in the game's list (towers, then creatures): model, yaw, pitch, brightness, and how its parts are turned
T = [('WallCore0', 215, -24, 0.95), ('Archerfish', 250, -8, 0.92), ('Jelly', 215, 2, 0.92), ('Puffer', 235, -8, 0.92), ('Eel', 230, -5, 0.95), ('Mantis', 236, -12, 0.92), ('Octopus', 205, -14, 0.92), ('Lionfish', 248, -14, 0.92), ('Thresher', 222, -24, 0.92), ('Humpback', 236, -4, 0.92), ('AcidVent', 215, -16, 0.92)]
E = [('Crab', 196, -38, 0.92), ('Piranha', 250, -5, 0.92), ('Turtle', 222, -38, 0.92), ('Manta', 212, -38, 0.92), ('Kraken', 200, -20, 0.92), ('SeaStar', 200, -62, 0.92), ('Cuttlefish', 225, -26, 0.92), ('ShockEel', 235, -36, 0.92), ('HorseshoeCrab', 225, -36, 0.92), ('CleanerShrimp', 236, -14, 0.92), ('Parrotfish', 250, -8, 0.92), ('Nautilus', 235, -8, 0.92), ('Anglerfish', 238, -4, 0.92), ('Megalodon', 238, 2, 0.92)]
def one(a):
	import iconkit
	d, od, n, yaw, pit, br = a; wall = n.startswith('Wall'); J = {} if wall else json.load(open(f'{d}/{n}.json')); pcs = []; k = 0
	for m in atdm.read(f'{d}/{n}.atdm'):
		i = m.pivot
		if (i == 0 and n not in ('Eel', 'AcidVent') and not wall) or (n == 'Humpback' and i == 5) or (n == 'AcidVent' and i > 15): continue	# (the towers' stands stay out of the picture, but the moray needs its den)
		o = m.lods[0]; P = o.pos.astype(float); N = o.nrm[:, :3] / 127.; W = np.eye(3)
		if n == 'Kraken' and i > 1: (P, N), W = iconkit.curl(P, N, i - 2), R(4, 22.5 + 45 * (i - 2))
		if n == 'ShockEel' and i > 1: s = np.sin(-(i - 2) * .6 + .6); W = R(0, np.degrees(np.arctan(.6 * np.cos(-(i - 2) * .6 + .6) * (3 + (i - 2) * 1.1) / 8.5)))
		if n == 'Megalodon' and i == 5: W = R(-8)
		P = P @ W.T + (A(*J[i][2]) if i > 1 else 0) - (A(*J[1][2]) if i == 0 and not wall and n != 'AcidVent' else 0); N = N @ W.T
		if n == 'ShockEel' and i > 1: P[:, 1] += s * (3 + (i - 2) * 1.1)
		c = np.where(np.array([l['vert'] for l in m.looks])[o.col[:, 3]][:, None] > 0, o.col[:, :3], np.clip(np.array([l['color'][:3] for l in m.looks])[o.col[:, 3]], 0, 1) ** .45 * 255).astype(float)
		if n == 'Crab': c = c * .87	# (the studio light is stronger than the game's)
		if n == 'Eel' and i: c = c * (1.25, 1.2, .42)	# (its own light turns it lime in the game)
		q = Piece(P, o.idx[:, ::-1].astype(int), 255 * (np.clip(c, 0, 255) / 255) ** (1 / br)); q.normals = (lambda N=N: N); pcs.append(q)
	if n == 'Eel':	# the moray's body runs on below its den: leave that out
		piv = [m.pivot for m in atdm.read(f'{d}/{n}.atdm')]; zs = max(q.P[:, 2].min() for q, p in zip(pcs, piv) if p == 0)
		for q, p in zip(pcs, piv): q.I = q.I if p == 0 else q.I[(q.P[q.I][:, :, 2] > zs + 3).all(1)]
	S = 1024; f = f'{od}/{n}.t.png'; kit.look(pcs, f, views=((yaw, pit),), size=S); im = np.asarray(Image.open(f).convert('RGB')).astype(float); os.remove(f)
	mask = np.abs(im - (44, 84, 96)).sum(2) > 2; mask = nd.binary_closing(mask, iterations=2); ys, xs = np.where(mask); c = ((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2); half = max(np.ptp(xs), np.ptp(ys)) / 2; G = 256; ss = 4; k = half / (G * ss * .44)
	yy, xx = np.mgrid[:G * ss, :G * ss]; co = [(yy - G * ss / 2) * k + c[1], (xx - G * ss / 2) * k + c[0]]
	idx = nd.distance_transform_edt(~mask, return_indices=True)[1]; im = im[idx[0], idx[1]]	# colours run on past the edge, so it stays clean
	rgb = np.stack([nd.map_coordinates(im[..., j], co, order=1, mode='nearest') for j in range(3)], 2); al = np.clip(nd.map_coordinates(mask.astype(float), co, order=1, cval=0), 0, 1)
	dist = nd.distance_transform_edt(al < .5); w = 1.5 * ss; ol = np.clip(w - dist + .5, 0, 1); sh = nd.gaussian_filter(np.roll(ol, (5 * ss, 2 * ss), (0, 1)), 4 * ss) * .45
	ink = A(9, 20, 32); a1 = ol + sh * (1 - ol); rgbo = (rgb * al[..., None] + ink * (1 - al[..., None]) * ol[..., None] ) if False else rgb * al[..., None] + ink * (1 - al[..., None]); pre = rgbo * ol[..., None] + 0 * sh[..., None] * (1 - ol[..., None])
	bx = lambda x: x.reshape(G, ss, G, ss, -1).mean((1, 3)); aa = bx(a1); col = iconkit.sharpen(bx(pre) / np.maximum(aa, 1e-6), aa); O = np.dstack([np.clip(col, 0, 255), np.clip(aa * 255, 0, 255)]).round().astype(np.uint8); Image.fromarray(iconkit.vivid(O), 'RGBA').save(f'{od}/{n}.png'); return n
def pack(od):
	"""Icons.bin, the pictures by family (the order of ETDIcon), each compressed on its own, the program's icon, and the start-up picture that shows it"""
	import re; src = open(os.path.join(ROOT, 'Source/AquaticTowerDefense/TowerDefense/TDItems.cpp'), encoding='utf-8').read(); items = len(re.findall(r'^\s*\{ TEXT\(', src[src.index('GItemKinds[] ='):].split('};')[0], re.M)); print('items', items)
	F = [[x[0] for x in T], [x[0] for x in E], [str(i) if i > 2 else None for i in range(3 * len(T))], [f'slot{i}' for i in range(3)], [f'm{i}' for i in range(5)], [f'i{i}' if i else None for i in range(items + 1)], [f'b{i}' for i in range(22)], [f'd{i}' for i in range(5)]]
	B = [zlib.compress(np.asarray(Image.open(f'{od}/{n}.png'))[..., [2, 1, 0, 3]].tobytes(), 9) if n else b'' for f in F for n in f]; open(f'{od}/Icons.bin', 'wb').write(struct.pack(f'<4sI{len(F)}I', b'ATDJ', 256, *map(len, F)) + np.cumsum([0] + [len(b) for b in B]).astype('<u4').tobytes() + b''.join(B))
	big, small = (Image.open(f'{od}/{n}.png') for n in ('m4', 'logo_small')); P = []; size = (256, 64, 48, 40, 32, 24, 20, 16)
	for s in size: q = (big if s >= 48 else small).convert('RGBa').resize((s, s), Image.LANCZOS).convert('RGBA'); b = io.BytesIO(); q.save(b, 'PNG'); P.append(b.getvalue())
	o = np.cumsum([6 + 16 * len(P)] + [len(b) for b in P]); open(f'{od}/Application.ico', 'wb').write(struct.pack('<HHH', 0, 1, len(P)) + b''.join(struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(b), k) for s, b, k in zip(size, P, o)) + b''.join(P))
	import logo, splashscreen; logo._big(f'{od}/logo_big.png'); splashscreen.make(f'{od}/logo_big.png', f'{od}/Splash.bmp')


if __name__ == '__main__':
	d, od = sys.argv[1:3]; os.makedirs(od, exist_ok=True); os.environ['ATD_RIG'] = d; import iconkit
	with Pool(6) as p: p.map(one, [(d, od) + x for x in T + E], 1)
	print('trouble:', sum([iconkit.run(m, od) for m in ('icons_skills', 'icons_items', 'icons_boons')], []))
	pack(od)
