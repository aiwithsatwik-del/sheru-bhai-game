"""Finds surfaces whose back is seen (walls that face the wrong way, sheets with one side). Unity does not draw backs."""
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
def sides(P,skip):
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    q=rs.EmbreeScene();TriangleMesh(q,P.astype('f4'));R=np.random.default_rng(3);out=[]
    a=np.where(abs(n[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]);u=np.cross(n,a);u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-12);w=np.cross(n,u)
    for s in(1,-1):
        ok=np.zeros(len(P));K=48
        for _ in range(K):
            b=R.dirichlet((1.5,1.5,1.5),len(P));o=(P*b[...,None]).sum(1)+n*s*.004;z=R.uniform(.25,1,len(P))[:,None];f=R.uniform(0,2*np.pi,len(P))[:,None];d=n*s*z+(u*np.cos(f)+w*np.sin(f))*np.sqrt(1-z*z)
            r=q.run(o.astype('f4'),d.astype('f4'),output=1);i=r['primID'];j=np.maximum(i,0);air=(i<0)|((r['tfar']>.02)&(((n[j]*d).sum(1)<0)|skip[j]));ok+=air
        out.append(ok/K)
    return out
def mend(P,skip):
    """-> flip, double (bool per triangle)"""
    f,b=sides(P,skip);flip=(b>.6)&(f<.01)&~skip;return flip,(b>.6)&(f>=.01)&~skip
