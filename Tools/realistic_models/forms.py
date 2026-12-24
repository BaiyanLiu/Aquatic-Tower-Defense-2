"""Every realistic preview: the animal's script, its options and what it keeps from the game's own model"""
import numpy as np
from kit import swept, sphere, glow, glass, place, hit, A, tube, lerp
base = lambda i, m: m.pivot == 0
after = lambda n, piv=None: (lambda i, m: m.pivot == 0 or (i >= n and (piv is None or m.pivot in piv)))
FORMS = {
	'Archerfish': dict(script='archerfish', keep=[('Archerfish', base)]),
	'Thresher': dict(script='shark', keep=[('Thresher', base)], scale=.94),
	'Megalodon': dict(script='shark', opt=dict(kind='megalodon', pal=((74, 92, 112), (52, 66, 84), (234, 232, 222), (0, 0, 0)))),
	'Parrotfish': dict(script='parrotfish'), 'Anglerfish': dict(script='anglerfish', scale=1.1), 'ShockEel': dict(script='shockeel'),
	'Eel': dict(script='eel', keep=[('Eel', base)]), 'Jelly': dict(script='jelly', keep=[('Jelly', base)]), 'Octopus': dict(script='octopus', keep=[('Octopus', base)]),
	'Mantis': dict(script='mantis', keep=[('Mantis', base)], scale=1.1), 'Turtle': dict(script='turtle'), 'Manta': dict(script='manta'), 'SeaStar': dict(script='seastar'), 'Cuttlefish': dict(script='cuttlefish'),
	'HorseshoeCrab': dict(script='horseshoe'), 'CleanerShrimp': dict(script='shrimp'), 'Nautilus': dict(script='nautilus', scale=1.12),
}
def add(n, script, keep=base, src=None, **k): FORMS[n] = dict(script=script, keep=[(src or n, keep)], **k)
# archerfish
Y = ((150, 138, 56), (198, 180, 96), (238, 240, 234), (62, 58, 44), (202, 184, 92), (232, 190, 84))
add('ArcherfishTwin', 'archerfish', opt=dict(school=((.80, (2, -18, 7), 0), (.80, (-7, 19, 0), 0))))
add('ArcherfishDeadeye', 'archerfish', opt=dict(slim=.96, pattern='spots', pal=((150, 104, 40), (206, 164, 84), (236, 226, 204), (70, 44, 20), (150, 96, 38), (226, 90, 50))), scale=1.12)
add('ArcherfishSchool', 'archerfish', opt=dict(pal=((178, 188, 228), (216, 224, 252), (252, 252, 255), (92, 96, 116), (190, 202, 244), (110, 170, 240)), school=((.74, (0, -23, 4), 0), (.74, (-17, 27, 5), 0), (.74, (-20, 21, -22), 0))))
add('ArcherfishCrossfire', 'archerfish', after(11), opt=dict(pal=((168, 50, 38), (202, 88, 74), (246, 242, 236), (70, 24, 22), (166, 44, 32), (240, 110, 70)), school=((.76, (2, -14, 5), 0), (.76, (-6, 15, -1), 0))))
add('ArcherfishSniper', 'archerfish', opt=dict(slim=.66, pattern='stripe', pal=((150, 112, 52), (222, 172, 62), (150, 152, 156), (46, 52, 66), (150, 104, 44), (240, 196, 90))), scale=1.28, shift=(0, 0, -5))
add('ArcherfishLance', 'archerfish', opt=dict(slim=1.0, pattern='lines', pal=((84, 168, 158), (112, 190, 178), (140, 204, 192), (60, 130, 124), (100, 186, 174), (200, 250, 236))), scale=1.08)
# jellyfish: each form is a real kind of jelly
def J(n, kind, *pal, keep=base, **k): add(n, 'jelly', keep, opt=dict(kind=kind, pal=pal, **k))
J('JellyBox', 'box', (.52, .84, .80), (.56, .92, .84), (120, 190, 186), (206, 230, 228), (210, 238, 226), (110, 220, 130))
J('JellyMoon', 'moon', (.74, .56, .88), (.80, .62, .92), (196, 150, 214), (216, 198, 232), (222, 190, 238), (244, 206, 240))
J('JellySeaWasp', 'wasp', (.52, .90, .30), (.56, .95, .34), (130, 190, 70), (206, 240, 170), (200, 244, 140), (110, 220, 90))
FORMS['JellySeaWasp']['keep'] = [('JellySeaWasp', lambda i, m: m.pivot == 0 and len(m.lods[0].pos) > 1000)]
J('JellyFingernail', 'nail', (1.0, .46, .54), (1.0, .52, .60), (214, 60, 84), (255, 196, 206), (255, 172, 188), (255, 214, 190), alpha=.42)
FORMS['JellyFingernail']['scale'] = 1.12
J('JellyCrystal', 'crystal', (.62, .74, .98), (.66, .80, 1.0), (170, 190, 240), (214, 222, 246), (206, 226, 250), (190, 230, 250), keep=lambda i, m: m.pivot == 0 or (i >= 14 and m.pivot == 1))
J('JellyLionsMane', 'mane', (1.0, .40, .26), (1.0, .46, .28), (190, 70, 44), (250, 176, 140), (252, 164, 124), (240, 190, 130), alpha=.45)
# pufferfish
def P(n, pal, keep=base, src='PufferLobber', scale=1.12, more=(), extra=None, post=None):
	O, D, W, Y_, FI, EY = pal; pr = [((214, 191, 84), O), ((172, 138, 58), D), ((246, 240, 216), W), ((230, 208, 98), Y_), ((226, 168, 78), FI), ((246, 200, 104), lerp(FI, (255, 255, 255), .25)), ((240, 168, 98), lerp(O, (255, 190, 180), .5)), ((196, 168, 76), O), ((250, 240, 200), (250, 240, 200)), ((236, 160, 66), EY)]
	k = dict(script='puffer', keep=[(src, base)] + list(more), scale=scale, shift=(0, 0, 2), lift=.74, edit=[('V = paint_of(.74)', f'V = recolor(.74, {[(tuple(map(float, a)), tuple(map(float, b))) for a, b in pr]})')])
	if extra: k['extra'] = extra
	if post: k['post'] = post
	FORMS[n] = k
