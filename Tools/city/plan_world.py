"""Run from anywhere with the plan_city dependencies plus Pillow. All dimensions in metres."""
import json
import math
from pathlib import Path
from itertools import combinations
import networkx as nx
from shapely import set_precision
from shapely.geometry import LineString, Point, box
from shapely.ops import substring
from plan_city import OUT, ROOT, KINDS, rounded

CITY = json.loads(Path(OUT).read_text())
AREAS = {
    'Sheru City': (-960,-1210,960,450), 'Crown City': (-1300,-3700,1300,-1700),
    'Palm Suburbs': (-3400,-3300,-1400,-900), 'Fishing Coast': (-4300,-700,-1300,300),
    'Sheru Airport': (1700,-1530,4300,-500), 'Port and factories': (1500,-2570,3300,-1700),
    'Rice Country': (-4300,-5200,-1500,-3400), 'Lion Lake': (-1200,-5400,1100,-4000),
    'Red Canyon': (1300,-5800,4300,-3000), 'Army base': (2600,-7400,4100,-6000),
    'Eastern Hills': (-4500,-8000,2400,-5800)}
GATES = (7,6,5,25)
RUNWAYS = {'Sheru International': (2970,-830,1800,70), 'Base strip': (3370,-6570,930,42)}
PLOTS = {
    'mark_crown_tower': (230,-2560,120,115), 'mark_airport_tower': (1900,-1080,50,50),
    'mark_lighthouse': (-3790,40,60,60), 'mark_radar': (2850,-6830,70,70),
    'mark_rock_arch': (3140,-4500,120,72), 'mark_gopuram': (-1610,-7510,90,90),
    'Capital stadium': (-870,-2630,240,180), 'Palm gym': (-2350,-1900,70,65),
    'School': (-1860,-2430,110,100), 'Container yard': (2250,-1850,210,160),
    'Airport terminal': (2910,-1090,450,130), 'Campsite': (600,-5180,120,86),
    'Power plant': (2960,-2500,180,180), 'Waterfall': (-3180,-6240,110,95),
    'Island lodge': (-240,-4630,80,70)}
POLICE = {'Crown City': (819,-2360), 'Palm Suburbs': (-2818,-2130),
          'Port and factories': (2618,-2320), 'Red Canyon': (3518,-3990),
          'Rice Country': (-2588,-4420)}
# Stations are projected onto the actual track. A single closed alignment with tangent circular arcs.
TRACK = [(0,-1200),(3280,-1200),(3280,-2160),(1050,-2160),(1050,-5770),
         (-3650,-5770),(-3650,-1200),(0,-1200)]
STOPS = {'Sheru City': (315,-1200), 'Airport': (2480,-1200), 'Port': (2020,-2160),
         'Crown City': (1050,-2590), 'Lion Lake': (1050,-4800), 'Rice Country': (-3650,-4270)}
TYPES = dict(KINDS, country=(8,1,65,1), dirt=(6,1,35,0))
ROUTES = []


def road(name, kind, *points, r=90):
    ROUTES.append((name,kind,set_precision(rounded(points,r,17).simplify(.08) if r else LineString(points),.001)))


