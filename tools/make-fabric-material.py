"""Generate repeatable neutral woven textile albedo and tangent-space normal map."""
from pathlib import Path
from PIL import Image
import numpy as np
p=Path(__file__).resolve().parents[1]/'godot/assets'
n=512
y,x=np.mgrid[0:n,0:n]/n
# warp and weft threads have alternating over-under crossings and subtle irregularity
warp=(.5+.5*np.cos(2*np.pi*32*x))**2
weft=(.5+.5*np.cos(2*np.pi*32*y))**2
over=np.sin(np.pi*32*x)*np.sin(np.pi*32*y)
h=.018*(warp*(.65+.35*over)+weft*(.65-.35*over))
noise=np.random.default_rng(128).normal(0,.012,(n,n))
v=np.clip(.76+.17*(warp+weft)/2+.05*over+noise,0,1)
a=np.uint8(np.repeat(v[:,:,None],3,axis=2)*255)
dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.5
dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.5
nx=-dx*10;ny=dy*10;nz=np.ones_like(nx)
l=np.sqrt(nx*nx+ny*ny+nz*nz)
norm=np.uint8(np.clip((np.stack((nx/l,ny/l,nz/l),axis=2)*.5+.5)*255,0,255))
Image.fromarray(a,'RGB').save(p/'fabric-weave.png',optimize=True)
Image.fromarray(norm,'RGB').save(p/'fabric-normal.png',optimize=True)
