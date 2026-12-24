"""segment bikes into parts; writes cache/NAME_seg.npz (scaled into the game's place)"""
import sys,numpy as np;sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)));from lib import *
C=dict(
 zx10r=dict(front="metal",base=1.425),h2=dict(base=1.455),cbr=dict(base=1.45))
name=sys.argv[1];d=np.load(f"cache/{name}_raw.npz");p=d['p'].copy();comp=d['comp'];mat=d['mats'][d['mat']]
o=np.argsort(comp,kind='stable');st=np.flatnonzero(np.r_[1,np.diff(comp[o])]);groups=np.split(o,st[1:])
lo=np.array([p[g].reshape(-1,3).min(0) for g in groups]);hi=np.array([p[g].reshape(-1,3).max(0) for g in groups]);ce=(lo+hi)/2;sz=hi-lo;cnt=np.array([len(g) for g in groups])
if name=="h2":
    x=[(lo[i,0]+hi[i,0])/2 for i in range(len(groups)) if .55<sz[i,2]<.75 and .55<sz[i,1]<.75];p[...,0]-=np.mean(x);lo[:,0]-=np.mean(x);hi[:,0]-=np.mean(x);ce[:,0]-=np.mean(x)
r=[]
for sgn in(-1,1):   # tyres: biggest round thing at each end
    k=[i for i in range(len(groups)) if np.sign(ce[i,1])==sgn and abs(sz[i,1]/max(sz[i,2],1e-9)-1)<.05 and .55<sz[i,2]<.95]
    i=max(k,key=lambda i:sz[i,2]);r.append((ce[i],sz[i,2]/2,i))
(fa,fr,_),(ra,rr,_)=r;s=C[name]['base']/(ra[1]-fa[1]);print("axles",fa,fr,ra,rr,"scale",s)
shift=np.array([0,-(fa[1]+ra[1])/2,-min(fa[2]-fr,ra[2]-rr)])
p=(p+shift)*s;lo=(lo+shift)*s;hi=(hi+shift)*s;ce=(ce+shift)*s;sz*=s
A=[((a+shift)*s)[1:] for a in(fa,ra)];rad=[fr*s,rr*s];print("game axles",A,rad)
part=np.zeros(len(groups),int)   # 0 frame 1 fork 2 front wheel 3 rear wheel
key=[(round(float(ce[i,0]),2),round(float(np.hypot(*(ce[i,1:]-A[0]))),2),cnt[i]) for i in range(len(groups))]
key2=[(round(float(ce[i,0]),2),round(float(np.hypot(*(ce[i,1:]-A[1]))),2),cnt[i]) for i in range(len(groups))]
from collections import Counter
k1,k2=Counter(key),Counter(key2)
for i in range(len(groups)):
    for w,(a,R,K,kk) in enumerate(((A[0],rad[0],k1,key),(A[1],rad[1],k2,key2))):
        q=p[groups[i]].reshape(-1,3);far=np.hypot(q[:,1]-a[0],q[:,2]-a[1]).max();dist=np.hypot(*(ce[i,1:]-a))
        if far<R*1.02 and abs(ce[i,0])<.16 and (dist<.012 or (K[kk[i]]>=4 and dist>.03)): part[i]=2+w
objn=d['objs'][d['ob']]
for i,g in enumerate(groups):
    m=str(mat[g[0]]);ob=str(objn[g[0]])
    if name=="h2":
        if "tyre" in m or "_rim305" in m or ("brake305" in m): part[i]=2 if ce[i,1]<0 else 3
        elif "gear305" in m: part[i]=3
        elif "chain" in m: part[i]=0
    if name=="cbr":
        if m=="Material.009": part[i]=0
        elif m in("cm1_WHEEL","tire11","sidewall1","bakablack.001","vehicle_generic_smallspecmap"): part[i]=2 if ce[i,1]<0 else 3
        elif part[i]==3 and m in("cb650fait2","cb650fait2.001"): part[i]=0
# steering axis: rake 24.5 deg through a point ahead of the axle offset
rake=np.radians(24.5);ax=np.array([np.sin(rake),np.cos(rake)])   # (y,z) going up and back
perp=np.array([ax[1],-ax[0]])
off=(ce[:,1:]-A[0])@perp;al=(ce[:,1:]-A[0])@ax
np.savez(f"cache/{name}_seg.npz",p=p,part0=part,groups_comp=np.array([comp[g[0]] for g in groups]),lo=lo,hi=hi,ce=ce,cnt=cnt,off=off,al=al,A=np.array(A),rad=np.array(rad))
EXC=dict(zx10r=[237,202],h2=[],cbr=[])[name]
ax_=np.maximum(np.abs(lo[:,0]),np.abs(hi[:,0]))
low=(ax_<.155)&(al<.36)&(al>-.12)&(off>-.17)&(off<.21)&(hi[:,1]<-.38)&(lo[:,2]>.12)
legs=(ax_<.165)&(np.abs(off)<.045)&(al>.1)&(al<.8)&(sz[:,1]<.34)&(hi[:,1]<-.3)
top=(al>.5)&(al<.85)&(off>-.09)&(off<.14)&(sz[:,1]<.25)&(sz[:,0]<.37)&(ax_<.42)&(lo[:,2]>.7)&(hi[:,1]<-.27)
f=(part==0)&(low|legs|top)
if name=="h2":  # fairing shells carry their own material
    m0=np.array([str(mat[g[0]]) for g in groups]);f&=~(np.char.find(m0,"livery")>=0)|low
f&=~((sz[:,2]>.1)&(off>.05)&(al>.5)&(sz[:,0]<.1)&(name=='h2'));f&=~((cnt<70)&(off<-.06)&(al>.3))
f[EXC]=False
part[f]=1
z=dict(np.load(f"cache/{name}_seg.npz"));z['part0']=part;np.savez(f"cache/{name}_seg.npz",**z)
