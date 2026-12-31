"""Makes the light versions of one building, bakes its pictures and writes the FBX for Unity."""
import bpy,sys,json,os,subprocess,time,numpy as np
from mathutils import Matrix
from PIL import Image,ImageFilter
n=sys.argv[1];OUT=f'/tmp/w/art/{n}';os.makedirs(OUT,exist_ok=True);T0=time.time()
MAT=json.load(open('mats.json'));NAME=[k for k in MAT];SL={k:MAT[k]['slice'] for k in MAT}
z=np.load(f'geo/{n}.npz');P,N,UV,S,G,K=[z[k] for k in('P','N','UV','SL','GR','K')];J=json.load(open(f'geo/{n}.json'))
AVG=json.load(open('avg.json'))
sys.path.insert(0,'/tmp/w')
from sides import mend
fl_,do_=mend(P,np.isin(S,[SL['GlassClear']]));gn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);gn/=np.maximum(np.linalg.norm(gn,axis=1,keepdims=True),1e-12)
do_&=~((gn[:,2]>.9)&(P[...,2].max(1)<P[...,2].min()+.8)) # nobody sees the ground from below
P[fl_]=P[fl_][:,::-1];N[fl_]=-N[fl_][:,::-1];UV[fl_]=UV[fl_][:,::-1];SOLID=n in('mark_rock_arch','mark_lion_statue');TWO=do_.astype('f4')*(not SOLID)

gn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);w_=np.einsum('ijk,ik->ij',N,gn)<0;N=np.where(w_[...,None],(gn/np.maximum(np.linalg.norm(gn,axis=1,keepdims=True),1e-12))[:,None],N)
print('turned round',int(fl_.sum()),'given a back',int(do_.sum()))
GLASS=[SL['GlassClear'],SL['Water']];LEAF=[SL[k] for k in('Leaf','BananaLeaf','Bougain','Marigold')]
d=float(np.linalg.norm(np.ptp(P.reshape(-1,3),0)));e0=min(max(d*.00025,.012),.05)
def soup(sel,name,uv2=None):
    a=np.zeros((len(sel),3,11),'f4');a[...,:3]=P[sel];a[...,3:6]=N[sel];a[...,6:8]=UV[sel];a[...,8]=S[sel][:,None];a[...,9]=TWO[sel][:,None]
    f=f'soup/{n}_{name}.bin';a.tofile(f);return f
def simplify(jobs):
    jf=f'soup/{n}_j.json';json.dump(jobs,open(jf,'w'));print(subprocess.run(['node','simp.mjs',jf],capture_output=True,text=True,check=True).stdout,end='')
def rd(f): return np.fromfile(f,'f4').reshape(-1,3,11)
def lev(out,err,target,prune=0,k=.3): return dict(out=out,error=err,target=target,prune=prune,nw=k*err,uw=k*err,flags=['Permissive','Prune'])
idx=np.arange(len(P));sets={'out':idx[K==0],'in':idx[K==1]}
for g in np.unique(G[K==2]): sets['mv%d'%g]=idx[(K==2)&(G==g)]
sets={k:v for k,v in sets.items() if len(v)}
def budget(k,c): return int(max(8,min(c*.8,{'out':15000,'in':11000}.get(k,300))))
simplify([dict(name=n+' '+k,**{'in':soup(v,k)},levels=[lev(f'soup/{n}_{k}_0.bin',e0*(1 if k=='out' else 1.6),12,e0*1.5),lev(f'soup/{n}_{k}_1.bin',.12,budget(k,len(v)),e0*2)]) for k,v in sets.items()])
low={}
for k in sets:
    a,b=rd(f'soup/{n}_{k}_0.bin'),rd(f'soup/{n}_{k}_1.bin');cap=budget(k,len(sets[k]))
    low[k]=a if len(a)<=cap or len(b)<8 else b
