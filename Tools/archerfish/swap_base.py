"""Give the Swordfish and Narwhal forms the archerfish's base: python swap_base.py <atdm.py dir> <new Harpoon.atdm> <form.atdm> <out.atdm>"""
import sys; sys.path.insert(0, sys.argv[1]); import atdm
base = [m for m in atdm.read(sys.argv[2]) if m.pivot == 0]
form = atdm.read(sys.argv[3])
out = base + [m for m in form if m.pivot != 0]
atdm.write(sys.argv[4], out)
print(sys.argv[4], [(m.pivot, m.solid) for m in out])
