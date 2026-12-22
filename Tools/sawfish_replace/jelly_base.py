"""python Tools/sawfish_replace/jelly_base.py <src dir> <dst dir>
The jellyfish towers stand on a bare raised pedestal (radius 28) with nothing round its foot, so their bases looked plainer
than the other towers'. This sets a ring of seabed dressing round the foot (rocks, coral, a sea fan, kelp), tinted per form,
as an extra pivot-0 mesh, using the thresher base's prop builders. It has already been applied; running it again on the current files adds a second ring."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build import rock, coral, sea_fan, kelp, make_mesh
import atdm

TINT = {	# coral main/tip, fan main/tip
	'Jelly': ([200, 80, 150], [255, 170, 220], [120, 40, 120], [220, 110, 200]),
	'JellyMoon': ([150, 130, 210], [225, 215, 255], [90, 80, 160], [190, 180, 240]),
	'JellyBox': ([60, 170, 150], [170, 245, 220], [40, 110, 120], [120, 220, 210]),
}


def dressing(name, seed):
	cm, ct, fm, ft = TINT[name]
	kinds = ['rocks', 'coral', 'kelp', 'fan', 'rocks', 'coral', 'kelp', 'rocks', 'fan', 'coral', 'rocks', 'kelp']
	rs = np.random.RandomState(seed)
	lods = []
	for q in (1.0, 0.45, 0.25):
		rs = np.random.RandomState(seed); pcs = []
		for i, k in enumerate(kinds):
			a = np.radians(i * 30 + 12 + rs.uniform(-6, 6)); rad = 33.0 + rs.uniform(-1.5, 2.5)
			x, y = rad * np.cos(a), rad * np.sin(a); c = np.array([x, y, -0.3]); yaw = a
			if k == 'rocks':
				pcs.append(rock(c + [0, 0, 1.6], (5.0, 3.8, 3.4), yaw + 0.4, 10 + i, q))
				pcs.append(rock(c + np.array([2.8 * np.cos(yaw + 1.6), 2.8 * np.sin(yaw + 1.6), 0.8]), (2.6, 2.2, 1.8), yaw - 0.6, 20 + i, q))
				pcs.append(rock(c + np.array([-2.5 * np.cos(yaw + 0.9), -2.5 * np.sin(yaw + 0.9), 0.5]), (1.8, 1.5, 1.3), yaw + 1.2, 30 + i, q))
			elif k == 'coral':
				pcs += coral(c, 40 + i + seed, q, cm, ct, 1.4)
			elif k == 'fan':
				pcs += sea_fan(c, yaw + np.pi / 2, q, fm, ft, 9.0)
			elif k == 'kelp':
				for j in range(3):
					pcs.append(kelp(c + [1.4 * np.cos(j * 2.1), 1.4 * np.sin(j * 2.1), 0], 60 + i * 3 + j + seed, q, 11 + 4 * j))
		lods.append(pcs)
	return make_mesh(0, lods)


if __name__ == '__main__':
	src, dst = sys.argv[1], sys.argv[2]
	for i, n in enumerate(TINT):
		ms = atdm.read(os.path.join(src, n + '.atdm'))
		ms.append(dressing(n, 3 + i))
		atdm.write(os.path.join(dst, n + '.atdm'), ms)
		print(n, 'LOD0 tris', sum(len(m.lods[0].idx) for m in ms))
