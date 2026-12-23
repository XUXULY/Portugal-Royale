"""Generate neutral cotton twill PBR texture, with visible yarn crossings, fibres and creases.
The tile is seamless; Godot tints it independently of the ceramic."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
P=Path(__file__).resolve().parents[1]/'godot/assets'
n=512;k=24
y,x=np.mgrid[0:n,0:n]/n
rng=np.random.default_rng(42)
# Meandering, softly packed warp and weft; two-over/two-under twill.
xx=x+.0014*np.sin(y*np.pi*14)+.0006*np.sin(y*np.pi*38)
yy=y+.0012*np.sin(x*np.pi*10)+.0008*np.cos(x*np.pi*34)
warp=(.5+.5*np.cos(2*np.pi*k*xx))**3.0
weft=(.5+.5*np.cos(2*np.pi*k*yy))**3.0
cross=(.5+.5*np.cos(np.pi*k*(xx-yy)/2))**.35
h=warp*(.26+.74*cross)+weft*(1-.74*cross)
fib=.10*(np.sin(2*np.pi*k*5*xx)*warp+np.sin(2*np.pi*k*5*yy)*weft)
grain=gaussian_filter(rng.normal(0,1,(n,n)),.45,mode='wrap')
h+=fib+.038*grain
albedo=np.clip(.53+.33*h+.04*grain+.065*np.sin(2*np.pi*k*xx)*np.sin(2*np.pi*k*yy),.35,.97)
save=lambda a,name:Image.fromarray(np.uint8(np.clip(a,0,1)*255),'RGB').save(P/name,optimize=True)
save(np.repeat(albedo[...,None],3,axis=2),'fabric-360-weave.png')
dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5
dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
normal=np.stack((-dx*2.7,dy*2.7,np.ones_like(h)),axis=2)
normal/=np.linalg.norm(normal,axis=2,keepdims=True)
save(normal*.5+.5,'fabric-360-normal.png')
