"""Every realistic preview: the animal's script, its options and what it keeps from the game's own model"""
import numpy as np
from kit import swept, sphere, glow, glass, place, hit, A, tube, lerp
base = lambda i, m: m.pivot == 0
after = lambda n, piv=None: (lambda i, m: m.pivot == 0 or (i >= n and (piv is None or m.pivot in piv)))
FORMS = {
	'Archerfish': dict(script='archerfish', keep=[('Archerfish', base)]),
	'Thresher': dict(script='shark', keep=[('Thresher', base)], scale=.94),
	'Megalodon': dict(script='shark', opt=dict(kind='megalodon', pal=((28, 112, 200), (20, 58, 150), (240, 248, 255), (0, 0, 0)))),
	'Parrotfish': dict(script='parrotfish'), 'Anglerfish': dict(script='anglerfish', scale=1.1), 'ShockEel': dict(script='shockeel'),
	'Eel': dict(script='eel', keep=[('Eel', base)]), 'Jelly': dict(script='jelly', keep=[('Jelly', base)]), 'Octopus': dict(script='octopus', keep=[('Octopus', base)]),
	'Mantis': dict(script='mantis', keep=[('Mantis', base)], scale=1.1), 'Turtle': dict(script='turtle'), 'Manta': dict(script='manta'), 'SeaStar': dict(script='seastar'), 'Cuttlefish': dict(script='cuttlefish'),
	'HorseshoeCrab': dict(script='horseshoe'), 'CleanerShrimp': dict(script='shrimp'), 'Nautilus': dict(script='nautilus', scale=1.12),
}
def add(n, script, keep=base, src=None, **k): FORMS[n] = dict(script=script, keep=[(src or n, keep)], **k)
# archerfish
Y = ((150, 138, 56), (198, 180, 96), (238, 240, 234), (62, 58, 44), (202, 184, 92), (232, 190, 84))
add('ArcherfishTwin', 'archerfish', opt=dict(school=((.80, (2, -18, 7), 0), (.80, (-7, 19, 0), 0))))
add('ArcherfishDeadeye', 'archerfish', opt=dict(slim=.96, pattern='spots', pal=((236, 104, 24), (255, 168, 60), (255, 240, 214), (96, 16, 40), (255, 96, 40), (255, 60, 40))), scale=1.12)
add('ArcherfishSchool', 'archerfish', opt=dict(pal=((60, 130, 250), (140, 206, 255), (255, 255, 255), (30, 40, 140), (40, 220, 246), (255, 210, 60)), school=((.74, (0, -23, 4), 0), (.74, (-17, 27, 5), 0), (.74, (-20, 21, -22), 0))))
add('ArcherfishCrossfire', 'archerfish', after(11), opt=dict(pal=((226, 24, 34), (255, 78, 60), (255, 246, 236), (90, 8, 40), (255, 176, 40), (255, 220, 70)), school=((.76, (2, -14, 5), 0), (.76, (-6, 15, -1), 0))))
add('ArcherfishSniper', 'archerfish', opt=dict(slim=.66, pattern='stripe', pal=((255, 170, 30), (255, 206, 50), (214, 226, 240), (34, 70, 196), (255, 176, 40), (255, 210, 80))), scale=1.28, shift=(0, 0, -5))
add('ArcherfishLance', 'archerfish', opt=dict(slim=1.0, pattern='lines', pal=((0, 186, 170), (70, 236, 206), (200, 255, 236), (0, 110, 136), (255, 128, 110), (255, 236, 120))), scale=1.08)
# jellyfish: each form is a real kind of jelly
def J(n, kind, *pal, keep=base, **k): add(n, 'jelly', keep, opt=dict(kind=kind, pal=pal, **k))
J('JellyBox', 'box', (.20, .95, .84), (.34, 1.0, .90), (60, 214, 200), (170, 255, 240), (180, 255, 232), (120, 255, 120))
J('JellyMoon', 'moon', (.72, .36, 1.0), (.82, .50, 1.0), (170, 90, 246), (220, 180, 255), (226, 160, 255), (255, 170, 250))
J('JellySeaWasp', 'wasp', (.48, 1.0, .12), (.56, 1.0, .20), (110, 226, 20), (206, 255, 130), (190, 255, 90), (255, 226, 60))
FORMS['JellySeaWasp']['keep'] = [('JellySeaWasp', lambda i, m: m.pivot == 0 and len(m.lods[0].pos) > 1000)]
J('JellyFingernail', 'nail', (1.0, .26, .40), (1.0, .40, .50), (240, 30, 70), (255, 180, 190), (255, 130, 150), (255, 206, 130), alpha=.52)
FORMS['JellyFingernail']['scale'] = 1.12
J('JellyCrystal', 'crystal', (.34, .62, 1.0), (.46, .74, 1.0), (80, 150, 255), (180, 214, 255), (160, 220, 255), (150, 255, 250), keep=lambda i, m: m.pivot == 0 or (i >= 14 and m.pivot == 1))
J('JellyLionsMane', 'mane', (1.0, .36, .08), (1.0, .46, .14), (236, 60, 20), (255, 180, 110), (255, 160, 70), (255, 214, 90), alpha=.54)
# pufferfish
def P(n, pal, keep=base, src='PufferLobber', scale=1.12, more=(), extra=None, post=None):
	O, D, W, Y_, FI, EY = pal; pr = [((255, 214, 40), O), ((226, 112, 24), D), ((255, 248, 226), W), ((255, 228, 92), Y_), ((255, 146, 36), FI), ((255, 196, 84), lerp(FI, (255, 255, 255), .25)), ((255, 150, 104), lerp(O, (255, 190, 180), .5)), ((232, 176, 40), O), ((250, 240, 200), (250, 240, 200)), ((250, 120, 40), EY)]
	k = dict(script='puffer', keep=[(src, base)] + list(more), scale=scale, shift=(0, 0, 2), lift=.74, edit=[('V = paint_of(.74)', f'V = recolor(.74, {[(tuple(map(float, a)), tuple(map(float, b))) for a, b in pr]})')])
	if extra: k['extra'] = extra
	if post: k['post'] = post
	FORMS[n] = k
