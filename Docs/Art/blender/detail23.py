"""G23. Bake G23 detail on Claude's UV0 without changing mesh data or re-creating UVs.
Run extract23.py in Blender first. Python dependencies: numpy, scipy, Pillow, embreex.
"""
from pathlib import Path
import sys,os,collections
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as blur,distance_transform_edt as edt
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
root=Path(__file__).resolve().parents[3]
tmp=Path(os.environ['TEMP'])
pi=np.pi
def sat(x):return np.clip(x,0.,1.)
def line(x,width):return np.exp(-(x/width)**2)
def phase(x):return (x+.5)%1-.5
def save(dest,field):
 a=(sat(field)*255+.5).astype('uint8')
 Image.fromarray(a[::-1]).save(dest)
def normals(h,amount=1,wrap=False):
 h=blur(h,.5,mode='wrap' if wrap else 'nearest')
 y,x=np.gradient(h)
 if wrap:x=(np.roll(h,-1,1)-np.roll(h,1,1))*.5
 n=np.stack([-x*amount,-y*amount,np.ones_like(x)],2)
 return .5+.5*n/np.linalg.norm(n,axis=2,keepdims=True)
def grid(U,s):
 face=np.full((s,s),-1,np.int32);st=np.zeros((s,s,2),np.float32)
 for i,t in enumerate(U*s):
  lo=np.floor(t.min(0)).astype(int);hi=np.ceil(t.max(0)).astype(int)
  yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]
  a,b,c=t;x=xx+.5-a[0];y=yy+.5-a[1];b=b-a;c=c-a;det=b[0]*c[1]-c[0]*b[1]
  if abs(det)<1e-10:continue
  u=(c[1]*x-c[0]*y)/det;v=(b[0]*y-b[1]*x)/det
  take=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1.0000001)
  r,q=yy[take],xx[take];face[r,q]=i;st[r,q,0]=u[take];st[r,q,1]=v[take]
 return face,st
def occult(sc,p,n,rng,span):
 helper=np.zeros_like(n);helper[:,0]=1;helper[abs(n[:,0])>.8]=[0,0,1]
 u=np.cross(helper,n);u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1.e-9)
 v=np.cross(n,u);omega=rng.random(len(p))*2*pi
 origin=np.ascontiguousarray(p+n*.0016,np.float32)
 shade=np.zeros(len(p));rays=24
 for k in range(rays):
  q=(k+.5)/rays;phi=omega+2.39996323*k
  direction=np.sqrt(q)*(np.cos(phi)[:,None]*u+np.sin(phi)[:,None]*v)+np.sqrt(1-q)*n
  dist=sc.run(origin,np.ascontiguousarray(direction,np.float32),query='DISTANCE')
  shade+=np.exp(-np.clip(dist,0,10)/span)
 return sat(1-.83*shade/rays)
