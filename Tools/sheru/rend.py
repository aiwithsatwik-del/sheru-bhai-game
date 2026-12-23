import bpy,numpy as np,sys,math
from mathutils import Vector,Matrix
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=12;s.cycles.use_denoising=False;s.cycles.max_bounces=2
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.58,.65,1);w.node_tree.nodes['Background'].inputs[1].default_value=.5
    for d,e in [((-.5,.8,-.6),2.5),((.8,.3,-.3),1.2),((0,.4,1),1.5)]:
        l=bpy.data.lights.new('l','SUN');l.energy=e;l.angle=.1;o=bpy.data.objects.new('l',l);s.collection.objects.link(o);o.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler()
    s.view_settings.view_transform='Standard'
    return s
def mesh(P,F,name='m',smooth=True):
    m=bpy.data.meshes.new(name);m.from_pydata([],[],[])
    m.vertices.add(len(P));m.vertices.foreach_set('co',P.astype(np.float32).ravel())
    m.loops.add(len(F)*3);m.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
    m.polygons.add(len(F));m.polygons.foreach_set('loop_start',np.arange(0,len(F)*3,3,dtype=np.int32))
    m.update(calc_edges=True);m.validate()
    if smooth:m.shade_smooth()
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o);return o
def shot(c,dirn,span,path,res=(900,900),up='Y'):
    s=bpy.context.scene;cam=bpy.data.cameras.new('c');o=bpy.data.objects.new('c',cam);s.collection.objects.link(o)
    cam.type='ORTHO';cam.ortho_scale=span;cam.clip_end=100
    d=Vector(dirn).normalized();z=d;u=Vector((0,1,0)) if up=='Y' else Vector((0,0,1))
    x=u.cross(z).normalized();y=z.cross(x)
    M=Matrix((x,y,z)).transposed().to_4x4();M.translation=Vector(c)+d*3;o.matrix_world=M
    s.camera=o;s.render.resolution_x,s.render.resolution_y=res;s.render.filepath=path;bpy.ops.render.render(write_still=True)
def split():
    P=np.fromfile('/tmp/w/pos0.bin',np.float32).reshape(-1,3);F=np.fromfile('/tmp/w/idx0.bin',np.uint32).reshape(-1,3).astype(np.int64);l=np.load('/tmp/w/lab.npy')
    def get(ids):
        k=np.isin(l,ids);r=np.cumsum(k)-1;return P[k],r[F[k[F[:,0]]]]
    return get
