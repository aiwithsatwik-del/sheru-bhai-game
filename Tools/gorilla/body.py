"""Turns Sheru's suited body into the gorilla bodyguard's. Metres, front is -Y."""
import numpy as np, igl, sys, time
from scipy.ndimage import gaussian_filter, map_coordinates, binary_dilation
from skimage.measure import marching_cubes
H=float(sys.argv[1]) if len(sys.argv)>1 else .004
t0=time.time();d=np.load('body.npz');v=d['v'].copy();f=d['f']
S=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
ax=np.abs(v[:,0]);sg=np.sign(v[:,0])
arm=(ax>.27)&(v[:,2]>.8)
# arm axis from slices across |x|
bins=np.arange(.29,.60,.02);C=[]
for b in bins:
    k=arm&(np.abs(ax-b)<.01);C.append(((v[k,1].min()+v[k,1].max())/2,(v[k,2].min()+v[k,2].max())/2))
C=np.array(C)
P0=np.array([.29,np.interp(.29,bins,C[:,0]),1.50]);wx=.50;W=np.array([wx,np.interp(wx,bins,C[:,0]),np.interp(wx,bins,C[:,1])]);u=(W-P0)/np.linalg.norm(W-P0);L=np.linalg.norm(W-P0)
q=np.c_[ax,v[:,1],v[:,2]];t=(q-P0)@u;axp=P0+t[:,None]*u;rad=q-axp
wa=S(ax,.24,.33)*(v[:,2]>.8);k=1+.27*wa*(1-S(t,L-.05,L+.0)) ;hand=S(t,L-.02,L+.03)*wa
q=axp+rad*k[:,None];q=q+hand[:,None]*((q-W)*.32)
print('arm',P0,W,L)
z=q[:,2];wz=np.maximum(S(z,1.0,1.38),S(ax,.31,.36)*(v[:,2]>.8))
q[:,0]=np.where(q[:,0]<.25,q[:,0]*(1+.2*wz),q[:,0]+.05*wz)
q[:,1]*=1+.13*S(z,1.05,1.35)*(1-S(ax,.27,.33))
legs=(v[:,2]<.95)&~(ax>.36);
sh=.95*(1-.84)
q[:,2]=np.where((z<.95)&~(wa>.5),z*.84,z-sh)
v=np.c_[q[:,0]*sg,q[:,1],q[:,2]]
# signed distance close to the surface
lo=v.min(0)-.03;hi=v.max(0)+.03;hi[2]=1.62;n=np.ceil((hi-lo)/H).astype(int)
idx=np.zeros(n,bool);tc=v[f];
for s in ([1/3,1/3,1/3],[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[0,.5,.5]):
    p=np.floor(((tc*np.array(s)[None,:,None]).sum(1)-lo)/H).astype(int);g=((p>=0)&(p<n)).all(1);idx[tuple(p[g].T)]=True
band=binary_dilation(idx,iterations=4);I=np.argwhere(band);Q=lo+I*H
sd=igl.signed_distance(Q,v,f.astype(np.int64),sign_type=igl.SIGNED_DISTANCE_TYPE_FAST_WINDING_NUMBER)[0]
D=np.full(n,np.nan,np.float32);D[band]=np.clip(sd,-.03,.03)
# fill the rest by carrying the sign along Y
known=~np.isnan(D);vote=np.zeros(D.shape,np.int8)
for axis in range(3):                       # inside or outside: carry the sign from both sides on each axis, then vote
    for rev in (0,1):
        B=np.moveaxis(D,axis,2);B=B[:,:,::-1] if rev else B;ok=~np.isnan(B)
        ii=np.where(ok,np.arange(B.shape[2]),0);np.maximum.accumulate(ii,axis=2,out=ii);F=np.take_along_axis(B,ii,2);F=np.where(np.isnan(F)|(F>0),1,-1).astype(np.int8)
        F=F[:,:,::-1] if rev else F;vote+=np.moveaxis(F,2,axis)
D=np.where(known,D,np.where(vote>-3,.03,-.03)).astype(np.float32)
print('sdf',D.shape,len(Q),time.time()-t0)
X,Y,Z=[a.astype(np.float32) for a in np.meshgrid(*[lo[i]+H*np.arange(n[i]) for i in range(3)],indexing='ij',sparse=True)]
A=np.abs(X)
def U(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def ell(c,r): 
    q=np.sqrt(((A-c[0])/r[0])**2+((Y-c[1])/r[1])**2+((Z-c[2])/r[2])**2);return (q-1)*min(r)
def cap(a,b,r0,r1):
    a=np.array(a);b=np.array(b);e=b-a;t=np.clip(((A-a[0])*e[0]+(Y-a[1])*e[1]+(Z-a[2])*e[2])/(e@e),0,1);return np.sqrt((A-a[0]-t*e[0])**2+(Y-a[1]-t*e[1])**2+(Z-a[2]-t*e[2])**2)-(r0+(r1-r0)*t)
# cut the lion's head, mane and collar away
zc=1.44-.23*S(Y,-.02,.15);cut=np.maximum(A-.33,zc-Z)
D=np.maximum(D,-np.maximum(cut,-.03))
# new heavy shoulders and back
yk=U(ell((0,.045,1.29),(.265,.165,.20)),cap((.0,.045,1.45),(.30,.03,1.365),.105,.10),.05)
yk=U(yk,cap((.305,.04,1.36),(.40,.02,1.22),.098,.080),.05)
yk=U(yk,ell((0,.055,1.43),(.165,.125,.11)),.05)
D=U(D,yk,.04)
def smooth(D,m,sig): return D*(1-m)+gaussian_filter(D,sig/H)*m
back=S(Y,.03,.08)*S(Z,.98,1.08)*(1-S(A,.30,.36)); D=smooth(D,back,.016)
top=S(Z,1.27,1.33)*S(A,.18,.22);D=smooth(D,top,.018)
# remove the gold embroidery: soften the jacket fronts and the cuffs
front=(1-S(Y,-.02,.04))*(1-S(A,.27,.33))*S(Z,.765,.785); D=smooth(D,front,.013)
cuff=S(A,.42,.46)*S(Z,.915,.935)*(1-S(Z,1.13,1.17)); D=smooth(D,cuff,.009)
print(time.time()-t0)
# clean bodyguard suit, raised from the smooth chest
Ds=gaussian_filter(D,.012/H);XX=np.broadcast_to(X,D.shape)
def layer(off,mask): 
    global D
    D=np.minimum(D,np.maximum(np.maximum(Ds-off,mask),Y+.0)).astype(np.float32)
VB,VT=1.17,1.46                                     # bottom and top of the shirt opening
ve=.010+.088*np.clip((Z-VB)/(VT-VB),0,1.2)**.9      # half width of the opening
shirt=np.maximum(A-.12,np.maximum(VB-.01-Z,Z-1.50))
layer(.004,shirt)
jo=.013*(1-S(A,.10,.23))*(1-S(Z,1.30,1.46))+.0005
jacket=np.maximum(np.where(Z>VB,ve-A,1.6*np.maximum(0,1.01-Z)**1.5-A),.800-Z)
layer(jo,np.maximum(jacket,Z-1.46))
lw=ve+.012+.075*np.clip((Z-VB)/.17,0,1)-.030*S(Z,1.348,1.352)+.05*np.maximum(0,Z-1.352)   # notch lapel
lapel=np.maximum(np.maximum(ve-A,A-lw),np.maximum(VB-.005-Z,Z-1.44));layer(.010+jo*.9,lapel)
tw=np.where(Z>1.385,.020+.25*(Z-1.385),.017+.07*(1.385-Z));tie=np.maximum(A-tw,np.maximum(VB-.02-Z,Z-1.43))
D0=D.copy();layer(.013,tie);layer(.020,np.maximum(A-tw,np.maximum(1.385-Z,Z-1.43)))
layer(jo,np.maximum(jacket,Z-VB-.004))
pk=np.maximum(np.abs(XX-.150)-.030,np.maximum(1.255-Z,Z-1.283-.18*np.abs(np.abs(XX-.150)-.012)));layer(jo+.007,pk)
flap=np.maximum(np.abs(A-.150)-.052,np.abs(Z-1.03)-.016);layer(jo+.006,flap)
for z in (1.135,1.045):
    j=int((0-lo[0])/H);col=D[j,:,int((z-lo[2])/H)];y=lo[1]+H*np.argmax(col<0)
    D=np.minimum(D,np.sqrt(A**2+((Y-y)*1.6)**2+(Z-z)**2)-.012);print('button',y)
px,pz=-.098,1.30;j=int((px-lo[0])/H);py=lo[1]+H*np.argmax(D[j,:,int((pz-lo[2])/H)]<0)
D=np.minimum(D,np.sqrt((XX-px)**2+((Y-py)*1.8)**2+(Z-pz)**2)-.013)
# shirt collar and jacket collar around the neck
rr=np.sqrt(X**2+(Y-.012)**2)
def ring(R,th,zc,h,sl): return np.maximum(np.abs(rr-R+sl*(Z-zc))-th,np.abs(Z-zc)-h)
D=np.minimum(D,np.maximum(ring(.150,.009,1.455+.22*Y,.040,.35),.022-A+np.where(Y<0,0,-1)))
D=np.minimum(D,np.maximum(np.maximum(Ds-.009,np.maximum(rr-.196-.10*Y,.148-rr)),np.maximum(-(Y+.0),1.455+.12*Y-Z)))
np.savez('pin.npz',py=py)
np.savez('stage.npz',D=D,lo=lo,H=H);print(time.time()-t0)