fry = lambda out, g: out + place(out, .30, .5, (28, -36, -12), (0, 0, 0)) + place(out, .30, -.4, (26, 38, -15), (0, 0, 0)) + place(out, .27, .2, (-38, -26, -8), (0, 0, 0)) + place(out, .27, .9, (-34, 30, -52), (0, 0, 0))
def lure(pts, c, r=7, rod=(74, 56, 120)): t = A(*pts[-1]); return [swept(pts, [2.0, 1.5, 1.0, .8], rod, 12, 40), glow(sphere(t, r, n=28), c), glass(sphere(t, r * 1.3, n=28), (*np.minimum(c, 1), .22))]
P('PufferCluster', ((255, 132, 32), (206, 60, 24), (255, 238, 200), (255, 190, 84), (255, 74, 60), (255, 214, 70)), post=fry)
P('PufferLobber', ((92, 70, 250), (50, 24, 176), (226, 222, 255), (140, 130, 255), (190, 90, 255), (255, 222, 70)), extra=lambda: lure([(14, 0, 27), (20, 0, 46), (40, 0, 56), (56, 0, 44)], (.45, 1.5, 1.35)))
P('PufferUrchin', ((240, 60, 214), (150, 30, 190), (250, 222, 255), (255, 146, 232), (150, 70, 255), (255, 130, 196)), more=[('PufferUrchin', lambda i, m: i >= 8)], post=fry)
P('PufferChainBurst', ((250, 44, 30), (170, 14, 40), (255, 230, 190), (255, 140, 74), (255, 172, 30), (255, 214, 70)), more=[('PufferChainBurst', lambda i, m: i >= 8)], post=fry)
P('PufferDepthCharge', ((50, 160, 226), (26, 78, 170), (224, 244, 250), (120, 210, 240), (255, 180, 40), (255, 214, 90)), scale=.86, more=[('PufferDepthCharge', lambda i, m: 6 <= i <= 10)], extra=lambda: lure([(12, 0, 22), (18, 0, 42), (40, 0, 54), (56, 0, 44)], (1.9, .2, .12)))
P('PufferBarrage', ((232, 28, 110), (140, 8, 84), (255, 226, 212), (255, 120, 164), (255, 130, 50), (255, 214, 70)), more=[('PufferBarrage', lambda i, m: i >= 10)], extra=lambda: lure([(14, 0, 27), (20, 0, 46), (40, 0, 56), (56, 0, 44)], (.45, 1.5, 1.35), 6.5, (110, 30, 70)) + lure([(12, 6, 26), (16, 14, 46), (30, 24, 58), (44, 30, 50)], (.3, 1.0, 1.9), 6.5, (110, 30, 70)) + lure([(12, -6, 26), (16, -14, 46), (30, -24, 58), (44, -30, 50)], (1.5, 1.4, 1.3), 6.5, (110, 30, 70)))
# eels
def E(n, *pal, keep=base, **k): add(n, 'eel', keep, opt=dict(pal=pal, **k))
E('EelStorm', (32, 140, 164), (18, 88, 114), (120, 204, 216), (170, 240, 240), (.62, 1.95, 2.1))
E('EelOverload', (136, 38, 20), (86, 16, 8), (216, 100, 54), (244, 200, 90), (2.2, .95, .12), dots=26, horns=1)
E('EelThunderhead', (100, 104, 114), (70, 74, 86), (150, 152, 158), (250, 240, 120), (1.45, 1.22, .56), grow=1.12)
E('EelStatic', (38, 166, 148), (22, 116, 102), (120, 212, 184), (190, 250, 220), (.35, 1.9, 1.45), keep=after(5))
E('EelCapacitor', (24, 88, 140), (10, 50, 88), (74, 140, 196), (150, 200, 250), (.30, .40, 2.2), keep=after(5), dots=18, horns=1)
E('EelArcWelder', (156, 86, 12), (88, 44, 4), (216, 156, 84), (240, 214, 110), (.35, 1.95, .2), keep=lambda i, m: m.pivot == 0 or i == 5 or i > 6, dots=26, horns=1)
# mantis shrimps
def M(n, keep=base, weapon='club', club=1.0, reach=1.0, **pal): add(n, 'mantis', keep, opt=dict(weapon=weapon, club=club, reach=reach, pal=pal), scale=1.1)
M('MantisSmasher', club=1.4, back=(20, 160, 214), deep=(24, 96, 190), shield=(50, 226, 214), edge=(255, 196, 40), arm=(190, 90, 240), club_=0, knob=(255, 232, 90), leg=(240, 30, 60), fan=(255, 40, 60), fan2=(255, 204, 60))
FORMS['MantisSmasher']['opt']['pal'].pop('club_'); FORMS['MantisSmasher']['opt']['pal']['club'] = (255, 160, 30)
M('MantisSpearer', weapon='spear', back=(70, 214, 80), deep=(16, 150, 100), shield=(184, 246, 60), edge=(236, 250, 80), arm=(255, 120, 180), joint=(30, 190, 160), knob=(255, 255, 200), leg=(110, 226, 60), fan=(150, 240, 50), fan2=(20, 180, 170), eye=(240, 250, 130))
FORMS['MantisSpearer']['opt']['pal']['club'] = (40, 214, 150)
M('MantisCavitation', after(14), club=1.3, back=(90, 206, 250), deep=(50, 150, 236), shield=(140, 236, 255), edge=(214, 250, 255), belly=(226, 248, 255), arm=(130, 190, 255), joint=(80, 140, 250), knob=(255, 250, 190), leg=(120, 200, 250), fan=(90, 170, 255), fan2=(190, 250, 255), spot=(40, 90, 210), eye=(255, 236, 140), band=(40, 90, 220))
FORMS['MantisCavitation']['opt']['pal']['club'] = (110, 240, 240)
M('MantisShellBreaker', lambda i, m: m.pivot == 0 and i < 14, club=2.15, back=(20, 176, 70), deep=(8, 116, 70), shield=(90, 220, 70), edge=(255, 70, 50), arm=(200, 80, 210), joint=(140, 80, 230), knob=(255, 214, 150), leg=(226, 24, 110), fan=(250, 40, 120), fan2=(130, 80, 240))
FORMS['MantisShellBreaker']['opt']['pal']['club'] = (255, 140, 60)
M('MantisHarpoon', weapon='harpoon', reach=1.25, back=(90, 110, 255), deep=(80, 50, 200), shield=(180, 90, 250), edge=(255, 90, 160), arm=(60, 224, 200), joint=(226, 50, 120), knob=(250, 250, 255), leg=(110, 100, 255), fan=(140, 90, 255), fan2=(255, 90, 170), eye=(255, 226, 120))
FORMS['MantisHarpoon']['opt']['pal']['club'] = (110, 130, 255)
M('MantisTwinSpear', weapon='spear', reach=1.15, back=(255, 150, 40), deep=(216, 84, 30), shield=(255, 196, 60), edge=(255, 96, 40), arm=(240, 90, 200), joint=(60, 206, 90), knob=(255, 240, 200), leg=(255, 120, 50), fan=(255, 130, 50), fan2=(50, 200, 90))
FORMS['MantisTwinSpear']['opt']['pal']['club'] = (255, 90, 40)
# octopuses
def O(n, *pal, **k): add(n, 'octopus', lambda i, m: m.pivot == 0 and i < 14, opt=dict(pal=pal, **k))
MB = ((70, 240, 150), (255, 230, 50), (60, 180, 255), (255, 130, 40), (240, 90, 220), (240, 244, 255))
O('OctopusJuggler', (180, 64, 255), (112, 34, 214), (244, 204, 255), (255, 150, 250), (255, 220, 70), crown=(255, 90, 210), balls=MB, air=((-13, 101), (0, 106), (13, 101)))
O('OctopusBlueRinged', (255, 208, 50), (244, 158, 24), (255, 244, 190), (255, 230, 120), (255, 226, 90), crown=(255, 226, 70), rings=((30, 96, 255), (22, 20, 96), 9.6), balls=False, warts=.5)
O('OctopusManyArmed', (255, 156, 30), (232, 80, 40), (255, 224, 170), (255, 214, 90), (70, 255, 190), crown=(255, 214, 60), raised=3, balls=MB, air=((-24, 106), (-8, 112), (8, 112), (24, 106)))
O('OctopusInk', (94, 74, 214), (48, 38, 140), (180, 170, 255), (90, 220, 236), (255, 226, 90), crown=(40, 186, 214), balls=((90, 214, 236), (150, 110, 255)), ink=1)
O('OctopusTetrodotoxin', (232, 44, 90), (150, 16, 84), (255, 196, 180), (255, 130, 110), (255, 220, 80), crown=(255, 96, 60), rings=((40, 230, 255), (40, 8, 70)), balls=False, warts=.5)
O('OctopusMimic', (230, 84, 30), (186, 44, 30), (255, 240, 212), (255, 150, 70), (255, 226, 90), crown=(240, 96, 30), stripes=(255, 246, 226), balls=False, warts=.5)
# lionfish
def L(n, bar, acc, lt, tip=(120, 238, 84), ey=(214, 200, 74), keep=base, **k):
	pr = [((224, 34, 40), bar), ((255, 128, 44), acc), ((255, 166, 66), acc), ((250, 241, 222), lt), ((120, 238, 84), tip), ((255, 226, 60), ey)]
	add(n, 'lionfish', keep, scale=1.18, shift=(0, 0, 1), lift=.74, edit=[('V = paint_of(.74)', f'V = recolor(.74, {pr})')], **k)
