"""bake.py NAME SIZE(final) : unwrap + bake -> out/NAME/*.png, cache/NAME_final{sfx}.npz"""
import sys,time,json,os;sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from simp import *
import bpy,xatlas
from PIL import Image
from scipy.spatial import cKDTree
from scipy import ndimage
name=sys.argv[1];lod=int(sys.argv[2]) if len(sys.argv)>2 else 0;sfx=['','1','2'][lod];FIN=(2048,1024,512)[lod];SS=2;SZ=FIN*SS;T0=time.time()
def log(*a):print(round(time.time()-T0,1),*a,flush=True)
from cfg import CFG
cf=CFG[name];U=cf['src'];st=sys.argv[3] if len(sys.argv)>3 else '';SET=cf['sets'][st] if st else dict(parts=None,size=1,tail='')
FIN=int(FIN*SET['size']);SZ=FIN*SS
d=np.load(f"cache/{name}_raw.npz");L=np.load(f"cache/{name}_low{sfx}.npz");p=(np.load(f"cache/{name}_seg.npz")['p']).astype(np.float64)
uv=d['uv'].astype(np.float32);sn=d['n'].astype(np.float32)
if cf.get('mirror'):uv=uv[:,::-1].copy();sn=sn[:,::-1]*np.array([-1,1,1],np.float32)
mi=d['mat'];mats=[str(m) for m in d['mats']]
PN=cf['parts'];K=SET['parts'] or [k for k in range(len(PN))]
# ---------- shading normals, split at sharp edges
def shade(tri,ang):
    v,t,ok=weld(tri);tri=tri[ok];t=t[ok];f=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);A=np.linalg.norm(f,axis=1);u=f/np.maximum(A,1e-15)[:,None]
    e=[tri[:,(i+1)%3]-tri[:,i] for i in range(3)];e=[x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12) for x in e]
    an=np.stack([np.arccos(np.clip((e[i]*-e[i-1]).sum(1),-1,1)) for i in range(3)],1);w=(an*np.sqrt(A)[:,None]).ravel()
    n=np.zeros((len(tri)*3,3));o=np.argsort(t.ravel(),kind='stable');k=t.ravel()[o];cosm=np.cos(np.radians(ang))
    for g in np.split(o,np.flatnonzero(np.diff(k))+1):
        fu=u[g//3];S=(fu@fu.T)>cosm;n[g]=(S*w[g])@fu
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12);av=vnorm(v,t)[t]
    return tri,n.reshape(-1,3,3),av
P,N,AV,PT,DK=[],[],[],[],[]
for k in K:
    q=L[f"p{k}"].astype(float);dk=np.zeros(len(q),bool);nx=int(L['nex'][k]) if k<len(L['nex']) else 0
    if nx:dk[len(q)-nx:]=True
    if k in(2,3) and name in("zx10r",): pass
    v,t,ok=weld(q);dk=dk[ok];q,n,a=shade(q,cf.get('angle',48));P.append(q);N.append(n);AV.append(a);PT.append(np.full(len(q),k));DK.append(dk)
