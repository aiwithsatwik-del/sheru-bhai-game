"""Generate G50 seamless linear data maps, then run the project's unmodified checker."""
import numpy as np,sys,os
from pathlib import Path
from scipy.ndimage import gaussian_filter as blur,map_coordinates
from PIL import Image
root=Path(__file__).resolve().parents[2]
src=Path(os.environ.get('SHERU_SYNC',root))
out=root/'Art/Textures';orig=src/'Art/Textures'
N=1024
y,x=(np.indices((N,N),dtype=np.float32)+.5)/N
spec={'paving':(.35,.75,4.15,3.6,4.8),'stone':(.50,.90,5.6,3,3),'trim':(.45,.85,5.55,2,2),'gold':(.10,.35,1.26,1,1),'marble':(.05,.20,.57,6,6),'wood':(.30,.55,2.96,1,1),'black_metal':(.20,.50,1.95,1,1)}
def standard(a):return (a-a.mean())/(a.std()+1.e-6)
def sat(a):return np.clip(a,0,1)
def noise(w,h=None):
 h=h or w
 return standard(map_coordinates(rng.normal(size=(h,w)).astype('f'),[y*h,x*w],order=3,mode='grid-wrap'))
def save(k,a):
 Image.fromarray(np.clip(np.rint(a*255),0,255).astype('uint8')).save(out/(stem+k+'.png'),compress_level=5)
def read(k):return np.array(Image.open(orig/(stem+k+'.png')).convert('RGB' if k=='basecolor' else 'L'),dtype='f')/255
def normal(height,scale):
 # Central differences in physical metres, OpenGL positive tangent Y.
 gx=(np.roll(height,1,1)-np.roll(height,-1,1))*N/(2*sx)
 gy=(np.roll(height,-1,0)-np.roll(height,1,0))*N/(2*sy)
 mag=np.hypot(gx,gy)
 fac=scale/max(.001,np.degrees(np.arctan(mag*.0001)).mean())*.0001
 for _ in range(3):fac*=scale/np.degrees(np.arctan(mag*fac)).mean()
 n=np.stack((gx*fac,gy*fac,np.ones_like(gx)),axis=2)
 return n/np.linalg.norm(n,axis=2,keepdims=True)
def wipes():
 w=.42*noise(13,4)+.27*noise(55,8)
 for _ in range(24):
  a=rng.uniform(-np.pi,np.pi)
  dx=(x-rng.random()+.5)%1-.5;dy=(y-rng.random()+.5)%1-.5
  u=dx*np.cos(a)-dy*np.sin(a);v=dy*np.cos(a)+dx*np.sin(a)
  d=np.hypot(u*.54,v+.095)
  w+=rng.uniform(-1,1)*np.exp(-((d-.095)/.023)**2-(u/.125)**4)*(1+.19*np.sin(1380*d))
 return w
