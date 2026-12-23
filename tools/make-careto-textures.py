"""Small tileable PBR maps for the original Careto sculpt."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter
p=Path(__file__).resolve().parents[1]/'godot/assets/careto'; p.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(42); N=512
y,x=np.mgrid[0:N,0:N].astype(float)/N
def noise(n):
 a=rng.random((n,n)); im=Image.fromarray(np.uint8(a*255)).resize((N,N),Image.Resampling.BICUBIC)
 return np.asarray(im,dtype=float)/255-.5
def normal(h,strength):
 dx=(np.roll(h,-1,1)-np.roll(h,1,1))*strength;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*strength
 z=np.ones_like(dx); L=np.sqrt(dx*dx+dy*dy+z*z)
 return np.uint8(np.clip((np.stack([-dx/L,-dy/L,z/L],2)*.5+.5)*255,0,255))
def make(name,h,albedo,scale):
 Image.fromarray(np.uint8(np.clip(np.repeat(albedo[:,:,None],3,axis=2)*255,0,255))).save(p/(name+'-color.png'))
 Image.fromarray(normal(h,scale)).save(p/(name+'-normal.png'))
# Fine oblique knitted wool filaments, not large checker weave.
h=.13*np.sin(2*np.pi*(16*x+30*y))+.055*np.sin(2*np.pi*(37*x+61*y))+.15*noise(190)+.16*noise(64)
make('wool',h,.85+.14*h+.1*noise(100),2.6)
# Painted hammered tin: low broad variation and tiny scratches.
h=.40*noise(30)+.11*noise(200)+.05*np.sin(2*np.pi*(82*x+12*y))
make('tin',h,.91+.11*h+.09*noise(70),2.2)
# Cut leather with fine uneven pores.
h=.32*noise(50)+.20*noise(140)+.07*np.sin(2*np.pi*(41*x+37*y))
make('leather',h,.78+.24*h+.13*noise(28),2.4)
# Long grain runs along the staff; softly weathered.
wave=np.sin(2*np.pi*(8*x+.19*np.sin(2*np.pi*y)+.06*np.sin(8*np.pi*y)))
h=.15*wave+.15*np.sin(2*np.pi*(29*x+.4*np.sin(2*np.pi*y)))+.10*noise(96)
make('wood',h,.79+.23*h+.14*noise(25),2.5)
# Subtle woven cloth for team band.
h=.14*np.sin(2*np.pi*38*x)*np.sin(2*np.pi*40*y)+.06*noise(160)
make('band',h,.9+.14*h,2.1)
