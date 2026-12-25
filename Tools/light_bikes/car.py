"""car.py p1 LOD : parts of the McLaren -> cache/p1_seg.npz, cache/p1_low?.npz"""
import sys,time,os;sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)));from simp import *
name="p1";lod=int(sys.argv[1]) if len(sys.argv)>1 else 0;sfx=["","1","2"][lod];T0=time.time()
d=np.load(f"cache/{name}_raw.npz");p=d['p'].copy();ob=d['ob'];mt=d['mats'][d['mat']].astype(str);comp=d['comp']
tyre={238:0,239:1};q=p[np.isin(ob,[238])].reshape(-1,3);yf=(q[:,1].min()+q[:,1].max())/2;q=p[ob==239].reshape(-1,3);yr=(q[:,1].min()+q[:,1].max())/2
S=2.67/(yr-yf);g0=min(p[ob==238][...,2].min(),p[ob==239][...,2].min());p=(p-[0,(yf+yr)/2,g0])*S
p=p[:,::-1]*[-1,1,1]                       # steering wheel to the right side, as in India
A=[]
for o in(238,239,240,241):q=p[ob==o].reshape(-1,3);A.append((q.min(0)+q.max(0))/2);R_=(q[:,2].max()-q[:,2].min())/2;A[-1]=np.r_[A[-1],R_]
A=np.array(A);print("scale",S,"wheels",A.round(3).tolist(),"size",(p.reshape(-1,3).max(0)-p.reshape(-1,3).min(0)).round(2))
ids=lambda l:np.isin(ob,l)
drop=ids([o for o in range(99,175) if o not in(110,118,140)]+[3,139,245,230,231,232,233,234,235,236,265,266,267,257,264,246,2,248,204,205,197,201,202,226,227,228,229])
part=np.zeros(len(p),int);D0=[62,65,66,67,68,69,70,72,73,74,75,94];cx=p.mean(1)[:,0]
D1=[78,79,81,83,84,86,88,89,90,91,92,99]
part[ids(D0)]=1;part[ids(D1)]=2;part[ids([71,77])]=1;part[ids([87,85])]=2;part[ids([94,99,72,89])&(p[...,1].min(1)>.34)]=0             # x>0 in the source is now x<0: his right (driver's) side
side0=np.sign(cx[ids([69])].mean());print("door 0 side",side0)
IN=[196,198,199,200,203,206,207,208,209,210,211,212,213,214,215,216,217,218,219,220,244,247,249,258,259,260,261,262,263]
part[ids(IN)]=3;part[ids([250,251,252,253,254,255,256])]=4
wp=ids([34,221,238,224]);allw=ids([34,55,76,97,238,239,240,241,221,222,223,225,161,182,203,224]);part[wp]=5;drop|=allw&~wp;part[ids([50])]=6;part[ids([51])]=7
print("wheel parts",[(o,p[ob==o].reshape(-1,3).min(0).round(2).tolist()) for o in(34,221,238,224,50,51)])
glass=ids([243,62,78,177,210]);drop|=ids([187,210])&False
_,gi=np.unique(comp*1000+ob,return_inverse=True);n=gi.max()+1;cnt=np.bincount(gi)
lo=np.full((n,3),1e9);hi=-lo;np.minimum.at(lo,np.repeat(gi,3),p.reshape(-1,3));np.maximum.at(hi,np.repeat(gi,3),p.reshape(-1,3));sz=hi-lo;ce=(lo+hi)/2
part[(part==5)&False]=5
keep=~drop
f=f"cache/{name}_vis.npz"
if lod==0 or not os.path.exists(f):
    fr=np.zeros(len(p));bk=np.zeros(len(p));dirs=sphere(150);dirs=dirs[dirs[:,2]>-.22]
    solid=keep&~glass;noD=solid&~np.isin(part,[1,2]);R0=Rays(p[noD])
    for grp,occ,ds in(((0,3,4,6,7),R0,dirs),((1,),Rays(p[solid&(part==1)]),dirs),((2,),Rays(p[solid&(part==2)]),dirs),((5,),Rays(p[solid&(part==5)]),sphere(110))):
        k=np.flatnonzero(keep&np.isin(part,grp));a,b=visible(p[k],ds,3e-4,occ);fr[k],bk[k]=a,b
    np.savez(f,fr=fr,bk=bk)
