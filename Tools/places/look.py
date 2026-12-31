import bpy,sys,json,math,numpy as np
from mathutils import Vector
n=sys.argv[1];what=sys.argv[2].split(',')
A=f'/tmp/w/art/{n}'
def img(p,cs='sRGB'):
    i=bpy.data.images.load(p,check_existing=True);i.colorspace_settings.name=cs;return i
def mat(name,kind,glass=False):
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;N=t.nodes;L=t.links;B=N['Principled BSDF']
    def M(op,a,b=None):
        x=N.new('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L.new(v,x.inputs[i])
        return x.outputs[0]
    uv=N.new('ShaderNodeUVMap')
    if kind=='places':
        uv.uv_map='UVMap';s=N.new('ShaderNodeSeparateXYZ');L.new(uv.outputs[0],s.inputs[0]);v=N.new('ShaderNodeVertexColor');v.layer_name='Col';c=N.new('ShaderNodeSeparateColor');L.new(v.outputs[0],c.inputs[0])
        sl=M('ROUND',M('MULTIPLY',c.outputs[0],255));x=M('MODULO',sl,16);y=M('FLOOR',M('DIVIDE',M('ADD',sl,.01),16))
        fu=M('FRACT',s.outputs[0]);fv=M('FRACT',s.outputs[1])
        U=M('DIVIDE',M('ADD',x,fu),16);V=M('SUBTRACT',1,M('DIVIDE',M('SUBTRACT',M('ADD',y,1),fv),9))
        cb=N.new('ShaderNodeCombineXYZ');L.new(U,cb.inputs[0]);L.new(V,cb.inputs[1]);src=cb.outputs[0];f=['/tmp/w/out/places_basecolor.png','/tmp/w/out/places_mask.png']
        if glass: L.new(v.outputs[1],B.inputs['Alpha'])
    else: src=uv.outputs[0];f=[f'{A}/{n}_{kind}_basecolor.png',f'{A}/{n}_{kind}_mask.png',f'{A}/{n}_{kind}_normal.png']
    q=[]
    for i,p in enumerate(f):
        t_=N.new('ShaderNodeTexImage');t_.image=img(p,'sRGB' if i==0 else 'Non-Color');L.new(src,t_.inputs[0]);q.append(t_)
        if kind=='places': t_.interpolation='Closest'
    L.new(q[0].outputs[0],B.inputs['Base Color']);sc_=N.new('ShaderNodeSeparateColor');L.new(q[1].outputs[0],sc_.inputs[0]);L.new(sc_.outputs[0],B.inputs['Metallic']);L.new(M('SUBTRACT',1,q[1].outputs[1]),B.inputs['Roughness'])
    if len(q)>2: nm=N.new('ShaderNodeNormalMap');L.new(q[2].outputs[0],nm.inputs[1]);L.new(nm.outputs[0],B.inputs['Normal'])
    if not glass: # Unity does not draw backs
        ge=N.new('ShaderNodeNewGeometry');tr=N.new('ShaderNodeBsdfTransparent');mx=N.new('ShaderNodeMixShader');L.new(ge.outputs['Backfacing'],mx.inputs[0]);L.new(B.outputs[0],mx.inputs[1]);L.new(tr.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],N['Material Output'].inputs[0])
    return m
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
bpy.ops.import_scene.fbx(filepath=f'{A}/{n}.fbx',colors_type='LINEAR')
MM={'p':mat('P','places'),'g':mat('G','places',True),'m':mat('M','medium'),'f':mat('F','far')}
obs=[o for o in sc.objects if o.type=='MESH'];print([(o.name,len(o.data.polygons),[u.name for u in o.data.uv_layers],[c.name for c in o.data.color_attributes]) for o in obs][:40])
lo=Vector((1e9,)*3);hi=-lo
for o in obs:
    if '_LOD' not in o.name:continue
    for c in o.bound_box:
        p=o.matrix_world@Vector(c);lo=Vector(map(min,lo,p));hi=Vector(map(max,hi,p))
c=(lo+hi)/2;R=(hi-lo).length/2
for o in obs:
    for i,s in enumerate(o.material_slots): s.material=MM['m'] if 'LOD1' in o.name else MM['f'] if 'LOD2' in o.name else MM['g'] if 'glass' in s.material.name else MM['p']
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.75,1,1);w.node_tree.nodes['Background'].inputs[1].default_value=.8
s=bpy.data.lights.new('s','SUN');s.energy=3.5;s.angle=.02;so=bpy.data.objects.new('s',s);so.rotation_euler=(.8,.15,.6);sc.collection.objects.link(so)
bpy.ops.mesh.primitive_plane_add(size=R*20,location=(c.x,c.y,lo.z-.02));g=bpy.data.materials.new('gr');g.use_nodes=True;g.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.3,.31,.28,1);bpy.context.object.data.materials.append(g)
cd=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',cd);sc.collection.objects.link(co);sc.camera=co;cd.lens=50;cd.clip_end=5000
sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=False;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_x=560;sc.render.resolution_y=420;sc.view_settings.view_transform='AgX'
v=Vector(eval(sys.argv[3]) if len(sys.argv)>3 else (.75,-1,.42)).normalized();co.location=c+v*R*float(sys.argv[4] if len(sys.argv)>4 else 2.5);co.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
for k in what:
    for o in obs:
        t=o.name;o.hide_render=not({'near':'LOD0' in t or t.startswith(('inside','part')),'medium':'LOD1' in t,'far':'LOD2' in t}[k])
    sc.render.filepath=f'/tmp/w/look/{n}_{k}.png';bpy.ops.render.render(write_still=True)
