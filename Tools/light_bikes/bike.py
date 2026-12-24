"""bike.py NAME : light meshes for each part -> cache/NAME_low.npz"""
import sys,time;sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)));from simp import *
name=sys.argv[1];lod=int(sys.argv[2]) if len(sys.argv)>2 else 0;sfx=["","1","2"][lod];T0=time.time()
d=np.load(f"cache/{name}_raw.npz");s=np.load(f"cache/{name}_seg.npz");p=s['p'];mt=d['mats'][d['mat']];uv=d['uv']
look=dict(zip(s['groups_comp'],range(len(s['cnt']))));gi=np.array([look[c] for c in d['comp']]);part=s['part0'][gi].copy()
lo,hi,ce,cnt=s['lo'],s['hi'],s['ce'],s['cnt'];sz=hi-lo;A,R=s['A'],s['rad']
drop=np.zeros(len(p),bool)
if name=="cbr": drop|=np.isin(mt,["1honda","hondalogo1","redhonda1","abslogo","vehicle_licenseplate","Material.001"])
if name=="cbr":  # flat decals: the bike's name on the sides, stickers
    dec=np.array([(cnt[i]<60 and sz[i].min()<.012 and .008<sz[i,1]<.12 and ((ce[i,1]<-.35 and .62<ce[i,2]<.78 and abs(ce[i,0])>.12))) for i in range(len(cnt))]);drop|=dec[gi]
if name=="h2":
    drop|=gi==590
    u=uv.reshape(-1,2);U=uv.copy();U=np.stack([U[...,0]%1,U[...,1]%1],-1);x,y=U[...,0],1-U[...,1]
    m=(mt=="mat_livery_0_305_001_COLOR_0")&((x>.0)&(x<.232)&(y>.632)&(y<.81)).all(1);drop|=m
    print("letters",m.sum())
if name=="cbr": drop|=np.char.startswith(d["objs"][d["ob"]].astype(str),"Object_172")
glassm=dict(zx10r=["glass"],h2=[m for m in d['mats'] if "glass" in m],cbr=["windows1","cb650fait2.001"])[name]
glass=np.isin(mt,glassm)
if name=="zx10r":  # mirrors and tail lamps stay solid
    mirror=np.array([abs(ce[i,0])>.25 for i in range(len(cnt))])[gi];lens=np.array([(ce[i,1]>-.42) or cnt[i]<100 for i in range(len(cnt))])[gi]
    drop|=glass&lens&~mirror;glass&=~(lens|mirror)
if name=="cbr":  glass&=~(ce[gi][:,2]<.55)
# front and back faces seen from outside
alpha=np.isin(mt,glassm)
keep=~drop;occ=Rays(p[keep&~glass]);dirs=sphere(160);dirs=dirs[dirs[:,2]>-.75]
import os
if lod==0:
    fr,bk=visible(p,dirs,2e-4,occ);np.savez(f"cache/{name}_vis.npz",fr=fr,bk=bk)
