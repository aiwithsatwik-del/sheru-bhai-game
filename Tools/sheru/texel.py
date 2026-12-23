"""Which point of the model every texture pixel belongs to. Used by Tools/project_views.py."""
import numpy as np
L=np.load('lowuv.npz');S=2048;uv=L['uv']*[S,-S]+[-.5,S-.5];own=np.full((S,S),-1,np.int32);best=np.full((S,S),-1e9,np.float32);W=np.zeros((S,S,3),np.float32)
for i,(a,b,c) in enumerate(uv):
    lo=np.floor(np.min((a,b,c),0)-1).astype(int).clip(0,S-1);hi=np.ceil(np.max((a,b,c),0)+1).astype(int).clip(0,S-1)
    x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));e1,e2=b-a,c-a;d=e1[0]*e2[1]-e1[1]*e2[0]
    if abs(d)<1e-9:continue
    w1=((x-a[0])*e2[1]-(y-a[1])*e2[0])/d;w2=(e1[0]*(y-a[1])-e1[1]*(x-a[0]))/d;w=np.stack([1-w1-w2,w1,w2],-1)
    h=abs(d)/np.array([np.linalg.norm(c-b),np.linalg.norm(c-a),np.linalg.norm(b-a)]);m=(w*h).min(-1)      # pixels inside the triangle, negative outside
    s=np.s_[lo[1]:hi[1]+1,lo[0]:hi[0]+1];k=(m>-.75)&(m.clip(None,0)>best[s])
    best[s][k]=m[k].clip(None,0);own[s][k]=i;w=w.clip(0,1);W[s][k]=(w/w.sum(-1,keepdims=True))[k]
y,x=np.nonzero(own>=0);f=own[y,x];w=W[y,x]
P=L['P'];V=L['V'];fn=np.cross(P[V[:,1]]-P[V[:,0]],P[V[:,2]]-P[V[:,0]]);N=np.stack([sum(np.bincount(V[:,k],fn[:,a_],len(P)) for k in range(3)) for a_ in range(3)],1);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
pos=(P[V[f]]*w[...,None]).sum(1);n=(N[V[f]]*w[...,None]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
np.savez_compressed('out/kit/texels.npz',size=S,y=y.astype(np.uint16),x=x.astype(np.uint16),pos=pos.astype(np.float32),nrm=(n*127).round().astype(np.int8),part=L['part'][f].astype(np.uint8));print(len(y))
