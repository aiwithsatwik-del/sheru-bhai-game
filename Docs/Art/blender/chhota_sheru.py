"""Chhota Sheru, 1.15 m. Concept pixels converted to metres at the start of each section."""
import bpy,bmesh,json,math,sys,os,traceback,runpy,contextlib
from pathlib import Path
from math import sin,cos,pi,sqrt
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])
name='chhota_sheru';out=root/'Art/Models';renders=out/'renders'
length=1.15;height=1.15;file=tmp/'cub.log';file.write_text('')
def note(*a):
 with file.open('a') as fp:print(*a,file=fp)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Festival ivory');mat.use_nodes=True
meshdata={};colors=[]
def coord(x,y,z):return V((x,y,990-z))/850.4347826087
def relax(block):
 # Bounded conformal relaxation. Rotate local derivative toward a similarity
 # and redistribute the correction by triangle area. Preserve atlas gutters.
 import numpy as np
 if not block:return
 uv=np.asarray([c[1] for c in block],float)
 coords,ids=np.unique(uv.reshape(-1,2),axis=0,return_inverse=True)
 ids=ids.reshape(-1,3)
 p=np.asarray([c[2] for c in block])*850.4347826087
 X,Y=p[:,1]-p[:,0],p[:,2]-p[:,0]
 l=np.linalg.norm(X,axis=1);A=np.linalg.norm(np.cross(X,Y),axis=1)
 M=np.zeros((len(p),2,2));M[:,0,0]=l;M[:,1,0]=(X*Y).sum(1)/l;M[:,1,1]=A/l
 B=np.linalg.inv(M)@np.array([[-1,1,0],[-1,0,1]])
 J=B@uv;area=np.linalg.det(J)
 sign=np.sign(area);goal=np.sqrt(abs(area))
 original=coords.copy();lo=coords.min(0);hi=coords.max(0)
 BT=B.transpose(0,2,1)*A[:,None,None]
 weight=np.bincount(ids.ravel(),weights=(BT*B.transpose(0,2,1)).sum(2).ravel())[:,None]
 def update():
  J=B@coords[ids];u=J[:,0,0]+J[:,1,1]*sign;v=J[:,0,1]-J[:,1,0]*sign
  length=np.maximum(np.hypot(u,v),1e-8);f=np.clip(.5*length,.74*goal,1.32*goal)/length
  R=np.stack([u,v,-v*sign,u*sign],1).reshape(-1,2,2)*f[:,None,None]
  val=(BT@(R-J)).reshape(-1,2)
  delta=np.stack([np.bincount(ids.ravel(),weights=c) for c in val.T],axis=1)/weight
  return delta
 for j in range(230):
  delta=update()+(original-coords)*.0008
  cand=np.clip(coords+.67*delta,lo,hi)
  bad=(np.linalg.det(B@cand[ids])*sign<.08*abs(area))
  for k in range(8):
   if not bad.any():break
   hit=ids[bad].ravel();cand[hit]=coords[hit];bad=(np.linalg.det(B@cand[ids])*sign<.08*abs(area))
  if not bad.any():coords=cand
 for c,tri in zip(block,coords[ids]):
  c[1][:]=(.72*tri+.28*np.array(c[1])).tolist()

