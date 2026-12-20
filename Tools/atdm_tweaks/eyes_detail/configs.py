S2 = (-1, 1)
def mirror(**k):
    out = []
    for s in S2:
        e = dict(k); e['C'] = (k['C'][0], s * k['C'][1], k['C'][2])
        if 'H' in k: e['H'] = (k['H'][0], s * k['H'][1], k['H'][2])
        if 'S' in k: e['S'] = (k['S'][0], s * k['S'][1], k['S'][2])
        if 'N' in k: e['N'] = (k['N'][0], s * k['N'][1], k['N'][2])
        out.append(e)
    return out
FAM = {
 'Puffer': mirror(pivot=1, C=(22.5, 14, 12), R=12.6, maxsize=23, r=6.8),
 'Eel': mirror(pivot=1, C=(20.5, 9.5, 119), R=6.0, maxsize=10, r=4.6, H=(14, 0, 118)),
 'Octopus': mirror(pivot=1, C=(20.5, 16.8, 39.5), R=7.6, maxsize=13, r=5.0, H=(12, 0, 38), slit=True, sink=0.0),
 'Lionfish': mirror(pivot=1, C=(22, 10, 10), R=7.2, maxsize=11, r=4.6, H=(10, 0, 10)),
 'Sawfish': mirror(pivot=1, C=(19.5, 12.8, 21.8), R=3.6, maxsize=6, r=3.4, H=(10, 0, 14)),
 'Humpback': mirror(pivot=1, C=(10.5, 21, 68.2), R=4.6, maxsize=8, r=3.9, H=(8, 0, 66), iris=0x4a2e1c),
}
MANTIS = [dict(pivot=p, C=(1, 0, 16), R=9.6, maxsize=17, r=6.0, S=(2.5, 0, 16.5), N=(1, 0, 0.15), sink=0.0, cap=0x7fd8cc, socket=0x3c6c98) for p in (4, 5)]
FAM['Mantis'] = MANTIS
FORMS = {'Puffer': ['PufferCluster', 'PufferLobber'], 'Eel': ['EelStorm', 'EelOverload'], 'Mantis': ['MantisSmasher', 'MantisSpearer'],
 'Octopus': ['OctopusJuggler', 'OctopusBlueRinged'], 'Lionfish': ['LionfishCloud', 'LionfishParalytic'], 'Sawfish': ['SawfishRipper', 'SawfishSweeper'],
 'Humpback': ['HumpbackSonar', 'HumpbackChorus']}
OVR = {'PufferLobber': {'dC': (3.5, 1.3, 3.4)}, 'SawfishRipper': {'iris': 0xe0481c}, 'EelStorm': {'iris': 0x58c8e8}, 'EelOverload': {'iris': 0xf08a28}}
def for_model(fam, n):
    E = [dict(e) for e in FAM[fam]]; o = OVR.get(n, {})
    for e in E:
        if 'dC' in o:
            s = 1 if e['C'][1] >= 0 else -1; d = o['dC']; e['C'] = (e['C'][0] + d[0], e['C'][1] + s * d[1], e['C'][2] + d[2])
            if 'H' in e: e['H'] = (e['H'][0] + d[0], e['H'][1], e['H'][2] + d[2])
        if 'iris' in o: e['iris'] = o['iris']
    return E
# the Cluster's three little puffers sit on the base (pivot 0)
EXTRA = {'PufferCluster': [dict(pivot=0, C=c, R=3.9, maxsize=6.5, r=2.5, H=h) for c, h in [((-29.4, 3.6, 59), (-37, 9.6, 58)), ((-29.1, 15.5, 59.1), (-37, 9.6, 58)),
  ((16.8, -33.2, 54.2), (10, -39.3, 53)), ((17, -45.3, 54), (10, -39.3, 53)), ((34.4, 37.4, 54), (28, 31.4, 53)), ((34.5, 25.4, 54), (28, 31.4, 53))]]}
_fm = for_model
def for_model(fam, n): return _fm(fam, n) + [dict(e) for e in EXTRA.get(n, [])]
