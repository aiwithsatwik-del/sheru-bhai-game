"""Woven neutral fabric at a half metre repeat for cafe upholstery."""
import numpy as np
from scipy.ndimage import gaussian_filter
import material50 as m
from sun50 import render

def fabric():
    m.spec["cloth"]=(.58,.86,8.3,.5,.5)
    m.stem="tex_cloth_"
    m.rng=np.random.default_rng(869)
    m.sx=m.sy=.5
    u=118*m.x+.049*m.noise(23,11)
    v=118*m.y+.058*m.noise(10,34)
    a=np.cos(u*np.pi)
    b=np.cos(v*np.pi)
    warp=np.sin(u*np.pi)**2
    weft=np.sin(v*np.pi)**2
    over=.5+.5*np.tanh(3*a*b)
    linen=m.noise(146,4)*.54+m.noise(9,124)*.34
    nap=m.noise(41)*.49+m.noise(8)*.42+.43*linen
    h=over*(1-warp)+(1-over)*(1-weft)+.15*linen+.11*m.noise(402)
    ao=1-.26*m.sat(gaussian_filter(h,2.4,mode="wrap")-h)
    m.save("basecolor",(.861+.102*h+.012*nap)[...,None]*np.array([1,.994,.978]))
    m.save("metallic",np.zeros_like(u))
    m.save("ao",ao)
    m.save("normal",m.normal(h,8.3)*.5+.5)
    m.save("roughness",.718+.14*np.tanh(nap-.86*(h-.5)))
    render("cloth")

if __name__=="__main__":
    fabric()
