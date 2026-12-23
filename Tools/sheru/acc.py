"""Accessories fitted on Sheru. Each builder returns P (n,3), F (m,3), region id per face, group per face (UV island)."""
import sys;sys.path.insert(0,'/tmp/w')
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.interpolate import CubicSpline
GOLD,LENS,BLACK,DIAL=5,6,7,8
def surf():
    B=np.fromfile('/tmp/w/b300_p.bin',np.float32).reshape(-1,3);F=np.fromfile('/tmp/w/b300_i.bin',np.uint32).reshape(-1,3)
    return B,F,BVHTree.FromPolygons(B.tolist(),F.tolist())
class M:
    def __init__(s):s.P=[];s.F=[];s.R=[];s.n=0
    def add(s,P,F,r):
        P=np.asarray(P,float);F=np.asarray(F,int);s.P.append(P);s.F.append(F+s.n);s.R+= [r]*len(F) if np.isscalar(r) else list(r);s.n+=len(P)
    def out(s):return np.concatenate(s.P),np.concatenate(s.F),np.array(s.R)
def quads(a,b,c,d):return [(a,b,c),(a,c,d)]
def tube(C,w,h,sides,up=(0,1,0),closed=False,caps=True,phase=.5):
    """sweep an ellipse w(side) x h(up) along C"""
    C=np.asarray(C,float);n=len(C);w=np.broadcast_to(w,n);h=np.broadcast_to(h,n)
    T=np.roll(C,-1,0)-np.roll(C,1,0) if closed else np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True)
    up=np.broadcast_to(np.asarray(up,float),(n,3));S=np.cross(up,T);S/=np.linalg.norm(S,axis=1,keepdims=True);U=np.cross(T,S)
    a=(np.arange(sides)+phase)*2*np.pi/sides;k=1/np.cos(np.pi/sides)**.5
    P=(C[:,None]+k*np.cos(a)[None,:,None]*w[:,None,None]*S[:,None]+k*np.sin(a)[None,:,None]*h[:,None,None]*U[:,None]).reshape(-1,3)
    F=[]
    for i in range(n if closed else n-1):
        j=(i+1)%n
        for s in range(sides):F+=quads(i*sides+s,i*sides+(s+1)%sides,j*sides+(s+1)%sides,j*sides+s)
    if caps and not closed:
        F+=[(0,s+1,s) for s in range(1,sides-1)];b=(n-1)*sides;F+=[(b,b+s,b+s+1) for s in range(1,sides-1)]
    return P,F
