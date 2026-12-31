"""Shells for the distance: keep the pieces that matter for the look, drop small ones (the bake paints them on what lies behind)."""
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
VIEW=[np.array(v,float)/np.linalg.norm(v) for v in((1,0,.15),(0,-1,.15),(-1,1,.3),(1,-1,.6),(1,1,.2),(0,.05,1),(-1,-1,.3),(1,-.2,1.2),(-1,.3,.1),(.4,1,.15),(-.4,-1,.5),(1,-.6,.08))]
def two(A): return A[:,:,9].mean(1)>.5
class Shells:
    def __init__(s,A):
        s.A=A;p=A[...,:3].reshape(-1,3);s.c=(p.min(0)+p.max(0))/2;s.R=np.linalg.norm(np.ptp(p,axis=0))/2;s.d=2*s.R;s.o,s.r=s.rays(170);s.D0,s.F0=s.shot(A)
    def rays(s,k):
        q=np.linspace(-1,1,k)*s.R*.95;O=[];D=[]
        for v in VIEW:
            u=np.cross(v,[0,0,1.]);u/=np.linalg.norm(u);w=np.cross(u,v);X,Y=np.meshgrid(q,q);o=(s.c+v*s.R*3+X[...,None]*u+Y[...,None]*w).reshape(-1,3);O.append(o);D.append(np.broadcast_to(-v,o.shape))
        return np.concatenate(O).astype('f4'),np.concatenate(D).astype('f4')
    def shot(s,A):
        if len(A)<2:return np.full(len(s.o),1e6),np.ones(len(s.o),bool)
        q=rs.EmbreeScene();TriangleMesh(q,A[...,:3].astype('f4'));r=q.run(s.o,s.r,output=1);T=A[...,:3];nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);i=r['primID'];h=i>=0
        return np.where(h,r['tfar'],1e6),np.where(h,((nn[np.maximum(i,0)]*s.r).sum(1)<0)|two(A)[np.maximum(i,0)],True)
    def score(s,A,k=.006):
        D,F=s.shot(A);m=(s.D0<1e5)|(D<1e5);return float(((abs(D-s.D0)<max(.2,s.d*k))&(F|~s.F0))[m].mean())
def pieces(A):
    q=np.round(A[...,:3].reshape(-1,3)*1000).astype(int);_,v=np.unique(q,axis=0,return_inverse=True);v=v.ravel();t=np.repeat(np.arange(len(A)),3)
    g=coo_matrix((np.ones(len(v)),(t,v+len(A))),shape=(len(A)+v.max()+1,)*2);return np.unique(connected_components(g,directed=False)[1][:len(A)],return_inverse=True)[1]
def choose(sh,A,budget,tol):
    c=pieces(A);nc=np.bincount(c);q=rs.EmbreeScene();TriangleMesh(q,A[...,:3].astype('f4'));o=sh.o.copy();r=q.run(o,sh.r,output=1);h=r['primID']>=0;o=o[h];dr=sh.r[h];first=c[r['primID'][h]];t0=r['tfar'][h].copy();back=np.full(len(o),1e6);live=np.arange(len(o));t=t0.copy();T=A[...,:3];nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
    for _ in range(6): # what would be seen if this piece were gone
        x=o[live]+dr[live]*(t[live]+.003)[:,None];r=q.run(x.astype('f4'),dr[live],output=1);i=r['primID'];hit=i>=0;t[live]+=np.where(hit,r['tfar']+.003,0);j=np.maximum(i,0);other=hit&(c[j]!=first[live])&(((nn[j]*dr[live]).sum(1)<0)|two(A)[j]);back[live[other]]=t[live[other]];live=live[hit&~other]
        if not len(live):break
    gap=back-t0;val=np.bincount(first,weights=np.clip(gap/tol,.04,1)**1.5,minlength=len(nc));keep=np.zeros(len(nc),bool);n=0
    first_budget=budget
    def fill(val,share):
        nonlocal n,budget
        cap=budget*share
        for k in np.argsort(-val): # what everybody sees comes first
            if val[k]<val.sum()*.0025:break
            if not keep[k] and n+nc[k]<=(cap*.8 if val[k]<val.sum()*.008 else budget*2 if val[k]<val.sum()*.04 else 1e9): keep[k]=1;n+=nc[k]
        budget=max(budget,n+first_budget*.4 if share<=.6 else 0);cap=budget*share if share>.6 else max(n+first_budget*.1,cap)
        for k in np.argsort(-val/np.maximum(nc,6)):
            if val[k]>0 and not keep[k] and n+nc[k]<=cap: keep[k]=1;n+=nc[k]
    fill(val,.6);D,_=sh.shot(A);full=np.full(len(sh.o),-1);full[h]=first
    for part in(.7,.8,.9,1): # then look where holes are left and close those
        x,f=sh.shot(A[keep[c]]);bad=((abs(x-D)>tol)|~f)&(full>=0);fill(np.bincount(full[bad],minlength=len(nc)).astype(float),part)
    return keep[c]

def seen(sh,A):
    q=rs.EmbreeScene();TriangleMesh(q,A[...,:3].astype('f4'));i=q.run(sh.o,sh.r,output=1)['primID'];return np.bincount(i[i>=0],minlength=len(A))>0

def curved(A,c):
    """True for pieces that are round. Flat walls with holes stay out, because fewer triangles would fold them."""
    T=A[...,:3];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);n=np.round(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)*8).astype(int)
    u=np.unique(np.column_stack([c,n]),axis=0);return (np.bincount(u[:,0],minlength=c.max()+1)>12)[c]&(np.bincount(c)[c]>40)
