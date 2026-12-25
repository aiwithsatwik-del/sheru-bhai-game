"""Seeded tileable road PBR sources. Run from the repository root with numpy and Pillow."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import math

folder=Path('Art/Textures/city')
folder.mkdir(parents=True,exist_ok=True)


def build(kind,n,seed):
    rng=np.random.default_rng(seed)
    def noise(rate):
        a=rng.standard_normal((rate,rate),dtype='f')
        # Periodic Catmull-Rom by padding the low-frequency field before upsampling.
        if rate==n:
            return a
        q=n//rate*2
        return np.array(Image.fromarray(np.pad(a,2,mode='wrap')).resize((n+2*q,n+2*q),Image.Resampling.BICUBIC))[q:q+n,q:q+n]
    y,x=np.mgrid[:n,:n].astype('f')
    a=noise(8)*.48+noise(16)*.32+noise(64)*.28
    medium=noise(n//8)
    speck=noise(n)
    stone=noise(n//4)*.64+noise(n//2)*.55
    tar=np.clip((stone-.23)*3,0,1)
    tex=a*.52+medium*.22+speck*.34+stone*.44
    rough=.74+.116*tex-.13*tar
    h=.8*tex+tar*.64
    metal=np.zeros_like(a)
    tint=(76,76,74)
    variation=tex*13+tar*16
    def joint(x,g):
        return np.clip(1-np.minimum(x%g,(-x)%g)/3,0,1)
    if kind in ['tex_asphalt','tex_asphalt_old']:
        old=kind.endswith('old')
        if old:
            tint=(107,103,99)
            variation+=stone*10+medium*8
        cracks=Image.new('L',(n,n))
        d=ImageDraw.Draw(cracks)
        for _ in range(98 if old else 23):
            p=rng.uniform(0,n,2)
            angle=rng.uniform(0,6.28)
            for k in range(int(rng.integers(8,34))):
                angle+=rng.normal()*.5
                b=p+np.array([math.cos(angle),math.sin(angle)])*rng.uniform(3,14)
                for i in (-n,0,n):
                    for j in (-n,0,n):
                        d.line((p[0]+i,p[1]+j,b[0]+i,b[1]+j),220,3 if old else 1)
                p=b
        cut=np.asarray(cracks,dtype='f')/255
        variation-=cut*41
        rough-=cut*.32
        h-=cut*.83
    if kind=='tex_concrete':
        tint=(146,140,130)
        jointing=joint(y,1024)+joint(x,2048)
        h+=np.sin(y*np.pi/2)*.55-jointing*2
        variation+=np.sin(y*np.pi/2)*6-jointing*71
    if kind=='tex_lane_paving':
        tint=(157,140,120)
        mortar=np.maximum(joint(x+128*(y//128%2)+stone*.35,256),joint(y+medium*.45,128))
        h-=mortar*3
        variation+=noise(16)*17-84*mortar
    if kind=='tex_red_earth':
        tint=(161,84,57)
        variation+=medium*10+a*16
    if kind=='tex_kerb':
        stripe=((x//128)%2==0)&(tex<1.23)
        tint=(44+160*stripe,44+106*stripe,42+2*stripe)
        variation-=joint(x,128)*36+13*np.cos(y*np.pi*2/n)
        h-=joint(x,128)*3
    if kind=='city_street':
        tint=(214,208,188)
        wear=np.clip((stone+medium*.65-1)*2,0,1)
        variation-=wear*62
        h-=wear
        # Lower atlas quarter for slotted iron drains, patches and inspection covers.
        disk=((x-255)**2+(y-1770)**2)**.5
        iron=(disk<218)|((x>545)&(x<956)&(y>1595)&(y<1950))
        groove=((disk%40<5)&(disk<218))|((x%47<22)&(x>590)&(x<920)&(y>1630)&(y<1910))
        metal[iron]=1
        variation[iron]-=129
        variation[groove]-=51
        h[groove]-=4
        variation[(x>1024)&(y>1540)]-=149
    def save(tag,ar):
        im=Image.fromarray(np.uint8(np.clip(ar,0,255)))
        im.save(folder/(kind+'_'+tag+'.png'),compress_level=3)
    rgb=np.stack([variation+ch for ch in tint],axis=-1)
    du=(np.roll(h,1,1)-np.roll(h,-1,1))*.30
    dv=(np.roll(h,-1,0)-np.roll(h,1,0))*.30
    length=np.sqrt(1+du*du+dv*dv)
    normal=np.stack([du/length,dv/length,1/length],axis=-1)
    save('basecolor',rgb)
    save('roughness',rough*255)
    save('metallic',metal*255)
    save('normal',127.5+normal*127.5)
    save('ao',244+np.minimum(h,0)*30)
    if kind=='tex_asphalt':
        Image.fromarray(np.uint8(np.clip(127+52*a+medium*11,0,255))).resize((1024,1024)).save(folder/'city_road_large.png')


if __name__=='__main__':
    for j,name in enumerate(('tex_asphalt','tex_asphalt_old','tex_concrete','tex_lane_paving','tex_kerb','tex_red_earth','city_street')):
        build(name,1024 if j in [4,5] else 2048,720+j)