fry = lambda out, g: out + place(out, .30, .5, (28, -36, -12), (0, 0, 0)) + place(out, .30, -.4, (26, 38, -15), (0, 0, 0)) + place(out, .27, .2, (-38, -26, -8), (0, 0, 0)) + place(out, .27, .9, (-34, 30, -52), (0, 0, 0))
def lure(pts, c, r=7, rod=(74, 56, 120)): t = A(*pts[-1]); return [swept(pts, [2.0, 1.5, 1.0, .8], rod, 12, 40), glow(sphere(t, r, n=28), c), glass(sphere(t, r * 1.3, n=28), (*np.minimum(c, 1), .22))]
P('PufferCluster', ((212, 142, 78), (164, 98, 48), (234, 222, 190), (232, 176, 104), (214, 110, 50), (240, 200, 90)), post=fry)
P('PufferLobber', ((62, 38, 128), (38, 20, 84), (214, 210, 200), (96, 82, 150), (106, 84, 176), (240, 206, 90)), extra=lambda: lure([(14, 0, 27), (20, 0, 46), (40, 0, 56), (56, 0, 44)], (.45, 1.5, 1.35)))
P('PufferUrchin', ((186, 74, 172), (120, 40, 124), (232, 214, 250), (206, 130, 196), (150, 60, 170), (240, 130, 190)), more=[('PufferUrchin', lambda i, m: i >= 8)], post=fry)
P('PufferChainBurst', ((212, 64, 38), (150, 36, 24), (230, 206, 184), (222, 120, 90), (180, 40, 30), (240, 190, 90)), more=[('PufferChainBurst', lambda i, m: i >= 8)], post=fry)
P('PufferDepthCharge', ((74, 66, 100), (48, 42, 68), (196, 194, 184), (104, 100, 120), (92, 84, 120), (220, 210, 170)), scale=.86, more=[('PufferDepthCharge', lambda i, m: 6 <= i <= 10)], extra=lambda: lure([(12, 0, 22), (18, 0, 42), (40, 0, 54), (56, 0, 44)], (1.9, .2, .12)))
P('PufferBarrage', ((132, 30, 76), (84, 14, 46), (226, 216, 190), (160, 84, 116), (150, 40, 90), (240, 200, 90)), more=[('PufferBarrage', lambda i, m: i >= 10)], extra=lambda: lure([(14, 0, 27), (20, 0, 46), (40, 0, 56), (56, 0, 44)], (.45, 1.5, 1.35), 6.5, (110, 30, 70)) + lure([(12, 6, 26), (16, 14, 46), (30, 24, 58), (44, 30, 50)], (.3, 1.0, 1.9), 6.5, (110, 30, 70)) + lure([(12, -6, 26), (16, -14, 46), (30, -24, 58), (44, -30, 50)], (1.5, 1.4, 1.3), 6.5, (110, 30, 70)))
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
M('MantisSmasher', club=1.4, back=(66, 116, 126), deep=(48, 80, 92), shield=(92, 194, 178), edge=(226, 180, 70), arm=(156, 104, 170), club_=0, knob=(238, 210, 110), leg=(176, 40, 50), fan=(186, 44, 54), fan2=(236, 190, 80))
FORMS['MantisSmasher']['opt']['pal'].pop('club_'); FORMS['MantisSmasher']['opt']['pal']['club'] = (214, 160, 70)
M('MantisSpearer', weapon='spear', back=(96, 160, 110), deep=(58, 104, 84), shield=(172, 204, 104), edge=(210, 220, 110), arm=(206, 130, 160), joint=(70, 150, 130), knob=(236, 240, 206), leg=(110, 180, 90), fan=(130, 190, 80), fan2=(60, 140, 130), eye=(220, 230, 150))
FORMS['MantisSpearer']['opt']['pal']['club'] = (70, 170, 130)
M('MantisCavitation', after(14), club=1.3, back=(164, 200, 210), deep=(130, 170, 186), shield=(184, 222, 228), edge=(214, 244, 250), belly=(226, 240, 244), arm=(188, 204, 214), joint=(150, 178, 200), knob=(216, 250, 246), leg=(190, 208, 216), fan=(182, 200, 210), fan2=(216, 240, 248), spot=(90, 130, 160), eye=(220, 244, 240), band=(80, 120, 170))
FORMS['MantisCavitation']['opt']['pal']['club'] = (170, 206, 208)
M('MantisShellBreaker', lambda i, m: m.pivot == 0 and i < 14, club=2.15, back=(48, 124, 66), deep=(30, 84, 46), shield=(76, 154, 84), edge=(190, 70, 60), arm=(160, 92, 150), joint=(110, 80, 150), knob=(228, 196, 160), leg=(150, 36, 82), fan=(164, 40, 90), fan2=(90, 66, 130))
FORMS['MantisShellBreaker']['opt']['pal']['club'] = (196, 146, 106)
M('MantisHarpoon', weapon='harpoon', reach=1.25, back=(98, 108, 186), deep=(74, 66, 126), shield=(140, 96, 176), edge=(190, 90, 130), arm=(120, 180, 170), joint=(150, 60, 90), knob=(236, 236, 240), leg=(96, 90, 190), fan=(110, 90, 200), fan2=(180, 80, 130), eye=(210, 200, 240))
FORMS['MantisHarpoon']['opt']['pal']['club'] = (108, 92, 200)
M('MantisTwinSpear', weapon='spear', reach=1.15, back=(74, 144, 74), deep=(46, 98, 52), shield=(208, 146, 96), edge=(234, 140, 60), arm=(196, 110, 176), joint=(90, 170, 90), knob=(240, 226, 206), leg=(214, 130, 70), fan=(222, 142, 74), fan2=(80, 150, 70))
FORMS['MantisTwinSpear']['opt']['pal']['club'] = (226, 130, 64)
# octopuses
def O(n, *pal, **k): add(n, 'octopus', lambda i, m: m.pivot == 0 and i < 14, opt=dict(pal=pal, **k))
MB = ((120, 200, 160), (210, 200, 90), (110, 180, 220), (214, 140, 80), (190, 130, 210), (190, 196, 214))
O('OctopusJuggler', (164, 82, 198), (118, 56, 146), (222, 180, 234), (216, 150, 230), (232, 206, 96), crown=(176, 92, 212), balls=MB, air=((-13, 101), (0, 106), (13, 101)))
O('OctopusBlueRinged', (228, 188, 96), (200, 156, 72), (246, 226, 180), (240, 208, 130), (240, 214, 120), crown=(236, 200, 104), rings=((52, 96, 246), (34, 28, 54), 9.6), balls=False, warts=.5)
O('OctopusManyArmed', (232, 166, 80), (184, 118, 56), (248, 216, 170), (250, 200, 120), (90, 240, 190), crown=(240, 180, 90), raised=3, balls=MB, air=((-24, 106), (-8, 112), (8, 112), (24, 106)))
O('OctopusInk', (100, 78, 110), (64, 50, 74), (168, 148, 178), (130, 106, 144), (210, 200, 130), crown=(92, 74, 104), balls=((96, 110, 124), (70, 90, 110)), ink=1)
O('OctopusTetrodotoxin', (136, 96, 42), (100, 70, 32), (200, 168, 120), (160, 118, 60), (230, 196, 110), crown=(140, 98, 42), rings=((70, 206, 250), (16, 12, 10)), balls=False, warts=.5)
O('OctopusMimic', (104, 80, 44), (82, 60, 34), (240, 226, 202), (124, 98, 60), (230, 206, 130), crown=(104, 80, 44), stripes=(240, 226, 202), balls=False, warts=.5)
# lionfish
def L(n, bar, acc, lt, tip=(120, 238, 84), ey=(214, 200, 74), keep=base, **k):
	pr = [((158, 50, 42), bar), ((208, 108, 62), acc), ((222, 140, 78), acc), ((250, 241, 222), lt), ((120, 238, 84), tip), ((214, 200, 74), ey)]
	add(n, 'lionfish', keep, scale=1.18, shift=(0, 0, 1), lift=.74, edit=[('V = paint_of(.74)', f'V = recolor(.74, {pr})')], **k)
