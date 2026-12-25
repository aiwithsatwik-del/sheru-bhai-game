"""Street names in order of first use in city.json."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from matplotlib import font_manager
import json

routes=json.loads(Path("Game/Assets/Resources/City/city.json").read_text())
names=list(dict.fromkeys(r['name'] for r in routes['roads']))
names+=['LION HEIGHTS','SEA GATE HARBOUR','OLD BAZAAR','MANGO COLONY','TEMPLE HILL','PALM BEACH']
out=Path('Art/Kits/city_street')
out.mkdir(exist_ok=True,parents=True)
im=Image.new('RGB',(2048,2048),(23,67,65))
pen=ImageDraw.Draw(im)
face=font_manager.findfont(font_manager.FontProperties(family='DejaVu Sans',weight='bold'))
for i,t in enumerate(names):
    x,y=512*(i%4),128*(i//4)
    pen.rounded_rectangle((x+7,y+7,x+505,y+121),radius=16,fill='#125c50',outline='#fcf6db',width=5)
    n=48
    while True:
        font=ImageFont.truetype(face,n)
        if font.getlength(t)<455:break
        n-=1
    pen.text((x+256,y+62),t,font=font,anchor='mm',fill='#fffbea')
assert len(names)<=64
im.save(out/'guide.png')
(out/'names.txt').write_text('\n'.join(names)+'\n',encoding='utf8',newline='\n')
