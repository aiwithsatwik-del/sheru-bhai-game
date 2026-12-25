"""Road and building cartography for the in-game maps. Run after the city scene build."""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'Game/Assets/Resources/City/city.json'

def main():
    data=json.loads(Path(OUT).read_text())
    art=Path(ROOT)/'Art/City'
    size=4096
    im=Image.new('RGB',(size,size),'#2d4546')
    pen=ImageDraw.Draw(im,'RGBA')
    def pt(x,z):return round((x+1000)*size/2000),round((620-z)*size/2000)
    def area(x,z,u,v,c):pen.rectangle([pt(x,v),pt(u,z)],c)
    def path(q):return [pt(x,z) for x,z in zip(q[::3],q[2::3])]
    def disk(x,z,r,c):pen.ellipse((pt(x-r,z+r),pt(x+r,z-r)),fill=c)
    # Contours frame the western hillside. The mapped streets stay true to their centre lines.
    def contour(x,z,w,h,seed,color):
        points=[]
        for i in range(192):
            t=math.tau*i/192
            r=1+.078*math.cos(3*t+seed)+.052*math.cos(7*t-seed)+.032*math.cos(11*t+seed)
            points.append(pt(x+w*r*math.cos(t),z+h*r*math.sin(t)))
        pen.polygon(points,color)
    for j in range(6):
        contour(-766,-984,445-j*58,420-j*54,2.4,(72,121,80,60))
    for z,c in [(92,'#d9cb9e'),(102,'#98d7ce'),(107,'#448f98'),(128,'#24738d'),(177,'#20637e'),(272,'#195773')]:
        shore=[]
        for x in range(-1000,1002,2):
            offset=(.9*math.sin(x/17)+1.8*math.sin(x/57)+.8*math.sin(x/8))*min(11,(z-88)/5)
            shore.append(pt(x,z+offset))
        pen.polygon([pt(-1000,620)]+shore+[pt(1000,620)],c)
    for z in range(155,611,39):
        pen.line([pt(x,z+3*math.cos(x/27)) for x in range(-1000,1003,10)],(240,255,252,14),2)
    colors=dict(towers='#566473',offices='#496777',bazaar='#85635b',beach='#747475',
                harbour='#59616a',homes='#5b705c',village='#4c7352',hill='#375644')
    for b in data['blocks']:
        pen.polygon(path(b['outline']),colors[b['kind']])
    # Individual footpaths, kept fainter and narrower than a driveable road.
    for walk in data['walks']:
        pen.line(path(walk['points']),(207,218,190,87),width=3,joint='curve')
    area(-52,-49,52,60,'#728675')
    area(-29,-37,29,2,'#455b53')
    area(-137,42,-103,65,'#d5b579')
    area(86,41,115,68,'#b59465')
    area(-9,0,9,79,'#acb4ac')
    for x,z,r in [(0,32,6),(240,-960,45),(0,-500,24)]:
        disk(x,z,r,'#487f63')
    for r, col in ((48,'#86998e'),(43,'#405c54'),(35,'#708575'),(31,'#3a7559')):
        pen.ellipse((pt(240-r,-960+.86*r),pt(240+r,-960-.86*r)),fill=col)
    disk(0,32,4,'#6fc5ca')
    for j in range(5):
        contour(-733,-1000,155-j*23,152-j*20,3.7,(132,179,119,33))
    contour(-240,-940,48,56,1.3,'#74c4be')
    contour(-240,-940,45,53,1.3,'#358599')
    # Reserve the lighthouse site on the outer side of the bridge.
    contour(480,388,68,54,1.2,'#72c9c9')
    contour(480,388,60,48,1.2,'#d9cb9e')
    contour(480,388,52,43,1.2,'#548675')
    file=art/'plots.json'
    if file.exists():
        for lot in json.loads(file.read_text())['lots']:
            c=math.cos(lot['angle']);s=math.sin(lot['angle'])
            corners=[]
            for a,b in ((-1,-1),(-1,1),(1,1),(1,-1)):
                u=lot['width']*a/2;v=lot['depth']*b/2
                corners.append(pt(lot['x']+u*c-v*s,lot['z']+u*s+v*c))
            shadow=round(min(10,lot['height']*.11))
            pen.polygon([(x+shadow,y+shadow) for x,y in corners],(3,16,26,65))
            pen.polygon(corners,(9,22,32,55),outline=(242,245,228,42),width=1)
    for decks in (False,True):
        routes=[r for r in data['roads'] if r['bridge']==decks]
        for edge in (True,False):
            for r in sorted(routes,key=lambda r:r['width']):
                points=path(r['points'])
                w=25 if r['width']>=16 else 17 if r['width']>=10 else 10
                if decks and edge:
                    pen.line([(x+6,y+10) for x,y in points],(0,0,0,105),w+13,joint='curve')
                color='#172b35' if edge else '#f4bf61' if r['kind']=='highway' else '#e8e6d9'
                pen.line(points,color,w+(6 if edge else 0),joint='curve')
                for x,y in (points[0],points[-1]):
                    rad=w//2+3*edge
                    pen.ellipse((x-rad,y-rad,x+rad,y+rad),color)
        if not decks:
            for r,c in [(31,'#192935'),(29,'#efebda'),(19,'#192935'),(17,'#558464'),(5,'#f1ba5d')]:
                disk(0,-500,r,c)
    file=art/'route_map.png'
    im.save(file,optimize=True)
    print('CITY MAP',size,file.stat().st_size,'bytes')
    assert file.stat().st_size < 6000000

if __name__=='__main__':
    main()
