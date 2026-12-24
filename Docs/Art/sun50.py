"""Low sun material review. Analytic UV sphere and five-metre panel, with a 70 x 46 m perspective paving test."""
from material50 import *
def norm(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-6)
def dot(a,b):return np.sum(a*b,axis=-1,keepdims=True)
def render(name):
 stem='tex_'+name+'_';sx,sy=spec[name][-2:]
 def fetch(k):
  a=np.array(Image.open(out/(stem+k+'.png')),dtype='f')/255.
  return a if a.ndim==3 else a[:,:,None]
 channels=np.concatenate([fetch(k) for k in ['basecolor','normal','roughness','metallic','ao']],2)
 def surf(u,v,T,B,D,eye,filt=0):
  c=np.stack([map_coordinates(z,[v*N-.5,u*N-.5],order=1,mode='grid-wrap') for z in channels.transpose(2,0,1)],2)
  albedo=c[:,:,:3]**2.2;h=c[:,:,3:6]*2-1;rough,m,ao=np.split(c[:,:,6:],3,axis=2)
  n=norm(T*h[:,:,0:1]+B*h[:,:,1:2]+D*h[:,:,2:3])
  l=norm(np.array([.94,.37,.32]))
  view=norm(eye);half=norm(l+view)
  nv=np.clip(dot(n,view),.025,1);nl=sat(dot(n,l));nh=sat(dot(n,half));vh=sat(dot(view,half))
  k=(rough+1)**2/8
  a2=rough**4;dist=a2/(np.pi*(nh*nh*(a2-1)+1)**2)
  fres=.04*(1-m)+m*albedo
  direct=(albedo*(1-m)/np.pi+dist*(fres+(1-fres)*(1-vh)**5)/(4*(nl*(1-k)+k)*(nv*(1-k)+k)))*nl*np.array([3.4,2.43,1.64])
  refl=2*nv*n-view
  height=refl[:,:,1:2]
  sky=np.array([.67,.81,1.05])*(.47+.44*height)
  band=.5+.5*np.tanh((height-.04)/(.025+rough*.33))
  env=sky*band+np.array([.116,.09,.065])*(1-band)
  env+=np.exp(-((refl[:,:,0:1]-.32)/(.085+rough*.39))**2)*band*2.6
  env+=np.exp(-((height-.21)/(.035+rough*.12))**2)*1.1
  C=direct+ao*(albedo*(1-m)*np.array([.31,.35,.395])+env*(fres+(.92-fres)*(1-nv)**5)*(1-.47*rough))
  return sat((C*1.45/(1+.99*C))**(1/2.2))
 j,i=np.indices((520,1120),dtype='f')
 X=(i-265)/236;Y=(255-j)/236;Z=np.sqrt(sat(1-X*X-Y*Y))
 d=np.stack([X,Y,Z],-1);T=norm(np.stack([Z,np.zeros_like(Z),-X],-1))
 sphere=surf(np.arctan2(X,Z)*.38+.5,.5-np.arcsin(np.clip(Y,-1,1))*.38,T,np.cross(d,T),d,np.array([0,0,1]))
 wall=surf((i-540)/580*5/sx,j/580*5/sy,np.array([1,0,0]),np.array([0,1,0]),np.array([0,0,1]),np.stack([(820-i)/750,(j-260)/750,np.ones_like(i)],-1))
 a=np.where((i>538)[:,:,None],wall,np.where((Z>0)[:,:,None],sphere,np.array([.105,.127,.14])))
 if name=='paving':
  j,i=np.indices((400,1120),dtype='f');z=1.64*740/(j+26.4);x=(i-560)*z/740
  ground=surf((x+35)/sx,z/sy,np.array([1,0,0]),np.array([0,0,1]),np.array([0,1,0]),np.stack([-x,np.full_like(x,1.64),z],2))
  a=np.vstack([a,ground])
 Image.fromarray(np.uint8(255*a)).save(out/('review/'+stem+'sun.jpg'),quality=94)
if __name__=='__main__':
 (out/'review').mkdir(exist_ok=True)
 for k in sys.argv[1:]:render(k)

