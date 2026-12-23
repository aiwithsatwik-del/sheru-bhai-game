"""Build from project root with Blender --background --factory-startup --python build.py -- bike_sport"""
import bpy,bmesh,sys,os,traceback,math,json,struct
from math import sin,cos,pi,radians,sqrt
from mathutils import Vector as V
from pathlib import Path
root=Path(__file__).resolve().parents[3]
name=sys.argv[sys.argv.index('--')+1]
out=root/'Art'/'Models'
renders=out/'renders'
log=Path(os.environ['TEMP'])/(name+'_build.txt')
log.write_text('Starting '+name+'\n')
def note(*args):
 with log.open('a') as f: print(*args,file=f,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
mats=[]
def material(n,metal,rough):
 m=bpy.data.materials.new(n);m.use_nodes=True
 nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
 attr=nt.nodes.new('ShaderNodeVertexColor');attr.layer_name='Finish';attr.location=(-530,280)
 nt.links.new(attr.outputs[0],p.inputs['Base Color'])
 mats.append(m)
def col(k,h):
 return (k,tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,))
S=col(0,'c8c9cb');G=col(0,'ffbd49');T=col(0,'757980');D=col(0,'353942')
B=col(1,'15161b');R=col(1,'222328');L=col(1,'303036');K=col(1,'0b0d12')
W=col(2,'192536');H=col(2,'d9f6ff');A=col(2,'ff740c');RED=col(2,'e81420')
X=(1,0,0);Y=(0,1,0);Z=(0,0,1)
groups={}
def group(n,origin=(0,0,0),parent=None):
 global verts,faces,colors,cur
 verts=[];faces=[];colors=[];cur=n
 groups[n]=(V(origin),parent,verts,faces,colors)
def mesh(v,f,c):
 i=len(verts);verts.extend(v)
 faces.extend([tuple(i+x for x in face) for face in f])
 colors.extend(c if isinstance(c,list) else [c]*len(f))
def skin(rows,c,loop=False):
 n=len(rows[0]);m=len(rows);f=[];colors=[]
 for j in range(m if loop else m-1):
  a=j*n;b=(j+1)%m*n
  for i in range(n):
   k=(i+1)%n;f.append((a+i,a+k,b+k,b+i));colors.append(c[j] if isinstance(c,list) else c)
 if not loop:
  f.extend([tuple(reversed(range(n))),tuple(range((m-1)*n,m*n))])
  colors.extend([c[0],c[-1]] if isinstance(c,list) else [c,c])
 mesh(sum(rows,[]),f,colors)
def lathe(o,axis,profile,c,n=16,loop=False):
 a=V(axis).normalized();u=a.orthogonal().normalized();v=a.cross(u)
 skin([[V(o)+a*t+(u*cos(2*pi*i/n)+v*sin(2*pi*i/n))*r for i in range(n)] for t,r in profile],c,loop)
def tube(a,b,r,c,n=8,r2=None):
 d=V(b)-V(a);lathe(a,d,[(0,r),(d.length,r if r2 is None else r2)],c,n)
def hoop(o,axis,r,w,t,c,n=24):
 lathe(o,axis,[(-t,r-w),(-t,r),(t,r),(t,r-w)],c,n,True)
def ell(o,s,c,n=10,m=5):
 skin([[(o[0]+s[0]*cos(j)*cos(i*2*pi/n),o[1]+s[1]*cos(j)*sin(i*2*pi/n),o[2]+s[2]*sin(j)) for i in range(n)] for j in [(-.5+.06+.88*k/(m-1))*pi for k in range(m)]],c)
def panel(x,pts,t,c,bevel=0):
 # tuples (y,z[,x override]); outside positive or negative X
 sign=1 if x>0 else -1
 a=sum(p[0] for p in pts)/len(pts);b=sum(p[1] for p in pts)/len(pts)
 rows=[]
 for d,k in ([(-t,1),(-t*.26,1),(0,1-bevel)] if bevel else [(-t,1),(0,1)]):
  rows.append([((x if len(p)==2 else p[2])+sign*d,a+(p[0]-a)*k,b+(p[1]-b)*k) for p in pts])
 skin(rows,c)