RAD=[.135,.134,.127,.118,.112,.109,.106,.108,.115,.120,.119,.110,.101,.094,.088,.080,.082,.093,.108,.127,.142,.147,.143,.138]
def glasses(hi=False,lod=0):
    S=.34;x0=.009;y0=1.868;z0=.158
    nseg=(96 if hi else (20,12,8)[lod]);sides=12 if hi else (4,4,3)[lod]
    cs=CubicSpline(np.arange(25)*np.pi/12,RAD+[RAD[0]],bc_type='periodic')
    zc=lambda x:-.62*x**2-.35*np.maximum(np.abs(x)-.2,0)**2*4   # wrap measured on the source model
    m=M()
    for s in (1,-1):
        # even spacing by arc length keeps the outline round
        a=np.linspace(0,2*np.pi,721);X=.125+cs(a)*np.cos(a);Y=-.005+cs(a)*np.sin(a);L=np.r_[0,np.cumsum(np.hypot(np.diff(X),np.diff(Y)))]
        t=np.interp(np.arange(nseg)/nseg*L[-1],L,a);x=.125+cs(t)*np.cos(t);y=-.005+cs(t)*np.sin(t)
        pt=lambda x,y,dz=0:np.stack([x0+s*x*S,y0+y*S,z0+zc(x)*S+dz],-1)
        cx,cy=.125,-.005
        rings=(1,.75,.5,.25) if hi else ((1,.55) if lod==0 else (1,))
        for side in (1,-1):   # front and back of the lens
            P=[];dz=side*.0009
            for r in rings:P.append(pt(cx+(x-cx)*r*.985,cy+(y-cy)*r*.985,dz+side*.0012*(1-r*r)))
            P=np.concatenate(P+[pt(np.array([cx]),np.array([cy]),dz+side*.0012)]);F=[];n=nseg
            for i in range(len(rings)-1):
                for k in range(n):F+=quads(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k)
            b=(len(rings)-1)*n
            if hi or lod<2:F+=[(b+k,b+(k+1)%n,len(P)-1) for k in range(n)]
            else:F+=[(b,b+k,b+k+1) for k in range(1,n-1)]
            F=np.array(F)
            if s*side<0:F=F[:,::-1]
            m.add(P,F,LENS)
        C=pt(x,y);N=np.array([0,0,1.])
        P,F=tube(C,.0017,.0022,sides,up=N,closed=True);F=np.array(F)
        m.add(P,F if s>0 else F,GOLD)
        # hinge and full-length arm
        hx,hy=.262,.022;h=pt(np.array(hx),np.array(hy))
        k=40 if hi else (8,6,4)[lod]
        u=np.linspace(0,1,k) if hi or lod else np.array([0,.045,.10,.38,.62,.76,.88,1.])
        zz=h[2]-.004-u*.150; xx=h[0]+s*(.002+.012*np.sin(np.clip(u/.62,0,1)*np.pi/2)-.010*np.clip((u-.62)/.38,0,1)**2)
        yy=h[1]-.001*u-.032*np.clip((u-.62)/.38,0,1)**1.7
        A=np.stack([xx,yy,zz],1);w=np.interp(u,[0,.1,.55,.66,1],[.0013,.0013,.0012,.0018,.0020]);hh=np.interp(u,[0,.1,.55,.66,.9,1],[.0030,.0028,.0021,.0030,.0042,.0030])
        P,F=tube(A,w,hh,16 if hi else (6,4,3)[lod]);nf=len(F);sd=16 if hi else (6,4,3)[lod]
        reg=[BLACK if u[min(i//(2*sd),k-2)]>=.6 else GOLD for i in range(nf)]
        for i in range(2*sd*(k-1),nf):reg[i]=GOLD if i<2*sd*(k-1)+sd-2 else BLACK
        m.add(P,F,reg)
        hb=np.stack([h+[-s*.0040,0,.0006],h+[s*.0030,0,.0004],h+[s*.0036,0,-.0060]]);P,F=tube(hb,.0019,.0034,8 if hi else 4);m.add(P,F,GOLD)
        if lod<2:   # nose pads
            p0=pt(np.array(.043),np.array(-.045));pc=p0+[-s*.0045,-.001,-.0075];d=np.array([s*.30,-1,.10]);d/=np.linalg.norm(d)
            u2=np.linspace(-1,1,10) if hi else np.array([-1,-.45,.45,1]);prof=np.sqrt(np.clip(1-u2**2,.12,1))
            P,F=tube(pc+u2[:,None]*d*.0068,.0012,prof*.0036,12 if hi else 4,up=(s*.5,0,.87));m.add(P,F,LENS if False else GOLD)
            P,F=tube(np.stack([p0+[0,.002,0],p0+[-s*.001,.003,-.006],pc]),.0007,.0007,6 if hi else 3,up=(.3,1,.2));m.add(P,F,GOLD)
    z=lambda x:z0+zc(np.abs(x))*S
    k=24 if hi else (5,3,2)[lod];xb=np.linspace(-.105,.105,k);m.add(*tube(np.stack([x0+xb*S,y0+(.101+.004*(1-(xb/.105)**2))*S,z(xb)+.0008],1),.0014,.0017,sides),GOLD)
    k=24 if hi else (6,4,3)[lod];a=np.linspace(0,np.pi,k);xb=.030*np.cos(a);m.add(*tube(np.stack([x0+xb*S,y0+(.018+.030*np.sin(a))*S,z(xb)+.001],1),.0013,.0015,sides,up=(0,0,1)),GOLD)
    return m.out()
def orient(P,F):
    """make every connected piece face outward"""
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    e=F[:,[0,1,1,2]].reshape(-1,2);_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(P),)*2),directed=False)
    c=np.stack([np.bincount(l,P[:,i])/np.bincount(l) for i in range(3)],1)[l[F[:,0]]];A,B,C=(P[F[:,i]]-c for i in range(3))
    v=np.bincount(l[F[:,0]],np.einsum('ij,ij->i',A,np.cross(B,C)),l.max()+1);bad=v[l[F[:,0]]]<0;F=F.copy();F[bad]=F[bad][:,::-1];return F
