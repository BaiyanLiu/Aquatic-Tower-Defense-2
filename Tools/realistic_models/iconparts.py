import sys,glob,os,numpy as np; from PIL import Image; from scipy import ndimage as nd
for p in sorted(glob.glob(sys.argv[1]+'/*.png')):
    n=os.path.basename(p)[:-4]
    if n=='sheet': continue
    a=np.asarray(Image.open(p).convert('RGBA')).astype(int); m=a[...,3]>200; l,k=nd.label(m,np.ones((3,3))); s=nd.sum(m,l,range(1,k+1)); s=[int(x) for x in sorted(s,reverse=True) if x>12]
    if len(s)>1: print(n,s)