L('LionfishCloud', (96, 44, 124), (120, 224, 76), (200, 240, 178)); L('LionfishParalytic', (34, 72, 138), (98, 156, 214), (232, 240, 248), (110, 220, 250)); L('LionfishMiasma', (76, 66, 50), (186, 204, 70), (236, 244, 146), keep=after(10, (1,)))
L('LionfishContagion', (96, 130, 30), (156, 104, 226), (206, 200, 242), (230, 90, 220), (70, 190, 240), keep=after(10, (1,))); L('LionfishFirefish', (198, 58, 66), (232, 140, 144), (252, 226, 220), (250, 206, 200), (236, 130, 60))
add('LionfishStonefish', 'stonefish', scale=1.05)
# thresher sharks
def T(n, bl, dp, wh, ir, keep=base, **k): add(n, 'shark', keep, opt=dict(pal=(bl, dp, wh, ir), **k), scale=.94)
T('ThresherRipper', (120, 92, 80), (88, 66, 58), (238, 235, 228), (230, 190, 110)); T('ThresherSweeper', (108, 122, 142), (86, 98, 116), (238, 238, 234), (230, 224, 180)); T('ThresherFrenzy', (142, 66, 58), (110, 44, 40), (250, 196, 188), (250, 190, 70), after(7))
T('ThresherHemorrhage', (84, 74, 70), (56, 48, 46), (164, 26, 26), (236, 80, 50)); T('ThresherTailWhip', (104, 134, 136), (82, 106, 110), (238, 236, 232), (220, 200, 180), after(8)); T('ThresherCyclone', (128, 119, 112), (100, 94, 90), (232, 234, 238), (130, 200, 240), after(8))
# humpbacks
def H(n, bk, md, wh=(243, 246, 247), keep=(), calves=(), post=None, extra=None):
	ks = lambda i, m: m.pivot in (0, 5) or i in keep; pr = [((80, 95, 124), bk), ((104, 121, 150), md), ((243, 246, 247), wh)]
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
H('HumpbackSonar', (56, 98, 142), (92, 138, 172), extra=sonar((.35, 1.5, 1.7))); H('HumpbackChorus', (98, 70, 132), (136, 108, 166), calves=(CALF,)); H('HumpbackEcholocator', (70, 136, 144), (108, 172, 178), extra=sonar((.25, 1.8, 1.6), 4)); H('HumpbackSpotter', (118, 156, 182), (152, 184, 206), post=dots, extra=sonar((1.1, 1.3, 1.35)))
H('HumpbackGrandChoir', (84, 144, 166), (128, 180, 198), calves=(CALF, (.40, .1, (-14, -78, 56)), (.42, -.1, (-14, 66, 70)), (.36, 0, (14, 80, 46)))); H('HumpbackSongOfTides', (80, 92, 152), (112, 126, 178), calves=(CALF,), keep=range(11, 26))
FORMS['EelArcWelder']['extra'] = lambda: [glass(sphere((38, 0, 112), 12, n=36), (1.0, .50, .06, .5))]
def _yellow(i, m):	# the outermost ring shows yellow in the game
	if i == 13: m.looks[0]['color'] = [2.2, 2.03, 1.16, 1.0]
	return m.pivot in (0, 5) or 11 <= i < 26
FORMS['HumpbackSongOfTides']['keep'] = [('HumpbackSongOfTides', _yellow)]
