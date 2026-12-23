"""Original Careto de Podence: dimensional art from approved character turnaround.
Blender 4.3+, export articulated GLB in Godot coordinates (-Z forward).
"""
import bpy, math, random, os, sys
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,sqrt
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'godot/assets/careto'
random.seed(1702)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
for im in list(bpy.data.images):
 if im.users==0: bpy.data.images.remove(im)
def lin(s): return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
def color(h): return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
def mat(name,h,rough=.7,metal=0.,tex=None):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=color(h)
 n=m.node_tree.nodes; l=m.node_tree.links;p=n.get('Principled BSDF');p.inputs['Base Color'].default_value=color(h);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 if tex:
  a=n.new('ShaderNodeTexImage');a.image=bpy.data.images.load(str(OUT/(tex+'-color.png')),check_existing=True)
  c=n.new('ShaderNodeMixRGB');c.blend_type='MULTIPLY';c.inputs[0].default_value=1.;c.inputs[1].default_value=color(h);l.new(a.outputs['Color'],c.inputs[2]);l.new(c.outputs[0],p.inputs['Base Color'])
  v=n.new('ShaderNodeTexImage');v.image=bpy.data.images.load(str(OUT/(tex+'-normal.png')),check_existing=True);v.image.colorspace_settings.name='Non-Color'
  nm=n.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.65 if tex=='wool' else .45;l.new(v.outputs['Color'],nm.inputs['Color']);l.new(nm.outputs['Normal'],p.inputs['Normal'])
  # glTF exporter cannot export shader mixes reliably; the runtime assigns
  # shared tint + maps to the named material, and the GLB retains color.
  # The source .blend retains full shading.
 return m
materials={}
def M(k,*args): materials[k]=mat(*args);return k
TEAM=M('team','CaretoTeamWool','A31A19',.93,0,'wool')
GOLD=M('yellow','CaretoGoldenWool','DBA322',.94,0,'wool')
GREEN=M('green','CaretoGreenWool','285A36',.94,0,'wool')
BASE=M('base','CaretoDarkCloth','302522',.95,0,'band')
MASK=M('mask','CaretoTeamMask','BA291E',.42,.23,'tin')
MASK_EDGE=M('maskedge','CaretoMaskEdge','74201B',.50,.15,'tin')
LEATHER=M('leather','CaretoLeather','573622',.68,0,'leather')
DARKLEATHER=M('darkleather','CaretoDarkLeather','2E1E18',.76,0,'leather')
SOLE=M('sole','CaretoBootSole','302219',.89,0,'leather')
LACE=M('lace','CaretoLaces','B38B54',.82)
BRASS=M('brass','CaretoBellBrass','B68538',.43,.72,'tin')
BRASSD=M('brassdark','CaretoBellInner','64451D',.61,.62,'tin')
WOOD=M('wood','CaretoWood','976138',.67,0,'wood')
PAINT_RED=M('staffred','CaretoStaffRed','B72C1D',.74,0,'wood')
PAINT_YELLOW=M('staffyellow','CaretoStaffYellow','D4A023',.74,0,'wood')
BAND=M('band','CaretoTeamBand','B22427',.91,0,'band')
BLACK=M('black','CaretoMaskLiner','1F1410',.95)
SKIN=M('skin','CaretoSkin','B77C52',.57)
WHITE=M('white','CaretoEyeWhite','E3D0B0',.48)
IRIS=M('iris','CaretoEyeAmber','A85D22',.37)
PUPIL=M('pupil','CaretoPupil','1B100C',.21)
nodes={}; origins={}
def joint(name,xyz,parent=None):
 o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.empty_display_size=.035
 origins[name]=Vector(xyz);nodes[name]=o
 if parent:o.parent=nodes[parent];o.location=Vector(xyz)-origins[parent]
 else:o.location=xyz
 return name
