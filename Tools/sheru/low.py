import sys;sys.path.insert(0,'/tmp/w')
from rend import *
P=np.fromfile('/tmp/w/b300_p.bin',np.float32).reshape(-1,3);F=np.fromfile('/tmp/w/b300_i.bin',np.uint32).reshape(-1,3)
H0,HF=P,F;reset();o=mesh(P,F)
bpy.context.view_layer.objects.active=o
m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=.0036;bpy.ops.object.modifier_apply(modifier='r');print('voxel',len(o.data.polygons))
import bmesh
bm=bmesh.new();bm.from_mesh(o.data)
isl=set()
# whiskers: thin threads in front of the cheeks are painted later, not modelled
from mathutils.bvhtree import BVHTree
t=BVHTree.FromBMesh(bm);bm.normal_update();thin=[]
for v in bm.verts:
    c=v.co
    if 1.735<c.y<1.835 and .045<abs(c.x-.012)<.13 and c.z>.03:
        h=t.ray_cast(c-v.normal*.0004,-v.normal,.0075)
        if h[0] is not None:thin.append(v)
s0=set(thin);print('thin verts',len(s0))
for _ in range(2):s0|={e.other_vert(v) for v in list(s0) for e in v.link_edges}
bmesh.ops.delete(bm,geom=list(s0),context='VERTS')
bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)
seen=set();comps=[]
for v in bm.verts:
    if v in seen:continue
    st=[v];seen.add(v);c=[]
    while st:
        a=st.pop();c.append(a)
        for e in a.link_edges:
            b=e.other_vert(a)
            if b not in seen:seen.add(b);st.append(b)
    comps.append(c)
comps.sort(key=len);print('pieces',[len(c) for c in comps][-5:])
bmesh.ops.delete(bm,geom=[v for c in comps[:-1] for v in c],context='VERTS')
bmesh.ops.triangulate(bm,faces=bm.faces)
bm.to_mesh(o.data);bm.free()
m=o.modifiers.new('s','SMOOTH');m.factor=.5;m.iterations=5;bpy.ops.object.modifier_apply(modifier='s')
P=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',P);P=P.reshape(-1,3)
x,y,z=P.T
w=np.full(len(P),.25)
w[(y>1.6)]=.36
face=np.exp(-((x-.012)/.085)**2-((y-1.80)/.10)**2)*(z>.05);w=np.maximum(w,face*1.0)
w[(abs(x)>.44)&(y<1.07)]=.42       # hands
for c,r in (((.3,1.28),.08),((-.3,1.28),.08)):w=np.maximum(w,.5*np.exp(-((x-c[0])/r)**2-((y-c[1])/r)**2))
kn=np.exp(-((y-.52)/.09)**2)*.45;w=np.maximum(w,np.where(y<.8,kn,0));w=np.maximum(w,np.where(y>1.36,1,0)*.45*np.exp(-((abs(x)-.23)/.06)**2)*(y<1.6))
w[(y<.09)]=np.maximum(w[y<.09],.4)
g=o.vertex_groups.new(name='d')
q=np.round(w*20).astype(int)
for v in np.unique(q):g.add(np.nonzero(q==v)[0].tolist(),float(v/20),'REPLACE')
bpy.context.view_layer.objects.active=o
import time
for tgt in (60000,int(sys.argv[3])):
    t=time.time();m=o.modifiers.new('d','DECIMATE');n=len(o.data.polygons);m.ratio=tgt/n;m.vertex_group='d';m.invert_vertex_group=True;m.vertex_group_factor=float(sys.argv[1]);m.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier='d');print('tris',len(o.data.polygons),time.time()-t)
# pull back onto the full surface that smoothing shrank
hb=BVHTree.FromPolygons(H0.tolist(),HF.tolist())
for v in o.data.vertices:
    r=hb.find_nearest(v.co,.02)
    if r[0] is not None and (r[0]-v.co).length<.006 and not(1.735<v.co.y<1.835 and .04<abs(v.co.x-.012)<.13):v.co=v.co.lerp(r[0],.8)
P=np.array([v.co for v in o.data.vertices]);F=np.array([p.vertices[:] for p in o.data.polygons]);np.savez(sys.argv[2],P=P,F=F)
print('face',((P[F].mean(1)[:,1]>1.7)&(P[F].mean(1)[:,2]>.04)).sum(),'hands',((abs(P[F].mean(1)[:,0])>.44)&(P[F].mean(1)[:,1]<1.07)).sum())
m=o.data;m.shade_flat()
for i,(c,v,s) in enumerate([((0,1,0),(0,0,1),2.05),((0,1.78,0),(.3,0.1,1),.5),((.52,.95,0),(1,0.2,.3),.4),((0,1,0),(-.3,0,-1),2.05)]):shot(c,v,s,f'/tmp/w/l{i}.png',(800,800))
from PIL import Image
W=Image.new('RGB',(3200,800))
for i in range(4):W.paste(Image.open(f'/tmp/w/l{i}.png').convert('RGB'),(i*800,0))
W.save('/tmp/w/l.png')