else:V=np.load(f);fr,bk=V['fr'],V['bk']
v,t,ok=weld(p);use=keep&~glass&((fr>.006)|(bk>.006));tch=np.zeros(len(v),bool);tch[t[use]]=True;use|=keep&~glass&tch[t].any(1)
turn=use&(fr<.006)&(bk>.02);q=p.copy();q[turn]=q[turn][:,::-1]
area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;vis=np.maximum(fr,bk);cv=np.bincount(gi,vis*area,n)/np.maximum(np.bincount(gi,area,n),1e-12)
W=np.clip(cv/.4,.08,1.2)*np.clip(sz.max(1)/.35,.35,1.5)
if lod:          # farther versions: what is seen with the doors shut comes first
    f2=f"cache/{name}_vis2.npz"
    if not os.path.exists(f2):
        fo=np.zeros(len(p));k=np.flatnonzero(keep&~glass&np.isin(part,[0,1,2]));dirs=sphere(150);dirs=dirs[dirs[:,2]>-.1];al=np.concatenate([p[keep&~glass]]);a,b=visible(p[k],dirs,3e-4,Rays(al));fo[k]=np.maximum(a,b);np.savez(f2,fo=fo)
    fo=np.load(f2)['fo'];pn=np.isin(part,[0,1,2]);co_=np.bincount(gi,fo*area,n)/np.maximum(np.bincount(gi,area,n),1e-12)
    outer=(fo>.02);wv,wt_,_=weld(p);tc=np.zeros(len(wv),bool);tc[wt_[outer&pn]]=True;outer|=tc[wt_].sum(1)>1
    if lod==2:use&=~pn|outer
    else:use&=~pn|outer|np.isin(part,[1,2]);W=np.where(np.isin(np.arange(n),gi[pn]),np.clip(co_/.3,.06,1.2)*np.clip(sz.max(1)/.35,.35,1.5),W)
logo=drop.copy();tiny=(sz.max(1)<(.03,.06,.11)[lod]);use&=~(tiny[gi]&(part!=5))
low={};extra={k:[] for k in range(8)};sp=np.zeros(len(p),bool)
# tyre and disc as clean rings
a=A[0] if (p[ob==34][...,0].mean()<0)==(A[0][0]<0) else A[2];ax=a[1:3];pts=p[ob==238].reshape(-1,3);r=np.hypot(pts[:,1]-ax[0],pts[:,2]-ax[1]);xc=a[0]
from scipy.spatial import ConvexHull
def ringed(o,k,sides):
    pts=p[ob==o].reshape(-1,3);r=np.hypot(pts[:,1]-ax[0],pts[:,2]-ax[1]);xc=(pts[:,0].min()+pts[:,0].max())/2;hw=(pts[:,0].max()-pts[:,0].min())/2;rm,ri=r.max(),r.min()
    h=np.c_[np.abs(pts[:,0]-xc),r];h=np.r_[h,[[0,rm]]];h=h[ConvexHull(h).vertices];h=h[(h[:,0]>1e-3)&(h[:,1]>ri+1e-4)]
    an=np.arctan2((h[:,1]-(ri+rm)/2)/(rm-ri),h[:,0]/hw);h=h[np.argsort(-an)];h=np.r_[[[0,rm]],h,[[hw*.8,ri-.012]]];dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))];ss=np.linspace(0,dd[-1],k)
    e=np.c_[np.interp(ss,dd,h[:,0]),np.interp(ss,dd,h[:,1])];pr=np.r_[e[::-1],e[1:]*[-1,1]];pr[:,0]+=xc;m=ringmesh(pr,sides,ax);f=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0])
    if (f*(m.mean(1)-[xc,*ax])).sum()<0:m=m[:,::-1]
    return m
