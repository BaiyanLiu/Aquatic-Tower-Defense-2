import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def comps(L):
    n=len(L.pos)
    key=np.round(L.pos*200).astype(np.int64)
    _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel()
    t=inv[L.idx]
    r=np.concatenate([t[:,0],t[:,1]]); c=np.concatenate([t[:,1],t[:,2]])
    m=inv.max()+1
    g=coo_matrix((np.ones(len(r)),(r,c)),shape=(m,m))
    k,lab=connected_components(g,directed=False)
    return k, lab[inv]
