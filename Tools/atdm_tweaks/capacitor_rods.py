"""Capacitor Eel: moves the four lightning rods (rod, rings, ball) from the swaying, aiming Anim pivot to the still Root pivot, and
gives each arc from a rod to the eel's head an Arc pivot of its own at the rod's ball, so the game can swing it along with the eel
(Arcs in TDTower.cpp). The rods keep their place in the rest pose. It also takes away the plain Eel's two coil rods, which stood
inside the rear rods. Running it again changes nothing.
    python Tools/atdm_tweaks/capacitor_rods.py Content/ATDModels/EelCapacitor.atdm"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm

ANIM_Z = 6.0    # the Anim pivot's height over Root (EelCapacitorJoints)
FIRST_ROD = 2   # meshes 0 and 1 are the base; the rods' meshes follow
BALL_VERTS, ARC_VERTS = 231, 14
FIRST_ARC_PIVOT = 3
# the same as in Tools/realistic_models/pivots.py, in the order of the rods in the file
BALLS = [(29.7, 29.7, 62), (-29.7, 29.7, 62), (-29.7, -29.7, 62), (29.7, -29.7, 62)]
OLD_END = np.array([0, 0, 120.0])   # where the arcs met, over Root
END = np.array([6, 0, 114.0 + ANIM_Z])   # inside the eel's head: EelArcAnchor in TDTower.cpp, over Root

OLD_RODS = [(-26, -28), (-26, 28)]   # the plain Eel's coil rods, left in the base


def drop_old_rods(m):
    """Removes the plain Eel's coil rods from a base mesh; returns how many triangles went"""
    gone = 0
    for lod in m.lods:
        part = atdm.components(lod)
        cut = np.zeros(len(lod.pos), bool)
        for u in np.unique(part):
            p = lod.pos[part == u]
            lo, hi = p.min(0), p.max(0)
            for at in OLD_RODS:
                # everything on the rod: narrow, centred on it, and reaching above the seabed dressing
                if hi[2] > 28 and np.all(np.abs(p[:, :2] - at) < 7.5):
                    cut |= part == u
        t = lod.idx[~cut[lod.idx].any(1)]
        if len(t) == len(lod.idx):
            continue
        gone += len(lod.idx) - len(t)
        keep, inv = np.unique(t, return_inverse=True)
        lod.pos, lod.nrm, lod.col = lod.pos[keep], lod.nrm[keep], lod.col[keep]
        lod.idx = inv.reshape(-1, 3).astype(np.uint32)
    if gone:
        # a look without triangles would shift the materials after it
        used = sorted({int(x) for lod in m.lods for x in np.unique(lod.col[:, 3])})
        for lod in m.lods:
            assert len(np.unique(lod.col[:, 3])) == len(used)
            lod.col[:, 3] = np.searchsorted(used, lod.col[:, 3])
        m.looks = [m.looks[u] for u in used]
    return gone


def turn(a, b):
    """The turn and stretch that takes vector a to b"""
    u, v = a / np.linalg.norm(a), b / np.linalg.norm(b)
    w = np.cross(u, v)
    k = np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])
    return (np.eye(3) + k + k @ k / (1 + u @ v)) * np.linalg.norm(b) / np.linalg.norm(a)


if __name__ == '__main__':
    path = sys.argv[1]
    meshes = atdm.read(path)
    moved = arcs = 0
    gone = sum(drop_old_rods(m) for m in meshes[:FIRST_ROD])
    rod = -1
    for m in meshes[FIRST_ROD:]:
        n = len(m.lods[0].pos)
        eel = m.pivot == 1 and n > 1000
        if eel or m.pivot >= FIRST_ARC_PIVOT:
            continue
        if m.pivot == 1:
            for lod in m.lods:
                lod.pos = lod.pos + np.array([0, 0, ANIM_Z], np.float32)
            m.pivot = 0
            moved += 1
        if n == BALL_VERTS:
            rod += 1
        elif n == ARC_VERTS:
            ball = np.array(BALLS[rod])
            M = turn(OLD_END - ball, END - ball)
            for lod in m.lods:
                lod.pos = ((lod.pos - ball) @ M.T).astype(np.float32)
            m.pivot = FIRST_ARC_PIVOT + rod
            arcs += 1
    if moved or arcs or gone:
        atdm.write(path, meshes)
    print('moved', moved, 'meshes to the root and', arcs, 'arc pieces to their own pivots; removed', gone, 'triangles of old rods')
