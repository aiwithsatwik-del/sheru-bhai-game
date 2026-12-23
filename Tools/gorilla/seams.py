"""Cuts the bodyguard's UVs like real clothes: head, jacket, sleeves, trousers, hands, shoes."""
import bpy,bmesh,numpy as np,math
W=np.array([.55,-.017,.908]);u=np.array([.4234,-.1848,-.887]);u=u/np.linalg.norm(u)
def regions(c,n,head):
    x,y,z=c.T;A=np.abs(x);sd=(x>0).astype(int);R=np.zeros(len(c),int)
    t=(np.c_[A,y,z]-W)@u;nx=np.where(x>0,n[:,0],-n[:,0])
    arm=(A>.262+.0*z)&(z>.70)&((A-.262)*.9+(1.36-z)*.38>.0)
    # body
    R=np.where(y+.35*n[:,1]*.1<.03,1,2)                       # jacket front, back
    leg=(z<.795);R=np.where(leg,np.where(y<.045,3,5)+sd,R)     # trousers
    sh=z<.085;R=np.where(sh,np.where((n[:,2]<-.35)&(z<.035),9,7)+sd,R)
    # arms: front half and back half, split across the arm
    side=np.cross(u,[0,1,0]);side/=np.linalg.norm(side);fr=np.cross(side,u)
    nn=np.c_[nx,n[:,1],n[:,2]];q=np.c_[A,y,z]-W;w=q@fr;k=arm&(t<=-.004)&(t>-.40)
    for g in np.arange(-.40,0,.04):                           # middle of the arm along its length
        j=k&(t>g-.02)&(t<g+.06)
        if j.sum()>8: jj=arm&(t>=g)&(t<g+.04);w[jj]-=(w[j].max()+w[j].min())/2
    d=w*8+(nn@fr)*.6;s=np.sign(fr[1])
    R=np.where(arm&(t<=-.004),np.where(d*s<0,11,13)+sd,R)
    # hands: palm faces inwards
    pn=nn@side;pn=pn*np.sign(side[0]);R=np.where(arm&(t>-.004),np.where(pn>0,15,17)+sd,R)
    H=np.array([0,-.075,1.615]);l=(c-H)/.0108
    R=np.where(head,np.where(l[:,1]-.0*n[:,1]<2.2,20,21),R)
    ear=head&(np.abs(l[:,0])>10.35)&(np.abs(l[:,2]-1.4)<3.3)&(np.abs(l[:,1]-1.4)<2.6);R=np.where(ear,22+sd,R)
    return R
