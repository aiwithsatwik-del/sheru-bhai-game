"""Coast news van. Run in Blender from the repository root. Dimensions in metres."""
import bpy, bmesh, math, json, tempfile
from math import tau, pi, sin, cos, sqrt
from mathutils import Vector, Matrix
from pathlib import Path
import numpy as np
root=Path.cwd()
folder=root/'Art/Models/news'
docs=root/'Docs/Art/cafe_news/van'
docs.mkdir(exist_ok=True,parents=True)
folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
# Atlas cells 0..15 repeated twice horizontally on the bottom three rows.
# 0 paint, 1 charcoal, 2 black, 3 glass, 4 alloy, 5 signal, 6 lamp, 7 tail
# 8 tyre, 9 hub, 10 grille, 11 amber, 12 plate, 13 vent, 14 trim, 15 interior.
pal=['e5e4d9','283342','12161b','193642','a1a4a7','ee581d','f3fafc','d6291c','1c2024','a6acb1','19222b','ffad29','edbb45','455764','808895','564c42']
def colour(h):return np.array(list(bytes.fromhex(h)),dtype='f')/255
def atlas():
 S=1024
 rgb=np.zeros((S,S,3),np.float32);orm=np.zeros_like(rgb);dye=np.zeros_like(rgb)
 rng=np.random.default_rng(97)
 v,u=np.mgrid[0:256,0:256].astype('f')/255
 x,y=u*2-1,v*2-1
 r=np.hypot(x,y);a=np.arctan2(y,x)
 edge=np.maximum(abs(x),abs(y))
 for i in range(16):
  sl=np.s_[(i//4)*192:(i//4+1)*192,(i%4)*256:(i%4+1)*256]
  c=np.broadcast_to(colour(pal[i]),(256,256,3)).copy()
  metal=.08;rough=.38
  if i in [2,8,15]:rough=.78
  if i in [4,9,14]:metal=.82;rough=.24
  if i==5:dye[sl]=1
  if i in (4,14):
   c+=(np.cos(v*650)*.014+v*.06)[:,:,None]
  if i==3:
   c=colour('13222e')+(v**1.1)[:,:,None]*colour('265065')
   c+=np.clip(.045-abs(y-.41*x-.48),0,.15)[:,:,None]
   c[edge>.91]=colour('121921');rough=.16;metal=.53
  if i in [6,7,11]:
   c*=np.where(np.cos(91*x)>.15,.98,.84)[:,:,None]
   c[edge>.875]=colour('323941')
   c[(edge>.81)&(edge<.875)]=colour('9caaaf')
   if i==6:
    c[(abs(y)<.52)&(abs(x)<.76)]=colour('bfd6da')
    for cx in [-.39,.34]:
     d=np.hypot((x-cx)*1.55,y)
     c[d<.44]=colour('475a65');c[d<.36]=colour('effbfe');c[d<.19]=colour('fbffff')
   if i==7:c[(abs(y)<.17)&(edge<.8)]=colour('fadcbc')
   rough=.19
  if i in [10,13]:
   c*=np.where((np.cos(43*y)>.72)|(np.cos(97*x)>.8),1.67,.56)[:,:,None]
   c[edge>.88]=colour('12191e')
  if i==8:
   c*=np.where((np.cos(y*71+abs(x)*4.5)<.65),1,.53)[:,:,None]
  if i==9:
   c[:]=colour('161b20')
   c[(r>.75)&(r<.92)]=colour('2c3135')
   c[(r>.63)&(r<.69)]=colour('090c0f')
   c[r<.61]=colour('b0b6b4');c[r<.55]=colour('313942')
   c[(r<.51)&(np.cos(8*a)>.16)]=colour('98a3a6')
   c[r<.295]=colour('adb1b0');c[r<.122]=colour('393f45')
   for j in range(6):
    d=np.hypot(x-.204*sin(j*tau/6),y-.204*cos(j*tau/6))
    c[d<.044]=colour('353942');c[d<.024]=colour('c8c9c7')
  if i==12:
   c[edge>.84]=colour('111521')
   for j in range(6):c[(abs(x+.58-j*.23)<.064)&(abs(y)<.48)]=colour('222321')
  if i!=9:c*=np.interp(edge,[0,.84,.93,1],[1,1,.975,.94])[:,:,None]
  rgb[sl]=c[np.linspace(0,255,192).astype(int)]
  orm[sl]=[1,rough,metal]
 v,u=np.mgrid[0:256,0:1024].astype('f')
 l=rgb[768:];l[:]=colour(pal[0])*.985;orm[768:]=[1,.35,.08]
 def ink(mask,tint=False):
  l[mask]=colour(pal[5 if tint else 1])
  if tint:dye[768:][mask]=1
 dx=u-146;dy=v-44
 r=np.hypot(dx,dy);a=np.arctan2(dy,dx)
 ink((r<117)&(dy>=0),True)
 ink((r>129)&(r<172)&(dy>=0)&(np.cos(17*a)>-.44),True)
 ink((dy<0)&(dy>-14)&(abs(dx)<162),True)
 fonts={'N':[(0,0),(0,1),(1,0),(1,1)],'E':[(1,1),(0,1),(0,0),(1,0)],'W':[(0,1),(.19,0),(.5,.61),(.8,0),(1,1)],'S':[(1,.91),(.81,1),(.21,1),(0,.85),(0,.65),(.2,.52),(.84,.46),(1,.33),(1,.15),(.79,0),(.19,0),(0,.1)]}
 for ch,left,w in [('N',338,112),('E',505,105),('W',656,150),('S',855,105)]:
  strokes=list(zip(fonts[ch],fonts[ch][1:]))
  if ch=='E':strokes.append(((0,.51),(.88,.51)))
  for p,q in strokes:
   px,py=p;qx,qy=q
   X=u-left-(v-125)*.103-w*px;Y=v-47-160*py
   s=w*(qx-px);t=160*(qy-py)
   frac=((X*s+Y*t)/(s*s+t*t)).clip(0,1)
   ink((X-frac*s)**2+(Y-frac*t)**2<18**2)
 rgb+=rng.normal(size=(S,S,1))*.004
 mat=bpy.data.materials.new('Sunrise mobile unit');mat.use_nodes=True
 tree=mat.node_tree;bs=tree.nodes.get('Principled BSDF')
 for key,data in [('dye',dye),('orm',orm),('basecolor',rgb)]:
  im=bpy.data.images.new('news_van_'+key,width=S,height=S,alpha=False);im.colorspace_settings.name='Non-Color'
  im.pixels.foreach_set(np.dstack([data.clip(0,1),np.ones((S,S))]).astype('f').ravel())
  im.filepath_raw=str(folder/('news_van_'+key+'.png'));im.file_format='PNG';im.save()
  if key=='dye':continue
  tex=tree.nodes.new('ShaderNodeTexImage');tex.image=bpy.data.images.load(im.filepath_raw);tex.image.pack()
  if key=='basecolor':tree.links.new(tex.outputs[0],bs.inputs[0])
  else:
   tex.image.colorspace_settings.name='Non-Color'
   sep=tree.nodes.new('ShaderNodeSeparateColor');tree.links.new(tex.outputs[0],sep.inputs[0])
   tree.links.new(sep.outputs[1],bs.inputs['Roughness']);tree.links.new(sep.outputs[2],bs.inputs['Metallic'])
  tree.nodes.active=tex
 return mat
mat=atlas()
def face(verts,cell,uv=None):
 if uv is None:
  p=np.array(verts)
  n=np.abs(np.cross(p[1]-p[0],p[-1]-p[0])).argmax()
  xy=np.delete(p,n,1)
  uv=(xy-xy.min(0))/np.maximum(np.ptp(xy,axis=0),1e-8)
 pos=len(V)
 V.extend(verts);F.append(list(range(pos,pos+len(verts))))
 if cell==16:U.extend([(.006+x*.988,.758+y*.235) for x,y in uv])
 else:U.extend([((cell%4+.024+x*.952)/4,(cell//4+.024+y*.952)*.1875) for x,y in uv])
def prism(poly,lo,hi,ax,c,cap=None):
 def pts(a):
  return [((a,u,v) if ax==0 else (v,a,u) if ax==1 else (u,v,a)) for u,v in poly]
 p=pts(lo);q=pts(hi)
 face(p[::-1],c if cap is None else cap);face(q,c if cap is None else cap)
 for i in range(len(p)):face([p[i-1],p[i],q[i],q[i-1]],c)
def box(x,y,z,w,d,h,c,corner=0):
 a=w/2;b=d/2;r=corner if near else 0
 p=[(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)] if r else [(-a,-b),(a,-b),(a,b),(-a,b)]
 prism([(x+u,y+v) for u,v in p],z-h/2,z+h/2,2,c)
def panel(side,x,y,z,w,h,c):
 pts=[(x,y+side*dy*w/2,z+dz*h/2) for dy,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 face(pts,c,[(0,0),(1,0),(1,1),(0,1)])
def front(y,z,x,w,h,c):
 s=1 if y<0 else -1
 face([(x+s*dx*w/2,y,z+dz*h/2) for dx,dz in [(-1,-1),(1,-1),(1,1),(-1,1)]],c,[(0,0),(1,0),(1,1),(0,1)])
def pipe(a,b,r,c,n=8,r1=None):
 a,b=Vector(a),Vector(b)
 q=(b-a).to_track_quat('Z','Y')
 def circ(p,s):return [tuple(p+q@Vector((s*cos(tau*i/n),s*sin(tau*i/n),0))) for i in range(n)]
 A=circ(a,r);B=circ(b,r1 or r)
 face(A[::-1],c);face(B,c)
 for i in range(n):face([A[i-1],A[i],B[i],B[i-1]],c)
def finish(name,origin=(0,0,0)):
 global V,F,U
 mesh=bpy.data.meshes.new(name)
 mesh.from_pydata([Vector(p)-Vector(origin) for p in V],[],F)
 uv=mesh.uv_layers.new(name='UVMap')
 for i,p in enumerate(U):uv.data[i].uv=p
 mesh.materials.append(mat)
 b=bmesh.new();b.from_mesh(mesh)
 bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=.00001)
 bmesh.ops.triangulate(b,faces=list(b.faces))
 b.to_mesh(mesh);b.free();mesh.update()
 o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);o.location=origin
 items.append(o);V=[];F=[];U=[]
 return o
def coach():
 # Central floor, door clearance and swept cab under a rounded cap
 if far:
  prism([(-2.53,.34),(2.54,.34),(2.54,2.29),(-1.65,2.29),(-2.15,1.43),(-2.53,1.23)],-.977,.977,0,0)
 else:
  box(0,.01,.362,1.68,4.94,.232,1,.06)
  box(0,1.91,1.345,1.948,1.26,1.842,0,.06)
  box(0,.352,2.25,1.957,4.39,.154,0,.094)
  box(0,.68,.49,1.93,1.74,.074,14)
  prism([(-2.55,.42),(-.446,.42),(-.446,2.24),(-1.68,2.24),(-2.19,1.428),(-2.55,1.259)],-.964,.964,0,0)
  box(0,-2.473,.459,2.02,.266,.245,1,.083)
  box(0,2.506,.424,2.006,.221,.184,1,.06)
  box(0,1.41,1.334,1.91,.106,1.707,1)
  box(-.942,.452,1.35,.067,1.818,1.742,0)
  box(0,-.426,1.349,1.849,.068,1.71,1)
  box(0,.11,2.126,1.933,2.602,.14,1)
  box(.99,.406,.349,.222,1.686,.106,1,.026)
  box(-.1,.831,.751,1.421,.607,.462,15,.049)
  if near:
   for i in range(5):
    box(-.889,.127,.909+.209*i,.084,.742,.174,1,.026)
    panel(1,-.846,.14,.91+.209*i,.654,.146,13)
    for k in range(4):box(-.839,-.104+.124*k,.936+.209*i,.021,.045,.018,11 if k==2 else 4)
   box(.1,1.329,1.14,1.646,.104,.732,15,.042)
   for x in [-.484,.48]:
    box(x,1.33,1.62,.426,.112,.239,1,.032)
   box(.862,.458,2.048,.054,1.57,.023,6)
   for sy in [-.37,1.226]:
    pipe((.91,sy,.54),(.91,sy,2.01),.018,4)
   box(1.048,.412,.408,.066,1.42,.006,4)
   box(0,-.18,.515,1.942,.56,.032,14)
   box(0,1.242,.509,1.942,.291,.041,14)
   box(.397,.479,2.025,.065,1.57,.023,6)
   for j in range(3):box(0,2.296+j*.079,2.347,1.655,.019,.032,4)
 # Glass, corner trims, rear access
 face([(-.901,-2.199,1.452),(.901,-2.199,1.452),(.85,-1.748,2.195),(-.85,-1.748,2.195)],3)
 if near:
  for x in [-.518,.371]:
   pipe((x-.24,-2.18,1.565),(x+.24,-2.142,1.635),.015,2,5)
   pipe((x-.112,-2.2,1.453),(x+.09,-2.155,1.593),.012,2,5)
 for s in [-1,1]:
  pts=[(s*.985,-2.044,1.44),(s*.985,-.574,1.44),(s*.985,-.574,2.124),(s*.985,-1.63,2.124)]
  face(pts if s==1 else pts[::-1],3)
  front(2.551,1.673,.444*s,.805,.76,3)
  front(2.555,.893,.89*s,.13,.674,7)
  front(-2.573,1.046,.71*s,.444,.238,6)
  if near:
   box(.71*s,-2.53,1.05,.469,.072,.267,1,.026)
   box(.71*s,-2.57,.89,.442,.027,.04,11)
   box(.71*s,-2.588,1.176,.471,.047,.018,4)
   box(.71*s,-2.58,.815,.377,.043,.07,1)
   box(.782*s,-2.603,.816,.141,.014,.032,6)
   for k in range(4):box(s*(.55+.038*k),-2.604,.816,.011,.014,.063,4)
   box(.84*s,-2.612,.478,.279,.061,.153,1,.019)
   box(.615*s,-2.105,1.426,.496,.048,.034,2,.011)
   box(s*.982,-1.778,1.293,.049,.164,.047,11,.014)
   for k in range(4):
    box(s*.978,-2.27+.045*k,1.127,.028,.021,.113,1)
   box(s*.988,-2.372,.873,.046,.197,.049,14,.01)
   box(s*.99,-2.351,.946,.049,.239,.042,14,.01)
   box(.782*s,2.556,1.39,.058,.067,.221,1)
   box(s*.984,-1.273,.529,.009,.569,.045,1)
   box(s*.987,-.385,2.259,.018,1.85,.073,1)
   box(s*.99,-.37,2.26,.021,1.88,.036,5)
   for y in [-.925,.066,.385]:box(s*.99,y,2.313,.04,.129,.051,11)
   for x in [-.269,.269]:
    box(.49*s+x,2.578,1.447,.034,.082,1.413,14)
   if s<0:
    for z in [.795,1.051,1.307,1.565,1.821,2.077]:
     box(.49*s,2.622,z,.556,.038,.038,14)
   for z in [.421,.482,.546]:box(.36*s,-2.625,z,.39,.014,.018,14)
   box(s*.339,-2.543,1.272,.055,.058,.019,4)
   for j in range(3):box(s*(.23+.138*j),-1.864,2.255,.101,.035,.075,11,.013)
  panel(s,s*.986,1.981,1.84,.894,.357,3)
  if not far:
   box(s*.984,-.545,1.372,.018,.021,1.543,1)
   box(s*.991,-.752,1.312,.041,.188,.053,1,.016)
   box(s*.992,-1.179,.978,.016,1.485,.015,14)
   box(s*1.016,-1.806,1.483,.168,.05,.065,2)
   box(s*1.127,-1.842,1.592,.112,.132,.277,1,.035)
   box(s*.986,1.985,1.206,.017,.943,.034,14)
   box(.898*s,2.502,.973,.143,.121,.702,7)
   front(-2.648,.471,.824*s,.207,.098,6)
   panel(s,s*.986,-1.95,1.296,.177,.066,11)
   box(s*.968,-1.841,1.405,.05,.353,.024,1)
   if near:
    for y in [-.21,.335,.89]:box(s*.885,y,2.363,.05,.12,.12,1)
    for y in [-1.904,-.521,1.224,2.366]:box(s*.986,y,.554,.036,.126,.039,11)
    box(s*.986,1.953,1.334,.027,.586,.193,1)
    panel(s,s*1.001,1.953,1.334,.546,.146,13)
    for z in [.685,1.482,2.056]:box(.773*s,2.559,z,.122,.036,.058,14)
  # livery stripe, torn away at the open crew door
  for y0,y1 in [(-2.48,-.45),(1.28,2.48)]+([(-.45,1.28)] if s<0 else []):
   def stripe(y):return .625+.067*(y+2.48)
   pts=[(s*.98,y,stripe(y)+dz) for y,dz in [(y0,0),(y1,0),(y1,.181),(y0,.181)]]
   face(pts if s>0 else pts[::-1],5)
  if s<0:panel(-1,-.994,.434,1.55,1.79,.46,16)
  if not far:panel(s,s*.969,-1.256,1.171,.771,.192,16)
 front(-2.565,.914,0,.896,.461,10)
 front(-2.565,.673,0,.465,.118,12)
 front(2.561,1.049,.42,.692,.189,16)
 front(2.557,.689,0,.51,.135,12)
 if not far:
  box(0,2.555,1.363,.018,.016,1.706,1)
  box(0,2.551,2.162,.465,.034,.056,7)
  for z in [.817,.92,1.023,1.109]:
   box(0,-2.572,z,.9,.021,.018,14)
  box(0,-2.593,.977,.17,.033,.15,4,.014)
  box(0,-2.616,.977,.132,.02,.108,5,.008)
  box(0,-2.599,.389,1.126,.032,.106,2)
  for side in [-1,1]:
   for y in [-1.601,1.727]:
    # Fender lips enclose the wheel silhouette
    for i in range(12 if near else 5):
     steps=12 if near else 5
     a=i*pi/steps;b=(i+1)*pi/steps
     pts=[(side*1.016,y+r*cos(t),.386+r*sin(t)) for r,t in [(.399,a),(.455,a),(.455,b),(.399,b)]]
     face(pts if side>0 else pts[::-1],1)
     dark=[(side*.998,y,.386),(side*.998,y+.415*cos(a),.386+.415*sin(a)),(side*.998,y+.415*cos(b),.386+.415*sin(b))]
     face(dark if side>0 else dark[::-1],2)
    if near:
     box(side*.923,y+.42,.33,.202,.054,.26,2)
     box(side*.999,y+.432,.42,.066,.112,.086,1)
  box(0,.557,2.406,1.804,2.576,.097,1,.046)
  box(0,1.293,2.566,1.104,.873,.271,0,.081)
  for s in [-1,1]:panel(s,s*.555,1.293,2.571,.713,.18,13)
  if near:
   for x in [-.329,0,.329]:box(x,1.284,2.706,.193,.71,.011,13)
   for x in [-.84,.84]:
    pipe((x,-.47,2.511),(x,1.752,2.511),.018,4)
    for y in [-.47,.63,1.752]:pipe((x,y,2.421),(x,y,2.511),.024,14)
    pipe((x,1.671,2.51),(x+.024,1.88,3.102),.009,2,5)
    box(x,-.496,2.472,.079,.133,.101,11)
 finish('Coachwork')
 # Sliding panel has a physical pocket outside the body.
 if not far:
  box(1.013,.41,1.313,.063,1.698,1.659,0,.018)
  box(1.003,.41,2.131,.04,1.685,.062,1)
  box(1.057,-.282,1.189,.023,.071,.235,1)
  if near:
   box(1.078,-.28,1.187,.021,.03,.145,14)
   box(.963,.41,1.312,.025,1.45,1.413,1)
   for y in [-.381,1.217]:box(1.049,y,1.302,.01,.016,1.58,2)
 else:panel(1,1.002,.407,1.316,1.694,1.658,0)
 panel(1,1.046,.427,1.516,1.496,.43,16)
 face([(1.047,y,.625+.067*(y+2.48)+dz) for y,dz in [(-.444,0),(1.26,0),(1.26,.181),(-.444,.181)]],5)
 finish('SlidingDoor',(1.013,.41,1.312))
def wheels():
 for s in (-1,1):
  for y,axle in [(-1.601,'Front'),(1.727,'Rear')]:
   n=24 if near else 12 if not far else 8
   def ring(d,r):
    return [(s*d,y+r*cos(tau*i/n),.38+r*sin(tau*i/n)) for i in range(n)]
   rings=[ring(.828,.38),ring(1.029,.38)]
   if near:rings=[ring(.824,.343),ring(.858,.38),ring(1.003,.38),ring(1.046,.341)]
   for R,T in zip(rings,rings[1:]):
    for i in range(n):
     pts=[R[i],R[i-1],T[i-1],T[i]]
     face(pts if s<0 else pts[::-1],8)
   face(rings[0] if s<0 else rings[0][::-1],8)
   face(rings[-1] if s>0 else rings[-1][::-1],9)
   if near:
    pipe((s*1.041,y,.38),(s*1.071,y,.38),.087,14,12,.076)
    for k in range(6):
     p=y+.061*cos(k*tau/6);z=.38+.061*sin(k*tau/6)
     pipe((s*1.067,p,z),(s*1.083,p,z),.011,1,5)
   finish('Wheel_'+axle+('_R' if s==1 else '_L'),(.938*s,y,.38))
def dish():
 centre=Vector((0,-.193,2.975 if not far else 2.81))
 n=20 if near else 10 if not far else 6
 axis=Vector((.11,-.713,.69)).normalized()
 q=axis.to_track_quat('Z','Y')
 def dish_ring(h,r):
  return [centre+q@Vector((r*cos(i*tau/n),r*sin(i*tau/n),h)) for i in range(n)]
 A=dish_ring(.135,.598);B=dish_ring(.089,.589)
 for i in range(n):
  face([centre,A[i-1],A[i]],0)
  face([centre-.084*axis,B[i],B[i-1]],14)
  face([A[i],A[i-1],B[i-1],B[i]],1)
 if not far:
  pipe((0,-.19,2.441),(0,-.19,2.848),.088,1,8)
  pipe((0,-.19,2.469),(0,-.19,2.57),.209,14,8)
  pipe(centre+.31*axis,centre+.487*axis,.055,1)
  for i in [0,n//3,n*2//3]:pipe(A[i],centre+.415*axis,.013,14,5)
  if near:
   pipe(centre+.477*axis,centre+.549*axis,.066,5)
   pipe(centre-.166*axis,centre-.047*axis,.17,1,12)
 else:box(0,-.19,2.548,.144,.144,.501,1)
 finish('Dish',(0,-.19,2.416))
V=[];F=[];U=[];data={};assets=[]
for lod in range(3):
 near=lod==0;far=lod==2
 items=[];coach();wheels();dish()
 bpy.ops.object.select_all(action='DESELECT')
 tally={}
 for obj in items:
  obj.select_set(True);bpy.context.view_layer.objects.active=obj
  obj.data.calc_loop_triangles();tally[obj.name]=len(obj.data.loop_triangles)
  obj.name+='_LOD'+str(lod);obj.data.name=obj.name
 print('TEST',lod,sum(tally.values()),tally,flush=True)
 data[lod]=tally
 bpy.ops.export_scene.gltf(filepath=str(folder/('news_van_LOD'+str(lod)+'.glb')),export_format='GLB',use_selection=True,export_animations=False)
 assets.append(items)
 if lod:
  for obj in items:obj.hide_render=True;obj.hide_set(True)
meta={'units':'metres','forward':'-Y','triangles':data,'wheelRadius':.38,'slideLocal':[.168,1.585,0],'dishPivot':[0,-.19,2.416],'dyeSwatches':['#ee581d','#147ca6','#ba254c','#159178','#edaa21']}
(folder/'news_van.json').write_text(json.dumps(meta,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'news_van.blend'),compress=True)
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

sc=scene_setup(860,550);sc.cycles.samples=6
sc.world.color=(.56,.62,.69)
for a in bpy.data.lights:
 a.energy*=9;a.shape='DISK';a.size=5
for obj in sc.objects:
 if obj.type=='LIGHT':obj.location*=3
bpy.ops.mesh.primitive_plane_add(size=100)
ground=bpy.context.object
m=bpy.data.materials.new('Studio');m.use_nodes=True;m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.115,.154,.191,1)
ground.data.materials.append(m)
render(sc,(6.5,-6.65,3.92),(0,-.09,1.704),6.72,docs/'front.png')
assets[0][1].location+=Vector(meta['slideLocal'])
render(sc,(7.3,3.98,3.19),(0,.255,1.617),7.17,docs/'open.png')
