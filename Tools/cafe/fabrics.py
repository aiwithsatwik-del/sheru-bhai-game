"""PBR atlas for Coast staff. Coordinates come from the dressmaker's panels."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

def maps(name, charts, out):
    folder = out/name
    folder.mkdir(parents=True,exist_ok=True)
    random = np.random.default_rng(151)
    rgb = np.zeros((1024,1024,3))+70
    ao,rough,metal,height,dye = [np.full((1024,1024),v) for v in (.93,.72,0.,0.,0.)]
    for key,(box,aa,v,pts) in charts.items():
        left,bot,w,h = box
        t,b = np.mgrid[-4:h+4,-4:w+4]+.5
        u = np.clip(b/w,0,1)
        f = np.clip(t/h,0,1)
        a = u
        col = np.clip(np.searchsorted(aa,a)-1,0,len(aa)-2)
        row = np.clip(np.searchsorted(v,f)-1,0,len(v)-2)
        def frac(arr,v,i): return ((v-arr[i])/(arr[i+1]-arr[i]))[...,None]
        l,r = frac(aa,a,col),frac(v,f,row)
        def interp(j): return (1-l)*pts[j,col]+l*pts[j,col+1]
        x,y,z = np.moveaxis((1-r)*interp(row)+r*interp(row+1),2,0)
        a = np.arctan2(x,z) if key=="head" else (u-.5)*2*np.pi
        sl = np.s_[bot-4:bot+h+4,left-4:left+w+4]
        c,occ,gloss,met,relief,mask = [i[sl] for i in (rgb,ao,rough,metal,height,dye)]
        def paint(m,color):
            alpha = np.clip(np.array(m,dtype=float),0,1)[...,None]
            c[:] = c*(1-alpha)+np.array(color)*alpha
        def ellipse(x,y,w,h): return (x/w)**2+(y/h)**2
        def ramp(d,w): return np.clip(.5+d/w,0,1)
        def edge(d,sz): return ramp(sz-np.abs(d),.002)
        def along(d,sz): return np.exp(-(d/sz)**2)
        coral,gold,linen = [227,79,57],[245,180,75],[239,212,173]
        noise = random.normal(size=u.shape)
        marbling = gaussian_filter(noise,4)*12
        stitch = np.sin(b*2.35)*np.sin(t*2.4)
        relief[:] = noise*.048+stitch*.083+marbling*.12
        gloss[:] = .72+noise*.048+marbling*.067
        occ[:] = .97-.06*np.abs(marbling)
        paint(1,[12,99,101])
        if key in ['arm','palm','digit','head','tail','ear','wave','hair']:
            fibers = gaussian_filter(noise,(2,.5))*3.5
            paint(1,[133,102,81])
            gloss[:] = .83+.04*marbling+.04*fibers
            relief[:] = .105*fibers+.04*noise
            if key in ['wave','hair']:
                paint(1,[46,33,30])
                paint(.23*np.sin(11*a+f*5)**4,[117,82,59])
            if key=='tail':
                paint(ramp(np.cos(f*7*np.pi+.3*np.cos(a)),.25),[45,34,32])
                paint(ramp(.11-f,.025),[37,25,24])
            if key=='ear':
                paint(1,[47,31,26])
                paint(ramp(1-ellipse(a,f-.52,1.09,.35),.25),[166,102,83])
            if key=='head':
                X = np.abs(x)
                front = a**2<2.38
                stripe = X-.046
                paint(ramp(y-1.55,.08),[68,52,42])
                paint(front*along(y-1.462+.11*X,.027),[203,165,123])
                paint(front*ramp(1-ellipse(x,y-1.446,.069,.036),.25),[240,205,163])
                arch = 1.506+stripe*.20-5*stripe**2
                paint(front*along(y-arch,.035)*ramp(X-.015,.017),[47,35,32])
                paint(front*along(y-arch-.044,.012)*ramp(X-.014,.01)*ramp(.098-X,.02),[255,225,187])
                paint(front*along(y-arch-.032,.005)*ramp(X-.025,.009)*ramp(.085-X,.015),[43,25,21])
                paint(front*along(x,.009)*ramp(y-1.50,.02),[184,155,128])
                if name=='cafe_chef':
                    paint(1,[166,65,26])
                    paint(front*ramp(1-ellipse(x,y-1.438,.079,.042),.31),[252,230,196])
                    paint(front*along(y-arch-.034,.015)*ramp(X-.009,.009)*ramp(.082-X,.014),[248,222,189])
                    paint(front*along(y-arch,.014)*ramp(X-.019,.009)*ramp(.109-X,.014),[89,37,21])
                    paint(front*along(X-.103-(1.472-y)*.74,.018)*ramp(1.493-y,.028),[247,210,171])
                line = 1.433+.007*(X/.046)**2
                paint(front*edge(y-line,.0024)*ramp(.048-X,.004),[46,18,18])
                paint(front*edge(x,.0015)*(y>line)*(y<1.46),[54,25,22])
                for ix,iy in [(31,450),(39,454),(47,449),(37,445)]:
                    paint(front*along(np.hypot(X-ix*.001,y-1-iy*.001),.0017),[102,66,43])
                eye = ellipse(stripe,y-arch,.024,.015)
                paint(front*ramp(1.45-eye,.11),[29,14,11])
                paint(front*ramp(.88-eye,.12),[247,229,201])
                iris = np.hypot(stripe+.003,y-1.506)
                inside = front*(eye<1)*(iris<.015)
                paint(inside,[70,36,18])
                paint(inside*along(iris-.0105,.0028)*ramp(1.51-y,.017),[254,160,45])
                paint(inside*(iris<.0085),[16,9,9])
                paint(inside*along(np.hypot(x-np.sign(x)*.043+.004,y-1.512),.0036),[255,255,251])
                gloss[inside]=.48
                relief[inside]=0
            c[:] += (fibers*8)[...,None]
        if key=='nose':
            paint(1,[57,35,30])
            paint(ellipse(abs(x)-.009,y-1.46,.005,.004)<1,[13,8,8])
            gloss[:] = .37+.035*noise
        if key in ['badge','gold','petals']:
            paint(1,gold)
            if key!='petals':
                met[:] = 1
                gloss[:] = .28+.08*marbling
                paint(edge(f-.5,.23)*.34,[255,232,166])
            else:
                paint(f,coral)
                paint(along(f-.82,.09)*.48,linen)
        if key in ['top','hem','sleeve']:
            if key=='top':
                d = np.abs(np.abs(x)-(.006+np.clip(y-1.156,0,.17)*.26))
                d = np.where((y>1.145)&(np.abs(a)<1.15),d,.2)
                d = np.minimum(d,abs(y-1.336))
                motif = y*216
            elif key=='hem':
                d = np.abs(y-.55)
                motif = a*23
            else:
                d = np.abs(t*.002)
                motif = a*11
            paint(d<.012,coral)
            paint(edge(d-.014,.0015),gold)
            motif = np.cos(motif)
            thread = edge(d-.023-motif*.006,.002)+edge(d-.033,.004)*(motif>.6)
            paint(thread,gold)
            relief[:] += .21*thread
            gloss[:] -= .21*np.clip(thread,0,1)
            occ[:] -= .14*along(d-.014,.004)
            c[:] += (6*np.sin(10*a+4*f)*np.cos(f*6))[...,None]
        if key=='hem' and name=='cafe_host':
            # Sew the apron into the same skin so the edge never penetrates the lap.
            border = np.minimum(y-.736,.144-np.abs(x)-.10*(y-.74))
            on = (z>0)&(border>0)
            paint(on,linen)
            pocket = np.maximum(abs(x-.058)-.041,abs(y-.86)-.048)
            paint(on&(pocket<0),[250,224,184])
            stitchline = edge(border-.01,.002)+edge(pocket,.0025)
            paint(on*stitchline,[159,102,73])
            relief[:] += on*(.2*stitchline+.12*along(border,.006))
            occ[:] -= .21*(z>0)*along(border+.004,.006)
            paint((z>0)*along(border+.004,.006),[8,65,67])
        if key in ['bow','apron','tie']:
            paint(1,linen)
            hemline = np.minimum.reduce([u*w,(1-u)*w,t,h-t])
            seam = along(hemline-5,1)
            if key=='apron':
                pocket = np.maximum(abs(x-.064)-.044,abs(y-.87)-.049)
                seam += edge(pocket,.002)
                paint(pocket<0,[251,223,180])
            paint(seam,[167,107,77])
            relief[:] += .27*seam
            occ[:] -= .12*seam
        if key=='pants':
            paint(1,[38,42,61])
            paint(y<.176,[131,98,77])
            paint(edge(y-.197,.002)+edge(abs(a)-1.5,.043),[63,67,82])
        if key=='shoe':
            paint(1,coral)
            paint((y<.03),[238,213,182])
            paint((y<.008),[91,46,31])
            lace = (z>.063)&(z<.138)&(y>.056)&(abs(x-.086)<.034)
            paint(lace*(np.cos(440*z+np.abs(x-.086)*110)>.2),[250,166,119])
            gloss[:] -= .2
        if name=='cafe_chef':
            if key in ['top','seat','sleeve','cap']:
                paint(1,[243,237,225])
                if key=='cap':
                    paint(1,[229,209,174])
                    paint(edge(y-1.598,.003),[166,135,107])
                    occ[:] -= .15*np.cos(a*14)**6*(y>1.6)
                if key=='top':
                    paint((z>0)*edge(abs(x)-.093,.002),[172,150,128])
                    for by in [1.054,1.129,1.204,1.279]:
                        button = np.hypot(abs(x)-.067,y-by)
                        paint((z>0)*(button<.015),[54,41,35])
                        paint((z>0)*(button<.009),[100,76,66])
                        relief[:] += .7*(z>0)*along(button,.012)
                        gloss[button<.015]=.36
                if key=='sleeve':
                    paint(t<20,[221,205,181])
                    paint(along(t-21,2),[163,136,114])
                    relief[:] += .45*along(t-19,2)
            if key in ['tie','hem','bow']:
                paint(1,[206,166,119])
                seam = np.minimum.reduce([u*w,(1-u)*w,t,h-t])
                pocket = np.maximum(abs(x)-.136,abs(y-.744)-.106)
                paint(pocket<0,[217,179,136])
                paint(edge(pocket,.003)+along(seam-9,2),[135,89,57])
                relief[:] += .32*edge(pocket,.004)
                grime = along(x+.11,.066)*along(y-.65,.063)+along(x-.149,.049)*along(y-.84,.045)
                paint(grime*np.clip(marbling+.18,0,.66),[159,91,25])
            if key=='pants':
                paint(1,[39,38,55])
                weave = ((np.sin(2*np.pi*u*16)>0).astype(float)+(np.sin(2*np.pi*y*35)>0).astype(float))/2
                paint(weave*.89,[232,225,216])
            if key=='shoe':
                paint(1,[38,32,31])
                paint(y<.025,[19,17,16])
                paint((np.cos(16*a)>.68)*(z>.125)*edge(y-.047,.006),[8,6,5])
            if key in ['palm','arm','digit']:
                paint(1,[51,34,28])
            if key in ['tail','ear','ruff']:
                paint(1,[168,67,26])
                if key=='tail':
                    paint(ramp(np.cos(23*f),.23),[84,35,22])
                if key=='ear':
                    paint(1,[246,213,171])
                    paint(ellipse(a,f-.51,1.42,.39)<1,[68,35,24])
                if key=='ruff':
                    paint(along(a+.51-.76*f,.32),[245,213,161])
        c[:] += (noise*3+marbling*4+stitch*4)[...,None]
    rgb[169:281,922:978]=[20,19,19] if name=='cafe_chef' else [105,55,37]
    du,dv = np.gradient(height)
    n = np.dstack([-dv,-du,np.ones_like(du)])
    n = .5+.5*n/np.linalg.norm(n,axis=2)[...,None]
    for key,data in dict(basecolor=rgb/255,ao=ao,metallic=metal,normal=n,roughness=rough,
            orm=np.dstack([ao,rough,metal]),dye=dye).items():
        if key=='dye' and not name.startswith('town'):continue
        path = folder/(name+'_'+key+'.png')
        Image.fromarray(np.round(255*data[::-1]).clip(0,255).astype('uint8')).save(str(path))
    return folder