def routes():
    road('Seaboard Ring','highway',(0,-1520),(4100,-1520),(4100,-7200),
         (-4100,-7200),(-4100,-1520),(0,-1520),r=410)
    road('Crown Express','highway',(0,-1150),(0,-3470),(-1340,-3890),(-1340,-7200),r=220)
    road('Granary Express','highway',(-4100,-3060),(4100,-3060))
    road('Airport Parkway','avenue',(900,-520),(1600,-520),(1600,-3060),r=255)
    road('Palm Causeway','avenue',(-900,-520),(-1600,-520),(-1600,-3060),r=0)
    road('Harbour Gate','avenue',(640,-1150),(640,-1520))
    road('Fisheries Road','coast',(-1600,-520),(-2800,-520),(-3910,-220),
         (-4220,-480),(-3870,-980),(-3450,-1520),r=0)
    road('Coconut Lane','dirt',(-2800,-520),(-2790,-170),(-2050,-30),(-1600,-520))
    road('Taxiway Drive','street',(1600,-1330),(3630,-1330),(3630,-1520))
    for z,name in [(-2380,'Regent'),(-2810,'Mint')]:
        road(name+' Avenue','avenue',(-1600,z),(1600,z))
    for x,name in [(-560,'Diamond'),(800,'Civic')]:
        road(name+' Street','street',(x,-1520),(x,-3060))
    road('Central Park Road','street',(-1600,-3060),(-1600,-3530),(-530,-3530),
         (0,-3470),(1020,-3530),(1250,-3060),r=0)
    for x,name in [(-2800,'Palm'),(-2110,'Mango')]:
        road(name+' Street','street',(x,-1520),(x,-3060))
    for z,name in [(-2190,'School'),]:
        road(name+' Walk','street',(-2800,z),(-1600,z))
    road('Canal Lane','lane',(-2800,-520),(-2800,-1520))
    road('Shipbreakers Way','avenue',(1600,-2010),(3500,-2010),(3500,-3060),r=0)
    road('Foundry Street','street',(1600,-2660),(3500,-2660))
    road('Crane Road','street',(2600,-1520),(2600,-3060))
    road('Dry Dock','country',(3500,-2010),(4100,-2010))
    road('Marsh Road','country',(-4100,-3770),(-3370,-3610),(-2570,-3850),(-2030,-3670),(-1600,-3530),r=0)
    road('Irrigation Road','country',(-4100,-5000),(-3520,-4760),(-2570,-4980),
         (-2040,-4700),(-1340,-4700),r=0)
    road('Rice Road','country',(-2570,-3060),(-2570,-5430),(-1340,-5430),r=0)
    road('Windmill Trail','dirt',(-3370,-3610),(-3460,-4100),(-3190,-4420),(-3520,-4760),r=0)
    road('Lion Dam','country',(-1340,-4150),(1270,-4070),(1700,-3900),(1700,-3060),r=0)
    road('South Shore','country',(-1340,-5220),(-480,-5570),(1320,-5410),(1700,-5000),(1700,-3900),r=0)
    road('Arch Road','country',(1700,-3900),(2510,-3700),(3500,-3840),(4100,-3720),r=0)
    road('Canyon Drive','country',(1700,-5000),(2380,-5340),(3500,-5000),(4100,-5150),r=0)
    road('Town Road','street',(3500,-3060),(3500,-5000))
    road('Red Trail','dirt',(2510,-3700),(2280,-4350),(2720,-4680),(2380,-5340))
    road('Garrison Road','country',(2380,-5340),(2430,-5880),(3050,-6040),
         (3930,-6040),(4100,-5790),r=0)
    road('Parade Road','country',(2430,-5880),(2460,-7200),r=0)
    road('Temple Ascent','hill',(-3500,-7200),(-3470,-6600),(-2440,-6590),(-2320,-6440),
         (-2460,-6290),(-2820,-6280),(-2960,-6130),(-2800,-6000),(-2110,-6010),
         (-1870,-6410),(-2050,-6740),(-1990,-7200),r=120)
    road('Forest Pass','hill',(-1990,-7200),(-1920,-7660),(-50,-7810),(1510,-7620),(1610,-7200))
    road('Cedar Trail','dirt',(-4100,-5880),(-3360,-5380),(-2570,-5430))


def xyz(p,y=0):
    return [round(float(p[0]),3),round(y,3),round(float(p[1]),3)]


def network():
    # Split once at every actual intersection, including a link meeting an existing vertex.
    ids = {tuple(CITY['junctions'][i]['at'][::2]):i for i in GATES}
    cuts = [{0,line.length} for _,_,line in ROUTES]
    for (i,(_,_,a)),(j,(_,_,b)) in combinations(enumerate(ROUTES),2):
        cross = a.intersection(b)
        if cross.is_empty:
            continue
        for p in getattr(cross,'geoms',[cross]):
            assert p.geom_type=='Point', (i,j,p)
            cuts[i].add(a.project(p))
            cuts[j].add(b.project(p))
    roads, nodes = [], []
    g = nx.Graph()
    for (name,k,line),dist in zip(ROUTES,cuts):
        if name in ('Coconut Lane','Temple Ascent','Forest Pass'):
            dist.add(line.length*.5)
        order = sorted(dist)
        for u,v in zip(order,order[1:]):
            if v-u < .001:
                continue
            path = substring(line,u,v)
            ends = []
            for p in [path.coords[0],path.coords[-1]]:
                key = tuple(xyz(p)[::2])
                if key not in ids:
                    ids[key] = len(CITY['junctions'])+len(nodes)
                    nodes.append(dict(id=ids[key],at=xyz(key)))
                ends.append(ids[key])
            a,b = ends
            assert a!=b and not g.has_edge(a,b) and path.length>35,(name,a,b,path.length)
            g.add_edge(a,b)
            w,lanes,speed,pavement = TYPES[k]
            points = []
            for x,z in path.coords:
                # The ascent returns to grade at both ends, independent of terrain noise.
                along = line.project(Point(x,z))/line.length
                y = (120 if name=='Temple Ascent' else 85 if name=='Forest Pass' else 0)*math.sin(math.pi*along)**2
                points.extend(xyz((x,z),y))
            roads.append(dict(id=len(CITY['roads'])+len(roads),name=name,kind=k,a=a,b=b,width=w,
                              lanes=lanes,speed=speed,pavement=pavement,bridge=name=='Lion Dam',
                              exists=False,length=round(path.length,2),points=points))
    for j in nodes:
        arms = g.degree[j['id']]
        j.update(arms=arms,kind='signal' if arms>2 else 'merge',size=16 if arms>2 else 11)
    for r in CITY['roads']:
        g.add_edge(r['a'],r['b'])
    assert nx.is_connected(g) and not list(nx.bridges(g)), [j for j in nodes if g.degree[j['id']]==1]
    return nodes,roads

