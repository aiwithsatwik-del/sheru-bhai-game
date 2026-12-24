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
 if(pt.z<1.5)paint=mix(paint,vec3(.04,.60,.79),.36);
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
# Translucent water, meter grid, and a solid ledge for the exit.
plane=ctx.program(vertex_shader="""#version 330
in vec3 xyz;uniform mat3 view;uniform float scale;uniform vec3 offset;out vec3 P;
void main(){P=xyz;vec3 v=view*(P-offset)*scale;gl_Position=vec4(v.xy,v.z*.28,1.);}
""",fragment_shader="""#version 330
in vec3 P;out vec4 frag;uniform float pool;
void main(){
 vec2 uv=P.xy*4.;vec2 k=abs(fract(uv-.5)-.5)/max(fwidth(uv),vec2(.001));
 float grid=1.-min(min(k.x,k.y),1.);
 frag=pool>0.?vec4(.075,.60,.87,.19+.17*grid):vec4(.68,.63,.49,.81);
}
""")
def quad(a,b,c,d):
 return ctx.vertex_array(plane,[(ctx.buffer(np.array([a,b,c,a,c,d],'f4').tobytes()),'3f','xyz')])
water=quad((-4,-4,1.5),(4,-4,1.5),(4,4,1.5),(-4,4,1.5))
deck=quad((-4,-.45,1.75),(4,-.45,1.75),(4,-4,1.75),(-4,-4,1.75))
wall=quad((-4,-.45,0),(4,-.45,0),(4,-.45,1.75),(-4,-.45,1.75))
ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
def draw(name,skin,meta):
 exit=name=='swim_climb_out';land=name=='shake_dry'
 vertical=1.84 if exit else .99 if land else 1.13 if name in ('swim_up','swim_idle','swim_splash_in','swim_dive') else 1.25
 scale=.48 if exit else .88 if land else .68 if name in ('swim_up','swim_splash_in','swim_dive') else .785
 target.clear(.084,.14,.198,1)
 prog['scale'].value=scale;prog['offset'].value=(0,-.53 if exit else 0,vertical)
 if showguard:skin=np.concatenate((skin,np.tile(np.eye(4),(56-len(skin),1,1))))
 prog['skin'].write(np.ascontiguousarray(skin.transpose(0,2,1),'f4').tobytes())
 for j,theta in enumerate([np.pi,-np.pi/2,0]):
  ctx.viewport=(j*size,0,size,size)
  t=theta-np.radians(meta[0]);c,s=np.cos(t),np.sin(t)
  tilt=np.radians([23,5,18][j]);ca,sa=np.cos(tilt),np.sin(tilt)
  M=np.array([[c,-s,0],[sa*s,sa*c,ca],[ca*s,ca*c,-sa]],'f4')
  if j==1 and not exit and not land:M[0]*=.91
  for pr in [prog,plane]:
   pr['view'].write(M.T.tobytes());pr['scale'].value=scale;pr['offset'].value=prog['offset'].value
  atlas.use();actor.render()
  if not land:
   ctx.enable(gl.BLEND)
   if exit:
    plane['pool'].value=0;deck.render();wall.render()
   plane['pool'].value=1;water.render()
   ctx.disable(gl.BLEND)
 image=Image.frombytes('RGB',(size*3,size),target.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 pen=ImageDraw.Draw(image)
 for j in range(3):
  pen.line((j*size,0,j*size,size),(74,91,107));pen.text((j*size+7,5),['BACK','SIDE','FRONT'][j],fill=(193,209,222))
 pen.text((size*.32,5),name,fill=(255,206,107))
 return image
for name in sys.argv[2:] or list(spec)[list(spec).index('swim_idle'):]:
 d=np.load(tmp/(name+('_guard' if showguard else '')+'.npz'));n,loop,*_=spec[name];count=n+int(not loop)
 file=dest/(name+'.mp4')
 proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size*3}x{size}','-r','30','-i','-','-an','-c:v','libx264','-crf','16','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(file)],stdin=subprocess.PIPE)
 frames=[];S=d['skin'];M=d['meta']
 for i in range(count):
  frame=draw(name,S[i],M[i]);ImageDraw.Draw(frame).text((size*3-25,6),str(i),fill='white');proc.stdin.write(frame.tobytes());frames.append(frame)
 proc.stdin.close();assert proc.wait()==0
 sheet=Image.new('RGB',(size*3,size*5))
 for j,i in enumerate(np.linspace(0,count-1,5,dtype=int)):sheet.paste(frames[i],(0,size*j))
 sheet.resize((540,900)).save(dest/(name+'.jpg'),quality=94)
 print(name,count,flush=True)
