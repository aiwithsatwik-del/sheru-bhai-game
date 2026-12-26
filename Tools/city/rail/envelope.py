from geo import *
from shapely.geometry import Polygon
from shapely.ops import polygonize,unary_union
import mapbox_earcut as ear
def heights(p,f,step):
 extent=np.ptp(p,axis=0);cx,cy,cz=(p.max(0)+p.min(0))/2
 w,h=np.ceil(extent[[0,2]]/step).astype(int)+4
 pg['centre'].value=(cx,cy,cz)
 pg['proj'].write(np.array([[2/(step*w),0,0],[0,0,-1.95/extent[1]],[0,2/(step*h),0]],'f').tobytes())
 z=ctx.depth_texture((w,h));fb=ctx.framebuffer([ctx.texture((w,h),4)],z)
 fb.use();fb.clear()
 buf=ctx.buffer(np.column_stack([p,p]).astype('f').tobytes());index=ctx.buffer(f.astype('i').tobytes())
 vao=ctx.vertex_array(pg,[(buf,'3f 3f','pos','rgb')],index)
 vao.render()
 arr=np.frombuffer(z.read(),dtype='f').reshape(h,w)
 height=np.maximum(0,(.5-arr)*extent[1]/.975+cy)
 return height,np.array([cx-w*step*.5,cz-h*step*.5])
def footprint(height,origin,step,base,top,tol):
 mask=nd.binary_closing(height>=top,iterations=1)
 segments=[]
 for k in (0,1):
  y,x=np.where(np.diff(mask,axis=k))
  delta=np.array([k==1,k==0],int)
  start=np.column_stack([x,y])+delta
  segments.extend(np.stack([start,start+delta[::-1]],1))
 if not segments:return []
 polygons=[poly for poly in polygonize(segments) if poly.area*step*step>.9 and mask[int(poly.representative_point().y),int(poly.representative_point().x)]]
 return [g.simplify(tol/step,preserve_topology=True) for g in polygons]
def hull(i):
 p,f,*_=get(i)
 if i==3:p*=1.35
 else:
  # Recover the isolated example instead of the duplicated last two objects.
  v=np.load(root/'9_1.npz')
  np.savez(root/'tower_single.npz',v=v['p'],f=v['faces'])
 step=.17 if i==3 else .55
 a,origin=heights(p,f,step)
 height=p[:,1].max()
 for lod,levels in enumerate(([18,10,5] if i==3 else [14,8,4])):
  pts=[];tri=[];bottom=0
  for band in range(levels):
   top=height*(band+1)/levels
   threshold=height*(band+.32)/levels
   polygons=footprint(a,origin,step,bottom,threshold,step*[1.45,3.7,8.2][lod])
   for g in polygons:
    if not g.is_valid:continue
    coords=np.array(g.exterior.coords[:-1])*step+origin
    if len(coords)<3:continue
    if g.exterior.is_ccw:coords=coords[::-1].copy()
    n=len(coords);off=len(pts)
    for y in [bottom,top]:pts.extend([[x,y,z] for x,z in coords])
    for k in range(n):
     u=off+k;v=off+(k+1)%n
     tri.extend([[u,v,v+n],[u,v+n,u+n]])
    roof=ear.triangulate_float64(coords,np.array([n],np.uint32)).reshape(-1,3).astype(int)
    tri.extend(roof[:,::-1]+off+n)
   bottom=top
  np.savez(root/f'hull{i}_{lod}.npz',v=np.array(pts,'f'),f=np.array(tri,'i'))
  print(i,lod,len(tri),np.round(np.ptp(pts,axis=0),2),flush=True)
if __name__=='__main__':hull(3);hull(9)
