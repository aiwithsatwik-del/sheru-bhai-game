"""Sculpts the gorilla head from smooth shapes. Units: cm, front is -Y, origin at eye level."""
import numpy as np, sys
from skimage.measure import marching_cubes
STEP=float(sys.argv[2]) if len(sys.argv)>2 else .3
lo=np.array([-19,-19,-26.]);hi=np.array([19,19,25.])
ax=[np.arange(l,h,STEP,dtype=np.float32) for l,h in zip(lo,hi)]
X,Y,Z=np.meshgrid(*ax,indexing='ij');AX=np.abs(X)
def ell(c,r,x=None,rx=0):
    x=X if x is None else x
    dy,dz=Y-c[1],Z-c[2]
    if rx: a=np.radians(rx);dy,dz=dy*np.cos(a)+dz*np.sin(a),-dy*np.sin(a)+dz*np.cos(a)
    q=np.sqrt(((x-c[0])/r[0])**2+(dy/r[1])**2+(dz/r[2])**2);g=np.sqrt(((x-c[0])/r[0]**2)**2+(dy/r[1]**2)**2+(dz/r[2]**2)**2)+1e-6
    return q*(q-1)/g
def cap(a,b,r0,r1,x=None):
    x=AX if x is None else x;a=np.array(a,float);b=np.array(b,float);d=b-a
    t=np.clip(((x-a[0])*d[0]+(Y-a[1])*d[1]+(Z-a[2])*d[2])/(d@d),0,1)
    return np.sqrt((x-a[0]-t*d[0])**2+(Y-a[1]-t*d[1])**2+(Z-a[2]-t*d[2])**2)-(r0+(r1-r0)*t)
def U(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def C(a,b,k): return -U(-a,b,k)
D=ell((0,1.5,1.5),(10.4,11,9.8))                       # skull
D=U(D,ell((0,3.5,7.5),(5.5,8.5,7.2),rx=-18),6)               # crest
D=U(D,ell((0,6,-8),(12,9.5,14)),6);D=U(D,ell((0,-1,-15),(10,8,8)),5)                      # neck and nape
D=U(D,ell((7.6,-1.2,-5),(4.2,6.0,7.5),AX),4)                 # cheeks
D=U(D,cap((0,-9.9,2.6),(7.6,-7.2,3.5),2.3,2.0),2.0)    # brow ridge
D=U(D,ell((0,-8.8,-7.9),(7.4,6.4,5.4)),3.5)             # muzzle
D=U(D,ell((0,-7.6,-12.4),(6.2,5.2,3.4)),2.2)            # chin
D=U(D,cap((0,-9.6,1.0),(0,-13.4,-3.4),1.4,2.3),2)     # nose bridge
D=U(D,cap((2.1,-14.0,-4.0),(3.7,-12.4,-5.4),1.6,1.2),.7) # nostril wings
D=U(D,ell((0,-14.0,-4.0),(1.5,1.2,1.3)),.8)
D=C(D,ell((3.9,-10.6,.0),(2.7,2.6,1.7),AX),1.2)         # eye sockets
D=U(D,ell((3.8,-8.3,.1),(1.75,1.5,1.35),AX),.25)        # eyes
D=U(D,cap((2.2,-9.3,1.05),(5.6,-8.4,.95),.5,.45),.4)    # upper lids
D=U(D,cap((2.3,-9.2,-1.0),(5.4,-8.3,-1.0),.38,.35),.5)  # lower lids
D=C(D,cap((1.9,-15.8,-4.7),(2.5,-12.6,-4.9),.95,.7),.5) # nostrils
mz=-9.3-.03*X**2
ml=np.sqrt((Z-mz)**2+(np.maximum(0,AX-6.3))**2)-.3
D=C(D,np.maximum(ml,-(D+1.3)),.55)                       # mouth line, 1.3 cm deep so its walls stay apart
D=U(D,cap((0,-14.0,-8.7),(5.0,-12.0,-8.9),.7,.4),1.2)  # lips
D=U(D,cap((0,-13.6,-10.5),(4.4,-11.8,-10.9),.75,.4),1.0)
for s,a in ((.0,0),(1.3,0)): D=C(D,cap((4.9+s,-11+s*.9,-3.2-s),(7.4+s*.5,-8.6,-7.4-s),.18,.12),1.1) # cheek folds
E=ell((11.2,1.6,1.4),(1.5,2.1,2.9),AX);E=C(E,ell((12.5,.6,1.5),(1.1,1.2,1.9),AX),.5);D=U(D,E,.7)  # ears
D[...,Z[0,0]<-25]=5
v,f,n,_=marching_cubes(D,0,spacing=(STEP,)*3);v=v+lo;f=f[:,::-1] if False else f
# fur: thin strands that run back and down, none on the bare face
fm=np.clip((np.sqrt((v[:,0]/9.6)**2+((v[:,2]+4.6)/11.5)**2)-.9)/.14,0,1);fm=np.where(v[:,1]>-3.5,1,fm)*np.where((np.abs(v[:,0])*1.>10.6)&(np.abs(v[:,2]-1.8)<3)&(np.abs(v[:,1]-1)<2.6),0,1)
rng=np.random.default_rng(3);th=np.arctan2(v[:,0],-v[:,1]+4);h=np.zeros(len(v))
from scipy.ndimage import map_coordinates,gaussian_filter
def strands(fr_t,fr_z,seed):
    g=np.random.default_rng(seed).standard_normal((512,512));g=gaussian_filter(g,1.1,mode='wrap');g/=g.std()
    return map_coordinates(g,[(th*fr_t+v[:,2]*.25+v[:,1]*.15)%512,(v[:,2]*fr_z)%512],order=1,mode='grid-wrap')
h=.12*strands(48,.5,1)+.07*strands(110,1.0,2)
v=v+n*(-1 if False else 1)*0
nn=np.zeros_like(v);t=v[f];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
for i in range(3): np.add.at(nn,f[:,i],fn)
nn/=np.linalg.norm(nn,axis=1)[:,None]+1e-9
if ((v-v.mean(0))*nn).sum()<0: f=f[:,::-1];nn=-nn
v=v+nn*(np.clip(h,-.4,.6)*fm+.25*fm)[:,None]
np.savez(sys.argv[1],v=v,f=f,fur=fm);print(len(f))
