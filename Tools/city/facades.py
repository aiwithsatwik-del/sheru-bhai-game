"""One repeatable window bay and shop-front study for the first skyline."""
from PIL import Image, ImageDraw
import numpy as np
from pathlib import Path
rng=np.random.default_rng(71)
im=Image.new('RGB',(512,512),'#dddbd2')
pen=ImageDraw.Draw(im)
for a,b,c,d,col in [(0,0,511,26,'#aba99d'),(0,24,511,35,'#fbf5e1'),(0,29,511,40,'#786f68'),
                   (0,481,511,511,'#aba298'),(0,493,511,501,'#fff5dc'),(30,68,478,422,'#827868'),
                   (40,78,468,412,'#24323b'),(33,421,482,437,'#fff8e7'),(38,438,476,452,'#8d8375')]:
    pen.rectangle((a,b,c,d),fill=col)
for i in range(3):
    left=48+i*139
    for y in range(84,405):
        p=(y-84)/321
        c=113-53*p+16*np.sin(p*9+i*.53)
        pen.line((left,y,left+129,y),fill=tuple(int(c+v) for v in [0,26,34]))
    pen.rectangle((left,84,left+128,102),fill='#334454')
    pen.rectangle((left,162,left+129,171),fill='#344655')
    pen.line((left+129,84,left+129,402),fill='#d7ddd9',width=4)
a=np.array(im).astype('f')+rng.normal(0,4,(512,512,1))
Image.fromarray(np.clip(a,0,255).astype('uint8')).save(Path('Art/City/window.png'))
