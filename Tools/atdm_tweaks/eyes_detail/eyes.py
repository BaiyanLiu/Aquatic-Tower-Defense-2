"""Replace a model's eyes with archerfish-style eyes: socket ring, cream eyeball, gold iris, black pupil and two glowing catch lights."""
import sys, copy, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from comps import comps
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); import atdm

def hexc(h): return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], float)
s2l = lambda v: np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)

def remove(meshes, pivot, C, R, maxsize, verbose=True):
    C = np.array(C, float); gone = 0
    for mi, m in enumerate(meshes):
        if m.pivot != pivot: continue
        for li, L in enumerate(m.lods):
            if not len(L.idx): continue
            k, lab = comps(L); kill = np.zeros(len(L.pos), bool)
            for c in range(k):
                v = np.where(lab == c)[0]
                if not len(v): continue
                P = L.pos[v]; lo, hi = P.min(0), P.max(0); ctr = (lo + hi) / 2
                if np.linalg.norm(P - C, axis=1).max() <= R and (hi - lo).max() <= maxsize:
                    kill[v] = True
                    if verbose and li == 0: print('  remove mesh', mi, 'comp', c, 'verts', len(v), ctr.round(1), (hi - lo).round(1), L.col[v, :3].mean(0).astype(int))
            keep = ~kill[L.idx].any(1)
            gone += (~keep).sum() if li == 0 else 0
            idx = L.idx[keep]; used = np.unique(idx); remap = -np.ones(len(L.pos), np.int64); remap[used] = np.arange(len(used))
            L.pos, L.nrm, L.col, L.idx = L.pos[used], L.nrm[used], L.col[used], remap[idx].astype(np.uint32)
    return gone

def surface(meshes, pivot, origin, d, nr=3.0):
    """first hit of a ray from far outside along -d toward origin, against the solid LOD0 triangles on that pivot"""
    d = np.array(d, float); d /= np.linalg.norm(d); o = np.array(origin, float) + d * 500; dirv = -d
    best = (1e9, None, None)
    for m in meshes:
        if m.pivot != pivot or not m.solid: continue
        L = m.lods[0]; T = L.pos[L.idx].astype(float)
        e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(dirv, e2); det = (e1 * pv).sum(1)
        ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - T[:, 0]
        u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (dirv * qv).sum(1) * inv; t = (e2 * qv).sum(1) * inv
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)
        if hit.any():
            j = np.where(hit)[0][np.argmin(t[hit])]
            if t[j] < best[0]:
                hp = o + dirv * t[j]; cen = T.mean(1); near = np.linalg.norm(cen - hp, axis=1) < nr
                fn = np.cross(e1[near], e2[near]); fn *= np.sign(fn @ d)[:, None]; n = fn.sum(0); n /= np.linalg.norm(n)
                # colour of the surface there
                vid = L.idx[j]; col = L.col[vid, :3].mean(0)
                best = (t[j], o + dirv * t[j], (n, col))
    assert best[1] is not None, 'no surface hit'
    return best[1], best[2][0], best[2][1]