def part(tag,rect,rows,n=16,axis=None,group='Chhota_Sheru',detail=None,flat=.82):
 # Ring sections (horizontal centre, depth, vertical position, transverse and sagittal radii).
 verts,faces,coords=meshdata.setdefault(group,([],[],[]))
 start=len(colors)
 corners=[];arc=[0];width=[];origin=len(verts)
 for j,(x,y,z,a,b) in enumerate(rows):
  center=coord(x,y,z)
  right=V((1,0,0));depth=V((0,1,0))
  if axis=='coin':
   right=V((1,0,0));depth=V((0,0,1))
  elif axis=='chain':
   direction=(coord(*rows[min(j+1,len(rows)-1)][:3])-coord(*rows[max(0,j-1)][:3])).normalized()
   depth=V((0,1,0)).cross(direction).normalized();right=direction.cross(depth).normalized()
  elif axis:
   direction=(coord(*rows[min(j+1,len(rows)-1)][:3])-coord(*rows[max(0,j-1)][:3])).normalized()
   if axis=='arm':right=V((-direction.z,0,direction.x)).normalized();depth=right.cross(direction)
   else:depth=direction.cross(right)*-1
  ring=[]
  for i in range(n):
   phi=i*2*pi/n
   if tag=='head':phi+=.23*sin(phi)
   if axis=='arm':phi+=pi/2*(1 if x<0 else -1)
   r=right*a*sin(phi)+depth*b*cos(phi)
   if detail:r=detail(r,phi,j,z)
   ring.append(center+r/850.4347826087)
  if j:arc.append(arc[-1]+sum((v-w).length for v,w in zip(corners[-1],ring))/n)
  width.append(sum((ring[i]-ring[i-1]).length for i in range(n)))
  corners.append(ring);verts.extend(ring)
 x,y,w,h=rect
 layer=0
 def uv(i,j):
  f=width[j]/max(width);fac=flat+(1-flat)*f
  t=arc[j]/arc[-1]
  if tag=='chain':return x+w*(.03+.94*t),y+h*(i/n)
  if tag=='coin':return x+w*(i/n),y+h*(.15+.7*t)
  if tag=='tail':return x+w*(.03+.94*t),y+h*(.5+(.72+.28*f)*(i/n-.5))
  if tag=='hand':return x+w*(.5+fac*(i/n-.5)),y+h*(.1+.8*t)
  if tag=='coat':fac=.68+.32*f-.22*max(0,1-t*6.5)
  if tag=='head':
   a=3;b=len(rows)-7
   if layer<a:return x+167+322*(.78+.22*f)*(i/n-.5),y+14+82*arc[j]/arc[a]
   if layer>=b:return x+506+318*(.64+.36*f)*(i/n-.5),y+90*(arc[j]-arc[b])/(arc[-1]-arc[b])
   return x+w*(.5+(.81+.19*f)*(i/n-.5)),y+108+202*(arc[j]-arc[a])/(arc[b]-arc[a])
  return (x+w*(.5+fac*(i/n-.5)),y+h*(.05+.9*t))
 def tri(a,b,c):
  nonlocal layer
  layer=a[1];face=[];chart=[]
  for i,j in (a,b,c):
   v=origin+j*n+i%n
   face.append(v);chart.append(uv(i,j))
  faces.append(face);coords.append(chart);colors.append([tag,chart,[list(verts[v]) for v in face]])
 for j in range(len(rows)-1):
  for i in range(n):
   tri((i,j),(i+1,j),(i+1,j+1));tri((i,j),(i+1,j+1),(i,j+1))
 if tag in ('coat','shoe','sleeve','head','hand','ear','finger','leg','jacket','tuft'):
  # Hold boundary rings of capped ends and adapt the wrap to the local curvature.
  relax(colors[start:])
 # End faces project to adjacent fans, retaining the same chart at the seam.
 for j,d in [(0,-1),(len(rows)-1,1)]:
  if tag=='coat' and d>0:continue
  pt=sum(corners[j],V((0,0,0)))/n
  v=len(verts);verts.append(pt)
  for i in range(n):
   face=[v,origin+j*n+i,origin+j*n+(i+1)%n]
   u0=uv(i,j);u1=uv(i+1,j)
   chart=[((u0[0]+u1[0])*.5,y+(0 if d<0 else h)),u0,u1]
   if tag in ('tail','chain'):
    chart[0]=(x+(0 if d<0 else w),(u0[1]+u1[1])*.5)
   if tag=='hand':chart[0]=((u0[0]+u1[0])*.5,y+h*(.02 if d<0 else .98))
   cap=None
   if tag=='jacket' and d>0:cap=(454,953,.54)
   if tag=='shoe' and d>0:cap=(628 if rows[0][0]>0 else 742,851,.66)
   if tag=='coin':cap=(956,170,1.69) if d>0 else (949,275,1.22)
   if tag in ('coat','shoe','sleeve','head','hand','ear','finger','leg','jacket','tuft'):
    edge=start+(0 if d<0 else (len(rows)-2)*n*2)+2*i
    u0,u1=colors[edge][1][:2] if d<0 else colors[edge+1][1][2:0:-1]
    chart=[((u0[0]+u1[0])*.5,y+(0 if d<0 else h)),u0,u1]
   if tag=='head' and d>0:chart[0]=(chart[0][0],y+99)
   if cap:
    X,Y,S=cap
    chart=[(X+(verts[m]-pt).x*850.4347826087*S,Y+(verts[m]-pt)[2 if tag=='coin' else 1]*850.4347826087*S) for m in face]
   faces.append(face);coords.append(chart);colors.append([tag,chart,[list(verts[m]) for m in face]])
