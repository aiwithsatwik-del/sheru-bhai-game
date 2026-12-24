"""G32 surface bake. Linear 8-bit RGB, based only on distances, edges and local cavity."""
from pathlib import Path
import numpy as np,sys,os,collections
from scipy.ndimage import distance_transform_edt,gaussian_filter
from PIL import Image
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
from estate_uv import name,N,root,cache,read
folder=root/'Art/Textures'/name;folder.mkdir(exist_ok=True,parents=True)
d=np.load(cache);P,U,M,normal,L=[d[k] for k in ('P','U','M','normal','L')]
U=U*N
# Only source high detail triangles are occluders. Lower detail receiver charts use the same world-space light field.
obs=np.concatenate([o.p for o in read(0)[2]])
if name=='wall_piece':obs=np.concatenate([obs+np.array([x,0,0]) for x in (-10,-5,0,5,10)])
plane=np.array([[[-200,-.008,-200],[-200,-.008,200],[200,-.008,200]],[[200,-.008,200],[200,-.008,-200],[-200,-.008,-200]]])
sc=EmbreeScene();mesh=TriangleMesh(sc,np.ascontiguousarray(np.concatenate([obs,plane]),np.float32))
ep=collections.defaultdict(list)
for i,t in enumerate(P):
 for j in range(3):
  ep[L[i],tuple(sorted((tuple(t[j].round(4)),tuple(t[j-1].round(4)))))].append((i,j))
sharp=np.ones((len(P),3))
for grp in ep.values():
 for i,j in grp:
  if any(i!=k and normal[i]@normal[k]>.965 for k,_ in grp):sharp[i,j]=0.
seeds=np.zeros((N,N),bool);who=np.full((N,N),-1,int);st=np.zeros((N,N,2),np.float32)
for i,t in enumerate(U):
 a,b,c=t;lo=np.maximum(0,np.floor(t.min(0)).astype(int));hi=np.minimum(N,np.ceil(t.max(0)).astype(int))
 yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
 x,y=xx+.5-a[0],yy+.5-a[1];b=b-a;c=c-a;det=b[0]*c[1]-c[0]*b[1]
 if abs(det)<1e-14:continue
 u=(c[1]*x-c[0]*y)/det;v=(b[0]*y-b[1]*x)/det
 take=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
 r,s=yy[take],xx[take]
 if len(r):
  who[r,s]=i;st[r,s,0]=u[take];st[r,s,1]=v[take];seeds[r,s]=True
# Conservative coverage for details thinner than one texel.
for i in np.setdiff1d(np.arange(len(U)),np.unique(who)):
 vals=(U[i].mean(0)+U[i]*2)/3
 for col,row in np.vstack([U[i].mean(0),vals]).astype(int):
  if not seeds[row,col]:who[row,col]=i;st[row,col]=[1/3,1/3];seeds[row,col]=True
out=np.zeros((N,N,3),np.float32);y,x=np.where(seeds)
patch='--treads' in sys.argv
if patch:
 sel=(x>1718)&(x<1910)&(y>204)&(y<416)
 y,x=y[sel],x[sel]
 seeds[:]=False;seeds[y,x]=True
rng=np.random.default_rng(723)
rays=48 if name=='mansion' else 64
print(name,len(x),'receivers',rays,'samples each',flush=True)
for start in range(0,len(x),49152):
 s=slice(start,start+49152);idx=who[y[s],x[s]];uv=st[y[s],x[s]]
 Q=P[idx];p=Q[:,0]+np.einsum('ni,nij->nj',uv,Q[:,1:]-Q[:,:1]);z=normal[idx]
 helper=np.zeros_like(z);helper[:,0]=1;helper[abs(z[:,0])>.8]=[0,0,1]
 u=np.cross(helper,z);u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1.e-9)
 v=np.cross(z,u);omega=rng.random(len(idx))*6.2831853
 origin=np.ascontiguousarray(p+z*.0017,np.float32)
 shade=np.zeros(len(idx));tight=shade.copy()
 for k in range(rays):
  q=(k+.5)/rays;phi=omega+2.39996323*k
  direction=np.sqrt(q)*(np.cos(phi)[:,None]*u+np.sin(phi)[:,None]*v)+np.sqrt(1-q)*z
  dist=sc.run(origin,np.ascontiguousarray(direction,np.float32),query='DISTANCE')
  dist=np.minimum(np.maximum(dist,0),75.)
  shade+=np.exp(-dist/(2.45 if name=='mansion' else 1.2))
  tight+=np.exp(-dist/.19)
 shade/=rays;tight/=rays
 ao=np.clip(1-.88*shade-.31*tight,.22,1)
 edge=np.full(len(idx),99.)
 for j in range(3):
  ab=Q[:,j]-Q[:,j-1];ap=p-Q[:,j-1]
  line=np.linalg.norm(np.cross(ab,ap),axis=1)/np.maximum(1.e-9,np.linalg.norm(ab,axis=1))
  edge=np.minimum(edge,np.where(sharp[idx,j]>.5,line,99))
 grain=.73+.18*np.sin(p[:,0]*137+p[:,1]*192)*np.sin(p[:,2]*123+p[:,0]*52)+.14*rng.random(len(idx))
 trim=M[idx]=='trim'
 stone=(M[idx]=='stone')|trim;gold=np.char.startswith(M[idx],'gold')
 wear=np.where(stone,.58,np.where(gold,.42,.08))*np.exp(-edge/np.where(stone,.045,.017))*grain*(1-tight)
 dirt=(tight*.54+shade*.21+np.exp(-np.maximum(p[:,1],0)*4)*.19)*grain
 # The moulded plinth and capital joints collect more dirt than the shafts.
 # This is contact and curvature detail only. It is independent of sun direction.
 if name=='mansion':
  rim=np.minimum(abs(p[:,1]-.75),abs(p[:,1]-5.65))
  joint=trim*np.exp(-rim/.245)
  wear=np.where(trim,(.21+.34*joint)*grain*np.exp(-edge/.039)*(1-tight),wear)
  dirt=np.where(trim,(.52*tight+.17*shade+.135*joint*(.32+shade))*grain,dirt)
  ao=np.maximum(.22,ao-.16*joint*tight)
 out[y[s],x[s]]=np.stack((ao,wear,dirt),axis=1)
 if start%491520==0:print('samples',start,flush=True)
# Fill every padding texel from an adjacent surface, then soften only AO and dirt.
nearest=distance_transform_edt(~seeds,return_distances=False,return_indices=True)
out=out[tuple(nearest)]
for ch,sigma in [(0,.85),(1,.32),(2,.66)]:out[:,:,ch]=gaussian_filter(out[:,:,ch],sigma)
pix=np.rint(np.clip(out,0,1)*255).astype(np.uint8)
if patch:
 original=np.array(Image.open(folder/(name+'_bake.png')))
 original[206:413,1719:1907]=pix[206:413,1719:1907]
 pix=original
Image.fromarray(pix).save(folder/(name+'_bake.png'))
print('ranges',pix.min((0,1)),pix.max((0,1)),'DONE')
