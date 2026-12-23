import numpy as np,sys,time
from scipy.fft import rfft2,irfft2
from scipy.ndimage import binary_dilation
from PIL import Image,ImageDraw
from multiprocessing import Pool
d=np.load('uv2/pre.npz');u=d['uv'];ids=d['isl'];part=d['part'];Q=np.unique(ids)
S=512;G=15*S/2048;R0=int(np.ceil(G))
yy,xx=np.mgrid[-R0:R0+1,-R0:R0+1];disk=np.hypot(xx,yy)<=G+.5
def rot(w,r):
    for _ in range(r):w=np.stack([-w[...,1],w[...,0]],-1)
    return w
base={}
for q in Q:
    a=part[ids==q][0];base[q]=[rot(u[ids==q],r) for r in ((0,1,2,3) if a or q in(61,63) else (0,))]
def mask(w,sc):
    w=(w-w.reshape(-1,2).min(0))*sc*S*4;e=np.ceil(w.reshape(-1,2).max(0)/4).astype(int)+1;im=Image.new('L',(e[0]*4,e[1]*4));dr=ImageDraw.Draw(im)
    for t in w:dr.polygon([tuple(p) for p in t],fill=1,outline=1)
    return np.array(im).reshape(e[1],4,e[0],4).max((1,3)).astype(bool)
def run(a):
    seed,sc,M=a;rng=np.random.default_rng(seed);bw=int(8*S/2048)
    area={q:M[q][0].sum() for q in Q};o=sorted(Q,key=lambda q:-area[q]*np.exp(rng.normal(0,.45 if seed else 0)))
    big=[q for q in o if area[q]>300];o=big+sorted([q for q in o if area[q]<=300],key=lambda q:-area[q])
    occ=np.ones((S,S),bool);occ[bw:-bw,bw:-bw]=0;pos={};A=np.array([rng.random(),1.])*rng.choice([1,.3]);
    if rng.random()<.5:A=A[::-1]
    for q in o:
        fo=rfft2(occ.astype(np.float32));best=None
        for r,m in enumerate(M[q]):
            h,w=m.shape
            if h>=S or w>=S:continue
            k=irfft2(fo*np.conj(rfft2(m.astype(np.float32),(S,S))),(S,S))[:S-h,:S-w]<.5
            if not k.any():continue
            y,x=np.nonzero(k);c=A[0]*(x+w*.5)+A[1]*(y+h*.5);i=c.argmin()
            if best is None or c[i]<best[0]:best=(c[i],r,x[i],y[i])
        if best is None:return seed,None
        _,r,x,y=best;m=M[q][r];pad=np.pad(m,R0);dl=binary_dilation(pad,disk);h,w=dl.shape;Y,X=y-R0,x-R0
        y0,x0=max(Y,0),max(X,0);y1,x1=min(Y+h,S),min(X+w,S);occ[y0:y1,x0:x1]|=dl[y0-Y:y1-Y,x0-X:x1-X];pos[q]=(r,x,y)
    return seed,pos
if __name__=='__main__':
    ar=lambda t:abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0])).sum()/2
    tot=ar(u);fill=.652;t0=time.time();seed=0
    with Pool(4) as p:
        while time.time()-t0<float(sys.argv[1]):
            sc=np.sqrt(fill/tot);M={q:[mask(w,sc) for w in base[q]] for q in Q};ok=False
            for s,pos in p.imap_unordered(run,[(seed+i,sc,M) for i in range(700)]):
                if pos and not ok:
                    ok=True;out=np.zeros_like(u)
                    for q in Q:
                        r,x,y=pos[q];w=base[q][r];out[ids==q]=(w-w.reshape(-1,2).min(0))*sc+np.array([x,y])/S
                    np.savez('uv2/lowuv.npz',P=d['P'],V=d['V'],uv=out,part=part,isl=ids);print('fill %.3f'%fill,round(time.time()-t0),'s',flush=True);break
            seed+=700
            if ok:fill+=.006
            else:print('no fit at %.3f'%fill,flush=True);break