def sculpt():
 def face(r,p,j,z):
  f=max(0,-cos(p));u=abs(r.x)
  def bell(center,w):return math.exp(-((z-center)/w)**2)
  r.y-=f**7*(43*bell(212,29)+24*bell(253,29)+9*bell(134,15))
  r.y+=f**3*12*bell(167,16)*math.exp(-((u-50)/21)**2)
  r.y-=11*bell(201,11)*f**16
  r.x*=1+.049*bell(229,32)*sin(z*.26)*max(0,1-abs(cos(p))*2.1)
  return r
 part('head',(6,5,667,311),[(0,y,z,a,b) for z,y,a,b in [
 (30,4,29,29),(39,3,62,63),(56,3,88,84),(79,6,110,105),(94,7,120,115),
 (112,6,126,120),(126,6,129,121),(136,5,129,122),(144,4,128,122),
 *[(z,1,127,120) for z in range(149,189,5)],(191,0,129,118),(198,0,131,115),
 (205,-1,132,113),*[(z,-2,132-(z-209)*.24,111-(z-209)*.33) for z in range(209,250,5)],
 (254,-5,110,94),(264,-8,92,83),(273,-12,74,73),(283,-7,56,56),(292,0,49,51),(313,0,48,49),(334,0,49,47)]],78,detail=face)
 def coat(r,p,j,z):
  u=abs(r.x)
  if cos(p)<0:
   split=27+.101*(z-300)
   r.y+=9*min(1,max(0,(split+3-u)*.12))
   r.y-=3*math.exp(-((u-split-3)/5)**2)
   if z>570:r.z+=max(0,1-u/90)*10
  return r
 part('jacket',(6,326,546,245),[(0,y,z,a,b) for z,y,a,b in [
 (282,0,53,52),(287,0,57,53),(300,0,58,55),(308,0,65,58),(320,0,99,69),
 (329,-1,113,74),(345,-1,115,77),(361,-2,112,79),(392,-4,107,81),
 (421,-7,104,84),(464,-9,108,94),(488,-9,112,98),(512,-9,117,101),
 (536,-7,120,103),(569,-4,128,103),(587,-2,133,101),(600,-1,135,100),(607,-1,134,98)]],44,detail=coat,flat=.6)
 for ix,s in enumerate((-1,1)):
  def mir(rows):return [(s*x,y,z,a,b) for x,y,z,a,b in rows]
  def folds(r,p,j,z):
   if 691<z<755 or z>840:
    r.z+=3.5*sin(2*p+.046*z)+2.4*cos(p)
    r.x*=1+.032*sin(4*p+.073*z)
   return r
  part('leg',(564+232*ix,328,218,328),mir([(48,0,565,49,69),(52,0,589,54,72),(59,1,613,59,70),
  (66,4,656,61,66),(75,3,690,56,60),(79,0,710,54,56),(80,-2,720,55,57),
  (82,-2,728,51,54),(84,0,736,53,58),(87,4,751,52,54),(92,8,790,47,52),
  (99,9,835,42,45),(102,8,850,41,43),(104,5,864,44,47),(105,4,874,40,44),(106,3,882,43,48),
  (107,2,897,42,48),(107,2,905,41,46)]),18,detail=folds)
  part('shoe',(564+230*ix,668,219,112),mir([(107,0,875,33,39),(107,-3,889,37,48),(110,-8,915,41,51),
  (114,-23,931,43,70),(122,-37,946,46,88),(131,-42,957,48,96),(134,-43,968,48,97),
  (134,-43,976,49,98),(134,-43,985,49,97),(134,-43,990,46,95)]),20,flat=.58)
  part('ear',(344+109*ix,584,98,137),mir([(133,1,66,8,8),(136,0,74,22,17),(139,-4,86,29,23),(140,-6,105,32,27),(139,-5,130,33,25),(134,-3,155,30,22),(128,-1,177,20,15),(117,0,190,9,8)]),16)
  part('sleeve',(6+168*ix,584,156,212),mir([(90,0,343,16,20),(99,0,345,25,27),(108,0,350,33,35),(119,0,362,38,39),
  (131,0,380,39,41),(147,0,409,40,42),(156,-1,421,39,40),(163,-2,430,40,42),(169,-3,438,38,40),(175,-4,447,40,42),
  (187,-6,469,39,39),(200,-10,490,38,40),(211,-12,505,38,40),(216,-13,514,37,38),(218,-13,519,34,37)]),18,'arm')
  part('hand',(344+109*ix,734,98,105),mir([(213,-13,507,25,27),(222,-15,527,25,25),(231,-17,547,25,31),(239,-18,562,24,38),(243,-20,578,22,41),(245,-22,589,19,40),(245,-22,596,15,36)]),16,'arm')
  for k in range(5):
   rows=[]
   for u in [0,.16,.3,.395,.45,.52,.65,.71,.78,.86,.93,.985,1]:
    if k==0:x=225-26*u+5*u*u;y=-37-30*u;z=544+61*u;a=16*(1-.32*u-.37*u**10)
    else:
     d=k-2.5;x=241+d*(2.6+5*u)+23*u-12*u*u;y=-22+d*(18+6*u)-5*u
     z=576+u*[0,65,76,71,55][k];a=10.6*(1+.046*cos(5*u*pi)-.18*u-.49*u**11)
    rows.append((x,y,z,a,a*.96))
   part('finger',(6+66*k,808+108*ix,55,97),mir(rows),8,'arm')
 # A swept blond crest, one thick shape with tapering locks.
 for i,(dx,dy,dz,sz) in enumerate([(0,-54,0,1),(-62,-48,25,.74),(59,-35,22,.82)]):
  rows=[(dx+u*sz+(.12*(71-z) if i==0 else 0),dy+v*sz,dz+z*sz,a*sz,b*sz) for u,v,z,a,b in [
   (28,-3,12,3,3),(20,-1,18,17,12),(15,0,25,32,23),(3,0,37,51,43),
   (-6,-1,52,63,55),(-13,-3,71,63,57),(-19,-8,89,48,42),(-24,-20,103,28,26),(-32,-37,117,5,5)]]
  part('tuft',(686,8+i*105,214,94),rows,20,flat=.44)
 part('tail',(569,927,323,90),[(x,y,z,a,a) for x,y,z,a in [(0,73,556,16),(0,97,602,15),(3,105,646,13),(7,116,694,12),(18,135,740,12),(30,165,779,14),(36,185,800,21),(45,204,821,29),(53,221,846,30),(56,232,861,21),(55,233,875,7)]],14,'tail',group='Tail')
 part('chain',(344,854,204,33),[(x,-65-32*(1-abs(x)/58),325+74*(1-abs(x)/58),3.6,3.6) for x in range(-56,57,7)],8,'chain',group='Chain')
 part('coin',(799,799,212,59),[(0,-97,405,20,20),(0,-102,405,25,25),(0,-108,405,25,25),(0,-111,405,22,22)],28,'coin',group='Pendant')
