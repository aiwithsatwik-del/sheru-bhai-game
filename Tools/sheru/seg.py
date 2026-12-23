import sys;sys.path.insert(0,'/tmp/w')
from rend import *
from acc import surf
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree
B,F,t=surf();B=B.astype(float)
fn=np.cross(B[F[:,1]]-B[F[:,0]],B[F[:,2]]-B[F[:,0]]);ar=np.linalg.norm(fn,axis=1)/2
rng=np.random.default_rng(1);ix=rng.choice(len(F),600000,p=ar/ar.sum());r=rng.random((len(ix),2));k=r.sum(1)>1;r[k]=1-r[k]
S=B[F[ix,0]]+r[:,:1]*(B[F[ix,1]]-B[F[ix,0]])+r[:,1:]*(B[F[ix,2]]-B[F[ix,0]]);SN=fn[ix]/np.linalg.norm(fn[ix],axis=1,keepdims=True)
T=cKDTree(S)
d,j=T.query(B,k=24,workers=4);N4=SN[j].mean(1);N4/=np.linalg.norm(N4,axis=1,keepdims=True)
con4=((S[j]-B[:,None])*N4[:,None]).sum(2).mean(1)      # >0 : in a groove
d,j=T.query(B,k=220,workers=4);w=(SN[j]*N4[:,None]).sum(2)>.2;w=w+1e-6
N2=(SN[j]*w[...,None]).sum(1);N2/=np.linalg.norm(N2,axis=1,keepdims=True);relief=-(((S[j]-B[:,None])*N2[:,None]).sum(2)*w).sum(1)/w.sum(1)
print('groove pct',np.percentile(con4,[5,50,90,97]),'relief',np.percentile(relief,[3,50,90,97]))
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]);L=np.linalg.norm(B[e[:,0]]-B[e[:,1]],axis=1)
dn=B[e[:,1]]-B[e[:,0]];cc=((N4[e[:,1]]-N4[e[:,0]])*dn).sum(1)/np.maximum(L,1e-5)     # <0 : concave bend
c=L*1+ .25*np.clip(-cc,0,1)*1+30*L*np.clip((con4[e].max(1)-.0002)/.0006,0,1)
G=coo_matrix((np.maximum(c,1e-7),(e[:,0],e[:,1])),shape=(len(B),)*2).tocsr()
x,y,z=B.T;xc=x-.012;ax=abs(xc)
FUR,SHIRT,VEST,JACKET,TROU,SHOE,HAND=1,2,3,4,9,10,11
s=np.zeros(len(B),int)
s[(y>1.76)]=FUR;s[(ax<.03)&(y>1.63)&(y<1.72)&(z>.05)]=FUR;s[(ax<.10)&(z<-.17)&(y>1.45)]=FUR
s[(x>-.035)&(x<.09)&(y>1.15)&(y<1.36)&(z>.1)]=VEST;s[(x>-.043)&(x<-.03)&(y>1.36)&(y<1.45)&(z>.1)]=VEST;s[(x>.09)&(x<.108)&(y>1.38)&(y<1.47)&(z>.1)]=VEST
s[(ax<.2)&(y<1.33)&(y>1.05)&(z<-.02)]=JACKET;s[(ax>.24)&(y<1.5)&(y>1.12)]=JACKET;s[(ax>.10)&(ax<.2)&(y>1.40)&(y<1.5)&(z>.1)]=JACKET;s[(ax>.12)&(ax<.18)&(y>1.05)&(y<1.4)&(z>.09)]=JACKET;s[(ax>.19)&(y>1.45)&(y<1.63)&(z>-.08)&(z<.05)]=JACKET
s[(y<.85)&(y>.18)&(ax<.36)]=TROU;s[y<.05]=SHOE;s[(ax>.47)&(y<1.0)]=HAND
s[(y>1.36)&(y<1.42)&(ax>.11)&(ax<.2)&(z<-.06)]=JACKET;s[(y>1.42)&(y<1.52)&(ax>.165)&(ax<.21)&(z<-.06)]=JACKET;s[(ax>.075)&(ax<.10)&(y>1.555)&(y<1.60)&(z>.09)]=JACKET
for a in(-1,1):
    for p,q in(((a*.055,1.66,.10),SHIRT),((a*.03,1.55,.13),SHIRT)):
        s[np.linalg.norm(B-np.array([.012+p[0],p[1],p[2]]),axis=1).argsort()[:25]]=q
sd=np.nonzero(s)[0];_,_,src=dijkstra(G,directed=False,indices=sd,min_only=True,return_predecessors=True);lab=np.where(src>=0,s[src],0)

for _ in range(3):   # majority vote removes specks
    d,j=cKDTree(B).query(B,k=15,workers=4);cn=np.stack([(lab[j]==q).sum(1) for q in range(16)],1);lab=np.where(cn.max(1)>=9,cn.argmax(1),lab)
