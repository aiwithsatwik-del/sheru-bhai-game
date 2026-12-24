"""Coast Cafe menu printing and decorative tiles on the shared town picture sheet."""
import os,json
from pathlib import Path
from math import sin,cos,pi
from PIL import Image, ImageDraw, ImageFont
import numpy as np

root=Path(__file__).resolve().parents[2]
font=Path(os.environ.get("SHERU_SYNC",root))/"Game/Assets/UI/Fonts/BarlowCondensed-SemiBold.ttf"
out=root/"Art/Textures/town"
out.mkdir(exist_ok=True,parents=True)
atlas=Image.new("RGB",(2048,2048),"#e9daba")
d=ImageDraw.Draw(atlas)
registry={}
cream="#fff1cd"
gold="#f2ba5e"
teal="#09585c"
ink="#102f31"
coral="#e95135"

def tile(name,x,y,w,h,c):
    registry[name]=dict(left=x,top=y,width=w,height=h)
    d.rectangle([x-5,y-5,x+w+4,y+h+4],fill=c)

def type_at(x,y,words,size,col,anchor="mm"):
    d.text((x,y),words,fill=col,font=ImageFont.truetype(str(font),size),anchor=anchor)

def blossom(x,y,r):
    for a in np.arange(6)*pi/3:
        u=x+r*.68*cos(a)
        v=y+r*.68*sin(a)
        q=r*.36
        d.ellipse((u-q,v-q,u+q,v+q),fill=cream)
    d.ellipse((x-r*.42,y-r*.42,x+r*.42,y+r*.42),fill=gold)

menus=[("CHAI & COFFEE",[("Masala chai",20),("Ginger chai",20),("Filter coffee",30),("Cold coffee",60)]),
       ("SNACKS",[("Samosa",15),("Masala dosa",50),("Vada",20),("Pakora",40)]),
       ("SWEETS",[("Laddu",15),("Jalebi",20),("Kaju katli",40),("Mysore pak",25)])]
for k,(title,rows) in enumerate(menus):
    x=k*512+8
    tile("menu_"+str(k),x,8,496,360,ink)
    for b in (7,12):
        d.rounded_rectangle((x+b,8+b,x+495-b,367-b),radius=14,outline=gold,width=1)
    for i in (-1,1):
        blossom(x+248+i*197,53,13)
        d.line((x+51,91,x+445,91),fill=gold,width=2)
    type_at(x+248,54,title,52,gold)
    for j,(n,p) in enumerate(rows):
        y=127+j*57
        type_at(x+43,y,n,41,cream,"lm")
        type_at(x+452,y,str(p),42,gold,"rm")
        for u in range(274,391,10):
            d.ellipse((x+u,y+7,x+u+1,y+8),fill=cream)