def bake(name,finish_only=False):
 dest=root/'Art/Textures'/name;dest.mkdir(parents=True,exist_ok=True)
 s=2048 if name=='car_gold_sport' else 1024
 d=np.load(tmp/(name+'_tri.npz'));P,N,C,U,D,O,M=[d[k] for k in 'P N C U D O M'.split()]
 C=np.rint((np.maximum(C,0)**(1/2.4)*1.055-.055)*255).astype(int)
 face,st=grid(U,s);ok=face>=0
 buff=np.zeros((s,s,7),np.float32)
 rows,cols=np.where(ok)
 rng=np.random.default_rng(3008)
 sc=EmbreeScene();mesh=TriangleMesh(sc,np.ascontiguousarray(P,np.float32))
 normals3=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);normals3/=np.maximum(np.linalg.norm(normals3,axis=1)[:,None],1.e-9)
 edges=collections.defaultdict(list)
 for i,t in enumerate(P.round(5)):
  for j in range(3):edges[tuple(sorted([tuple(t[j]),tuple(t[j-1])]))].append((i,j))
 sharp=np.ones((len(P),3),bool)
 for group in edges.values():
  for i,j in group:
   if any(i!=k and normals3[i]@normals3[k]>.59 and np.array_equal(C[i],C[k]) for k,_ in group):sharp[i,j]=False
 print(name,len(rows),'samples',flush=True)
 for start in range(0,len(rows),32768):
  sl=slice(start,start+32768);R=rows[sl];Q=cols[sl];f=face[R,Q];st0=st[R,Q]
  bary=np.column_stack((1-st0.sum(1),st0))
  def interp(A):return np.einsum('ni,nij->nj',bary,A[f])
  p=interp(P);x,y,z=p.T;ax=abs(x);n=normals3[f]
  c,g,b=C[f].T;wheel=np.char.startswith(O[f],'Wheel_')
  random=rng.normal(0,1,len(x));grain=np.sin(136*x+56*y+np.sin(z*17)*3)*np.sin(z*83+y*41)
  ao=np.ones(len(p)) if finish_only else occult(sc,p,n,rng,.23 if name=='fountain' else .132)
  if finish_only:rng.random(len(p))
  edge=np.full(len(f),100.)
  for j in range(3):
   ab=P[f,j]-P[f,j-1]
   dist=np.linalg.norm(np.cross(ab,p-P[f,j-1]),axis=1)/np.maximum(1.e-8,np.linalg.norm(ab,axis=1))
   edge=np.minimum(edge,np.where(sharp[f,j],dist,100))
  rim=line(edge,.0055)
  tone=.99+.004*random-.038*(1-ao)**2
  h=0.*x
  tint=np.ones((len(x),3))
  if name=='fountain':
   stone=c==255;stone&=g==255
   metal=np.where(stone|(c==40),0.,.985)
   rough=np.where(stone,.495+.036*grain+.025*random,.239+.023*grain)
   tone-=stone*(.047+.026*random+.034*grain+.015*np.sin(26*z+np.sin(x*5+y*4)*3))
   tone+=.045*rim
   u,v=interp(D).T
   deco=stone&(np.ptp(D[f,:,0],axis=1)>.45)
   t=sat((v-.09)/.84);w=abs(u-.5)*2
   curve=np.sin(t**.68*pi)**.92*.82
   span=curve-w
   veins=line(w,.04)*np.sin(pi*t)
   ridge=line(span,.071)*np.sin(pi*t)**.45
   leaf=sat(span/.31)*np.sin(pi*t)**.48
   ribs=np.sin(w/(curve+.085)*pi*4.5)*leaf
   h+=deco*(2.5*leaf+1.52*ridge+.84*veins+.32*ribs-.79*line(span+.105,.055))
   h+=stone*(.054*random+.10*grain)
   tone-=deco*(.16*line(span+.1,.06)+.044*(1-leaf))
   gilt=deco&(abs(span)<.055)&(t>.02)&(t<.98)
   rough[gilt]=.27;metal[gilt]=.79
   # Radial paving joints around the dry bowl and concentric tooling along its rim.
   rad=np.hypot(x,y);sector=phase(np.arctan2(y,x)*22/(2*pi))
   seam=stone*((abs(z-.114)<.001)|(abs(z-.562)<.001))*line(sector*rad*.2856,.008)
   h-=.9*seam;tone-=.28*seam
  else:
   car=name=='car_gold_sport'
   gold=(c==255)&(g>150);silver=c==200;glass=(c==25)|(c==217)|(c==232)|((c==255)&(g==116))
   tyre=wheel&(c==34)&(g==35);rubber=(c<=48)&~glass
   metal=np.select([gold|silver,c==187,c==117,c==53,glass],[1.,1.,1.,1.,0.],0.)
   rough=np.select([gold,silver,c==187,c==117,c==53,glass,tyre],[.202,.215,.25,.226,.244,.064,.69],.56)+.007*random+.01*grain
   rough+=.055*rim*(metal>.5)+.048*(1-ao)
   tone+=rim*.011
   if car:
    cx=ax-.834;cy=y-np.where(y<0,-1.35,1.34);cz=z-.351;ww=.137;rr=.351
   else:
    front=y<0;cx=x;cy=y-np.where(front,-.703,.703);rr=np.where(front,.313,.326);cz=z-rr;ww=np.where(front,.073,.104)
   a=np.arctan2(cz,cy)/(2*pi);radius=np.hypot(cy,cz);u=abs(cx)/ww
   tread=tyre&(radius>rr-.033)
   track=phase(a*(42 if car else 24)+.05*np.sign(cx)+.51*u+.19*u**3)
   groove=line(track,.09)*sat((u-.085)*13)*sat((1.05-u)*7)
   if car:groove=np.maximum(groove,line(phase(u*2.5-.5),.083)*sat((.8-u)*15))
   else:groove+=.65*line(phase(a*24+.36+.62*u),.045)*sat((u-.38)*9)
   ridge=tyre*(~tread)*(line(radius-(rr-.056),.003)+.6*line(radius-(rr-.063),.002))
   h-=1.79*tread*groove-.52*ridge;h+=tyre*.057*random
   tone-=tyre*(.13+.038*random)+tread*.56*groove-.095*ridge
   rough-=.12*tread+.018*ridge
   disc=wheel&((c==117) if car else silver)
   holes=disc*line(phase(a*24),.125)*line(radius-(.194 if car else .139),.004)
   tone-=holes*.8;h-=holes*1.8
   meshmask=c==11
   S,T=(np.where(abs(y)>2,x,y),z) if car else (y,z)
   freq=33 if car else 55
   j=np.round(T*freq);dT=T*freq-j;dS=phase(S*freq*.866+j*.5)
   honey=np.maximum(abs(dS),abs(dS)*.5+.75*abs(dT))
   wire=line(honey-.47,.081)
   h+=meshmask*wire;rough[meshmask]=.39
   tone-=meshmask*.79*(1-wire)
   if car:
    hood=gold&(y<-.98)&(z>.44)&(n[:,2]>.08)
    seam=np.minimum(abs(ax-(.44+.18*(y+2.06))),abs(y+2.121-.21*x*x))
    cut=hood*line(seam,.0068)*sat((.75-ax)*25)*sat((y+2.15)*35)
    crease=hood*line(ax-(.367+.122*(y+2.06)),.016)*sat((y+2.04)*10)
    h+=.44*crease-1.26*cut;tone-=.665*cut
    door=np.char.startswith(O[f],'Door_')&gold&(ax>.85)&(z>.2)
    cut=door*line(edge,.005)
    h-=cut;tone-=.47*cut
    carbon=(c==34)&(g==36)
    weave=np.sin((x+y+z)*604)*np.sin((x-y-z)*301)
    rough+=carbon*(.042*weave-.25);tone-=carbon*(.075+.07*weave)
    h+=carbon*.11*weave
   else:
    seat=(c==21)&(y>0)&(z>.73)
    stitch=seat*line(ax-(.102+.018*np.sin(y*4)),.0038)*sat((.29-abs(y-.365))*31)*sat(1.2-abs(phase(y*52))*2.5)
    h+=.87*stitch+seat*.09*random;tone-=seat*(.11+.055*random)-.12*stitch
    rough-=.1*seat
    trim=silver&(ax>.228)&(y<-.15)&(z>.166)&(z<.87)
    stripe=trim*line(z-(.789-.24*(y+.58)),.006)*sat((y+.69)*27)*sat((-.22-y)*23)
    tint[:,1]-=.23*stripe;tint[:,2]-=.69*stripe
    cut=trim*line(edge,.0028);h-=cut*.57;tone-=cut*.26
    cap=silver&(ax>.193)&(ax<.28)
    for yy,zz in [(-.531,.786),(-.38,.48),(-.341,.208),(-.694,.771)]:
     dist=np.hypot(y-yy,z-zz)
     h+=cap*(.63*line(dist,.009)-.85*line(dist-.011,.003)-.7*line(dist,.003))
     tone-=cap*(.58*line(dist-.011,.003)+.64*line(dist,.003))
  if name!='fountain':
   rough+=.013*grain+.009*np.sin(x*34+z*14+np.sin(y*8)*3)
   rough[glass]=np.clip(rough[glass],.049,.096)
   rough[gold]=np.clip(rough[gold],.15,.298)
   metal[wheel&~tyre]=1.
   rough[wheel&~tyre]=np.clip(rough[wheel&~tyre],.17,.276)
  buff[R,Q,:3]=tone[:,None]*tint
  buff[R,Q,3:]=np.stack([ao,rough,metal,h],1)
 nearest=edt(~ok,return_distances=False,return_indices=True)
 data=buff[tuple(nearest)]
 data[:,:,3]=blur(data[:,:,3],1.1)
 if finish_only:
  old=np.asarray(Image.open(dest/(name+'_orm.png')))[::-1].astype(np.float32)/255.
  data[:,:,3]=old[:,:,0];data[:,:,4]+=(1-old[:,:,0])*.018
  save(dest/(name+'_orm.png'),data[:,:,3:6])
  return
 save(dest/(name+'_basecolor.png'),data[:,:,:3])
 save(dest/(name+'_normal.png'),normals(data[:,:,6]))
 save(dest/(name+'_orm.png'),data[:,:,3:6])
 print(name,'done',ok.mean(),flush=True)
if __name__=='__main__':
 for name in sys.argv[1:]:
  if name!='--finish':bake(name,'--finish' in sys.argv)