L('LionfishCloud', (146, 40, 214), (110, 250, 60), (214, 255, 180)); L('LionfishParalytic', (24, 84, 236), (60, 190, 255), (236, 248, 255), (90, 240, 255)); L('LionfishMiasma', (70, 140, 20), (240, 236, 30), (250, 255, 150), keep=after(10, (1,)))
L('LionfishContagion', (130, 50, 240), (255, 80, 220), (226, 220, 255), (150, 255, 60), (70, 230, 255), keep=after(10, (1,))); L('LionfishFirefish', (255, 40, 96), (255, 136, 120), (255, 236, 220), (255, 214, 90), (255, 190, 40))
add('LionfishStonefish', 'stonefish', scale=1.05)
# thresher sharks
def T(n, bl, dp, wh, ir, keep=base, **k): add(n, 'shark', keep, opt=dict(pal=(bl, dp, wh, ir), **k), scale=.94)
T('ThresherRipper', (255, 132, 40), (206, 66, 40), (255, 244, 224), (255, 226, 90)); T('ThresherSweeper', (20, 196, 214), (20, 128, 196), (246, 255, 252), (255, 236, 130)); T('ThresherFrenzy', (246, 44, 44), (176, 14, 56), (255, 214, 190), (255, 214, 60), after(7))
T('ThresherHemorrhage', (176, 40, 150), (100, 20, 120), (255, 60, 56), (255, 200, 60)); T('ThresherTailWhip', (40, 214, 130), (14, 144, 120), (244, 255, 226), (255, 226, 90), after(8)); T('ThresherCyclone', (226, 236, 246), (150, 176, 206), (255, 255, 255), (110, 240, 255), after(8))
# humpbacks
def H(n, bk, md, wh=(243, 246, 247), keep=(), calves=(), post=None, extra=None):
	ks = lambda i, m: m.pivot in (0, 5) or i in keep; pr = [((40, 112, 226), bk), ((84, 178, 250), md), ((243, 246, 247), wh)]
	k = dict(script='humpback', keep=[(n, ks)], scale=.84, shift=(4, 0, -4), lift=.66, edit=[('V = paint_of(.66)', f'V = recolor(.66, {pr})')])
	cv = lambda out, g: (post(out, g) if post else out) + sum([place(out, s, w, (A(*at) - (4, 0, 63)) / .84, (0, 0, 80)) for s, w, at in calves], [])
	k['post'] = cv
	if extra: k['extra'] = extra
	FORMS[n] = k
