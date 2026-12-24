"""Soft wear masks and scattered petals. Each cell has a transparent guard band."""
from pathlib import Path
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter
import numpy as np,json
dst=Path(__file__).resolve().parents[2]/"Art/Textures/town"
sheet=np.zeros((2048,2048,4),dtype='uint8')
registry={}
rng=np.random.default_rng(1821)
y,x=(np.indices((496,496))+.5)/496
sat=lambda v:np.clip(v,0,1)
def patch(i,key,rgb,alpha,wrap=False):
    a,b=8+512*(i%4),8+512*(i//4)
    fade=np.minimum(y,1-y)
    if not wrap:fade=np.minimum(fade,np.minimum(x,1-x))
    sheet[b:b+496,a:a+496,:3]=rgb
    sheet[b:b+496,a:a+496,3]=sat(alpha)*sat(fade*21)*255
    if wrap:
        sheet[b:b+496,a-8:a]=sheet[b:b+496,a+488:a+496]
        sheet[b:b+496,a+496:a+504]=sheet[b:b+496,a:a+8]
    registry[key]=dict(left=a,top=b,width=496,height=496)
def grain(h,w=None):
    a=gaussian_filter(rng.normal(size=x.shape),(h,w or h),mode='wrap')
    return a/a.std()
dirt=(80,54,32)
mud=(58,53,48)
r=grain(1)
m=grain(6)
g=grain(23)
v=.75+.113*r+.08*m+.14*g
tracks=sum(sat((.095-abs(x-c))*101)*sat((abs(((y*21+abs(x-c)*9)%1)-.5)-.17)*22) for c in (.23,.77))
patch(0,"tyre",mud,.52*v*tracks)
patch(1,"oil",(35,26,25),sat((.135+.028*g+.012*m-(x-.5)**2-1.4*(y-.5)**2)*51)*v*.83)
patch(2,"tap",(68,51,29),sat(1-abs(x-.5-.02*m)*18)*v*(1-y))
patch(3,"streak",dirt,(1-y)**2*sat(grain(65,4)+.25*m)*v*.6)
patch(4,"foot",dirt,sat((y-.25+g*.079)*1.27)**2*v,True)
patch(5,"scuff",mud,sat(grain(.7,30)-1.12)*sat(1-((y-.5)*5)**2)*v*.55)
patch(6,"path",(92,73,53),sat(.82-abs(x-.5)*1.87)*v*.66)
patch(7,"chips",(252,232,194),sat(m+.72*r+g-.89)*sat(1-x*4)*.87)
for i,key in enumerate(("leaf","petal"),8):
    mask=Image.new("L",(496,496))
    d=ImageDraw.Draw(mask)
    for j in range(48):
        x0,y0=rng.uniform(41,456,2)
        t=rng.uniform(-3.14,3.14)
        length=rng.uniform(7,21)*(1 if i==8 else .57)
        d.polygon([(x0+length*(a*np.cos(t)+b*np.sin(t)),y0+length*(a*np.sin(t)-b*np.cos(t))) for a,b in [(-1,0),(0,.42),(.65,.34),(1,0),(0,-.4)]],fill=int(rng.integers(131,249)))
    patch(i,key,(130,78,32) if i==8 else (255,32,100),gaussian_filter(np.asarray(mask,dtype=float),.65)/255)
Image.fromarray(sheet).save(dst/"town_decals_basecolor.png")
(dst/"town_decals.json").write_text(json.dumps(registry,indent=2)+"\n")
