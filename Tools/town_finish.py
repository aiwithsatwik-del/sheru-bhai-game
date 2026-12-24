"""Hand-built furniture for the coast. All coordinates in metres, front toward -Y."""
from math import sin, cos, pi, radians, sqrt
import numpy as np
from town_kit import WHITE, IVORY, bar, turned, flat, box, place, building


import os
import json

building.materials({"town_pictures": (WHITE,0,.6,0)}, {})
with open(os.path.join(os.path.dirname(__file__), "..", "Art", "Textures", "town", "town_pictures.json")) as fp:
    ART = json.load(fp)


def art_uv(name,u,v):
    a=ART[name]
    return ((a["left"]+1+(a["width"]-2)*u)/2048, 1-(a["top"]+1+(a["height"]-2)*(1-v))/2048)


def print_face(r, at, name, x, d, z, w, h):
    flat(r,at,[(x+(u-.5)*w,d,z+(v-.5)*h) for u,v in ((0,0),(1,0),(1,1),(0,1))],
         "town_pictures",uv=[art_uv(name,u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))])

SEA = (.009, .20, .19)
CLAY = (.76, .16, .075)
WICKER = (.62, .317, .115)
CREAM = (.97, .808, .55)


def rail(r, at, path, radius, mat="wood", col=WHITE, sides=6, caps=True):
    """Parallel-transport a varying section through bends, including vertical tangents."""
    v = np.array(path, float)
    axis = np.array([1., 0., 0.])
    rings = []
    for j, p in enumerate(v):
        t = v[min(len(v)-1, j+1)] - v[max(j-1, 0)]
        t /= np.linalg.norm(t)
        if abs(np.dot(t, axis)) > .998:
            axis = np.eye(3)[np.argmin(abs(t))]
        axis = axis - t * np.dot(axis, t)
        axis /= np.linalg.norm(axis)
        perp = np.cross(t, axis)
        rad = radius[j] if isinstance(radius, (list, tuple)) else radius
        rings.append([p + rad * (axis * cos(a) + perp * sin(a))
                      for a in np.arange(sides) * 2*pi/sides])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            flat(r, at, [a[k-1], a[k], b[k], b[k-1]], mat, col)
    if caps:
        flat(r, at, rings[0][::-1], mat, col)
        flat(r, at, rings[-1], mat, col)


def ring(r, at, z, rad, thick, mat, col=WHITE, n=16, section=4):
    r.at, r.tint = at, col
    r.hoop(0, 0, z, rad, thick, mat, n, section)
    r.tint = WHITE


def pillow(r, at, bounds, tint, edge=.045, crown=.012):
    r.at, r.tint = at, tint
    r.puff(*bounds, "cloth", edge, crown, False)
    r.tint = WHITE


def bentwood(r, at):
    # A single bent rail flows from one rear foot over the arch to the other.
    for width, height, outer in ((.205, .861, True), (.139, .794, False)):
        leg = [(-.177,.181,0),(-.144,.143,.17),(-.141,.126,.42)] if outer else [(-.114,.16,.435)]
        hoop = [(width*sin(a), .207 + .026*cos(a), .672 + (height-.672)*cos(a))
                for a in np.linspace(-pi/2, pi/2, 13)]
        path = leg + hoop + [(-x,y,z) for x,y,z in leg[::-1]]
        rail(r, at, path, .019 if outer else .013, sides=8)
    for s in (-1, 1):
        rail(r, at, [(s*.171,-.173,0),(s*.145,-.144,.175),(s*.138,-.138,.43)],
             [.014,.016,.022], sides=8)
    ring(r, at, .205, .20, .011, "wood", n=14, section=8)
    turned(r, at, [(0,.4),(.207,.4),(.22,.415),(.22,.448),(.204,.46),(.184,.458)], "wood", sides=20)
    rim=[(cos(a),sin(a)) for a in np.arange(20)*pi/10]
    flat(r,at,[(.187*u,.187*v,.458) for u,v in rim],"town_pictures",
         uv=[art_uv("cane",.5+.42*u,.5+.42*v) for u,v in rim])


def veranda(r, at, tint=SEA):
    # The barrel has two visible faces. UV travel follows the weave around the bend.
    def edge(a, upper, offset=0):
        radius = (.291 if upper else .255) + offset
        return (radius*sin(a), radius*cos(a), .684+.171*cos(a)+.024*cos(2*a) if upper else .366)
    angles = np.linspace(-1.98, 1.98, 13)
    for sign in (-1,1):
        for i,(a,b) in enumerate(zip(angles, angles[1:])):
            pts=[edge(a,False,sign*.008),edge(a,True,sign*.008),edge(b,True,sign*.008),edge(b,False,sign*.008)]
            u=(i%6)/6
            uv=[art_uv("cane",u,0),art_uv("cane",u,1),art_uv("cane",u+1/6,1),art_uv("cane",u+1/6,0)]
            flat(r, at, pts[::sign], "town_pictures", uv=uv[::sign])
    rail(r, at, [edge(a, True) for a in angles], .019, "paint", WICKER, 5)
    for a in (-1.98,-1.,0,1.,1.98):
        rail(r, at, [edge(a,False,.008),edge(a,True,.008)], .017, "paint", WICKER, 5)
    turned(r, at, [(0,.317),(.245,.317),(.266,.338),(.266,.374),(.246,.39)], "paint", sides=12,tint=WICKER)
    for sx in (-1,1):
        for sy in (-1,1):
            p=(.182*sx,.182*sy,0)
            q=(.171*sx,.171*sy,.072)
            rail(r, at, [p,q], [.016,.019], "gold", sides=5, caps=False)
            rail(r, at, [q,(.134*sx,.134*sy,.335)], [.02,.029], sides=5, caps=False)
    turned(r, at, [(0,.362),(.235,.362),(.251,.395),(.251,.442),(.237,.464),
                   (.182,.478),(0,.464)], "cloth", sides=14, tint=tint)
    ring(r, at, .447, .249, .0045, "cloth", CREAM, 14, 3)
    def lean(x,y,z):
        return at(x+.17*(z-.596), y+.19*(z-.596), z-.087*x)
    pillow(r, lean, (-.151,.085,.452,.151,.219,.751), CLAY if tint==SEA else SEA, .064, .024)
    for a in (-1.52,-.55,.55,1.52):
        rail(r, at, [edge(a,False,.008),edge(a,True,.008)],.007,"paint",(.36,.15,.039),4,False)


def bistro(r, at, radius=.385):
    # Turned cast pedestal and three flared feet, with a radiused lip around the stone.
    if building.LOD:
        turned(r, at, [(.242,0),(.042,.064),(.038,.695),(radius,.708),(radius,.75),(0,.75)], "black", sides=16)
        return
    turned(r, at, [(.055,.061),(.087,.113),(.051,.181),(.031,.252),
                   (.035,.602),(.071,.663),(.161,.71)], "black", sides=8)
    for a in (0, 2*pi/3, -2*pi/3):
        leg=[(d*sin(a),-d*cos(a),z) for d,z in ((.053,.116),(.146,.142),(.197,.108),(.239,.044),(.286,.026))]
        rail(r, at, leg, [.038,.031,.026,.022,.02], "black", sides=4, caps=False)
        turned(r, at, [(.024,0),(.03,.019),(.018,.043),(0,.052)], "gold", *leg[-1][:2], sides=5)
    turned(r, at, [(0,.703),(radius-.012,.703),(radius,.718),(radius,.737),(radius-.012,.75)], "gold", sides=18)
    turned(r, at, [(radius-.011,.749),(0,.749)], "trim", sides=18)
    turned(r, at, [(.041,.215),(.053,.218),(.041,.228)], "gold", sides=7)


def stool(r, at, tint=CLAY):
    for i in range(4):
        a=pi/4+i*pi/2
        path=[(d*sin(a),d*cos(a),z) for d,z in ((.202,0),(.178,.256),(.176,.287),(.173,.313),(.148,.65),(.143,.705))]
        rail(r, at, path, [.014,.018,.026,.017,.024,.031])
    ring(r, at, .272, .175, .014, "gold", n=14)
    turned(r, at, [(0,.668),(.193,.668),(.204,.707),(.19,.72)], "wood", sides=14)
    turned(r, at, [(.194,.704),(.204,.745),(.187,.78),(0,.785)], "cloth", sides=16,tint=tint)
    for i in range(4):
        turned(r, at, [(.014,.779),(0,.789)], "gold", .109*cos(i*pi/2), .109*sin(i*pi/2), sides=5)


def terrace(r, at, tint=SEA):
    for s in (-1,1):
        x=.217*s
        for a,b in [((x,-.228,.016),(x,.236,.902)),((x,.244,.012),(x,-.205,.44))]:
            rail(r, at, [a,b], .025, "wood", sides=4)
        turned(r, at, [(.022,0),(.022,.014),(0,.018)], "gold", x, -.022,.418, 6, axis="u")
        rail(r, at, [(x*.76,.129,.455),(x,.165,.456),(x,.181,.398)],.009,"cloth",CREAM,4)
    for j in range(5):
        d=-.2+.08*j
        box(r, at, -.23,d,.391,.23,d+.072,.418,"wood",skip="lr")
    for j in range(4):
        z=.548+j*.096
        d=.04+(z-.548)*.523
        def tilt(u,offset,h):
            return at(u, d+offset+.523*h, z+h)
        box(r, tilt,-.219,-.019,0,.219,.015,.081,"paint",tint,.006,"lr")
    pillow(r,at,(-.198,-.205,.417,.198,.146,.47),tint,.023,.004)