def loft(sections,c,power=.72,n=12):
 def q(d):return math.copysign(abs(d)**power,d)
 skin([[(x+w*q(cos(i*2*pi/n)),y,(z+h)/2+(h-z)/2*q(sin(i*2*pi/n))) for i in range(n)] for y,w,z,h,*xx in sections for x in [xx[0] if xx else 0]],c)
def detail_map(ob,slot,pixels,uvs,label,alpha=False):
 import numpy as np
 me=ob.data
 layer=me.uv_layers.new(name=label)
 for poly in me.polygons:
  if poly.material_index==slot:
   for i in poly.loop_indices:me.color_attributes['Finish'].data[i].color=(1,1,1,1)
  coords=uvs([me.vertices[i].co for i in poly.vertices],list(poly.vertices))
  for i,uv in zip(poly.loop_indices,coords):layer.data[i].uv=uv
 me.uv_layers.active_index=0
 im=bpy.data.images.new(label,pixels.shape[1],pixels.shape[0],alpha=alpha)
 im.pixels.foreach_set(np.clip(pixels.astype('float32'),0,1).ravel());im.pack()
 m=mats[slot];nt=m.node_tree;p=nt.nodes.get('Principled BSDF')
 tex=nt.nodes.new('ShaderNodeTexImage');tex.image=im;tex.location=(-460,20)
 uv=nt.nodes.new('ShaderNodeUVMap');uv.uv_map=label;uv.location=(-730,20)
 nt.links.new(uv.outputs[0],tex.inputs[0]);nt.links.new(tex.outputs[0],p.inputs['Base Color'])
 if alpha:
  nt.links.new(tex.outputs[1],p.inputs['Alpha']);m.surface_render_method='DITHERED'
