import sys;sys.path.insert(0,'/tmp/w')
from rend import *
L=np.load('lowuv.npz');reset();s=bpy.context.scene;s.view_settings.view_transform='Standard'
m=bpy.data.materials.new('Sheru');m.use_nodes=True;nt=m.node_tree;b=nt.nodes['Principled BSDF']
def tex(f,srgb):
    im=bpy.data.images.load(f);im.colorspace_settings.name='sRGB' if srgb else 'Non-Color';t=nt.nodes.new('ShaderNodeTexImage');t.image=im;return t
from PIL import Image
for a,c in (('sheru_basecolor_starter','bc1k'),('sheru_normal','nm1k'),('orm','orm1k')):Image.open(f'out/{a}.png').convert('RGB').resize((1024,1024),Image.LANCZOS).save(f'{c}.png')
final=sys.argv[1]=='export';T=('bc1k.png','nm1k.png','orm1k.png') if final else ('out/sheru_basecolor_starter.png','out/sheru_normal.png','out/orm.png')
T=['/tmp/w/'+x for x in T]
nt.links.new(tex(T[0],1).outputs[0],b.inputs['Base Color']);nn=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(tex(T[1],0).outputs[0],nn.inputs['Color']);nt.links.new(nn.outputs[0],b.inputs['Normal']);sp=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(tex(T[2],0).outputs[0],sp.inputs[0]);nt.links.new(sp.outputs[1],b.inputs['Roughness']);nt.links.new(sp.outputs[2],b.inputs['Metallic'])
N=['Sheru_Body','Sheru_Chain','Sheru_Watch','Sheru_Glasses'];TG=[None,[3900,340,190,370],[1300,110,60,130]]
import subprocess
def obj(p,l):
    k=L['part']==p;V=L['V'][k];UV=L['uv'][k]
    if l and p==0:
        # split at UV borders so the simplifier keeps the texture seams in place
        c=np.c_[V.reshape(-1,1),np.round(UV.reshape(-1,2)*1e5)];_,fi,iv=np.unique(c,axis=0,return_index=True,return_inverse=True);iv=iv.reshape(-1)
        vp=L['P'][V.reshape(-1)[fi]].astype(np.float32);vu=UV.reshape(-1,2)[fi].astype(np.float32);vp.tofile('sp.bin');vu.tofile('su.bin');iv.astype(np.uint32).tofile('si.bin')
        print(N[p],l,subprocess.run(['node','lod.mjs',str(TG[l][p])],capture_output=True,text=True).stdout.strip())
        I=np.fromfile('so.bin',np.uint32).reshape(-1,3);UV=vu[I];key=V.reshape(-1)[fi];V=key[I];sv=np.sort(V,1);good=(sv[:,0]!=sv[:,1])&(sv[:,1]!=sv[:,2]);_,fx=np.unique(sv,axis=0,return_index=True);g2=np.zeros(len(V),bool);g2[fx]=True;good&=g2;V=V[good];UV=UV[good]
    u=np.unique(V);re=np.zeros(len(L['P']),int);re[u]=np.arange(len(u));o=mesh(L['P'][u],re[V],f'{N[p]}_LOD{l}');assert len(o.data.polygons)==len(V);o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',UV.astype(np.float32).ravel());o.data.materials.append(m)
    if l and p:
        bpy.context.view_layer.objects.active=o;d=o.modifiers.new('d','DECIMATE');d.ratio=TG[l][p]/len(o.data.polygons);d.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
    return o
O={(p,l):obj(p,l) for l in range(3) for p in range(4)}
print({l:([len(O[p,l].data.polygons) for p in range(4)],sum(len(O[p,l].data.polygons) for p in range(4))) for l in range(3)})
import bmesh
for (p,l),o in O.items():
    bm=bmesh.new();bm.from_mesh(o.data);print(o.name,'boundary',sum(e.is_boundary for e in bm.edges),'nonmanifold>2',sum(len(e.link_faces)>2 for e in bm.edges),'verts',len(bm.verts));bm.free()
if final:
    # Blender is Z up; exporters convert back to Y up
    from mathutils import Matrix
    X=Matrix.Rotation(math.radians(90),4,'X')
    for o in O.values():o.data.transform(X)
    bpy.ops.object.select_all(action='DESELECT')
    for o in O.values():o.select_set(True)
    bpy.ops.export_scene.fbx(filepath='/tmp/w/out/sheru.fbx',use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',use_tspace=True,mesh_smooth_type='FACE',path_mode='STRIP')
    for l in range(3):
        bpy.ops.object.select_all(action='DESELECT')
        for p in range(4):O[p,l].select_set(True)
        bpy.ops.export_scene.gltf(filepath=f'/tmp/w/out/sheru_lod{l}.glb',export_format='GLB',use_selection=True,export_image_format='AUTO',export_materials='EXPORT')
else:
    def vis(l,dx=0):
        for (p,q),o in O.items():o.hide_render=q!=l
    s.cycles.samples=20
    w=np.load('acc_hi.npz')
    V=[(0,(0,1,0),(0,0,1),2.06),(0,(0,1,0),(-.3,0.05,-1),2.06),(0,(.01,1.72,0),(.35,.05,1),.62),(0,(.01,1.6,0),(0,.05,1),.3),(0,(.5,1.04,.0),(1,.1,.5),.26),(1,(0,1,0),(0,0,1),2.06),(2,(0,1,0),(0,0,1),2.06),(0,(.01,1.80,0),(1,0,.12),.5)]
    for i,(l,c,v,sp_) in enumerate(V):vis(l);shot(c,v,sp_,f'/tmp/w/f{i}.png',(800,800))
    W=Image.new('RGB',(3200,1600))
    for i in range(8):W.paste(Image.open(f'/tmp/w/f{i}.png').convert('RGB'),((i%4)*800,i//4*800))
    W.save('/tmp/w/f.png')
