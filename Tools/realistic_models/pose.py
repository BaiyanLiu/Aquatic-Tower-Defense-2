"""python pose.py <rig dir> <out.png> <lod> Name[:yaw,pitch] ...  each model at rest and at both ends of its moves"""
import sys, json, numpy as np, os
from multiprocessing import Pool
import kit, atdm
from kit import Piece, A
from PIL import Image
def R(p=0, y=0, r=0):	# Unreal's rotator (degrees)
	p, y, r = np.radians((p, y, r)); sp, cp, sy, cy, sr, cr = np.sin(p), np.cos(p), np.sin(y), np.cos(y), np.sin(r), np.cos(r)
	return np.array([[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]]).T
def turn(n, nm, i, k, L, s):	# nm: pivot name, k: number among its kind, s: -1 / 1
	side = 1 if L[1] >= 0 else -1
	if n == 'Crab': return R(6 * s, 0, -side * 14)
	if n == 'Turtle': return R(0, -side * 25 * s, -side * 10)
	if n in ('Piranha',): return R(0, 28 * s)
	if n == 'Manta': return R(4 * s, 0, (1 if k == 0 else -1) * 24 * s)
	if n == 'Kraken': return R(9 + 13 * s, np.degrees(np.arctan2(L[1], L[0] - 8)) * 0 + 22.5 + 45 * k + 6 * s)
	if n == 'Cuttlefish': return R(8 * s, 15 * s)
	if n == 'ShockEel': return R(0, 20 * np.cos(k * .6) * s)
	if n == 'HorseshoeCrab': return R(4, 12 * s) if k == 0 else R(0, -side * 18 * s, -side * 10)
	if n == 'CleanerShrimp': return R(9 * s) if k == 0 else R(10 * s, 14 * s) if k <= 2 else R(16 * s, 0, -side * 12)
	if n == 'Parrotfish': return R(0, 20 * s) if k == 0 else R(12, -side * (12 + 28 * s), -side * 16 * s)
	if n == 'Nautilus': return R() if k == 10 else R(2 * s) if k == 11 else R(12 * s, 12 * s)
	if n == 'Anglerfish': return R(0, 18 * s) if k == 0 else R(0, -side * 16 * s, -side * 10) if k < 3 else R(7 * s, 9 * s) if k == 3 else R(-3 - 11.5 * (1 + s))
	if n == 'Megalodon': return R(0, 8 * s) if k in (0, 4, 5, 6) else R(0, 0, -side * 6 * s) if k < 3 else R(-2 - 11 * (1 + s))
	if nm == 'Tail': return R(-4 * s) if n.startswith('Mantis') else R(-13 * s) if n.startswith('Humpback') else R(-25 * s, 35 * s) if n.startswith('Thresher') else R(0, 34 * s)
	if nm in ('Tail2', 'Tail3'): return R(0, 34 * s)
	if nm == 'Thrower': return R(-72 if s > 0 else 15)
	if nm == 'Club': return R(45 if s < 0 else -35)
	if nm == 'Tentacle':
		if n.startswith('Jelly'): return R(19 * s, 0, 8 * s)
		if n.startswith('Mantis'): return R(0, 28 * s, 17 * s)
		if n.startswith('Lionfish'): return R(0, side * -21 * s, side * 5 * s)
		if n.startswith('Archer'): return R(0, -side * 37 * s)
		if n.startswith('Octopus'): return R(3 * s, 0, 3 * s)
		return R(0, 0, side * 26 * s)
	return R()
def one(a):
	d, l, spec = a; n, _, v = spec.partition(':'); v = tuple(map(float, v.split(','))) if v else (215, -20); T = json.load(open(f'{d}/{n}.json')); ms = atdm.read(f'{d}/{n}.atdm'); ims = []
	for s in (0, -1, 1):
		pcs = []; cnt = {}; W = []
		for i, (nm, p, L) in enumerate(T):
			k = cnt.get(nm, 0); cnt[nm] = k + 1; W.append((turn(n, nm, i, k, L, s) if s else (R(0, 22.5 + 45 * k) if n == 'Kraken' and nm == 'Limb' else R())) if i > 1 else np.eye(3))
		for m in ms:
			if m.pivot == 0 or m.pivot >= len(T): continue
			if T[m.pivot][1] == 0 and m.pivot > 1: continue
			o = m.lods[l]; P = o.pos.astype(float); N = o.nrm[:, :3] / 127.
			if m.pivot > 1: P = P @ W[m.pivot].T + A(*T[m.pivot][2]); N = N @ W[m.pivot].T
			c = o.col[:, :3].astype(float) if m.looks[0]['vert'] else np.tile(np.clip(np.array(m.looks[0]['color'][:3]), 0, 1) ** .45 * 255, (len(P), 1))
			q = Piece(P, o.idx[:, ::-1].astype(int), c); q.normals = (lambda N=N: N); pcs.append(q)
		f = f'{sys.argv[2]}.{n}{s}.png'; kit.look(pcs, f, views=(v,), size=int(os.environ.get('PZ', 620))); ims.append(f)
	return ims
if __name__ == '__main__':
	L = sys.argv[4:]
	with Pool(6) as p: r = p.map(one, [(sys.argv[1], int(sys.argv[3]), x) for x in L], 1)
	I = [Image.open(f) for x in r for f in x]; c = 6 if len(L) > 1 else 3; w, h = I[0].size; O = Image.new('RGB', (c * w, -(-len(I) // c) * h))
	for k, i in enumerate(I): O.paste(i, (k % c * w, k // c * h))
	O = O.resize((O.width * 2100 // O.width, O.height * 2100 // O.width)); O.save(sys.argv[2]); [os.remove(f) for x in r for f in x]
