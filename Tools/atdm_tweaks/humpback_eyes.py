"""Humpback eyes (2026-12-19, user: the whale tower's eyes sat too near the middle of the body, not close enough to the mouth).
Moves the archerfish-style eyes (the mesh eyes_detail appended on pivot 1) from the flank at x~10.7 forward to just behind the
corners of the mouth (the dark mouth line ends at about (27.5, +-18, 77.5) in the Anim pivot's space). Each eye is lifted off the
skin where a sideways ray from outside first meets it and set down the same way at the new spot, turned to the new
skin's slope, so the socket ring still sits flush.
The Chorus' calf (on pivot 1, centred at y~-42) still had small cartoon eyes (white ring, dark pupil, glints) a third of the way
back, behind its head: they are taken out and archerfish-style eyes like its mother's (eyes_detail) go in forward, by its chin.
Run: python Tools/atdm_tweaks/humpback_eyes.py Saved/ATDModels_before_humpback_eyes Content/ATDModels"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eyes_detail'))
from eyes import remove, build_eye, eye_mesh, hexc

OLD = (10.7, 68.2)	# where the eyes were: (x, z), sideways rays along +-y
NEW = (20.5, 76.0)	# just behind and below the corner of the mouth
OUTSIDE = 30.0	# rays start this far out to the side (the head is ~21 wide; the Chorus' calves are further out)


def ray_hit(L, o, d):
	"""Nearest hit of the ray o + t d on the mesh: (point, face normal facing back along the ray)"""
	p = L.pos[L.idx].astype(np.float64)
	e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
	h = np.cross(d, e2)
	a = np.einsum('ij,ij->i', e1, h)
	ok = np.abs(a) > 1e-9
	f = np.where(ok, 1.0 / np.where(ok, a, 1.0), 0.0)
	s = o - p[:, 0]
	u = f * np.einsum('ij,ij->i', s, h)
	q = np.cross(s, e1)
	v = f * (q @ d)
	t = f * np.einsum('ij,ij->i', e2, q)
	hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
	i = np.where(hit)[0][np.argmin(t[hit])]
	n = np.cross(e1[i], e2[i]); n /= np.linalg.norm(n)
	if n @ d > 0:
		n = -n
	return o + t[i] * d, n


def rotation(a, b):
	"""The rotation matrix turning unit vector a onto unit vector b"""
	v = np.cross(a, b); c = a @ b
	if np.linalg.norm(v) < 1e-9:
		return np.eye(3)
	k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
	return np.eye(3) + k + k @ k / (1 + c)


def fix(src, dst):
	ms = atdm.read(src)
	body = max((m for m in ms if m.pivot == 1 and m.solid), key=lambda m: len(m.lods[0].pos))
	eyes = [m for m in ms if m.pivot == 1 and m.solid and m is not body and len(m.lods[0].pos)
		and abs(m.lods[0].pos[:, 0].mean() - OLD[0]) < 4 and abs(m.lods[0].pos[:, 2].mean() - OLD[1]) < 4]
	assert len(eyes) == 1, len(eyes)
	B = body.lods[0]
	moves = {}
	for side in (1, -1):
		# from outside the head inwards (the body mesh has inner surfaces where its parts overlap)
		d = np.array([0.0, -side, 0.0])
		s0, n0 = ray_hit(B, np.array([OLD[0], side * OUTSIDE, OLD[1]]), d)
		s1, n1 = ray_hit(B, np.array([NEW[0], side * OUTSIDE, NEW[1]]), d)
		moves[side] = (s0, s1, rotation(n0, n1))
		print(os.path.basename(src), 'eye', side, 'skin', s0.round(1), '->', s1.round(1))
	for L in eyes[0].lods:
		P = L.pos.astype(np.float64); N = L.nrm[:, :3].astype(np.float64)
		for side, (s0, s1, R) in moves.items():
			sel = np.sign(P[:, 1]) == side
			P[sel] = (P[sel] - s0) @ R.T + s1
			N[sel] = N[sel] @ R.T
		L.pos = P.astype(np.float32)
		L.nrm[:, :3] = np.clip(np.round(N), -127, 127).astype(np.int8)
	if 'Chorus' in os.path.basename(src):
		calf(ms, B)
	atdm.write(dst, ms)


CALF_Y = -42.1				# the calf's midline
CALF_OLD = [(-14.2, -30.4, 107.1), (-14.2, -53.7, 107.1)]	# its old cartoon eyes
CALF_NEW = (-7.0, 103.5)		# (x, z): forward on its head, just above the pale chin
CALF_R = 1.9				# eye radius (its mother's are 3.9; the calf is about half her size)


def calf(ms, B):
	for C in CALF_OLD:
		remove(ms, 1, C, 2.4, 3.2, verbose=False)
	eyes = []
	for side in (1, -1):
		d = np.array([0.0, -side, 0.0])
		S, N = ray_hit(B, np.array([CALF_NEW[0], CALF_Y + side * 20.0, CALF_NEW[1]]), d)
		near = np.linalg.norm(B.pos - S, axis=1) < 3.0
		skin = B.col[near][:, :3].astype(float).mean(0)
		print('  calf eye', side, 'at', S.round(1), 'normal', N.round(2))
		eyes.append(build_eye(S, N, CALF_R, skin * 0.78, 0x4a2e1c))
	ms.append(eye_mesh(1, eyes))


if __name__ == '__main__':
	a, b = sys.argv[1], sys.argv[2]
	for n in ('Humpback', 'HumpbackSonar', 'HumpbackChorus'):
		fix(os.path.join(a, n + '.atdm'), os.path.join(b, n + '.atdm'))
