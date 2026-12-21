"""python Tools/atdm_tweaks/skin_smooth/smooth_skin.py <ATDModels dir> <out dir> [Model ...]
Tones down bumpy skin on the tower and creature models (see desmooth.py):
 1. the pebbly relief eyes_detail/detail.py baked into the towers' finest level is subtracted, keeping 15% of it;
 2. any skin surface still lumpier than the Thresher's smooth skin (RMS small-scale relief over THRESH) is pulled toward a smoothed
    copy of itself, keeping KEEP of the lumps, on every level of detail.
The blotchy small-scale shading baked into the colours of every changed surface is toned down too (60% of it).
Tower bases (pivot 0: rocks, sand, coral) are left alone, as are the Mantis Shrimp's scale plates and the Archerfish and Thresher, which are
already smooth. Run it on the models from before this change: it is not meant to run twice on its own output."""
import os, sys; _h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [_h, os.path.join(_h, '..'), os.path.join(_h, '..', 'eyes_detail')]
import numpy as np, atdm
from desmooth import Comp, components, bumpfield, relief, soften

TOWERS = ['Puffer', 'PufferCluster', 'PufferLobber', 'Eel', 'EelStorm', 'EelOverload', 'Octopus', 'OctopusJuggler', 'OctopusBlueRinged',
          'Lionfish', 'LionfishCloud', 'LionfishParalytic', 'Humpback', 'HumpbackSonar', 'HumpbackChorus', 'Jelly', 'JellyBox', 'JellyMoon',
          'Mantis', 'MantisSmasher', 'MantisSpearer']
CREATURES = ['Crab', 'Piranha', 'Turtle', 'Manta', 'SeaStar', 'Cuttlefish', 'ShockEel', 'Kraken']
NO_SOFTEN = {'Mantis', 'MantisSmasher', 'MantisSpearer'}	# the scale plates are meant to stand out
THRESH, KEEP, ITERS = 0.04, 0.2, 20
MIN_TRIS = (1500, 400)	# main body surfaces only (finest level, coarser levels): small fins, beads and spots keep their shape

def process(src, dst, name, verbose=True):
    ms = atdm.read(src); tower = name in TOWERS; log = []
    for m in ms:
        if not m.solid or (tower and m.pivot == 0): continue
        vc = np.array([lk['vert'] for lk in m.looks]); softened = False
        for li, L in enumerate(m.lods):
            if li > 0 and not softened: break	# coarser levels follow the finest one
            scale = max(1.0, float((L.pos.max(0) - L.pos.min(0)).max()) / 60)
            for cc, tris in components(L, 150 if li == 0 else 60):
                if not vc[L.col[tris[0, 0], 3]]: continue
                c = Comp(L, tris); r = c.residual(); rms0 = np.sqrt((r ** 2).mean()); did = []
                if tower and li == 0 and r.std() > 1e-6 and np.corrcoef(r, bumpfield(c.P, scale))[0, 1] > 0.3:
                    c.P = relief(c, scale); did.append('relief')
                    r = c.residual()
                if name not in NO_SOFTEN and len(tris) >= MIN_TRIS[min(li, 1)] and np.sqrt((r ** 2).mean()) > THRESH:
                    c.P = soften(c, KEEP, ITERS); did.append('soften'); softened = True
                if did:
                    c.store(c.P); c.soften_colour(); rms1 = np.sqrt((Comp(L, tris).residual() ** 2).mean())
                    log.append((m.pivot, li, len(tris), rms0, rms1, '+'.join(did)))
    atdm.write(dst, ms)
    if verbose:
        for p, li, n, a, b, d in log:
            if li == 0: print(f'  piv{p} lod{li} tris={n} rms {a:.3f} -> {b:.3f} {d}')
        print(f'  {len(log)} surfaces changed ({sum(1 for x in log if x[1] == 0)} on the finest level)')

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]; only = sys.argv[3:]; os.makedirs(out, exist_ok=True)
    for n in TOWERS + CREATURES:
        if only and n not in only: continue
        print(n); process(os.path.join(src, n + '.atdm'), os.path.join(out, n + '.atdm'), n)
