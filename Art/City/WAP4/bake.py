"""Offscreen six-way bake and welded per-material simplification for the supplied WAP-4.
Run with Python, moderngl, numpy, fast-simplification, scipy and Pillow.
"""
import sys,json
from pathlib import Path
import numpy as np
import moderngl as gl
from PIL import Image
from scipy import ndimage as nd
import fast_simplification as qem
folder=Path(sys.argv[1])
out=Path('Art/City/WAP4')
out.mkdir(exist_ok=True,parents=True)
doc=json.loads((folder/'scene.gltf').read_text())
raw=(folder/'scene.bin').read_bytes()
def take(i):
    a=doc['accessors'][i]
    v=doc['bufferViews'][a['bufferView']]
    dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    k={'VEC3':3,'VEC2':2,'SCALAR':1}[a['type']]
    b=v.get('byteOffset',0)+a.get('byteOffset',0)
    item=np.dtype(dtype).itemsize
    return np.ndarray((a['count'],k),dtype,raw,b,(v.get('byteStride',k*item),item))
parts=[]
for i,m in enumerate(doc['meshes']):
    p=m['primitives'][0]
    k=p['material']
    a=p['attributes']
    v=take(a['POSITION'])
    n=take(a['NORMAL'])
    uv=take(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((len(v),2))
    idx=take(p['indices']).reshape(-1,3).astype('i')
    parts.append((v,n,uv,idx,k))
lo=np.min([v.min(0) for v,*_ in parts],0)
hi=np.max([v.max(0) for v,*_ in parts],0)
mid=(lo+hi)/2
span=hi-lo
print('bounds',lo,hi,span)
ctx=gl.create_standalone_context()
ctx.enable(gl.DEPTH_TEST)
program=ctx.program(vertex_shader="""#version 330
in vec3 p; in vec3 n; in vec2 uv;
uniform mat3 basis;
uniform vec3 centre,scale;
out vec2 coords;
out vec3 normal;
void main(){
 gl_Position=vec4(basis*((p-centre)*scale),1);
 normal=n;coords=uv;
}
""",fragment_shader="""#version 330
in vec2 coords;in vec3 normal;
uniform vec3 tint;
uniform sampler2D colour;
uniform float lit;
out vec4 screen;
void main(){
 vec3 c=tint.r<0?texture(colour,coords).rgb:tint;
 float key=dot(normalize(normal),normalize(vec3(.5,-.6,.7)));
 screen=vec4(c*(1+lit*(.61*max(0,key)-.22)),1);
}
""")
def texture(img):
    tex=ctx.texture(img.size,3,img.tobytes())
    tex.build_mipmaps()
    tex.use()
    return tex
orig=texture(Image.open(folder/doc['images'][0]['uri']).convert("RGB"))
def vao(v,n,uv,f,c):
    buf=ctx.buffer(np.column_stack([v,n,uv]).astype('f').tobytes())
    index=ctx.buffer(f.astype('i').tobytes())
    return ctx.vertex_array(program,[(buf,'3f 3f 2f','p','n','uv')],index),c
source=[vao(v,n,uv,f,[(.54,.55,.57),(-1.,)*3,(.155,.16,.177),(.125,.35,.51)][k]) for v,n,uv,f,k in parts]
def render(geometry,basis,size,scale,lit):
    depth=ctx.depth_texture(size)
    fb=ctx.framebuffer([ctx.texture(size,4)],depth)
    fb.use()
    fb.clear(.78,.84,.9,0)
    program['basis'].write(np.array(basis,'f').T.copy().tobytes())
    program['scale'].value=tuple(scale)
    program['centre'].value=tuple(mid)
    program['lit'].value=lit
    for obj,c in geometry:
        program['tint'].value=c
        obj.render()
    w,h=size
    image=np.frombuffer(fb.read(components=4,alignment=1),np.uint8).reshape(h,w,4).copy()
    z=np.frombuffer(depth.read(),dtype='f').reshape(h,w).copy()
    fb.release();depth.release()
    return image,z
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-8)
def view(geometry):
    axis=unit(np.array([.94,-1.1,.36]))
    x=unit(np.cross([0,0,1],axis))
    y=np.cross(axis,x)
    return render(geometry,np.array([x,y,-axis])*np.array([1,2.13,.7])[:,None],(1080,480),np.ones(3)*.085,1)[0][::-1,:,:3]
def axis(i):return np.eye(3)[abs(i)-1]*np.sign(i)
rects=[(0,0,1704,550,2,3,-1),(0,552,1704,550,-2,3,1),
 (1706,0,342,550,-1,3,-2),(1706,552,342,550,1,3,2),
 (0,1104,2048,470,2,-1,-3),(0,1576,2048,472,2,1,3)]