joint('Rig',(0,0,0));joint('Pelvis',(0,0,.92),'Rig');joint('Torso',(0,0,1.02),'Pelvis');joint('Head',(0,0,1.53),'Torso')
# World-rest coordinates; each group is stored relative to its own pivot.
joint('RightShoulder',(.29,0,1.36),'Torso');joint('RightElbow',(.44,.015,1.16),'RightShoulder');joint('RightHand',(.47,.19,1.21),'RightElbow')
joint('LeftShoulder',(-.29,0,1.36),'Torso');joint('LeftElbow',(-.41,.01,1.13),'LeftShoulder');joint('LeftHand',(-.45,.07,.99),'LeftElbow')
for side,s in [('Right',1),('Left',-1)]:
 joint(side+'Hip',(s*.195,0,.93),'Pelvis');joint(side+'Knee',(s*.246,-.014,.54),side+'Hip');joint(side+'Foot',(s*.285,.02,.22),side+'Knee')
# geometry batches with vertex UV, normalized flexibility encoded as vertex color
batches={}
def add(g,k,vs,fs,uv=None,weights=None,tag=''):
 key=(g,k,tag);b=batches.setdefault(key,[[],[],[],[]]);idx=len(b[0]);b[0]+= [tuple(Vector(v)-origins[g]) for v in vs];b[1]+=[tuple(idx+i for i in f) for f in fs]
 b[2]+=uv if uv else [(0,0)]*len(vs);b[3]+=weights if weights else [0.]*len(vs)
def rings(g,k,centers,rx,ry=None,n=20,tag='',twist=0.,direction=None,cap=True,uvscale=(1,1)):
 # loft along path; cross-section frame parallel-transported approximately
 centers=[Vector(c) for c in centers]; ry=rx if ry is None else ry
 vs=[];ffs=[];uv=[];N=len(centers)
 last=None
 for j,(c,a,b) in enumerate(zip(centers,rx,ry)):
  d=(centers[min(j+1,N-1)]-centers[max(0,j-1)]).normalized()
  ref=Vector(direction or (0,1,0))
  if abs(d.dot(ref))>.92:ref=Vector((1,0,0))
  u=ref.cross(d).normalized();v=d.cross(u).normalized()
  if last is not None and u.dot(last)<0:u=-u;v=-v
  last=u
  for i in range(n):
   t=2*pi*i/n+twist*j/(N-1)
   vs.append(c+u*(a*cos(t))+v*(b*sin(t)));uv.append((i/n*uvscale[0],j/(N-1)*uvscale[1]))
 for j in range(N-1):
  for i in range(n):
   a=j*n+i;b=j*n+(i+1)%n;ffs.append((a,b,b+n,a+n))
 if cap:ffs.extend([tuple(reversed(range(n))),tuple((N-1)*n+i for i in range(n))])
 add(g,k,vs,ffs,uv,tag=tag)
def ell(g,k,c,r,n=28,m=14,tag=''):
 c=Vector(c);vs=[];uv=[];fs=[]
 for j in range(m+1):
  t=pi*j/m
  for i in range(n+1):
   a=2*pi*i/n;vs.append(c+Vector((r[0]*sin(t)*cos(a),r[1]*sin(t)*sin(a),r[2]*cos(t))));uv.append((i/n,j/m))
 for j in range(m):
  for i in range(n):
   a=j*(n+1)+i;fs.append((a,a+n+1,a+n+2,a+1))
 add(g,k,vs,fs,uv,tag=tag)
def tube(g,k,a,b,r1,r2=None,n=12,tag=''):
 rings(g,k,[a,b],[r1,r2 if r2 is not None else r1],n=n,tag=tag)
def curve(g,k,pts,r=.007,n=10,tag=''):
 rings(g,k,pts,[r]*len(pts),n=n,tag=tag)