def finish():
 obs={};report={};total=0
 for key,(o,parent,v,f,cs) in groups.items():
  me=bpy.data.meshes.new(key);me.from_pydata([V(p)-o for p in v],[],f)
  ob=bpy.data.objects.new(key,me);scene.collection.objects.link(ob);obs[key]=ob
  if parent:ob.parent=obs[parent]
  ob.location=o-(groups[parent][0] if parent else V((0,0,0)))
  for m in mats:me.materials.append(m)
  ca=me.color_attributes.new(name='Finish',type='FLOAT_COLOR',domain='CORNER')
  for face,(k,color) in zip(me.polygons,cs):
   face.material_index=(0 if k==2 and name!='palm' else k)
   for l in face.loop_indices:ca.data[l].color=color
  bm=bmesh.new();bm.from_mesh(me)
  bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  for face in bm.faces:face.smooth=True
  for e in bm.edges:e.smooth=e.calc_face_angle(3)<radians(44)
  bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
  for face in bm.faces:
   if face.calc_area()<1e-11:note('flat face',key,[tuple(v.co) for v in face.verts])
  bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
  tiny=sum(f.calc_area()<1e-11 for f in bm.faces)
  report[key]=dict(triangles=len(bm.faces),open_or_inconsistent_edges=bad,degenerate=tiny,pivot=list(o),parent=parent)
  total+=len(bm.faces);bm.to_mesh(me);bm.free();me.update()
  ob.select_set(True);bpy.context.view_layer.objects.active=ob
 note(total,report)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
 bpy.ops.uv.smart_project(angle_limit=radians(54),island_margin=.0015,margin_method='ADD',scale_to_bounds=False)
 bpy.ops.object.mode_set(mode='OBJECT')
 for ob in obs.values():
  me=ob.data;uv=me.uv_layers.active.data
  report[ob.name]['degenerate_uv']=sum(abs((uv[p.loop_start+1].uv-uv[p.loop_start].uv).cross(uv[p.loop_start+2].uv-uv[p.loop_start].uv))<1e-13 for p in me.polygons)
 if 'paint' in globals():paint(obs)
 for ob in obs.values():
  me=ob.data
  if name!='palm':me.materials.pop(index=2)
  else:
   me.materials.pop(index=1)
 for area in bpy.context.screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.shading.color_type='VERTEX'
   area.spaces.active.region_3d.view_distance=length*1.45
   area.spaces.active.region_3d.view_location=(0,0,height/2)
 bpy.context.view_layer.update()
 bpy.ops.export_scene.gltf(filepath=str(out/(name+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_texcoords=True,export_vertex_color='ACTIVE',export_all_vertex_colors=True)
 data=(out/(name+'.glb')).read_bytes()
 g=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
 if name=='palm':
  # Only cutout pixels are needed. Keep depth writes for overlapping fronds.
  for mat in g['materials']:
   if mat['name']=='Palm fronds':mat.update(alphaMode='MASK',alphaCutoff=.45)
  chunk=json.dumps(g,separators=(',',':')).encode()
  chunk+=b' '*((-len(chunk))%4)
  payload=data[20+struct.unpack_from('<I',data,12)[0]:]
  (out/(name+'.glb')).write_bytes(data[:8]+struct.pack('<II',20+len(chunk)+len(payload),len(chunk))+b'JSON'+chunk+payload)
 prim=[p for m in g['meshes'] for p in m['primitives']]
 stats=dict(model=name,triangles=total,limit=limit,materials=[m['name'] for m in g['materials']],objects=report,exported_triangles=sum(g['accessors'][p['indices']]['count']//3 for p in prim),uv_and_colors=all({'TEXCOORD_0','COLOR_0'}<=set(p['attributes']) for p in prim))
 (out/(name+'.json')).write_text(json.dumps(stats,indent=2))
 note(stats)
 bpy.ops.object.select_all(action='DESELECT')
 bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')),compress=True)
 render(obs)
def render(obs):
 scene.render.engine='CYCLES';scene.cycles.samples=6;scene.cycles.use_denoising=True;scene.cycles.max_bounces=3;scene.render.use_persistent_data=True
 try:
  prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
  for d in prefs.devices:d.use=d.type=='OPTIX'
  if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
 except Exception as e:note(e)
 scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True;tree=scene.world.node_tree
 env=tree.nodes.new('ShaderNodeTexEnvironment')
 env.image=bpy.data.images.load(str(Path(bpy.utils.system_resource('DATAFILES'))/'studiolights/world/studio.exr'))
 bg=tree.nodes['Background'];tree.links.new(env.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.68
 scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
 scene.render.resolution_x=1080;scene.render.resolution_y=810;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG'
 center=V((0,0,height/2))
 def aim(ob):ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
 for x,y,z,w,en in [(1,-1,1.8,1,42),(-1,1,1.2,.8,60),(-1,-1,.6,1.1,20),(.6,1,.55,.48,25)]:
  bpy.ops.object.light_add(type='AREA',location=V((x,y,z))*length)
  ob=bpy.context.object;ob.data.energy=en*length**2*.68;ob.data.shape='RECTANGLE';ob.data.size=length*w;ob.data.size_y=length*.26;aim(ob)
 bpy.ops.mesh.primitive_plane_add(size=length*330,location=(0,0,-.003))
 floor=bpy.data.materials.new('Studio only');floor.diffuse_color=(.27,.295,.335,1);bpy.context.object.data.materials.append(floor)
 bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=length*300
 pts=[o.matrix_world@v.co for o in obs.values() for v in o.data.vertices]
 for view,xyz in [('three_quarter',(1,-.73,.31)),('side',(1,0,.088)),('front',(0,-1,.035)),('back',(0,1,.035))]:
  if name in ['palm','fountain'] and view=='three_quarter':xyz=(.6,-1,.46)
  cam.location=center+V(xyz)*length*3;aim(cam);bpy.context.view_layer.update()
  mat=cam.matrix_world.inverted()
  bounds=[(min(a),max(a)) for a in zip(*(mat@p for p in pts))]
  cam.data.ortho_scale=max((bounds[0][1]-bounds[0][0]),(bounds[1][1]-bounds[1][0])*4/3)*1.14
  cam.location+=cam.rotation_euler.to_matrix()@V((sum(bounds[0])/2,sum(bounds[1])/2,0))
  scene.render.filepath=str(renders/(name+'_'+view+'.png'));bpy.ops.render.render(write_still=True);note(view)
 note('COMPLETE')
try:
 exec((Path(__file__).parent/(name+'.py')).read_text(encoding='utf-8-sig'))
 finish()
except:
 note(traceback.format_exc());raise