P=np.concatenate(P);N=np.concatenate(N);AV=np.concatenate(AV);PT=np.concatenate(PT);DK=np.concatenate(DK)
# ---------- unwrap
key=np.c_[np.round(P.reshape(-1,3)*5e4),np.round(N.reshape(-1,3)*200),np.repeat(PT,3)].astype(np.int64)
_,fi,ii=np.unique(key,axis=0,return_index=True,return_inverse=True)
SC=np.array(cf.get('texel',[1]*len(PN)),float)     # more picture for what is close to the eye
at=xatlas.Atlas();vv=P.reshape(-1,3)[fi]*SC[np.repeat(PT,3)[fi]][:,None]
at.add_mesh(vv.astype(np.float32),ii.reshape(-1,3).astype(np.uint32),N.reshape(-1,3)[fi].astype(np.float32))
co=xatlas.ChartOptions();co.max_iterations=2;co.normal_deviation_weight=1.2;co.roundness_weight=.02;co.straightness_weight=3;co.normal_seam_weight=1.0;co.max_cost=3
po=xatlas.PackOptions();po.resolution=FIN;po.padding=4;po.bilinear=True;po.rotate_charts=True;po.create_image=False
at.generate(co,po);vm,ix,uvs=at[0];log("atlas",at.width,at.height,"charts",at.chart_count,"use",at.utilization)
UVL=uvs[ix].astype(float)
if at.atlas_count>1 or max(at.width,at.height)>FIN: log("scale",at.atlas_count,at.width)
m=max(at.width,at.height);UVL=UVL*np.array([at.width,at.height])/m
# ---------- mikk tangents
me=bpy.data.meshes.new("x");nt=len(P);me.vertices.add(nt*3);me.vertices.foreach_set("co",P.ravel());me.loops.add(nt*3);me.loops.foreach_set("vertex_index",np.arange(nt*3));me.polygons.add(nt);me.polygons.foreach_set("loop_start",np.arange(nt)*3)
me.uv_layers.new(name="UVMap");me.update();me.uv_layers[0].data.foreach_set("uv",UVL.astype(np.float32).ravel());me.polygons.foreach_set("use_smooth",np.ones(nt,bool));me.normals_split_custom_set(N.reshape(-1,3).tolist());me.calc_tangents(uvmap="UVMap")
tg=np.empty(nt*9);me.loops.foreach_get("tangent",tg);tg=tg.reshape(-1,3,3);bs=np.empty(nt*3);me.loops.foreach_get("bitangent_sign",bs);bs=bs.reshape(-1,3)[:,0]
# ---------- texels
tid=np.full((SZ,SZ),-1,np.int32);W=UVL*SZ
def raster(W,tid,grow):
    B=np.zeros((SZ,SZ,2),np.float32)
    for i,(a,b,c) in enumerate(W):
        x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-1).astype(int);x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+1).astype(int)
        x0,y0=max(x0,0),max(y0,0);x1,y1=min(x1,SZ),min(y1,SZ);D=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(D)<1e-9 or x1<=x0 or y1<=y0:continue
        X=np.arange(x0,x1)+.5-a[0];Y=(np.arange(y0,y1)+.5-a[1])[:,None]
        v=(X*(c[1]-a[1])-Y*(c[0]-a[0]))/D;w=(Y*(b[0]-a[0])-X*(b[1]-a[1]))/D
        k=(v>=-1e-4)&(w>=-1e-4)&(v+w<=1.0001);s=tid[y0:y1,x0:x1]
        k&=s<0;s[k]=i;B[y0:y1,x0:x1][k]=np.stack(np.broadcast_arrays(v,w),-1)[k]
    return B
BC=raster(W,tid,0);yy,xx=np.nonzero(tid>=0);ti=tid[yy,xx];bc=BC[yy,xx];bc=np.c_[1-bc.sum(1),bc];del BC
log("texels",len(ti),round(len(ti)/SZ/SZ,3))
# ---------- source materials
g=json.load(open(U+"/scene.gltf"));GM={m['name']:m for m in g['materials']}
def img(t):
    return None if t is None else U+"/"+g['images'][g['textures'][t['index']]['source']]['uri']
cache={}
def load(f):
    if f not in cache:
        a=np.array(Image.open(f).convert("RGBA"))
        for fr,x0,y0,x1,y1 in cf.get('erase',[]):
            if fr in f:
                h,w=a.shape[:2];X0,Y0,X1,Y1=int(x0*w),int(y0*h),int(x1*w),int(y1*h)
                if "normal" in f:a[Y0:Y1,X0:X1]=[128,128,255,255];continue
                e=np.r_[a[Y0,X0:X1],a[Y1,X0:X1],a[Y0:Y1,X0],a[Y0:Y1,X1]];a[Y0:Y1,X0:X1]=np.median(e,0)
        cache[f]=a
    return cache[f]