def booth(r, at, tint=SEA):
    # Upholstered roll and a continuous timber kickboard beneath three sprung pads.
    box(r, at, -.972,-.196,.006,.972,.304,.334,"wood",soft=.015,skip="bt")
    box(r, at, -.965,-.202,.068,.965,-.196,.082,"gold",skip="ktblr")
    for x in (-.643,0,.643):
        pillow(r,at,(x-.321,-.234,.316,x+.321,.202,.463),tint,.06,.014)
        pillow(r,at,(x-.321,.136,.456,x+.321,.319,1.137),tint,.075,.036)
        for side in (-1,1):
            for z in (.683,.898):
                turned(r,at,[(0,.104),(.013,.113),(.017,.153)],"gold",x+.138*side,0,z,7,axis="d")
    turned(r,at,[(0,-.963),(.074,-.963),(.074,.963),(0,.963)],"cloth",0,.23,1.098,12,tint,"u")
    for z,d in ((.408,-.25),(1.065,.156)):
        rail(r,at,[(-.954,d,z),(.954,d,z)],.006,"cloth",CREAM,5)


def corner(r, at):
    for x,y,w,yaw in ((-.49,.7,.84,0),(1.05,-.196,.443,-74)):
        def f(u,d,z):
            a=radians(yaw)
            return at(x+u*cos(a)-d*sin(a),y+u*sin(a)+d*cos(a),z)
        box(r,f,-w,-.319,.09,w,.327,.281,"wood",soft=.026)
        for s in (-1,1):
            for k in (-1,1):
                turned(r,f,[(.024,0),(.049,.11)],"gold",s*(w-.075),k*.24,0,6)
            pillow(r,f,((w-.073)*s-.078,-.331,.274,(w-.073)*s+.078,.321,.675),SEA)
        pillow(r,f,(-w+.128,-.349,.262,w-.128,.201,.461),SEA,.07,.013)
        pillow(r,f,(-w+.113,.14,.419,w-.113,.34,.946),SEA,.08,.025)
        rail(r,f,[(-w+.132,-.35,.41),(w-.132,-.35,.41)],.005,"cloth",CREAM,4)
        pillow(r,f,(-w+.14,-.059,.459,-w+.46,.15,.777),CLAY,.063,.024)
    turned(r,at,[(.29,0),(.174,.088),(.14,.346),(.372,.39),(.372,.42),(0,.42)],"wood",-.34,-.36,0,14)
    turned(r,at,[(.363,.393),(.381,.401),(.369,.418)],"gold",-.34,-.36,0,14)
    turned(r,at,[(.18,0),(.145,.05),(.021,.084),(.021,1.317),(.063,1.42)],"gold",.58,.74,0,9)
    turned(r,at,[(.26,1.218),(.18,1.562),(0,1.562)],"cloth",.58,.74,0,16,CREAM)
    turned(r,at,[(0,1.217),(.231,1.217)],"light",.58,.74,0,12)


def lounger(r, at, tint=SEA):
    for s in (-1,1):
        x=s*.312
        rail(r,at,[(x,-.82,.222),(x,-.51,.214),(x,-.16,.206),(x,.14,.204),
                   (x,.21,.235),(x,.421,.568),(x,.599,.845)],.032,sides=5)
        for d in (-.608,.144):
            rail(r,at,[(x,d,.206),(x,d-.025,.047),(x,d+.044,.018),(x,d+.248,.018),
                       (x,d+.28,.075),(x,d+.107,.218)],.021,sides=4)
    for d,z in ((-.705,.21),(.081,.21),(.364,.477),(.54,.753)):
        rail(r,at,[(-.312,d,z),(.312,d,z)],.017,sides=4,caps=False)
    pillow(r,at,(-.322,-.835,.219,.322,.201,.335),tint,.048,.013)
    def top(u,d,z):
        return at(u,.194+d*.529-z*.849,.225+d*.849+z*.529)
    pillow(r,top,(-.322,0,0,.322,.769,.122),tint,.054,.012)
    turned(r,top,[(0,-.265),(.079,-.258),(.079,.258),(0,.265)],"cloth",0,.623,.193,10,CREAM,"u")
    for side in (-1,1):
        rail(r,at,[(side*.32,-.801,.269),(side*.32,.149,.269),(side*.32,.542,.899)],.006,"cloth",CREAM,3)
    turned(r,at,[(.136,0),(.102,.051),(.065,.315),(.151,.35),(.151,.38),(0,.38)],"wood",.521,-.128,0,8)


def parasol(r, at, tint=SEA):
    turned(r,at,[(.226,0),(.226,.051),(.168,.114),(.034,.133),(.029,2.38),(0,2.39)],"wood",sides=10)
    for i in range(8):
        a=i*pi/4
        def p(q,h,b=0):
            return (q*cos(a+b),q*sin(a+b),h)
        if not building.LOD:
            rail(r,at,[p(.018,2.315),p(.763,2.214),p(1.485,1.971)],.013,sides=3,caps=False)
            rail(r,at,[p(.019,1.837),p(.763,2.214)],.012,"gold",sides=3,caps=False)
        for j in range(3):
            b=j*pi/12
            c=b+pi/12
            col=IVORY if i%2 else tint
            flat(r,at,[(0,0,2.35),p(.76,2.23,b),p(.76,2.23,c)],"cloth",col)
            flat(r,at,[p(.76,2.23,b),p(1.5,1.99,b),p(1.5,1.99,c),p(.76,2.23,c)],"cloth",col)
            flat(r,at,[p(1.5,1.99,b),p(1.5,1.92-.079*sin(j*pi/3),b),
                       p(1.5,1.92-.079*sin((j+1)*pi/3),c),p(1.5,1.99,c)],"cloth",col)

def distant_lounger(r, at, tint):
    for s in (-1,1):
        bar(r,at,[(s*.29,-.7,.02),(s*.29,-.65,.25),(s*.29,.2,.25),(s*.29,.26,.015)],.035,"wood",WHITE,4)
    box(r,at,-.325,-.84,.224,.325,.198,.327,"cloth",tint)
    def back(u,d,h):
        return at(u,.18+.529*d-.849*h,.275+.849*d+.529*h)
    box(r,back,-.325,0,0,.325,.714,.082,"cloth",tint)


def sweet(r, at, x, y, z, kind, tint):
    profile = {
        "LADDU": [(.027,0),(.051,.042),(.036,.073),(0,.089)],
        "GULAB": [(.038,0),(.05,.035),(.037,.059),(0,.074)],
        "PEDA": [(.048,0),(.042,.033),(0,.028)],
        "MOTICHOOR": [(.026,0),(.052,.043),(.037,.079),(0,.096)],
        "JALEBI": [(.05,0),(.048,.021),(.019,.024),(.018,0)]
    }.get(kind)
    if profile:
        turned(r,at,profile,"paint",x,y,z,6,tint)
    else:
        shear=.42 if kind=="KAJU" else 0
        def shear_cut(u,d,h):
            return at(x+u+d*shear,y+d,z+h)
        box(r,shear_cut,-.044,-.037,0,.044,.037,.025 if shear else .046,"paint",tint,skip="b")


def service(r, at, k):
    if k%2:
        turned(r,at,[(.039,0),(.052,.056),(.018,.104),(.021,.13)],"gold",-.145,.015,0,9)
        for j in range(2+k%3):
            x,y=-.145+.052*cos(2.1*j),.015+.054*sin(2.1*j)
            bar(r,at,[(-.145,.015,.123),(x,y,.205)],.005,"leaf",WHITE,3)
            turned(r,at,[(0,0),(.024,.02),(0,.029)],"cloth",x,y,.198,5,CREAM if j else CLAY)
    else:
        turned(r,at,[(.067,0),(.096,.016),(0,.012)],"paint",-.149,0,0,10,IVORY)
        for j in (-1,1):
            sweet(r,at,-.149,j*.045,.015,"PEDA" if k else "LADDU",(.88,.43,.063))

def setting(r, at, k):
    # A folded napkin and a cardamom pod or a pair of sweets.
    box(r,at,-.113,-.264,0,.063,-.175,.006,"cloth",CREAM if k%2 else SEA,skip="b")
    for dx in (-.076,-.059):
        flat(r,at,[(dx,-.262,.011),(dx+.006,-.262,.011),(dx+.006,-.177,.011),(dx,-.177,.011)],"cloth",CLAY)
    if k%2==0:
        sweet(r,at,.007,-.212,.008,"KAJU",(.93,.798,.52))

# Coast Cafe exterior. Facade helpers use outward-facing local coordinates.
from town_kit import front, block, lamp, spot, arch_frame, arched, floor, slabs, lights_on_wire
from building import right, left, back
building.materials({"town_decals":(WHITE,0,.79,0)}, {})
with open(os.path.join(os.path.dirname(__file__), "..","Art","Textures","town","town_decals.json")) as fp:
    ART.update(json.load(fp))