shell=idx[(K==0)|(K==2)];g=np.isin(S[shell],[SL['GlassClear']])
sys.path.insert(0,'/tmp/w')
if g.any():
    from shells import pieces as pcs_
    q_=np.concatenate([P[shell],np.zeros((len(shell),3,1))],2);pc_=pcs_(q_);z0=np.full(pc_.max()+1,1e9);z1=-z0.copy();np.minimum.at(z0,pc_,P[shell][...,2].min(1));np.maximum.at(z1,pc_,P[shell][...,2].max(1))
    from embreex import rtcore_scene as rs_;from embreex.mesh_construction import TriangleMesh as TM_
    fl=rs_.EmbreeScene();fn_=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);fn_/=np.maximum(np.linalg.norm(fn_,axis=1,keepdims=True),1e-9);TM_(fl,P[(fn_[:,2]>.9)&~np.isin(S,GLASS)].astype('f4'))
    ce=P[shell].mean(1);ce[:,2]=z0[pc_]+.03;nr=fn_[shell]*np.array([1,1,0.]);low_=np.zeros(len(shell),bool)
    for sd in(.18,-.18):
        r_=fl.run((ce+nr*sd).astype('f4'),np.tile([0,0,-1.],(len(ce),1)).astype('f4'),output=1);low_|=(r_['primID']>=0)&(r_['tfar']<.4)
    rail=g&low_&((z1-z0)[pc_]<1.35);shell=shell[~rail];g=g[~rail];print('glass railings left out far away',int(rail.sum()))
f=soup(shell,'shell');m1=int(np.clip(len(shell)*.18,250,3500));m2=int(np.clip(len(shell)*.035,80,600))
sys.path.insert(0,'/tmp/w');from shells import Shells,pieces,choose,seen,curved
FULL=rd(f).copy();sh=Shells(FULL);pc=pieces(FULL);big=curved(FULL,pc)
def rock(m):
    """Rock: one closed skin over everything, then fewer triangles. Its picture is baked anyway."""
    v=FULL[...,:3].reshape(-1,3);me=bpy.data.meshes.new('r');me.from_pydata(v.tolist(),[],np.arange(len(v)).reshape(-1,3).tolist());o=bpy.data.objects.new('r',me);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True)
    a_=o.modifiers.new('v','REMESH');a_.mode='VOXEL';a_.voxel_size=sh.d/170;bpy.ops.object.modifier_apply(modifier='v');c=len(o.data.polygons)*2;a_=o.modifiers.new('d','DECIMATE');a_.ratio=m/c;bpy.ops.object.modifier_apply(modifier='d')
    o.data.shade_smooth();o.data.calc_loop_triangles();t=np.array([x.vertices[:] for x in o.data.loop_triangles]);p=np.array([x.co[:] for x in o.data.vertices]);N_=np.array([x.normal[:] for x in o.data.vertices]);A=np.zeros((len(t),3,11),'f4');A[...,:3]=p[t];A[...,3:6]=N_[t];A[...,8]=np.bincount(FULL[...,8].astype(int).ravel()).argmax()
    print('rock',len(A),round(sh.score(A),3));return A