def yarn(g,k,root,tip,r=.014,bend=None,tw=1.45):
 # One continuous plied strand. Cross-section twists, with round root/tip,
 # bent centerline and a common physical root-to-tip scalar.
 A=Vector(root);B=Vector(tip);D=B-A;L=D.length
 if L<.02:return
 axis=D.normalized();ref=Vector((0,1,0))
 if abs(axis.dot(ref))>.9:ref=Vector((1,0,0))
 u=ref.cross(axis).normalized();v=axis.cross(u).normalized()
 sway=Vector(bend or (random.uniform(-.012,.012),random.uniform(-.012,.012),0))
 n=7;m=max(11,int(L/.015));vs=[];fs=[];uv=[];w=[]
 phase=random.random()*2*pi
 for ply in (0,1):
  offset=len(vs)
  for j in range(m+1):
   t=j/m;c=A+D*t+sway*sin(pi*t)
   rr=r*(.18+.82*min(1.,t/.075,(1-t)/.11))*(1-.09*t)
   theta=2*pi*tw*t+ply*pi+phase
   # Two smooth plies with overlapping circular sections, each visibly
   # spiralling around the center-line instead of a faceted ripple.
   C=c+(u*cos(theta)+v*sin(theta))*(rr*.30)
   for i in range(n+1):
    a=i/n*2*pi;q=a+theta
    pr=rr*.72*(1+.035*cos(3*q+phase))
    vs.append(C+(u*cos(q)+v*sin(q))*pr)
    uv.append((i/n,t*max(1.0,L/.075)));w.append(t)
  for j in range(m):
   for i in range(n):
    a=offset+j*(n+1)+i;fs.append((a,a+1,a+n+2,a+n+1))
  fs.extend([tuple(offset+i for i in reversed(range(n))),tuple(offset+m*(n+1)+i for i in range(n))])
 add(g,k,vs,fs,uv,w,'Fringe')

def fringe_ring(g,k,c,rx,ry,length,count,start=0,end=2*pi,axis=(0,0,1),radial=.045,width=.014):
 c=Vector(c);axis=Vector(axis).normalized();u=Vector((0,1,0)).cross(axis).normalized()
 if u.length<.2:u=Vector((1,0,0))
 v=axis.cross(u).normalized()
 count=max(6,int(count*.89))
 for i in range(count):
  a=start+(end-start)*(i+random.uniform(.13,.87))/count
  outward=(u*cos(a)+v*sin(a)).normalized()
  root=c+u*(rx*cos(a))+v*(ry*sin(a))+axis*random.uniform(-.015,.015)
  l=length*random.uniform(.96,1.22)
  tip=root-axis*l+outward*(radial*random.uniform(.72,1.3))+u*random.uniform(-.018,.018)
  yarn(g,k,root,tip,width*random.uniform(1.02,1.22),outward*.013+Vector((0,0,-.009)))
# Soft undergarment, waist and chest. The fringe rows cover it.
ell('Torso',TEAM,(0,0,1.205),(.257,.149,.227))
fringe_ring('Torso',TEAM,(0,0,1.445),.143,.121,.148,35,radial=.091,width=.015)
fringe_ring('Torso',GOLD,(0,0,1.425),.183,.145,.128,41,radial=.064,width=.015)
ell('Pelvis',TEAM,(0,0,.91),(.226,.143,.142))
for z,rx,ry,k,l,n in [(1.40,.250,.149,TEAM,.158,47),(1.335,.291,.176,GOLD,.155,55),(1.253,.278,.175,TEAM,.155,54),(1.16,.257,.165,GREEN,.140,50),(1.075,.218,.153,GOLD,.105,42)]:
 fringe_ring('Torso',k,(0,0,z),rx,ry,l,n,radial=.037,width=.014)