def build():
 sculpt();obs={}
 for key,(vs,fs,coords) in meshdata.items():
  m=bpy.data.meshes.new(key);m.from_pydata(vs,[],fs);ob=bpy.data.objects.new(key,m);scene.collection.objects.link(ob);obs[key]=ob
  uv=m.uv_layers.new(name='UVMap')
  for f,chart in zip(m.polygons,coords):
   for li,(x,y) in zip(f.loop_indices,chart):uv.data[li].uv=(x/1024,1-y/1024)
  bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
  assert not any(not e.is_manifold for e in bm.edges)
  for p in bm.faces:p.smooth=True
  for e in bm.edges:
   if e.calc_face_angle(0)>1.18:e.smooth=False;e.seam=True
  bm.to_mesh(m);bm.free();m.update();m.materials.append(mat)
  ob.select_set(True);bpy.context.view_layer.objects.active=ob
 note('triangles',sum(len(ob.data.polygons) for ob in obs.values()))
 return obs
try:
 obs=build()
 if 'painted' not in sys.argv:
  (tmp/'chhota_sheru_chart.json').write_text(json.dumps(colors))
  path=tmp/'chhota_sheru_check.glb'
  bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True)
  src=Path(__file__).with_name('audit_uv.py').read_text(encoding='utf-8-sig')
  src=src.replace("str(root/'Tools/check_uv.py')","str(Path(os.environ.get('SHERU_SYNC',root))/'Tools/check_uv.py')")
  exec(src.split('with (tmp/')[0].replace("name.startswith('gorilla')","True"))
  with file.open('a') as fp,contextlib.redirect_stdout(fp):
   check('chhota_sheru',path,1024,40)
 else:
  nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
  def tex(key):
   t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(root/'Art/Textures/chhota_sheru'/('chhota_sheru_'+key+'.png')))
   if key!='basecolor':t.image.colorspace_settings.name='Non-Color'
   t.image.pack();t.image.filepath_raw="//../Textures/chhota_sheru/chhota_sheru_"+key+".png"
   return t.outputs[0]
  nt.links.new(tex('basecolor'),p.inputs['Base Color'])
  n=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(tex('normal'),n.inputs[1]);nt.links.new(n.outputs[0],p.inputs['Normal'])
  sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(tex('orm'),sep.inputs[0]);nt.links.new(sep.outputs[1],p.inputs['Roughness']);nt.links.new(sep.outputs[2],p.inputs['Metallic'])
  bpy.ops.export_scene.gltf(filepath=str(out/'chhota_sheru.glb'),export_format='GLB',use_selection=True)
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(out/'chhota_sheru.blend'),compress=True)
  code=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
  exec('def render(obs):'+code.split('def render(obs):')[1].split('\ntry:\n exec(')[0])
  scene.view_settings.exposure=-.68
  render(obs)
except BaseException:note(traceback.format_exc())
