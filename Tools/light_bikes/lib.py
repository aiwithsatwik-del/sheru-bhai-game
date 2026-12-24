import numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
def tm(p): return trimesh.Trimesh(p.reshape(-1,3),np.arange(len(p)*3).reshape(-1,3),process=False)
class Rays:
    def __init__(s,p): s.p=p;s.r=RayMeshIntersector(tm(p),scale_to_box=False)
    def first(s,o,d): return s.r.intersects_first(o,d)
    def hit(s,o,d): return s.r.intersects_any(o,d)
    def loc(s,o,d):
        i=s.first(o,d);t=np.full(len(o),np.inf);k=i>=0
        a=s.p[i[k]];n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);den=(n*d[k]).sum(1);den[den==0]=1e-20
        t[k]=((a[:,0]-o[k])*n).sum(1)/den
        return i,t
VIEWS=dict(left=((1,0,0),(0,0,1)),right=((-1,0,0),(0,0,1)),front=((0,-1,0),(0,0,1)),back=((0,1,0),(0,0,1)),top=((0,0,1),(0,-1,0)),f34=((.7,-1,.45),(0,0,1)),b34=((-.7,1,.45),(0,0,1)),low=((.6,-.5,-.6),(0,0,1)))
def ortho(p,col,view,res=900,box=None,cull=False,n=None):
    d,up=map(lambda v:np.array(v,float),VIEWS[view] if isinstance(view,str) else view);d/=np.linalg.norm(d)
    r=np.cross(up,d);r/=np.linalg.norm(r);u=np.cross(d,r)
    q=(p if box is None else np.array(box)).reshape(-1,3);X,Y=q@r,q@u
    x0,x1,y0,y1=X.min(),X.max(),Y.min(),Y.max();s=(x1-x0)*1.04/res;h=int((y1-y0)*1.04/s)+1
    gx,gy=np.meshgrid((x0+x1)/2+(np.arange(res)-res/2)*s,(y0+y1)/2-(np.arange(h)-h/2)*s)
    far=(p.reshape(-1,3)@d).max()+1
    o=gx.reshape(-1,1)*r+gy.reshape(-1,1)*u+far*d
    f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);f/=np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-15)
    if cull:
        k=f@d>0;p=p[k];col=col[k];f=f[k]
    i=Rays(p).first(o,np.broadcast_to(-d,o.shape));im=np.full((len(o),3),235.);k=i>=0
    L=np.array([.4,-.5,.8]);L/=np.linalg.norm(L);fn=f[i[k]];b=(fn@d)<0
    sh=.35+.4*np.abs(fn@d)+.3*np.clip(fn@L,0,1)
    im[k]=np.clip(col[i[k]]*sh[:,None],0,1)*255
    return im.reshape(h,res,3).astype(np.uint8)
def sheet(ims,cols=2):
    from PIL import Image
    w=max(i.shape[1] for i in ims);rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]
    H=sum(max(i.shape[0] for i in r) for r in rows);o=np.full((H,w*cols,3),255,np.uint8);y=0
    for r in rows:
        for j,i in enumerate(r):o[y:y+i.shape[0],j*w:j*w+i.shape[1]]=i
        y+=max(i.shape[0] for i in r)
    return Image.fromarray(o)
def sphere(n):
    k=np.arange(n)+.5;z=1-2*k/n;r=np.sqrt(1-z*z);a=k*2.399963
    return np.stack([r*np.cos(a),r*np.sin(a),z],1)
def visible(p,dirs,eps,rays=None):
    """share of directions in which front / back of each face sees outside"""
    R=rays or Rays(p);f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);f/=np.maximum(np.linalg.norm(f,axis=1,keepdims=True),1e-15);c=p.mean(1)
    a=np.zeros(len(p));b=np.zeros(len(p))
    for d in dirs:
        s=f@d;k=np.abs(s)>.05;o=c[k]+f[k]*(np.sign(s[k])*eps)[:,None]
        free=~R.hit(o,np.broadcast_to(d,o.shape));w=np.abs(s[k])*free
        a[k]+=w*(s[k]>0);b[k]+=w*(s[k]<0)
    return a/len(dirs)*4,b/len(dirs)*4