def cut(i,m,err,tol):
    if n=='mark_rock_arch' and i:return rock(m)
    """Round pieces get fewer sides, flat ones stay sharp, then the pieces that matter most fill the budget."""
    fb,fs=f'soup/{n}_b{i}.bin',f'soup/{n}_f{i}.bin';Z_=FULL.copy();Z_[...,6:8]*=(i==0)
    if n=='mark_rock_arch' and i: # one rock, so that its triangles can be joined freely
        Z_[...,8]=np.bincount(Z_[...,8].astype(int).ravel()).argmax();v_=Z_[...,:3].reshape(-1,3);_,j_=np.unique(np.round(v_*500).astype(int),axis=0,return_inverse=True);j_=j_.ravel();g_=np.repeat(np.cross(Z_[:,1,:3]-Z_[:,0,:3],Z_[:,2,:3]-Z_[:,0,:3]),3,0);m_=np.zeros((j_.max()+1,3));np.add.at(m_,j_,g_);m_/=np.maximum(np.linalg.norm(m_,axis=1,keepdims=True),1e-9);Z_[...,3:6]=m_[j_].reshape(-1,3,3)
    Z_[big].tofile(fb);Z_[~big].tofile(fs);J=[];best=None
    if big.any():J.append(dict(name=n+' round',**{'in':fb},levels=[dict(out=f'soup/{n}_b{i}_{q}.bin',error=err*q,target=30,prune=0,nw=.05*err*q,uw=0,flags=['Permissive']) for q in(.35,1,2.5,6)]))
    if (~big).any():J.append(dict(name=n+' flat',**{'in':fs},levels=[dict(out=f'soup/{n}_f{i}_1.bin',error=err*.3,target=30,prune=0,nw=.05*err,uw=0,flags=[])]))
    simplify(J);flat=[rd(f'soup/{n}_f{i}_1.bin')] if (~big).any() else []
    for q in (.35,1,2.5,6) if big.any() else (0,):
        A=np.concatenate(flat+([rd(f'soup/{n}_b{i}_{q}.bin')] if q else []));A=A[seen(sh,A)] if i==2 and not SOLID else A;A=A[choose(sh,A,m,tol)];v=sh.score(A)-.03*max(0,len(A)/m-1.3)
        if best is None or v>best[0]+.004:best=(v,A,q)
    print('level',i,'of',m,len(best[1]),round(best[0],3),'round',best[2],flush=True);return best[1].copy()
m1=int(np.clip(len(shell)*.3,4500,6000));m2=int(np.clip(len(shell)*.12,2000,5000 if n[:5]=='mark_' else 3000))

if (K==0).any():
    keepF,keepb=FULL,big;FULL=rd(f'soup/{n}_out.bin').copy();sh0=sh;sh=Shells(FULL);pc=pieces(FULL);big=curved(FULL,pc)
    low['out']=cut(0,15000,min(d*.0006,.04),.05);FULL,big,sh=keepF,keepb,sh0
e1=max(.06,d*.004);e2=max(.15,d*.012);L1=cut(1,m1,d*.003,e1*1.5);L2=L1.copy() if n in('marina_cinema','crown_station','base_rescue') else cut(2,m2,d*.004,e2)
if os.environ.get('ONLY'):
    np.savez(f'look/{n}_dbg.npz',full=FULL,l1=L1,l2=L2)
    near=np.concatenate([low[k] for k in low if k!='in']);print('near score',len(near),round(sh.score(near,.002),3));sys.exit()
ci=idx[(K!=2)&~np.isin(S,LEAF)]
simplify([dict(name=n+' solid',**{'in':soup(ci,'c')},levels=[lev(f'soup/{n}_col.bin',.05,100,.2,.01)])]);COL=rd(f'soup/{n}_col.bin')
# ---------------------------------------------------------------- Blender
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.render.threads_mode='FIXED';sc.render.threads=int(os.environ.get('TH','2'))
sc.view_settings.view_transform='Standard'
def obj(name,a,mats=None,origin=None,colour=True,smooth=True):
    w=a[:,:,9].mean(1)>.5
    if w.any(): # thin sheets get a back of their own, 6 mm behind the front
        r=a[w][:,::-1].copy();m_=np.cross(r[:,1,:3]-r[:,0,:3],r[:,2,:3]-r[:,0,:3]);r[...,:3]+=(m_/np.maximum(np.linalg.norm(m_,axis=1,keepdims=True),1e-12))[:,None]*.006;r[...,3:6]*=-1;a=np.concatenate([a,r])
    a=a[np.linalg.norm(np.cross(a[:,1,:3]-a[:,0,:3],a[:,2,:3]-a[:,0,:3]),axis=1)>1e-9]
    v=a[...,:3].reshape(-1,3).astype('f8');key=np.round(v*2000).astype(np.int64);u,fi,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();pt=v[fi]
    F=inv.reshape(-1,3);ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]);a=a[ok];F=F[ok];_,k_=np.unique(np.sort(F,1),axis=0,return_index=True);k_.sort();a=a[k_];F=F[k_]
    if origin is not None: pt=pt-origin
    me=bpy.data.meshes.new(name);me.vertices.add(len(pt));me.vertices.foreach_set('co',pt.ravel());me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,3));me.polygons.foreach_set('loop_total',np.full(len(F),3))
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',a[...,6:8].ravel().astype('f4'))
    sl=np.round(a[:,0,8]).astype(int)
    if mats: 
        for m in mats: me.materials.append(m)
    me.update(calc_edges=True);me.validate(clean_customdata=False)
    if len(me.polygons)==len(F):
        if smooth:
            me.polygons.foreach_set('use_smooth',np.ones(len(F),bool));nn=a[...,3:6].reshape(-1,3).astype('f8');nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-6);me.normals_split_custom_set(nn.tolist())
        if colour:
            c=np.ones((F.size,4),'f4');c[:,0]=np.repeat(sl,3)/255.;c[:,1]=0;c[:,2]=0;al=np.ones(len(F),'f4');al[sl==GLASS[0]]=.3;al[sl==GLASS[1]]=.7;c[:,3]=np.repeat(al,3)
            me.color_attributes.new(name='Col',type='FLOAT_COLOR',domain='CORNER').data.foreach_set('color',c.ravel())
    else: print('!! faces dropped by validate',name,len(F),len(me.polygons));sl=sl[:len(me.polygons)]
    o=bpy.data.objects.new(name,me);sc.collection.objects.link(o)
    if origin is not None:o.location=origin
    return o,sl
