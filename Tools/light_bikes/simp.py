import numpy as np,ctypes,meshoptimizer,sys
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)));from lib import *
P_,S_=ctypes.c_void_p,ctypes.c_size_t
_c=meshoptimizer.simplifier.lib.meshopt_simplifyWithAttributes
_c.argtypes=[P_,P_,S_,P_,S_,S_,P_,S_,P_,S_,P_,S_,ctypes.c_float,ctypes.c_uint,P_];_c.restype=S_
def weld(p,tol=2e-5,extra=None):
    q=np.round(p.reshape(-1,3)/tol).astype(np.int64)
    if extra is not None:q=np.c_[q,np.repeat(extra,3)]
    _,f,i=np.unique(q,axis=0,return_index=True,return_inverse=True);t=i.reshape(-1,3)
    ok=(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2]);return p.reshape(-1,3)[f],t,ok
def vnorm(v,t):
    f=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]);n=np.zeros_like(v)
    for i in range(3):np.add.at(n,t[:,i],f)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-15)
def simplify(p,target,comp=None,weight=None,shading=.004,prune=True):
    """p (n,3,3); weight per component id (comp per tri). returns new triangles + comp"""
    comp=np.zeros(len(p),int) if comp is None else comp
    _,cid=np.unique(comp,return_inverse=True);uc=np.unique(comp)
    v,t,ok=weld(p,extra=cid);t=t[ok];tc=cid[ok]
    _,once=np.unique(np.sort(t,1),axis=0,return_index=True);t=t[once];tc=tc[once]
    vc=np.zeros(len(v),int);vc[t.ravel()]=np.repeat(tc,3)
    if len(t)<=target:return v[t],uc[tc]
    n=vnorm(v,t);k=len(uc)
    lo=np.full((k,3),1e9);hi=-lo;np.minimum.at(lo,vc[t.ravel()],v[t.ravel()]);np.maximum.at(hi,vc[t.ravel()],v[t.ravel()]);c=(lo+hi)/2
    w=np.ones(k) if weight is None else np.array([weight[i] for i in uc])
    s=((v-c[vc])*w[vc][:,None]+c[vc]).astype(np.float32);s=np.ascontiguousarray(s);na=np.ascontiguousarray(n,np.float32)
    idx=np.ascontiguousarray(t.ravel(),np.uint32)
    for opt,err in([(meshoptimizer.SIMPLIFY_PRUNE,.004)] if prune else [])+[(0,1.)]:
        out=np.zeros_like(idx)
        m=meshoptimizer.simplify_with_attributes(out,idx,s,na,np.full(3,shading,np.float32),target_index_count=target*3,target_error=err,options=opt)
        idx=out[:m].copy()
        if m<=target*3:break
    t=idx.reshape(-1,3);return v[t],uc[vc[t[:,0]]]
def ringmesh(profile,sides,axis_yz,closed=False):
    """revolve (x,r) profile round the x axis at axis_yz; outward facing for a profile going from +x to -x"""
    a=np.linspace(0,2*np.pi,sides,endpoint=False);pr=np.array(profile,float);n=len(pr)
    g=np.stack([np.repeat(pr[:,0][:,None],sides,1),axis_yz[0]+pr[:,1][:,None]*np.cos(a),axis_yz[1]+pr[:,1][:,None]*np.sin(a)],-1)
    o=[]
    for i in range(n if closed else n-1):
        j=(i+1)%n
        for k in range(sides):
            l=(k+1)%sides;q=[g[i,k],g[j,k],g[j,l],g[i,l]]
            for A in((0,1,2),(0,2,3)):
                T=np.array([q[x] for x in A])
                if np.linalg.norm(np.cross(T[1]-T[0],T[2]-T[0]))>1e-9:o.append(T)
    return np.array(o)
def chain_belt(pts,thick,x0,x1,segs=44):
    from scipy.spatial import ConvexHull
    h=pts[ConvexHull(pts).vertices];h=np.r_[h,h[:1]];d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))]
    s=np.linspace(0,d[-1],segs,endpoint=False);o=np.c_[np.interp(s,d,h[:,0]),np.interp(s,d,h[:,1])]
    tn=np.roll(o,-1,0)-np.roll(o,1,0);tn/=np.linalg.norm(tn,axis=1,keepdims=True);nr=np.c_[tn[:,1],-tn[:,0]]
    i=o-nr*thick;R=[]
    A=lambda x,q:np.c_[np.full(len(q),x),q]
    loops=[A(x1,o),A(x0,o),A(x0,i),A(x1,i)]
    for a,b in zip(loops,loops[1:]+loops[:1]):
        for k in range(segs):
            l=(k+1)%segs;R+= [[a[k],b[k],b[l]],[a[k],b[l],a[l]]]
    R=np.array(R);c=np.array([0,*o.mean(0)])
    f=np.cross(R[:segs*2,1]-R[:segs*2,0],R[:segs*2,2]-R[:segs*2,0]);out=(f*(R[:segs*2].mean(1)-c))[:,1:].sum()
    return R if out>0 else R[:,::-1]