def samp(f,q):
    a=load(f);h,w=a.shape[:2];x=(q[:,0]%1)*w-.5;y=((1-q[:,1])%1)*h-.5;i,j=np.floor(x).astype(int),np.floor(y).astype(int);fx=(x-i)[:,None].astype(np.float32);fy=(y-j)[:,None].astype(np.float32)
    G=lambda j,i:a[j%h,i%w].astype(np.float32)
    return ((G(j,i)*(1-fx)+G(j,i+1)*fx)*(1-fy)+(G(j+1,i)*(1-fx)+G(j+1,i+1)*fx)*fy)/255
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
e1,e2=p[:,1]-p[:,0],p[:,2]-p[:,0];du,dv=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];D=du[:,0]*dv[:,1]-du[:,1]*dv[:,0];D[D==0]=1e-12
stan=((e1*dv[:,1:2]-e2*du[:,1:2])/D[:,None]);sbit=((e2*du[:,0:1]-e1*dv[:,0:1])/D[:,None]);del e1,e2
FN=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);FN/=np.maximum(np.linalg.norm(FN,axis=1,keepdims=True),1e-15)
usable=~L['logo']&~L['glass'];n_all=len(ti)
col=np.zeros((n_all,3),np.float32);orm=np.ones((n_all,3),np.float32);nm=np.zeros((n_all,3),np.float32);nm[:,2]=1;emi=np.zeros((n_all,3),np.float32);missed=0
tint=cf.get('tint')
SP=cf.get('source',{})     # part -> parts of the source it may take its looks from
for k in K:
    idx=np.flatnonzero(usable&np.isin(L['part'],SP.get(k,[k])));sp=p[idx];R=Rays(sp);tree=cKDTree(sp.mean(1))
    tx=np.flatnonzero(PT[ti]==k)
    for c0 in range(0,len(tx),900000):
        z=tx[c0:c0+900000];t=ti[z];b=bc[z][:,:,None];pos=(P[t]*b).sum(1);nl=(N[t]*b).sum(1);nl/=np.linalg.norm(nl,axis=1,keepdims=True);na=(AV[t]*b).sum(1);na/=np.maximum(np.linalg.norm(na,axis=1,keepdims=True),1e-9)
        bad=(na*nl).sum(1)<.35;na[bad]=nl[bad]
        hit=np.full(len(z),-1);dist=np.zeros(len(z))
        for cage in cf.get('cages',((.005,.018),(.01,.03),(.02,.05))[lod]):
            m=np.flatnonzero(hit<0)
            if not len(m):break
            o=pos[m]+na[m]*cage;i,dd=R.loc(o,-na[m]);ok=(i>=0)&(dd<cage*2.2);ok[ok]&=np.abs((FN[idx[i[ok]]]*nl[m[ok]]).sum(1))>.12
            hit[m[ok]]=i[ok];dist[m[ok]]=dd[ok]-cage
        q=pos-na*dist[:,None];m=np.flatnonzero(hit<0);dark=DK[t[m]];m2=m[~dark]
        if len(m2):
            _,cand=tree.query(pos[m2],k=6);a=sp[cand];al=np.abs((FN[idx[cand]]*nl[m2][:,None]).sum(-1));pd=np.linalg.norm(trimesh.triangles.closest_point(a.reshape(-1,3,3),np.repeat(pos[m2],6,0)).reshape(-1,6,3)-pos[m2][:,None],axis=2)
            j=np.argmin(pd+.01*(1-al),1);r=np.arange(len(m2));hit[m2]=cand[r,j];q[m2]=trimesh.triangles.closest_point(sp[hit[m2]],pos[m2]);missed+=len(m2)
        h=hit>=0;s=idx[np.maximum(hit,0)];tr=p[s];
        w=trimesh.triangles.points_to_barycentric(tr,q);w=np.nan_to_num(np.clip(w,0,1));w/=np.maximum(w.sum(1,keepdims=True),1e-9)
        su=(uv[s]*w[:,:,None]).sum(1);n0=(sn[s]*w[:,:,None]).sum(1);n0/=np.maximum(np.linalg.norm(n0,axis=1,keepdims=True),1e-9)
        C=np.zeros((len(z),3),np.float32);O=np.ones((len(z),3),np.float32);E=np.zeros((len(z),3),np.float32);A=np.ones(len(z),np.float32);NN=n0.copy()
        for mm in np.unique(mi[s]):
            g0=np.flatnonzero(mi[s]==mm);G=GM.get(mats[mm]);
            if G is None:C[g0]=.05;continue
            pb=G.get('pbrMetallicRoughness',{});bf=np.array(pb.get('baseColorFactor',[1,1,1,1]),np.float32);a=np.tile(bf,(len(g0),1));f=img(pb.get('baseColorTexture'))
            if f:x=samp(f,su[g0]);x[:,:3]=lin(x[:,:3]);a=a*x
            ov=cf.get('override',{}).get(mats[mm]);
            C[g0]=a[:,:3];A[g0]=a[:,3] if mats[mm] not in cf.get('opaque',[]) and G.get('alphaMode') in("BLEND","MASK") or cf.get('alpha_always') else 1
            M,Rr=pb.get('metallicFactor',1),pb.get('roughnessFactor',1);f=img(pb.get('metallicRoughnessTexture'))
            if f:x=samp(f,su[g0]);O[g0,1]=x[:,1]*Rr;O[g0,2]=x[:,2]*M
            else:O[g0,1]=Rr;O[g0,2]=M
            if ov:
                if 'c' in ov:C[g0]=ov['c']
                if 'r' in ov:O[g0,1]=ov['r']
                if 'm' in ov:O[g0,2]=ov['m']
            f=img(G.get('emissiveTexture'));ef=np.array(G.get('emissiveFactor',[0,0,0]),np.float32)
            if ef.any():E[g0]=ef*(lin(samp(f,su[g0])[:,:3]) if f else 1)
            f=img(G.get('normalTexture'))
            if f:
                x=samp(f,su[g0])[:,:3]*2-1;S=s[g0];T=stan[S];Bt=sbit[S];nn=n0[g0];T=T-nn*(T*nn).sum(1,keepdims=True);Bt=Bt-nn*(Bt*nn).sum(1,keepdims=True)
                T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-12);Bt/=np.maximum(np.linalg.norm(Bt,axis=1,keepdims=True),1e-12);sc=G['normalTexture'].get('scale',1)
                NN[g0]=T*x[:,:1]*sc+Bt*x[:,1:2]*sc+nn*np.maximum(x[:,2:3],.05)
        opp=(NN*nl).sum(1)<0;NN[opp]*=-1
        lowa=(A<.5)|~h;C[lowa]=[.012,.012,.013];O[lowa]=[1,.85,0];E[lowa]=0;NN[lowa]=nl[lowa]
        T=(tg[t]*b).sum(1);T-=nl*(T*nl).sum(1,keepdims=True);T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9);Bt=np.cross(nl,T)*bs[t][:,None]
        x=np.stack([(NN*T).sum(1),(NN*Bt).sum(1),(NN*nl).sum(1)],1);x[:,2]=np.maximum(x[:,2],.2);x/=np.linalg.norm(x,axis=1,keepdims=True)
        col[z]=C;orm[z]=O;emi[z]=E;nm[z]=x
    log("part",k,len(tx))
