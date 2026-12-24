"""python -B splashscreen.py <Application.ico> <Splash.bmp>  the picture shown while the game starts: the program's icon beside the name. icons.py makes it too"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def make(icon, out):
	W, H, K = 720, 370, 4	# (drawn four times as large, so the lines come out smooth)
	bg = Image.new('RGBA', (1, H)); [bg.putpixel((0, y), (int(4 + 6 * (1 - y / H)), int(30 + 50 * (1 - y / H)), int(60 + 70 * (1 - y / H)), 255)) for y in range(H)]; bg = bg.resize((W, H))
	light = Image.new('RGBA', (W, H), (120, 200, 255, 0)); d = ImageDraw.Draw(light)
	for x in (90, 250, 430, 600): d.polygon([(x, 0), (x + 60, 0), (x - 70, H), (x - 130, H)], fill=(120, 200, 255, 14))
	bg.alpha_composite(light.filter(ImageFilter.GaussianBlur(12)))
	glow = Image.new('RGBA', (W, H), (80, 200, 255, 0)); ImageDraw.Draw(glow).ellipse((50, 65, 290, 305), fill=(80, 200, 255, 80)); bg.alpha_composite(glow.filter(ImageFilter.GaussianBlur(28)))
	art = Image.new('RGBA', (W * K, H * K), (110, 220, 255, 0)); d = ImageDraw.Draw(art); random.seed(3); n = 0; tx = 310
	while n < 22:	# bubbles, clear of the icon and the words
		x, y, r = random.uniform(0, W), random.uniform(0, H), random.uniform(1.5, 4.5)
		if 290 < x < 700 and 80 < y < 300 or 40 < x < 300 and 55 < y < 315: continue
		d.ellipse([v * K for v in (x - r, y - r, x + r, y + r)], outline=(150, 215, 255, 170), width=K); n += 1
	font = lambda name, size: ImageFont.truetype(f'C:/Windows/Fonts/{name}.ttf', size * K)
	for k in (3, 2, 1, 0): d.text((tx * K, (96 + k) * K), 'AQUATIC', font=font('segoeuib', 76), fill=(0, 15, 35) if k else (110, 220, 255))
	d.text(((tx + 3) * K, 192 * K), 'T O W E R   D E F E N S E', font=font('segoeui', 25), fill=(220, 240, 255))
	d.line([((tx + 4 + i / 4) * K, (240 + 4 * math.sin(i * .0225)) * K) for i in range(1200)], fill=(110, 220, 255, 200), width=2 * K, joint='curve')
	d.text(((tx + 4) * K, 262 * K), 'Build a maze on the seabed and protect the reef', font=font('segoeuisl', 17), fill=(165, 204, 224))
	bg.alpha_composite(art.convert('RGBa').resize((W, H), Image.LANCZOS).convert('RGBA'))
	ico = Image.open(icon); ico.size = (256, 256); bg.alpha_composite(ico.convert('RGBa').resize((220, 220), Image.LANCZOS).convert('RGBA'), (60, 75)); bg.convert('RGB').save(out)


if __name__ == '__main__': make(*sys.argv[1:3])
