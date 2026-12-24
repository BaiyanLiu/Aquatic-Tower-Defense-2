from kit import *
# cuttlefish: a broad flat mantle with a rippling fin right round it, a head set in the collar, W-shaped pupils, eight tapering arms and two long feeding tentacles with clubs
F = body([(-38, 1.6, 0, -1.6, 2.4, 2), (-31, 5.4, 0, -4.4, 9.4, 2), (-16, 9.6, 0, -7.4, 15.4, 2), (0, 11.2, 0, -8.6, 16.6, 2), (11, 10.8, 0, -8.6, 15, 2), (15.5, 9.4, 0, -8, 13, 2), (18, 5, 0, -5, 7, 2)]); H = body([(8, 7, 0, -7, 9.5, 2), (17, 8.6, .4, -7.6, 11.4, 2), (25, 8.4, .4, -7, 11.6, 2.1), (32, 5.8, 0, -5.4, 8.0, 2.1), (37, 3.4, -.4, -4, 4.8, 2)])
f = lambda P: smin(F(P), H(P), .8)
CR, BR, W = A(228, 208, 174), A(134, 104, 82), A(252, 248, 238)
def col(P, N):
	x, z = P[:, 0], P[:, 2]; w = fbm(P * .13 + 3, 3); up = ss(-.05, .35, N[:, 2]); y = np.abs(P[:, 1]); b = np.sin((x + 2.2 * w + .012 * y ** 2) * 1.02); c = lerp(CR, BR, ss(.10, .45, b) * ss(17, 12, y + 4 * w) * up * (x < 15) * .92); hd = x > 15.5; c = lerp(c, BR, ss(.0, .35, fbm(P * .35 + 8, 2)) * hd * up * .7); d, _, h = cells(P, 2.2, 6); c = lerp(c, W, ss(.75, .4, d) * (h > .5) * up * .75); c = lerp(c, W, ss(-.1, -.5, N[:, 2]) * .8); return c * (1 + .04 * noise(P * 1.4))[:, None]
def disp(P, N): d, _, h = cells(P, 3.4, 9); return .45 * ss(1.1, .2, d) * (h > .5) * ss(.1, .5, N[:, 2])
out = [mesh(f, (-41, -19, -11), (40, 19, 14), .42, disp, col)]
xs = np.linspace(13, -37.6, 26); fin = rayfin([(x, F.wid(x) - 1.0, F.mid(x)) for x in xs], [(x - 1.2 - 4.4 * ss(-26, -38, x), F.wid(x) + 6.4 * ss(14.5, 6, x) - 3.2 * ss(-30, -38, x), 2.0 * np.sin(i * 1.15)) for i, x in enumerate(xs)], 90, lambda P, u, v, r: lerp(lerp(CR, W, ss(.1, .5, v)), (170, 206, 222), ss(.72, .82, v) * ss(.93, .88, v)) * (.88 + .14 * r)[:, None], sub=3, nv=20, thick=.8, ray=.10, close=2); out += [fin, flip(fin)]
ac = lambda P, t: lerp(lerp(CR, BR, ss(.1, .5, np.sin(t * 38)) * .65), W, ss(.7, 1, t) * .4)
for i, (y, z, dy, dz) in enumerate(((1.9, 2.4, .10, .16), (4.6, 1.0, .26, .10), (5.4, -1.4, .30, -.06), (3.2, -3.2, .16, -.14))): L = (24, 25, 26, 27)[i]; b = A(34.5, y, z); s = swept([b, b + A(L * .4, L * .4 * dy + .6, L * .4 * dz + 1.2), b + A(L * .8, L * .8 * dy, L * .8 * dz - .6), b + A(L, L * dy * .8, L * dz - 3)], [2.5, 2.2, 1.3, .15], ac, 12, 40, squash=.8); out += [s, flip(s)]
b = A(35, 1.4, -1.6); s = swept([b, (48, 3.4, -2.6), (60, 5.4, -5), (66, 6.4, -6)], [1.2, 1.0, 1.0, 1.1], ac, 10, 34); out += [s, flip(s)]; q = mesh(tube([(65, 6.3, -5.8), (70, 6.8, -6.8), (76, 6.8, -9)], [1.2, 2.5, .5], n=60), (62, 2, -13), (79, 11, -2), .22, None, lambda P, N: np.tile(lerp(CR, W, .6), (len(P), 1))); out += [q, flip(q)]
p, n = hit(f, (24.5, 0, 2.2), (.12, 1, .22)); e = eye(p - n * .7, n, 4.6, (128, 206, 78), CR * .85, slit=(.66, .17), rim=(40, 50, 26), dome=.72, lid=.24, streak=.35); out += e + [flip(q) for q in e]
