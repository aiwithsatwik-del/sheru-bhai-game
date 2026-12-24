"""Tintable lime finish and brush paint for the Coast Cafe. Run in Docs/Art beside material50.py."""
import numpy as np
from scipy.ndimage import gaussian_filter
import material50 as m
from sun50 import render

m.spec.update(plaster=(.52, .81, 3.25, 2, 2), paint=(.4, .7, 2.35, 1, 1))
x,y=m.x,m.y

def surface(name):
    m.stem='tex_'+name+'_'
    lo,hi,slope,m.sx,m.sy=m.spec[name]
    m.rng=np.random.default_rng(1996 if name=='paint' else 2184)
    large,mid,grit=m.noise(6),m.noise(32),m.noise(373)
    pinholes=m.sat((grit+.37*m.noise(140)-1.98)*1.48)**1.5
    if name=='plaster':
        # A steel float lifts a bead at the end of each short overlapping stroke.
        float_marks=np.zeros_like(x)
        for _ in range(57):
            angle=m.rng.uniform(-2.6,2.6)
            dx=(x-m.rng.random()+.5)%1-.5
            dy=(y-m.rng.random()+.5)%1-.5
            a,b=np.cos(angle),np.sin(angle)
            u,v=dx*a-dy*b,dx*b+dy*a
            edge=v+.94*u*u+.002*mid
            fade=np.exp(-(u/.15)**4)
            float_marks+=fade*(.46*np.exp(-(edge/.006)**2)-.63*np.exp(-((edge-.038)/.032)**2))
        relief=.48*float_marks+.21*mid+.33*large+.035*grit+.046*m.noise(106)-.47*pinholes
        rough=1.08*pinholes+.21*grit+.21*mid+.13*large+.33*float_marks
        pigment=.931+.009*large+.006*mid+.01*float_marks-.087*pinholes+.006*grit
    else:
        # Vertical bristle channels break up at the end of a brush stroke.
        strokes=m.noise(104,9)*.54+m.noise(387,13)*.34
        chips=m.sat((m.noise(82)+.21*grit+.26*large-2.63)*2.3)
        chips+=.17*pinholes
        ridge=gaussian_filter(chips,1.8,mode='wrap')-chips
        relief=.19*strokes+.068*mid+.023*grit-.92*chips+.19*ridge
        rough=.38*strokes+.1*mid+.075*grit+.076*large+1.32*chips
        pigment=.949+.014*strokes+.006*mid+.004*grit-.17*chips
    q0,q1=np.percentile(rough,[3,97])
    m.save('basecolor',pigment[...,None]*np.array([1,.993,.98]))
    m.save('ao',1-m.sat(.36*(gaussian_filter(relief,2.2,mode='wrap')-relief)))
    m.save('normal',.5+.5*m.normal(relief,slope))
    m.save('roughness',lo+(hi-lo)*m.sat((rough-q0)/(q1-q0)))
    m.save('metallic',np.zeros_like(x))
    render(name)

if __name__=='__main__':
    for finish in ('plaster','paint'):
        surface(finish)
