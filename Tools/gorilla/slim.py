"""Flattens one UV piece with little stretch, starting from any layout without flips. Thin triangles are fattened first."""
import numpy as np,scipy.sparse as sp
from scipy.sparse.linalg import splu
def slim(X,F,U,iters=60,thin=.12):
    """X = corners of each triangle in 3D (m,3,3), F = welded UV point of each corner, U = UV points."""
    A=X[:,1]-X[:,0];B=X[:,2]-X[:,0];la=np.linalg.norm(A,axis=1);g=la.mean()*.02;la=np.maximum(la,g);ex=A/la[:,None]
    bx=(B*ex).sum(1);by=np.linalg.norm(B-bx[:,None]*ex,axis=1);by=np.maximum(by,thin*np.maximum(la,np.linalg.norm(B,axis=1)))
    m=len(F);n=len(U);w=la*by/2;w=w/w.sum();D=np.zeros((m,2,3));D[:,0,0]=-1/la;D[:,0,1]=1/la;D[:,1,2]=1/by;D[:,1,1]=-bx/(la*by);D[:,1,0]=(bx/la-1)/by
    r=np.arange(m);G=[sp.csr_matrix((D[:,k].ravel(),(np.repeat(r,3),F.ravel())),(m,n)) for k in (0,1)]
    def jac(U):return np.stack([G[0]@U,G[1]@U],2)             # J[t]: rows u,v and columns x,y
    def en(U):
        J=jac(U);d=np.linalg.det(J)
        if (d<=1e-12).any():return np.inf
        f=(J**2).sum((1,2));return float((w*(f+f/d**2)).sum())
    U=U.copy();J=jac(U)
    if (w*np.linalg.det(J)).sum()<0:U[:,0]*=-1;J=jac(U)
    flips=int((np.linalg.det(J)<=0).sum())
    U/=np.sqrt(abs((w*np.linalg.det(J)).sum()));E=en(U)
    if not np.isfinite(E):return U,E,flips
    for _ in range(iters):
        J=jac(U);u,s,vt=np.linalg.svd(J);sg=np.sign(np.linalg.det(u@vt));ds=s-s**-3.
        wt=np.sqrt(np.where(abs(s-1)<1e-6,2,ds/np.where(abs(s-1)<1e-6,1,s-1)))
        W=np.einsum('tij,tj,tkj->tik',u,wt,u);Rr=u@vt
        rows=[];rhs=[]
        q=np.sqrt(w)
        for i in (0,1):
            for k in (0,1):
                dg=lambda a:sp.diags(q*a)
                rows.append(sp.hstack([dg(W[:,i,0])@G[k],dg(W[:,i,1])@G[k]]));rhs.append(q*(W[:,i,0]*Rr[:,0,k]+W[:,i,1]*Rr[:,1,k]))
        M=sp.vstack(rows).tocsr();lam=1e-5;x0=U.T.ravel()
        S=splu((M.T@M+lam*sp.eye(2*n)*(1/ n)).tocsc());x=S.solve(M.T@np.concatenate(rhs)+lam/n*x0)
        P=x.reshape(2,-1).T-U;a=1.
        J1=jac(P);aa=np.linalg.det(J1);cc=np.linalg.det(J);bb=np.linalg.det(J+J1)-aa-cc  # largest step before a flip
        disc=bb*bb-4*aa*cc
        with np.errstate(all='ignore'):
            rt=np.stack([(-bb-np.sqrt(disc))/(2*aa),(-bb+np.sqrt(disc))/(2*aa)]);rt=rt[np.isfinite(rt)&(rt>0)]
        if len(rt):a=min(1.,.8*rt.min())
        for _ in range(25):
            e=en(U+a*P)
            if e<E:break
            a*=.5
        else:break
        U=U+a*P;stop=(E-e)<1e-5*E;E=e
        if stop:break
    return U,E,flips
def tutte(X,F,n):
    """Safe start: outer edge on a circle, every inner point in the middle of its neighbours. Returns None if the piece is not one flat sheet."""
    e={}
    for a,b,c in F:
        for p,q in ((a,b),(b,c),(c,a)):e[(p,q)]=e.get((p,q),0)+1
    nx={}
    for (p,q),k in e.items():
        if (q,p) not in e:
            if p in nx:return None,'edge touches itself'
            nx[p]=q
    if not nx:return None,'closed'
    P=np.zeros((n,3));P[F.ravel()]=X.reshape(-1,3);s=next(iter(nx));L=[s]
    while nx[L[-1]]!=s:L.append(nx[L[-1]])
    if len(L)!=len(nx):return None,'has holes'
    E=len({tuple(sorted(k)) for k in e});chi=n-E+len(F)
    if chi!=1:return None,'chi %d'%chi
    d=np.linalg.norm(P[L]-P[L[1:]+L[:1]],axis=1);t=np.r_[0,np.cumsum(d)[:-1]]/d.sum()*2*np.pi
    U=np.zeros((n,2));U[L]=np.c_[np.cos(t),np.sin(t)];inn=np.setdiff1d(np.arange(n),L)
    r=[p for p,q in e]+[q for p,q in e];c=[q for p,q in e]+[p for p,q in e]
    A=sp.csr_matrix((np.ones(len(r)),(r,c)),(n,n));D=sp.diags(np.asarray(A.sum(1)).ravel());M=(D-A).tocsr()
    if len(inn):U[inn]=splu(M[inn][:,inn].tocsc()).solve(-(M[inn][:,L]@U[L]))
    return U,'ok'
