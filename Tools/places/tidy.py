"""Pictures of the distant versions: rays that met a surface from behind left backward normals and black shadow, and unused
places were black, which bleeds in when the picture gets small. Usage: tidy.py NAME..."""
import sys;from PIL import Image;import numpy as np;from scipy.ndimage import distance_transform_edt as edt
for n in sys.argv[1:]:
  r=[]
  for l in('medium','far'):
    p=f'/tmp/w/art/{n}/{n}_{l}_';c,q,m=[np.array(Image.open(p+k+'.png')) for k in('basecolor','normal','mask')]
    empty=(q.max(-1)==0);back=~empty&(q[...,2]<128);dark=~empty&(back|(m[...,1]<8));r+=[l,round(float(back.mean()),3),round(float(dark.mean()),3)]
    q[back|empty]=(128,128,255);good=~(empty|dark)
    if good.any():
      i=edt(~good,return_distances=False,return_indices=True);g=m[...,1].copy();g[dark]=np.maximum(m[...,1][tuple(i)],190)[dark];m[...,1]=np.maximum(g,60)
    if empty.any():
      i=edt(empty,return_distances=False,return_indices=True);c=c[tuple(i)];m=m[tuple(i)]
    for k,x in zip(('basecolor','normal','mask'),(c,q,m)):Image.fromarray(x).save(p+k+'.png',optimize=True)
  print(n,*r)