# Overshirt/skirt below the belt with coherent strips on the back and front.
fringe_ring('Pelvis',TEAM,(0,0,.958),.243,.167,.153,50,radial=.057,width=.015)
fringe_ring('Pelvis',GOLD,(0,0,.845),.256,.167,.118,52,radial=.044,width=.0145)
# Separate upper/lower limbs, cloth yarn rows run down the actual segment.
for side,s in [('Right',1),('Left',-1)]:
 H=origins[side+'Hip'];K=origins[side+'Knee'];F=origins[side+'Foot']
 A=(H-K).normalized();B=(K-F).normalized()
 rings(side+'Hip',TEAM,[H,H.lerp(K,.48),K],[.12,.126,.101],n=24)
 rings(side+'Knee',TEAM,[K,K.lerp(F,.55),F],[.104,.106,.080],n=24)
 # Irregular stagger gives the asymmetric woven arrangement in reference.
 for t,k in [(0.23,GREEN if s==1 else TEAM),(.50,TEAM if s==1 else GREEN),(.77,TEAM)]:
  c=H.lerp(K,t); fringe_ring(side+'Hip',k,c,.119,.10,.138,28,axis=A,radial=.044,width=.014)
 for t,k in [(0.04,TEAM if s==-1 else GREEN),(.36,GOLD),(.69,TEAM)]:
  fringe_ring(side+'Knee',k,K.lerp(F,t),.105,.096,.134,26,axis=B,radial=.045,width=.014)
 # Continuous sculpted ankle boot. Elliptical sections form broad rounded toe.
 g=side+'Foot';x=F.x;y=F.y
 Z=[.026,.041,.070,.104,.136,.185,.227,.268]
 CY=[.075,.089,.092,.073,.043,.012,.0,-.007]
 RX=[.100,.120,.123,.114,.098,.086,.084,.085]
 RY=[.152,.174,.181,.162,.135,.100,.083,.086]
 vs=[];fs=[];uv=[];n=40
 for j,z in enumerate(Z):
  for i in range(n+1):
   a=2*pi*i/n
   vs.append((x+RX[j]*cos(a),y+CY[j]+RY[j]*sin(a),z));uv.append((i/n,j/(len(Z)-1)))
 for j in range(len(Z)-1):
  for i in range(n):
   k=j*(n+1)+i;fs.append((k,k+1,k+n+2,k+n+1))
 fs.append(tuple(reversed(range(n))));fs.append(tuple((len(Z)-1)*(n+1)+i for i in range(n)))
 add(g,LEATHER,vs,fs,uv)
 rings(g,SOLE,[(x,y+.088,.012),(x,y+.088,.033),(x,y+.088,.052)],[.118,.125,.121],[.175,.181,.174],n=40)
 # Sole welt seam with stitches and front leather laces.
 for i in range(32):
  a=i*2*pi/32;b=a+.085
  curve(g,LACE,[(x+.122*cos(a),y+.088+.178*sin(a),.045),(x+.122*cos(b),y+.088+.178*sin(b),.045)],.0024,6)
 for i in range(4):
  z=.144+i*.027;yy=y+.139-i*.012
  for s2 in [-1,1]:
   ell(g,BRASSD,(x+s2*.040,yy,z),(.009,.005,.009),12,8)
  curve(g,LACE,[(x-.042,yy+.003,z),(x,yy+.013,z+.013),(x+.042,yy+.003,z+.027)],.0045,8)
  curve(g,LACE,[(x+.042,yy+.006,z),(x,yy+.015,z+.013),(x-.042,yy+.006,z+.027)],.0042,8)
# Arms with layered wool; right holds the staff upright.
for side,s in [('Right',1),('Left',-1)]:
 S=origins[side+'Shoulder'];E=origins[side+'Elbow'];H=origins[side+'Hand']
 a=(S-E).normalized();b=(E-H).normalized()
 rings(side+'Shoulder',TEAM,[S,S.lerp(E,.5),E],[.090,.090,.073],n=20)
 rings(side+'Elbow',TEAM,[E,E.lerp(H,.5),H],[.077,.075,.058],n=20)
 for t,k in [(.02,TEAM),(.39,GOLD),(.75,TEAM)]:
  fringe_ring(side+'Shoulder',k,S.lerp(E,t),.089,.079,.102,23,axis=a,radial=.037,width=.013)
 for t,k in [(0.,TEAM),(.38,GOLD),(.75,GREEN if s==1 else GOLD)]:
  fringe_ring(side+'Elbow',k,E.lerp(H,t),.077,.069,.089,20,axis=b,radial=.031,width=.012)
 # Leather fist, individual curled fingers and thumb.
 g=side+'Hand'; c=H+Vector((0,.015,-.026))
 ell(g,LEATHER,c,(.072,.061,.084),28,16)
 for i in range(4):
  z=c.z+.048-i*.033
  ell(g,LEATHER,(c.x+s*.015,c.y+.028,z),(.062,.035,.020),20,12)
  curve(g,DARKLEATHER,[(c.x+s*.032,c.y+.053,z+.009),(c.x+s*.010,c.y+.061,z+.009),(c.x-s*.013,c.y+.057,z+.009)],.0027,6)
 ell(g,LEATHER,(c.x-s*.046,c.y+.038,c.z+.037),(.031,.040,.051),20,12)
