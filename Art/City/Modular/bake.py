from pxr import Usd,UsdGeom
import numpy as np
from PIL import Image
import sys,zipfile,io
s=Usd.Stage.Open(sys.argv[1])
from pathlib import Path
from scipy import ndimage as nd
cache=UsdGeom.XformCache()
img=Image.open(io.BytesIO(zipfile.ZipFile(sys.argv[1]).read('0/Material.001_baseColor.jpg'))).convert('RGB')
def module(i):
    p=next(p for p in s.Traverse() if p.IsA(UsdGeom.Mesh) and p.GetName()==f'Object_{i}')
    m=UsdGeom.Mesh(p)
    v=np.array(m.GetPointsAttr().Get());M=np.array(cache.GetLocalToWorldTransform(p))
    v=(v@M[:3,:3]+M[3,:3])*.01
    v-=v.min(0)
    uv=np.array(UsdGeom.PrimvarsAPI(p).GetPrimvar('st0').ComputeFlattened())
    f=np.array(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    return v,uv,f

# Reproject the actual USD triangles in local coordinates, using the highest
# surface at each texel. Texture coordinates use USD's bottom origin.
out=Path('Art/City/Modular')
out.mkdir(parents=True,exist_ok=True)
def project(i,w,h):
    v,uv,f=module(i)
    points=v[:,[0,2]]/v.max(0)[[0,2]]*[w,h]
    depth=np.full((h,w),-1.,dtype='f')
    tex=np.zeros((h,w,2),dtype='f')
    for ids in f:
        a,b,c=points[ids]
        M=np.stack([b-a,c-a],axis=1)
        if abs(np.linalg.det(M))<.01: continue
        x,y=np.floor(points[ids].min(0)).astype(int)
        r,t=np.ceil(points[ids].max(0)).astype(int)
        Y,X=np.mgrid[y:min(t,h),x:min(r,w)]
        u,vv=np.linalg.inv(M)@np.stack([X.ravel()+.5-a[0],Y.ravel()+.5-a[1]])
        bc=np.stack([1-u-vv,u,vv],1)
        d=bc@v[ids,1]
        use=(bc.min(1)>-1e-5)&(d>=depth[Y,X].ravel())
        index=Y.ravel()[use],X.ravel()[use]
        depth[index]=d[use]
        tex[index]=bc[use]@uv[ids]
    if depth.min() < 0: raise ValueError("Uncovered top face")
    coords=[(1-tex[:,:,1])*(img.height-1),tex[:,:,0]*(img.width-1)]
    rgb=np.stack([nd.map_coordinates(np.asarray(ch),coords,order=1) for ch in img.split()],axis=2)
    return rgb,depth,v.max(0)
def bake():
    rgb,h,size=project(34,1024,2048)
    gray=rgb.mean(2).astype('f')/255
    fine=gray-nd.gaussian_filter(gray,2)
    sm=nd.gaussian_filter(h,1.35)
    # Projected height supplies the kerb step and contact darkening.
    # The small grain bump and roughness are estimates from the supplied colour.
    y,x=np.gradient(sm+fine*.006)
    normal=np.stack([-x,y,np.full_like(x,size[0]/1024)],axis=2)
    normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    ao=np.clip(1-np.maximum(0,nd.gaussian_filter(h,9)-h)*17-np.maximum(-fine,0)*.7,0,1)
    rough=np.clip(.79-fine*.45-gray*.13,.36,.96)
    for name,a in [('color',rgb),('normal',127.5+127.5*normal),('orm',255*np.stack([ao,rough,rough*0],2))]:
        Image.fromarray(np.clip(a,0,255).astype('uint8')).save(out/f'{name}.png')
    print('straight',size,'coverage',float((h>=0).mean()),'layers',np.unique(h.round(3))[:10])
    print('road bounds',np.where(h[1000,:]<.03)[0][[0,-1]])
if __name__=='__main__':bake()

def shapes():
    w=4.40889346
    length=8.43645139
    (out/'asphalt.mtl').write_text('newmtl Lane\nKd 1 1 1\nmap_Kd color.png\n')
    for kind,section in [('raised',[(0,.0539),(.124,.0539),(.126,0),(.874,0),(.876,.0539),(1,.0539)]),
                         ('flat',[(0,0),(1,0)])]:
        with (out/('straight_'+kind+'.obj')).open('w') as f:
            f.write('mtllib asphalt.mtl\no Straight\nusemtl Lane\n')
            for u,h in section:
                for end in (0,1):
                    f.write(f'v {(u-.5)*w:.7f} {h:.6f} {end*length:.7f}\nvt {u} {1-end}\n')
            for k in range(len(section)-1):
                a=k*2+1
                for tri in ((a,a+1,a+3),(a,a+3,a+2)):
                    f.write('f '+' '.join(f'{i}/{i}' for i in tri)+'\n')
shapes()
