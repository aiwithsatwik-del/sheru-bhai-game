from compare import *
from repair import box,components,weld,write
from PIL import Image
import csv
target=Path(os.environ.get('CITY_OUTPUT','QA/optimized-rail'))
target.mkdir(parents=True,exist_ok=True)
def signals():
 p,f,_,_=get(8);p,f=weld(p,f)
 parts=sorted(components(p,f),key=lambda a:-a[0])
 for k in range(3):
  bits=[]
  for ix,(area,v,t) in enumerate(parts):
   if ix>[349,255,140][k]:break
   if len(t)<[60,28,14][k]:bits.append((v,t))
   else:
    a,b=qem.simplify(v.astype('d'),t.astype('i'),target_count=[44,20,10][k],agg=6.)
    bits.append(box(v) if len(b)>[85,42,17][k] or len(b)<5 or np.any(np.ptp(a,0)+.05<np.ptp(v,0)*.86) else (a,b))
  write(8,k,bits)
def texture(i):
 z=zipfile.ZipFile(paths[i])
 maps=sorted(name for name in z.namelist() if name.endswith('baseColor.jpg'))
 if i==5:
  Image.open(io.BytesIO(z.read(maps[0]))).convert('RGB').resize((1024,1024),Image.Resampling.LANCZOS).save(target/'kirana.jpg',quality=93)
  return {}
 tile=340
 atlas=Image.new('RGB',(1024,1024))
 offsets={}
 for j,m in enumerate(maps):
  x=(j%3)*tile;y=(j//3)*tile
  offsets[Path(m).stem.replace('_baseColor','')]=[x,y]
  atlas.paste(Image.open(io.BytesIO(z.read(m))).convert('RGB').resize((tile,tile),Image.Resampling.LANCZOS),(x,y))
 atlas.save(target/'village.jpg',quality=91)
 return offsets
def export(name,k,t,uv,colors):
 assert np.isfinite(t).all() and np.isfinite(uv).all()
 # Store unique corners, with hard edges and UV seams. The GPU mesh is built in the editor.
 v=t.reshape(-1,3)
 n=np.repeat(normals(t),3,axis=0)
 packed=np.column_stack([v.round(5),n.round(3),uv.reshape(-1,2).round(5),np.repeat(colors,3,axis=0)])
 packed,idx=np.unique(packed,axis=0,return_inverse=True)
 assert len(packed)<65536 and len(idx)%3==0
 dst=target/f'{name}{k}.railmesh'
 with dst.open('wb') as b:
  b.write(struct.pack('<ii',len(packed),len(idx)))
  b.write(packed[:,:8].astype('<f4').tobytes())
  b.write(np.clip(packed[:,8:]*255,0,255).astype('uint8').tobytes())
  b.write(idx.astype('<u2').tobytes())
 return len(idx)//3,len(packed),dst.stat().st_size
def assemble(i):
 if i in (4,5):
  mats=np.load(root/f'mat{i}.npz')
  p0=mats['p'];uv0=mats['uv']
  tree=cKDTree(p0.mean(1));tags=mats['tag']
  labels=sorted(set(str(np.load(f)['mat']) for f in root.glob(f'{i}_*.npz')))
  offsets=texture(i)
 for k in range(3):
  v,f=readlod(i,k)
  if i==1 and k==2:v,f=readlod(i,1)
  if i==2 and k==2:v,f=readlod(i,1)
  if i==3:v[:,1]*=61.91/v[:,1].max()
  if i==6 and k>0:
   # Use a single mast bank at distance. The fine overhead conductors use game geometry.
   v,f=readlod(i,0)
   use=v[f].mean(1)[:,1]>1
   f=f[use]
  if i==9:
   # Keep the authored skyline intact for preview. Also export a standalone office for placement.
   z=np.load(root/'tower_single.npz')
   p=z['v'];p=p-(p.min(0)+p.max(0))/2;p[:,1]-=p[:,1].min()
   pp,ff=weld(p,z['f']);tt=pp[ff]
   export('tower',k,tt,facade(tt),np.full((len(ff),3),.41))
  t=v[f];n=normals(t);ctr=t.mean(1)
  uv=np.zeros((len(t),3,2));rgb=np.tile([.32,.36,.41],(len(t),1))
  if i in (4,5):
   _,j=tree.query(ctr)
   order=np.argmin(((t[:,:,None,:]-p0[j,None,:,:])**2).sum(-1),axis=2)
   uv=uv0[j[:,None],order]
   rgb[:]=1.
   if i==4:
    for m,label in enumerate(labels):
     mask=tags[j]==m
     offset=offsets.get(label.replace('_NM','').replace('_shadow',''),[0,0])
     coords=uv[mask].copy()
     coords-=np.floor(coords.mean(1,keepdims=True))
     coords=coords.clip(.004,.996)
     coords[:,:,1]=1-coords[:,:,1]
     coords=(coords*340+offset)/1024
     coords[:,:,1]=1-coords[:,:,1]
     uv[mask]=coords
  elif i in (3,9):
   uv=facade(t);rgb[:]=[.24,.3,.38]
  else:
   y=ctr[:,1]
   if i==0:
    rgb[:]=[.32,.43,.47];rgb[y>5.06]=[.88,.52,.09];rgb[np.abs(n[:,1])>.92]=[.66,.65,.61]
   if i==1:rgb[:]=[.09,.35,.56];rgb[n[:,1]<-.2]=[.47,.54,.58]
   if i==2:rgb[:]=[.14,.165,.17];rgb[y>.84]=[.52,.18,.095]
   if i==6:rgb[:]=[.24,.23,.21];rgb[y>1]=[.40,.47,.47]
   if i==7:rgb[:]=[.27,.31,.32];rgb[y>2.3]=[.04,.38,.31];rgb[np.abs(n[:,1])>.96]=[.76,.58,.17]
   if i==8:rgb[:]=[.11,.15,.16];rgb[y<.63]=[.73,.51,.12]
   # Bake a short-range ambient term from local surface density.
   close=cKDTree(ctr).query_ball_point(ctr,.17,return_length=True)
   rgb*=np.clip(1.-.012*close,.62,1)[:,None]
  yield export(ids[i],k,t,uv,rgb)
def facade(t):
 n=normals(t)
 u=np.where((abs(n[:,0])>abs(n[:,2]))[:,None],-t[:,:,2]*np.sign(n[:,0,None]),t[:,:,0]*np.sign(n[:,2,None]))
 return np.stack([u/13.4,t[:,:,1]/13.4],axis=2)
def locomotive():
 source=Path('Art/City/WAP4')
 for k,level in enumerate(['near','medium','far']):
  lines=(source/f'wap4_{level}.obj').read_text().splitlines()
  vv=np.array([l.split()[1:] for l in lines if l.startswith('v ')],dtype='f')
  uv=np.array([l.split()[1:] for l in lines if l.startswith('vt ')],dtype='f')
  export('engine',k,vv.reshape(-1,3,3),uv,np.ones((len(vv)//3,3)))
 Image.open(source/'basecolor.png').resize((1024,1024),Image.Resampling.LANCZOS).save(target/'engine.jpg',quality=94)
if __name__=='__main__':
 signals()
 locomotive()
 with (root/'stats.csv').open('w',newline='') as report:
  w=csv.writer(report);w.writerow(['asset','source','near','mid','far','nearVertices','allBytes'])
  for i,name in enumerate(ids):
   counts=list(assemble(i))
   source=sum(len(np.load(f)['faces']) for f in root.glob(f'{i}_*.npz'))
   row=[name,source,*[r[0] for r in counts],counts[0][1],sum(r[2] for r in counts)]
   print(row,flush=True);w.writerow(row)
