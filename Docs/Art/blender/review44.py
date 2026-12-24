"""Full-rate tri-view reviewer for skinned 30 Hz samples. Requires moderngl and FFmpeg."""
import numpy as np,moderngl as gl,sys,os,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
tmp=Path(os.environ['TEMP'])/'ride33';spec=json.loads((tmp/'spec.json').read_text())
dest=tmp/sys.argv[1];dest.mkdir(exist_ok=True)
ctx=gl.create_standalone_context()
size=int(os.getenv('REVIEW_SIZE','288'))
target=ctx.simple_framebuffer((size*3,size));target.use();ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 330
in vec3 p;in vec3 color;in vec2 uv;in vec4 bone;in vec4 weight;
uniform mat4 skin[56];uniform mat3 view;uniform float scale;uniform vec3 offset;
out vec3 col;out vec2 st;out vec3 pt;
void main(){
 mat4 m=skin[int(bone.x)]*weight.x+skin[int(bone.y)]*weight.y+skin[int(bone.z)]*weight.z+skin[int(bone.w)]*weight.w;
 pt=(m*vec4(p,1)).xyz;
 st=uv;col=color;
 vec3 v=view*(pt-offset)*scale;
 gl_Position=vec4(v.xy,v.z*.28,1.);
}""",fragment_shader="""#version 330
uniform sampler2D tex;
in vec3 col;in vec2 st;in vec3 pt;out vec4 frag;
void main(){
 vec3 n=normalize(cross(dFdx(pt),dFdy(pt)));
 float a=max(0.,dot(n,normalize(vec3(.58,-.65,.74))));
 float b=max(0.,dot(n,normalize(vec3(-.66,.43,.52))));
 vec3 paint=col*texture(tex,st).rgb;
 frag=vec4(paint*(vec3(.55,.58,.63)+a*vec3(.61,.58,.53)+b*vec3(.4,.42,.46)),1.);
}""")
def geo(which):
 arr=[]
 for path in json.loads((tmp/(which+'.json')).read_text()):
  if which=='guard' and path not in ('guard0.npz','guard1.npz'):continue
  d=np.load(tmp/path)
  if which=='rig' and 'LOD0' not in str(d['label']):continue
  f=d['F'];attr=np.concatenate([d['P'][f],d['C'],d['U'],d['B'][f],d['W'][f]],axis=2)
  arr.append(attr.reshape(-1,16))
 vbo=ctx.buffer(np.concatenate(arr).astype('f4').tobytes())
 return ctx.vertex_array(prog,[(vbo,'3f 3f 2f 4f 4f','p','color','uv','bone','weight')])
showguard=os.getenv('CHECK_GUARD')=='1'
actor=geo('guard' if showguard else 'rig')
im=Image.open(tmp/('guardgorilla_bodyguard_basecolor.png' if showguard else 'rigbc1k.png')).convert('RGB').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
atlas=ctx.texture(im.size,3,im.tobytes());atlas.build_mipmaps()
from hold44 import prop
white=ctx.texture((1,1),3,b'\xff'*3)
def objectBuffer(name):
 rows=[]
 def box(x,y,z,a,b,c,rgb):
  pts=[np.array([x+i*a*.5,y+j*b*.5,z+k*c*.5]) for i in (-1,1) for j in (-1,1) for k in (-1,1)]
  for i,j,k,l in [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]:
   for v in (i,j,k,i,k,l):rows.append([*pts[v],*rgb,0,0,0,0,0,0,1,0,0,0])
 gold=(.94,.68,.22);black=(.064,.065,.076)
 if name.startswith('phone'):
  box(0,0,0,.085,.18,.011,black);box(0,0,.006,.077,.168,.0014,(.4,.72,1))
  box(.021,.066,-.006,.032,.034,.003,gold)
 elif name=='keys_spin':
  box(0,0,0,.034,.062,.014,black);box(0,.008,0,.02,.02,.016,gold);box(0,.055,0,.009,.05,.003,(.84,.85,.89))
 else:
  box(0,-.2,0,.09,.31,.44,(.28,.13,.06));box(0,-.13,0,.094,.008,.444,gold)
  box(0,0,0,.02,.018,.13,black)
  for s in [-1,1]:
   box(0,-.024,s*.06,.02,.05,.014,gold);box(0,-.09,s*.16,.096,.05,.035,gold)
 buf=ctx.buffer(np.array(rows,'f4').tobytes())
 return ctx.vertex_array(prog,[(buf,'3f 3f 2f 4f 4f','p','color','uv','bone','weight')])

def draw(name,skin,meta):
 vertical=1.
 scale=.791 if name.startswith('kick_') else .88
 target.clear(.179,.23,.285,1)
 prog['scale'].value=scale;prog['offset'].value=(0,0,vertical)
 if showguard:skin=np.concatenate((skin,np.tile(np.eye(4),(56-len(skin),1,1))))
 prog['skin'].write(np.ascontiguousarray(skin.transpose(0,2,1),'f4').tobytes())
 for j,theta in enumerate([0,-np.pi/2,np.pi]):
  ctx.viewport=(j*size,0,size,size)
  t=theta-np.radians(meta[0]);c,s=np.cos(t),np.sin(t)
  prog['view'].write(np.array([[c,-s,0],[0,0,1],[s,c,0]],'f4').T.tobytes())
  atlas.use();actor.render()
  if visible:
   white.use();item.render()
 image=Image.frombytes('RGB',(size*3,size),target.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 pen=ImageDraw.Draw(image);y=int(size*.5*(1+vertical*scale));pen.line((0,y,3*size,y),(129,150,165))
 for j in range(3):
  pen.line((j*size,0,j*size,size),(74,91,107));pen.text((j*size+7,5),['FRONT','SIDE','BACK'][j],fill=(193,209,222))
 for k in range(-20,20):
  x=size*1.5+(.25*k-meta[1])*size*.5*scale
  if size<x<2*size:pen.line((x,y+1,x,y+6),(190,178,126))
 pen.text((size*.32,5),name,fill=(255,206,107))
 return image
for name in sys.argv[2:] or list(spec)[list(spec).index('phone_take_out'):]:
 d=np.load(tmp/(name+('_guard' if showguard else '')+'.npz'));n,loop,*_=spec[name];count=n+int(not loop)
 item=objectBuffer(name)
 file=dest/(name+'.mp4')
 proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size*3}x{size}','-r','30','-i','-','-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(file)],stdin=subprocess.PIPE)
 frames=[];W=d['W'];S=d['skin'];meta=d['meta']
 for i in range(count):
  visible,c,m=prop(name,i,W[i]);skin=S[i].copy();skin[0,:3,:3]=m;skin[0,:3,3]=c
  frame=draw(name,skin,meta[i]);proc.stdin.write(frame.tobytes());frames.append(frame)
 proc.stdin.close();assert proc.wait()==0
 sheet=Image.new('RGB',(size*3,size*5))
 for j,i in enumerate(np.linspace(0,count-1,5,dtype=int)):sheet.paste(frames[i],(0,size*j))
 sheet.resize((540,900)).save(dest/(name+'.jpg'),quality=94)
 print(name,count,flush=True)
