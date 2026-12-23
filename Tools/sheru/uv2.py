import sys;sys.path.insert(0,'/tmp/w')
from rend import *
import pickle,bmesh
from collections import defaultdict
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components as cc
D=pickle.load(open('/tmp/w/low.pkl','rb'));reset();Pb,Fb,cp,lab,isl=[np.array(x) for x in D['body']]
rep={c:int(isl[cp==c][0]) for c in np.unique(cp)};r=np.array([rep[c] for c in cp])
# one piece for each sleeve and each leg: keep only the inside seam
MERGE={41:40,43:42,51:50,53:52};nr=np.array([MERGE.get(k,k) for k in r])
ed=defaultdict(list)
for i,f in enumerate(Fb):
    for a,b in((0,1),(1,2),(2,0)):ed[tuple(sorted((int(f[a]),int(f[b]))))].append(i)
seam=set()
for e,v in ed.items():
    if len(v)!=2 or nr[v[0]]!=nr[v[1]]:seam.add(e)
for a,b in MERGE.items():
    es=[e for e,v in ed.items() if len(v)==2 and {r[v[0]],r[v[1]]}=={a,b}];ids=sorted({x for e in es for x in e});ix={v:i for i,v in enumerate(ids)}
    n,l=cc(coo_matrix((np.ones(len(es)),([ix[e[0]] for e in es],[ix[e[1]] for e in es])),shape=(len(ids),)*2));path=[[e for e in es if l[ix[e[0]]]==k] for k in range(n)]
    # the inside line is nearer to the middle of the body
    ax=[np.mean([abs(Pb[list(e)].mean(0)[0]-.012)-(.75*(1.6-Pb[list(e)].mean(0)[1]) if a<50 else .12*(1-Pb[list(e)].mean(0)[1])) for e in q]) for q in path]
    print(a,b,'lines',[(len(q),round(x,3),Pb[[i for e in q for i in e]][:,1].min().round(2),Pb[[i for e in q for i in e]][:,1].max().round(2)) for q,x in zip(path,ax)])
    big=[i for i in range(n) if len(path[i])>4];k=min(big,key=lambda i:ax[i]);seam|=set(path[k])
Ps,Fs,UV,part,IS=[Pb],[Fb],[],[np.zeros(len(Fb),int)],[nr];off=len(Pb)
def act(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def getuv(o):
    u=np.empty(len(o.data.loops)*2,np.float32);o.data.uv_layers[0].data.foreach_get('uv',u);return u.reshape(-1,3,2).astype(float)
def unwrap(P,F,seams,it=80):
    o=mesh(P,F,'t');assert len(o.data.polygons)==len(F);o.data.uv_layers.new(name='UVMap')
    for e in o.data.edges:e.use_seam=tuple(sorted(e.vertices)) in seams
    act(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',iterations=it,fill_holes=True,margin=.001);bpy.ops.object.mode_set(mode='OBJECT')
    u=getuv(o);bpy.data.objects.remove(o);return u
def areas(P,F,u):
    a=u[:,1]-u[:,0];b=u[:,2]-u[:,0];return (a[:,0]*b[:,1]-a[:,1]*b[:,0])/2,np.linalg.norm(np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]),axis=1)/2
def fit(P,F,u,ids,strip=()):
    """metres in, metres out: true scale, and the top of the model points up"""
    for q in np.unique(ids):
        k=ids==q;a2,a3=areas(P,F[k],u[k]);s=np.sqrt(a3.sum()/abs(a2).sum());w=u[k]*s
        if a2.sum()<0:w[...,0]*=-1
        X=P[F[k]].reshape(-1,3);U=w.reshape(-1,2);c=np.linalg.lstsq(np.c_[U,np.ones(len(U))],X[:,1],rcond=None)[0][:2]
        if q in(61,63):c=np.linalg.lstsq(np.c_[U,np.ones(len(U))],X[:,2],rcond=None)[0][:2]   # soles: toes up
        t=np.arctan2(c[0],c[1]);R=np.array([[np.cos(t),-np.sin(t)],[np.sin(t),np.cos(t)]]);u[k]=w@R.T
    return u
UV.append(fit(Pb,Fb,unwrap(Pb,Fb,seam),nr))
def tubeuv(P,F,sides,n,closed,ref):
    """straight strip, seam on the side nearest ref"""
    X=P.reshape(n,sides,3);C=X.mean(1);d=np.linalg.norm(X-ref(C)[:,None],axis=2).mean(0);s0=int(d.argmin())
    st=0
    if closed:st=int(np.argmin(C[:,2])) if n>30 else int(np.argmax(abs(C[:,0]-.009)))
    L=np.linalg.norm(np.diff(np.r_[C,C[:1]],axis=0),axis=1);L=np.roll(L,-st);L=np.r_[0,np.cumsum(L)]
    w=np.linalg.norm(np.roll(X,-1,1)-X,axis=2).mean(0);w=np.roll(w,-s0);W=np.r_[0,np.cumsum(w)]
    u=np.zeros((len(F),3,2));nb=2*sides*(n if closed else n-1)
    for q,f in enumerate(F[:nb]):
        i=(f//sides-st)%n if closed else f//sides;s=(f%sides-s0)%sides
        if i.max()-i.min()>1:i=np.where(i==0,n,i)
        if s.max()-s.min()>1:s=np.where(s==0,sides,s)
        u[q]=np.c_[L[i],W[s]]
    for e in (0,1):     # end caps hang on the first side of the strip
        g=F[nb+e*(sides-2):nb+(e+1)*(sides-2)]
        if closed or not len(g):continue
        row=X[0 if e==0 else -1];a,b=s0,(s0+1)%sides;t=row[b]-row[a];ln=np.linalg.norm(t);t/=ln;nn=np.cross(*(row[b]-row[a],row[(s0+2)%sides]-row[a]));o=np.cross(nn/np.linalg.norm(nn),t);k=w[0]/ln
        q=np.c_[abs((row-row[a])@o)*k,(row-row[a])@t*k]
        if e==0:q[:,0]*=-1
        else:q[:,0]+=L[n-1]
        u[nb+e*(sides-2):nb+(e+1)*(sides-2)]=q[g%sides]
    a2,_=areas(P,F,u)
    if a2.sum()<0:u[...,1]*=-1;a2=-a2
    assert (a2>-1e-12).all(),(sides,n,(a2<0).sum(),len(F));return u
nid=100
def push(P,F,u,ids,p):
    global off,nid
    Ps.append(P);Fs.append(F+off);UV.append(u);part.append(np.full(len(F),p));k=np.unique(ids,return_inverse=True)[1];IS.append(k+nid);nid+=k.max()+1;off+=len(P)
def pieces(P,F):
    e=F[:,[0,1,1,2]].reshape(-1,2);_,l=cc(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(P),)*2));return l
