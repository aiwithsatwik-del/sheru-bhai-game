from ingest import *
import moderngl as gl
from PIL import ImageDraw
import fast_simplification as qem
from scipy.spatial import cKDTree
from scipy import ndimage as nd
import struct,hashlib
ids=['bridge','unit','wagon','office','village','kirana','props','street','signals','towers']
scale=[1,1,1,.01,1,1,.01,.18,1,1]
def get(i):
 ps=[];fs=[];uv=[];tag=[];n=0
 for file in sorted(root.glob(f'{i}_*.npz'),key=lambda p:int(p.stem.split('_')[1])):
  mesh=np.load(file)
  p=mesh['p'];f=mesh['faces']
  if i in [2,3,8]:p=p[:,[0,2,1]]*[1,1,-1]
  ps.append(p);fs.append(f+n);n+=len(p)
  uv.append(mesh['uv'])
  tag.extend([str(mesh['mat']) or file.stem]*len(f))
 p=np.concatenate(ps).astype('f')*scale[i]
 f=np.concatenate(fs)
 center=(p.min(0)+p.max(0))/2;center[1]=p[:,1].min()
 return p-center,f,np.concatenate(uv),np.unique(tag,return_inverse=True)[1]
def unit(a):return a/np.maximum(1.e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def normals(t):return unit(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
ctx=gl.create_standalone_context()
ctx.enable(gl.DEPTH_TEST)
pg=ctx.program(vertex_shader="""#version 330
in vec3 pos;in vec3 rgb;
out vec3 c;uniform mat3 proj;uniform vec3 centre;
void main(){gl_Position=vec4(proj*(pos-centre),1);c=rgb;}
""",fragment_shader="""#version 330
in vec3 c;out vec4 rgba;
void main(){vec3 n=normalize(cross(dFdx(gl_FragCoord.xyz),dFdy(gl_FragCoord.xyz)));rgba=vec4(c,1);}
""")
def draw(p,f,w,h,clr=None,dir=[.65,.48,1]):
 z=unit(np.array(dir));x=unit(np.cross([0,1,0],z));y=np.cross(z,x)
 mat=np.stack([x,y,-z])
 pp=p@mat.T;box=np.ptp(pp,axis=0)
 fac=min(w/max(.001,box[0]),h/max(.001,box[1]))*1.88
 mat*=np.array([fac/w,fac/h,1.94/max(.0001,box[2])])[:,None]
 pg['centre'].value=tuple((np.linalg.inv(np.stack([x,y,-z]))@((pp.min(0)+pp.max(0))/2)).tolist())
 pg['proj'].write(mat.T.astype('f').tobytes())
 fb=ctx.simple_framebuffer((w,h));fb.use();fb.clear(.79,.83,.87,0)
 t=p[f];norm=normals(t)
 light=.30+.63*np.maximum(0,norm@unit(np.array([.42,.85,.44])))+.17*abs(norm[:,2])
 if clr is None:clr=np.full((len(f),3),.69)
 rgb=clr*light[:,None]
 buf=ctx.buffer(np.column_stack([t.reshape(-1,3),np.repeat(rgb,3,axis=0)]).astype('f').tobytes())
 vao=ctx.vertex_array(pg,[(buf,'3f 3f','pos','rgb')])
 vao.render()
 a=np.frombuffer(fb.read(components=4,alignment=1),np.uint8).reshape(h,w,4)[::-1].copy()
 fb.release();vao.release();buf.release()
 return a
if __name__=='__main__':
 sheet=Image.new('RGB',(1200,5*268));d=ImageDraw.Draw(sheet)
 for i in range(10):
  p,f,_,_=get(i);print(i,len(f),np.ptp(p,axis=0))
  a=draw(p,f,600,268,dir=[1,.42,.44] if i==2 else [.48,.38,1])
  xx=i%2*600;yy=i//2*268;sheet.paste(Image.fromarray(a),(xx,yy));d.text((xx+10,yy+8),ids[i],fill='#122333')
 sheet.save('QA/originals.jpg',quality=92)
