"""Original 4K unlit enamel artwork traced from the Galo turnaround.
Coordinates match create-galo-360.py. No lighting or shadows baked into paint.
"""
from PIL import Image,ImageDraw,ImageChops
from math import sin,cos,pi
from pathlib import Path
import os
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get('GALO_360_DIR','/tmp/galo360'));OUT.mkdir(parents=True,exist_ok=True)
N=4096
im=Image.new('RGB',(N,N),'#0a1422');d=ImageDraw.Draw(im)
def pt(y,z):return ((y+.48)/.66*(N-1),(1-(z+.26)/.54)*(N-1))
def poly(points,color):d.polygon([pt(y,z) for y,z in points],fill=color)
def heart(cy,cz,sx,sz,color):
    p=[]
    for i in range(1024):
        a=i*2*pi/1024;u=16*sin(a)**3/18;v=(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))/18
        # slight slant reproduces the handpainted heart, not a generic icon.
        p.append((cy+u*sx+.09*v*sz,cz+v*sz-.06*u*sx))
    poly(p,color)
heart(-.101,-.058,.187,.163,'#f3d9a8');heart(-.101,-.050,.152,.135,'#be1022')
for y,z,r in [(-.258,.080,.016),(-.232,.119,.017),(-.180,.146,.016),(-.123,.152,.017),(.036,.103,.015),(.064,.074,.014),(.073,.017,.017),(.052,-.038,.017),(-.276,.025,.017),(-.258,-.032,.016)]:
    poly([(y+r*cos(i*2*pi/100),z+r*sin(i*2*pi/100)) for i in range(100)],'#e4a126')
# three leaves below the heart, with subtle light and dark halves/midrib.
for y,z,L,w,a in [(-.222,-.174,.051,.019,-1.03),(-.022,-.195,.044,.017,1.12),(.036,-.159,.051,.018,1.04)]:
    def trans(u,v):return (y+u*cos(a)-v*sin(a),z+u*sin(a)+v*cos(a))
    p=[trans(w*sin(t)*(.78+.22*cos(t)),L*cos(t)) for t in (i*2*pi/200 for i in range(200))]
    poly(p,'#1b873f');poly([trans(0,L),*p[0:101],trans(0,-L)],'#238e46')
    d.line([pt(*trans(0,-L*.86)),pt(*trans(0,L*.86))],fill='#4eaa5c',width=4)
# high resolution original ceramic crazing tile, light color modulation only.
base=Image.open(ROOT/'godot/assets/porcelain-albedo.png').convert('L').resize((1024,1024),Image.Resampling.LANCZOS)
tile=Image.new('L',(N,N))
for j in range(4):
    for i in range(4):tile.paste(base,(i*1024,j*1024))
im=ImageChops.multiply(im,tile.convert('RGB'));im.save(OUT/'wing-artwork-360.png',compress_level=6)
print('4K wing enamel',im.size)
# Tail art traced from profile. Mapping is shared in side projection, not
# geometry pasted onto the outside: all motifs remain bounded by real surfaces.
im=Image.new('RGB',(N,N),'#09131f');d=ImageDraw.Draw(im)
def tailpoint(px,py):
    y=(px-520)*1.50/823+.27;z=(850-py)*1.50/823-.64
    return ((y+.70)/1.0*(N-1),(1-(z+.10)/1.07)*(N-1))
def tp(points,c):d.polygon([tailpoint(x,y) for x,y in points],fill=c)
def tc(px,py,r,c):tp([(px+r*cos(i*2*pi/120),py+r*sin(i*2*pi/120)) for i in range(120)],c)
for x,y,r in [(333,141,16),(279,153,16),(213,226,16),(211,278,14),(180,395,14),(160,415,12)]:tc(x,y,r,'#e6a31c')
for x,y,rx in [(347,253,17),(262,314,17),(231,398,16)]:
    for i in range(5):
        a=i*2*pi/5-pi/2;tc(x+rx*cos(a),y+rx*sin(a),rx*.83,'#f1dab0')
    tc(x,y,rx*.57,'#c71d2b')
for x,y,L,w,a in [(310,202,26,10,.63),(311,372,31,11,1.28),(275,428,23,10,1.38)]:
    points=[(x+w*sin(t)*cos(a)-L*cos(t)*sin(a),y+w*sin(t)*sin(a)+L*cos(t)*cos(a)) for t in (i*2*pi/160 for i in range(160))]
    tp(points,'#218d3e')
    d.line([tailpoint(x-L*sin(a)*.80,y+L*cos(a)*.80),tailpoint(x+L*sin(a)*.80,y-L*cos(a)*.80)],fill='#4db15f',width=4)
im=ImageChops.multiply(im,tile.convert('RGB'));im.save(OUT/'tail-artwork-360.png',compress_level=6)
print('4K tail enamel',im.size)