def ellipsoid(seg, rad, ctr, frame, col, look):
    n1, n2 = seg, max(6, seg * 3 // 4)
    th = np.linspace(0, np.pi, n2 + 1); ph = np.linspace(0, 2 * np.pi, n1 + 1)
    TH, PH = np.meshgrid(th, ph, indexing='ij')
    u = np.stack([np.sin(TH) * np.cos(PH), np.sin(TH) * np.sin(PH), np.cos(TH)], -1).reshape(-1, 3)
    P = u * rad; N = u / rad; N /= np.linalg.norm(N, axis=1, keepdims=True)
    I = []
    for i in range(n2):
        for j in range(n1):
            a = i * (n1 + 1) + j; b = a + n1 + 1
            I += [[a, b, a + 1], [a + 1, b, b + 1]]
    return place(P, N, np.array(I), ctr, frame, col, look)

def torus(seg, R, r, ctr, frame, col, look):
    n1, n2 = seg, max(6, seg // 3)
    a = np.linspace(0, 2 * np.pi, n1 + 1); b = np.linspace(0, 2 * np.pi, n2 + 1)
    A, B = np.meshgrid(a, b, indexing='ij')
    P = np.stack([(R + r * np.cos(B)) * np.cos(A), (R + r * np.cos(B)) * np.sin(A), r * np.sin(B)], -1).reshape(-1, 3)
    N = np.stack([np.cos(B) * np.cos(A), np.cos(B) * np.sin(A), np.sin(B)], -1).reshape(-1, 3)
    I = []
    for i in range(n1):
        for j in range(n2):
            p = i * (n2 + 1) + j; q = p + n2 + 1
            I += [[p, q, p + 1], [p + 1, q, q + 1]]
    return place(P, N, np.array(I), ctr, frame, col, look)

def place(P, N, I, ctr, frame, col, look):
    Fm = np.stack(frame, 1)   # columns: tangent (forward), bitangent (up-ish), normal (out)
    Pw = (P + np.array(ctr)) @ Fm.T; Nw = N @ Fm.T
    C = np.tile(np.append(np.clip(col, 0, 255), look), (len(P), 1))
    # UE winding: our triangles are CCW seen from outside in a right-handed frame; flip if the frame is left-handed, then swap for UE
    if np.linalg.det(Fm) > 0: I = I[:, [0, 2, 1]]
    return Pw, Nw, C, I

def eye_parts(r, seg, socket, iris, sclera=0xf4e6b0, pupil=0x050505, slit=False, cap=None):
    parts = []
    if cap is not None: parts.append(ellipsoid(seg, np.array([r * 1.05, r * 1.05, r * 0.95]), (0, 0, -r * 0.3), None, cap, 0))   # a rounded back, for eyes on stalks
    parts.append(torus(seg, r * 1.04, r * 0.18, (0, 0, r * 0.04), None, hexc(socket) if isinstance(socket, int) else socket, 0))
    parts.append(ellipsoid(seg, np.array([r, r, r * 0.6]), (0, 0, 0), None, hexc(sclera), 0))
    parts.append(ellipsoid(seg, np.array([r * 0.72, r * 0.72, r * 0.4]), (r * 0.12, r * 0.04, r * 0.28), None, hexc(iris), 0))
    pr = np.array([r * 0.5, r * 0.3, r * 0.32]) if slit else np.array([r * 0.48, r * 0.48, r * 0.32])
    parts.append(ellipsoid(max(8, seg * 3 // 4), pr, (r * 0.18, r * 0.06, r * 0.44), None, hexc(pupil), 0))
    parts.append(ellipsoid(max(6, seg // 3), np.array([r * 0.15] * 3), (r * 0.04, r * 0.32, r * 0.68), None, hexc(0xffffff), 1))
    parts.append(ellipsoid(max(6, seg // 4), np.array([r * 0.08] * 3), (r * 0.38, r * -0.12, r * 0.66), None, hexc(0xffffff), 1))
    return parts

def build_eye(S, N, r, socket, iris, fwd=(1, 0, 0), up=(0, 0, 1), sink=0.25, slit=False, cap=None):
    N = np.array(N, float); N /= np.linalg.norm(N)
    t = np.array(fwd, float) - N * (np.array(fwd, float) @ N)
    if np.linalg.norm(t) < 1e-3: t = np.array(up, float) - N * (np.array(up, float) @ N)
    t /= np.linalg.norm(t); b = np.cross(N, t)
    if b @ np.array(up, float) < 0: b = -b   # the catch light sits toward the top
    ctr = np.array(S) - N * r * sink
    # frame is applied in place(): re-run with the frame
    out = []
    for seg in (32, 16, 10):
        Ps, Ns, Cs, Is = [], [], [], []; base = 0
        for (P, Nn, C, I) in [place_frame(p, (t, b, N)) for p in eye_parts(r, seg, socket, iris, slit=slit, cap=cap)]:
            Ps.append(P + ctr); Ns.append(Nn); Cs.append(C); Is.append(I + base); base += len(P)
        out.append((np.vstack(Ps), np.vstack(Ns), np.vstack(Cs), np.vstack(Is)))
    return out

def place_frame(part, frame):
    P, N, C, I = part   # built with frame=None -> identity; re-place
    Fm = np.stack(frame, 1)
    Pw = P @ Fm.T; Nw = N @ Fm.T
    if np.linalg.det(Fm) < 0: I = I[:, [0, 2, 1]]
    return Pw, Nw, C, I

def _identity_place(P, N, I, ctr, frame, col, look):
    C = np.tile(np.append(np.clip(col, 0, 255), look), (len(P), 1))
    return P + np.array(ctr), N, C, I[:, [0, 2, 1]]   # swap for UE's left-handed winding
place = _identity_place

def eye_mesh(pivot, eyes_lods):
    m = atdm.Mesh(); m.pivot = pivot; m.solid = 1
    m.looks = [{'color': [1, 1, 1, 1], 'mat': 0, 'flags': 0, 'vert': 1, 'pad': 0}, {'color': [1, 1, 1, 1], 'mat': 1, 'flags': 0, 'vert': 0, 'pad': 0}]
    m.lods = []
    for l in range(3):
        Ps, Ns, Cs, Is = [], [], [], []; base = 0
        for e in eyes_lods:
            P, N, C, I = e[l]; Ps.append(P); Ns.append(N); Cs.append(C); Is.append(I + base); base += len(P)
        L = atdm.Lod(); L.pos = np.vstack(Ps).astype(np.float32)
        Nn = np.vstack(Ns); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True)
        L.nrm = np.zeros((len(Nn), 4), np.int8); L.nrm[:, :3] = np.round(Nn * 127).astype(np.int8)
        L.col = np.round(np.vstack(Cs)).astype(np.uint8); L.idx = np.vstack(Is).astype(np.uint32)
        m.lods.append(L)
    vc = m.lods[0].col[m.lods[0].col[:, 3] == 0, :3] / 255.0
    cols = np.unique(np.round(vc * 20) / 20, axis=0)[:8]
    m.palette = [list(map(float, s2l(c))) for c in cols]
    return m