def meshy(i):
    d=np.load('/tmp/w/meshy.npz');l=np.load('/tmp/w/mlab.npy');k=l==i;r=np.cumsum(k)-1;return d['P'][k].astype(float),r[d['F'][k[d['F'][:,0]]]]
def chainpath(t,n=72):
    x0=.012;p=np.arange(n)/n*2*np.pi-np.pi/2;s=np.sin(p)
    x=x0+.066*np.sign(np.cos(p))*np.abs(np.cos(p))**.9;y=1.645+.065*s;z=.035-.080*s
    zs=z.copy()
    for i in range(n):
        if s[i]<-.35:
            m=0
            for dx in (-.008,0,.008):
                for dy in (-.008,0,.008):
                    h=t.ray_cast(Vector((x[i]+dx,y[i]+dy,.14)),Vector((0,0,-1)))[0]
                    if h:m=max(m,h.z)
            zs[i]=max(z[i],m+.004)
    f=np.fft.rfft(zs);f[9:]=0;zs=np.fft.irfft(f,n)
    return np.stack([x,y,zs],1)
def chainframes(C):
    n=len(C);T=np.roll(C,-1,0)-np.roll(C,1,0);T/=np.linalg.norm(T,axis=1,keepdims=True)
    c=C.mean(0);O=C-c;O-=(O*T).sum(1,keepdims=True)*T;O/=np.linalg.norm(O,axis=1,keepdims=True);return T,O,np.cross(T,O)
def chain_hi(t):
    P,F=meshy(2);c=P.mean(0);ring=P[P[:,1]>.45]
    # plane of the ring
    w,v=np.linalg.eigh(np.cov((ring-ring.mean(0)).T));n=v[:,0]*np.sign(v[2,0]);xx=np.cross([0,1,0],n);xx/=np.linalg.norm(xx);R=np.stack([xx,np.cross(n,xx),n])
    Q=(P-ring.mean(0))@R.T;rq=Q[P[:,1]>.45]
    A=np.c_[rq[:,:2]*2,np.ones(len(rq))];s=np.linalg.lstsq(A,(rq[:,:2]**2).sum(1),rcond=None)[0];Q[:,:2]-=s[:2];rad=np.sqrt(s[2]+s[0]**2+s[1]**2)
    C=chainpath(t);T,O,B=chainframes(C);L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(C,-1,0)-C,axis=1))];sc=L[-1]/(2*np.pi*rad)
    print('chain ring radius',rad,'scale',sc,'perimeter',L[-1])
    th=(np.arctan2(Q[:,1],Q[:,0])+np.pi/2)%(2*np.pi);r=np.hypot(Q[:,0],Q[:,1])-rad;arc=th/(2*np.pi)*L[-1]
    ip=lambda A:np.stack([CubicSpline(L,np.r_[A[:,i],A[:1,i]],bc_type='periodic')(arc) for i in range(3)],1)
    k=1.12*sc;out=ip(C)+ip(O)*(r*k)[:,None]+ip(B)*(Q[:,2]*k)[:,None]*np.sign(B[0,2])
    # pendant hangs rigidly from the lowest point
    pen=(Q[:,1]<-rad-.022)|((abs(Q[:,0])<.034)&(Q[:,1]<-rad+.055)&(r<.2)&((r>.03)|(abs(Q[:,2])>.034)))
    al=np.radians(27);dn=np.array([0,-np.cos(al),np.sin(al)]);fw=np.array([0,np.sin(al),np.cos(al)]);k2=1.18*sc
    yy=-(Q[:,1]+rad);zz=np.where(Q[:,2]<0,Q[:,2]*.45,Q[:,2])
    pp=C[0]+np.outer(Q[:,0]*k2,[1,0,0])+yy[:,None]*k2*dn+(zz*k2)[:,None]*fw
    bl=np.clip((yy-.02)/.03,0,1);w=np.where(abs(Q[:,0])<.05,np.where(pen,1,0),bl)[:,None]
    w=np.where(yy[:,None]>.05,1.,w)
    global PEN;PEN=(w[:,0]>.99);return out*(1-w)+pp*w,F,np.full(len(F),GOLD),(C,T,O,B,k,sc)
