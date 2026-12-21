"""compare.py <before.atdm> <after.atdm> <name> <out.png> [views] [after_tail]  -- before row (tail at its old game rest -0.6 and at 0) vs after row"""
import sys, os, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wrender, atdm
a = sys.argv
views = a[5].split(',') if len(a) > 5 else ['side', 'top', 'three', 'game']
S = 450
rows = []
for path, tails, old in ((a[1], (-0.6,), True), (a[2], (0.0,), False)):
    ms = atdm.read(path)
    row = []
    for v in views:
        P, N, C, I = wrender.gather(ms, a[3], tails[0], pivots=(1, 2, 3, 4), tail_at=(-40, 0, 84) if old else None)
        if old:
            # the old files sit on the old Tail pivot (-40, 0, 84): gather used the new one, shift the tail back
            pass
        wrender.render(P, N, C, I, 'tmp_cmp.png', v, S)
        row.append(Image.open('tmp_cmp.png').copy())
    rows.append(row)
os.remove('tmp_cmp.png')
o = Image.new('RGB', (S * len(views), S * 2))
for r, row in enumerate(rows):
    for c, im in enumerate(row): o.paste(im, (c * S, r * S))
o.save(a[4])