def poly(r):
    return LineString(list(zip(r['points'][::3],r['points'][2::3])))


def railways(roads):
    track = rounded(TRACK,355,15)
    assert track.is_ring
    gates = {'Irrigation Road','Marsh Road','Canal Lane','South Shore'}
    bridges, levels = [], []
    for road in roads:
        cross = track.intersection(poly(road))
        for p in getattr(cross,'geoms',[cross]):
            if p.is_empty:
                continue
            barrier = road['name'] in gates
            d = track.project(p)
            if barrier:
                levels.append(d)
            bridges.append(dict(road=road['id'],along=round(d,2),barrier=barrier,at=xyz(p.coords[0])))
    assert len(levels)==4
    def elevation(d):
        return min(9,max(0,(min(abs(d-x) for x in levels)-20)*.023))
    for b in bridges:
        b['at'][1] = round(elevation(b['along']),3)
        assert b['barrier'] or b['at'][1]>=7,b
    pts,dist = [],0
    for p in track.coords:
        if pts:
            dist += math.dist(last,p)
        pts.extend(xyz(p,elevation(dist)))
        last=p
    stations=[]
    for name,pos in STOPS.items():
        d=track.project(Point(pos))
        stations.append(dict(name=name,along=round(d,2),at=xyz(track.interpolate(d).coords[0],elevation(d))))
    return dict(name='Coastal Link',points=pts,length=round(track.length,2),stops=stations,bridges=bridges)


def grade(r):
    pts=r['points']
    return max(abs(y-v)/math.hypot(x-u,z-w) for (x,y,z),(u,v,w) in
               zip(zip(*[pts[i::3] for i in range(3)]),zip(*[pts[3+i::3] for i in range(3)])))


def main():
    ROUTES.clear()
    routes()
    nodes,roads=network()
    rails=railways(roads)
    radius=[]
    p=list(poly(rails).coords)
    for a,b,c in zip(p,p[1:],p[2:]):
        twice=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
        if twice>1e-5:
            radius.append(math.dist(a,b)*math.dist(b,c)*math.dist(c,a)/(2*twice))
    assert min(radius)>=250 and grade(rails)<.025
    assert max(map(grade,roads))<.1
    for a,b in combinations(AREAS.values(),2):
        assert box(*a).intersection(box(*b)).area==0,(a,b)
    parcels = []
    for name,(x,z,w,h) in {**RUNWAYS,**PLOTS}.items():
        lot=box(x-w/2,z-h/2,x+w/2,z+h/2)
        assert lot.distance(poly(rails))>6 and all(lot.disjoint(b) for b in parcels),name
        for road in roads:
            assert lot.distance(poly(road))>road['width']/2+road['pavement'],(name,road['name'])
        parcels.append(lot)
    for a,b in combinations(roads,2):
        if not {a['a'],a['b']} & {b['a'],b['b']}:
            assert poly(a).distance(poly(b))>(a['width']+b['width'])/2,(a['name'],b['name'])
    for a in roads:
        assert poly(a).is_simple and box(-4500,-8000,4500,1000).covers(poly(a))
        for b in CITY['roads']:
            if not {a['a'],a['b']} & {b['a'],b['b']}:
                assert poly(a).distance(poly(b))>(a['width']+b['width'])/2,(a['name'],b['name'])
    for k,v in AREAS.items():
        assert sum(box(*v).intersects(poly(r)) for r in CITY['roads']+roads)>=2,k
    def plots(src):
        return [dict(name=n,x=x,z=z,wide=w,deep=h) for n,(x,z,w,h) in src.items()]
    police=[dict(id=i+len(CITY['stations']),district=k,at=xyz(p),turn=90 if p[0]<0 else -90)
            for i,(k,p) in enumerate(POLICE.items())]
    world=dict(version=1,junctions=nodes,roads=roads,walks=[],blocks=[],crossings=[],stations=police,
               places=plots(PLOTS),citySites=[dict(name='mark_lion_statue',x=0,z=-500,wide=12,deep=12)],
               connections=list(GATES),rails=[rails],runways=plots(RUNWAYS),
               districts=[dict(name=k,bounds=v) for k,v in AREAS.items()])
    total=sum(r['length'] for r in CITY['roads']+roads)/1000
    ring=sum(r['length'] for r in roads if r['name']=='Seaboard Ring')/1000
    Path(OUT).with_name('world.json').write_text(json.dumps(world,indent=1)+'\n',encoding='utf8',newline='\n')
    draw(world,total)
    print(f"PASS {total:.2f} km / ring {ring:.2f} km / rail {rails['length']/1000:.2f} km / "
          f"grades {max(map(grade,roads)):.2%}, {grade(rails):.2%} / radius {min(radius):.1f} m / "
          f"{len(nodes)} new junctions / {len(roads)} new roads / {len(rails['bridges'])} rail intersections")

