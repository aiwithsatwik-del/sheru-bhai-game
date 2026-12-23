"""Light bodyguard: removes hidden faces, reduces, unwraps, bakes, makes three versions."""
import bpy,bmesh,numpy as np,igl,sys,os,json
sys.path.insert(0,'/tmp/g')
from label import label,RGB
from skimage.measure import marching_cubes
from PIL import Image
OUT='/tmp/g/out';os.makedirs(OUT,exist_ok=True);TEX=1024
HO=np.array([0,-.075,1.615]);HS=.0108
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene
s=np.load('stage.npz');bv,bf,_,_=marching_cubes(s['D'],0,spacing=(float(s['H']),)*3);bv+=s['lo'];bf=bf[:,::-1].astype(np.int64)
h=np.load('head.npz');hv=h['v']*HS+HO;hf=h['f'].astype(np.int64)
def big(v,f):                              # keep the main piece
    c=igl.facet_components(f)
    c=c[1] if isinstance(c,tuple) and np.ndim(c[0])==0 else (c[0] if isinstance(c,tuple) else c);k=np.bincount(c);return f[k[c]>400]
bf=big(bv,bf);hf=big(hv,hf)
def sd(p,v,f): return igl.signed_distance(p,v,f,sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0]
near=np.where(bv[:,2]>1.25)[0];d=np.ones(len(bv));d[near]=sd(bv[near],hv,hf);bf2=bf[~(d[bf]<-.012).all(1)]
low=np.where(hv[:,2]<1.6)[0];d=np.ones(len(hv));d[low]=sd(hv[low],bv,bf);hf2=hf[~(d[hf]<-.012).all(1)]
print('hi',len(bf2),len(hf2))
def mk(n,v,f):
    me=bpy.data.meshes.new(n);me.from_pydata(v.tolist(),[],f.tolist());me.shade_smooth();o=bpy.data.objects.new(n,me);S.collection.objects.link(o)
    b=bmesh.new();b.from_mesh(me);bmesh.ops.delete(b,geom=[x for x in b.verts if not x.link_faces],context='VERTS');b.to_mesh(me);b.free();return o
def act(o): bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def dec(o,t):
    act(o);m=o.modifiers.new('d','DECIMATE');m.ratio=t/len(o.data.polygons);bpy.ops.object.modifier_apply(modifier='d')
hiB,hiH=mk('hiB',bv,bf2),mk('hiH',hv,hf2)
fur=h['fur']
B,Hd=hiB.copy(),hiH.copy()
for o in (B,Hd): o.data=o.data.copy();S.collection.objects.link(o)
dec(B,5000);dec(Hd,2700)
for o,k in ((B,0),(Hd,1)):
    o.data.materials.clear();o.data.materials.append(bpy.data.materials.new('body' if k==0 else 'head'));o.data.uv_layers.new(name='UVMap')
bpy.ops.object.select_all(action='DESELECT');B.select_set(True);Hd.select_set(True);bpy.context.view_layer.objects.active=B;bpy.ops.object.join();B.name=B.data.name='gorilla_bodyguard'
act(B);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.quads_convert_to_tris();bpy.ops.object.mode_set(mode='OBJECT')
from seams import cut
cut(B)
for q in B.data.polygons:q.material_index=0
if 'uvonly' in sys.argv:
    bpy.ops.object.select_all(action='DESELECT');B.select_set(True);bpy.ops.export_scene.gltf(filepath='/tmp/g/uvonly.glb',use_selection=True);sys.exit()
