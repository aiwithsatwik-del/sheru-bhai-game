"""export.py NAME : glb of the close version with materials -> out/NAME/<file>_lod0.glb and a .blend for pictures"""
import sys,os;sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import bpy,numpy as np
from simp import *
from cfg import CFG
name=sys.argv[1];lod=int(sys.argv[2]) if len(sys.argv)>2 else 0;sfx=['','1','2'][lod];cf=CFG[name];f=cf['file']+('','_medium','_far')[lod];out=os.path.abspath(f"out/{name}")
z=None if 'sets' in cf else np.load(f"cache/{name}_final{sfx}.npz");s=np.load(f"cache/{name}_seg.npz");low=np.load(f"cache/{name}_low{sfx}.npz")
bpy.ops.wm.read_factory_settings(use_empty=True)
def tex(m,fn,data):
    t=m.node_tree.nodes.new("ShaderNodeTexImage");t.image=bpy.data.images.load(f"{out}/{fn}.png");t.image.colorspace_settings.name="Non-Color" if data else "sRGB";return t
def paint():
    m=bpy.data.materials.new(cf['mat']+('','_medium','_far')[lod]);m.use_nodes=True;nt=m.node_tree;b=nt.nodes["Principled BSDF"];l=nt.links.new
    l(tex(m,f+"_basecolor",0).outputs[0],b.inputs["Base Color"]);o=tex(m,f+"_orm",1);sp=nt.nodes.new("ShaderNodeSeparateColor");l(o.outputs[0],sp.inputs[0]);l(sp.outputs[1],b.inputs["Roughness"]);l(sp.outputs[2],b.inputs["Metallic"])
    n=nt.nodes.new("ShaderNodeNormalMap");l(tex(m,f+"_normal",1).outputs[0],n.inputs["Color"]);l(n.outputs[0],b.inputs["Normal"])
    if os.path.exists(f"{out}/{f}_emission.png"):l(tex(m,f+"_emission",0).outputs[0],b.inputs["Emission Color"]);b.inputs["Emission Strength"].default_value=1.5
    return m
def glass():
    m=bpy.data.materials.new(cf['mat']+"_glass");m.use_nodes=True;b=m.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=cf.get('glass',(.05,.06,.07,1));b.inputs["Roughness"].default_value=.05;b.inputs["Alpha"].default_value=cf.get('glass_alpha',.5);m.surface_render_method="BLENDED";m.use_backface_culling=False;return m
mp,mg=paint(),glass();mp.use_backface_culling=True
def make(nm,P,N,UV,origin,mats,mi=None,parent=None):
    key=np.c_[np.round((P.reshape(-1,3))*1e5),np.round(N.reshape(-1,3)*50)].astype(np.int64);_,fi,ii=np.unique(key,axis=0,return_index=True,return_inverse=True)
    me=bpy.data.meshes.new(nm);v=P.reshape(-1,3)[fi]-origin;t=ii.reshape(-1,3)
    srt=np.sort(t,1);_,once=np.unique(srt,axis=0,return_index=True);kp=np.zeros(len(t),bool);kp[once]=True;kp&=(srt[:,0]!=srt[:,1])&(srt[:,1]!=srt[:,2]);t=t[kp];UV=UV[kp];N=N[kp];mi=None if mi is None else mi[kp]
    n=len(t);me.vertices.add(len(v));me.vertices.foreach_set("co",v.ravel());me.loops.add(n*3);me.loops.foreach_set("vertex_index",t.ravel());me.polygons.add(n);me.polygons.foreach_set("loop_start",np.arange(n)*3)
    for m in mats:me.materials.append(m)
    me.update(calc_edges=True)
    if mi is not None:me.polygons.foreach_set("material_index",mi)
    me.uv_layers.new(name="UVMap");me.uv_layers[0].data.foreach_set("uv",UV.astype(np.float32).ravel());me.polygons.foreach_set("use_smooth",np.ones(n,bool));me.normals_split_custom_set(N.reshape(-1,3).tolist())
    o=bpy.data.objects.new(nm,me);o.location=origin if parent is None else np.array(origin)-np.array(parent.location);o.parent=parent;bpy.context.collection.objects.link(o);return o
def shade_all(q,ang=40):
    v,t,ok=weld(q);t=t[ok];q=q[ok];return q,vnorm(v,t)[t]
if __name__=="__main__":
    A=s['A'];ra=np.radians(24.5);PN=cf['parts'];tot=0
    st=np.array([0,A[0][0]+np.sin(ra)*.45+.075*1,A[0][1]+np.cos(ra)*.45]) # point on the steering axis
    org=[np.zeros(3),st,np.array([0,*A[0]]),np.array([0,*A[1]])];ob={}
    gq,gn=shade_all(low['p4'].astype(float))
    for k in(0,1,2,3):
        m=z['PT']==k;P,N,UV=z['P'][m],z['N'][m],z['UV'][m];mats=[mp];mi=None
        if k==0:P=np.concatenate([P,gq]);N=np.concatenate([N,gn]);UV=np.concatenate([UV,np.zeros((len(gq),3,2))]);mats=[mp,mg];mi=np.r_[np.zeros(m.sum(),int),np.ones(len(gq),int)]
        ob[k]=make(PN[k]+f"_LOD{lod}",P,N,UV,org[k],mats,mi,ob.get(1) if k==2 else None);tot+=len(ob[k].data.polygons)
    print("triangles",tot)
    bpy.ops.export_scene.gltf(filepath=f"{out}/{cf['file']}_lod{lod}.glb",export_format="GLB",export_image_format="NONE" if 0 else "JPEG",export_jpeg_quality=92)
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{cf['file']}_lod{lod}.blend")