# Right hand holds wood at its grip, no disconnected staff.
g='RightHand';x=.49;y=.257
rings(g,WOOD,[(x,y,.61),(x,y,.64),(x-.006,y,1.19),(x+.005,y,1.70),(x+.003,y,1.75)],[.028,.032,.029,.035,.032],n=32,uvscale=(1,3))
for z,k in [(1.62,PAINT_RED),(1.658,PAINT_YELLOW),(1.695,PAINT_RED)]:
 rings(g,k,[(x+.004,y,z-.017),(x+.004,y,z+.016)],[.0358,.0358],n=32)
ell(g,WOOD,(x+.003,y,1.798),(.061,.058,.068),32,18)
# Left arm knot/fabric sash with soft folds, team-colored.
g='LeftShoulder';S=origins[g];E=origins['LeftElbow'];a=(S-E).normalized()
center=S.lerp(E,.44);u=Vector((0,1,0)).cross(a).normalized();v=a.cross(u).normalized()
vs=[];fs=[];uv=[];N=72;R=10
for j in range(R+1):
 t=j/R
 for i in range(N+1):
  q=2*pi*i/N;r=.122+.004*sin(q*3+t*4)+.003*cos(t*2*pi)
  p=center+a*((t-.5)*.064)+u*(r*cos(q))+v*(r*sin(q));vs.append(p);uv.append((i/N*2,t))
for j in range(R):
 for i in range(N):
  k=j*(N+1)+i;fs.append((k,k+1,k+N+2,k+N+1))
add(g,BAND,vs,fs,uv)
knot=center+Vector((-.131,.024,0));ell(g,BAND,knot,(.037,.034,.035),24,14)
for i,s in enumerate([-1,1]):
 name=joint('BandTip'+str(i),tuple(knot),g)
 vs=[];fs=[];uv=[];w=[]
 for j in range(18):
  t=j/17;cx=knot.x-.032*t-.024*sin(pi*t);cy=knot.y+s*.037*t;cz=knot.z-.13*t
  width=.007+.028*sin(pi*t)**.75
  for a2 in range(7):
   u2=a2/6*2-1;vs.append((cx-.009*cos(u2*pi)*sin(pi*t),cy+u2*width,cz+.011*u2*sin(pi*t)));uv.append((a2/6,t));w.append(t)
 for j in range(17):
  for k in range(6):
   q=j*7+k;fs.append((q,q+1,q+8,q+7))
 add(name,BAND,vs,fs,uv,w,'BandTip')
# Belt around the full torso.
ring=[]
for z in [.94,.99]:
 for i in range(73):
  a=i/72*2*pi;ring.append((.250*cos(a),.179*sin(a),z))
