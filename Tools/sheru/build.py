import sys;sys.path.insert(0,'/tmp/w')
from rend import *
import acc
from acc import *
from scipy.spatial import cKDTree
import bmesh,pickle
B,F,t=surf();seg=np.load('/tmp/w/seg.npz');s0=np.load('/tmp/w/seg0.npz')['lab']
cen=np.array([-.006,.036])
# ---------- high accessories
g=glasses(True);gh=(g[0],orient(g[0],g[1]),g[2]);c=chain_hi(t);PEN=acc.PEN;w,info=watch(B)
np.savez('/tmp/w/acc_hi.npz',gP=gh[0],gF=gh[1],gR=gh[2],cP=c[0],cF=c[1],cR=c[2],wP=w[0],wF=w[1],wR=w[2])
reset()
def decim(P,F,n):
    o=mesh(P,F,'d');bpy.context.view_layer.objects.active=o;m=o.modifiers.new('d','DECIMATE');m.ratio=n/len(o.data.polygons);m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
    P=np.array([v.co for v in o.data.vertices]);F=np.array([p.vertices[:] for p in o.data.polygons]);bpy.data.objects.remove(o);return P,F
# ---------- low accessories
gl=glasses();G=(gl[0],orient(gl[0],gl[1]),gl[2])
C,T,O,Bn,k,sc=c[3];r=np.linalg.norm(c[0][~PEN][:,None]-C[None,::1],axis=2).min(1);
dq=c[0][~PEN];jn=np.linalg.norm(dq[:,None]-C[None],axis=2).argmin(1);eo=np.percentile(abs(((dq-C[jn])*O[jn]).sum(1)),96);eb=np.percentile(abs(((dq-C[jn])*Bn[jn]).sum(1)),96);print('chain half sizes',eo,eb)
n=len(C);p=np.arange(n)/n;front=np.r_[np.arange(0,16),np.arange(n-15,n)];ids=np.unique(np.r_[front[::1],np.arange(16,n-15,4)]);ids=ids[np.argsort(ids)]
tP,tF=tube(C[ids],eo*.97,eb*.97,6,up=Bn[ids],closed=True)
kf=PEN[c[1]].all(1);pf=c[1][kf];u=np.unique(pf);re=np.zeros(len(c[0]),int);re[u]=np.arange(len(u));pP,pF=decim(c[0][u],re[pf],380)
m=M();m.add(tP,np.array(tF),GOLD);m.add(pP,pF,GOLD);CH=m.out();CH=(CH[0],np.r_[orient(tP,np.array(tF)),CH[1][len(tF):]],CH[2])
# watch case is everything before the generated links
ncase=int(np.nonzero(np.diff(w[1].max(1))>0)[0][-1]) if False else None
cs=w[1][:,0]<(len(w[0])-22*3*98);cf=w[1][cs];wP,wF=decim(w[0][:cf.max()+1],cf,330);bP,bF=band_lo(info,18)
m=M();m.add(wP,wF,GOLD);m.add(bP,bF,GOLD);WA=m.out()
L=np.load('/tmp/w/low_a.npz');lo=(L['P'],L['F'])
# ---------- body islands
P,Fb=lo;cc=P[Fb].mean(1);fn=np.cross(P[Fb[:,1]]-P[Fb[:,0]],P[Fb[:,2]]-P[Fb[:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
smp=np.concatenate([cc]+[(P[Fb[:,i]]*.6+cc*.4) for i in range(3)]);_,j=cKDTree(B).query(smp,k=5);q=s0[j].reshape(4,len(Fb),5).transpose(1,0,2).reshape(len(Fb),-1);lab=np.stack([(q==v).sum(1) for v in range(16)],1).argmax(1)
from collections import defaultdict
ed=defaultdict(list)
for i,f in enumerate(Fb):
    for a,b in ((0,1),(1,2),(2,0)):ed[tuple(sorted((f[a],f[b])))].append(i)
adj=[[] for _ in Fb]
for e,v in ed.items():
    if len(v)==2:adj[v[0]].append(v[1]);adj[v[1]].append(v[0])
def smooth(l,it=6):
    l=l.copy()
    for _ in range(it):
        for i in range(len(l)):
            v=[l[k] for k in adj[i]]
            if v:
                b=max(set(v),key=v.count)
                if v.count(b)>=2:l[i]=b
    return l
def comps(l):
    seen=-np.ones(len(l),int);n=0
    for i in range(len(l)):
        if seen[i]<0:
            st=[i];seen[i]=n
            while st:
                a=st.pop()
                for k in adj[a]:
                    if seen[k]<0 and l[k]==l[i]:seen[k]=n;st.append(k)
            n+=1
    return seen,n
lab=smooth(lab)
# averaged normals so front/back borders run clean
an=fn.copy()
for _ in range(6):an=np.array([an[i]+sum(an[k] for k in adj[i]) for i in range(len(an))]);an/=np.linalg.norm(an,axis=1,keepdims=True)+1e-12
a0,A,ff,uu=wrist(B);x=cc[:,0]-.012;isl=np.zeros(len(Fb),int)
for i in range(len(Fb)):
    l=lab[i];sd=x[i]>0;fr=an[i,2]>0
    if l==1:isl[i]=10+(0 if an[i,2]>-.15 and cc[i,2]>-.03 else 1)
    elif l==2:isl[i]=20+(0 if abs(x[i])<.3 else 1+sd)
    elif l==3:isl[i]=30
    elif l==4:
        if abs(x[i])>.235+max(0,1.5-cc[i,1])*.12-.01 or (abs(x[i])>.215 and cc[i,1]<1.5 and abs(an[i,0])>9):isl[i]=40+2*sd+fr
        else:isl[i]=44+(2 if an[i,2]<-.1 else sd)
    elif l==9:isl[i]=50+2*sd+fr
    elif l==10:isl[i]=60+2*sd+(an[i,1]<-.6)
    elif l==11:isl[i]=70+2*sd+((an[i]*(ff*np.array([1 if sd else -1,1,1]))).sum()>0)
isl=smooth(isl,8)
# merge tiny pieces into the neighbour they touch most
for _ in range(6):
    cp,n=comps(isl);sz=np.bincount(cp);ch=False
    for k in np.nonzero(sz<45)[0]:
        f=np.nonzero(cp==k)[0];v=[isl[q] for i in f for q in adj[i] if cp[q]!=k]
        if v:isl[f]=max(set(v),key=v.count);ch=True
    if not ch:break
cp,n=comps(isl);print('body islands',n,sorted(np.bincount(cp).tolist()))
print({'body':len(Fb),'glasses':len(G[1]),'chain':len(CH[1]),'watch':len(WA[1])})
pickle.dump(dict(body=(P,Fb,cp,lab,isl),glasses=G,chain=CH,watch=WA),open('/tmp/w/low.pkl','wb'))
