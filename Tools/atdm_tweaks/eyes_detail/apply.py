import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from eyes import *
from comps import comps
def body_center(meshes, pivot):
    best=None
    for m in meshes:
        if m.pivot!=pivot or not m.solid: continue
        L=m.lods[0]; k,lab=comps(L); cnt=np.bincount(lab); c=cnt.argmax()
        if best is None or cnt[c]>best[0]: v=lab==c; best=(cnt[c], (L.pos[v].min(0)+L.pos[v].max(0))/2)
    return best[1]
def run(src, dst, eyes, verbose=True):
    """eyes: list of dicts pivot, C (old eye centre), R (removal radius), maxsize, r (new radius), H (head centre, default body centre) or N (normal), iris, socket (None = sample), fwd, sink"""
    ms = atdm.read(src); byp = {}
    for e in eyes:
        if verbose: print('eye', e['C'])
        remove(ms, e['pivot'], e['C'], e['R'], e.get('maxsize', 2.2 * e['R']), verbose)
    hits = []
    for e in eyes:
        p = e['pivot']; C = np.array(e['C'], float)
        if 'S' in e: hits.append((np.array(e['S'], float), np.array(e['N'], float), hexc(e.get('socket', 0x808080)))); continue
        H = np.array(e['H'], float) if 'H' in e else body_center(ms, p)
        hits.append(surface(ms, p, H, C - H, nr=e['r'] * 0.9))
    # mirrored pairs: make both sides match exactly (the models are symmetric)
    if len(eyes) >= 2 and eyes[0]['pivot'] == eyes[1]['pivot'] and eyes[0]['C'][1] == -eyes[1]['C'][1] and eyes[0]['C'][1] != 0:
        (S0, N0, c0), (S1, N1, c1) = hits[:2]; f = np.array([1, -1, 1])
        S = (S1 + S0 * f) / 2; N = (N1 + N0 * f); N /= np.linalg.norm(N); c = (c0 + c1) / 2
        hits[:2] = [(S * f, N * f, c), (S, N, c)]
    for e, (S, N, col) in zip(eyes, hits):
        p = e['pivot']
        sock = e.get('socket'); sock = hexc(sock) if isinstance(sock, int) else col * 0.78
        if verbose: print('  new eye at', S.round(1), 'normal', N.round(2), 'socket', sock.astype(int))
        byp.setdefault(p, []).append(build_eye(S, N, e['r'], sock, e.get('iris', 0xd2a028), fwd=e.get('fwd', (1, 0, 0)), sink=e.get('sink', 0.25), slit=e.get('slit', False), cap=(hexc(e['cap']) if 'cap' in e else None)))
    for p, lst in byp.items(): ms.append(eye_mesh(p, lst))
    atdm.write(dst, ms); return ms
