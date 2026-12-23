"""Capacitor Eel: moves the four lightning rods (rod, rings, ball and the arcs up to the middle) from the swaying, aiming
Anim pivot to the still Root pivot. They keep their place in the rest pose. Running it again changes nothing.
    python Tools/atdm_tweaks/capacitor_rods.py Content/ATDModels/EelCapacitor.atdm"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atdm

ANIM_Z = 6.0    # the Anim pivot's height over Root (EelOverloadPivots)
FIRST_ROD = 5   # meshes 0-4 are the base, the eel and its eyes; every mesh after them belongs to a rod

path = sys.argv[1]
meshes = atdm.read(path)
moved = 0
for m in meshes[FIRST_ROD:]:
    if m.pivot == 1:
        for lod in m.lods:
            lod.pos = lod.pos + np.array([0, 0, ANIM_Z], np.float32)
        m.pivot = 0
        moved += 1
if moved:
    atdm.write(path, meshes)
print('moved', moved, 'meshes')