# an empty spot in the texture for the sunglasses, so he needs only one material
from PIL import ImageDraw
from scipy.ndimage import distance_transform_edt
um=Image.new('L',(TEX,TEX));dr=ImageDraw.Draw(um);ul=B.data.uv_layers.active.data
for q in B.data.polygons:dr.polygon([(ul[i].uv[0]*TEX,(1-ul[i].uv[1])*TEX) for i in q.loop_indices],fill=255)
fr=np.array(um)==0;fr[[0,-1]]=False;fr[:,[0,-1]]=False;de=distance_transform_edt(fr);gy,gx=np.unravel_index(de.argmax(),de.shape);gr=int(min(26,de.max()/1.42-6));print('GLASSES spot',gx,gy,gr)
# bakes
m=bpy.data.materials.new('bodyguard');m.use_nodes=True;N=m.node_tree;B.data.materials.clear();B.data.materials.append(m)
em=bpy.data.materials.new('pos');em.use_nodes=True;M=em.node_tree;g=M.nodes.new('ShaderNodeNewGeometry');e=M.nodes.new('ShaderNodeEmission');M.links.new(g.outputs['Position'],e.inputs[0]);M.links.new(e.outputs[0],M.nodes['Material Output'].inputs[0])
for o in (hiB,hiH): o.data.materials.append(em)
S.render.engine='CYCLES';im={}
def bake(kind,samples,flt):
    i=bpy.data.images.new(kind,TEX,TEX,float_buffer=flt,alpha=False);i.colorspace_settings.name='Non-Color';n=N.nodes.new('ShaderNodeTexImage');n.image=i;N.nodes.active=n;S.cycles.samples=samples
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in (hiB,hiH,B)];bpy.context.view_layer.objects.active=B
    bpy.ops.object.bake(type=kind,use_selected_to_active=True,cage_extrusion=.012,max_ray_distance=.04,margin=6)
    a=np.empty(TEX*TEX*4,np.float32);i.pixels.foreach_get(a);N.nodes.remove(n);im[kind]=a.reshape(TEX,TEX,4)[::-1,:,:3]
bake('NORMAL',4,False);bake('EMIT',1,True);bake('AO',24,False)
P=im['EMIT'].reshape(-1,3);hit=np.abs(P).sum(1)>0
C=np.zeros((TEX*TEX,3));R=np.full(TEX*TEX,.6);Mt=np.zeros(TEX*TEX)
# which texels are the head: closest to the head surface
q=np.where(hit&(P[:,2]>1.3))[0];dh=np.abs(sd(P[q].astype(float),hv,hf));db=np.abs(sd(P[q].astype(float),bv,bf));hd=q[dh<=db]
lab=label(P.astype(float));
hl=(P-HO)/HS;fm=np.sqrt((hl[:,0]/9.6)**2+((hl[:,2]+4.6)/11.5)**2);face=np.clip((1.0-fm)/.10,0,1)*(hl[:,1]<-3.0)
C=RGB[lab].copy();R=np.array([.72,.7,.45,.55,.25,.3,0,.8,.5,.2])[lab];Mt=(lab==5)*1.
isH=np.zeros(len(P),bool);isH[hd]=True
C[isH]=RGB[7]+(RGB[8]-RGB[7])*face[isH,None];R[isH]=.8-.28*face[isH]
eye=isH&(np.sqrt((np.abs(hl[:,0])-3.8)**2+(hl[:,2]-.1)**2)<1.25)&(hl[:,1]<-9.0);C[eye]=(.16,.06,.02);R[eye]=.12
pu=eye&(np.sqrt((np.abs(hl[:,0])-3.7)**2+(hl[:,2]-.1)**2)<.55);C[pu]=.004
sil=isH&(hl[:,1]>2)&(hl[:,2]<8);C[sil]=C[sil]*1.0
ao=im['AO'].reshape(-1,3)[:,0].copy();nm=im['NORMAL'].reshape(-1,3);bad=(nm.sum(1)<.3)|(nm[:,2]<.3);nm[bad]=(.5,.5,1);ao[~hit|bad]=1;ao=np.maximum(ao,.25)
hg=np.random.default_rng(1).random((TEX,TEX)).ravel();C=C*(1+.10*(hg[:,None]-.5))
C[~hit]=RGB[0]
GP=np.zeros((TEX,TEX),bool);GP[gy-gr-4:gy+gr+4,gx-gr-4:gx+gr+4]=True;GP=GP.ravel();C[GP]=.006;R[GP]=.08;Mt[GP]=0;ao[GP]=1;nm[GP]=(.5,.5,1)
def srgb(x): x=np.clip(x,0,1);return np.where(x<.0031308,12.92*x,1.055*x**(1/2.4)-.055)
def save(a,n): Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8).reshape(TEX,TEX,-1).squeeze()).save(f'{OUT}/{n}.png')
save(srgb(C*(.45+.55*ao[:,None])),'gorilla_bodyguard_basecolor');save(im['NORMAL'],'gorilla_bodyguard_normal');save(np.c_[ao,R,Mt],'gorilla_bodyguard_orm')
flat=np.array([(40,60,200),(255,255,255),(200,30,30),(160,110,70),(20,20,20),(255,200,0),(0,0,0),(60,140,60),(230,150,110),(0,220,220)])/255.
L2=lab.copy();L2[isH]=np.where(face[isH]>.5,8,7);L2[eye]=9;idc=flat[L2];idc[~hit]=0;idc[GP]=(1,.4,.75);save(idc,'gorilla_bodyguard_material_map')
p=N.nodes['Principled BSDF']
def tex(n,nc):
    t=N.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(f'{OUT}/gorilla_bodyguard_{n}.png');t.image.colorspace_settings.name='Non-Color' if nc else 'sRGB';return t