extra[5].append(ringed(238,(5,4,3)[lod],(40,24,14)[lod]));sp|=ob==238
pts=p[ob==221].reshape(-1,3);r=np.hypot(pts[:,1]-ax[0],pts[:,2]-ax[1]);sg=np.sign(xc);xo=np.abs(pts[:,0]).max()*sg;rr=np.percentile(r,98)
k_=(28,16,10)[lod];m=ringmesh([(xo,rr),(xo,.05)],k_,ax);f=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]);m=m[:,::-1] if f[:,0].sum()*sg<0 else m;extra[5].append(m);sp|=ob==221
nT=len(extra[5][0])
# glass
for j,(P_,tg) in enumerate(((0,(420,200,80)),(1,(110,50,16)),(2,(110,50,16)))):
    k=keep&glass&(part==P_)&~ids([210]);g=p[k].copy();c0=np.array([0,.3,.3]);f=np.cross(g[:,1]-g[:,0],g[:,2]-g[:,0]);inn=(f*(g.mean(1)-c0)).sum(1)<0
    # thick panes: keep one skin
    fr_=Rays(p[keep&glass&(part==P_)]);out_=(g.mean(1)-c0);out_/=np.linalg.norm(out_,axis=1,keepdims=True);cov=fr_.hit(g.mean(1)+out_*8e-4,out_);g[inn]=g[inn][:,::-1];low[8+j],_=simplify(g[~cov],tg[lod],gi[k][~cov],prune=lod>0)
    print("glass",j,k.sum(),(~cov).sum(),len(low[8+j]))
v_,t_,ok_=weld(low[8]);low[8]=low[8][ok_]-vnorm(v_,t_)[t_[ok_]]*.007     # behind the dark sun strip, not level with it
low[9]=(low[10]*[-1,1,1])[:,::-1]                                      # the sliding pane left a hole: use the other door's window
T=[(0,1650,1650,7000,560,960,90,90),(0,800,800,1900,110,330,30,30),(0,330,330,300,0,90,10,10)][lod]
left=(27850,10900,4950)[lod]-sum(map(len,low.values()))
for w in(5,1,2,6,7,4,3,0):
    s=use&(part==w)&~sp;tg=T[w] if w else left
    if tg<=0:low[w]=np.zeros((0,3,3));continue
    m,c=simplify(q[s],tg,gi[s],W);low[w]=np.concatenate([m]+extra[w]);left-=len(low[w])*(4 if w==5 else 1);print("part",w,s.sum(),"->",len(low[w]),round(time.time()-T0,1))
if lod==2:low[1]=(low[2]*[-1,1,1])[:,::-1]        # the far doors are twins
tot=sum(len(v)*(4 if k==5 else 1) for k,v in low.items());print("TOTAL",tot)
# steering wheel plane
sw=p[ids([253,252])].reshape(-1,3);c=sw.mean(0);u,s_,vt=np.linalg.svd((sw-c)[::7],full_matrices=False);print("steering centre",c.round(3),"axis",vt[2].round(3))
np.savez(f"cache/{name}_seg.npz",p=p,A=A,steer=np.r_[(sw.min(0)+sw.max(0))/2,vt[2]])
nex=np.zeros(8,int)
np.savez(f"cache/{name}_low{sfx}.npz",part=part,use=use,logo=logo,glass=glass&~ids([210]),nex=nex,**{f"p{k}":v for k,v in low.items()})
C=np.array([[.2,.75,.7],[1,.7,.3],[.9,.4,.8],[.8,.75,.6],[1,.3,.3],[.4,.5,1],[1,1,0],[1,1,0],[.6,.9,.95],[.6,.9,.95],[.6,.9,.95]])
def comb(ks):return np.concatenate([low[k] for k in ks]),np.concatenate([np.tile(C[k],(len(low[k]),1)) for k in ks])
a,ca=comb([0,1,2,3,4,5,6,7]);b,cb=comb([0,3,4,6,7]);e,ce_=comb([3,4]);f_,cf_=comb([1]);w_,cw_=comb([5])
sheet([ortho(a,ca,"f34",1000,cull=True),ortho(a,ca,"b34",1000,cull=True),ortho(b,cb,"left",1000,cull=True),ortho(e,ce_,((-.6,-.2,.5),(0,0,1)),1000,cull=True),ortho(f_,cf_,"left",800,cull=True),ortho(f_,cf_,"right",800,cull=True),ortho(w_,cw_,"left",700,cull=True),ortho(w_,cw_,"right",700,cull=True)]).save(f"out/low_p1{sfx}.jpg",quality=85)