def bake():
    base=np.zeros((2048,2048,3),np.uint8)
    packed=np.zeros_like(base)
    norm=np.zeros_like(base)
    for x,y,w,h,u,v,d in rects:
        img,z=render(source,[axis(u),axis(v),axis(d)],(w,h),1.92/span,0)
        ok=img[:,:,3]>0
        ij=nd.distance_transform_edt(~ok,return_distances=False,return_indices=True)
        rgb=img[tuple(ij)][:,:,:3]
        dist=z[tuple(ij)]*span[abs(d)-1]/.96
        normal=nd.gaussian_filter(dist,1)
        dy,dx=np.gradient(normal)
        dx*=w/span[abs(u)-1]
        dy*=h/span[abs(v)-1]
        bump=unit(np.stack([np.clip(dx,-.65,.65),-np.clip(dy,-.65,.65),np.ones_like(dx)],axis=2))
        occ=1-np.clip((dist-nd.gaussian_filter(dist,7))*.89,0,.44)
        dst=np.s_[y:y+h,x:x+w]
        base[dst]=rgb
        norm[dst]=((bump+1)*127.5).astype(np.uint8)
        packed[dst]=np.stack([occ*255,np.where(rgb.mean(2)>70,138,208),np.where(rgb.mean(2)>70,96,22)],axis=2).astype(np.uint8)
    for y,shade in [(1200,40),(1300,142)]:
        base[y:y+28,:28]=[shade,shade+2,shade+4]
        packed[y:y+28,:28]=[255,152,104]
        norm[y:y+28,:28]=[128,128,255]
    for a,k in [(base,'basecolor'),(packed,'orm'),(norm,'normal')]:
        Image.fromarray(a).save(out/(k+'.png'))
    return texture(Image.fromarray(base))
def simplify(k,budget):
    points=[];indices=[]
    offset=0
    for j,(v,n,uv,f,slot) in enumerate(parts):
        if slot!=k or 21<=j<=32:continue
        points.append(v)
        indices.append(f+offset)
        offset+=len(v)
    v,remap=np.unique(np.concatenate(points).round(5),axis=0,return_inverse=True)
    f=remap.ravel()[np.concatenate(indices)]
    p,s=qem.simplify(v.astype('d'),f.astype('i'),target_count=min(budget,len(f)),agg=7.)
    # A continuous contact bar is rebuilt below instead of keeping collapsed wires.
    if k in (0,2):s=s[p[s,2].max(axis=1)<5.40]
    return p,s
def wheel(j,n):
    v=parts[j][0]
    c=(v.min(0)+v.max(0))/2
    r=(v.max(0)-v.min(0))/2
    angle=np.arange(n)*np.pi*2/n
    points=[];idx=[]
    for x,radius in [(-1,.87),(-.7,1),(.73,1),(1,.87)]:
        for t in angle:points.append(c+r*[x,radius*np.cos(t),radius*np.sin(t)])
    for i in range(n):
        for k in range(3):
            a=k*n+i;b=k*n+(i+1)%n
            idx.extend([[a,b,b+n],[a,b+n,a+n]])
        if 0<i<n-1:idx.extend([[0,i+1,i],[3*n,3*n+i,3*n+i+1]])
    return np.array(points),np.array(idx)
def surface(v,f):
    t=v[f]
    cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    valid=np.linalg.norm(cross,axis=1)>1e-8
    t=t[valid]
    normal=unit(cross[valid])
    choice=np.argmax(normal@np.stack([-axis(r[-1]) for r in rects]).T,axis=1)
    centre=t.mean(1)
    cab=(np.abs(centre[:,0]-mid[0])<1.51)&(centre[:,2]>3.35)&(centre[:,2]<4.5)
    choice[cab&(centre[:,1]<1.7)]=3
    choice[cab&(centre[:,1]>hi[1]-1.7)]=2
    uv=np.zeros((len(t),3,2))
    for i,(x,y,w,h,u,s,d) in enumerate(rects):
        m=choice==i
        rel=(t[m]-mid)/span
        uv[m]=([x,y]+(rel@np.stack([axis(u),axis(s)]).T*.96+.5)*[w,h])/2048
    return t.reshape(-1,3),np.repeat(normal,3,axis=0),uv.reshape(-1,2)
def shell():
    # Closed bevel rings with rake at both cab windows.
    pts=[]
    for z,w,a in [(1.34,1.64,.50),(1.53,1.83,.44),(2.18,1.86,.37),(2.32,1.84,.46),(3.61,1.84,.89),(4.43,1.83,1.28),(4.61,1.66,1.38),(4.73,1.38,1.41)]:
        for x,y in [(-w+.26,a),(w-.26,a),(w,a+.29),(w,hi[1]-a-.29),(w-.26,hi[1]-a),(-w+.26,hi[1]-a),(-w,hi[1]-a-.29),(-w,a+.29)]:
            pts.append([mid[0]+x,y,z])
    idx=[]
    for h in range(7):
        for i in range(8):
            a=h*8+i;b=h*8+(i+1)%8
            idx.extend([[a,b,b+8],[a,b+8,a+8]])
    for i in range(1,7):idx.extend([[0,i+1,i],[56,56+i,57+i]])
    return np.array(pts),np.array(idx)
