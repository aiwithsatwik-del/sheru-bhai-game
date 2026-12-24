"""Broadcast field kit. Metres, +Z up, camera points along -Y."""
import bpy,math
from pathlib import Path
from mathutils import Vector,Matrix
from math import sin,cos,pi,tau
root=Path.cwd()
folder=root/'Art/Models/news'
folder.mkdir(exist_ok=True,parents=True)
docs=root/'Docs/Art/cafe_news/equipment';docs.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
palette=[('Rubber',(.012,.014,.019),.62,.05),('Body',(.042,.052,.064),.34,.44),('Trim',(.108,.13,.16),.29,.7),('Steel',(.355,.398,.47),.23,.89),('Tally',(.9,.024,.007),.28,.1),('Amber',(.93,.39,.06),.31,.47),('Lens',(.008,.026,.049),.1,.55),('Coating',(.035,.205,.204),.12,.67),('Key',(.92,.956,1.),.19,.1),('Indigo',(.033,.066,.164),.4,.15)]
mats=[]
for name,col,r,m in palette:
 mat=bpy.data.materials.new(name);mat.use_nodes=True;mat.diffuse_color=(*col,1)
 p=mat.node_tree.nodes.get('Principled BSDF');p.inputs[0].default_value=mat.diffuse_color;p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
 if name in ['Tally','Key']:
  p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=.65
 mats.append(mat)