def draw(world,total):
    from PIL import Image, ImageDraw, ImageFont
    import numpy as np
    from matplotlib import font_manager
    S=2
    ink='#101e27'
    white='#faf4e3'
    gold='#ffcb68'
    cyan='#75f5ee'
    im=Image.new('RGB',(1420*S,1670*S),ink)
    d=ImageDraw.Draw(im,'RGBA')

    def label(pos,t,size=20,color=white,align='mm',rim=0,bold=True):
        font=font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans',weight='bold' if bold else 'normal'))
        d.text(pos,t,font=ImageFont.truetype(font,size*S),anchor=align,fill=color,stroke_width=rim*S,stroke_fill=ink)

    def xy(x,z):
        return (round(S*(710+x*.15)),round(S*(293-z*.15)))

    def rect(b):
        x,z,u,v=b
        return xy(x,v)+xy(u,z)

    def dot(at,r,c,outline=None,w=1):
        x,y=at
        d.ellipse((x-r*S,y-r*S,x+r*S,y+r*S),c,outline,w*S)

    label((35*S,53*S),'SHERU  /  COASTAL REGION',38,white,'lm')
    label((36*S,103*S),'WORLD PLAN     •     ANDHRA COAST     /     9 × 9 KM     /     81 KM²',17,gold,'lm')
    label((1384*S,52*S),f'{total:.1f} km  roads',26,white,'rm')
    label((1384*S,101*S),'22.1 km  rail     /     6 stations',18,cyan,'rm')
    # Analytic relief, not the future terrain tile heights.
    z,x=np.mgrid[1000:-8000:1350j,-4500:4500:1350j]
    relief=(np.sin(x/215+np.sin(z/233))*np.cos(z/166+x/330)+.46*np.cos(z/130-x/120)
            +.22*np.sin(z/76+x/110+np.sin(x/80))*np.sin(x/112)+.055*np.cos(z/49+x/90+2*np.sin(x/112+z/240)))
    weight=np.clip((-z-4700)/1600,.08,1)
    col=np.full((1350,1350,3),[40,72,66],dtype=float)
    for b,clr in zip(AREAS.values(),['425460','4a5062','395b54','497465','495960','53505a',
                                      '50704c','426550','875342','666048','295148']):
        u,v,m,n=b
        col[(x>u)&(x<m)&(z>v)&(z<n)]=list(bytes.fromhex(clr))
    col += ((np.gradient(relief)[0]*350+relief*8+(np.mod(relief,0.22)<.018)*10)*weight)[:,:,None]
    coast=np.interp(x,[-4500,-3500,-2100,-1200,-380,380,1300,2100,3000,4500],
                    [130,300,182,104,124,124,80,-130,-180,-420])+27*np.sin(x/171)
    coast=np.maximum(coast,440*np.exp(-((x-495)/192)**2))
    water=z-coast
    col[water>-22]=[199,175,126]
    col[water>0]=[46,132,146]
    col[water>32]=[24,91,115]
    col[water>126]=[19,70,95]
    col[water>370]=[18,58,84]
    im.paste(Image.fromarray(np.clip(col,0,255).astype('uint8')).resize((1350*S,1350*S)),xy(-4500,1000))
    for b in AREAS.values():
        d.rectangle(rect(b),outline=(255,255,255,65),width=S)
    for i in range(-4000,4500,500):
        d.line([xy(i,1000),xy(i,-8000)],(233,255,246,21),S)
        d.line([xy(-4500,i-3500),xy(4500,i-3500)],(233,255,246,21),S)
    lake=[(-1110,-4200),(-360,-4200),(130,-4350),(700,-4200),(864,-4670),(540,-5070),
          (190,-4940),(-320,-5310),(-600,-5010),(-1100,-4960),(-910,-4440)]
    d.polygon([xy(*v) for v in lake],'#1a5976','#7fb4ab',2*S)
    d.ellipse(rect((-380,-4720,-125,-4550)),'#62835c')
    for r in CITY['roads']+world['roads']:
        path=[xy(*v) for v in poly(r).coords]
        major=r['kind']=='highway'
        size=6 if major else 4 if r['kind']=='avenue' else 2 if r in world['roads'] else 1
        d.line(path,ink,(size+2)*S,joint='curve')
        d.line(path,gold if major else '#c4b699' if r['kind']=='dirt' else white,S*size,joint='curve')
    for n,(x,z,w,h) in RUNWAYS.items():
        d.rectangle(rect((x-w/2,z-h/2,x+w/2,z+h/2)),ink,white,S)
        for u in range(x-w//2+40,x+w//2-30,85):
            d.line([xy(u,z),xy(u+35,z)],white,S)
    track=world['rails'][0]
    path=poly(track)
    pts=[xy(*v) for v in path.coords]
    d.line(pts,ink,S*6)
    d.line(pts,cyan,S*3)
    for dist in range(0,int(path.length),65):
        dot(xy(*path.interpolate(dist).coords[0]),1.2,ink)
    for p in track['stops']:
        dot(xy(*p['at'][::2]),9,cyan,ink,2)
        dot(xy(*p['at'][::2]),4,ink)
    for p in track['bridges']:
        if p['barrier']:
            dot(xy(*p['at'][::2]),6,'#ff805b',ink,2)
    for p in CITY['stations']+world['stations']:
        dot(xy(*p['at'][::2]),5,'#6c97ff',white,1)
    for p in world['places']+world['citySites']:
        x,y=xy(p['x'],p['z'])
        d.regular_polygon((x,y,6*S),4,45,'#ff9770',ink,width=S)
    for i in GATES:
        dot(xy(*CITY['junctions'][i]['at'][::2]),7,white,ink,2)
    labels=[(0,640,'SHERU CITY'),(-405,-1980,'CROWN CITY'),(-2450,-1360,'PALM SUBURBS'),
            (-2510,500,'FISHING COAST'),(2890,-555,'SHERU AIRPORT'),(2460,-1725,'PORT & FACTORIES'),
            (-2480,-4100,'RICE COUNTRY'),(-180,-4780,'LION LAKE'),(2580,-4180,'RED CANYON'),
            (3400,-6300,'ARMY BASE'),(-240,-6670,'EASTERN HILLS')]
    for x,z,title in labels:
        label(xy(x,z),title,20,white,'mm',3)
    for x,z,t in [(-1120,-2590,'Stadium'),(-2320,-2040,'Gym'),(170,-2700,'Crown Tower'),
                  (2840,-4620,'Rock arch'),(-1610,-7630,'Hill temple'),(-3020,-6380,'Falls'),
                  (100,-3960,'Lion Dam'),(-2150,-3310,'Granary Express'),(2950,-7030,'Seaboard Ring')]:
        label(xy(x,z),t,14,gold,'mm',2,False)
    label(xy(2380,533),'B A Y    O F    B E N G A L',16,'#89c0d3','mm',0,False)
    label(xy(4220,750),'N',18)
    d.polygon([xy(4220,615),xy(4150,382),xy(4220,430),xy(4290,382)],white)
    for i,(c,t) in enumerate([(gold,'Highway'),(white,'Local road'),(cyan,'Rail + stations'),
                               ('#ff805b','Level crossing'),('#6c97ff','Police'),('#ff9770','Reserved site')]):
        x=(48+225*i)*S
        y=1540*S
        if i<3:
            d.line([(x,y),(x+30*S,y)],c,S*4)
        if i==5:
            d.regular_polygon((x+15*S,y,6*S),4,45,c)
        elif i>=2:
            dot((x+15*S,y),6,c)
        label((x+44*S,y),t,17,white,'lm')
    d.line([(36*S,1580*S),(1384*S,1580*S)],'#36525d',S)
    label((36*S,1621*S),'01    /    REGIONAL NETWORK      •      Concept relief     /     500 m grid',17,white,'lm',0,False)
    for i in range(4):
        d.rectangle(((1020+i*75)*S,1615*S,(1095+i*75)*S,1626*S),white if i%2 else '#627784')
    label((1384*S,1621*S),'2 km',16,white,'rm')
    im.save(Path(ROOT)/'Docs/city/world_map.png')


if __name__=='__main__':
    main()
