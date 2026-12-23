"""After project_views.py: metal and roughness that follow the painted gold, plus soft shadow and edge wear."""
import numpy as np
from PIL import Image
from scipy import ndimage as N
o=lambda f:np.asarray(Image.open('/tmp/w/out/'+f)).astype(np.float32)
bc=o('bc_paint.png')[...,:3];orm=o('orm.png')/255;edge=o('sheru_edge.png')/255;cav=o('sheru_cavity.png')/255;ao=o('sheru_ao.png')/255
z=np.load('/tmp/w/comp.npz');ID=z['ID'];part=np.zeros((2048,2048),bool);t=np.load('/tmp/w/out/kit/texels.npz');b=t['part']==0;part[t['y'][b],t['x'][b]]=True
ro=orm[...,1].copy();me=orm[...,2].copy();cloth=np.isin(ID,(3,4,12,13,10))&part
# side views leave ear brown on the mane around the ears: keep the mane cream outside the face
pos=np.zeros((2048,2048,3),np.float32);pos[t['y'],t['x']]=t['pos'];x,y,zz=np.moveaxis(pos,-1,0)
fc=np.clip(1.6-np.hypot((x-.012)/.085,(y-1.80)/.115),0,.5)*2*(zz>.05)
from scipy.spatial import cKDTree
s0=N.gaussian_filter(bc[...,0]-bc[...,2],2);fur=(ID==1)&part;brown=fur&(fc<.5)&(y>1.78)&(s0>50)&((zz<.06)|(y>1.93))
brown=N.binary_dilation(brown,iterations=5)&fur&(fc<.5);good=fur&~brown&(fc<.5)&(s0>20)
yy_,xx_=np.nonzero(good);sub=np.random.default_rng(0).permutation(len(yy_))[:120000];src=pos[yy_[sub],xx_[sub]];d,jj=cKDTree(src).query(pos[brown],k=10,workers=-1)
w=1/(d+.004);fillc=(bc[yy_[sub],xx_[sub]][jj]*w[...,None]).sum(1)/w.sum(1)[:,None]
det=bc.mean(2)/np.maximum(N.gaussian_filter(bc.mean(2),14),1);soft=N.gaussian_filter(brown.astype(np.float32),2)[...,None];new=bc.copy();new[brown]=fillc*det[brown][:,None].clip(.85,1.12)
bc=np.where(brown[...,None],new*soft+bc*(1-soft),bc);print('brown share of fur',(brown.sum()/fur.sum()).round(3))
# leaves cut in half at the side of the jacket, where the arm hid it from the side pictures
nz=np.zeros((2048,2048),np.float32);nz[t['y'],t['x']]=t['nrm'][:,2]/127.
cl=(ID==4)&part&(abs(x-.012)<.29)&(y>.9)&(y<1.4);s1=bc[...,0]-bc[...,2]
bad=cl&(s1>72)&(nz>-.35)&(nz<.55)&(zz>-.06)&(zz<.12);bad=N.binary_dilation(bad,iterations=4)&cl
# inner edge of the open jacket: the gold border would smear around the corner
nx=np.zeros_like(nz);nx[t['y'],t['x']]=t['nrm'][:,0]/127.
xc=x-.012;inn=np.isin(ID,(3,4,12))&part&(nx*-np.sign(xc)>.58)&(abs(xc)>.045)&(abs(xc)<.125)&(y>.92)&(y<1.42)&(zz>.05);bad|=inn
# shirt white that spilled onto the hem behind the wrist
bad|=N.binary_dilation((ID==2)&part&(abs(xc)<.33)&(y<1.2),iterations=6)&np.isin(ID,(2,4))&(abs(xc)<.33)&part;ok=cl&~bad&(s1<60)&(abs(nx)<.9)
yy_,xx_=np.nonzero(ok);d,jj=cKDTree(pos[yy_,xx_]).query(pos[bad],k=40,workers=-1);bc[bad]=np.median(bc[yy_,xx_][jj],1);print('side marks',bad.sum())
# even out the tone of the thighs, where hands stood in front of the trousers
q=(ID==9)&part;yy_,xx_=np.nonzero(q);pp=pos[yy_,xx_];cc=bc[yy_,xx_];r=np.random.default_rng(1).permutation(len(pp))[:60000];low=cc[r][cKDTree(pp[r]).query(pp,k=60,workers=-1)[1]].mean(1)
wt=((pp[:,1]-.62)/.12).clip(0,1)[:,None]*.85;bc[yy_,xx_]=cc*(1+(np.median(cc,0)/low.clip(40)-1)*wt)
# small holes in the shadow bake
l,nn=N.label((ao<.06)&part);sz=np.bincount(l.ravel());hole=N.binary_dilation((sz[l]<150)&(l>0),iterations=3)
ih=N.distance_transform_edt(hole,return_distances=False,return_indices=True);ao=ao[ih[0],ih[1]]
sat=bc[...,0]-bc[...,2];lum=bc.mean(2)
# gold thread is far more saturated than cream cloth
g=((sat-85)/45).clip(0,1)*(bc[...,0]>120)*(bc[...,0]-bc[...,1]>18)*cloth;g=N.gaussian_filter(g,.6)
base={3:.72,4:.70,12:.70,13:.6,10:.38}
for k,v in base.items():
    q=(ID==k)&part;ro[q]=v
btn=(ID==13)&part;gm=np.where(btn,1,g*.85)
me=np.where(part,np.where(cloth,gm,0),me);ro=np.where(cloth,ro*(1-g)+.36*g,ro);ro=np.where(btn,.28,ro)
# metal needs a brighter colour than paint, or it renders brown
gold=np.array([232,172,66],np.float32);m=(me*part)[...,None]*.45;c=bc*(1-m)+gold*(.55+.45*(lum/150).clip(.5,1.3))[...,None]*m
c=np.where(btn[...,None],np.array([222,164,60],np.float32),c)
wear=np.where(me>.5,.16,.05)*edge;shade=(1-.16*cav)*(.88+.12*ao)
c=np.where(part[...,None],c*(shade*(1+wear))[...,None],bc).clip(0,255)
ro=(ro+.08*cav-.07*edge*(me>.5)).clip(.05,1)
# nearest colour into the gaps
cov=np.zeros((2048,2048),bool);cov[t['y'],t['x']]=True;ix=N.distance_transform_edt(~cov,return_distances=False,return_indices=True)
f=lambda x:x[ix[0],ix[1]]
Image.fromarray(f(c).round().astype(np.uint8)).save('/tmp/w/out/sheru_basecolor.png')
Image.fromarray((np.stack([f(ao),f(ro),f(me)],-1)*255).round().astype(np.uint8)).save('/tmp/w/out/sheru_orm.png')
Image.fromarray((np.stack([f(me),f(ao),np.zeros_like(ao),1-f(ro)],-1)*255).round().astype(np.uint8),'RGBA').save('/tmp/w/out/sheru_mask.png')
print('painted metal share of body',(me[part]>.4).mean().round(3))