def cut(P,F,k):
    q=np.unique(F[k]);re=np.full(len(P),-1);re[q]=np.arange(len(q));return P[q],re[F[k]]
neck=lambda C:np.c_[np.full(len(C),.012),C[:,1],np.zeros(len(C))]
# chain: one strip, medallion front and back
P,F=[np.array(x) for x in D['chain'][:2]];nt=504
push(*(q:=cut(P,F,np.arange(len(F))<nt)),tubeuv(*q,6,42,True,neck),np.zeros(nt,int),1)
p,f=cut(P,F,np.arange(len(F))>=nt);N=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]);A=np.linalg.norm(N,axis=1);al=np.radians(27);fw=np.array([0,np.sin(al),np.cos(al)]);side=(N@fw/A>-.25).astype(int)
E=defaultdict(list)
for i,t in enumerate(f):
    for a,b in((0,1),(1,2),(2,0)):E[tuple(sorted((int(t[a]),int(t[b]))))].append(i)
def charts(s):
    e=[v for v in E.values() if len(v)==2 and s[v[0]]==s[v[1]]];return cc(coo_matrix((np.ones(len(e)),([v[0] for v in e],[v[1] for v in e])),shape=(len(f),)*2))[1]
for _ in range(200):
    c=charts(side);n=np.bincount(c)
    if len(n)<=2:break
    side[c==n.argmin()]^=1
print('medallion',np.bincount(charts(side)));sm={e for e,v in E.items() if len(v)!=2 or side[v[0]]!=side[v[1]]}
push(p,f,fit(p,f,unwrap(p,f,sm),side),side,1)
# watch
P,F=[np.array(x) for x in D['watch'][:2]];l=pieces(P,F)[F[:,0]];big=l==np.bincount(l).argmax()
p,f=cut(P,F,big);push(p,f,fit(p,f,unwrap(p,f,set(),200),np.zeros(len(f),int)),np.zeros(len(f),int),2)
p,f=cut(P,F,~big);X=p.reshape(4,18,3);L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(X,-1,1)-X,axis=2).mean(0))];W=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=2).mean(1))]
case=Ps[-1].mean(0);st=int(np.linalg.norm(X.mean(0)-case,axis=1).argmin());u=[]    # the join hides under the case
for t in f:
    i=(t%18-st)%18;i=np.where(i==0,18,i) if i.max()-i.min()>1 else i;u.append(np.c_[L[i],W[t//18]])
u=np.array(u);u[...,1]*=np.sign(areas(p,f,u)[0].sum());push(p,f,u,np.zeros(len(f),int),2)
# sunglasses: every wire is one straight strip
P,F=[np.array(x) for x in D['glasses'][:2]];l=pieces(P,F)[F[:,0]]
SH={160:(4,20,True),92:(6,8,False),20:(4,3,False),28:(4,4,False),14:(3,3,False),36:(4,5,False),44:(4,6,False)}
for q in dict.fromkeys(l):
    p,f=cut(P,F,l==q);o=np.zeros(len(f),int)
    if len(f)==60:u=fit(p,f,np.stack([p[f][...,0],p[f][...,1]],-1),o)
    else:u=tubeuv(p,f,*SH[len(f)],neck)
    push(p,f,u,o,3)
P=np.concatenate(Ps);F=np.concatenate(Fs);u=np.concatenate(UV);part=np.concatenate(part);ids=np.concatenate(IS)
ref=np.load('/tmp/w/lowuv.npz');print('same order as before',np.abs(P[F]-ref['P'][ref['V']]).max(),(part==ref['part']).all(),'pieces',len(np.unique(ids)))
SC={10:1.75,11:.95,20:1.3,30:1.2,44:1.15,45:1.15,46:1.15,40:1.05,42:1.05,50:.78,52:.78,60:1.1,62:1.1,61:.5,63:.5,70:1.15,71:1.1,72:1.15,73:1.1}
for q in np.unique(ids):u[ids==q]*=SC.get(int(q),{1:1.35,2:1.9,3:1.4}.get(int(part[ids==q][0]),1))
np.savez('/tmp/w/uv2/pre.npz',P=P,V=F,uv=u,part=part,isl=ids)
for q in np.unique(ids):
    k=ids==q;a2,a3=areas(P,F[k],u[k]);s=u[k].reshape(-1,2);e=s.max(0)-s.min(0);print(q,part[k][0],k.sum(),'size',e.round(2),'box fill %.2f'%(a2.sum()/e.prod()),'flipped',(a2<0).sum(),end=' ; ')
