"""Reads a model, throws away what nobody can see, sorts it into outside, inside and moving parts, and pulls apart surfaces that lie in each other."""
import bpy,sys,json,re,os,numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from collections import defaultdict
SRC=os.environ.get('SRC','/tmp/new/models');OUT='/tmp/w/geo';os.makedirs(OUT,exist_ok=True)
MAT=json.load(open('/tmp/w/mats.json'))
MOVE=re.compile(r'door|gate|wicket|shutter|exit_|hall_|^dish|spreader|trolley_?$|clock_|valve|^lamp\.|^lamp_?0')
def load(n):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=f'{SRC}/{n}.glb')
    P=[];NO=[];UV=[];SL=[];GR=[];names=[n];piv={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not len(o.data.polygons):continue
        me=o.data;me.calc_loop_triangles();q=o;ch=[o]
        while q.parent: q=q.parent;ch.append(q)
        top=ch[-2] if len(ch)>1 else ch[-1]                     # the part directly below the model
        g=re.sub(r'\.\d+$','',top.name) if not top.name.startswith('Lamp.') else top.name
        if g.startswith('Shutter_'): pass
        elif top==ch[-1] or g in MAT or re.sub(r'_\d+$','',g) in MAT or g==n: g=n
        if g not in names: names.append(g);piv[g]=[list(r) for r in top.matrix_world]
        k=len(me.loop_triangles);li=np.empty(k*3,int);vi=np.empty(k*3,int);me.loop_triangles.foreach_get('loops',li);me.loop_triangles.foreach_get('vertices',vi)
        mi=np.empty(k,int);me.loop_triangles.foreach_get('material_index',mi)
        co=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',co);M=np.array(o.matrix_world);co=co.reshape(-1,3)@M[:3,:3].T+M[:3,3]
        nn=np.array([c.vector for c in me.corner_normals])@np.linalg.inv(M[:3,:3]);nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9)
        uv=np.zeros(len(me.loops)*2);me.uv_layers.active.data.foreach_get('uv',uv)
        P.append(co[vi].reshape(-1,3,3));NO.append(nn[li].reshape(-1,3,3));UV.append(uv.reshape(-1,2)[li].reshape(-1,3,2))
        sl=np.array([MAT[re.sub(r'\.\d+$','',m.name)]['slice'] for m in me.materials]);SL.append(sl[mi]);GR.append(np.full(k,names.index(g)))
    return n,names,piv,*map(np.concatenate,(P,NO,UV,SL,GR))
rng=np.random.default_rng(3)
def sphere(k):
    i=np.arange(k)+.5;z=1-2*i/k;a=np.pi*(1+5**.5)*i;r=np.sqrt(1-z*z);return np.stack([r*np.cos(a),r*np.sin(a),z],1)
DIR=sphere(160)
def visible(P,glass,lo):
    """For each triangle: can it be seen at all, and what share of the sky does its best point see."""
    N=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);A=np.linalg.norm(N,axis=1)/2;U=N/np.maximum(2*A,1e-12)[:,None]
    solid=~glass
    def scene(sel):
        s=rs.EmbreeScene();TriangleMesh(s,P[sel].astype('f4'));return s,np.where(sel)[0]
    S1,I1=scene(solid);S2,I2=scene(np.ones(len(P),bool))
    see=np.zeros(len(P),bool);sky=np.zeros(len(P));best=np.zeros(len(P))
    cnt=np.clip((A*3).astype(int),8,60)
    T=np.repeat(np.arange(len(P)),cnt);r=rng.random((len(T),2));f=r.sum(1)>1;r[f]=1-r[f]
    first=np.r_[0,np.cumsum(cnt)[:-1]];r[first]=1/3
    X=P[T,0]+(P[T,1]-P[T,0])*r[:,:1]+(P[T,2]-P[T,0])*r[:,1:]
    for side in (1,-1):
        for c in range(0,len(T),4000):
            t=T[c:c+4000];n=U[t]*side;o=X[c:c+4000]+n*.004
            d=DIR[None]+0;dot=(d*n[:,None]).sum(-1);d=np.broadcast_to(DIR,(len(t),160,3)).copy();d[dot<0]*=-1
            O=np.repeat(o[:,None],160,1).reshape(-1,3).astype('f4');D=d.reshape(-1,3).astype('f4')
            for S,I,which in ((S1,I1,0),(S2,I2,1)):
                q=S.run(O,D,output=1);h=q['primID'];tf=q['tfar'];hit=h>=0
                ground=D[:,2]<-.02;gd=np.where(ground,(lo-.3-O[:,2])/np.minimum(D[:,2],-.02),1e9)
                esc=~hit;back=np.zeros(len(h),bool);back[hit]=(U[I[h[hit]]]*D[hit]).sum(1)>0
                ok=esc|(~back&(tf>.12))
                E=(esc&~ground).reshape(len(t),160).mean(1);K=ok.reshape(len(t),160).mean(1)
                if which==0:
                    good=(K>.03) if side==1 else (E>.03)|(K>.5)
                    np.logical_or.at(see,t,good)
                else: np.maximum.at(sky,t,E)
    # what a camera sees from outside always stays, however small the part of it that shows
    c=(P.reshape(-1,3).min(0)+P.reshape(-1,3).max(0))/2;R=np.linalg.norm(np.ptp(P.reshape(-1,3),axis=0))/2;q=np.linspace(-1,1,420)*R
    for v in sphere(44):
        if v[2]<-.1:continue
        u=np.cross(v,[0,0,1.]);u/=np.linalg.norm(u);w=np.cross(u,v);x,y=np.meshgrid(q,q);o=(c+v*R*3+x[...,None]*u+y[...,None]*w).reshape(-1,3).astype('f4')
        h=S1.run(o,np.broadcast_to(-v,o.shape).astype('f4').copy(),output=1)['primID'];see[I1[np.unique(h[h>=0])]]=True
    return see,sky,A,U