else: V_=np.load(f"cache/{name}_vis.npz");fr,bk=V_["fr"],V_["bk"]
use=keep&((fr>.004)|(bk>.004))
# close holes made by missed rays: neighbours of kept faces stay
v,t,ok=weld(p);tch=np.zeros(len(v),bool);tch[t[use]]=True;use|=keep&tch[t].any(1)
turn=use&(fr<.004)&(bk>.02);q=p.copy();q[turn]=q[turn][:,::-1]
area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
vis=np.maximum(fr,bk);cv=np.bincount(gi,vis*area,len(cnt))/np.maximum(np.bincount(gi,area,len(cnt)),1e-12)
tiny_=(sz.max(1)<(0,.05,.15)[lod]);use&=~(tiny_[gi]&(part<2));W=np.clip((cv/.35),.12,1.15)*(np.clip(sz.max(1)/.4,.3,1.4) if lod==2 else 1)
W*=np.where((sz.max(1)<.035),.4,1)
W*=np.clip(sz.max(1)/.25,.45,1.5)       # panels first, small machinery last
logo=drop.copy();tiny=(sz.max(1)<.021);drop|=tiny[gi]&~np.isin(part,[2,3]);use&=~drop
print("used",use.sum(),"of",len(p),round(time.time()-T0,1),"s")
out={};B=dict(zx10r=(10300,2900,1500,1500),h2=(10400,2900,1500,1500),cbr=(10300,2900,1500,1500))[name]
special=np.zeros(len(p),bool);extra={0:[],1:[],2:[],3:[]}
# tyres: rebuilt as clean rings
for w in(2,3):
    ax=A[w-2]
    round_=[i for i in range(len(cnt)) if s['part0'][i]==w and np.hypot(ce[i,1]-ax[0],ce[i,2]-ax[1])<.012 and sz[i,2]>R[w-2]*1.9]
    if name=="h2": sel=(part==w)&(np.char.find(mt.astype(str),"tyre")>=0)
    elif name=="cbr": sel=(part==w)&np.isin(mt,["tire11","sidewall1"])
    else: sel=np.isin(gi,round_)
    pts=p[sel].reshape(-1,3);r=np.hypot(pts[:,1]-ax[0],pts[:,2]-ax[1]);x=pts[:,0];xc=(x.min()+x.max())/2;hw=(x.max()-x.min())/2;rm=r.max();rn=np.percentile(r,2)
    # outer outline of the section
    an=np.linspace(-1.,1.,9);prof=[]
    inner=r.min();prof.append(None)
    zs=np.linspace(inner,rm,60);
    # widest x at each radius
    def half(rr):
        k=np.abs(r-rr)<(rm-inner)*.09;return np.abs(x[k]-xc).max() if k.any() else 0
    H=ConvexHullPts=None
    from scipy.spatial import ConvexHull
    pp=np.c_[np.abs(x-xc),r];pp=np.r_[pp,[[0,rm],[0,inner]]];h=pp[ConvexHull(pp).vertices]
    h=h[(h[:,0]>1e-4)|(h[:,1]>rm-1e-3)];a=np.arctan2(h[:,1]-(inner+rm)/2,h[:,0]/hw*(rm-inner)/2);h=h[np.argsort(-a)]
    h=h[h[:,0]>1e-4] if len(h)>3 else h
    h=np.r_[[[0,rm]],h];dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))];ss=np.linspace(0,dd[-1],(5,4,3)[lod])
    half_=np.c_[np.interp(ss,dd,h[:,0]),np.interp(ss,dd,h[:,1])]
    prof=np.r_[half_[::-1]*[1,1],half_[1:]*[-1,1]];prof[:,0]+=xc
    prof[0,1]-=.012;prof[-1,1]-=.012;m=ringmesh(prof,(40,24,14)[lod],ax);f=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]);rad=m.mean(1)-[xc,*ax];
    if (f*rad).sum()<0:m=m[:,::-1]
    extra[w].append(m);special|=sel;print("tyre",w,"tris",len(m),"r",inner.round(3),rm.round(3),"hw",hw.round(3),"src",sel.sum())
# chains
ch=None
if name=="zx10r": ch=np.isin(cnt,[320,132,144])&(ce[:,0]>.09)&(ce[:,0]<.111)&(sz[:,1]<.045)
if name=="cbr": ch=np.array([False]*len(cnt));ch[np.unique(gi[mt=="Material.009"])]=True
if ch is not None:
    k=ch[gi];part[k]=0;pts=p[k].reshape(-1,3);b=chain_belt(segs=(44,20,10)[lod],pts=pts[:,1:],thick=np.median(np.minimum(sz[ch&(sz[:,1]>.03)][:,1],sz[ch&(sz[:,1]>.03)][:,2]))*.62,x0=pts[:,0].min(),x1=pts[:,0].max())
    extra[0].append(b);special|=k;print("chain",len(b),"src",k.sum())