def patina(r, at, key, x, d, z, w, h, ground=False):
    if building.LOD:
        return
    points,uv=[],[]
    for u,v in ((0,0),(1,0),(1,1),(0,1)):
        p=x+(u-.5)*w
        points.append((p,d+(v-.5)*h,z) if ground else (p,d,z+(v-.5)*h))
        uv.append(art_uv(key,u,v))
    flat(r,at,points,"town_decals",uv=uv)


def spray(r,at,x,y,z,size,seed,n=9):
    # Each branch is a folded leaf with one bright upper surface and a dark underside.
    for j in range(n if not building.LOD else max(3,n//2)):
        a=seed+2.4*j
        def tip(t,side,h):
            return (x+size*(t*cos(a)-side*sin(a)),y+size*(t*sin(a)+side*cos(a)),z+size*h)
        h=.45+.23*sin(4*a)
        f=[tip(0,0,0),tip(.16,-.12,h*.66),tip(.392,0,h),tip(.16,.12,h*.66)]
        flat(r,at,f,"leaf")
        if j%3==0:
            flat(r,at,[tip(.1,0,h+.012),tip(.16,-.106,h+.105),tip(.27,0,h+.16),tip(.15,.108,h+.076)],
                 "paint", (.9,.04,.189) if j%2 else CREAM)


def jar(r,at,x,y,z,h,tint=CLAY,seed=7):
    turned(r,at,[(.25*h,0),(.38*h,.72*h),(.32*h,h),(0,.96*h)],"paint",x,y,z,7,tint)
    spray(r,at,x,y,z+h*.93,h*1.4,seed,7)


def lantern(r,at,u,d,z,power=15):
    turned(r,at,[(.09,0),(.11,.214),(0,.248)],"glow",u,d,z,6,(1,.62,.24))
    turned(r,at,[(.146,.212),(.056,.327),(0,.339)],"black",u,d,z,7)
    if not building.LOD:
        lamp(*at(u,d-.075,z+.082),power,.27)


def side_wall(r,at,a,b,hue):
    level=building.LOD
    flat(r,at,[(a,0,0),(b,0,0),(b,0,4.5),(a,0,4.5)],"plaster",hue)
    box(r,at,a,-.066,0,b,0,.67,"stone",skip="kb")
    box(r,at,a,-.087,.67,b,0,.808,"paint",CLAY,skip="kb")
    if level==2:
        return
    for u in (a+.198,b-.198):
        for j in range(6 if not level else 2):
            z=.815+j*(3.39/(6-4*level))
            w=.193 if j%2 else .28
            box(r,at,u-w,-.074,z,u+w,-.003,z+3.39/(6-4*level)-.015,"trim",skip="k")
    for i in range(3):
        u=a+(b-a)*(i+.5)/3
        print_face(r,at,"border",u,-.092,.735,(b-a)/3,.123)
        patina(r,at,"foot",u,-.071,.24,(b-a)/3,.46)
    box(r,at,a,-.123,4.09,b,0,4.197,"trim",skip="kt")


def bay(r, at, u, art=None):
    level=building.LOD
    if level==2:
        return
    if art:
        box(r,at,u-1.481,-.077,1.265,u+1.481,-.002,2.797,"wood",skip="k")
        print_face(r,at,art,u,-.084,2.031,2.859,1.409)
        box(r,at,u-1.53,-.218,2.794,u+1.53,.01,2.916,"paint",CLAY,skip="k")
        return
    arch_frame(r,at,u,.721,1.142,2.58,.145,.25,"trim",IVORY,0,8,True)
    arc=[(u+.716*cos(t),-.012,2.58+.716*sin(t)) for t in np.linspace(0,pi,10)]
    flat(r,at,[(u-.716,-.012,1.15),(u+.716,-.012,1.15)]+arc,"shade")
    for s in (-1,1):
        cx=u+s*.968
        box(r,at,cx-.194,-.266,1.192,cx+.194,-.183,2.635,"paint",SEA,skip="k")
        if not level:
            for j in range(7):
                z=1.276+.172*j
                flat(r,at,[(cx-.151,-.299,z),(cx+.151,-.299,z),(cx+.151,-.269,z+.116),(cx-.151,-.269,z+.116)],"paint",(.022,.302,.27))
    box(r,at,u-.024,-.081,1.154,u+.024,-.024,3.284,"wood",skip="kbt")
    box(r,at,u-.725,-.09,2.52,u+.725,-.027,2.57,"wood",skip="klr")
    box(r,at,u-.989,-.39,1.094,u+.989,0,1.18,"trim",skip="k")
    box(r,at,u-.731,-.434,.896,u+.731,-.108,1.098,"paint",CLAY,skip="k")
    for i in (-1,0,1):
        spray(r,at,u+.485*i,-.285,1.09,.656,3*i+u,6)
    patina(r,at,"streak",u,-.094,.493,1.786,.842)
    box(r,at,u-1.19,-.48,3.452,u+1.19,.01,3.513,"wood",skip="k")
    for i in range(8 if not level else 3):
        x=u-1.24+i*2.48/(8 if not level else 3)
        w=2.48/(8 if not level else 3)
        flat(r,at,[(x,-.55,3.483),(x+w,-.55,3.483),(x+w,0,3.718),(x,0,3.718)],"paint",(.71-.08*(i%2),.124,.049))


def stair(r):
    level=building.LOD
    at=right(10.044)
    # Open landing arch and an alcove planted beneath the sloping run.
    arched(r,at,7.43,0,10.202,4.193,[(8.833,.966,.005,2.38)],CREAM,.144,n=10)
    arch_frame(r,at,8.833,.966,.015,2.38,.121,.067,"trim",n=10)
    for i in range(2):
        y0,y1=(1.2,7.43) if not i else (7.43,8.7)
        lo0,lo1=(0,0) if not i else (4.193,4.193)
        h0,h1=.995+.6*(y0-1.2),.995+.6*(y1-1.2)
        flat(r,at,[(y0,0,lo0),(y1,0,lo1),(y1,0,h1),(y0,0,h0)],"plaster",CREAM)
        flat(r,at,[(y0,.147,h0),(y1,.147,h1),(y1,.147,h1-.98),(y0,.147,h0-.98)],"plaster",CREAM)
    flat(r,at,[(8.7,0,4.193),(10.202,0,4.193),(10.202,0,5.495),(8.7,0,5.495)],"plaster",CREAM)
    box(r,at,8.703,.003,4.503,10.199,.147,5.49,"plaster",CREAM,skip="ftb")
    box(r,at,1.2,.003,0,1.236,.144,.99,"plaster",CREAM,skip="lb")
    box(r,front(),8.51,10.16,0,10.044,10.245,5.5,"plaster",CREAM,skip="b")
    rail(r,at,[(1.21,.072,.999),(8.7,.072,5.496),(10.19,.072,5.496)],.102,"trim",sides=7)
    if level==2:
        return
    at0=front()
    for i in range(25 if not level else 12):
        n=25 if not level else 12
        y=1.2+7.5*i/n
        print_face(r,at0,"border",9.2,y-.006,(i+.5)*4.5/n-.015,1.383,4.5/n-.034)
        if not level and i%3==1:
            jar(r,at0,8.55,y+.15,(i+1)*.18,.257,SEA if i%2 else CLAY,i)
    for j in range(3):
        jar(r,at0,9.58,8.27+.565*j,.015,(.64,.85,.49)[j],(CLAY,SEA,CREAM)[j],j)
    for y,z in ((1.36,1.052),(8.74,5.584)):
        lantern(r,at,y,.072,z)
    if not level:
        block(place(9.51,8.85),-.37,-.881,0,.38,.866,1.41)
        block(place(9.271,10.21),-.766,-.05,0,.767,.05,4.45)


def front_detail(r):
    k=building.LOD
    f=front()
    # Shallow ogee crown over the sign.
    for j in range(14):
        a=-5.4+.55*j
        h=lambda x:5.917+1.02*cos((x+1.55)*pi/7.7)**4
        flat(r,f,[(a,.026,5.4),(a+.55,.026,5.4),(a+.55,.026,h(a+.55)),(a,.026,h(a))],"plaster",CREAM)
        if k==0:
            flat(r,f,[(a,.021,h(a)-.084),(a+.55,.021,h(a+.55)-.084),(a+.55,.021,h(a+.55)),(a,.021,h(a))],"trim")
    if k==2:
        return
    # Recessed opening stays clear. The light box faces out beside the kitchen arch.
    box(r,f,-1.308,-.1,1.15,-.933,-.01,1.98,"gold",skip="k")
    print_face(r,f,"chai",-1.12,-.106,1.56,.342,.772)
    for j in range(7):
        print_face(r,f,"border",-7.286+j*2.428,-3.308,.178,2.422,.205)
    for u in (-6.88,-.21,3.12,5.81):
        if not k:
            patina(r,f,"streak",u,-.009,.506,1.4,.373)
    for u,v in ((-7.95,-3.85),(-1.15,7.2)):
        box(r,f,u,-1.658,2.919,v,-1.607,2.969,"wood",skip="t")
        if k==0:
            for x in np.linspace(u+.12,v-.12,round((v-u)/.59)):
                turned(r,f,[(0,-.037),(.042,0),(0,.08)],"glow",x,-1.645,2.86,5,CREAM)
                lamp(x,-1.62,2.797,1.3,.09)
    if k==0:
        # Projecting cup and double-sided A-board.
        bar(r,f,[(7.84,.0,3.82),(7.84,-.81,3.82),(7.84,-.81,3.38)],.038,"black",sides=6)
        turned(r,f,[(.151,0),(.264,.386),(.221,.406),(0,.398)],"paint",7.84,-.81,3.0,12,CLAY)
        bar(r,f,[(7.84,-1.054,3.321),(7.84,-1.22,3.295),(7.84,-1.19,3.121),(7.84,-1.008,3.092)],.027,"gold",sides=5)
        a=place(-4.675,-4.19,.051,8)
        for s in (-1,1):
            def board(u,d,z):
                return a(u*s,(d+.188*z-.195)*s,z)
            box(r,board,-.363,-.033,.014,.363,.033,.96,"wood",skip="b")
            print_face(r,board,"fresh",0,-.039,.584,.653,.564)
        block(a,-.365,-.215,0,.365,.215,.97)
        lamp(-1.134,-.255,1.91,6,.141)

def rear_yard(r):
    k=building.LOD
    f=back(11)
    box(r,f,4.94,-.041,4.56,5.85,.612,6.55,"stone",skip="b")
    box(r,f,4.84,-.11,6.55,5.96,.681,6.704,"paint",CLAY)
    if k==2:
        return
    bay(r,f,-1.15,"boat")
    bay(r,f,4.06)
    box(r,f,-6.74,-.153,.043,-4.64,0,2.85,"trim",skip="kb")
    box(r,f,-6.583,-.165,.04,-4.795,-.14,2.633,"paint",SEA,skip="kb")
    for i in range(2):
        x=-6.495+.852*i
        box(r,f,x,-.198,.22,x+.741,-.166,2.451,"wood",skip="k")
    lantern(r,f,-5.68,-.243,2.886)
    bar(r,f,[(1.75,0,2.164),(1.75,-.37,2.164),(1.75,-.37,4.855),(1.75,.22,4.855)],.166,"steel",sides=8)
    floor(r,-8.5,11,8.5,16,.052,"stone")
    if k:
        return
    for x in (-5.792,-5.602):
        bar(r,f,[(x,-.203,.936),(x,-.248,.966),(x,-.248,1.239),(x,-.203,1.239)],.018,"gold",sides=5)
    block(place(5.69,11.116),-1.05,-.13,0,1.05,.13,2.91)
    # Service enclosure. Upright tank collars, recessed bins, timber slats.
    for x in (-7.225,-6.431):
        turned(r,f,[(.277,.053),(.277,.97),(.321,.985),(.321,1.061),(0,1.061)],"paint",x,-.741,0,7,SEA)
    for i in range(11):
        x=-7.77+.193*i
        box(r,f,x,-1.369,.054,x+.16,-1.298,1.438,"wood",skip="b")
    for z in (.398,1.116):
        box(r,f,-7.78,-1.298,z,-5.678,-1.216,z+.122,"wood")
    block(place(-6.79,11.73),-1.05,-.68,0,1.05,.68,1.46)
    for x in (6.387,6.91):
        turned(r,f,[(.196,.052),(.196,.903),(.108,.98),(.061,1.074),(0,1.074)],"paint",x,-.557,0,7,CLAY)
    for j in range(8):
        x=6.022+.178*j
        bar(r,f,[(x,-.857,.054),(x,-.857,1.25)],.016,"black",sides=4)
    box(r,f,5.991,-.901,1.221,7.321,-.17,1.294,"black")
    block(place(6.64,11.46),-.686,-.45,0,.686,.45,1.31)
    for x,y,z in ((-3.62,-.61,.052),(-2.78,-.608,.052),(-3.375,-.616,.61)):
        box(r,f,x-.414,y-.325,z,x+.414,y+.325,z+.558,"wood",skip="b")
        for a in (-.32,.32):
            box(r,f,x+a-.028,y-.354,z,x+a+.028,y-.324,z+.558,"black",skip="kbt")
    block(place(3.2,11.598),-.856,-.35,0,.856,.35,1.18)
    for x in (-7.65,-2.963):
        bar(r,front(),[(x,14.61,.051),(x,14.61,2.205)],.046,"wood",sides=5)
        block(place(x,14.61),-.075,-.074,0,.075,.074,2.2)
    bar(r,front(),[(-7.65,14.61,2.15),(-2.963,14.61,2.15)],.009,"black",sides=3)
    for j in range(6):
        x=-7.44+.755*j
        box(r,front(),x,14.595,1.546-.09*sin(4*j),x+.503,14.626,2.171,"cloth",(SEA,IVORY,CLAY)[j%3],skip="b")
    for x in (3.,6.91):
        box(r,front(),x,12.67,.059,x+.081,15.94,.065,"paint",IVORY,skip="bfklr")
    patina(r,front(),"tyre",5,14.1,.058,2.816,3.72,True)
    patina(r,front(),"oil",4.48,13.64,.064,.917,.681,True)


def deck(r):
    k=building.LOD
    if k==2:
        return
    f=front()
    for i in range(26 if not k else 7):
        d=5.97/(26 if not k else 7)
        floor(r,-7.69,4.171+i*d,.247,4.171+(i+1)*d-.006,4.522,"wood")
    box(r,f,-7.18,1.45,4.524,-4.39,2.212,5.524,"paint",SEA,skip="b")
    box(r,f,-7.277,1.378,5.523,-4.31,2.334,5.612,"wood",skip="b")
    for x in (-7.055,-4.532):
        box(r,f,x-.066,1.42,5.616,x+.065,1.565,6.768,"wood",skip="tb")
    box(r,f,-7.367,1.117,6.749,-4.203,2.477,6.87,"paint",CLAY)
    for x in (-6.98,-2.45,1.925,5.846):
        bar(r,f,[(x,.177,5.72),(x,.643,4.526)],.043,"black",sides=4)
    box(r,f,-7.34,.028,5.793,6.09,.14,5.92,"wood",skip="kb")
    if k:
        return
    block(place(-5.805,1.832,4.5),-1.425,-.414,0,1.425,.414,1.14)
    for j in range(5):
        h=.17+.102*sin(3.44*j)**2
        turned(r,f,[(.07,0),(.078,h),(.056,h+.035),(0,h+.038)],"paint",-6.82+.392*j,1.819,5.612,6,(CLAY,IVORY,WICKER)[j%3])
    for x in (-6,-3.6,-1.1):
        lamp(x,6.772,6.51,39,.36)
    for x in (-6.82,-3.93,-.78,3.43,6.9):
        jar(r,f,x,10.217,4.514,.588,SEA,int(x*10))
        block(place(x,10.217,4.5),-.243,-.24,0,.243,.24,.91)
    for x in (-7.52,-4.21,2.245,6.264):
        lantern(r,f,x,.112,5.456,18)
    # Low table and two outdoor cushions.
    turned(r,f,[(.235,.016),(.15,.23),(.344,.25),(.344,.308),(0,.308)],"wood",.32,2.15,4.5,12)
    block(place(.32,2.15,4.5),-.319,-.321,0,.319,.321,.313)
    for s in (-1,1):
        at=place(.32+s*.879,2.15,4.516,-s*90)
        pillow(r,at,(-.308,-.307,0,.308,.307,.167),SEA if s==1 else CLAY)
        block(at,-.303,-.307,0,.308,.307,.17)
        spot("cafe_deck_mat_"+str(s),"sit",*at(0,0,.17),-s*90)
    at=place(2.151,1.184,4.518,34)
    for a in (0,2*pi/3,-2*pi/3):
        bar(r,at,[(.391*cos(a),.391*sin(a),0),(0,0,1.251)],.032,"wood",sides=4)
    rail(r,at,[(0,.32,1.132),(0,-.38,1.362)],[.045,.092],"gold",sides=9)
    block(at,-.336,-.333,0,.371,.349,1.374)

def green(r,x,y,z,h,num):
    at=front(x,y)
    k=building.LOD
    rail(r,at,[(0,0,z),(.247,.025,z+h*.56),(.498,.13,z+h)],[.174,.119,.117],"wood",sides=6 if not k else 4)
    # Arched palm fronds split down the centre to catch the sky.
    for j in range((14,9,6)[k]):
        a=2.4*j+num
        def tip(t,b,g):
            return (.49+h*(t*cos(a)-b*sin(a)),.13+h*(t*sin(a)+b*cos(a)),z+h*(1+g))
        rows=[(0,0,0),(.10,.039,.092),(.21,.055,.126),(.316,.046,.105),(.416,.023,.043),(.487,0,-.055)]
        if k:rows=[rows[j] for j in (0,2,4,5)]
        for (t,w,g),(u,v,q) in zip(rows,rows[1:]):
            rise=.33*sin(j)*t
            pts=[tip(t,-w,g+rise),tip(u,-v,q+.33*sin(j)*u),tip(u,v,q+.33*sin(j)*u),tip(t,w,g+rise)]
            flat(r,at,pts,"leaf")
            if not k:
                flat(r,at,pts[::-1],"leaf")
    if not k:
        block(place(x+.235,y),-.34,-.19,0,.34,.19,h)


def veranda_wall(r):
    k=building.LOD
    f=front()
    for a,b in ((-14.,-4.22),(-.78,9.25)):
        n=(18,10,5)[k]
        for i in range(n):
            x=a+(b-a)*i/n
            w=(b-a)/n
            h=lambda u:.607+.128*cos((u-a)*4*pi/(b-a))
            pts=[(x,-6.349,0),(x+w,-6.349,0),(x+w,-6.349,h(x+w)),(x,-6.349,h(x))]
            flat(r,f,pts,"plaster",CREAM)
            if k<2:
                flat(r,f,[(u,-6.149,z) for u,d,z in pts[::-1]],"plaster",CREAM)
                flat(r,f,[(x,-6.362,h(x)),(x+w,-6.362,h(x+w)),(x+w,-6.136,h(x+w)),(x,-6.136,h(x))],"trim")
        if not k:
            block(place(0,-6.25),a,-.107,0,b,.109,.731)
    for x in (-13.986,-4.226,-.774,9.254):
        box(r,f,x-.181,-6.439,.022,x+.181,-6.06,1.045,"trim",skip="b")
        if k<2:
            lantern(r,f,x,-6.253,1.045,29)
        if not k:
            block(place(x,-6.25),-.186,-.19,0,.186,.19,1.37)


def yard(r):
    k=building.LOD
    f=front()
    for x,y,h in ((-17.5,-3.5,6.22),(-15.82,11.,5.62),(17.634,10.,6.527),(17.394,-3.25,5.427)):
        green(r,x,y,0,h,1+x)
    for a,b,c,d in ((-14.37,-6.47,10.48,-3.29),(-15.18,-3.289,-8.53,9.92),(10.48,-5.12,17.06,8.924),(8.49,-3.31,10.48,1.2)):
        floor(r,a,b,c,d,.039,"stone")
        if not k:
            slabs(r,a,b,c,d,.052,1.325,(.801,.646,.465),.009,19,.099,"paint")
    veranda_wall(r)
    if k==2:
        return
    # Outdoor lounge, with a tensioned sail that falls gently toward its centre.
    for x,y,h in ((11.627,-2.426,3.54),(16.341,-2.253,3.217),(14.061,2.643,4.017)):
        bar(r,f,[(x,y,.051),(x,y,h)],.067,"wood",sides=6)
        if not k:
            block(place(x,y),-.076,-.072,0,.076,.071,h)
    corners=[(11.627,-2.426,3.48),(16.341,-2.253,3.157),(14.061,2.643,3.957)]
    for i,a in enumerate(corners):
        b=corners[(i+1)%3]
        mid=(.44*(a[0]+b[0])+.12*14,.44*(a[1]+b[1])-.098,.5*(a[2]+b[2])-.16)
        for u,v in ((a,mid),(mid,b)):
            pts=[u,v,(14,-.67,3.023)]
            flat(r,f,pts,"cloth",IVORY)
            flat(r,f,pts[::-1],"cloth",IVORY)
    for x,y,ang in ((13.89,1.13,0),(15.183,-.439,-90)):
        at=place(x,y,.053,ang)
        box(r,at,-1,-.354,.01,1,.36,.34,"wood",skip="b")
        if not k:
            pillow(r,at,(-1,-.36,.306,1,.32,.48),CLAY)
            pillow(r,at,(-1,.227,.45,1,.391,.93),SEA)
            for s in (-1,1):
                spot(f"cafe_sail_{int(x)}_{s}","sit",*at(s*.427,0,.48),ang)
            block(at,-1,-.36,0,1,.39,.935)
        else:
            box(r,at,-1,.22,.316,1,.37,.92,"cloth",SEA)
    turned(r,f,[(.23,0),(.18,.27),(.49,.31),(.49,.37),(0,.37)],"wood",13.73,-.36,.052,12)
    if not k:
        block(place(13.73,-.36),-.46,-.46,0,.46,.46,.428)
    for i,(x,y) in enumerate(((-11.864,-1.745),(-12.01,6.777))):
        at=place(x,y,.052)
        parasol(r,at,CLAY if i==0 else SEA)
        turned(r,at,[(.066,.721),(.442,.721),(.442,.759),(.033,.759)],"trim",sides=14)
        if not k:
            block(at,-.43,-.43,0,.43,.43,2.417)
            setting(r,place(x,y,.812),i)
            for j in (-1,1):
                at=place(x+j*.936,y,.053,-90*j)
                turned(r,at,[(.18,0),(.096,.333),(.216,.396),(.216,.456),(0,.456)],"paint",sides=10,tint=SEA if j>0 else CLAY)
                block(at,-.22,-.219,0,.22,.219,.459)
                spot(f"cafe_umbrella_{i}_{j}","sit",*at(0,0,.456),-90*j)
    at=place(-11.496,2.536,.051)
    turned(r,at,[(1.091,0),(1.158,.32),(1.104,.405),(.969,.405),(.91,.276),(0,.276)],"trim",sides=22)
    turned(r,at,[(.98,.359),(0,.359)],"paint",sides=22,tint=(.034,.465,.537))
    turned(r,at,[(.187,.36),(.089,.73),(.48,.858),(.464,.944),(0,.924)],"trim",sides=16)
    if not k:
        block(at,-1.094,-1.094,0,1.094,1.094,.965)
        for j in range(18):
            a=j*pi/9
            def tangent(u,d,h):
                return at((1.157-d)*cos(a)-u*sin(a),(1.157-d)*sin(a)+u*cos(a),h)
            print_face(r,tangent,"border",0,0,.225,.389,.129)
    swing=place(-14.363,3.232,.054,90)
    for s in (-1,1):
        bar(r,swing,[(s*1.4,-.62,.026),(s*1.4,0,2.502),(s*1.4,.62,.026)],.064,"wood",sides=5)
        bar(r,swing,[(s*.973,-.21,.46),(s*.973,0,2.477),(s*.973,.21,.46)],.019,"black",sides=4)
    bar(r,swing,[(-1.559,0,2.489),(1.559,0,2.489)],.087,"wood",sides=6)
    box(r,swing,-1,-.285,.362,1,.29,.47,"wood")
    box(r,swing,-1,.217,.47,1,.292,.96,"paint",SEA)
    if not k:
        block(swing,-1.431,-.623,0,1.434,.631,2.516)
        for s in (-1,1):
            spot("cafe_swing_"+str(s),"sit",*swing(s*.495,0,.47),90)
    for i,(x,y) in enumerate(((-14.926,-4.861),(-15.671,4.825),(14.23,9.79),(16.38,-5.52),(1.42,16.647),(-7.862,16.525),(-9.73,8.986))):
        box(r,f,x-1.38,y-.454,.028,x+1.38,y+.454,.361,"stone",skip="b")
        box(r,f,x-1.295,y-.393,.36,x+1.295,y+.393,.573,"hedge",skip="b")
        if not k:
            block(place(x,y),-1.38,-.46,0,1.382,.46,.831)
        for j in (-1,0,1):
            spray(r,f,x+j*.829,y,.548,.959,i*3+j,7)
    if not k:
        for x,y in ((-8.63,-4.821),(11.084,5.012),(8.916,12.231)):
            for j in range(3):
                jar(r,f,x+.455*j,y+.155*cos(j*pi),.05,(.589,.849,.425)[j],(SEA,CLAY,CREAM)[j],j)
            block(place(x+.452,y),-.738,-.431,0,.743,.431,1.229)
        for j in range(23):
            x=-14.041+j*1.228
            y=16.76+1.138*sin(j*.329)
            turned(r,f,[(.547,0),(.53,.067),(0,.067)],"stone",x,y,0,7)
        for j in range(37):
            x=(-15.18,17.065)[j%2]+.18*sin(j*4)
            y=-3.72+j*.368
            spray(r,f,x,y,.031,.33+.248*sin(j*2),j,4)
        for x,y in ((-5.4,-4.11),(7.715,-4.58),(-13.43,4.839),(14.43,4.826)):
            patina(r,f,"petal",x,y,.058,1.824,1.489,True)
        patina(r,f,"path",-2.486,-5.239,.058,2.72,2.533,True)

def seaside(r):
    k=building.LOD
    if k==2:
        return
    # Timber rack and paired longboards.
    f=place(16.174,3.459,.054,94)
    for x in (-.774,.774):
        box(r,f,x-.042,-.21,0,x+.042,.306,.099,"wood")
        box(r,f,x-.037,.206,0,x+.037,.298,1.473,"wood",skip="bt")
    for z in (.131,1.113):
        box(r,f,-.86,.161,z,.86,.226,z+.095,"wood",skip="bt")
    for j in range(3):
        x=(j-1)*.516
        n=8 if not k else 5
        def railpoint(a,b,d):
            return (x+a+.086*b,d+.12*b-.137,b*(1+.058*j))
        path=[railpoint(.24*cos(a),1.128+1.112*sin(a),0) for a in np.arange(n*2)*pi/n]
        for s in (1,-1):
            flat(r,f,[(u,d+.024*s,z) for u,d,z in path[::-s]],"paint",(CLAY,SEA,CREAM)[j])
        for a,b in zip(path,path[1:]+path[:1]):
            flat(r,f,[(u,d+q,z) for (u,d,z),q in ((a,-.024),(a,.024),(b,.024),(b,-.024))],"trim")
        flat(r,f,[railpoint(u,h,-.03) for u,h in ((-.029,.079),(.029,.079),(.029,2.164),(-.029,2.164))],"gold")
    if not k:
        block(f,-.846,-.223,0,.846,.321,2.462)
    # Handcart turned towards the court.
    at=place(12.113,-3.669,.054,21)
    box(r,at,-.842,-.369,.371,.842,.374,.899,"wood")
    box(r,at,-.924,-.421,.888,.924,.425,.953,"trim")
    print_face(r,at,"fresh",0,-.379,.645,.812,.441)
    for s in (-1,1):
        box(r,at,s*.751-.041,-.04,.951,s*.751+.041,.04,2.155,"wood",skip="tb")
        turned(r,at,[(.306,-.041),(.363,-.041),(.363,.041),(.306,.041),(.306,-.041)],"black",s*.889,0,.363,16,axis="u")
        for a in np.arange(5)*pi/5:
            bar(r,at,[(s*.889,.329*cos(a)*q,.363+.329*sin(a)*q) for q in (-1,1)],.012,"gold",sides=3)
    box(r,at,-.614,-.243,0,-.562,-.167,.423,"wood",skip="bt")
    for i in range(9):
        x=-1.008+i*.224
        for s in (-1,1):
            flat(r,at,[(x,0,2.185),(x+.224,0,2.185),(x+.224,s*.628,1.951),(x,s*.628,1.951)][::s],"cloth",CREAM if i%2 else CLAY)
    if k:
        return
    block(at,-.956,-.493,0,.955,.469,2.193)
    for i in range(5):
        turned(r,at,[(.077,0),(.084,.169),(.049,.198),(.031,.216),(0,.228)],"paint",i*.193-.62,-.125,.956,6,(CREAM,SEA,CLAY)[i%3])
    # City bicycle with swept handlebars, kickstand, pedals and a wicker basket.
    f=place(11.437,2.516,.054,116)
    for x in (-.583,.583):
        turned(r,f,[(.293,-.016),(.331,-.016),(.331,.016),(.293,.016),(.293,-.016)],"rubber",x,0,.331,18,(.03,.023,.017),"d")
        for a in np.arange(7)*pi/7:
            bar(r,f,[(x+.303*cos(a)*q,0,.331+.303*sin(a)*q) for q in (-1,1)],.005,"steel",sides=3)
    for a,b in (((-.583,.331),(-.236,.789)),((-.583,.331),(-.108,.295)),((-.246,.861),(-.108,.295)),
                ((-.108,.295),(.414,.727)),((-.218,.727),(.411,.732)),((.583,.331),(.346,.983))):
        bar(r,f,[(a[0],0,a[1]),(b[0],0,b[1])],.024,"paint",SEA,5)
    bar(r,f,[(.25,-.264,1.),(.363,-.153,.961),(.363,.153,.961),(.25,.264,1.)],.019,"steel",sides=5)
    bar(r,f,[(-.16,0,.35),(-.28,-.216,.01)],.014,"black",sides=4)
    turned(r,f,[(.044,0),(.114,.031),(.087,.074),(0,.085)],"wood",-.231,0,.836,7)
    turned(r,f,[(.101,0),(.173,.214),(.151,.214),(.085,.024)],"cloth",.556,0,.774,8,WICKER)
    for s in (-1,1):
        bar(r,f,[(-.099,0,.296),(-.09+.119*s,.049*s,.345),(-.09+.119*s,.131*s,.345)],.019,"black",sides=4)
    block(f,-.919,-.255,0,.922,.255,1.047)


def coast_trim(r):
    k=building.LOD
    if k==2:
        return
    # The stair apron is high enough to frame a boat picture between the pot and landing.
    at=right(10.044)
    box(r,at,4.474,-.075,.659,7.163,0,2.072,"trim",skip="k")
    print_face(r,at,"boat",5.818,-.081,1.357,2.546,1.238)
    for j in range(4):
        x=1.236+j*1.518
        flat(r,at,[(x,-.012,.75+.6*(x-1.2)),(x+1.516,-.012,.75+.6*(x+.316)),
                   (x+1.516,-.012,.947+.6*(x+.316)),(x,-.012,.947+.6*(x-1.2))],
             "town_pictures",uv=[art_uv("border",u,v) for u,v in ((0,0),(1,0),(1,1),(0,1))])
    for z in (.21,.42):
        box(r,at,1.211,-.083,z,7.436,0,z+.095,"trim",skip="k")
    # Fill the bed around the dining court, preserving a clear central path.
    for start,end,z in ((-14.,-4.415,.32),(-.547,9.28,.378)):
        for j in range(8):
            x=start+(end-start)*(j+.5)/8
            spray(r,front(),x,-6.51,.018,.754+.24*cos(j),j,6)
    for a,b,c,d in ((-14.37,-6.47,10.48,-3.29),(-15.18,-3.289,-8.53,9.92),(10.48,-5.12,17.06,8.924),(8.49,-3.31,10.48,1.2),(-8.5,11,8.5,16)):
        box(r,front(),a,b,-.089,c,d,.036,"stone",skip="tb")
    for i in range(13):
        x=-7.793+i*.577
        h=7.159+.08*sin(4*i)
        for u in (x,):
            flat(r,front(),[(u,3.827,h-.169),(u+.615,3.827,h-.179),(u+.61,3.826,h+.141),(u,3.826,h+.105)],"hedge")
            spray(r,front(),u+.265,3.805,h-.155,.868,i,9)
    if k:
        return
    for x,y in ((-10.092,.213),(-11.614,9.495),(10.92,7.642),(15.841,-3.809)):
        turned(r,front(),[(.086,0),(.051,.64),(.127,.719)],"black",x,y,.016,6)
        lantern(r,front(),x,y,.726,25)
        block(place(x,y),-.124,-.124,0,.124,.124,1.079)

    # White-capped frame of the rear sign and the deck's rolled shade.
    box(r,front(),-7.29,.003,5.015,6.08,.158,5.139,"wood",skip="fb")
    for x in (-6.843,-2.318,1.679,5.916):
        box(r,front(),x,.019,5.075,x+.099,.157,5.858,"wood",skip="tb")
    for i in range(8):
        x=-7.324+.381*i
        flat(r,front(),[(x,1.102,6.861),(x+.374,1.102,6.861),(x+.374,2.473,7.058),(x,2.473,7.058)],
             "paint",CLAY if i%2 else (.667,.127,.049))
    rail(r,front(),[(-7.38,2.468,7.054),(-4.242,2.468,7.054)],.047,"paint",CLAY,5)
    for j in range(8):
        a=.284+.84*j
        bar(r,front(),[(a-7.57,3.76,7.238),(a-7.26,3.73,6.989),(a-7.183,3.71,6.586+.325*sin(2*j))],.029,"leaf",sides=3)
        for s in range(3):
            x=a-7.388+s*.105
            z=6.975+.086*cos(j*9)-s*.157
            flat(r,front(),[(x-.114,3.691,z-.086),(x+.157,3.699,z-.124),(x+.159,3.68,z+.105),(x-.108,3.724,z+.069)],
                 "cloth",(.8,.032,.13) if (j+s)%3 else (.082,.231,.021))
    for x,y,h in ((-17.45,-3.425,0),(-15.765,11.,0),(17.79,10.,0),(17.42,-3.43,0)):
        for j in range(7):
            a=j*2.394
            spray(r,front(),x+.896*cos(a),y+.938*sin(a),h,.96+.55*cos(j*5.72),a,5)
    for i in range(6):
        x=-7.425+.078*i
        y=6.44+sin(3*i)
        spray(r,front(),x,y,4.518,.723,i,6)


def canvas(r,at,lo,hi,z,reach,drop,one,two,step):
    n=round((hi-lo)/step)
    for j in range(n):
        x=lo+(hi-lo)*j/n
        w=(hi-lo)/n
        col=one if j%2 else two
        def pt(u,v):
            return (x+w*u,-reach*v,z-drop*v-.092*sin(pi*v))
        for a,b in ((0,.5),(.5,1)):
            face=[pt(0,b),pt(1,b),pt(1,a),pt(0,a)]
            flat(r,at,face,"cloth",col)
            if not building.LOD:
                flat(r,at,face[::-1],"cloth",col)
        flat(r,at,[pt(0,1),(x,-reach,z-drop-.107),(x+w*.256,-reach,z-drop-.167),
                   (x+w*.744,-reach,z-drop-.167),(x+w,-reach,z-drop-.107),pt(1,1)],"cloth",col)
    for x in (lo,hi):
        bar(r,at,[(x,0,z-.632),(x,-reach,z-drop-.042),(x,-reach*.47,z-drop*.5-.115),(x,0,z)],.022,"gold",sides=5)


def feather(r):
    if building.LOD==2:
        return
    rng=np.random.default_rng(451)
    for centre,edge,last,axis in ((17.05,-5.11,8.917,1),(-15.18,-3.26,9.84,-1),(-16,-10,8,2)):
        for i in range(19):
            def point(s,d,h):
                u=edge+(last-edge)*(i+s)/19
                return (centre+axis*d,u,h) if axis!=2 else (u,-centre+d,h)
            d=rng.uniform(.191,.587)
            flat(r,front(),[point(0,0,.031),point(0,d,-.055),point(1,d*.87,-.055),point(1,0,.031)][::1 if axis==1 else -1],"stone")
            x,y,_=point(.5,d*.548,0)
            if i%2==0:
                spray(r,front(),x,y,0,rng.uniform(.246,.829),i,4)
            elif not building.LOD:
                turned(r,front(),[(.113,-.074),(.122,.021),(0,.089)],"stone",x,y,0,5)


def rug(r,x,y,w,h,z,base=SEA):
    for i,(edge,col) in enumerate(((0,(.012,.038,.04)),(.028,CREAM),(.04,CLAY),(.072,WICKER),(.09,base),(.15,CREAM),(.164,base))):
        a,b=x-w/2+edge,y-h/2+edge
        c,d=2*x-a,2*y-b
        if i==6:
            floor(r,a,b,c,d,z,"cloth",col)
            break
        t=(.028,.012,.032,.018,.06,.014)[i]
        for rect in ((a,b,c,b+t),(a,d-t,c,d),(a,b+t,a+t,d-t),(c-t,b+t,c,d-t)):
            floor(r,*rect,z,"cloth",col)


def shade(r,at,u,z):
    rail(r,at,[(u,-.014,z+.035),(u,-.203,z+.035),(u,-.203,z-.069)],.023,"gold",WHITE,5)
    turned(r,at,[(.138,0),(.161,.02),(.064,.14),(.033,.15)],"gold",u,-.203,z-.21,10)
    turned(r,at,[(0,-.04),(.075,-.015),(.098,0)],"glow",u,-.203,z-.21,8,CREAM)
    lamp(*at(u,-.255,z-.31),11,.24)


def hall(r,west,north,east,south,wins):
    from town_kit import star_tiles
    rug(r,-3.4,5.995,4.12,4.6,.306)
    star_tiles(r,-4.21,5.39,-2.59,7.01,.31,.4,SEA,WICKER,CLAY,CREAM)
    # Woven diamonds along the inner border.
    for s in (-1,1):
        for j in range(15):
            for x,y in ((-3.4+1.835*s,5.995+j*.259-1.813),(-3.4+j*.243-1.701,5.995+2.074*s)):
                flat(r,front(),[(x-.077,y,.31),(x,y-.043,.31),(x+.077,y,.31),(x,y+.043,.31)],"cloth",WICKER if j%2 else CREAM)
    for at,length in ((north,11.35),(south,11.35),(west,10.3),(east,10.3)):
        for i in range(4):
            # Above the menu the clearance is smaller.
            print_face(r,at,"waves",(i+.5)*length/4,-.009,3.839 if at==east else 3.63,length/4,.16 if at==east else .277)
    for k in range(38):
        y=.35+10.3*k/38
        # Ceiling boards face down into the room.
        flat(r,front(),[(-8.15,y,4.089),(-8.15,y+.267,4.089),(3.2,y+.267,4.089),(3.2,y,4.089)],
             "wood",(.96,.88+.05*sin(k*33),.79))
    for i in range(3):
        rail(r,east,[(3.85+1.62*i,0,3.735),(3.85+1.62*i,-.179,3.781),(3.85+1.62*i,-.258,3.71)],.012,"gold",WHITE,5)
        rail(r,east,[(3.58+1.62*i,-.258,3.71),(4.12+1.62*i,-.258,3.71)],.032,"gold",WHITE,7)
    print_face(r,north,"boat",8.97,-.019,2.52,3.56,1.77)
    for j,name in enumerate(("chai","fish","sweets")):
        print_face(r,west,name,2.13+1.303*j,-.018,2.48,1.208,1.264)
    for u in (.472,2.6,4.8,6.91,11.004):
        shade(r,north,u,2.86)
    for u in (1.07,5.73,7.61):
        shade(r,west,u,2.85)
    for x,q,lo,sp in wins:
        u=3.2-x
        rail(r,south,[(u-.78,-.067,1.924),(u+.78,-.067,1.924)],.015,"gold",WHITE,5)
        for s in (-1,1):
            for i in range(9):
                def p(n,v):
                    return (u+s*(.723-n*(.041 if v else .049)), -.093+.032*cos(n*2.4), 1.917 if v else 1.127+.012*cos(n*2.4))
                pts=[p(i,0),p(i+1,0),p(i+1,1),p(i,1)][::-s]
                flat(r,south,pts,"cloth",CREAM if i!=7 else CLAY)
                flat(r,south,pts[::-1],"cloth",CREAM if i!=7 else CLAY)
    # Vintage receiver and mother-of-pearl shells on the book ledges.
    for c in (1.5,5.9):
        box(r,north,c-.235,-.22,1.95,c+.235,-.018,2.207,"wood",WHITE,.019,"kb")
        print_face(r,north,"radio",c,-.223,2.08,.446,.229)
        for i in range(5):
            u=c-.46+i*.046
            turned(r,north,[(.034,0),(.04,.036),(.018,.066),(.008,.083)],"marble",u,-.119,1.95,5,CREAM,"u")
        for k in range(8):
            u=c+.433+.05*sin(3*k)
            jar_y=3.067-k*.103
            flat(r,north,[(u-.068,-.214,jar_y),(u-.05,-.252,jar_y-.07),(u+.04,-.261,jar_y-.103),(u+.073,-.212,jar_y+.004)],"leaf")
    for i in range(3):
        jar(r,front(),-6.4+1.04*i,.506,1.37,.126,CLAY,i)
    stage(r)
    # Standing bentwood rack just inside the entrance.
    at=place(-3.923,.716,.3)
    turned(r,at,[(.23,0),(.228,.036),(.05,.106),(.032,1.58),(.061,1.68),(0,1.76)],"wood",sides=9)
    for k in range(5):
        a=k*2*pi/5
        rail(r,at,[(cos(a)*d,sin(a)*d,z) for d,z in ((0,1.42),(.19,1.61),(.19,1.71),(.14,1.738))],.018,"gold",WHITE,4)
    block(at,-.204,-.204,0,.204,.204,1.76)


def stage(r):
    at=place(.743,10.086,.3)
    box(r,at,-.908,-.506,0,.908,.51,.152,"wood",WHITE,.016,"b")
    box(r,at,-.9,-.51,.101,.9,-.506,.125,"gold",WHITE,0,"kb")
    block(at,-.91,-.51,0,.91,.51,.16)
    g=place(.606,10.074,.452,-19)
    rail(r,g,[(0,.11,0),(0,.11,.82),(0,0,.82)],.015,"black",WHITE,5)
    for s in (-1,1):
        rail(r,g,[(s*.198,-.11,0),(0,.11,.07),(s*.165,.272,0)],.015,"black",WHITE,5)
        rail(r,g,[(0,.11,.065),(s*.073,.087,.081),(s*.074,-.097,.081),(s*.074,-.097,.117)],.012,"black",WHITE,5)
    # Guitar outline pinches at the waist. The soundboard is built up in strips.
    profile=((.012,.06),(.092,.084),(.189,.14),(.201,.237),(.17,.305),(.111,.37),(.146,.445),(.127,.516),(.066,.55))
    for (a,z),(b,h) in zip(profile,profile[1:]):
        for d in (-.07,.066):
            flat(r,g,[(-a,d,z),(a,d,z),(b,d,h),(-b,d,h)][::1 if d<0 else -1],"paint",(.81,.384,.084))
        for s in (-1,1):
            flat(r,g,[(s*a,-.07,z),(s*a,.066,z),(s*b,.066,h),(s*b,-.07,h)][::s],"wood")
    turned(r,g,[(0,-.003),(.051,-.003)],"black",0,-.071,.385,14,WHITE,"d")
    for a,b,z,h in ((.028,.025,.47,1.017),(.048,.032,1.01,1.139),(.078,.015,.207,.234)):
        box(r,g,-a,-.07-b,z,a,-.03,h,"wood",WHITE,0,"b")
    for i in range(3):
        x=(i-1)*.017
        flat(r,g,[(x-.002,-.098,.22),(x+.002,-.098,.22),(x+.002,-.098,1.04),(x-.002,-.098,1.04)],"steel")
    for i in range(8):
        z=.55+.05*i
        box(r,g,-.028,-.097,z,.028,-.095,z+.005,"gold",WHITE,0,"kb")
    jar(r,at,.54,.112,.152,.476,SEA)
    block(at,-.42,-.16,.15,.76,.31,1.28)

def display_case(r,at,n,east):
    # Curved tambour on both ends, capped with the same stone and inlay as the case.
    for end,s in ((0,-1),(n,1)):
        for z,h,radius,mat,col in ((0,.1,.239,"black",WHITE),(.1,.49,.277,"paint",SEA),
                                   (.49,.53,.29,"gold",WHITE),(1.264,1.28,.299,"gold",WHITE),
                                   (1.28,1.32,.295,"marble",WHITE)):
            def v(i,k):
                return end+s*radius*sin(i*pi/10),.32-radius*cos(i*pi/10),k
            for i in range(10):
                flat(r,at,[v(i,z),v(i+1,z),v(i+1,h),v(i,h)][::s],mat,col)
                if h in (.53,1.32):
                    flat(r,at,[(end,.32,h),v(i,h),v(i+1,h)][::s],mat,col)
        for i in range(1,10):
            u=end+.277*s*sin(i*pi/10)
            d=.32-.277*cos(i*pi/10)
            rail(r,at,[(u,d,.1),(u,d,.49)],.007,"gold",WHITE,4,False)
        block(at,end-.28 if s<0 else end,.04,0,end if s<0 else end+.28,.61,1.32)
    # Cake on a glass-footed brass pedestal, piped cream and cherries.
    turned(r,at,[(.103,0),(.106,.017),(.026,.06),(.029,.155),(.239,.188),(.251,.21),(0,.21)],"gold",3.61,.344,1.32,16)
    turned(r,at,[(.175,0),(.181,.105),(.169,.131),(0,.131)],"paint",3.61,.344,1.53,16,(.46,.154,.058))
    turned(r,at,[(.181,.034),(.18,.058)],"paint",3.61,.344,1.53,16,CREAM)
    for j in range(10):
        a=2*pi*j/10
        turned(r,at,[(.019,0),(.021,.023),(0,.042)],"paint",3.61+.135*sin(a),.344+.135*cos(a),1.66,5,CLAY if j%2 else CREAM)
    turned(r,at,[(.076,0),(.101,.025),(.101,.19),(.082,.224)],"clear",.943,.296,1.32,10)
    turned(r,at,[(.082,0),(.09,.082),(0,.085)],"gold",.943,.296,1.32,8)
    turned(r,at,[(.09,0),(.09,.029),(0,.029)],"gold",.943,.296,1.544,10)
    print_face(r,at,"tin_5",.943,.191,1.46,.142,.073)
    # Twin tap chai machine beside the hatch.
    u=3.446
    box(r,east,u-.34,-.598,1.26,u+.34,-.038,1.337,"steel",WHITE,.017,"bk")
    box(r,east,u-.32,-.303,1.33,u+.32,-.041,1.97,"paint",SEA,.036,"bk")
    box(r,east,u-.337,-.54,1.73,u+.337,-.058,1.938,"gold",WHITE,.026,"bk")
    for s in (-1,1):
        x=u+.158*s
        turned(r,east,[(.037,0),(.071,.055),(.081,.083)],"steel",x,-.444,1.652,8)
        turned(r,east,[(0,-.01),(.061,-.01),(.067,0)],"paint",x,-.54,1.835,10,CREAM,"d")
        rail(r,east,[(x,-.44,1.684),(x+.023*s,-.645,1.664)],.02,"black",WHITE,6)
        rail(r,east,[(u+s*.31,-.45,1.76),(u+s*.374,-.449,1.674),(u+s*.34,-.552,1.456)],.014,"steel",WHITE,6)
        turned(r,east,[(.039,0),(.073,.109),(.059,.11),(0,.091)],"paint",x,-.441,1.34,9,CREAM)

def cooks(r,west,north,south):
    # A bent wire for service slips and wooden pegs in front of the hatch lintel.
    rail(r,west,[(3.85,-.07,2.54),(6.25,-.07,2.54)],.017,"steel",WHITE,6)
    for x in (3.89,6.21):
        rail(r,west,[(x,-.071,2.54),(x,0,2.54)],.02,"steel",WHITE,5)
    for i in range(7):
        u=4.016+i*.221+.023*cos(i*3)
        print_face(r,west,"ticket",u,-.092,2.43-.021*sin(i*4),.166,.279)
        box(r,west,u-.013,-.112,2.48,u+.013,-.062,2.568,"wood",WHITE,0,"k")
    # Copper utensils and deep stock pots by the oven.
    rail(r,north,[(.43,-.12,3.19),(2.28,-.12,3.19)],.021,"steel",WHITE,7)
    for x in (.45,2.26):
        rail(r,north,[(x,-.123,3.19),(x,0,3.19)],.024,"steel",WHITE,6)
    for i in range(4):
        x=.69+.434*i
        q=.136+.015*(i%3)
        rail(r,north,[(x,-.09,3.19),(x,-.21,3.18),(x,-.21,2.77-.092*sin(i))],.017,"black",WHITE,5)
        turned(r,north,[(0,-.128),(q,-.117),(q+.01,.022),(q-.015,.023),(0,.003)],"gold" if i%2 else "steel",x,-.126,2.69-.092*sin(i),12,WHITE,"d")
    box(r,north,3.042,-.074,2.955,3.792,0,3.705,"wood",WHITE,.038,"k")
    print_face(r,north,"clock",3.417,-.078,3.33,.714,.714)
    # Wall fan with a pressed cage, three pitched blades and a switch cord.
    x=6.913
    rail(r,west,[(x,0,2.81),(x,-.212,3.069)],.055,"steel",WHITE,7)
    for d,q in ((-.212,.383),(-.34,.315),(-.383,.147)):
        rail(r,west,[(x+q*sin(j*pi/10),d,3.12+q*cos(j*pi/10)) for j in range(21)],.01,"black",WHITE,4,False)
    for i in range(10):
        a=i*pi/5
        rail(r,west,[(x+q*cos(a),d,3.12+q*sin(a)) for q,d in ((.015,-.399),(.294,-.349),(.383,-.21))],.009,"steel",WHITE,4)
    for i in range(3):
        a=i*2*pi/3
        pts=[(x+q*cos(a+b),-.23+.14*b,3.12+q*sin(a+b)) for q,b in ((.03,-.25),(.282,-.25),(.335,.124),(.304,.361),(.086,.6))]
        flat(r,west,pts,"paint",SEA)
    turned(r,west,[(0,-.05),(.089,-.019),(.086,.163),(0,.183)],"steel",x,-.378,3.12,9,WHITE,"d")
    rail(r,west,[(x,-.048,2.821),(x+.025,-.04,2.114)],.007,"black",WHITE,4)
    # An apron folded along the neck strap.
    x=7.748
    turned(r,west,[(0,-.119),(.036,-.102),(.019,0)],"gold",x,0,2.472,6,WHITE,"d")
    rail(r,west,[(x-.126,-.094,2.22),(x,-.082,2.486),(x+.126,-.094,2.22)],.013,"cloth",CLAY,4)
    def apron(i,j):
        return (x+(i-4)*(.034,.056,.065)[j],-.093-.03*cos(2.46*i), (2.235,1.92,1.188+.022*sin(4*i))[j])
    for i in range(8):
        for j in range(2):
            flat(r,west,[apron(i,j+1),apron(i+1,j+1),apron(i+1,j),apron(i,j)],"cloth",SEA if i%3 else CREAM)
    for s in (-1,1):
        rail(r,west,[(x+.21*s,-.104,1.926),(x+.323*s,-.062,1.876),(x+.281*s,-.074,1.583)],.017,"cloth",CLAY,4)
    rug(r,6.673,5.52,.944,2.935,.307,(.068,.104,.093))
    # Slatted market crates beneath the prep bench.
    for k in range(2):
        at=place(5.6,5.19+.763*k,.575,90)
        box(r,at,-.319,-.241,0,.319,.241,.02,"wood",WHITE,0,"b")
        for s in (-1,1):
            for t in (-1,1):
                box(r,at,.278*s-.024,.213*t-.019,.02,.278*s+.024,.213*t+.019,.29,"wood",WHITE,0,"b")
            for j in range(3):
                z=.018+j*.094
                box(r,at,-.323,s*.245-.012,z,.323,s*.245+.012,z+.072,"wood",WHITE)
                box(r,at,s*.318-.011,-.233,z,s*.318+.011,.233,z+.072,"wood",WHITE)
        for i in range(12):
            u,d=(i%4-1.5)*.14,(i//4-1)*.143
            turned(r,at,[(.052,0),(.074,.091),(.061,.16),(0,.19)],"paint",u,d,.149+.025*sin(i*2),6,
                   (.122,.394+.074*sin(i),.034) if k else (.82,.071+.06*sin(i),.016))
            spray(r,at,u,d,.329,.11,i,3)

    # Herb pots along the kitchen sill with a hanging rail for towels.
    box(r,south,1.53,-.274,1.187,3.17,-.006,1.25,"wood",WHITE,.007,"kb")
    for j in range(3):
        jar(r,south,1.882+.487*j,-.141,1.25,.18,(CLAY,SEA,CREAM)[j],j+2)
    rail(r,south,[(.32,0,2.121),(.32,-.091,2.121),(1.232,-.091,2.121),(1.232,0,2.121)],.017,"steel",WHITE,5)
    for j in range(2):
        for i in range(6):
            def hem(k,h):
                return (.422+.37*j+.05*k,-.125+.027*sin(2*k),2.144 if h else 1.574-.083*j+.017*sin(k))
            flat(r,south,[hem(i,0),hem(i+1,0),hem(i+1,1),hem(i,1)],"cloth",CREAM if i!=1 else (SEA if j else CLAY))
