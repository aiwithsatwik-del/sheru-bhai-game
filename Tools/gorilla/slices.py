import bpy,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath='sheru_body_300k.glb')
o=[o for o in bpy.data.objects if o.type=='MESH'][0];M=np.array(o.matrix_world);v=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]
f=np.array([p.vertices[:] for p in o.data.polygons]);np.savez('body.npz',v=v,f=f)
from PIL import Image
im=Image.new('L',(1500,900),255)
for k,(a,b,sel) in enumerate([(0,2,np.abs(v[:,0])<.02),(0,2,np.abs(np.abs(v[:,0])-.12)<.01),(1,2,np.ones(len(v),bool))]):
    p=v[sel]
    if k<2: x,z=p[:,1],p[:,2]
    else: q=np.abs(p[:,2]-1.55)<.01;x,z=p[q][:,0],p[q][:,1]+1.6
    for X,Z in zip(x,z):
        i,j=int(k*500+250+X*700),int(880-(Z-.9)*760)
        if 0<=i<1500 and 0<=j<900: im.putpixel((i,j),0)
from PIL import ImageDraw
d=ImageDraw.Draw(im)
for z in np.arange(.9,2.05,.1): j=int(880-(z-.9)*760);d.line((0,j,1000,j),fill=210);d.text((2,j),f'{z:.1f}')
im.save('sl.png')
