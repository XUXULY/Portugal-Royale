"""Original fine woven cotton and a complete bounded amber eye texture."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
P=Path(__file__).resolve().parents[1]/'godot/assets'
rng=np.random.default_rng(42)
def save(a,name):
    Image.fromarray(np.uint8(np.clip(a,0,1)*255),'RGB').save(P/name,optimize=True)
n=1024;k=56
y,x=np.mgrid[0:n,0:n]/n
xx=x+.0004*np.sin(y*np.pi*14)+.0002*np.sin(y*np.pi*38)
yy=y+.0004*np.sin(x*np.pi*10)+.0002*np.cos(x*np.pi*34)
warp=(.5+.5*np.cos(2*np.pi*k*xx))**2.5
weft=(.5+.5*np.cos(2*np.pi*k*yy))**2.5
cross=.5+.5*np.cos(np.pi*k*(xx-yy)/2)
h=warp*(.32+.68*cross)+weft*(1-.68*cross)
fib=.07*(np.sin(2*np.pi*k*4*xx)*warp+np.sin(2*np.pi*k*4*yy)*weft)
grain=gaussian_filter(rng.normal(0,1,(n,n)),.45,mode='wrap')
h+=fib+.025*grain
albedo=np.clip(.74+.17*h+.018*grain,.62,.97)
save(np.repeat(albedo[...,None],3,axis=2),'fabric-360-v3-weave.png')
dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5
dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5
normal=np.stack((-dx*2.0,dy*2.0,np.ones_like(h)),axis=2)
normal/=np.linalg.norm(normal,axis=2,keepdims=True)
save(normal*.5+.5,'fabric-360-v3-normal.png')
# Entire eye texture: warm sclera with an amber, forward-looking iris.
# The outline is imposed by the 3D aperture, not painted into the texture.
n=1024;y,x=np.mgrid[0:n,0:n]/(n-1)
xx=(x-.398)/.238;yy=(y-.51)/.238
r=np.hypot(xx,yy);th=np.arctan2(yy,xx)
def ss(a,b,v):
    t=np.clip((v-a)/(b-a),0,1);return t*t*(3-2*t)
fib=.5+.5*np.sin(87*th+4*np.sin(8*th)+11*r)+.11*np.sin(151*th+10*r)
fib=np.clip(fib,0,1);mid=ss(.36,.60,r)*(1-ss(.83,1.,r))
amber=np.stack((.57+.32*mid+.12*fib,.22+.38*mid+.10*fib,.025+.075*mid+.025*fib),axis=2)
rim=ss(.84,.99,r)[...,None];amber=amber*(1-rim)+np.array([.18,.075,.026])*rim
pup=(1-ss(.37,.43,r))[...,None];amber=amber*(1-pup)+np.array([.014,.016,.018])*pup
mask=(1-ss(.985,1.016,r))[...,None]
sclera=np.broadcast_to(np.array([.93,.89,.81]),(n,n,3))
save(amber*mask+sclera*(1-mask),'galo-eye-aperture.png')
