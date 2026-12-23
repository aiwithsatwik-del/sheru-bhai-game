import numpy as np
from PIL import Image
import sys
def view(P,N,ax,flip,size=900,c=None,span=None,up=1):
    # ax: depth axis
    o=[i for i in range(3) if i!=ax]
    if up==o[0]: o=[o[1],o[0]]
    u=P[:,o[0]];v=P[:,o[1]];d=P[:,ax]*(1 if flip else -1)
    if flip!=(ax==2): u=-u
    if c is None:
        c=((u.min()+u.max())/2,(v.min()+v.max())/2); span=1.04*max(np.ptp(u),np.ptp(v))
    x=((u-c[0])/span+.5)*size; y=(.5-(v-c[1])/span)*size
    k=(x>=0)&(x<size)&(y>=0)&(y<size)
    x=x[k].astype(int);y=y[k].astype(int);d=d[k];n=N[k]
    s=np.argsort(d,kind='stable')
    nn=n[s]; z=nn[:,ax]*(1 if flip else -1)
    sh=(np.clip(.25+.5*np.abs(z)+.3*nn[:,1],0,1)*255).astype(np.uint8)
    im=np.full((size,size),40,np.uint8); im[y[s],x[s]]=sh
    return Image.fromarray(im)
def load():
    P=np.fromfile('/tmp/w/pos0.bin',np.float32).reshape(-1,3);F=np.fromfile('/tmp/w/idx0.bin',np.uint32).reshape(-1,3).astype(np.int64)
    fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
    N=np.zeros_like(P)
    for a in range(3): N[:,a]=sum(np.bincount(F[:,i],fn[:,a],len(P)) for i in range(3))
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-20
    return P,F,N
if __name__=='__main__':
    P,F,N=load(); np.save('N.npy',N)
    W=Image.new('L',(2700,1800))
    for i,(a,f) in enumerate([(0,1),(0,0),(2,1),(2,0),(1,1),(1,0)]):
        W.paste(view(P,N,a,f,up=1 if a!=1 else 2),((i%3)*900,(i//3)*900))
    W.save('views.png')
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e=np.concatenate([F[:,[0,1]],F[:,[1,2]]]);n,l=connected_components(coo_matrix((np.ones(len(e),np.int8),(e[:,0],e[:,1])),shape=(len(P),)*2),directed=False)
    np.save('lab.npy',l); fl=l[F[:,0]]; b=np.bincount(fl); o=np.argsort(-b); print('comps',n)
    for i in o[:60]:
        q=P[l==i]; print(i,b[i],q.min(0).round(3),q.max(0).round(3))
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),axis=1); key=E[:,0]*len(P)+E[:,1]; key.sort()
    _,c=np.unique(key,return_counts=True); print('boundary',(c==1).sum(),'nonmanifold',(c>2).sum())