def cut(o,head_scale=1.9,verbose=True):
    me=o.data;b=bmesh.new();b.from_mesh(me);b.faces.ensure_lookup_table();F=b.faces
    c=np.array([f.calc_center_median()[:] for f in F]);n=np.array([f.normal[:] for f in F]);ar=np.array([f.calc_area() for f in F]);hd=np.array([f.material_index==1 for f in F])
    nb=[[(g.index,e.calc_length()) for e in f.edges for g in e.link_faces if g is not f] for f in F]
    ns=n.copy()
    for _ in range(6):                                        # ignore small folds when choosing the seams
        ns=np.array([ns[i]*.5+sum((ns[j] for j,_ in nb[i] if hd[j]==hd[i]),np.zeros(3))/max(1,len(nb[i])) for i in range(len(ns))]);ns/=np.linalg.norm(ns,axis=1)[:,None]+1e-9
    R=regions(c,ns,hd)
    for _ in range(40):                                       # smooth the borders
        N=R.copy()
        for i in range(len(R)):
            w={}
            for j,l in nb[i]:
                if hd[j]==hd[i]:w[R[j]]=w.get(R[j],0)+l
            if w:
                k=max(w,key=w.get)
                if w[k]>.5*sum(w.values()):N[i]=k
        if (N==R).all():break
        R=N
    def comps():
        C=-np.ones(len(R),int);k=0;L=[]
        for i in range(len(R)):
            if C[i]>=0:continue
            C[i]=k;st=[i];m=[i]
            while st:
                a=st.pop()
                for j,_ in nb[a]:
                    if C[j]<0 and R[j]==R[a]:C[j]=k;st.append(j);m.append(j)
            L.append(m);k+=1
        return C,L
    for _ in range(30):                                       # join leftovers to their neighbour
        C,L=comps();big={}
        for m in L:big[R[m[0]]]=max(big.get(R[m[0]],0),ar[m].sum())
        done=True
        for m in sorted(L,key=lambda m:ar[m].sum()):
            a=ar[m].sum()
            if a<max(.004 if R[m[0]] not in (9,10) else .003,.35*big[R[m[0]]]) if R[m[0]]<22 else (a<.0004):
                w={}
                for i in m:
                    for j,l in nb[i]:
                        if R[j]!=R[i]:w[R[j]]=w.get(R[j],0)+l
                if w:R[m]=max(w,key=w.get);done=False;break
        if done:break
    C,L=comps()
    if verbose:print('PIECES',len(L),[(int(R[m[0]]),len(m),round(float(ar[m].sum()),4)) for m in sorted(L,key=len)])
    for e in b.edges:
        f=e.link_faces;e.seam=bool(len(f)!=2 or C[f[0].index]!=C[f[1].index])
    # relief cuts: up the middle of the back of the crown and under the chin, so the face lies flat
    l=(c-np.array([0,-.075,1.615]))/.0108
    for e in b.edges:
        f=e.link_faces
        if len(f)==2 and not e.seam:
            i,j=f[0].index,f[1].index
            if R[i]==20 and R[j]==20 and (l[i,0]>0)!=(l[j,0]>0) and (l[i,2]>7.5 or l[i,2]<-14.5): e.seam=True
    # a piece with holes gets a cut from each hole to its outer edge
    import heapq
    for m in L:
        S0=set(m);bd={}
        for i in m:
            for e in F[i].edges:
                if e.seam:
                    p,q=[v.index for v in e.verts];bd.setdefault(p,set()).add(q);bd.setdefault(q,set()).add(p)
        b.verts.ensure_lookup_table()
        def loops():
            un=set(bd);lps=[]
            while un:
                st=[un.pop()];g=set(st)
                while st:
                    for q in bd[st.pop()]:
                        if q in un:un.remove(q);g.add(q);st.append(q)
                lps.append(g)
            return lps
        for _ in range(8):
            lps=sorted(loops(),key=len)
            if len(lps)<2:break
            tgt=set().union(*lps[1:]);D={v:0 for v in lps[0]};pr={};h=[(0,v) for v in lps[0]];heapq.heapify(h);end=None
            while h:
                dd,v=heapq.heappop(h)
                if v in tgt:end=v;break
                if dd>D[v]:continue
                for e in b.verts[v].link_edges:
                    if not any(f.index in S0 for f in e.link_faces):continue
                    q=e.other_vert(b.verts[v]).index;nd=dd+e.calc_length()
                    if nd<D.get(q,1e9):D[q]=nd;pr[q]=(v,e);heapq.heappush(h,(nd,q))
            if end is None:break
            while end in pr:
                v,e=pr[end];e.seam=True;bd.setdefault(v,set()).add(end);bd.setdefault(end,set()).add(v);end=v
    # a piece with a tiny tunnel through it cannot lie flat: cut the shortest line through each tunnel
    b.edges.index_update()
    for m in L:
        S0=set(m);Es={e.index:e for i in m for e in F[i].edges};root={v.index for e in Es.values() if e.seam for v in e.verts}
        D={v:0 for v in root};pr={};h=[(0,v) for v in root];heapq.heapify(h)
        while h:
            dd,v=heapq.heappop(h)
            if dd>D[v]:continue
            for e in b.verts[v].link_edges:
                if e.seam or e.index not in Es:continue
                q=e.other_vert(b.verts[v]).index;nd=dd+e.calc_length()
                if nd<D.get(q,1e9):D[q]=nd;pr[q]=(v,e);heapq.heappush(h,(nd,q))
        tree={e.index for _,e in pr.values()};par={i:i for i in m}
        def find(x):
            while par[x]!=x:par[x]=par[par[x]];x=par[x]
            return x
        rest=[]
        for e in sorted((e for e in Es.values() if not e.seam and e.index not in tree),key=lambda e:-(sum(D[v.index] for v in e.verts)+e.calc_length())):
            x,y=[find(f.index) for f in e.link_faces]
            if x==y:rest.append(e)
            else:par[x]=y
        for e in rest:
            if verbose:print('TUNNEL',R[m[0]],[round(q,3) for q in e.verts[0].co],'length',round(sum(D[v.index] for v in e.verts)+e.calc_length(),3))
            e.seam=True
            for v in [v.index for v in e.verts]:
                while v in pr:
                    v,q=pr[v];q.seam=True
    b.to_mesh(me);b.free()
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    if not me.uv_layers:me.uv_layers.new(name='UVMap')
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.unwrap(method='ANGLE_BASED',margin=.0);bpy.ops.object.mode_set(mode='OBJECT')
    safe=np.array([l.uv[:] for l in me.uv_layers.active.data]);bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',iterations=int(__import__('os').environ.get('IT','80')),margin=.0);bpy.ops.object.mode_set(mode='OBJECT')
    # even scale, faces larger, soles smaller, every piece upright
    uv=np.array([l.uv[:] for l in me.uv_layers.active.data]);co=np.array([v.co[:] for v in me.vertices])
    for m in L:
        li=np.concatenate([np.array(me.polygons[i].loop_indices) for i in m]);vi=np.array([me.loops[i].vertex_index for i in li]);p=uv[li]
        def score(q):                                         # stretch plus uneven size, 0 is perfect
            tr=np.array([list(me.polygons[i].loop_indices) for i in m]);vt=np.array([[me.loops[x].vertex_index for x in y] for y in tr]);X=co[vt];q=dict(zip(li,q));U=np.array([[q[x] for x in y] for y in tr])
            A=X[:,1]-X[:,0];B2=X[:,2]-X[:,0];la=np.linalg.norm(A,axis=1)+1e-12;ex=A/la[:,None];bx=(B2*ex).sum(1);by=np.linalg.norm(B2-bx[:,None]*ex,axis=1)+1e-12
            u1=(U[:,1]-U[:,0])/la[:,None];u2=((U[:,2]-U[:,0])-bx[:,None]*u1)/by[:,None];J=np.stack([u1,u2],2);sv=np.linalg.svd(J,compute_uv=False)+1e-9;w=la*by;w/=w.sum()
            g=np.exp((w*np.log(sv[:,0]*sv[:,1])).sum()/2);return float((w*(np.log(sv/g)**2).sum(1)).sum())
        s1,s2=score(uv[li]),score(safe[li])
        if min(s1,s2)>.03:
            from slim import slim,tutte
            K={};tr=np.array([list(me.polygons[i].loop_indices) for i in m]);vt=np.array([[me.loops[x].vertex_index for x in y] for y in tr])
            src=uv if s1<=s2 else safe;Fq=np.array([[K.setdefault((v,round(src[x][0],6),round(src[x][1],6)),len(K)) for x,v in zip(y,z)] for y,z in zip(tr,vt)])
            U0=np.zeros((len(K),2));U0[Fq.ravel()]=src[tr.ravel()]
            T,why=tutte(co[vt],Fq,len(K));U0=U0 if T is None else T
            if verbose:print('TUTTE',R[m[0]],why,len(K))
            U1,E1,fl=slim(co[vt],Fq,U0);old=uv[li].copy();uv[tr.ravel()]=U1[Fq.ravel()];s3=score(uv[li])
            print('SLIM',R[m[0]],round(min(s1,s2),3),'->',round(s3,3),'energy',round(E1,3),'flips at start',fl)
            if s3<min(s1,s2):p=uv[li];s1=s3;s2=9
            else:uv[li]=old
        if s2<s1: uv[li]=p=safe[li]
        if verbose:print('S',R[m[0]],round(s1,3),round(s2,3))
        a=0
        for i in m:
            q=uv[list(me.polygons[i].loop_indices)];d1,d2=q[1]-q[0],q[2]-q[0];a+=abs(d1[0]*d2[1]-d1[1]*d2[0])/2
        r=R[m[0]];k=np.sqrt(ar[m].sum()/a)*{20:head_scale,21:1.15,9:.5,10:.5}.get(r,1.)
        if verbose:print('K',r,len(m),round(float(a),6),round(float(k),3),p.min(0).round(3),p.max(0).round(3))
        p=p-p.mean(0);h=co[vi,2]-co[vi,2].mean()
        g=np.linalg.lstsq(p,h,rcond=None)[0];th=math.pi/2-math.atan2(g[1],g[0]);cs,sn=math.cos(th),math.sin(th);uv[li]=(p@np.array([[cs,sn],[-sn,cs]]))*k
    from pack2 import pack,grow
    pid=np.zeros(len(me.polygons),int)
    for k,m in enumerate(L):pid[m]=k
    tri=np.array([list(q.loop_indices) for q in me.polygons]);t,_,_=pack(uv[tri],pid);t,a,_=grow(t,pid,1.2,3);uv[tri.ravel()]=t.reshape(-1,2)
    li=np.concatenate([np.array(me.polygons[i].loop_indices) for m in L if R[m[0]]==20 for i in m]);h=co[[me.loops[i].vertex_index for i in li],2]
    g=np.linalg.lstsq(np.c_[uv[li],np.ones(len(li))],h,rcond=None)[0];q=int(round((math.pi/2-math.atan2(g[1],g[0]))/(math.pi/2)))%4   # face upright
    for _ in range(q):uv=np.c_[1-uv[:,1],uv[:,0]]
    print('FILLED',round(float(a),3))
    for l,p in zip(me.uv_layers.active.data,uv):l.uv=p
