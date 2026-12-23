import sys,time;sys.path.insert(0,'/tmp/w')
from rend import *
from scipy.spatial import cKDTree
mode=sys.argv[1];t0=time.time()
L=np.load('lowuv.npz');A=np.load('acc_hi.npz');s=reset();s.cycles.use_denoising=False
def lowob(p):
    k=L['part']==p;V=L['V'][k];u=np.unique(V);re=np.zeros(len(L['P']),int);re[u]=np.arange(len(u));o=mesh(L['P'][u],re[V],f'low{p}');uv=o.data.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',L['uv'][k].astype(np.float32).ravel())
    m=bpy.data.materials.new('b');m.use_nodes=True;n=m.node_tree.nodes.new('ShaderNodeTexImage');n.name='T';m.node_tree.nodes.active=n;o.data.materials.append(m);return o
def highob(p):
    if p==0:
        P=np.fromfile('hp.bin',np.float32).reshape(-1,3);F=np.fromfile('hi.bin',np.uint32).reshape(-1,3)
        from mathutils.bvhtree import BVHTree
        B0=np.fromfile('b300_p.bin',np.float32).reshape(-1,3);F0=np.fromfile('b300_i.bin',np.uint32).reshape(-1,3);tr=BVHTree.FromPolygons(B0.tolist(),F0.tolist())
        fn=np.cross(B0[F0[:,1]]-B0[F0[:,0]],B0[F0[:,2]]-B0[F0[:,0]]);Nn=np.stack([sum(np.bincount(F0[:,c],fn[:,a],len(B0)) for c in range(3)) for a in range(3)],1);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-12
        th=np.zeros(len(B0),bool)
        for i in np.nonzero((B0[:,1]>1.735)&(B0[:,1]<1.835)&(abs(B0[:,0]-.012)>.035)&(abs(B0[:,0]-.012)<.14)&(B0[:,2]>.03))[0]:
            v=Vector(B0[i]);nn=Vector(Nn[i]);h=tr.ray_cast(v-nn*.0002,-nn,.0045);th[i]=h[0] is not None
        print('whisker verts',th.sum());hj=cKDTree(B0).query(P,k=1,workers=4)[1];F=F[~th[hj][F].any(1)]
        B=np.fromfile('b300_p.bin',np.float32).reshape(-1,3);sg=np.load('seg.npz');d,j=cKDTree(B).query(P,k=3,workers=4);w=1/(d+1e-5);w/=w.sum(1,keepdims=True)
        lab=np.where(sg['zone'],15,np.where(sg['lab']==12,4,sg['lab']))[j[:,0]];G=(sg['g'][j]*w).sum(1);con=(sg['con'][j]*w).sum(1)
    else:
        n='_cwg'[p];P=A[n+'P'];F=A[n+'F'];R=A[n+'R'];lab=np.zeros(len(P),int);lab[F.ravel()]=np.repeat(R,3);con=np.zeros(len(P));G=con
    o=mesh(P,F,f'high{p}')
    if len(o.data.vertices)!=len(P) or len(o.data.polygons)!=len(F):print('!! mismatch',p,len(o.data.polygons),len(F))
    fl=np.median(lab[F],axis=1) if p==0 else R
    a=o.data.color_attributes.new('d','FLOAT_COLOR','CORNER');a.data.foreach_set('color',np.c_[np.repeat(fl,3)/16,np.clip(.5-con/.006,.05,1)[F.ravel()],np.clip(.5+G*150,0,1)[F.ravel()],np.ones(F.size)].astype(np.float32).ravel())
    m=bpy.data.materials.new('h');m.use_nodes=True;nt=m.node_tree;v=nt.nodes.new('ShaderNodeVertexColor');v.layer_name='d';e=nt.nodes.new('ShaderNodeEmission');nt.links.new(v.outputs[0],e.inputs[0])
    if mode!='ao':nt.links.new(e.outputs[0],nt.nodes['Material Output'].inputs[0])
    o.data.materials.append(m);return o
def bake(kind,size,samples,name):
    s.cycles.samples=samples;im=bpy.data.images.new(name,size,size,float_buffer=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
    for p in range(4):
        lo,hi=OB[p]
        for q in OB:
            for z in OB[q]:z.hide_render=q!=p
        lo.data.materials[0].node_tree.nodes['T'].image=im
        bpy.ops.object.select_all(action='DESELECT');hi.select_set(True);lo.select_set(True);bpy.context.view_layer.objects.active=lo
        c=[.010,.008,.0045,.0012][p]
        bpy.ops.object.bake(type=kind,use_selected_to_active=True,use_clear=(p==0),margin=0,cage_extrusion=c,max_ray_distance=c*2.4)
    a=np.empty(size*size*4,np.float32);im.pixels.foreach_get(a);np.save(f'/tmp/w/bk_{name}.npy',a.reshape(size,size,4)[::-1].astype(np.float16));print(name,time.time()-t0)
OB={p:(lowob(p),highob(p)) for p in range(4)};print('built',time.time()-t0)
if mode=='ao':
    s.world.light_settings.distance=.25
    bake('AO',2048,24,'ao')
else:
    if mode!='id':bake('NORMAL',4096,1,'nrm')
    bake('EMIT',4096,1,'id')