only=lambda *os:([o.select_set(False) for o in sc.objects],[o.select_set(True) for o in os],setattr(bpy.context.view_layer.objects,'active',os[-1]))
def unwrap(o,layer,margin):
    if layer!='UVMap': o.data.uv_layers.new(name=layer)
    o.data.uv_layers.active=o.data.uv_layers[layer];only(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=margin,area_weight=0,correct_aspect=True,scale_to_bounds=False);bpy.ops.object.mode_set(mode='OBJECT')
# high detail with the friend's pictures
hi=[]
def himat(name):
    m=bpy.data.materials.new('hi_'+name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial')
    im={}
    for k in 'cmn':
        f=f'tex/{name}_{k}.png'
        if not os.path.exists(f):continue
        i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(os.path.abspath(f),check_existing=True);i.image.colorspace_settings.name='Non-Color';im[k]=i
    b=t.nodes.new('ShaderNodeBsdfPrincipled')
    if 'n' in im: q=t.nodes.new('ShaderNodeNormalMap');q.uv_map='UVMap';t.links.new(im['n'].outputs[0],q.inputs['Color']);t.links.new(q.outputs[0],b.inputs['Normal'])
    ec=t.nodes.new('ShaderNodeEmission');t.links.new(im['c'].outputs[0],ec.inputs[0])
    em=t.nodes.new('ShaderNodeEmission');se=t.nodes.new('ShaderNodeSeparateColor');co=t.nodes.new('ShaderNodeCombineColor');ao=t.nodes.new('ShaderNodeAmbientOcclusion');ao.samples=6;ao.inputs['Distance'].default_value=1.5
    t.links.new(im['m'].outputs[0],se.inputs[0]);t.links.new(ao.outputs['AO'],co.inputs[0]);t.links.new(se.outputs[1],co.inputs[1]);t.links.new(se.outputs[2],co.inputs[2]);t.links.new(co.outputs[0],em.inputs[0])
    return m,dict(n=b,c=ec,m=em,o=o)
a=np.zeros((len(shell),3,11),'f4');a[...,:3]=P[shell];a[...,3:6]=N[shell];a[...,6:8]=UV[shell];s2=S[shell].copy();s2[s2==GLASS[0]]=SL['GlassMid'];a[...,8]=s2[:,None];a[...,9]=TWO[shell][:,None]
use=np.unique(s2);MM=[himat(NAME[i]) for i in use]
H,sl=obj('high',a,[m for m,_ in MM],colour=False);H.data.polygons.foreach_set('material_index',np.searchsorted(use,sl))
def target(m,size):
    t=m.node_tree;i=bpy.data.images.new('t',size,size,float_buffer=True,is_data=True);x=t.nodes.new('ShaderNodeTexImage');x.image=i;t.nodes.active=x;return i
def px(i): return np.array(i.pixels[:],'f4').reshape(i.size[1],i.size[0],4)[::-1]
def far(name,L,size,err):
    m=bpy.data.materials.new(f'{n}_{name}');m.use_nodes=True
    o,osl=obj(name,L,[m],colour=False);unwrap(o,'UVMap',.004 if size>600 else .012);out={}
    for k in 'cmn':
        i=target(m,size);i.pixels.foreach_set(np.full(size*size*4,-1,'f4'))
        for mm,nd in MM: mm.node_tree.links.new(nd[k].outputs[0],nd['o'].inputs[0])
        only(H,o);sc.cycles.samples=4 if k!='n' else 2;sc.render.bake.margin=6;sc.render.bake.use_clear=False
        bpy.ops.object.bake(type='NORMAL' if k=='n' else 'EMIT',use_selected_to_active=True,cage_extrusion=max(.1,err*1.5),max_ray_distance=max(.4,err*6),margin=0,use_clear=False)
        out[k]=px(i);bpy.data.images.remove(i)
    t=m.node_tree;em=t.nodes.new('ShaderNodeEmission');at=t.nodes.new('ShaderNodeVertexColor');t.links.new(at.outputs[0],em.inputs[0]);t.links.new(em.outputs[0],[x for x in t.nodes if x.type=='OUTPUT_MATERIAL'][0].inputs[0]);hit=(out['c'][...,0]>=-.5)&(out['m'][...,0]>=-.5)
    osl=np.where(osl==GLASS[0],SL['GlassMid'],osl)
    for k in 'cmn':
        if k=='n':v_=np.tile([.5,.5,1,1.],(len(osl),1))
        else:v_=np.array([AVG[NAME[int(x)]][k] for x in osl])
        ca=o.data.color_attributes.new(name='own'+k,type='FLOAT_COLOR',domain='CORNER');ca.data.foreach_set('color',np.repeat(v_,3,0).astype('f4').ravel());at.layer_name='own'+k
        i=target(m,size);only(o);bpy.ops.object.bake(type='EMIT',margin=6,use_clear=True,use_selected_to_active=False);b_=px(i).copy();bpy.data.images.remove(i)
        ok_=hit&(out[k][...,0]>=-.5)&((abs(out[k][...,:3]-.5).max(-1)<=.501)|(k!='n'));b_[ok_]=out[k][ok_];out[k]=b_
        o.data.color_attributes.remove(o.data.color_attributes['own'+k])
    print(name,'texels filled from own material',round(float((~hit).mean()),3))
    u8=lambda x:(np.clip(x,0,1)*255+.5).astype('u1')
    Image.fromarray(u8(out['c'][...,:3])).save(f'{OUT}/{n}_{name}_basecolor.png');Image.fromarray(u8(out['n'][...,:3])).save(f'{OUT}/{n}_{name}_normal.png')
    q=u8(out['m']);Image.fromarray(np.dstack([q[...,2],q[...,0],q[...,2]*0,255-q[...,1]])).save(f'{OUT}/{n}_{name}_mask.png')
    return o
o1=far('medium',L1,1024,e1);o2=far('far',L2,256,e2);sc.collection.objects.unlink(H);bpy.data.objects.remove(H)
print(n,'far baked',round(time.time()-T0),flush=True)
for o in(o1,o2):o.hide_render=True
near=bpy.data.materials.new('places');near.use_nodes=True;clear=bpy.data.materials.new('places_glass')
t=near.node_tree;t.nodes.clear();on=t.nodes.new('ShaderNodeOutputMaterial');em=t.nodes.new('ShaderNodeEmission');co=t.nodes.new('ShaderNodeCombineColor')
def ao(dist,k): x=t.nodes.new('ShaderNodeAmbientOcclusion');x.samples=k;x.inputs['Distance'].default_value=dist;return x
A1,A2=ao(1.6,8),ao(.35,6);bv=t.nodes.new('ShaderNodeBevel');bv.samples=4;bv.inputs['Radius'].default_value=.05;ge=t.nodes.new('ShaderNodeNewGeometry')
dt=t.nodes.new('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';t.links.new(bv.outputs[0],dt.inputs[0]);t.links.new(ge.outputs['True Normal'],dt.inputs[1])
r1=t.nodes.new('ShaderNodeMapRange');r1.inputs[1].default_value=.98;r1.inputs[2].default_value=.8;t.links.new(dt.outputs['Value'],r1.inputs[0])
mu=t.nodes.new('ShaderNodeMath');mu.operation='MULTIPLY';t.links.new(r1.outputs[0],mu.inputs[0]);t.links.new(A2.outputs['AO'],mu.inputs[1])
r2=t.nodes.new('ShaderNodeMapRange');r2.inputs[1].default_value=.75;r2.inputs[2].default_value=.25;t.links.new(A2.outputs['AO'],r2.inputs[0])
for i,x in enumerate((A1.outputs['AO'],mu.outputs[0],r2.outputs[0])):t.links.new(x,co.inputs[i])
t.links.new(co.outputs[0],em.inputs[0]);t.links.new(em.outputs[0],on.inputs[0])
parts=[];tri={}
def near_obj(name,k,origin=None):
    o,sl=obj(name,low[k],[near,clear],origin);o.data.polygons.foreach_set('material_index',np.isin(sl,GLASS).astype(int));parts.append(o);return o
oo=near_obj('near','out');ii=near_obj('inside','in') if 'in' in low else None
for k in low:
    if k[:2]=='mv': g=J['names'][int(k[2:])];near_obj('part_'+g.replace('.','_'),k,np.array(J['piv'][g])[:3,3])
sc.cycles.samples=6
for o,nm,size in ((oo,'bake',1024),(ii,'inside_bake',1024)):
    if o is None:continue
    unwrap(o,'UV_bake',.0025);i=target(near,size);ig=target(clear,8);only(o);bpy.ops.object.bake(type='EMIT',margin=5)
    Image.fromarray((np.clip(px(i)[...,:3],0,1)*255+.5).astype('u1')).filter(ImageFilter.GaussianBlur(.6)).save(f'{OUT}/{n}_{nm}.png');bpy.data.images.remove(i)
    o.data.uv_layers.active=o.data.uv_layers['UVMap']
for o in parts:
    if len(o.data.uv_layers)<2: u=o.data.uv_layers.new(name='UV_bake');u.data.foreach_set('uv',np.full(len(u.data)*2,-1.,'f4'))
oo.name=oo.data.name=n+'_LOD0';o1.name=o1.data.name=n+'_LOD1';o2.name=o2.data.name=n+'_LOD2'
c,_=obj('solid',COL,None,colour=False,smooth=False)
only(*[o for o in sc.objects])
bpy.ops.export_scene.fbx(filepath=f'{OUT}/{n}.fbx',use_selection=True,object_types={'MESH'},apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',bake_space_transform=True,mesh_smooth_type='FACE',use_tspace=False,path_mode='STRIP',bake_anim=False,colors_type='LINEAR')
bpy.ops.wm.save_as_mainfile(filepath=f'/tmp/w/art/{n}.blend',compress=True) if 0 else None
info=dict(raw=J['raw'],near=len(oo.data.polygons),inside=len(ii.data.polygons) if ii else 0,parts=sum(len(o.data.polygons) for o in parts if o.name[:5]=='part_'),medium=len(o1.data.polygons),far=len(o2.data.polygons),solid=len(c.data.polygons),fixed=J['fixed'],size=[round(float(x),2) for x in np.ptp(P.reshape(-1,3),0)],lo=[round(float(x),2) for x in P.reshape(-1,3).min(0)],moving=[o.name for o in parts if o.name[:5]=='part_'])
json.dump(info,open(f'/tmp/w/art/{n}.json','w'));print('OK',n,{k:info[k] for k in('raw','near','inside','parts','medium','far','solid')},round(time.time()-T0),flush=True)