def wrist(B):
    hand=B[(B[:,0]>.40)&(B[:,1]<1.06)&(B[:,1]>.96)]
    a=hand[hand[:,1]>1.04].mean(0);b=hand[hand[:,1]<.985].mean(0);A=(b-a)/np.linalg.norm(b-a)
    f=np.array([.92,0,.39]);f-=f@A*A;f/=np.linalg.norm(f);u=np.cross(f,A)
    return a,A,f,u
def band_curve(B,c,A,f,u,half=.009,clear=.0012):
    k=(B[:,0]>.38)&(abs((B-c)@A)<half);q=B[k]-c;x=q@u;y=q@f;m=np.array([(x.min()+x.max())/2,(y.min()+y.max())/2]);a=np.arctan2(y-m[1],x-m[0]);r=np.hypot(x-m[0],y-m[1])
    from scipy.spatial import ConvexHull
    pts=np.c_[x,y];h=pts[ConvexHull(pts).vertices]
    d=np.linspace(0,2*np.pi,180,endpoint=False);D=np.c_[np.cos(d),np.sin(d)];sup=(h@D.T).max(0)+clear+.0
    dd=np.gradient(np.r_[sup[-2:],sup,sup[:2]],d[1])[2:-2];C=sup[:,None]*D+dd[:,None]*np.c_[-np.sin(d),np.cos(d)]
    f1=np.fft.rfft(C,axis=0);f1[7:]=0;return np.fft.irfft(f1,180,axis=0)
def flat(B,c,A,f):
    # turn the watch to the flattest part of the back of the wrist
    best=None
    for d in np.radians(np.arange(-40,41,4)):
        g=f*np.cos(d)+np.cross(A,f)*np.sin(d);u=np.cross(g,A);cu=band_curve(B,c,A,g,u);i=np.argmax(cu[:,1]);w=cu[(abs(cu[:,0]-cu[i,0])<.026)&(cu[:,1]>0)];v=cu[i,1]-w[:,1].min()
        if best is None or v<best[0]:best=(v,g,u,np.degrees(d))
    print('watch turn',best[3],'sag',best[0]);return best[1],best[2]
