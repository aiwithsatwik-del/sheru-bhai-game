from geo import *
def readlod(i,j):
 name=f'hull{i}_{j}' if i==3 else f'l{i}_{j}'
 z=np.load(root/(name+'.npz'))
 return z['v'],z['f']
if __name__=='__main__':
 sheet=Image.new('RGB',(1200,10*165))
 for i in range(10):
  for j in range(3):
   p,f=readlod(i,j)
   a=draw(p,f,400,165,dir=[1,.42,.44] if i==2 else [.48,.38,1])
   sheet.paste(Image.fromarray(a),(j*400,i*165))
 sheet.save('QA/reduced.jpg',quality=92)
