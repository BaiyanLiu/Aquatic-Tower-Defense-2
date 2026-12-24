"""python -B splashscreen.py <logo_big.png> <Splash.bmp>  the picture shown while the game starts: the logo beside the name, in open water with light falling in. icons.py makes it too"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H, K = 900, 460, 2	# (drawn twice as large, so everything comes out smooth)


def letters(size, xy, text, font, top, bottom, gap=0, stroke=0, edge=(3, 24, 56)):
	"""Words whose colour runs from top to bottom, on a dark edge"""
	m, e = Image.new('L', size, 0), Image.new('L', size, 0); x, y = xy; box = font.getbbox(text)
	for c in text: ImageDraw.Draw(m).text((x, y), c, font=font, fill=255); ImageDraw.Draw(e).text((x, y), c, font=font, fill=255, stroke_width=stroke); x += font.getlength(c) + gap
	t = np.clip((np.arange(size[1]) - y - box[1]) / (box[3] - box[1]), 0, 1)[:, None]; stops = np.array([top, top, bottom], float); col = np.stack([np.interp(t[:, 0], (0, .3, 1), stops[:, i]) for i in range(3)], 1)
	face = Image.fromarray(np.dstack([np.broadcast_to(col[:, None], (size[1], size[0], 3)), np.asarray(m)]).astype(np.uint8), 'RGBA'); o = Image.new('RGBA', size, edge + (0,))
	drop = Image.new('RGBA', size, (0, 10, 30, 0)); drop.putalpha(e.filter(ImageFilter.GaussianBlur(7 * K)).point(lambda v: int(v * .75))); o.alpha_composite(drop, (0, 4 * K))
	if stroke:
		for d in range(4 * K, -1, -1): q = Image.new('RGBA', size, edge + (0,)); q.putalpha(e); o.alpha_composite(q, (0, d))
	o.alpha_composite(face); hi = np.asarray(m).astype(int); hi = np.clip(hi - np.roll(hi, K, 0), 0, 255) * .8; q = Image.fromarray(np.dstack([np.full(hi.shape + (3,), 255), hi]).astype(np.uint8), 'RGBA'); o.alpha_composite(q); return o, x


def make(logo, out):
	w, h = W * K, H * K; yy, xx = np.mgrid[:h, :w] / K; ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1)); mix = lambda a, b, t: a + (np.asarray(b, float) - a) * t[..., None]
	c = mix(np.array((8, 118, 176.)), (3, 34, 84), ss(0, H, yy)); t = np.arctan2(xx - 300, yy + 190); ray = ss(.15, 1, np.sin(t * 27 + 1.3 * np.sin(t * 11 + 2))) * ss(H * .95, 0, yy); c = mix(c, (120, 226, 246), .30 * ray); c = mix(c, (70, 206, 236), .55 * np.exp(-((xx - 215) ** 2 + (yy - 205) ** 2) / 190 ** 2)); c = mix(c, (2, 16, 44), .55 * ss(.62, 1.15, np.hypot((xx - W / 2) / W * 1.5, (yy - H * .45) / H * 1.25)))
	bg = Image.fromarray(c.clip(0, 255).astype(np.uint8)).convert('RGBA')
	Z = 372 * K; l = Image.open(logo).convert('RGBa').resize((Z, Z), Image.LANCZOS).convert('RGBA'); sh = Image.new('RGBA', (w, h), (0, 12, 34, 0)); m = Image.new('L', (w, h), 0); m.paste(l.getchannel('A'), (29 * K, 54 * K)); sh.putalpha(m.filter(ImageFilter.GaussianBlur(12 * K)).point(lambda v: int(v * .7))); bg.alpha_composite(sh); bg.alpha_composite(l, (29 * K, 44 * K))
	F = lambda n, z: ImageFont.truetype(f'C:/Windows/Fonts/{n}.ttf', int(z * K)); x = 424 * K
	a, end = letters((w, h), (x, 111 * K), 'AQUATIC', F('seguibl', 97), (246, 255, 255), (52, 190, 244), -1 * K, 4 * K); bg.alpha_composite(a)
	f = F('seguisb', 35); T = 'TOWER DEFENSE'; gap = (end - K - x - 6 * K - sum(f.getlength(c) for c in T)) / (len(T) - 1); a, _ = letters((w, h), (x + 4 * K, 227 * K), T, f, (255, 255, 255), (170, 226, 240), gap, 2 * K); bg.alpha_composite(a)
	f = F('segoeui', 17); T = 'Build a maze on the seabed and protect the reef'; a, _ = letters((w, h), ((x + end) / 2 - f.getlength(T) / 2, 289 * K), T, f, (222, 244, 255), (222, 244, 255)); bg.alpha_composite(a); bg.convert('RGB').resize((W, H), Image.LANCZOS).save(out)


if __name__ == '__main__': make(*sys.argv[1:3])