import numpy as np
# One shared PBR sheet for all six items. Assign panels and machined trim in local coordinates.
S=1024
v,u=np.mgrid[0:256,0:256].astype('f')/255
x=2*u-1;y=2*v-1
grain=np.random.default_rng(10).normal(0,.018,x.shape)
rad=np.hypot(x,y)
g=np.zeros((S,S,3),dtype='f')
orm=np.zeros_like(g)
for i in range(16):
 j=i if i<10 else [1,2,0,6,6,1][i-10]
 label,col,r,m=palette[j]
 a=np.broadcast_to(np.array(col)**(1/2.2),(*u.shape,3)).copy()
 a+=grain[:,:,None]
 bevel=np.maximum(abs(x),abs(y))
 if i in [0,1,2,3,9,10,15]:
  a*=np.interp(bevel,[.88,.91,.94,.964,1],[1,1.14,.84,.68,.65])[:,:,None]
 if i==10:
  a[:]=[.062,.084,.119]
  a[(abs(x)<.95)&(abs(y)<.9)]=[.122,.162,.191]
  a[(abs(x)<.91)&(abs(y)<.83)]=[.04,.087,.1]
  for k in range(7):
   a[(abs(x+.72-k*.225)<.085)&(y<-.47)&(y>-.65)]=[.15,.26,.31] if k else [.98,.25,.04]
  for k in range(2):
   a[(abs(y-.32+k*.22)<.055)&(x>-.75)&(x<.46-.25*k)]=[.3,.87,.75]
   a[(abs(y-.32+k*.22)<.055)&(x>.48-.25*k)&(x<.63-.25*k)]=[.94,.75,.12]
  a[(abs(y)<.69)&(abs(x)<.76)&(np.cos(x*78)>.85)]*=.4
 if i==11:
  a*=np.where(np.cos(x*96)>.33,.58,1.04)[:,:,None]
  a[abs(y)>.8]=[.067,.071,.086]
 if i==12:
  a+=.058*(np.cos(83*x)*np.sin(83*y))[:,:,None]
 if i in [13,14]:
  a[:]=[.016,.029,.041]
  a+=np.exp(-((rad-.91)/.03)**2)[:,:,None]*[.29,.31,.34]
  a+=np.exp(-((rad-.73)/.014)**2)[:,:,None]*[.11,.125,.16]
  if i==14:
   a+=np.exp(-((x+.45)**2+(y-.35)**2)/.12)[:,:,None]*[.18,.28,.51]
   a+=np.exp(-((x-.4)**2+(y+.53)**2)/.11)[:,:,None]*[.06,.37,.28]
   a[np.hypot(x+.27,y-.35)<.083]=[.78,.92,.99]
   a[np.hypot(x+.08,y-.19)<.034]=[.67,.7,.86]
  else:
   a[(rad>.80)&(rad<.87)&(np.cos(np.arctan2(y,x)*89)>.86)]=[.47,.46,.43]
 if i==15:
  a[(np.abs(y)<.38)&(abs(x)<.79)&(np.cos(y*53)>.23)]=[.036,.047,.058]
  a[(y<-.55)&(y>-.67)&(x>-.8)&(x<-.39)]=[.86,.14,.027]
  for px in [-.82,.82]:
   for py in [-.78,.78]:
    d=np.hypot(x-px,y-py);a[d<.042]=[.48,.5,.54];a[d<.022]=[.056,.067,.08]
 sl=np.s_[(i//4)*256:(i//4+1)*256,(i%4)*256:(i%4+1)*256]
 g[sl]=np.clip(a,0,1);orm[sl]=[1,r,m]
kit=bpy.data.materials.new('Field kit');kit.use_nodes=True
tree=kit.node_tree;p=tree.nodes.get('Principled BSDF')
for key,pixels in [('orm',orm),('basecolor',g)]:
 im=bpy.data.images.new('field_'+key,width=S,height=S,alpha=False)
 im.colorspace_settings.name='Non-Color'
 im.pixels.foreach_set(np.dstack([pixels,np.ones_like(pixels[:,:,0])]).astype('f').ravel())
 im.filepath_raw=str(folder/('field_'+key+'.png'));im.file_format='PNG';im.save()
 node=tree.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(im.filepath_raw)
 if key=='orm':
  node.image.colorspace_settings.name='Non-Color'
  sep=tree.nodes.new('ShaderNodeSeparateColor')
  tree.links.new(node.outputs[0],sep.inputs[0]);tree.links.new(sep.outputs[1],p.inputs['Roughness']);tree.links.new(sep.outputs[2],p.inputs['Metallic'])
 else:tree.links.new(node.outputs[0],p.inputs[0])
 tree.nodes.active=node
 node.image.pack()
def assign(o,model):
 mat=mats.index(o.data.materials[0])
 me=o.data;uv=me.uv_layers.active
 P=np.array([p.co[:] for p in me.vertices])
 for poly in me.polygons:
  loc=o.location
  i=mat
  ids=list(poly.loop_indices);pts=P[list(poly.vertices)]
  a=np.abs(poly.normal[:]).argmax()
  if model=='shoulder_camera':
   if mat==6 and loc.x<-.07:i=10
   if mat in [6,7] and loc.y<-.3:i=13+(mat==7)
   if mat in [2,1] and loc.y<-.17 and a!=2:i=11
   if mat==1 and abs(loc.x)<.005 and abs(loc.y+.015)<.001:i=15
  if model=='interview_mic' and mat==0:i=12
  plane=pts[:,[k for k in range(3) if k!=a]]
  if len(pts)>4 or len(me.polygons)==6:
   q=(plane-plane.min(0))/np.maximum(1e-7,np.ptp(plane,axis=0))
  else:q=np.array([[0,0],[1,0],[1,1],[0,1]])[:len(ids)]
  for j,t in zip(ids,q):uv.data[j].uv=((i%4+.018+.964*t[0])*.25,(i//4+.018+.964*t[1])*.25)
 me.materials.clear();me.materials.append(kit)

parts=[]
def finish(mat):
 o=bpy.context.object;o.data.materials.append(mats[mat]);parts.append(o)
 return o
def block(loc,sz,mat=1):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=finish(mat);o.scale=sz
 return o
def rod(start,end,r,mat=1,n=8,r2=None):
 a,b=map(Vector,(start,end));d=b-a
 bpy.ops.mesh.primitive_cone_add(vertices=n,radius1=r,radius2=r2 or r,depth=d.length,location=(a+b)/2)
 o=finish(mat);o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
 for poly in o.data.polygons:poly.use_smooth=len(poly.vertices)==4
 return o
def export(name):
 bpy.ops.object.select_all(action='DESELECT')
 for o in parts:assign(o,name);o.select_set(True)
 bpy.context.view_layer.objects.active=parts[0];bpy.ops.object.join()
 o=bpy.context.object;o.name=o.data.name=name;parts.clear()
 bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
 o.data.materials.clear();o.data.materials.append(kit)
 for poly in o.data.polygons:poly.material_index=0
 o.data.calc_loop_triangles();t=len(o.data.loop_triangles)
 print('TEST',name,t,flush=True)
 assert t<=400
 bpy.ops.export_scene.gltf(filepath=str(folder/(name+'.glb')),export_format='GLB',use_selection=True,export_animations=False)
 o.hide_render=True;o.hide_set(True)
 return o
# Shoulder saddle, hot swap battery, media body, raised bridge and viewfinder.
block((0,-.015,.073),(.139,.279,.125))
block((0,.028,.013),(.13,.131,.03),0)
block((0,.153,.074),(.123,.055,.109),0)
block((0,-.047,.184),(.033,.172,.022),2)
for y in [.027,-.12]:block((0,y,.155),(.029,.026,.054))
block((0,-.138,.16),(.047,.011,.023),4)
block((.084,-.129,.122),(.069,.059,.04),2)
rod((.102,-.12,.122),(.102,-.078,.122),.017,0,8,.032)
block((-.077,-.108,.044),(.024,.071,.082),0)
block((-.073,.015,.089),(.012,.105,.059),2)
block((-.081,.016,.09),(.006,.091,.046),6)
# Six stepped lens rings with a recessed, coated front element.
def barrel(y,d,r,i,n=10,end=None):
 rod((0,-y,.085),(0,-y-d,.085),r,i,n,end)
barrel(.149,.114,.054,0,8)
barrel(.17,.031,.06,2,8)
barrel(.211,.006,.055,5,8)
barrel(.236,.028,.061,1)
barrel(.261,.057,.059,0,10,.076)
barrel(.318,.002,.065,6,12)
barrel(.32,.001,.039,7,10)
cam=export('shoulder_camera')
rod((0,0,-.091),(0,0,.108),.016,1,12,.021)
rod((0,0,-.097),(0,0,-.079),.017,0,12)
block((0,0,.097),(.078,.076,.059),4)
for s in [-1,1]:
 block((0,s*.039,.097),(.025,.003,.046),8).rotation_euler.y=.43
 block((.019,s*.039,.082),(.009,.003,.014),5)
rod((0,0,.131),(0,0,.21),.046,0,16,.049)
rod((0,0,.21),(0,0,.23),.049,0,16,.031)
rod((0,0,.122),(0,0,.136),.039,0,12,.046)
mic=export('interview_mic')
for i in range(3):
 a=i*tau/3
 def pt(r,h):return (r*cos(a),r*sin(a),h)
 rod(pt(.52,.018),pt(.09,1.36),.016,3,6)
 rod(pt(.335,.58),pt(.09,1.36),.022,1,6)
 rod(pt(.52,.018),pt(.49,.116),.029,0,6)
 rod(pt(.378,.44),pt(.0,.44),.012,1,5)
rod((0,0,.44),(0,0,1.43),.03,2,8)
rod((0,0,1.29),(0,0,1.38),.104,1,10)
block((0,0,1.423),(.146,.212,.052),0)
rod((-.067,0,1.4),(-.1,.39,1.22),.013,1,8)
tripod=export('tripod')
for a in [0,tau/3,-tau/3]:
 rod((.45*cos(a),.45*sin(a),.012),(0,0,.38),.018,1,6)
rod((0,0,.08),(0,0,2.12),.021,2)
rod((0,0,.1),(0,0,1.11),.035,1)
block((0,0,2.15),(.55,.064,.34),0)
block((0,-.034,2.15),(.505,.013,.308),8)
for m in [-1,1]:
 block((m*.32,-.079,2.15),(.157,.013,.31),1).rotation_euler.z=-m*.77
 block((0,-.079,2.367*m if m==1 else 1.933),(.53,.014,.16),1).rotation_euler.x=m*.77
lamp=export('panel_light')
rod((0,1.3,0),(0,-1.47,0),.015,2)
for y in [.02,.68,1.23]:rod((0,y,0),(0,y+.055,0),.022,0)
rod((0,-1.47,0),(0,-1.54,-.11),.018,4)
rod((0,-1.45,-.085),(0,-1.77,-.19),.079,1,12)
boom=export('sound_pole')
for x in [-.095,.095]:rod((x-.011,0,.238),(x+.011,0,.238),.221,2,16)
rod((-.09,0,.238),(.09,0,.238),.194,0,16)
for x in [-.141,.141]:
 for y in [-.17,.17]:rod((x,y,.015),(x,0,.238),.012,1,6)
rod((-.164,0,.238),(.164,0,.238),.036,4)
rod((.162,0,.238),(.162,0,.386),.017,3)
rod((.162,0,.386),(.24,0,.386),.019,0)
roll=export('cable_reel')
for i,o in enumerate([cam,mic,tripod,lamp,boom,roll]):
 o.hide_set(False);o.hide_render=False
 o.location=(i*1.16,0,0)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'field_kit.blend'),compress=True)
for o in [tripod,lamp,boom,roll]:o.hide_render=True
mic.location=(.285,-.22,-.028);mic.rotation_euler.y=-.16
def scene_setup(w,h):
 sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=7;sc.cycles.use_denoising=True
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
 sc.world=bpy.data.worlds.new('Softbox')
 sc.world.color=(.52,.51,.53)
 sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
 for loc,watts,color in [((-2,-3,4),210,(1,.83,.71)),((2,-2,2),92,(.74,.85,1)),((1,2,3),260,(1,.88,.77))]:
  bpy.ops.object.light_add(type='AREA',location=loc)
  a=bpy.context.object;a.data.energy=watts;a.data.size=2;a.data.color=color;a.rotation_euler=(Vector((0,0,.96))-a.location).to_track_quat('-Z','Y').to_euler()
 bpy.ops.object.camera_add()
 sc.camera=bpy.context.object;sc.camera.data.type='ORTHO'
 return sc
def render(sc,loc,focus,width,path):
 cam=sc.camera;cam.location=loc;cam.rotation_euler=(Vector(focus)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=width
 sc.render.filepath=str(path)
 bpy.ops.render.render(write_still=True)

sc=scene_setup(840,548);sc.cycles.samples=12
render(sc,(-1.45,-2.14,.85),(.066,-.079,.07),.83,docs/'camera.png')
