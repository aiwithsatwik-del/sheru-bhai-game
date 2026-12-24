"""Sherini. Measurements are in the 724-high design plate coordinate system.
UV regions are assigned by garment piece before triangulation. No rig edits.
"""
import bpy,bmesh,json,math,sys,os,traceback,runpy,contextlib
from pathlib import Path
from math import sin,cos,pi,sqrt
from mathutils import Vector as V
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])
name='sherini';out=root/'Art/Models';renders=out/'renders'
length=1.89;height=1.89;file=tmp/'queen.log';file.write_text('')
def note(*a):
 with file.open('a') as fp:print(*a,file=fp)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Emerald lotus');mat.use_nodes=True
meshdata={};colors=[]
def coord(x,y,z):return V((x,y,718-z))/376
def relax(block):
 # Bounded conformal relaxation. Rotate local derivative toward a similarity
 # and redistribute the correction by triangle area. Preserve atlas gutters.
 import numpy as np
 if not block:return
 uv=np.asarray([c[1] for c in block],float)
 coords,ids=np.unique(uv.reshape(-1,2),axis=0,return_inverse=True)
 ids=ids.reshape(-1,3)
 p=np.asarray([c[2] for c in block])*376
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

def part(tag,rect,rows,n=16,axis=None,group='Sherini',detail=None,flat=.82):
 # Ring sections (horizontal centre, depth, vertical position, transverse and sagittal radii).
 verts,faces,coords=meshdata.setdefault(group,([],[],[]))
 start=len(colors)
 corners=[];arc=[0];width=[];origin=len(verts)
 for j,(x,y,z,a,b) in enumerate(rows):
  center=coord(x,y,z)
  right=V((1,0,0));depth=V((0,1,0))
  if axis:
   direction=(coord(*rows[min(j+1,len(rows)-1)][:3])-coord(*rows[max(0,j-1)][:3])).normalized()
   if axis=='arm':right=V((-direction.z,0,direction.x)).normalized();depth=right.cross(direction)
   else:depth=direction.cross(right)*-1
  ring=[]
  for i in range(n):
   phi=i*2*pi/n
   if axis=='arm':phi+=pi/2*(1 if x<0 else -1)
   r=right*a*sin(phi)+depth*b*cos(phi)
   if detail:r=detail(r,phi,j,z)
   ring.append(center+r/376)
  if j:arc.append(arc[-1]+sum((v-w).length for v,w in zip(corners[-1],ring))/n)
  width.append(sum((ring[i]-ring[i-1]).length for i in range(n)))
  corners.append(ring);verts.extend(ring)
 x,y,w,h=rect
 def uv(i,j):
  f=width[j]/max(width);fac=flat+(1-flat)*f
  t=arc[j]/arc[-1]
  if tag=='tail':return x+w*(.03+.94*t),y+h*(.5+(.36+.64*f)*(i/n-.5))
  if tag=='hand':return x+w*(.5+fac*(i/n-.5)),y+h*(.1+.8*t)
  if tag=='coat':fac=.68+.32*f-.22*max(0,1-t*6.5)
  if tag=='head':fac=.79+.21*f
  return (x+w*(.5+fac*(i/n-.5)),y+h*(.05+.9*t))
 def tri(a,b,c):
  face=[];chart=[]
  for i,j in (a,b,c):
   v=origin+j*n+i%n
   face.append(v);chart.append(uv(i,j))
  faces.append(face);coords.append(chart);colors.append([tag,chart,[list(verts[v]) for v in face]])
 for j in range(len(rows)-1):
  for i in range(n):
   tri((i,j),(i+1,j),(i+1,j+1));tri((i,j),(i+1,j+1),(i,j+1))
 if tag in ('coat','shoe','sleeve','head','hand','ear','finger','leg'):
  # Hold boundary rings of capped ends and adapt the wrap to the local curvature.
  relax(colors[start:])
 # The fronts share one vertex at the waist and separate into two bound edges below it.
 if tag=='coat':
  top=12;last=len(rows)-1;slit={top:origin+top*n+n//2}
  for j in range(top+1,last+1):
   ix=origin+j*n+n//2
   shift=(rows[j][2]-266)*.148/376
   verts[ix].x=shift;other=verts[ix].copy();other.x=-shift
   slit[j]=len(verts);verts.append(other)
   for k in range((j-1)*2*n,min((j+1)*2*n,(len(rows)-1)*2*n)):
    if k%(2*n)>=n:
     ids=faces[len(faces)-(len(rows)-1)*2*n+k]
     for q,m in enumerate(ids):
      if m==ix:ids[q]=slit[j]
  for a,tri in zip(colors[start:],faces[-(len(colors)-start):]):a[2]=[list(verts[v]) for v in tri]
  def emit(ids,uvs,label):
   faces.append(ids);coords.append(uvs);colors.append([label,uvs,[list(verts[m]) for m in ids]])
  def sq(ids,xy,label):
   for tri in ((0,1,2),(0,2,3)):emit([ids[k] for k in tri],[xy[k] for k in tri],label)
  outer={};inside={};panel={}
  for j in range(top,last+1):
   for k in range(n+1):
    index=slit[j] if k==0 else origin+j*n+(k+n//2)%n
    outer[j,k]=index
    if index not in inside:
     v=verts[index].copy();v.x*=.96;v.y*=.948
     inside[index]=len(verts);verts.append(v)
    panel[j,k]=(389+177*k/n,899+78*(rows[j][2]-266)/231)
  for j in range(top,last):
   for k in range(n):
    ring=[(j,k),(j,k+1),(j+1,k+1),(j+1,k)]
    sq([inside[outer[u]] for u in ring],[panel[u] for u in ring],'lining')
  center=len(verts);verts.append(coord(0,0,266))
  for k in range(n):
   tri=[center,inside[outer[top,k]],inside[outer[top,k+1]]]
   emit(tri,[(613+v.x*230,964+v.y*230) for v in (verts[i] for i in tri)],'lining')
  path=[outer[j,0] for j in range(top,last)]+[outer[last,k] for k in range(n+1)]+[outer[j,n] for j in range(last-1,top-1,-1)]
  dist=[0]
  for u,v in zip(path,path[1:]):dist.append(dist[-1]+(verts[u]-verts[v]).length)
  for k,(u,v) in enumerate(zip(path,path[1:])):
   a,b=[391+409*dist[i]/dist[-1] for i in (k,k+1)]
   sq([u,v,inside[v],inside[u]],[(a,1004),(b,1004),(b,1007),(a,1007)],'binding')
 # End faces project to adjacent fans, retaining the same chart at the seam.
 for j,d in [(0,-1),(len(rows)-1,1)]:
  if tag=='coat' and d>0:continue
  pt=sum(corners[j],V((0,0,0)))/n
  v=len(verts);verts.append(pt)
  for i in range(n):
   face=[v,origin+j*n+i,origin+j*n+(i+1)%n]
   u0=uv(i,j);u1=uv(i+1,j)
   chart=[((u0[0]+u1[0])*.5,y+(0 if d<0 else h)),u0,u1]
   if tag=='tail':
    chart[0]=(x+(0 if d<0 else w),(u0[1]+u1[1])*.5)
   if tag=='hand':chart[0]=((u0[0]+u1[0])*.5,y+h*(.02 if d<0 else .98))
   cap=None
   if tag=='coat':cap=(648,912,.62)
   if tag=='shoe':cap=(850+(105 if rows[0][0]>0 else 0),857,1.42) if d>0 else (700+55*(rows[0][0]>0),954,1.)
   if tag=='sleeve' and d<0:cap=(947 if rows[0][0]>0 else 848,987,1.3)
   if tag in ('coat','shoe','sleeve','head','hand','ear','finger','leg'):
    edge=start+(0 if d<0 else (len(rows)-2)*n*2)+2*i
    u0,u1=colors[edge][1][:2] if d<0 else colors[edge+1][1][2:0:-1]
    chart=[((u0[0]+u1[0])*.5,y+(0 if d<0 else h)),u0,u1]
   if cap:
    X,Y,S=cap
    chart=[(X+(verts[m]-pt).x*376*S,Y+(verts[m]-pt).y*376*S) for m in face]
   faces.append(face);coords.append(chart);colors.append([tag,chart,[list(verts[m]) for m in face]])
def sculpt():
 def tailoring(r,p,j,z):
  if z>278:
   flare=(z-278)/219
   if abs(p-pi)<1.5:
    angle=(.31*flare)*(1-abs(p-pi)/1.5)
    q=p+(angle if p>=pi else -angle)
    r.x=r.x*sin(q)/sin(p) if abs(p-pi)>.01 else 0
    r.y=r.y*cos(q)/cos(p)
   r.y-=2.4*max(0,-cos(p))**6*flare
   r.z+=flare*(7*cos(4*p)+3*cos(8*p))
   r.x*=1+.018*flare*sin(9*p)
  if z<230:r.y-=max(0,-cos(p))**3*max(0,1-abs(z-181)/46)*6
  return r
 def face(r,p,j,z):
  muzzle=math.exp(-((z-80)/17)**2)*max(0,-cos(p))**8
  r.y-=muzzle*19
  r.y+=math.exp(-((z-54)/5)**2)*math.exp(-((abs(r.x)-22)/10)**2)*max(0,-cos(p))*5.5
  r.y-=math.exp(-((z-47)/5)**2)*max(0,-cos(p))**2*3
  r.x*=1+.025*cos(8*p)*max(0,(52-z)/40)
  return r
 part('coat',(7,7,510,418),[(0,0,z,a,b) for z,a,b in [(100,30,29),(107,31,30),(124,32,31),(134,49,37),(142,72,41),(150,76,43),(160,74,45),(181,67,47),(198,61,45),(224,50,39),(248,44,37),(257,44,37),(266,45,38),(285,55,43),(313,71,52),(335,79,56),(361,85,58),(406,94,63),(451,105,69),(487,115,74),(493,116,75),(497,114,73)]],32,detail=tailoring,flat=.68)
 part('head',(529,7,488,238),[(0,y,z,a,b) for z,y,a,b in [(9,3,7,9),(12,3,22,23),(17,3,33,32),(24,3,40,41),(31,2,44,45),(40,0,45,48),(46,0,44,49),(51,-1,43,48),(55,-1,42,47),(58,-2,42,47),(62,-2,43,47),(66,-4,45,45),(72,-6,46,43),(77,-7,44,42),(82,-7,42,40),(87,-8,39,38),(92,-10,36,34),(97,-11,33,32),(102,-11,30,29),(108,-10,23,22),(112,-8,16,15)]],36,detail=face,flat=.35)
 for ix,s in enumerate((-1,1)):
  def mirror(rows):return [(s*x,y,z,a,b) for x,y,z,a,b in rows]
  part('ear',(529+ix*91,256,81,78),mirror([(39,0,17,5,4),(40,0,20,10,7),(40,0,28,14,9),(40,0,35,13,9),(39,0,44,10,7),(38,0,51,7,5)]),14)
  part('jewel',(716+ix*54,256,44,78),mirror([(39,-13,61,2,2),(45,-15,73,2,2),(46,-15,80,4,4),(46,-15,87,4,4),(46,-15,91,1,1)]),10,group='Earring_'+('L' if s==1 else 'R'))
  part('sleeve',(384+ix*198,437,187,248),mirror([(53,0,151,13,14),(61,0,154,19,21),(69,0,159,22,24),(75,0,166,24,25),(81,0,177,24,24),(96,0,206,23,23),(106,0,224,22,22),(112,0,233,22,21),(116,-1,241,22,22),(121,-3,249,22,21),(132,-6,266,22,21),(144,-9,288,21,20),(151,-11,302,20,20),(156,-12,316,19,19),(158,-12,321,19,19)]),16,'arm')
  def folds(r,p,j,z):
   r.y-=max(0,-cos(p))**3*4*math.exp(-((z-516)/17)**2)
   if 490<z<565 or z>625:
    r.z+=2.55*sin(2*p+.068*z)+1.5*cos(p+.4)
    r.x*=1+.028*sin(3*p+.12*z)
   return r
  part('leg',(7+ix*188,438,176,387),mirror([(20,0,263,20,28),(22,-1,277,22,32),(26,-1,309,26,37),(29,0,330,29,39),(32,0,349,32,39),(43,1,386,33,35),(52,2,427,34,37),(59,1,472,34,35),(62,0,489,33,34),(64,0,499,32,32),(66,0,510,32,32),(68,0,518,32,31),(69,1,524,30,29),(71,2,529,32,33),(72,2,536,30,30),(74,3,541,30,31),(78,7,561,29,30),(85,10,593,27,27),(93,8,634,25,25),(95,8,645,26,26),(96,7,652,24,24),(96,7,657,26,26),(97,6,665,25,25),(98,5,673,27,28),(99,4,680,28,29),(99,4,683,28,29),(99,4,685,26,27)]),18,detail=folds)
  part('shoe',(783,437+ix*159,233,130),mirror([(99,5,666,19,20),(99,2,673,22,24),(99,-1,684,24,27),(99,-8,694,24,37),(100,-20,700,25,50),(100,-22,708,26,54),(100,-22,713,26,54),(100,-22,718,25,53)]),18)
  part('hand',(822+ix*102,257,92,109),mirror([(158,-12,315,13,14),(161,-13,325,13,15),(165,-14,335,13,18),(168,-15,344,13,21),(171,-16,352,12,22),(173,-17,360,11,22),(174,-18,365,10,21),(175,-18,369,8,18)]),16,'arm')
  for k in range(5):
   rows=[]
   for u in (0,.13,.24,.37,.43,.50,.63,.71,.78,.86,.94,.98,1):
    if k:
     length=[0,39,43,40,34][k];d=(k-2.5)
     x=172+d*1.25+10*u-6*u*u
     y=-18+d*(10.2+3.1*u)-1.5*u
     z=356+length*u+(1 if k==4 else 0)
     a=(5.95-.21*abs(d))*(1-.23*u+.065*cos(u*pi*5)-.48*u**10)
    else:
     x=164-11*u+6*u*u;y=-26-19*u;z=337+34*u
     a=8.75*(1-.36*u+.05*cos(u*pi*4)-.43*u**9)
    rows.append((x,y,z,a,a*.95))
   part('finger',(389+k*77,698+ix*98,67,88),mirror(rows),8,'arm')
 part('tail',(8,848,365,128),[(0,41,341,11,11),(0,72,357,11,11),(0,97,382,10,10),(0,118,423,9,9),(0,135,475,9,9),(0,149,528,8,8),(0,155,552,10,10),(0,162,574,20,19),(0,175,589,20,17),(0,192,608,13,13),(0,209,626,3,3)],12,'tail')
 part('buckle',(530,346,116,74),[(0,-39,z,a,a*.47) for z,a in [(245,3),(248,9),(253,12),(260,13),(267,12),(272,8),(274,3)]],14,group='Lotus_clasp')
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
  (tmp/'sherini_chart.json').write_text(json.dumps(colors))
  path=tmp/'sherini_check.glb'
  bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True)
  src=Path(__file__).with_name('audit_uv.py').read_text(encoding='utf-8-sig')
  src=src.replace("str(root/'Tools/check_uv.py')","str(Path(os.environ.get('SHERU_SYNC',root))/'Tools/check_uv.py')")
  exec(src.split('with (tmp/')[0].replace("name.startswith('gorilla')","True"))
  with file.open('a') as fp,contextlib.redirect_stdout(fp):
   check('sherini',path,1024,40)
 else:
  nt=mat.node_tree;p=nt.nodes.get('Principled BSDF')
  def tex(key):
   t=nt.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(root/'Art/Textures/sherini'/('sherini_'+key+'.png')))
   if key!='basecolor':t.image.colorspace_settings.name='Non-Color'
   t.image.pack();t.image.filepath_raw="//../Textures/sherini/sherini_"+key+".png"
   return t.outputs[0]
  nt.links.new(tex('basecolor'),p.inputs['Base Color'])
  n=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(tex('normal'),n.inputs[1]);nt.links.new(n.outputs[0],p.inputs['Normal'])
  sep=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(tex('orm'),sep.inputs[0]);nt.links.new(sep.outputs[1],p.inputs['Roughness']);nt.links.new(sep.outputs[2],p.inputs['Metallic'])
  bpy.ops.export_scene.gltf(filepath=str(out/'sherini.glb'),export_format='GLB',use_selection=True)
  bpy.context.preferences.filepaths.save_version=0
  bpy.ops.wm.save_as_mainfile(filepath=str(out/'sherini.blend'),compress=True)
  code=Path(__file__).with_name('build.py').read_text(encoding='utf-8-sig')
  exec('def render(obs):'+code.split('def render(obs):')[1].split('\ntry:\n exec(')[0])
  render(obs)
except BaseException:note(traceback.format_exc())
