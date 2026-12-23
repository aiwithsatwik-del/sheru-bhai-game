import sys;sys.path.insert(0,'/tmp/w')
from rend import *
import pickle,bmesh
D=pickle.load(open('/tmp/w/low.pkl','rb'));reset();P,F,cp,lab,isl=D['body']
def act(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
obs=[]
for n in ('body','chain','watch','glasses'):
    o=mesh(D[n][0],D[n][1],n);assert len(o.data.polygons)==len(D[n][1]),n;o.data.uv_layers.new(name='UVMap');a=o.data.attributes.new('part','INT','FACE');a.data.foreach_set('value',np.full(len(D[n][1]),len(obs),np.int32))
    a=o.data.attributes.new('isl','INT','FACE');a.data.foreach_set('value',(cp if n=='body' else D[n][2]).astype(np.int32));act(o)
    if n=='body':
        bm=bmesh.new();bm.from_mesh(o.data);ly=bm.faces.layers.int['isl']
        for e in bm.edges:e.seam=len(e.link_faces)!=2 or e.link_faces[0][ly]!=e.link_faces[1][ly]
        bm.to_mesh(o.data);bm.free()
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',iterations=60,fill_holes=True,margin=.001);bpy.ops.object.mode_set(mode='OBJECT')
    else:
        bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.2,island_margin=.002);bpy.ops.object.mode_set(mode='OBJECT')
    obs.append(o)
# chain tube: straight strip instead of many small pieces
o=obs[1];nt=(len(D['chain'][1])-380)//12;uv=o.data.uv_layers[0].data;F1=D['chain'][1]
for f in o.data.polygons:
    if f.index<nt*12:
        vs=[int(v) for v in f.vertices];i=[v//6 for v in vs];s=[v%6 for v in vs]
        if max(i)-min(i)>1:i=[k+nt if k==0 else k for k in i]
        if max(s)-min(s)>1:s=[k+6 if k==0 else k for k in s]
        half=nt/2;row=0 if min(i)<half else 1
        for li,a,b in zip(f.loop_indices,i,s):uv[li].uv=((a-row*half)*.0137+row*0,b*.0165+row*.12)
act(obs[0]);[o.select_set(True) for o in obs];bpy.ops.object.join();o=bpy.context.object
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
part=np.empty(len(o.data.polygons),np.int32);o.data.attributes['part'].data.foreach_get('value',part);ia=np.empty(len(part),np.int32);o.data.attributes['isl'].data.foreach_get('value',ia)
rep={c:isl[cp==c][0] for c in np.unique(cp)};print('islands',rep)
def sc(p,c):
    if p==1:return 1.5
    if p==2:return 2.0
    if p==3:return 1.5
    k=rep[c];return 1.45 if k==10 else .95 if k==11 else 1.15 if 40<=k<48 else 1.2 if k in(20,30) else .8 if 50<=k<60 else .55 if k in(61,63) else 1.1
S=np.array([sc(p,c) for p,c in zip(part,ia)]);uv=np.empty(len(o.data.loops)*2,np.float32);o.data.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)*np.repeat(S,3)[:,None];o.data.uv_layers[0].data.foreach_set('uv',uv.astype(np.float32).ravel())
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0035,shape_method='CONCAVE');bpy.ops.object.mode_set(mode='OBJECT')
o.data.uv_layers[0].data.foreach_get('uv',(u:=np.empty(len(o.data.loops)*2,np.float32)));u=u.reshape(-1,3,2).astype(float);P=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',P);P=P.reshape(-1,3).astype(float);V=np.array([f.vertices[:] for f in o.data.polygons])
_a=u[:,1]-u[:,0];_b=u[:,2]-u[:,0];a2=(_a[:,0]*_b[:,1]-_a[:,1]*_b[:,0])/2;a3=np.linalg.norm(np.cross(P[V[:,1]]-P[V[:,0]],P[V[:,2]]-P[V[:,0]]),axis=1)/2
print('uv range',u.min(),u.max(),'fill',abs(a2).sum());ip=np.array([part*100+ia]).ravel()
for q in np.unique(ip[part==0]):
    k=ip==q;s=np.sign(np.median(a2[k]));d=np.sqrt(abs(a2[k])/a3[k].clip(1e-9))/S[k];print(rep[q],k.sum(),'flipped',(a2[k]*s<0).sum(),'density p5/50/95',np.percentile(d,[5,50,95]).round(2))
from PIL import Image,ImageDraw
im=Image.new('RGB',(2048,2048));dr=ImageDraw.Draw(im);cov=np.zeros((2048,2048),np.uint8);rng=np.random.default_rng(3);pal=rng.integers(80,255,(500,3))
for t,q in zip(u,ip):
    p=[(float(a*2048),float((1-b)*2048)) for a,b in t];dr.polygon(p,fill=tuple(int(v) for v in pal[q%500]),outline=(0,0,0))
im.save('/tmp/w/uv.png')
bpy.ops.mesh.separate(type='LOOSE') if False else None
np.savez('/tmp/w/lowuv.npz',P=P,V=V,uv=u,part=part,isl=ia)