faces=[(i,i+1,i+74,i+73) for i in range(72)]
add('Pelvis',LEATHER,ring,faces,[(i%73/72*3,i//73) for i in range(len(ring))])
# Brass buckle with actual open frame and tongue.
for A,B in [((-.050,.187,.938),(.050,.187,.938)),((.050,.187,.938),(.050,.187,.991)),((.050,.187,.991),(-.050,.187,.991)),((-.050,.187,.991),(-.050,.187,.938))]:
 tube('Pelvis',BRASS,A,B,.008,n=12)
tube('Pelvis',BRASS,(-.042,.193,.965),(.034,.193,.965),.005,n=10)
# Four metal bells: actual hollow lathed bodies, separate clapper, straps.
for i,x in enumerate([-.194,-.068,.068,.194]):
 y=.173*sqrt(max(.0,1-(x/.270)**2))+.047;z=.953
 name=joint('Bell'+str(i),(x,y,z-.028),'Pelvis')
 # strap fastened at belt; loop ring and hardware on physical pendulum
 curve('Pelvis',LEATHER,[(x,y-.021,z+.014),(x,y+.005,z-.005),(x,y+.009,z-.049)],.014,12)
 ell('Pelvis',BRASS,(x,y+.015,z-.010),(.009,.004,.009),16,10)
 # copper ring connects strap to cowbell.
 pts=[(x+.017*cos(a*2*pi/32),y+.016,z-.036+.019*sin(a*2*pi/32)) for a in range(33)]
 curve(name,BRASS,pts,.0045,10)
 # bell profile has inner wall and flared lip, sculpted elliptical opening.
 zt=z-.057;zi=zt-.116;centers=[];vr=[];rr=[]
 profile=[(0,.014),(-.008,.026),(-.023,.033),(-.065,.047),(-.112,.061),(-.119,.061),(-.121,.055),(-.115,.052),(-.069,.041),(-.026,.026),(-.010,.018)]
 for zz,r in profile:centers.append((x,y+.017,zt+zz));vr.append(r);rr.append(r*.80)
 rings(name,BRASS,centers,vr,rr,n=36,cap=False)
 ell(name,BRASSD,(x,y+.017,zt-.006),(.018,.014,.006),22,10)
 # clapper hangs beneath the hollow mouth and can be seen in side/low views.
 n2=joint('Clapper'+str(i),(x,y+.017,zt-.006),name)
 tube(n2,BRASSD,(x,y+.017,zt-.012),(x,y+.017,zt-.096),.006,n=12)
 ell(n2,BRASSD,(x,y+.017,zt-.106),(.015,.014,.019),18,10)
# Head: soft backing and body neck. Mask itself is actual shell with holes.
ell('Head',TEAM,(0,-.053,1.66),(.157,.129,.190),40,24)
ell('Head',TEAM,(0,-.017,1.51),(.110,.10,.12),28,16)
# Face inside the mask. Only eyes/skin around eyes and a dark mouth show.
ell('Head',SKIN,(0,.075,1.661),(.134,.066,.147),32,20)
for s in [-1,1]:
 x=s*.066;z=1.697; y=.117
 ell('Head',BLACK,(x,y-.002,z),(.052,.031,.034),28,14)
 ell('Head',WHITE,(x,y+.004,z),(.043,.032,.028),32,16)
 ell('Head',IRIS,(x-s*.005,y+.034,z-.001),(.025,.007,.025),28,16)
 ell('Head',PUPIL,(x-s*.005,y+.040,z-.001),(.012,.005,.015),24,14)
 ell('Head',WHITE,(x-s*.005+.007,y+.043,z+.010),(.0045,.0025,.005),16,8)
ell('Head',BLACK,(0,.142,1.554),(.067,.018,.024),28,14)
# Hood wraps around back, leaving face unobscured. Side/upper wool layers.
# Full rear ring excludes the face sector (front +Y).
for z,rx,ry,k,L,n in [(1.575,.163,.123,TEAM,.115,28),(1.653,.173,.147,GREEN,.125,31),(1.732,.180,.150,GOLD,.12,33),(1.804,.160,.140,TEAM,.10,35)]:
 fringe_ring('Head',k,(0,-.026,z),rx,ry,L,n,start=pi-.12,end=2*pi+.10,radial=.027,width=.013)
 # side strips down from temples, not across the actual aperture.
 for s in [-1,1]:
  for j in range(5):
   q=j/4;root=(s*(.146+.022*q),.026+.025*sin(q*pi),z+random.uniform(-.015,.013));tip=(root[0]+s*.013,root[1]-.010,root[2]-L*.86)
   yarn('Head',k,root,tip,.014)
# Forehead fringe follows face oval without blocking eyes.
for row,(k,z,rr,L) in enumerate([(TEAM,1.885,.166,.103),(GOLD,1.838,.161,.093)]):
 for i in range(22):
  t=i/21;a=-pi*.04+(pi*1.08)*t
  x=rr*cos(a);yy=.052+.079*sin(a);zz=z-.037*abs(cos(a))
  yarn('Head',k,(x,yy,zz),(x*1.04,yy+.012,zz-L*random.uniform(.84,1.10)),.0125)
# Drooped textile cap, one soft cap flowing backwards, not horns.
path=[Vector(v) for v in [(0,-.020,1.775),(0,-.035,1.850),(.054,-.057,1.914),(.146,-.098,1.934),(.214,-.132,1.905),(.248,-.146,1.845),(.256,-.149,1.779)]]
rad=[.153,.146,.119,.094,.069,.048,.025]
rings('Head',TEAM,path,[r*.83 for r in rad],n=40)
# Overlapping fringe rings follow the curved cloth bag, including crown and
# underside. Roots lie at the cap's actual outer surface.
for j in range(len(path)-1):
 for step in (0.0,.48):
  c=path[j].lerp(path[j+1],step);r=rad[j]*(1-step)+rad[j+1]*step
  aa=(path[j+1]-path[j]).normalized();u=Vector((1,0,0));v=aa.cross(u).normalized();u=v.cross(aa).normalized()
  k=[TEAM,GOLD,TEAM,GREEN,TEAM,GOLD][j];N=max(13,round(2*pi*r/.023))
  for i in range(N):
   a=(i+random.random()*.4)*2*pi/N;rr=(u*cos(a)+v*sin(a)).normalized()
   root=c+rr*(r+.006);dest=root+rr*.030+aa*.090+Vector((0,0,-.016*random.uniform(.75,1.15)))
   yarn('Head',k,root,dest,.014)
tip=path[-1];tag=joint('HatTassel',tuple(tip),'Head')
ell(tag,TEAM,tip,(.032,.034,.035),24,12)
for i in range(14):
 a=2*pi*i/14;root=tip+Vector((.018*cos(a),.018*sin(a),-.015));dest=tip+Vector((.039*cos(a),.039*sin(a),-.105*random.uniform(.85,1.12)))
 yarn(tag,TEAM,root,dest,.011)
# Build batched meshes and assign material/UV/vertex weights.
def flush():
 for (g,k,tag),(vs,fs,uv,w) in batches.items():
  name=(tag+'_' if tag else 'Mesh_')+g+'_'+k
  me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
  me.materials.append(materials[k]);obj=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(obj);obj.parent=nodes[g]
  uvlay=me.uv_layers.new(name='UVMap')
  for l in me.loops:uvlay.data[l.index].uv=uv[l.vertex_index]
  if tag in ('Fringe','BandTip'):
   flex_uv=me.uv_layers.new(name='FlexUV')
   for l in me.loops:flex_uv.data[l.index].uv=(w[l.vertex_index],.5)
  for f in me.polygons:f.use_smooth=True
flush()
# Smooth closed mask surface: elliptic outline with chin taper, sculpted
# nose integrated into the face surface. Cut true openings using booleans.
head=origins['Head'];vs=[];fs=[];uv=[];R=48;N=112
def maskpoint(r,a):
 x=.151*r*cos(a); zz=.192*r*sin(a)
 x*=1-.27*max(0.,-sin(a))*r
 z=1.665+zz
 # broad convex forehead/cheeks, narrow strongly projecting nose ridge.
 y=.077+.105*sqrt(max(0.,1-r*r))+.024*max(0.,sin(a))*r
 nz=(zz+.012)/.090; width=.030-.010*max(0.,-zz/.13); width=max(.015,width)
 t=max(0.,min(1.,(.080-zz)/.190))
 envelope=sin(pi*t)**.55*(.31+.69*t)
 nose=.255*envelope*math.exp(-((x/(.038*(1-t)+.012*t))**2)*1.25)
 nose+=.062*math.exp(-((x/.018)**2+((zz+.065)/.038)**2)*1.5)
 y+=nose+.009*cos(x/.151*pi)*cos(zz/.192*pi)
 return (x,y,z)
# avoid collapsed center: tiny ring then fan cap
for j in range(R+1):
 r=max(.0004,j/R)
 for i in range(N):
  a=i/N*2*pi;v=maskpoint(r,a);vs.append(tuple(Vector(v)-head));uv.append((.5+v[0]/.34,.5+(v[2]-1.665)/.415))
for j in range(R):
 for i in range(N):
  a=j*N+i;b=j*N+(i+1)%N;fs.append((a,a+N,b+N,b))
fs.append(tuple(reversed(range(N))))
me=bpy.data.meshes.new('TinMask');me.from_pydata(vs,[],fs);me.update();me.materials.append(materials[MASK])
obj=bpy.data.objects.new('TeamMask',me);bpy.context.collection.objects.link(obj);obj.parent=nodes['Head']
u=me.uv_layers.new(name='UVMap')
for q in me.loops:u.data[q.index].uv=uv[q.vertex_index]
for p in me.polygons:p.use_smooth=True
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
mod=obj.modifiers.new('Tin shell thickness','SOLIDIFY');mod.thickness=.006;mod.offset=-.45;bpy.ops.object.modifier_apply(modifier=mod.name)
# Cutter axes extend fore-aft through shell, leaving true eye/mouth apertures.
def hole(c,scale,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=c);cut=bpy.context.object;cut.scale=scale;cut.rotation_euler.y=rot
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 bpy.context.view_layer.objects.active=obj
 mod=obj.modifiers.new('Cut aperture','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cut
 bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cut,do_unlink=True)
for s in [-1,1]:hole((s*.068,.152,1.700),(.046,.27,.025),-s*.30)
hole((0,.161,1.548),(.060,.22,.014),.04)
bpy.context.view_layer.objects.active=obj
mod=obj.modifiers.new('Rounded metal rim','BEVEL');mod.width=.0022;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.60
try:bpy.ops.object.modifier_apply(modifier=mod.name)
except:pass
# Recalculate mask normals so glTF reflects light correctly.
import bmesh
bm=bmesh.new();bm.from_mesh(obj.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(obj.data);bm.free()
for p in obj.data.polygons:p.use_smooth=True
# Rivets near temples, distinct from eyes.
batches.clear()
for s in [-1,1]:ell('Head',BRASS,(s*.137,.113,1.666),(.014,.007,.014),18,10)
flush()
# Correct normals on all closed surfaces (loft orientations are consistent
# but some mirrored paths may invert). Smooth shading remains intact.
for o in bpy.data.objects:
 if o.type=='MESH':
  bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
# Export PBR named materials with known tint + direct normal map; set
# base RGB to color. Godot applies the separate microtexture albedo maps.
for m in materials.values():
 p=m.node_tree.nodes.get('Principled BSDF')
 for link in list(p.inputs['Base Color'].links):m.node_tree.links.remove(link)
 p.inputs['Base Color'].default_value=m.diffuse_color
nodes['Head'].scale=(1.07,1.07,1.07)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/Careto-de-Podence.blend')
bpy.ops.export_scene.gltf(filepath='/tmp/careto.glb',export_format='GLB',export_apply=True,export_yup=True,export_materials='EXPORT',export_vertex_color='NONE')
tris=sum(len(p.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for p in o.data.polygons)
print('CARETO GEOMETRY',tris,'triangles',len([o for o in bpy.data.objects if o.type=='MESH']),'mesh batches')