def frame(detail):
    pts=[];idx=[]
    def box(x,y,z,w,l,h,angle=0):
        start=len(pts)
        for k in (-1,1):
            for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                pts.append([mid[0]+x+i*w*.5,y+(j*l*np.cos(angle)-k*h*np.sin(angle))*.5,z+(j*l*np.sin(angle)+k*h*np.cos(angle))*.5])
        for q in [[0,3,2,1],[4,5,6,7]]+[[i,(i+1)%4,(i+1)%4+4,i+4] for i in range(4)]:
            a,b,c,d=[start+i for i in q];idx.extend([[a,b,c],[a,c,d]])
    box(0,mid[1],1.31,3.18,22.7,.40)
    box(0,mid[1],.78,2.63,3.62,.93)
    for end in (1,-1):
        def y(t):return t if end==1 else hi[1]-t
        box(0,y(4.99),1.13,2.48,6.63,.70)
        box(0,y(.77),.97,2.55,.41,.74)
        for s in (-1,1):
            box(s*1.47,y(5.03),.93,.29,6.43,.39)
            box(s*.94,y(.35),1.21,.38,.57,.22)
            if detail:
                for iy in [2.94,5.03,7.11]:
                    box(s*1.49,y(iy),.72,.27,.54,.44)
                    for j in (-.36,.36):box(s*1.55,y(iy+j),.91,.13,.13,.51)
                for k in range(4):box(s*1.59,y(8.98),.44+.23*k,.36,.70,.065)
                for j in (-.31,.31):box(s*1.57,y(8.98+j),.90,.08,.08,1.04)
            for a,b,c,d in [(5.54,4.91,7.03,5.89),(7.03,5.89,4.07,6.85)]:
                box(s*.38,y((a+c)/2),(b+d)/2,.058,np.hypot(d-b,c-a),.051,np.arctan2(d-b,(c-a)*end))
        box(0,y(4.07),6.86,1.9,.12,.095)
        box(0,y(5.54),4.83,1.25,1.41,.18)
        for iy in (2.92,3.7,8.92,10.3):
            box(0,y(iy),4.99,.22,.22,.53)
            if detail:
                for k in range(4):box(0,y(iy),4.83+k*.102,.34,.34,.042)
    if detail:
        for end in (1,-1):
            def y(t):return t if end==1 else hi[1]-t
            for s in (-1,1):
                for x in (.21,1.39):box(s*x,y(.49),2.81,.035,.05,1.05)
                box(s*.80,y(.46),2.35,1.23,.046,.048)
                for k in range(8):box(s*.8,y(.92+.044*k),3.55+.102*k,1.26,.024,.015)
                for k in range(8):box(s*(k*.165+.126),y(.20),.63,.04,.048,.92)
                for k in range(4):box(s*.69,y(.19),.22+k*.19,1.42,.05,.039)
                for k in range(3):
                    for step in range(8):
                        box(s*1.843,y(4.22+k*2.4),3.72+.036*step, .035,.85,.016)
            box(0,y(.27),1.08,2.92,.13,.12)
    return np.array(pts),np.array(idx)
def save(level,settings):
    blocks=[('body',shell()),('frame',frame(level!='far'))]
    if level=='near':blocks.extend([('metal',simplify(0,4300)),('gear',simplify(2,10500))])
    blocks+=[('wheel_%02d'%(j-20),wheel(j,settings[4])) for j in range(21,33)]
    geometry=[];offset=1
    with (out/f'wap4_{level}.obj').open('w') as file:
        file.write('mtllib wap4.mtl\nusemtl Engine\n')
        for j,(name,(v,f)) in enumerate(blocks):
            p,n,uv=surface(v,f)
            if not len(p):continue
            if name!='body':
                patch=1300 if name=='metal' else 1200
                uv[:]=np.tile(np.array([[8,8],[19,8],[19,19]])+[0,patch],(len(p)//3,1))/2048
            faces=np.arange(len(p)).reshape(-1,3)
            geometry.append(vao(p,n,uv,faces,(-1.,)*3))
            file.write(f'o {name}_{j}\n')
            # Raw coordinates are in modelling units. Centre on the rail plane.
            world=(p-[*mid[:2],lo[2]])*(18.8/span[1])
            np.savetxt(file,world[:,[0,2,1]]*[1,1,-1],fmt='v %.5f %.5f %.5f')
            np.savetxt(file,uv*[1,-1]+[0,1],fmt='vt %.6f %.6f')
            np.savetxt(file,n[:,[0,2,1]]*[1,1,-1],fmt='vn %.4f %.4f %.4f')
            np.savetxt(file,np.repeat(faces+offset,3,axis=1),fmt='f %d/%d/%d %d/%d/%d %d/%d/%d')
            offset+=len(p)
    print(level,(offset-1)//3,'triangles')
    return view(geometry)
(out/'wap4.mtl').write_text('newmtl Engine\nKd 1 1 1\nmap_Kd basecolor.png\n')
images=[view(source)]
atlas=bake()
for name,targets in [('near',(2700,12100,9600,310,24)),('medium',(910,6100,2870,170,10)),('far',(150,1900,620,80,6))]:
    images.append(save(name,targets))
Image.fromarray(np.vstack(images)).save(out/'comparison.jpg',quality=93)
