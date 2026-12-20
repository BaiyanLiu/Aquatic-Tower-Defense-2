"""python run.py <ATDModels dir> <out dir> [Model ...]
Gives the creature towers archerfish-style eyes (configs.py says where each old eye is), then splits their big surfaces once for finer relief (detail.py).
Run it on the models from before this change: it is not meant to run twice on its own output."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apply import run as eyes; from configs import FAM, FORMS, for_model; from detail import run as detail, atdm
src, out = sys.argv[1], sys.argv[2]; only = sys.argv[3:]; os.makedirs(out, exist_ok=True)
fam_of = {n: f for f in FAM for n in [f] + FORMS[f]}
names = ['Jelly', 'JellyBox', 'JellyMoon', 'AcidVent', 'AcidVentCold', 'AcidVentBlack'] + list(fam_of)
for n in names:
    if only and n not in only: continue
    path = os.path.join(src, n + '.atdm'); tmp = os.path.join(out, n + '.eyes.atdm'); skip = 0
    if n in fam_of: eyes(path, tmp, for_model(fam_of[n], n), verbose=False); skip = len(atdm.read(tmp)) - len(atdm.read(path)); path = tmp
    tot = sum(len(m.lods[0].idx) for m in atdm.read(path))
    print(n, end=''); detail(path, os.path.join(out, n + '.atdm'), int(min(160000, max(135000, tot * 1.22))), skip_last=skip)
    if os.path.exists(tmp): os.remove(tmp)
