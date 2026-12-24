import sys, json, numpy as np, kit, atdm
from pose import R
from kit import Piece, A
from PIL import Image
d, out = sys.argv[1:3]; T = json.load(open(d + '/Nautilus.json')); ms = atdm.read(d + '/Nautilus.atdm'); ims = []
HP = [tuple(map(float, x.split(','))) for x in sys.argv[3:]]	# head pull, head shrink, hood pitch, hood x, z, wide
for hp, hs, pi, hx, hz, wd in HP:
	pcs = []; I = A(-.85, 0, -.53)
	for m in ms:
		i = m.pivot
		if i == 0 or i >= len(T): continue
		o = m.lods[0]; P = o.pos.astype(float); N = o.nrm[:, :3] / 127.; L = A(*T[i][2]) if i > 1 else A(0, 0, 0)
		if i == 12: P = P * .38 + A(7, 0, -22)
		elif i == 13: M = R(pi); P = (P * (.88, wd, 1)) @ M.T + A(hx, 0, hz); N = N @ M.T
		elif i > 1: P = P * (.12, .3, .3) + L + (A(9, 0, -22) - L) * .9
		c = o.col[:, :3].astype(float) if m.looks[0]['vert'] else np.full((len(P), 3), 200.); q = Piece(P, o.idx[:, ::-1].astype(int), c); q.normals = (lambda N=N: N); pcs.append(q)
	kit.look(pcs, out + '.t.png', views=((215, -25), (245, -5)), size=500); ims.append(Image.open(out + '.t.png').copy())
O = Image.new('RGB', (ims[0].width, sum(i.height for i in ims))); y = 0
for i in ims: O.paste(i, (0, y)); y += i.height
O.save(out)
