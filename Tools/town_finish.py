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
    angles = np.linspace(-1.98, 1.98, 15)
    for sign in (-1,1):
        for i,(a,b) in enumerate(zip(angles, angles[1:])):
            pts=[edge(a,False,sign*.008),edge(a,True,sign*.008),edge(b,True,sign*.008),edge(b,False,sign*.008)]
            u=(i%7)/7
            uv=[art_uv("cane",u,0),art_uv("cane",u,1),art_uv("cane",u+1/7,1),art_uv("cane",u+1/7,0)]
            flat(r, at, pts[::sign], "town_pictures", uv=uv[::sign])
    rail(r, at, [edge(a, True) for a in angles], .019, "paint", WICKER, 7)
    for a in (-1.98,-1.,0,1.,1.98):
        rail(r, at, [edge(a,False,.008),edge(a,True,.008)], .017, "paint", WICKER, 6)
    turned(r, at, [(0,.317),(.245,.317),(.266,.338),(.266,.374),(.246,.39)], "paint", sides=16,tint=WICKER)
    for sx in (-1,1):
        for sy in (-1,1):
            p=(.182*sx,.182*sy,0)
            q=(.171*sx,.171*sy,.072)
            rail(r, at, [p,q], [.016,.019], "gold", sides=6)
            rail(r, at, [q,(.134*sx,.134*sy,.335)], [.02,.029], sides=6)
    turned(r, at, [(0,.362),(.235,.362),(.251,.395),(.251,.442),(.237,.464),
                   (.182,.478),(0,.464)], "cloth", sides=18, tint=tint)
    ring(r, at, .447, .249, .0045, "cloth", CREAM, 18, 4)
    def lean(x,y,z):
        return at(x+.17*(z-.596), y+.19*(z-.596), z-.087*x)
    pillow(r, lean, (-.151,.085,.452,.151,.219,.751), CLAY if tint==SEA else SEA, .064, .024)
    for a in (-1.8,-1.49,-.62,.62,1.49,1.8):
        rail(r, at, [edge(a,False,.008),edge(a,True,.008)],.007,"paint",(.36,.15,.039),5,False)


def bistro(r, at, radius=.385):
    # Turned cast pedestal and three flared feet, with a radiused lip around the stone.
    if building.LOD:
        turned(r, at, [(.242,0),(.042,.064),(.038,.695),(radius,.708),(radius,.75),(0,.75)], "black", sides=16)
        return
    turned(r, at, [(.055,.061),(.092,.099),(.083,.139),(.045,.18),(.052,.211),(.031,.252),
                   (.035,.602),(.067,.644),(.075,.68),(.161,.71)], "black", sides=10)
    for a in (0, 2*pi/3, -2*pi/3):
        leg=[(d*sin(a),-d*cos(a),z) for d,z in ((.053,.116),(.146,.142),(.197,.108),(.239,.044),(.286,.026))]
        rail(r, at, leg, [.038,.031,.026,.022,.02], "black", sides=6)
        turned(r, at, [(.024,0),(.03,.019),(.018,.043),(0,.052)], "gold", *leg[-1][:2], sides=6)
    turned(r, at, [(0,.703),(radius-.012,.703),(radius,.718),(radius,.737),(radius-.012,.75)], "gold", sides=24)
    turned(r, at, [(radius-.011,.749),(0,.749)], "trim", sides=24)
    turned(r, at, [(.041,.215),(.053,.218),(.041,.228)], "gold", sides=10)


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
            rail(r, at, [a,b], .025, "wood", sides=5)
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
        box(r, tilt,-.219,-.019,0,.219,.015,.081,"paint",tint,.006,"")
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
                   (x,.21,.235),(x,.421,.568),(x,.599,.845)],.032,sides=6)
        for d in (-.608,.144):
            rail(r,at,[(x,d,.206),(x,d-.025,.047),(x,d+.044,.018),(x,d+.248,.018),
                       (x,d+.28,.075),(x,d+.107,.218)],.021,sides=5)
    for d,z in ((-.705,.21),(.081,.21),(.364,.477),(.54,.753)):
        rail(r,at,[(-.312,d,z),(.312,d,z)],.017)
    pillow(r,at,(-.322,-.835,.219,.322,.201,.335),tint,.048,.013)
    def top(u,d,z):
        return at(u,.194+d*.529-z*.849,.225+d*.849+z*.529)
    pillow(r,top,(-.322,0,0,.322,.769,.122),tint,.054,.012)
    turned(r,top,[(0,-.265),(.079,-.258),(.079,.258),(0,.265)],"cloth",0,.623,.193,14,CREAM,"u")
    for side in (-1,1):
        rail(r,at,[(side*.32,-.801,.269),(side*.32,.149,.269),(side*.32,.542,.899)],.006,"cloth",CREAM,4)
    turned(r,at,[(.136,0),(.102,.051),(.065,.315),(.151,.35),(.151,.38),(0,.38)],"wood",.521,-.128,0,10)


def parasol(r, at, tint=SEA):
    turned(r,at,[(.226,0),(.226,.051),(.168,.114),(.034,.133),(.029,2.38),(0,2.39)],"wood",sides=10)
    for i in range(8):
        a=i*pi/4
        def p(q,h,b=0):
            return (q*cos(a+b),q*sin(a+b),h)
        if not building.LOD:
            rail(r,at,[p(.018,2.315),p(.763,2.214),p(1.485,1.971)],.013,sides=4)
            rail(r,at,[p(.019,1.837),p(.763,2.214)],.012,"gold",sides=4)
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