def generate(name):
 global stem,sx,sy,rng
 stem='tex_'+name+'_';lo,hi,angle,sx,sy=spec[name]
 rng=np.random.default_rng(4874+list(spec).index(name))
 broad=noise(max(4,int(sx*2.6)),max(4,int(sy*2.6)))
 mid=noise(int(22*sx),int(22*sy));fine=noise(296)
 grit=rng.normal(size=x.shape).astype('f')
 holes=sat((.68*fine+.45*grit-1.35)*1.2)**1.3
 metal=np.zeros_like(x);cavity=0
 if name=='paving':
  row=np.floor(y*6);col=np.floor(x*3+row%2*.5)%3
  tone=rng.uniform(-1,1,(6,3))[row.astype(int),col.astype(int)]
  dx=np.abs((x*3+row%2*.5+.5)%1-.5)*1.2
  dy=np.abs((y*6+.5)%1-.5)*.8
  edge=np.minimum(dx,dy)-.00087*noise(125)-.0028*holes
  joint=sat((.005-edge)/.004);rounding=sat((.013-edge)/.013)**2
  ripple=.32*noise(18,31)+.28*mid+.24*noise(168)+.16*fine
  chips=holes*sat(1-edge/.025)
  hue=tone*8+2.8*broad+6*ripple+1.2*grit-5*holes
  colour=(np.array([184,173,155])+hue[:,:,None]*np.array([1,.95,.86]))/255
  colour=colour*(1-.57*joint[:,:,None])
  height=.53*ripple+.09*grit-.36*holes-3.1*rounding-1.5*chips
  wear=.72*broad+.49*mid+.4*ripple+.31*tone+.12*fine+3*joint+1.05*rounding+.71*holes
  cavity=.22*joint+.07*rounding+.07*chips
  save('basecolor',colour)
 elif name in ('stone','trim'):
  colour=read('basecolor')
  mineral=colour.mean(2)
  stain=-standard(mineral)
  seams=sat((.72-mineral)*7) if name=='stone' else np.zeros_like(x)
  veins=noise(34,101)
  pore=sat(.73*holes+.35*sat((stain-1.6)*.75))
  height=.15*broad+.28*mid+.12*veins+.115*fine+.073*grit-.8*pore-1.5*seams
  wear=.60*broad+.56*mid+.26*veins+.19*fine+.27*stain+1.7*pore+1.4*seams
  cavity=.18*seams+.095*pore
 elif name=='wood':
  flow=x+.00165*noise(12,3)+.00042*noise(61,5)
  def strand(k,j):
   return standard(map_coordinates(rng.normal(size=(j,k)).astype('f'),[y*j,flow*k],order=3,mode='grid-wrap'))
  grain=strand(103,4);fiber=strand(431,16)
  lines=np.sin(2*np.pi*flow*74+.67*grain)
  pores=sat((strand(392,69)-1.35)*.95)
  value=3.8*grain+2.7*lines+3.4*fiber+2.9*strand(18,2)-10*pores+.9*grit
  save('basecolor',(np.array([83,42,23])+value[:,:,None]*np.array([1,.68,.41]))/255)
  height=.18*grain+.075*lines+.09*fiber-.37*pores+.027*grit
  wear=.60*strand(14,3)+.44*grain+.36*fiber+.22*mid+1.55*pores-.22*lines
  cavity=.11*pores
 else:
  colour=read('basecolor')
  wipe=wipes()
  brushing=noise(42,445)
  scratches=sat((noise(16,721)-2.02)*1.7)
  height=.16*broad+.056*mid+.043*fine+.017*grit
  wear=.58*broad+.58*mid+.14*fine+wipe*.98
  if name=='marble':
   vein=sat((colour[:,:,0]-.11)*2.7)
   height+=.024*wipe-.09*vein-.04*holes
   wear+=.5*vein+.45*holes
  else:
   metal[:]=1
   height+=.021*brushing-.065*scratches+.04*noise(94,180)
   wear+=.15*brushing+.9*scratches
   if name=='gold':
    for _ in range(14):
     dx=(x-rng.random()+.5)%1-.5;dy=(y-rng.random()+.5)%1-.5
     u=dx+.21*dy
     radius=np.hypot(u*1.24,dy+.12*np.sin(20*u)*u)
     wear+=np.exp(-(radius/.021)**3)*(.7+.26*np.sin(1810*radius))
   if name=='black_metal':
    oxide=sat((noise(111)+.48*fine+.2*mid-2.54)*1.6)
    exposed=(oxide>.32)|((colour[:,:,0]-colour[:,:,2])>.058);metal[exposed]=0
    colour[exposed]=np.array([.32,.145,.06])+oxide[exposed,None]*.054
    save('basecolor',colour)
    height-=.6*oxide;wear+=2.4*oxide;cavity=.12*oxide
 low,high=np.percentile(wear,[5,95])
 rough=lo+(hi-lo)*sat((wear-low)/(high-low))
 n=normal(height,angle)
 ao=1-sat(.092*np.maximum(0,blur(height,2.6,mode='wrap')-height)+cavity)
 save('normal',n*.5+.5);save('roughness',rough);save('metallic',metal);save('ao',ao)
 print(name,'slope',angle,'cavity',round(float(ao.min()),3))
if __name__=='__main__':
 for n in sys.argv[1:]:generate(n)
 sys.path.insert(0,str(src/'Tools'))
 import check_surface
 check_surface.ROOT=str(out);sys.argv[1:]=['tex_'+n for n in sys.argv[1:]]
 check_surface.main()

