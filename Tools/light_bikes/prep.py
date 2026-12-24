"""prep.py NAME : source gltf -> cache/NAME.npz in game space (front -Y, metres, ground 0, axles centred) with components + visibility"""
import bpy,sys,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import os;U=os.environ.get("ALEX_MODELS","alex_models").rstrip("/")+"/"     # folder with the owner's originals
CFG=dict(
 zx10r=(U+"bikes/Kawasaki zx10r/scene.gltf",0),
 h2=(U+"bikes/2020 Kawasaki Ninja H2/scene.gltf",0),
 cbr=(U+"bikes/Honda CBR650R/scene.gltf",1),
 p1=(U+"cars/Mclaren P1/scene.gltf",0))
name=sys.argv[1];src,flip=CFG[name]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src);bpy.context.view_layer.update()
P,UV,N,M,O=[],[],[],[],[];mats=[];objs=[]
dg=bpy.context.evaluated_depsgraph_get()
for o in bpy.data.objects:
    if o.type!="MESH" or o.name.startswith("Icosphere"): continue
    e=o.evaluated_get(dg);me=e.to_mesh();m=np.array(o.matrix_world)
    co=np.empty(len(me.vertices)*3);me.vertices.foreach_get("co",co);co=co.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    me.calc_loop_triangles()
    lt=np.empty(len(me.loop_triangles)*3,int);me.loop_triangles.foreach_get("loops",lt)
    vi=np.empty(len(me.loops),int);me.loops.foreach_get("vertex_index",vi)
    nn=np.empty(len(me.loops)*3);me.corner_normals.foreach_get("vector",nn);nn=nn.reshape(-1,3)@np.linalg.inv(m[:3,:3])
    nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
    uv=np.zeros((len(me.loops),2))
    if me.uv_layers: a=np.empty(len(me.loops)*2);me.uv_layers[0].data.foreach_get("uv",a);uv=a.reshape(-1,2)
    mi=np.empty(len(me.loop_triangles),int);me.loop_triangles.foreach_get("material_index",mi)
    p=co[vi[lt]].reshape(-1,3,3)
    ids=[]
    for s in o.material_slots:
        nm=s.material.name if s.material else "none"
        if nm not in mats: mats.append(nm)
        ids.append(mats.index(nm))
    if not ids:
        if "none" not in mats: mats.append("none")
        ids=[mats.index("none")]
    tri_n=nn[lt].reshape(-1,3,3)
    f=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);wrong=(f*tri_n.sum(1)).sum(1)<0
    if np.linalg.det(m[:3,:3])<0: p=p[:,::-1];tri_n=tri_n[:,::-1];u=uv[lt].reshape(-1,3,2)[:,::-1]
    else: u=uv[lt].reshape(-1,3,2)
    print("OBJ",len(objs),o.name,len(p),"det",round(float(np.linalg.det(m[:3,:3])),6),"wrong",round(float(wrong.mean()),3),[mats[i] for i in ids][:3])
    P.append(p);UV.append(u);N.append(tri_n);M.append(np.array(ids)[np.minimum(mi,len(ids)-1)]);O.append(np.full(len(p),len(objs)));objs.append(o.name)
p=np.concatenate(P);uv=np.concatenate(UV);n=np.concatenate(N);mat=np.concatenate(M);ob=np.concatenate(O)
if flip: p=p*[-1,-1,1];n=n*[-1,-1,1]
lo,hi=p.reshape(-1,3).min(0),p.reshape(-1,3).max(0)
size=(hi-lo).max()
q=np.round(p.reshape(-1,3)/size*20000).astype(np.int64)
_,ids=np.unique(q,axis=0,return_inverse=True);t=ids.reshape(-1,3)
k=ids.max()+1
g=coo_matrix((np.ones(len(t)*2),(np.r_[t[:,0],t[:,1]],np.r_[t[:,1],t[:,2]])),(k,k))
nc,lab=connected_components(g,False);comp=lab[t[:,0]]
np.savez(f"cache/{name}_raw.npz",p=p,uv=uv,n=n,mat=mat,ob=ob,comp=comp,mats=np.array(mats),objs=np.array(objs))
print("tris",len(p),"comps",nc,"lo",lo,"hi",hi)