log("closest-point share",round(missed/n_all,3))
orm[:,1]=np.clip(orm[:,1],cf.get('min_rough',.12),1)
# ---------- soft shadows on a quarter of the texels
S2=SZ//4;k=(yy%4==1)&(xx%4==1);t=ti[k];b=bc[k][:,:,None];pos=(P[t]*b).sum(1);nl=(N[t]*b).sum(1);nl/=np.linalg.norm(nl,axis=1,keepdims=True)
spin=cf.get('spin',[]);ds=sphere(96);acc=np.zeros(len(t));wt=np.zeros(len(t));turns=np.isin(PT[t],spin)
allp={j:L[f"p{j}"].astype(float) for j in range(len(PN))};allp.update({j:P[PT==j] for j in K})
jobs=[(~turns,Rays(np.concatenate([allp[j] for j in allp if j not in spin or not st])))]+[(PT[t]==j,Rays(allp[j])) for j in spin if j in K]   # what turns is shaded by itself only
for who,OCC in jobs:
  for v in ds:
    c=nl@v;m=(c>.05)&who;o=pos[m]+nl[m]*.0025;i,dd=OCC.loc(o,np.broadcast_to(v,o.shape));acc[m]+=c[m]*np.where(dd<.5,np.clip(dd/.5,0,1)**.7*.6,1);wt[m]+=c[m]
ao=np.zeros((S2,S2),np.float32);wm=np.zeros((S2,S2),np.float32);ao[yy[k]//4,xx[k]//4]=acc/np.maximum(wt,1e-6);wm[yy[k]//4,xx[k]//4]=1
aw=ndimage.gaussian_filter(wm,.8);ao=ndimage.gaussian_filter(ao*wm,.8)/np.maximum(aw,1e-6)
ind=ndimage.distance_transform_edt(wm==0,return_distances=False,return_indices=True);ao=np.where(aw>.05,ao,ao[tuple(ind)])
AO=np.array(Image.fromarray(ao).resize((SZ,SZ),Image.BILINEAR));orm[:,0]=np.clip(AO[yy,xx],0,1)
log("shadows")
# ---------- shrink, fill the gaps, save
out=f"out/{name}";os.makedirs(out,exist_ok=True);my,mx=yy//SS,xx//SS;fl=my*FIN+mx;cntp=np.bincount(fl,minlength=FIN*FIN).astype(np.float32)
hole=cntp.reshape(FIN,FIN)==0;ind=ndimage.distance_transform_edt(hole,return_distances=False,return_indices=True)
def down(a):return np.stack([np.bincount(fl,a[:,i],FIN*FIN)/np.maximum(cntp,1) for i in range(3)],1).reshape(FIN,FIN,3)[tuple(ind)]
def save(a,f):Image.fromarray((np.clip(a[::-1],0,1)*255+.5).astype(np.uint8)).save(f"{out}/{f}.png")
fulln=cf['file']+SET['tail']+('','_medium','_far')[lod];save(srgb(down(col)),fulln+"_basecolor");save(down(orm),fulln+"_orm")
a=down(nm);a/=np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1e-9);save(a*.5+.5,fulln+"_normal")
if emi.max()>.02:
    im=Image.fromarray((np.clip(srgb(down(emi))[::-1],0,1)*255).astype(np.uint8)).resize((FIN//2,FIN//2),Image.BOX);im.save(f"{out}/{fulln}_emission.png")
np.savez(f"cache/{name}_final{st}{sfx}.npz",P=P,N=N,UV=UVL,PT=PT);log("done")
