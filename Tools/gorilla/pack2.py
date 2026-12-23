"""Packs UV pieces tightly by trying them as pictures. Quarter turns only. pack(tris, piece_id, seconds, seed) -> new uv, filled share"""
import numpy as np
from scipy.fft import rfft2,irfft2
from scipy.ndimage import binary_dilation
from PIL import Image,ImageDraw
N=320
def mask(t,k,pad):                                # t triangles from 0,0, k grid cells for each unit
    w,h=(np.ceil(t.reshape(-1,2).max(0)*k).astype(int)+1+2*pad);ss=4
    im=Image.new('L',(int(w)*ss,int(h)*ss));d=ImageDraw.Draw(im)
    for q in (t*k+pad)*ss:d.polygon([tuple(p) for p in q],fill=255,outline=255)
    a=np.array(im).reshape(h,ss,w,ss).any((1,3));return binary_dilation(a,np.ones((3,3)),iterations=pad) if pad else a
def turn(t,r):
    R=[[1,0],[0,1]],[[0,-1],[1,0]],[[-1,0],[0,-1]],[[0,1],[-1,0]];u=t@np.array(R[r],float);return u-u.reshape(-1,2).min(0)
def place(P,k,order,pad=1):
    F=np.zeros((N,N),np.float32);out={};Y,X=np.mgrid[:N,:N];M=N+128
    for i in order:
        best=None;f=rfft2(F,(2*N,2*N),workers=1)
        for r in range(4):
            a=mask(P[i][r],k,0);h,w=a.shape
            if h>N or w>N:continue
            g=irfft2(f*np.conj(rfft2(a.astype(np.float32),(2*N,2*N))),(2*N,2*N))[:N-h+1,:N-w+1]
            ok=g<.5
            if not ok.any():continue
            y,x=Y[:N-h+1,:N-w+1],X[:N-h+1,:N-w+1];c=np.where(ok,np.maximum(y+h,x+w)*4.+(y+h)+(x+w)+.02*(y+x),1e9);j=np.unravel_index(c.argmin(),c.shape)
            if best is None or c[j]<best[0]:best=(c[j],r,j[0],j[1],a)
        if best is None:return None
        _,r,y,x,a=best;h,w=a.shape;b=np.pad(a,2);b=binary_dilation(b,np.ones((3,3)),iterations=2)
        y0,x0=y-2,x-2;ys,xs=max(0,y0),max(0,x0);ye,xe=min(N,y0+h+4),min(N,x0+w+4);F[ys:ye,xs:xe]=np.maximum(F[ys:ye,xs:xe],b[ys-y0:ye-y0,xs-x0:xe-x0]);out[i]=(r,y,x)
    return out
def pack(tri,pid,tries=130,seed=13):
    rng=np.random.default_rng(seed);ids=np.unique(pid);
    ar=lambda t:abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0])).sum()/2
    tot=ar(tri);P={i:[turn(tri[pid==i],r) for r in range(4)] for i in ids};size={i:np.prod(np.ptp(P[i][0].reshape(-1,2),0)) for i in ids}
    base=sorted(ids,key=lambda i:-size[i]);best=(0,None,None,None);order=list(base);k=np.sqrt(.55/tot)*N;n=0
    while n<tries:
        o=list(best[3] or base)
        if n:
            for _ in range(rng.integers(1,4)):
                a,b=rng.integers(0,len(o),2);o.insert(b,o.pop(a))
        k=(best[1] or k/1.012)*1.006;r=place(P,k,o);n+=1
        while r is not None:best=(tot*(k/N)**2,k,r,o);k*=1.006;r=place(P,k,o)
        if best[1] is None:k*=.95;best=(0,None,None,None)
    uv=tri.copy();f,k,r,_=best
    for i in ids:q,y,x=r[i];uv[pid==i]=(P[i][q]*k+[x+.5,y+.5])/N
    return uv,f,n
def grow(uv,pid,most=1.2,gap=2,G=512):
    """Lets pieces grow into the empty space beside them, at most `most` times, sliding a little when that helps."""
    ids=np.unique(pid);uv=uv.copy();sc={i:1. for i in ids};live=set(ids)
    def m(t,pad):
        im=Image.new('L',(G*2,G*2));d=ImageDraw.Draw(im)
        for q in t*G*2:d.polygon([tuple(p) for p in q],fill=255,outline=255)
        a=np.array(im).reshape(G,2,G,2).any((1,3));return binary_dilation(a,np.ones((3,3)),iterations=pad) if pad else a
    B={i:m(uv[pid==i],gap) for i in ids}
    while live:
        for i in sorted(live,key=lambda i:sc[i]):
            oth=np.zeros((G,G),bool)
            for j in ids:
                if j!=i:oth|=B[j]
            t=uv[pid==i];c=(t.reshape(-1,2).min(0)+t.reshape(-1,2).max(0))/2;ok=False
            s=1.02 if sc[i]*1.02<=most else 0
            for dx,dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1),(3,0),(-3,0),(0,3),(0,-3),(3,3),(-3,-3),(3,-3),(-3,3)):
                if not s:break
                q=(t-c)*s+c+np.array([dx,dy])*1.5/G
                if q.min()<.002 or q.max()>.998:continue
                if not (m(q,0)&oth).any():ok=True;break
            if ok:uv[pid==i]=q;sc[i]*=s;B[i]=m(q,gap)
            else:live.discard(i)
    a=abs((uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,1,1]-uv[:,0,1])*(uv[:,2,0]-uv[:,0,0])).sum()/2
    return uv,a,sc
