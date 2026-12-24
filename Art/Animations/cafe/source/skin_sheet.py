"""Triangle preview from the seated animation review tool."""
import bpy
from mathutils import Vector
import numpy as np
import zlib
import struct


def png(path, image):
    def chunk(tag, data):
        return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data))
    h,w,_=image.shape
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',w,h,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in image),4))+chunk(b'IEND',b''))


def points(o):
    mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v = np.empty(3*len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get('co',v)
    transform = np.asarray(o.matrix_world)
    return v.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]


def model():
    objects, faces, rgb = [], [], []
    offset = 0
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.hide_render:
            continue
        objects.append(o)
        mesh=o.data
        mesh.calc_loop_triangles()
        tri=mesh.loop_triangles
        ids=np.empty(len(tri)*3,np.int32)
        tri.foreach_get('vertices', ids)
        faces.append(ids.reshape(-1,3)+offset)
        offset+=len(mesh.vertices)
        mat=mesh.materials[0]
        node=next((n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and
                   n.image.colorspace_settings.name=='sRGB'),None)
        if node and mesh.uv_layers.active:
            image=node.image
            texels=np.empty(len(image.pixels),np.float32)
            image.pixels.foreach_get(texels)
            w,h=image.size
            uvdata=mesh.uv_layers.active.data
            uv=np.empty(len(uvdata)*2,np.float32)
            uvdata.foreach_get('uv',uv)
            tri.foreach_get('loops',ids)
            uv=uv.reshape(-1,2)[ids.reshape(-1,3)].mean(axis=1)%1
            rgb.append(texels.reshape(h,w,-1)[(uv[:,1]*h).astype(int),(uv[:,0]*w).astype(int),:3]*255)
        else:
            rgb.append(np.tile([90,91,98] if 'Body' in o.name else [205,159,77],(len(tri),1)))
    return objects,np.vstack(faces),np.vstack(rgb)


def render(v,ids,rgb,eye,w,h):
    # Project, then sample pixel centres by barycentric coordinates and
    # depth-sort overlapping fragments. Work from both sides of the triangles.
    d=Vector(eye).normalized()
    x=Vector((0,0,1)).cross(d).normalized()
    m=np.array([x,-d.cross(x),d])
    p=(v-(0,0,.925))@m.T*(h/1.99)+(w*.5,h*.5,0)
    a=p[ids]
    normal=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    light=np.abs(normal@np.array([-.35,-.62,.7]))/np.maximum(np.linalg.norm(normal,axis=1),1.e-10)
    rgb=(rgb*(.57+light[:,None]*.58)).clip(0,255).astype(np.uint8)
    left,top=np.maximum(0,np.ceil(a[:,:,:2].min(axis=1))).astype(int).T
    right,bottom=np.minimum([w-1,h-1],np.floor(a[:,:,:2].max(axis=1))).astype(int).T
    count=(right-left+1).clip(0)*(bottom-top+1).clip(0)
    pix=np.repeat(np.arange(len(count)),count)
    i=np.arange(len(pix))-np.repeat(count.cumsum()-count,count)
    width=(right-left+1)[pix]
    x=left[pix]+i%width
    y=top[pix]+i//width
    u,v,z=a[pix,0].T
    du,dv,dz=(a[pix,1]-a[pix,0]).T
    eu,ev,ez=(a[pix,2]-a[pix,0]).T
    denom=du*ev-eu*dv
    with np.errstate(divide='ignore',invalid='ignore'):
        s=((x-u)*ev-(y-v)*eu)/denom
        t=((y-v)*du-(x-u)*dv)/denom
        ok=(s>=0)&(t>=0)&(s+t<=1)
    depth=z[ok]+s[ok]*dz[ok]+t[ok]*ez[ok]
    order=depth.argsort()
    canvas=np.full((h,w,3),(208,215,219),np.uint8)
    canvas[int(h*.945):]=(181,193,197)
    canvas[y[ok][order],x[ok][order]]=rgb[pix[ok][order]]
    return canvas
