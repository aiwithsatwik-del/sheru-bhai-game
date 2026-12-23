import numpy as np
from PIL import Image,ImageDraw
L=np.load('lowuv.npz');S=2048;im=Image.new('I',(S,S),0);dr=ImageDraw.Draw(im)
for i,t in enumerate(L['uv']):dr.polygon([(float(p*S-.5),float((1-q)*S-.5)) for p,q in t],fill=i+1)
f=np.asarray(im);y,x=np.nonzero(f);f=f[y,x]-1;t=L['uv'][f]*[S,-S]+[-.5,S-.5];q=np.c_[x,y]
a,b,c=t[:,0],t[:,1],t[:,2];den=(b-a)[:,0]*(c-a)[:,1]-(b-a)[:,1]*(c-a)[:,0];den=np.where(abs(den)<1e-9,1e-9,den)
w1=((q-a)[:,0]*(c-a)[:,1]-(q-a)[:,1]*(c-a)[:,0])/den;w2=((b-a)[:,0]*(q-a)[:,1]-(b-a)[:,1]*(q-a)[:,0])/den;w=np.stack([1-w1-w2,w1,w2],1).clip(-.2,1.2)
P=L['P'];V=L['V'];fn=np.cross(P[V[:,1]]-P[V[:,0]],P[V[:,2]]-P[V[:,0]]);N=np.stack([sum(np.bincount(V[:,k],fn[:,a_],len(P)) for k in range(3)) for a_ in range(3)],1);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
pos=(P[V[f]]*w[...,None]).sum(1);n=(N[V[f]]*w[...,None]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
np.savez_compressed('out/kit/texels.npz',size=S,y=y.astype(np.uint16),x=x.astype(np.uint16),pos=pos.astype(np.float16),nrm=(n*127).round().astype(np.int8),part=L['part'][f].astype(np.uint8));print(len(y))
