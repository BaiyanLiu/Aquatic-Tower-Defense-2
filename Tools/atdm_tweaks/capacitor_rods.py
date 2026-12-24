"""Capacitor Eel: moves the four lightning rods (rod, rings, ball) from the swaying, aiming Anim pivot to the still Root pivot, and
gives each arc from a rod to the eel's head an Arc pivot of its own at the rod's ball, so the game can swing it along with the eel
(Arcs in TDTower.cpp). The rods keep their place in the rest pose. Running it again changes nothing.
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
    if moved or arcs:
        atdm.write(path, meshes)
    print('moved', moved, 'meshes to the root and', arcs, 'arc pieces to their own pivots')
