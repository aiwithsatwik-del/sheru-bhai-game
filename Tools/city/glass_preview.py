"""PC validation of the shipped buffers with a six-face district capture.
Run from repository root with numpy, Pillow and moderngl.
"""
from pathlib import Path
import struct
import numpy as np
from PIL import Image
import moderngl as gl
base=Path('Game/Assets/Resources/City/Rail')
output=Path('Docs/Art/G336')
output.mkdir(exist_ok=True,parents=True)
def read(file):
 b=file.read_bytes()
 v,n=struct.unpack_from('<ii',b)
 assert 3<=v<=65535 and n%3==0 and len(b)==8+35*v+2*n
 a=np.frombuffer(b,dtype='<f4',offset=8,count=v*8).reshape(v,8)
 t=np.frombuffer(b,dtype='<u2',offset=8+35*v)
 assert t.max()<v and np.isfinite(a).all()
 return a,t
files=list(base.glob('*.railmesh'))
for f in files:read(f)
print(len(files),'buffers passed')
ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'])
ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 330
uniform mat4 matrix;
in vec3 position, normal;
in vec2 st;
out vec2 uv;
out vec3 p,n;
void main(){
 p=position; n=normal; uv=st;
 gl_Position=matrix*vec4(p,1);
}""",fragment_shader="""#version 330
in vec2 uv;in vec3 n,p;
uniform vec3 eye;
uniform float night,reflection;
uniform sampler2D dayMap,nightMap,surface;
uniform samplerCube capture;
out vec4 frag;
void main(){
 vec3 v=normalize(eye-p);
 vec3 N=normalize(n);
 if(dot(N,v)<0.)N=-N;
 vec3 sun=normalize(vec3(-.6,.8,.52));
 vec3 sky=mix(vec3(.33,.60,.87),vec3(.01,.024,.072),night);
 vec3 horizon=mix(vec3(.73,.84,.90),vec3(.090,.112,.17),night);
 vec3 haze=mix(horizon,sky,smoothstep(-.08,.6,-v.y));
 vec3 rgb;
 if(length(n)<.25){rgb=haze;}
 else if(abs(N.y)>.68){
  rgb=mix(vec3(.19,.215,.265),vec3(.027,.036,.058),night);
 }else{
  vec3 mask=texture(surface,uv).rgb;
  float m=mask.r,r=mask.g,glass=mask.b;
  vec3 a=pow(texture(dayMap,uv).rgb,vec3(2.2));
  vec3 b=pow(texture(nightMap,uv).rgb,vec3(2.2));
  vec3 pigment=mix(a,b*.43,night);
  vec3 ray=reflect(-v,N);
  float edge=1.-clamp(dot(N,v),0.,1.);
  vec3 env=mix(a,b,night);
  if(reflection>.5)env=pow(textureLod(capture,ray,4.*r).rgb,vec3(2.2));
  vec3 f0=mix(vec3(.04),pigment,m);
  vec3 f=mix(f0,vec3(1.-r),pow(edge,4.));
  vec3 key=mix(vec3(1.16,1.04,.91),vec3(.05,.08,.12),night);
  vec3 amb=mix(vec3(.43,.52,.62),vec3(.055,.082,.16),night);
  rgb=pigment*(1.-m)*(amb+key*max(dot(N,sun),0.))+f*env;
  rgb=mix(rgb,env,glass*(.52+.32*edge*edge));
  float occupancy=fract(sin(dot(floor(uv*vec2(8,4)),vec2(27.3,31.11)))*3567.513);
  rgb+=b*mix(.43,1.22,smoothstep(.12,.65,occupancy))*night*(.36+glass*.63);
  rgb=mix(rgb,haze,1.-exp(-length(eye-p)*.00076));
 }
 frag=vec4(pow(max(rgb,vec3(0)),vec3(1./2.2)),1.);
}""")
# Bake linear metallic, perceptual roughness, glazing coverage in UV space.
y,x=np.mgrid[:512,:512]+.5
q=(x%64)/64;h=(y%128)/128
glass=(np.minimum(q,1-q)>.036)&(h>.112)&(h<.855)
mask=np.stack((np.where(glass,.11,.78),np.where(glass,.135,.44),glass),axis=-1)
Image.fromarray((mask[::-1]*255).round().astype('uint8')).save(base/'Surface.png')
tex=[]
for i,name in enumerate(['Day','Night','Surface']):
 im=Image.open(base/(name+'.png')).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 t=ctx.texture(im.size,3,im.tobytes());t.build_mipmaps();t.anisotropy=4
 t.use(i);tex.append(t)
 prog[['dayMap','nightMap','surface'][i]].value=i
prog['capture'].value=3
def place(name,x,z,height=1,scale=1):
 a,t=read(base/(name+'0.railmesh')); v=a[t]
 v[:,:3]*=(scale,height,scale);v[:,:3]+=(x,0,z)
 return v
centre=place('office',0,0)
others=[place('tower',x,z,h,s) for x,z,h,s in [
 (-57,12,.29,.73),(-29,-91,.82,1),(34,-79,1,.88),(103,16,.34,.92),
 (-72,89,.77,.8),(-16,106,.48,.97),(44,95,.69,.83),(105,96,.49,1.2)]]
others.extend([place('office',68,-31,.88,.85),place('office',88,56,1.25,.74)])
for axis in range(3):
 for sign in [1,-1]:
  panel=np.zeros((6,8),'f')
  panel[:,axis]=sign*520
  panel[:,(axis+1)%3]=np.array([-1,1,1,1,-1,-1])*520
  panel[:,(axis+2)%3]=np.array([-1,-1,1,1,1,-1])*520
  if axis==1 and sign==-1:panel[:,1]=-.1;panel[:,4]=1
  others.append(panel)
def vao(items):
 return ctx.vertex_array(prog,[(ctx.buffer(np.concatenate(items).astype('f').tobytes()),'3f 3f 2f','position','normal','st')])
hood=vao(others);scene=vao([centre]+others)
def unit(x):return x/np.linalg.norm(x)
def render(fb,geo,eye,forward,up,fov):
 w,h=fb.size;fb.use();fb.clear(.1,.1,.1,depth=1)
 d=unit(np.array(forward));right=unit(np.cross(d,up));u=np.cross(right,d)
 view=np.eye(4);view[:3,:3]=np.stack((right,u,-d));view[:3,3]=-view[:3,:3]@eye
 focal=1/np.tan(np.radians(fov/2))
 mat=np.array([[focal*h/w,0,0,0],[0,focal,0,0],[0,0,-1.00015,-.2],[0,0,-1,0]])
 prog['matrix'].write((mat@view).T.astype('f').tobytes());prog['eye'].value=tuple(eye)
 geo.render()
 return fb.read(components=3,alignment=1)
cube=ctx.texture_cube((256,256),3);cube.use(3)
fb=ctx.simple_framebuffer((256,256));full=ctx.simple_framebuffer((1920,1080))
for night in [0,1]:
 prog['night'].value=night;prog['reflection'].value=0
 for i,d in enumerate(np.vstack([np.eye(3),-np.eye(3)])[[0,3,1,4,2,5]]):
  up=(0,0,d[1]) if d[1]!=0 else (0,-1,0)
  cube.write(i,render(fb,hood,(0,32,21),d,up,90))
 cube.build_mipmaps();cube.use(3)
 prog['reflection'].value=1
 for index,eye in enumerate([(18,30,32),(-16,29,32)]):
  b=render(full,scene,eye,np.array([0,34,0])-eye,(0,1,0),46)
  name=['day','night'][night]+str(index)
  Image.frombytes('RGB',full.size,b).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(output/(name+'.jpg'),quality=95)
