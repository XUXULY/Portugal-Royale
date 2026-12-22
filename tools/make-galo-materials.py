"""Generate original tileable ceramic, woven-cloth, iris and studio-light assets.
No external photographs. Physical texture values are separate from team tint.
Run with Python, NumPy, Pillow and SciPy.
"""
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
P=Path(__file__).resolve().parents[1]/'godot/assets'
rng=np.random.default_rng(81453)
def save(arr,name):
    x=np.uint8(np.round(np.clip(arr,0,1)*255))
    Image.fromarray(x).save(P/name,optimize=True)
# Fine crazing typical of fired glaze: nearest two jittered cell centers define
# a very narrow crack network; periodic sampling ensures no visible tile seam.
N=768; k=17
y,x=np.mgrid[0:N,0:N]/N
centers=(np.stack(np.meshgrid(np.arange(k),np.arange(k)),axis=-1).reshape(-1,2)+rng.uniform(.13,.87,(k*k,2)))/k
d,i=cKDTree(centers,boxsize=1.0).query(np.column_stack((x.ravel(),y.ravel())),k=2,workers=4)
edge=(d[:,1]-d[:,0]).reshape(N,N)
cell=rng.uniform(.967,1.0,len(centers))[i[:,0]].reshape(N,N)
crack=np.exp(-(edge/.00115)**2)
hair=np.exp(-(edge/.00047)**2)
grain=gaussian_filter(rng.normal(0,1,(N,N)),1.1,mode='wrap')
# Very small roughness variation and fine dark craze rather than deep cuts.
albedo=(.978+.022*grain)*cell-.17*hair-.036*crack
roughness=np.clip(.19+.12*crack+.025*grain,.16,.35)
save(np.repeat(albedo[...,None],3,2),'porcelain-albedo.png')
save(np.repeat(roughness[...,None],3,2),'porcelain-roughness.png')
height=-.018*crack+.005*grain
def normal(height,strength):
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*.5
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))*.5
    xyz=np.stack((-dx*strength,dy*strength,np.ones_like(dx)),axis=-1)
    xyz/=np.linalg.norm(xyz,axis=-1,keepdims=True)
    return xyz*.5+.5
save(normal(height,4.0),'porcelain-normal.png')
# Tight woven twill: fibres stretch along each thread, with subtle over-under
# crossing, not a coarse high-contrast checkerboard.
N=512;y,x=np.mgrid[0:N,0:N]/N
k=48
warp=(.5+.5*np.cos(2*np.pi*k*x+.06*np.sin(2*np.pi*7*y)))**1.65
weft=(.5+.5*np.cos(2*np.pi*k*y+.06*np.sin(2*np.pi*5*x)))**1.65
over=np.sin(np.pi*k*x)*np.sin(np.pi*k*y)
filament=.006*np.sin(2*np.pi*3*k*x)+.006*np.sin(2*np.pi*3*k*y)
height=.026*(warp*(.72+.28*over)+weft*(.72-.28*over))+filament
v=.85+.10*(warp+weft)/2+.021*over+.012*rng.normal(0,1,(N,N))
save(np.repeat(v[...,None],3,2),'fabric-weave.png')
save(normal(height,9),'fabric-normal.png')
# Radial amber iris: curved fibres, dark limbal ring, amber transition to the
# smooth black pupil. It is UV-mapped onto a moving spherical eye in the GLB.
N=512;yy,xx=np.mgrid[-1:1:complex(N),-1:1:complex(N)]
rr=np.sqrt(xx*xx+yy*yy);th=np.arctan2(yy,xx)
def smooth(a,b,z):
    t=np.clip((z-a)/(b-a),0,1);return t*t*(3-2*t)
fib=(.5+.5*np.sin(81*th+4*np.sin(8*th)+9*rr)+.16*np.sin(151*th+10*rr))
fib=np.clip(fib,0,1)
mid=smooth(.42,.60,rr)*(1-smooth(.83,1.0,rr))
amber=np.stack((.54+.35*mid+.13*fib,.24+.31*mid+.10*fib,.035+.06*mid+.025*fib),-1)
limb=smooth(.84,1.0,rr);amber=amber*(1-limb[...,None])+np.array([.15,.064,.021])*limb[...,None]
pup=1-smooth(.415,.475,rr);amber=amber*(1-pup[...,None])+np.array([.018,.021,.023])*pup[...,None]
save(amber,'galo-iris.png')
# Radiance panoramic lighting. Broad warm rectangular softbox and blue rim
# produce physically meaningful light reflections on the glazed meshes.
W,H=1024,512
az,el=np.meshgrid(np.linspace(-np.pi,np.pi,W,endpoint=False),np.linspace(np.pi/2,-np.pi/2,H))
dirs=np.stack((np.cos(el)*np.cos(az),np.sin(el),np.cos(el)*np.sin(az)),axis=-1)
base=np.array([.10,.14,.21])[None,None,:]*(.60+.56*(dirs[...,1:2]+1))
env=base.copy()
def softbox(a,e,w,h,color,power):
    center=np.array([np.cos(e)*np.cos(a),np.sin(e),np.cos(e)*np.sin(a)])
    right=np.array([-np.sin(a),0,np.cos(a)])
    up=np.cross(right,center)
    depan=np.maximum(.00001,dirs@center)
    X=(dirs@right)/depan;Y=(dirs@up)/depan
    s=np.exp(-((X/w)**8+(Y/h)**8))*(depan>.01)
    return s[...,None]*np.array(color)*power
env+=softbox(-1.0,.48,.29,.48,[1,.85,.67],4.7)
env+=softbox(2.4,.51,.18,.55,[.43,.68,1],3.7)
env+=softbox(.55,1.0,.48,.24,[1,.96,.85],2.65)
env+=softbox(-2.70,.20,.27,.39,[.43,.65,1],1.3)
# Radiance RGBE scanline format, no external HDR dependencies.
m=env.max(axis=2);mant,exp=np.frexp(m)
rgbe=np.zeros((H,W,4),dtype=np.uint8)
rgbe[:,:,:3]=np.clip(env*np.divide(mant*256,m,out=np.zeros_like(m),where=m>0)[...,None],0,255).astype(np.uint8)
rgbe[:,:,3]=np.where(m>0,exp+128,0).astype(np.uint8)
with (P/'galo-studio.hdr').open('wb') as f:
    f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {H} +X {W}\n'.encode())
    for row in rgbe:
        f.write(bytes([2,2,W>>8,W&255]))
        for c in range(4):
            for i in range(0,W,127):
                chunk=row[i:i+127,c].tobytes();f.write(bytes([len(chunk)]));f.write(chunk)
print('Original ceramic, cloth, iris and studio environment textures generated.')
