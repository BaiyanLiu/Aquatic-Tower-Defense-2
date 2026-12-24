"""Electric Eel towers: how bright their lights are. Sets every glowing part and halo of the eel and its forms to the brightness below,
keeping its hue, and makes the light organs on the eel's body larger. The Capacitor Eel's are the brightest. Running it again changes nothing.
    python Tools/atdm_tweaks/eel_lights.py Content/ATDModels"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import atdm

GLOW, GLASS = 1, 2
LIGHT = 6.0                 # strongest channel of a glowing part (1 = a white surface; above that it blooms)
HALO, HALO_OPACITY = 2.2, .40   # the soft shells around the light organs
LAMP_SIZE, HALO_SIZE = 1.3, 1.45   # the light organs and their halos, against the size eel.py makes them
MADE_OPACITY = .28   # eel.py's halos: a model that still has them hasn't been through here yet
CAPACITOR = {'body': [.9, 2.6, 7.0], 'halo': [.5, 1.3, 3.2, .6], 'ball': [2.2, 4.9, 7.0], 'arc': [3.6, 6.3, 7.0]}


def grow(m, by):
    """Scales every separate piece of a mesh about its own middle"""
    for lod in m.lods:
        part = atdm.components(lod)
        for u in np.unique(part):
            p = lod.pos[part == u]
            mid = (p.min(0) + p.max(0)) / 2
            lod.pos[part == u] = mid + (p - mid) * by


if __name__ == '__main__':
    for name in ('Eel', 'EelStorm', 'EelOverload', 'EelThunderhead', 'EelStatic', 'EelCapacitor', 'EelArcWelder'):
        path = f'{sys.argv[1]}/{name}.atdm'
        meshes = atdm.read(path)
        halo = next(m for m in meshes if m.pivot == 1 and m.looks[0]['mat'] == GLASS and abs(m.looks[0]['color'][3] - .5) > .01)
        if abs(halo.looks[0]['color'][3] - MADE_OPACITY) < .01:
            grow(halo, HALO_SIZE)
            grow(meshes[meshes.index(halo) - 1], LAMP_SIZE)   # the light organs come right before their halos
        for m in meshes:
            for look in m.looks:
                c = look['color']
                if look['mat'] == GLASS and m.pivot == 1 and c[3] != .5:   # (.5: the glass of bulbs)
                    look['color'] = CAPACITOR['halo'] if name == 'EelCapacitor' else [x * HALO / max(c[:3]) for x in c[:3]] + [HALO_OPACITY]
                elif look['mat'] == GLOW:
                    look['color'] = [x * LIGHT / max(c[:3]) for x in c[:3]] + [c[3]]
                    if name == 'EelCapacitor':
                        n = len(m.lods[0].pos)
                        part = 'body' if m.pivot == 1 else 'arc' if m.pivot > 2 else 'ball' if n == 231 else None
                        if part:
                            look['color'] = CAPACITOR[part] + [c[3]]
        atdm.write(path, meshes)
        print(name)
