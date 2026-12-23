import sys,json;sys.argv=['x','view'];sys.path.insert(0,'/tmp/w')
src=open('/tmp/w/fin.py').read();exec(src[:src.index("import subprocess")])
import os
q=L['part']==0;V=L['V'][q];u=np.unique(V);re=np.zeros(len(L['P']),int);re[u]=np.arange(len(u));o=mesh(L['P'][u],re[V],'b');o.data.uv_layers.new(name='UVMap').data.foreach_set('uv',L['uv'][q].astype(np.float32).ravel());o.data.materials.append(m)
for f in ('clay','color','id'):os.makedirs(f'/tmp/w/out/kit/guides_{f}',exist_ok=True)
D={'front':((0,1,0),(0,0,1),2.06,1),'back':((0,1,0),(0,0,-1),2.06,1),'left':((0,1,0),(1,0,0),2.06,.6),'right':((0,1,0),(-1,0,0),2.06,.6),'face':((.012,1.79,0),(0,0,1),.46,6)}
J={}
for n,(c,d,sp,pr) in D.items():
    d_=np.array(d,float);r=np.cross([0,1,0],d_);J[n]=dict(center=c,right=r.tolist(),up=[0,1,0],toward_camera=d_.tolist(),span=sp,priority=pr)
json.dump(J,open('/tmp/w/out/kit/views.json','w'),indent=1)
mats={}
c=bpy.data.materials.new('clay');c.use_nodes=True;t=c.node_tree;pb=t.nodes['Principled BSDF'];pb.inputs['Base Color'].default_value=(.62,.62,.62,1);pb.inputs['Roughness'].default_value=.8
ti=t.nodes.new('ShaderNodeTexImage');ti.image=bpy.data.images.load('/tmp/w/out/sheru_normal.png');ti.image.colorspace_settings.name='Non-Color';nm=t.nodes.new('ShaderNodeNormalMap');t.links.new(ti.outputs[0],nm.inputs['Color']);t.links.new(nm.outputs[0],pb.inputs['Normal']);mats['clay']=(c,16)
for k,f in (('color','/tmp/w/out/sheru_basecolor_starter.png'),('id','/tmp/w/out/kit/sheru_id.png')):
    e=bpy.data.materials.new(k);e.use_nodes=True;t=e.node_tree;ti=t.nodes.new('ShaderNodeTexImage');ti.image=bpy.data.images.load(f);em=t.nodes.new('ShaderNodeEmission');t.links.new(ti.outputs[0],em.inputs[0]);t.links.new(em.outputs[0],t.nodes['Material Output'].inputs[0]);mats[k]=(e,4)
s.world.node_tree.nodes['Background'].inputs[1].default_value=.6;s.render.film_transparent=True
for k,(mt,sa) in mats.items():
    o.data.materials[0]=mt;s.cycles.samples=sa
    for n,(cc,d,sp,pr) in D.items():
        f=f'/tmp/w/out/kit/guides_{k}/{n}.png';shot(cc,d,sp,f,(2048,2048));a=Image.open(f).convert('RGBA');b=Image.new('RGBA',a.size,(255,255,255,255));b.alpha_composite(a);b.convert('RGB').save(f)
