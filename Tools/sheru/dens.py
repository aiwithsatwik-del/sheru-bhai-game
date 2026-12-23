"""Adds triangles to the finished light Sheru where he differs most from the original scan. Keeps his UV layout."""
import numpy as np,time,sys
from scipy.spatial import cKDTree
t0=time.time();L=np.load('lowuv_12k.npz');A=np.load('acc_hi.npz')
def vn(P,F):
    n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);N=np.stack([sum(np.bincount(F[:,c],n[:,a],len(P)) for c in range(3)) for a in range(3)],1);return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-20)
def high(p):
    if p==0:return np.fromfile('hp.bin',np.float32).reshape(-1,3).astype(float),np.fromfile('hi.bin',np.uint32).reshape(-1,3).astype(int)
    k='_cwg'[p];return A[k+'P'],A[k+'F']
def dens(p,target,cap,mine):
    k=L['part']==p;V0=L['V'][k];u=np.unique(V0);re=np.zeros(len(L['P']),int);re[u]=np.arange(len(u));P=L['P'][u].astype(float);F=re[V0];U=L['uv'][k].astype(float)
    HP,HF=high(p);HN=vn(HP,HF);tr=cKDTree(HP);print(p,'start',len(F),'high',len(HF))
    def proj(m,n):
        d,i=tr.query(m,k=12,workers=4);ok=(HN[i]*n[:,None]).sum(2)>.35;best=np.where(ok.any(1),ok.argmax(1),0);j=i[np.arange(len(m)),best];h=((HP[j]-m)*HN[j]).sum(1,keepdims=True)*HN[j]
        return m+h,np.linalg.norm(h,axis=1)*(ok.any(1))*(d[np.arange(len(m)),best]<cap*1.6)
    while len(F)<target:
        E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);fi=np.tile(np.arange(len(F)),3);co=np.repeat(np.arange(3),len(F));key=np.sort(E,1);ue,inv,cn=np.unique(key,axis=0,return_inverse=True,return_counts=True);inv=inv.reshape(-1)
        fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);fl=np.linalg.norm(fn,axis=1,keepdims=True);fn/=fl+1e-20
        en=np.stack([np.bincount(inv,fn[fi,a],len(ue)) for a in range(3)],1);en/=np.linalg.norm(en,axis=1,keepdims=True)+1e-12
        a,b=P[ue[:,0]],P[ue[:,1]];m=(a+b)/2;ln=np.linalg.norm(a-b,axis=1);q,err=proj(m,en);err=np.where(err>cap,0,err)
        big=np.zeros(len(F));np.maximum.at(big,fi,ln[inv]);rat=np.full(len(ue),1.);np.minimum.at(rat,inv,ln[inv]/big[fi])
        w=np.ones(len(ue))
        if p==0:w[(m[:,1]>1.6)]=1.5;w[(abs(m[:,0])>.44)&(m[:,1]<1.08)]=1.8;w[(m[:,1]>1.68)&(m[:,2]>.05)]=2.2
        sc=(err*w+.02*ln)*rat**2*(cn==2)*(ln>mine);o=np.argsort(-sc);used=np.zeros(len(F),bool);pick=[]
        lim=min(max(60,len(F)//25),(target-len(F))//2+1);byE=np.argsort(inv,kind='stable');st=np.searchsorted(inv[byE],np.arange(len(ue)+1))
        for e in o[:len(o)//3]:
            hs=byE[st[e]:st[e+1]];f=fi[hs]
            if sc[e]<=0 or used[f].any():continue
            used[f]=True;pick.append((e,hs))
            if len(pick)>=lim:break
        if not pick:break
        nv=[];NF=[];NU=[]
        F=F.copy();U=U.copy()
        for e,hs in pick:
            v=len(P)+len(nv);nv.append(q[e] if err[e]>0 else m[e])
            for h in hs:
                f,c=fi[h],co[h];i,j,k_=c,(c+1)%3,(c+2)%3;um=(U[f,i]+U[f,j])/2
                NF.append((v,F[f,j],F[f,k_]));NU.append((um,U[f,j].copy(),U[f,k_].copy()));F[f,j]=v;U[f,j]=um
        P=np.concatenate([P,nv]);F=np.concatenate([F,NF]);U=np.concatenate([U,NU])
        F,U=flip(P,F,U)
    _,e2=proj(P[F].mean(1),fn2(P,F));print(p,'end',len(F),'mean error mm',e2.mean()*1000,'95%',np.percentile(e2,95)*1000,time.time()-t0);return P,F,U
def fn2(P,F):
    n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-20)
def flip(P,F,U):
    """Turns the shared edge of two triangles when that removes a thin triangle and the surface is flat there."""
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);n=len(F);key=np.sort(E,1);o=np.lexsort((key[:,1],key[:,0]));k=key[o];s=np.nonzero((k[1:]==k[:-1]).all(1))[0];h1,h2=o[s],o[s+1];f,g=h1%n,h2%n;c,d=h1//n,h2//n
    a,b=F[f,c],F[f,(c+1)%3];x,y=F[f,(c+2)%3],F[g,(d+2)%3];Ua,Ub,Ux=U[f,c],U[f,(c+1)%3],U[f,(c+2)%3];Uy=U[g,(d+2)%3];same=(np.abs(U[g,(d+1)%3]-Ua).max(1)<1e-7)&(np.abs(U[g,d]-Ub).max(1)<1e-7)&(F[g,d]==b)
    ang=lambda o_,p_,q_:np.arccos(np.clip(((P[p_]-P[o_])*(P[q_]-P[o_])).sum(1)/(np.linalg.norm(P[p_]-P[o_],axis=1)*np.linalg.norm(P[q_]-P[o_],axis=1)+1e-20),-1,1))
    N=fn2(P,F);flat=(N[f]*N[g]).sum(1)>.985;bad=ang(x,a,b)+ang(y,a,b)>np.pi+.15
    cr=lambda p,q,r:(q[:,0]-p[:,0])*(r[:,1]-p[:,1])-(q[:,1]-p[:,1])*(r[:,0]-p[:,0]);sg=np.sign(cr(Ua,Ub,Ux));uvok=(cr(Ua,Uy,Ux)*sg>1e-10)&(cr(Uy,Ub,Ux)*sg>1e-10)
    n1=np.cross(P[y]-P[a],P[x]-P[a]);n2=np.cross(P[b]-P[y],P[x]-P[y]);ok3=((n1*N[f]).sum(1)>.9*np.linalg.norm(n1,axis=1))&((n2*N[f]).sum(1)>.9*np.linalg.norm(n2,axis=1))
    have=set(map(tuple,key.tolist()));used=np.zeros(n,bool)
    for i in np.nonzero(same&flat&bad&uvok&ok3)[0]:
        if used[f[i]] or used[g[i]] or (min(x[i],y[i]),max(x[i],y[i])) in have:continue
        used[f[i]]=used[g[i]]=True;have.add((min(x[i],y[i]),max(x[i],y[i])));F[f[i]]=(a[i],y[i],x[i]);U[f[i]]=(Ua[i],Uy[i],Ux[i]);F[g[i]]=(y[i],b[i],x[i]);U[g[i]]=(Uy[i],Ub[i],Ux[i])
    return F,U
R=[dens(0,24200,.012,.006),dens(1,3100,.004,.0025),dens(2,1250,.003,.002),dens(3,1400,.0012,.002)]
off=0;PP=[];VV=[];UU=[];pt=[]
for i,(P,F,U) in enumerate(R):PP.append(P);VV.append(F+off);UU.append(U);pt.append(np.full(len(F),i));off+=len(P)
z={k:L[k] for k in L.files if k not in('P','V','uv','part')};print('other keys',{k:v.shape for k,v in z.items()})
np.savez_compressed('lowuv.npz',P=np.concatenate(PP),V=np.concatenate(VV),uv=np.concatenate(UU).astype(np.float32),part=np.concatenate(pt))