N.links.new(tex('basecolor',0).outputs[0],p.inputs[0]);k=N.nodes.new('ShaderNodeNormalMap');N.links.new(tex('normal',1).outputs[0],k.inputs['Color']);N.links.new(k.outputs[0],p.inputs['Normal'])
sp=N.nodes.new('ShaderNodeSeparateColor');N.links.new(tex('orm',1).outputs[0],sp.inputs[0]);N.links.new(sp.outputs[1],p.inputs['Roughness']);N.links.new(sp.outputs[2],p.inputs['Metallic'])
# sunglasses, a separate item
gm=m
gv,gf=[],[]
def strip(pts,th):                         # pts: (x,y,zlow,zhigh) along the lens
    o=len(gv)
    for x,y,a,b in pts: gv.extend([(x,y,a),(x,y,b),(x,y+th,b),(x,y+th,a)])
    n=len(pts)
    for i in range(n-1):
        a=o+4*i;b=a+4
        for j in range(4): gf.append((a+j,b+j,b+(j+1)%4,a+(j+1)%4))
    gf.append((o,o+1,o+2,o+3)[::-1]);e=o+4*(n-1);gf.append((e,e+1,e+2,e+3))
cv=lambda x:-13.7+.055*x*x
for sg in (1,-1):
    pt=[(sg*x,cv(x),a,b) for x,a,b in ((.95,-.9,1.7),(1.5,-2.0,1.9),(2.6,-2.8,2.05),(4.2,-3.1,2.1),(5.9,-2.8,2.15),(7.3,-1.9,2.25),(8.3,-.3,2.3))]
    strip(pt if sg>0 else pt[::-1],.45)
    t=[(sg*8.2,cv(8.3)+.1,1.2,2.3),(sg*10.6,-7.0,1.2,2.1),(sg*11.9,-3,1.3,2.0),(sg*11.7,1.2,1.2,1.9)]
    o=len(gv)
    for x,y,a,b in t: gv.extend([(x,y,a),(x,y,b),(x-sg*.45,y,b),(x-sg*.45,y,a)])
    for i in range(3):
        for j in range(4): gf.append((o+4*i+j,o+4*i+4+j,o+4*i+4+(j+1)%4,o+4*i+(j+1)%4))
strip([(-1.1,cv(1)+.02,.9,1.7),(1.1,cv(1)+.02,.9,1.7)],.4)
G=mk('gorilla_sunglasses',np.array(gv)*HS+HO,np.array(gf));G.data.materials.append(gm);b=bmesh.new();b.from_mesh(G.data);bmesh.ops.recalc_face_normals(b,faces=b.faces);b.to_mesh(G.data);b.free()
for f in G.data.polygons:f.use_smooth=False
g=G.data.uv_layers.new(name='UVMap').data;X=np.array([G.data.vertices[l.vertex_index].co[:] for l in G.data.loops]);X=(X-X.min(0))/np.ptp(X,0)
for l,x in zip(g,X):l.uv=((gx+(x[0]*2-1)*(gr-2))/TEX,1-(gy+(1-x[2]*2)*(gr-2))/TEX)
for o in (hiB,hiH): bpy.data.objects.remove(o)
def tri(o): o.data.calc_loop_triangles();return len(o.data.loop_triangles)
rep={}
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/gorilla_bodyguard.blend')
base=B
for lod,t in ((0,None),(1,3020),(2,890)):
    if t: base.data=base.data.copy();dec(base,t)
    if lod==2: act(G);G.data=G.data.copy();mm=G.modifiers.new('d','DECIMATE');mm.ratio=.4;bpy.ops.object.modifier_apply(modifier='d')
    rep[lod]=[tri(base),tri(G)];bpy.ops.object.select_all(action='DESELECT');base.select_set(True);G.select_set(True)
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/gorilla_bodyguard_lod{lod}.glb',use_selection=True,export_image_format='JPEG' if False else 'AUTO')
print('REP',json.dumps(rep));json.dump(rep,open(f'{OUT}/report.json','w'))