def pull_apart(P,SL,U,A,free):
    """Two materials in exactly the same plane flicker. The smaller surface comes forward by 1 cm."""
    d=(U*P.mean(1)).sum(1);K=defaultdict(list);n=0
    for i in np.where(free&(A>1e-7))[0]: K[tuple(np.round(U[i],2)+0.)].append(i)
    for k,I in K.items():
        I=sorted(I,key=lambda i:d[i]);gs=[];g=[I[0]]
        for i in I[1:]:
            if d[i]-d[g[-1]]<.002 and d[i]-d[g[0]]<.004:g.append(i)
            else:gs.append(g);g=[i]
        gs.append(g);nn=U[I[0]];u=np.cross(nn,[0,0,1] if abs(nn[2])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(nn,u)
        for g in gs:
            by=defaultdict(list)
            for i in g:by[SL[i]].append(i)
            if len(by)<2:continue
            Q={m:unary_union([Polygon(np.stack([P[i]@u,P[i]@v],1)).buffer(0) for i in ii]) for m,ii in by.items()}
            ms=sorted(Q,key=lambda m:-Q[m].area);level=0
            for b in range(1,len(ms)):
                if any(Q[ms[b]].intersection(Q[ms[a]]).area>.003 for a in range(b)):
                    level+=1;P[by[ms[b]]]+=nn*.01*level;n+=1
    return n
for n in sys.argv[1:]:
    n,names,piv,P,NO,UV,SL,GR=load(n);raw=len(P);lo=P[...,2].min()
    glass=np.isin(SL,[MAT['GlassClear']['slice'],MAT['Water']['slice']])
    see,sky,A,U=visible(P,glass,lo);see|=glass;see&=A>1e-8
    mv=np.array([bool(MOVE.search(x.lower())) and x!=n for x in names])[GR]
    see|=mv&(A>1e-8)
    fixed=pull_apart(P,SL,U,A,see&~mv)
    furn=np.array([x.lower()=='furniture' for x in names])[GR]
    small=max(np.ptp(P[...,0]),np.ptp(P[...,1]))
    shell=n in ('mark_lion_statue','mark_rock_arch','port_gantry','hills_falls_bridge','capital_stadium','lake_dam_bay','rice_bus_stop','coast_tiffin','sea_gate_market')
    kind=np.where(mv,2,np.where(furn|((sky<.012)&(not shell)),1,0))
    np.savez_compressed(f'{OUT}/{n}.npz',P=P[see],N=NO[see],UV=UV[see],SL=SL[see],GR=GR[see],K=kind[see])
    json.dump(dict(names=names,piv=piv,raw=raw,fixed=fixed),open(f'{OUT}/{n}.json','w'))
    k=kind[see];print(n,'raw',raw,'seen',see.sum(),'outside',(k==0).sum(),'inside',(k==1).sum(),'moving',(k==2).sum(),'pulled',fixed,flush=True)