for i,name in enumerate("LADDU|BARFI|JALEBI|PISTA|GULAB JAMUN|MYSORE PAK|KAJU KATLI|PEDA|MOTICHOOR|CHUM CHUM".split("|")):
    x=8+304*(i%5)
    y=384+84*(i//5)
    tile("label_"+str(i),x,y,288,68,cream)
    d.rounded_rectangle((x+4,y+4,x+283,y+63),radius=7,outline=teal,width=2)
    type_at(x+144,y+32,name,38,ink)

for k,title in enumerate(("MASALA CHAI","COAST SWEETS")):
    x=1544
    y=8+416*k
    tile(("chai","sweets")[k],x,y,496,400,teal if k==0 else "#913424")
    d.rounded_rectangle((x+14,y+14,x+482,y+386),radius=25,outline=gold,width=3)
    type_at(x+248,y+62,title,62,cream)
    d.ellipse((x+83,y+254,x+414,y+302),fill=gold)
    if k==0:
        d.ellipse((x+291,y+167,x+401,y+248),outline=cream,width=20)
        d.chord((x+132,y+71,x+349,y+276),0,180,fill=cream)
        d.ellipse((x+132,y+151,x+349,y+191),fill=cream)
        d.ellipse((x+144,y+160,x+336,y+184),fill="#ac4924")
        for a in [209,239,269]:
            d.line([(x+a+5*sin(h*.12),y+154-h) for h in range(47)],fill=gold,width=3)
        blossom(x+242,y+225,16)
    else:
        for a in range(3):
            for b in range(4-a):
                cx,cy=x+144+70*b+35*a,y+242-a*54
                d.ellipse((cx-37,cy-37,cx+37,cy+37),fill="#ef9333",outline=gold,width=3)
                d.ellipse((cx-21,cy-18,cx-11,cy-7),fill=cream)
    type_at(x+248,y+339,("CARDAMOM   /   FRESH GINGER","MADE HERE   /   EVERY MORNING")[k],27,cream)
    for a in (56,440):
        blossom(x+a,y+186,19)

tile("fish",8,560,480,480,cream)
for n in [7,31,38]:
    d.rectangle((8+n,560+n,487-n,1039-n),outline=teal,width=3)
for n in range(11):
    for v in (20,459):
        blossom(8+v,560+n*40+40,8)
        blossom(8+n*40+40,560+v,8)
for j in range(3):
    y=685+j*114
    def point(x,v):
        return (248+(x-248)*(-1 if j==1 else 1),y+v)
    d.polygon([point(337,0),point(415,-43),point(406,0),point(418,43)],fill=teal)
    for s,c in [(-1,teal),(1,"#7ab5aa")]:
        d.polygon([point(77+i*14,s*46*sin(i*pi/20)) for i in range(21)],fill=c)
    d.line([point(77+i*14,-8*sin(i*pi/20)) for i in range(21)],fill=gold,width=4)
    for u in range(9):
        a=146+u*19
        d.line([point(a,-14),point(a+12,-26)],fill=cream,width=3)
    cx,cy=point(119,-7)
    d.ellipse((cx-6,cy-6,cx+6,cy+6),fill=ink,outline=cream)
for j in range(1,4):
    d.line((8+j*120,560,8+j*120,1039),fill="#c7b999",width=2)
    d.line((8,560+120*j,487,560+120*j),fill="#c7b999",width=2)

tile("cane",504,560,504,480,"#56301a")
for j in range(15):
    for i in range(14):
        x,y=504+i*36,560+j*32
        for a,b,c,e in [(0,0,35,31),(0,31,35,0),(0,16,35,16),(18,0,18,31)]:
            for delta,col in [(8,"#6e371c"),(6,"#c68642"),(2,"#ebaf62")]:
                d.line((x+a,y+b,x+c,y+e),fill=col,width=delta)

tile("fresh",1024,560,488,280,ink)
type_at(1268,635,"FRESH TODAY",68,gold)
type_at(1268,714,"Masala chai  +  warm jalebi",38,cream)
type_at(1268,779,"COAST CAFE",27,gold)
for a in [1088,1449]:
    blossom(a,775,17)
# Glazed border and Kadali Bay tile landscape.
tile("border",1024,856,1008,176,teal)
for j in range(6):
    x=1024+168*j
    d.rectangle((x+2,860,x+166,1027),outline=gold,width=5)
    d.polygon([(x+84,866),(x+162,944),(x+84,1022),(x+6,944)],fill=cream)
    for a in range(8):
        b=pi*a/4
        def polar(r,s=0):
            return (x+84+cos(b)*r-sin(b)*s,944+sin(b)*r+cos(b)*s)
        d.polygon([polar(6),polar(30,11),polar(54),polar(30,-11)],fill=teal)
    blossom(x+84,944,15)

tile("boat",8,1056,1008,492,"#fff0cc")
for i in range(150):
    d.line((20,1072+i,1003,1072+i),fill=(166+i//2,211+i//7,205-i//11))
d.ellipse((681,1114,829,1262),fill="#fa9c43")
for j in range(8):
    d.polygon([(17,1541),(17,1230)]+[(x,1230+j*34+15*sin(x/49+j)+6*sin(x/17)) for x in range(17,1005,2)]+[(1005,1541)],
              fill=["#568f82","#d1e3c3","#258f96","#116272","#237477","#1b555e","#e6c683","#f7e3af"][j])
for j in range(42):
    x=29+(j*137)%871
    y=1275+j*59%139
    d.arc((x,y,x+45+j%3*30,y+11),0,165,fill=cream,width=3)
for x,y,h in ((620,1340,210),(870,1279,76),(361,1307,97)):
    d.polygon([(x-h*.65,y-41),(x+h*.62,y-32),(x+h*.32,y),(x-h*.35,y)],fill=ink)
    d.line((x-h*.55,y-28,x+h*.51,y-20),fill=coral,width=7)
    d.line((x,y-31,x,y-h),fill=ink,width=4)
    d.polygon([(x+5,y-h+4),(x+h*.39,y-49),(x+6,y-46)],fill=cream)
    d.polygon([(x-6,y-h+18),(x-h*.44,y-51),(x-6,y-48)],fill=coral)
for x,y in ((486,1146),(541,1168),(578,1128)):
    d.line((x-19,y-6,x,y+6,x+19,y-6),fill=ink,width=3)
for x,h in ((82,313),(167,228)):
    crown=x+86,1450-h
    d.polygon([(x-10,1454),(x+12,1454),(x+37,1450-h*.59),crown,(x+23,1450-h*.59)],fill=ink)
    for a in range(9):
        t=.59*a-.91
        tx,ty=crown
        pts=[(tx+cos(t)*j,ty+sin(t)*j+.0035*j*j) for j in range(0,123,5)]
        d.line(pts,fill=teal,width=7)
        for i,(px,py) in enumerate(pts):
            d.line((px,py,px-10*cos(t),py+27*sin(i*.125)),fill=ink,width=4)
for j in range(9):
    d.line((8+j*126,1056,8+j*126,1548),fill="#aeac8e",width=2)
for j in range(5):
    d.line((8,1056+j*123,1015,1056+j*123),fill="#aeac8e",width=2)
d.rectangle((12,1060,1012,1544),outline=teal,width=12)

# A hand-painted wave border. Both ends match at their crests.
tile("waves",16,1576,1008,132,"#f1dfbe")
for c,y,w in ((gold,1585,5),(ink,1699,6),(teal,1691,4)):
    d.line((16,y,1024,y),fill=c,width=w)
for j in range(4):
    x=16+252*j
    for a,b,c in ((38,0,"#98b4a3"),(18,22,teal),(5,24,cream)):
        d.line([(x+i,1631+b-23*cos(2*pi*i/252)) for i in range(253)],fill=c,width=a)
    for i in (0,1):
        pts=[(x+116+i*21+(30-.18*k)*cos(k/14),1649-14*i+(30-.18*k)*sin(k/14)) for k in range(98)]
        d.line(pts,fill=(teal,cream)[i],width=(9,4)[i])
    blossom(x+73,1614,12)
for i,name in enumerate(("CHILLI","HALDI","CUMIN","GINGER","TEA","TIPS")):
    x=16+166*i
    tile("tin_"+str(i),x,1728,150,84,cream)
    d.rounded_rectangle((x+2,1730,x+147,1809),12,outline=teal,width=5)
    type_at(x+75,1767,name,44,ink)
tile("clock",1040,1060,376,376,"#113538")
for r,col in ((186,gold),(179,ink),(168,cream)):
    d.ellipse((1228-r,1248-r,1228+r,1248+r),fill=col)
for j in range(1,13):
    a=j*pi/6
    type_at(1228+124*sin(a),1248-124*cos(a),str(j),44,ink)
    for i in range(5):
        b=a+i*pi/30
        d.line((1228+142*sin(b),1248-142*cos(b),1228+159*sin(b),1248-159*cos(b)),fill=ink,width=5 if not i else 2)
d.line((1160,1211,1228,1248,1345,1186),fill=ink,width=12)
d.line((1220,1220,1256,1363),fill=coral,width=5)
d.ellipse((1215,1235,1241,1261),fill=gold)
tile("radio",1440,1060,580,310,"#593421")
d.rounded_rectangle((1449,1068,2011,1361),24,fill=ink,outline=gold,width=8)
for i in range(27):
    x=1471+i*13
    d.line((x,1095,x,1331),fill="#c89559",width=8)
    for j in range(14):
        y=1095+j*17
        d.line((x-4,y,x+4,y+6),fill="#98632c",width=4)
d.rectangle((1836,1094,1988,1224),fill=cream)
for x in range(1842,1988,9):
    d.line((x,1100,x,1126 if x%3 else 1114),fill=ink,width=3)
type_at(1913,1160,"COAST FM",35,ink)
d.line((1892,1094,1892,1224),fill=coral,width=4)
for x in (1873,1951):
    d.ellipse((x-33,1250,x+33,1316),fill=gold)
    d.line((x,1283,x+9,1255),fill=ink,width=7)
tile("ticket",1450,1390,130,200,cream)
type_at(1515,1420,"KITCHEN",29,teal)
for i in range(6):
    d.line((1466,1450+i*22,1555-i%3*11,1453+i*22),fill=ink,width=3)
d.line((1478,1495,1502,1554,1560,1418),fill=coral,width=5)

rng=np.random.default_rng(8123)
paper=np.asarray(atlas).astype(float)
paper[:1551]+=rng.normal(0,1.6,(1551,2048,1))
Image.fromarray(np.clip(paper,0,255).astype("uint8")).save(out/"town_pictures_basecolor.png")
(out/"town_pictures.json").write_text(json.dumps(registry,indent=2)+"\n")