def sonar(c, n=3): return lambda: [glow(swept([(62 + 9 * i, (12 + 4 * i) * np.sin(a), 62 + (12 + 4 * i) * (1 - np.cos(a)) * .0 + 4 * np.cos(a)) for a in np.linspace(-1.2, 1.2, 9)], [.4, 1.2, 1.2, 1.2, .4], (0, 0, 0), 8, 40), c) for i in range(n)]
def dots(out, g):
	r = np.random.RandomState(4); D = []
	for i in range(34): x = r.uniform(-40, 50); a = r.uniform(-1.7, 1.7); p, n = hit(g['T'] if False else g['f'], (x, 0, float(g['BZ'](x)) - 2), (0, np.sin(a), np.cos(a)), 40); q = sphere((0, 0, 0), 1, n=16); q.P = q.P * 2.0; u = np.cross(n, (1, 0, .1)); u /= np.linalg.norm(u); w = np.cross(n, u); q.P = p + q.P[:, :1] * u + q.P[:, 1:2] * w + q.P[:, 2:] * n * .35; D.append(glow(q, (1.84, 1.26, .22)))
	return out + D
CALF = (.45, 0, (-12, -50, 84))
H('HumpbackSonar', (16, 136, 220), (70, 214, 250), extra=sonar((.35, 1.5, 1.7))); H('HumpbackChorus', (150, 64, 230), (214, 120, 255), calves=(CALF,)); H('HumpbackEcholocator', (0, 176, 170), (90, 236, 200), extra=sonar((.25, 1.8, 1.6), 4)); H('HumpbackSpotter', (110, 160, 255), (180, 220, 255), post=dots, extra=sonar((1.1, 1.3, 1.35)))
H('HumpbackGrandChoir', (236, 84, 160), (255, 160, 200), calves=(CALF, (.40, .1, (-14, -78, 56)), (.42, -.1, (-14, 66, 70)), (.36, 0, (14, 80, 46)))); H('HumpbackSongOfTides', (80, 74, 236), (130, 150, 255), calves=(CALF,), keep=range(11, 26))
FORMS['EelArcWelder']['extra'] = lambda: [glass(sphere((38, 0, 112), 12, n=36), (1.0, .50, .06, .5))]
def _yellow(i, m):	# the outermost ring shows yellow in the game
	if i == 13: m.looks[0]['color'] = [2.2, 2.03, 1.16, 1.0]
	return m.pivot in (0, 5) or 11 <= i < 26
FORMS['HumpbackSongOfTides']['keep'] = [('HumpbackSongOfTides', _yellow)]
