"""Parse C++ model tables: pivots(name) -> list of (name,parent,L), parts(name)->list"""
import re, glob, os
SRC='C:/Users/Baiyan/Documents/Unreal Projects/AquaticTowerDefense/Source/AquaticTowerDefense/TowerDefense/'
_txt=None
def txt():
    global _txt
    if _txt is None: _txt=''.join(open(f,encoding='utf-8',errors='replace').read() for f in glob.glob(SRC+'TDModelData*.cpp'))
    return _txt
num=r'(-?[\d.]+)f?'
def block(name, kind):
    t=txt(); i=t.index(f'FTDModel{kind} {name}{kind}s[]'); j=t.index('};',i); return t[i:j]
def pivots(name):
    out=[]
    for m in re.finditer(r'\{ TEXT\("(\w+)"\), (-?\d+), \{ ([^}]*) \}', block(name,'Pivot')):
        out.append((m.group(1), int(m.group(2)), [float(v.strip().rstrip('f')) for v in m.group(3).split(',')]))
    return out
def pivot_world(name):
    P=pivots(name); W=[]
    for n,p,L in P: W.append([a+b for a,b in zip(W[p] if p>=0 else [0,0,0], L)])
    return W
def parts(name):
    out=[]
    for line in block(name,'Part').split('\n'):
        nums=re.findall(r'-?\d+\.?\d*(?:e-?\d+)?',line)
        if len(nums)>=18:
            v=[float(x) for x in nums[:18]]
            out.append(dict(pivot=int(v[0]),shape=int(v[1]),mat=int(v[2]),flags=int(v[3]),L=v[4:7],S=v[7:10],Q=v[10:14],C=v[14:18],comment=line.split('//')[1].strip() if '//' in line else ''))
    return out
