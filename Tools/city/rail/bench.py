from geo import *
import time
def results(name,v,f):
 # Normalised geometry pass. One indexed draw per asset, fixed input resolution.
 p=v[f.ravel()].reshape(-1,3)
 lo=p.min(0);hi=p.max(0)
 mid=(lo+hi)/2;r=np.max(hi-lo)
 v=(v-mid)*1.76/r
 buf=ctx.buffer(np.column_stack([v,np.ones_like(v)]).astype('f').tobytes())
 idx=ctx.buffer(f.astype('<u4').tobytes())
 va=ctx.vertex_array(pg,[(buf,'3f 3f','pos','rgb')],idx)
 return va,len(f),buf.size+idx.size
fb=ctx.simple_framebuffer((1280,720));fb.use()
pg['centre'].value=(0,0,0)
pg['proj'].write(np.eye(3,dtype='f').tobytes())
for level in ['source',0,1,2]:
 draws=[]
 for i,name in enumerate(ids):
  if level=='source':v,f,_,_=get(i)
  else:
   a=(Path(os.environ.get('CITY_OUTPUT','QA/optimized-rail'))/(name+str(level)+'.railmesh')).read_bytes()
   n,m=struct.unpack_from('<ii',a)
   v=np.frombuffer(a,offset=8,count=n*8,dtype='<f4').reshape(-1,8)[:,:3]
   f=np.frombuffer(a,offset=8+n*35,dtype='<u2').reshape(-1,3)
  draws.append(results(name,v,f))
 samples=[]
 for j in range(24):
  begin=time.perf_counter()
  for vao,_,_ in draws:
   fb.clear(.7,.75,.8)
   vao.render()
  ctx.finish()
  if j>=4:samples.append((time.perf_counter()-begin)*1000)
 dt=np.median(samples)
 print(level,round(dt,3),round(1000/dt,2),sum(x[1] for x in draws),sum(x[2] for x in draws),flush=True)
 for vao,_,_ in draws:vao.release()