def watch(B,hi=True,lod=0):
    a,A,f,u=wrist(B);c=a+A*.013;f,u=flat(B,c,A,f);cu=band_curve(B,c,A,f,u);to3=lambda p,ax,o:c+p[...,:1]*u+p[...,1:2]*f+ax[...,None]*A+o
    m=M();L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(cu,-1,0)-cu,axis=1))]
    top=cu[np.argmax(cu[:,1])]
    if hi:
        P,F=meshy(3);cen=np.array([(P[:,0].min()+P[:,0].max())/2,(P[:,1].min()+P[:,1].max())/2,0]);
        ring=P;w,v=np.linalg.eigh(np.cov((P-P.mean(0)).T));n=v[:,0]*np.sign(v[2,0]);xx=np.cross([0,1,0],n);xx/=np.linalg.norm(xx);R=np.stack([xx,np.cross(n,xx),n]);Q=(P-P.mean(0))@R.T
        s=.056/.29;Q-=[-.006,.036,0];keep=(abs(Q[F][:,:,1])-np.where(Q[F][:,:,1]>0,-.036,.036)<.225).all(1)
        print('watch canonical',Q.min(0),Q.max(0));zb=np.percentile(Q[abs(Q[:,1])<.1][:,2],.5)
        G=F[keep];ids=np.unique(G);re=np.zeros(len(Q),int);re[ids]=np.arange(len(ids));Q=Q[ids];G=re[G]
        o=c+top[0]*u*0+(top[1]-.0005)*f;W=o+np.outer(Q[:,0]*s,A)+np.outer(Q[:,1]*s,u)*-1*-1+np.outer((Q[:,2]-zb)*s,f)
        reg=np.where((np.hypot(Q[G][:,:,0].mean(1)+.0,Q[G][:,:,1].mean(1))<.121)&(Q[G][:,:,2].mean(1)>0),DIAL,GOLD)
        m.add(W,G,reg)
        nl=22;half=(-.0085,.0085)
        for i in range(nl):
            for w0,w1,ph in ((-.0112,-.0050,0),(-.0046,.0046,.5),(.0050,.0112,0)):
                s0=((i+ph+.04)/nl)*L[-1];s1=((i+ph+.96)/nl)*L[-1];ss=np.linspace(s0,s1,7)%L[-1]
                e=np.array([.35,.8,1,1,1,.8,.35]);ip=lambda ss:np.stack([np.interp(ss,L,np.r_[cu[:,j],cu[:1,j]]) for j in (0,1)],1)
                p=ip(ss);tn=ip((ss+.0004)%L[-1])-ip((ss-.0004)%L[-1]);tn/=np.linalg.norm(tn,axis=1,keepdims=True);no=np.c_[tn[:,1],-tn[:,0]]
                if (no*(p-cu.mean(0))).sum()<0:no=-no
                g=[];ws=np.linspace(w0,w1,7);ew=np.array([.35,.85,1,1,1,.85,.35])
                for j,wv in enumerate(ws):
                    q=p+no*(.0030*np.minimum(e,ew[j]))[:,None];g.append(to3(q,np.full(7,wv),0))
                g=np.array(g).reshape(-1,3);g2=np.array([to3(p,np.full(7,wv),0) for wv in ws]).reshape(-1,3)
                Fq=[]
                for r in range(6):
                    for q in range(6):Fq+=quads(r*7+q,r*7+q+1,r*7+q+8,r*7+q+7)
                bd=[q for q in range(7)]+[r*7+6 for r in range(1,7)]+[42+q for q in range(5,-1,-1)]+[r*7 for r in range(5,0,-1)]
                for q in range(len(bd)):a1,b1=bd[q],bd[(q+1)%len(bd)];Fq+=quads(b1,a1,a1+49,b1+49)
                m.add(np.r_[g,g2],np.r_[np.array(Fq),np.array(Fq[:72])[:,::-1]+49],GOLD)
    return m.out(),(c,A,f,u,cu,L,to3)
def band_lo(info,n):
    c,A,f,u,cu,L,to3=info;ss=np.arange(n)/n*L[-1];p=np.stack([np.interp(ss,L,np.r_[cu[:,j],cu[:1,j]]) for j in (0,1)],1)
    # push out so the coarse band does not cut into the wrist
    cc=cu.mean(0);p=cc+(p-cc)*(1+.35*(np.pi/n)**2);no=(p-cc)/np.linalg.norm(p-cc,axis=1,keepdims=True)
    R=[(-.0112,-.0005),(-.0102,.0030),(.0102,.0030),(.0112,-.0005)];P=np.concatenate([to3(p+no*h,np.full(n,w),0) for w,h in R]);F=[]
    for r in range(3):
        for i in range(n):F+=quads(r*n+i,r*n+(i+1)%n,(r+1)*n+(i+1)%n,(r+1)*n+i)
    F=np.array(F);a,b,d=P[F[0]];
    e=P[F].mean(1);N=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);ctr=to3(cc[None],np.zeros(1),0)[0]
    if ((e-ctr)*N).sum()<0:F=F[:,::-1]
    return P,F