d,j=T.query(B[::1],k=1);tv=cKDTree(B);dd,jj=tv.query(B,k=400,workers=4);rl=relief-np.median(relief[jj],1)
zone=(lab==JACKET)&(((N2[:,2]>.0)&(ax<.24)&(z>.03))|((ax>.36)&(y<1.21)))
flap=(y>1.158)&(y<1.222)&(((x>-.186)&(x<-.117))|((x>.166)&(x<.225)));zone&=~flap;zone&=~((y>1.38)&((x<-.192)|(x>.232)))
zone&=~((y>1.44)&(y<1.61)&(((x>.066)&(x<.112))|((x>-.056)&(x<-.028))))
GOLDT=12;BTN=13;SOLE=14
q=(lab==SHIRT)&(x>-.03)&(x<.068)&(y>1.60)&(y<1.74);lab[q]=FUR;lab[(lab==TROU)&(y>1.0)&(z<-.03)]=JACKET;lab0=lab.copy();G=np.minimum(rl-.0004,relief-.0002);lab[zone&(rl>.0004)&(relief>.0002)]=GOLDT
for by in (1.3935,1.3395,1.2825,1.2285,1.1745):
    q=(z>.1)&(np.hypot(x-.031,y-by)<.016)&(relief>.0012);lab[q]=BTN
lab[(lab0==SHOE)&(y<.022)]=SOLE
from acc import wrist
a,A,f,u=wrist(B)
for sg in (1,-1):
    Bm=B*np.array([sg,1,1.]);a,A,f,u=wrist(Bm);p=Bm-a;h=p@A;az=np.arctan2(p@u,p@f);R=np.linalg.norm(p-h[:,None]*A,axis=1);near=(R<.085)&(h>-.05)&(h<.045)&np.isin(lab0,(JACKET,HAND))&(Bm[:,0]>.36)
    nb=24;bi=((az+np.pi)/(2*np.pi)*nb).astype(int)%nb;hem=np.full(nb,np.nan)
    for b in range(nb):
        q=near&(bi==b)&(lab0==JACKET);hh=np.arange(-.05,.045,.003);c1=[((lab[q&(h>=v)&(h<v+.0045)]==GOLDT).mean() if (q&(h>=v)&(h<v+.0045)).sum()>3 else 0) for v in hh]
        g=np.nonzero(np.array(c1)>.8)[0];hem[b]=hh[g[-1]]+.0045 if len(g) else np.nan
    a0=np.linspace(-np.pi,np.pi,nb,endpoint=False)+np.pi/nb;ok=~np.isnan(hem);D=lambda t:np.c_[np.ones_like(t),np.cos(t),np.sin(t)]
    for _ in range(3):
        co=np.linalg.lstsq(D(a0[ok]),hem[ok],rcond=None)[0];ok&=abs(D(a0)@co-np.nan_to_num(hem,nan=9))<.012
    print('hem fit',co,ok.sum());lim=D(az)@co
    lab[near&(h>lim)&(lab0==JACKET)]=SHIRT;lab0[near&(h>lim)&(lab0==JACKET)]=SHIRT
vz=(z>.09)&(y>1.09)&(((x>-.05)&(x<.10)&(y<1.47))|((y>=1.44)&(y<1.60)&(((x>-.052)&(x<-.030))|((x>.078)&(x<.107)))))&(lab0==JACKET);lab[vz&(lab!=BTN)]=VEST;lab0[vz]=VEST
np.savez('seg0.npz',lab=lab0)
np.savez('seg.npz',g=G,zone=zone&(lab0==JACKET),lab=lab,relief=relief,con=con4,N2=N2)
for q in np.unique(lab):print(q,(lab==q).sum())
if __name__=='__main__':
    reset();o=mesh(B,F);col=np.array([[1,0,1],[.8,.6,.4],[.9,.9,1],[.3,.7,.3],[.9,.3,.3],[1,.7,0],[0,0,0],[0,0,0],[0,0,0],[.3,.4,.9],[.5,.25,.1],[.2,.8,.8],[1,.8,0],[1,.5,0],[.05,.05,.05]])
    C=col[lab].copy();
    a=o.data.color_attributes.new('c','FLOAT_COLOR','POINT');
    if len(o.data.vertices)==len(B):a.data.foreach_set('color',np.c_[C,np.ones(len(C))].astype(np.float32).ravel())
    m=bpy.data.materials.new('m');m.use_nodes=True;nt=m.node_tree;n=nt.nodes.new('ShaderNodeVertexColor');n.layer_name='c';nt.links.new(n.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']);o.data.materials.append(m)
    for i,(c0,v,sp) in enumerate([((0,1,0),(0,0,1),2.05),((0,1.5,0),(0,0,1),.75),((0,1,0),(0,0,-1),2.05),((.5,1.06,0),(0,0,1),.22)]):shot(c0,v,sp,f'/tmp/w/s{i}.png',(800,800))
    from PIL import Image
    W=Image.new('RGB',(3200,800))
    for i in range(4):W.paste(Image.open(f'/tmp/w/s{i}.png').convert('RGB'),(i*800,0))
    W.save('/tmp/w/s.png')