# thick discs with holes: flat rings
if name=="zx10r":
    for i in range(len(cnt)):
        w=s['part0'][i]
        if w in(2,3) and cnt[i]>2500 and sz[i,0]<.012 and sz[i,2]<.4:
            pts=p[gi==i].reshape(-1,3);r=np.hypot(pts[:,1]-A[w-2][0],pts[:,2]-A[w-2][1]);x0,x1=pts[:,0].min(),pts[:,0].max();ri=.034 if cnt[i]==5656 else r.min()
            star=r.min()<.09*.6
            if cnt[i]==4952:special|=gi==i;continue
            m=ringmesh([(x1,ri),(x1,np.percentile(r,97)),(x0,np.percentile(r,97)),(x0,ri)],(28,16,8)[lod],A[w-2],closed=True)
            f=np.cross(m[:,1]-m[:,0],m[:,2]-m[:,0]);k2=np.abs(f[:,0])>1e-12
            if (f[k2][:,0]*(m[k2].mean(1)[:,0]-(x0+x1)/2)).sum()<0:m=m[:,::-1]
            extra[w].append(m);special|=gi==i;print("disc",i,cnt[i],w,r.min().round(3),r.max().round(3),len(m))
low={}
fd=sphere(160);RK=Rays(p[keep]);ga=visible(p,fd[fd[:,1]<-.2],2e-4,RK);gb=visible(p,fd[fd[:,1]>-.1],2e-4,RK);fo=ce[gi][:,1]<0;g1=np.where(fo,ga[0],gb[0]);_g=np.where(fo,ga[1],gb[1]);gs=glass&keep&(np.maximum(g1,_g)>.01)
v,t,ok=weld(p);tch=np.zeros(len(v),bool);tch[t[gs]]=True;gs|=glass&keep&tch[t].all(1)&(np.maximum(g1,_g)>.003)
flip=gs&(_g>g1);q[gs]=p[gs];q[flip]=p[flip][:,::-1]
if name=="zx10r":   # the screen is a thick sheet: only its outer skin
    ip=gi==95;h0=np.array([0,hi[95][1]+.1,lo[95][2]-.05]);inn=((q-h0[None,None]).mean(1)*np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])).sum(1)<=0;q[ip]=p[ip];inn=((p.mean(1)-h0)*np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])).sum(1)<=0
    gs=(gs&~ip)|(ip&~inn)
low[4],c=simplify(q[gs],(560,200,60)[lod],gi[gs],prune=lod>0);print("glass",gs.sum(),"->",len(low[4]))
rim=dict(zx10r=850,h2=1150,cbr=1250)[name]//(1,3,9)[lod];left=(17850,7050,3200)[lod]-len(low[4])
for w in(2,3,1,0):
    sel=use&(part==w)&~special&~glass;ex=extra[w];ne=sum(map(len,ex))
    tgt=rim if w>1 else (2700,1050,280)[lod] if w==1 else left-ne
    m,c=simplify(q[sel],tgt,gi[sel],W*(1.6 if w>1 else 1))
    if w==0 and len(m)>tgt:raise SystemExit("too many")
    low[w]=np.concatenate([m]+ex);left-=len(low[w]);print("part",w,sel.sum(),"->",len(m),"+",ne)
print("TOTAL",sum(map(len,low.values())),round(time.time()-T0,1),"s")
np.savez(f"cache/{name}_low{sfx}.npz",special=special,part=part,use=use,turn=turn,drop=drop,glass=glass,logo=logo,nex=np.array([sum(map(len,extra[w]))-(len(extra[w][0]) if w in(2,3) else 0) for w in range(4)]),**{f"p{k}":v for k,v in low.items()})
C=np.array([[.75,.75,.75],[1,.7,.3],[.3,.8,.35],[.35,.5,1],[.5,.9,.95]])
a=np.concatenate([low[k] for k in range(5)]);col=np.concatenate([np.tile(C[k],(len(low[k]),1)) for k in range(5)])
b=p[keep];cb=np.tile([.75,.75,.75],(len(b),1))
sheet([ortho(b,cb,"f34",1000),ortho(a,col,"f34",1000,cull=True),ortho(b,cb,"right",1000),ortho(a,col,"right",1000,cull=True)]).save(f"out/low_{name}{sfx}.jpg")
