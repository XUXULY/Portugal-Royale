"""DockBit Games — original Besteiro, Blender 4.3.2. +Y front, metres."""
import bpy, math, random, os
from pathlib import Path
from mathutils import Vector, Quaternion
from math import sin,cos,pi,sqrt
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'unity/Assets/DockBit/Models/besteiro'
DOC=ROOT/'docs/experiments/besteiro'
OUT.mkdir(parents=True,exist_ok=True); DOC.mkdir(parents=True,exist_ok=True)
random.seed(26)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def lin(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
def color(h):return tuple(lin(int(h[i:i+2],16)/255) for i in (0,2,4))+(1,)
M={}
def mat(k,h,rough=.65,metal=0,tex=None):
 m=bpy.data.materials.new(k);m.use_nodes=True;m.diffuse_color=color(h)
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=color(h);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
 if tex:
  im=m.node_tree.nodes.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(ROOT/'godot/assets/careto'/f'{tex}-normal.png'),check_existing=True);im.image.colorspace_settings.name='Non-Color'
  n=m.node_tree.nodes.new('ShaderNodeNormalMap');n.inputs['Strength'].default_value={'band':.46,'tin':.13,'leather':.30,'wood':.32,'wool':.38}.get(tex,.25);m.node_tree.links.new(im.outputs['Color'],n.inputs['Color']);m.node_tree.links.new(n.outputs['Normal'],p.inputs['Normal'])
 m.use_backface_culling=False;M[k]=m;return k
TEAM=mat('BesteiroTeamTextile','204d9c',.91,0,'band')
TRIM=mat('WovenGoldTrim','d9b477',.81,0,'wool')
LINEN=mat('UnbleachedLinen','d9c7a6',.93,0,'band')
LEATHER=mat('ChestnutLeather','65412c',.71,0,'leather')
DARK=mat('DarkLeather','352519',.8,0,'leather')
BOOT=mat('BootLeather','855330',.69,0,'leather')
PANTS=mat('BrownWool','574336',.96,0,'band')
SOLE=mat('BootSoles','32261d',.87)
STEEL=mat('ForgedIron','88909b',.36,.78,'tin')
EDGE=mat('BrightSteel','aeb6bd',.29,.87,'tin')
BRASS=mat('AgedBrass','b28c56',.46,.65,'tin')
WOOD=mat('Walnut','89512e',.67,0,'wood')
STRING=mat('Hemp','d6ac6c',.93)
SKIN=mat('WarmSkin','d29a70',.65)
p=M[SKIN].node_tree.nodes.get('Principled BSDF');p.inputs['Subsurface Weight'].default_value=.065
LIP=mat('Lips','ad634e',.72)
INNER=mat('InnerEar','ab6b54',.78)
HAIR=mat('DarkHair','362219',.48)
HIGHLIGHT=mat('HairStrands','513421',.63)
BLACK=mat('PupilAndMouth','241811',.46)
WHITE=mat('EyeWhite','f3e7d4',.43)
IRIS=mat('HazelIris','7a4c26',.36)
GLOSS=mat('EyeGlint','fff2e4',.16)
FLETCH=mat('Feather','d5ba7b',.82)
nodes={};orig={};batches={}
def joint(name,p,parent=None):
 o=bpy.data.objects.new(name,None);bpy.context.collection.objects.link(o);o.empty_display_size=.035;orig[name]=Vector(p);nodes[name]=o
 if parent:o.parent=nodes[parent];o.location=orig[name]-orig[parent]
 else:o.location=p
 o.rotation_mode='QUATERNION'
 return name
joint('Besteiro',(0,0,0))
joint('Pelvis',(0,0,.98),'Besteiro');joint('Chest',(0,0,1.14),'Pelvis');joint('Head',(0,0,1.63),'Chest')
for side,s in [('R',1),('L',-1)]:
 joint(side+'Hip',(s*.125,0,.98),'Pelvis');joint(side+'Knee',(s*.15,.025,.59),side+'Hip');joint(side+'Ankle',(s*.17,0,.19),side+'Knee')
# Cross-body weapon at waist/chest. Rig arms parent to chest, wrist anchors at stock.
for side,s in [('R',1),('L',-1)]:
 joint(side+'Shoulder',(s*.235,0,1.49),'Chest')
 joint(side+'Elbow',(s*.31,.07,1.25),'Chest')
 joint(side+'Hand',((.08 if s==1 else -.25),(.30 if s==1 else .37),(1.22 if s==1 else 1.15)),'Chest')
joint('Crossbow',(0,.30,1.25),'Chest');joint('Bolt',(0,.30,1.25),'Crossbow')
def add(g,k,vs,fs,uv=None):
 b=batches.setdefault((g,k),[[],[],[]]);idx=len(b[0]);b[0]+=[tuple(Vector(v)-orig[g]) for v in vs];b[1]+=[tuple(idx+i for i in f) for f in fs];b[2]+=uv if uv else [(0,0)]*len(vs)
def loft(g,k,centers,rx,ry=None,n=40,cap=True,fold=0,rep=1,axis=None):
 cs=list(map(Vector,centers));ry=list(rx if ry is None else ry);rx=list(rx)
 # Smooth spline interpolation avoids angular longitudinal silhouette.
 if len(cs)>2:
  def interp(seq,j,t):
   a=seq[max(0,j-1)];b=seq[j];c=seq[j+1];d=seq[min(len(seq)-1,j+2)]
   return .5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
  ts=[(j,k/3) for j in range(len(cs)-1) for k in range(3)]+[(len(cs)-2,1)]
  cs,rx,ry=[[interp(seq,j,t) for j,t in ts] for seq in (cs,rx,ry)]
 vs=[];fs=[];uv=[];N=len(cs)
 for j,(c,a,b) in enumerate(zip(cs,rx,ry)):
  d=Vector(axis).normalized() if axis else (cs[min(j+1,N-1)]-cs[max(0,j-1)]).normalized();ref=Vector((0,1,0))
  if abs(d.dot(ref))>.92:ref=Vector((1,0,0))
  u=ref.cross(d).normalized();v=d.cross(u)
  for i in range(n+1):
   t=2*pi*i/n;w=1+fold*(sin(5*t+j*.28)+.5*sin(9*t-j*.2))
   vs.append(c+w*(u*(max(.001,a)*cos(t))+v*(max(.001,b)*sin(t))));uv.append((i/n*rep,j/max(1,N-1)*rep))
 for j in range(N-1):
  for i in range(n):
   a=j*(n+1)+i;fs.append((a,a+1,a+n+2,a+n+1))
 if cap:fs.extend([tuple(reversed(range(n))),tuple((N-1)*(n+1)+i for i in range(n))])
 add(g,k,vs,fs,uv)
def ell(g,k,c,r,n=32,m=20):
 c=Vector(c);vs=[];uv=[];fs=[]
 for j in range(m+1):
  t=pi*j/m
  for i in range(n+1):
   a=2*pi*i/n;vs.append(c+Vector((r[0]*sin(t)*cos(a),r[1]*sin(t)*sin(a),r[2]*cos(t))));uv.append((i/n,j/m))
 for j in range(m):
  for i in range(n):
   a=j*(n+1)+i;fs.append((a,a+n+1,a+n+2,a+1))
 add(g,k,vs,fs,uv)
def tube(g,k,a,b,r1,r2=None,n=16):loft(g,k,[a,b],[r1,r2 if r2 is not None else r1],n=n)
def curve(g,k,pts,r=.006,n=10):loft(g,k,pts,[r]*len(pts),n=n)
def pol(g,k,pts,thick=.008):
 # extruded outline in X/Z plane with y specified in vertices
 vs=[Vector(p) for p in pts];N=len(vs);vs+= [p+Vector((0,-thick,0)) for p in vs]
 fs=[tuple(range(N)),tuple(reversed(range(N,N*2)))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
 add(g,k,vs,fs,[(p.x*2,p.z*2) for p in vs])
def box(g,k,c,scale):
 x,y,z=c;a,b,d=[v/2 for v in scale];vs=[(x+i*a,y+j*b,z+l*d) for i,j,l in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 add(g,k,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],[(0,0),(1,0),(1,1),(0,1)]*2)
def ring(g,k,x,y,z,rx,ry,r=.006):
 curve(g,k,[(x+rx*cos(i*2*pi/64),y+ry*sin(i*2*pi/64),z) for i in range(65)],r)
def stitch(g,pts,k=TRIM,r=.0026):
 for i in range(0,len(pts)-1,2):tube(g,k,pts[i],pts[i+1],r,n=6)
# torso, underlayer and padded armoured torso
loft('Chest',LINEN,[(0,0,1.1),(0,0,1.19),(0,-.005,1.33),(0,0,1.48),(0,0,1.54)],[.175,.19,.207,.219,.119],[.118,.133,.140,.124,.090],fold=.018)
loft('Chest',LEATHER,[(0,0,1.115),(0,0,1.16),(0,0,1.30),(0,0,1.44),(0,0,1.55)],[.185,.202,.230,.240,.146],[.141,.151,.162,.151,.108],fold=.008)
# edge stitches following the chest armour contour.
for side in [-1,1]:
 pts=[(side*(.161+.054*sin(pi*i/48)),.052+.040*sin(pi*i/48),1.145+.37*i/48) for i in range(49)]
 stitch('Chest',pts,TRIM,.0022)
for z in [1.145,1.165]:
 pts=[(.18*cos(a),.154*sin(a),z) for a in [pi*i/42 for i in range(43)]]
 stitch('Chest',pts,TRIM,.0020)
# neck and collar
loft('Chest',SKIN,[(0,0,1.49),(0,0,1.57),(0,0,1.68)],[.092,.082,.080],[.081,.078,.073])
loft('Chest',LINEN,[(0,0,1.515),(0,0,1.535),(0,0,1.56)],[.123,.110,.102],[.107,.099,.085],fold=.04)
ring('Chest',DARK,0,0,1.128,.187,.144,.007)
for x,z in [(-.038,1.40),(.042,1.40),(.0,1.45),(0,1.35)]:ell('Chest',EDGE,(x,.155,z),(.018,.014,.018),20,12)
# leather strap from rear shoulder across front breast to waist
strap=[(-.182,.096,1.52),(-.135,.145,1.47),(-.077,.163,1.40),(-.010,.166,1.325),(.063,.155,1.245),(.112,.14,1.16)]
def flat_ribbon(g,k,path,w,thick=.012):
 path=list(map(Vector,path));vs=[];uv=[];fs=[]
 for i,p in enumerate(path):
  d=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized();u=d.cross(Vector((0,1,0))).normalized()
  for a,b in [(-1,0),(1,0),(-1,-1),(1,-1)]:vs.append(p+u*w*.5*a+Vector((0,b*thick,0)));uv.append(((a+1)*.5,i/max(1,len(path)-1)))
 for j in range(len(path)-1):
  i=j*4;fs += [(i,i+4,i+5,i+1),(i+2,i+3,i+7,i+6),(i,i+2,i+6,i+4),(i+1,i+5,i+7,i+3)]
 add(g,k,vs,fs,uv)
flat_ribbon('Chest',DARK,strap,.075)
for s in [-1,1]:curve('Chest',TRIM,[(x+s*.027,y+.004,z) for x,y,z in strap],.003)
# rotated strap buckle
def buckle(g,c,w,h,k=BRASS,rot=0):
 x,y,z=c;pts=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2),(-w/2,-h/2)]
 q=[(x+a*cos(rot)-b*sin(rot),y,z+a*sin(rot)+b*cos(rot)) for a,b in pts];curve(g,k,q,.007,12);tube(g,k,(x-w*.25,y+.003,z),(x+w*.15,y+.003,z),.004)
buckle('Chest',(-.066,.182,1.39),.063,.078,rot=-.58)
# skirt, waist, two overlapping front & rear flared panels with slit
loft('Pelvis',TEAM,[(0,0,.96),(0,0,1.02),(0,0,1.12)],[.209,.207,.185],[.15,.146,.139],fold=.027)
def skirt(g,a0,a1):
 vs=[];fs=[];uv=[];N=58;J=12
 for j in range(J+1):
  t=j/J;z=1.064-.295*t;rx=.224+.110*t;ry=.173+.090*t
  for i in range(N+1):
   a=a0+(a1-a0)*i/N;f=1+.025*sin(8*a+2*t)+.014*cos(17*a)
   lift=.065*t**2*max(0,1-min(i,N-i)/6)
   vs.append((rx*f*cos(a),ry*f*sin(a),z+lift));uv.append((i/N*1.6,t))
 for j in range(J):
  for i in range(N):
   a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1))
 add(g,TEAM,vs,fs,uv)
 curve(g,TRIM,vs[-N-1:],.003);stitch(g,[(x*1.005,y*1.006,z+.008) for x,y,z in vs[-N-1:]],TRIM,.0019)
 for i in [0,N]:curve(g,TRIM,[vs[j*(N+1)+i] for j in range(J+1)],.0035)
skirt('LHip',pi/2+.025,3*pi/2-.02);skirt('RHip',3*pi/2+.02,5*pi/2-.025)
# belt
loft('Pelvis',DARK,[(0,0,1.077),(0,0,1.115),(0,0,1.145)],[.197,.198,.192],[.151,.153,.15])
ring('Pelvis',LEATHER,0,0,1.08,.195,.152,.004);ring('Pelvis',LEATHER,0,0,1.143,.192,.15,.004)
buckle('Pelvis',(0,.165,1.11),.093,.055);flat_ribbon('Pelvis',DARK,[(.05,.156,1.1),(.083,.175,1.01),(.091,.184,.95)],.042)
# hip pouch with flap
ell('Pelvis',DARK,(.203,.107,1.005),(.073,.064,.108))
ell('Pelvis',LEATHER,(.206,.148,1.06),(.075,.026,.059))
ell('Pelvis',BRASS,(.205,.178,1.041),(.009,.005,.009))
# legs with folded trousers, cuffs, bevelled shoes
for side,s in [('R',1),('L',-1)]:
 h=orig[side+'Hip'];k=orig[side+'Knee'];a=orig[side+'Ankle']
 loft(side+'Hip',PANTS,[h,h.lerp(k,.19),h.lerp(k,.43),h.lerp(k,.69),k+(k-h).normalized()*.030],[.100,.108,.103,.091,.073],[.105,.115,.107,.095,.082],fold=.038)
 loft(side+'Knee',PANTS,[k-(a-k).normalized()*.024,k.lerp(a,.25),k.lerp(a,.52),k.lerp(a,.77),a],[.090,.080,.067,.058,.054],fold=.035)
 loft(side+'Knee',BOOT,[k.lerp(a,.21),k.lerp(a,.37),k.lerp(a,.63),k.lerp(a,.8),a],[.103,.096,.088,.083,.082],fold=.022)
 loft(side+'Knee',BOOT,[k.lerp(a,.12),k.lerp(a,.16),k.lerp(a,.28),k.lerp(a,.31)],[.113,.119,.113,.108],fold=.008)
 for t in [.15,.3]:
  q=k.lerp(a,t);ring(side+'Knee',DARK,q.x,q.y,q.z,.110,.110,.003)
 x=a.x;ys=a.y
 # actual foot shape horizontal rings with forward toe
 loft(side+'Ankle',BOOT,[(x,ys+.074,.035),(x,ys+.081,.060),(x,ys+.084,.095),(x,ys+.065,.132),(x,ys+.022,.174),(x,ys,.23)],[.083,.097,.096,.088,.080,.079],[.147,.162,.161,.135,.096,.080],fold=.007,axis=(0,0,1))
 loft(side+'Ankle',SOLE,[(x,ys+.078,.012),(x,ys+.079,.033),(x,ys+.079,.047)],[.093,.100,.098],[.161,.167,.165],axis=(0,0,1))
 ring(side+'Ankle',DARK,x,ys+.079,.045,.099,.165,.003)
 # crease lines and seam
 for z,y in []:
  curve(side+'Ankle',DARK,[(x-.068,y-.015,z),(x-.027,y+.009,z+.004),(x+.027,y+.009,z+.004),(x+.068,y-.015,z)],.0025)
# pose arms as matched two-hand hold, with accurate cloth rings and curled fingers
for side,s in [('R',1),('L',-1)]:
 S=orig[side+'Shoulder'];E=orig[side+'Elbow'];H=orig[side+'Hand']
 def sleeve(g,a,b,radii):loft(g,LINEN,[a,a.lerp(b,.18),a.lerp(b,.40),a.lerp(b,.67),a.lerp(b,.88),b],radii,fold=.042,rep=1)
 sleeve(side+'Shoulder',S,E,[.087,.101,.102,.094,.084,.077])
 sleeve(side+'Elbow',E,H,[.076,.086,.085,.072,.062,.060])
 # broad blue shoulder pauldron in flexible wool with gold trim
 tip=S.lerp(E,.61);ell(side+'Shoulder',TEAM,S+Vector((s*.005,0,-.015)),(.112,.111,.075),32,18);loft(side+'Shoulder',TEAM,[S-Vector((0,0,.01)),S.lerp(E,.16),S.lerp(E,.36),tip],[.098,.124,.121,.110],[.095,.120,.115,.108],fold=.016)
 d=(tip-S).normalized();u=Vector((0,1,0)).cross(d).normalized();v=d.cross(u)
 curve(side+'Shoulder',TRIM,[tip+(u*cos(i*2*pi/48)*.111+v*sin(i*2*pi/48)*.109) for i in range(49)],.008)
 # cuff cut before wrist, skin hand, four rounded articulated digits
 p=H.lerp(E,.11);loft(side+'Elbow',LINEN,[p.lerp(E,.10),p,H],[.066,.064,.057],fold=.012)
 ell(side+'Hand',SKIN,H+Vector((0,.027,-.004)),(.062,.066,.049))
 for i in range(4):
  x=H.x+(i-1.5)*.026;z=H.z-.008+(.006 if i in (1,2) else 0)
  loft(side+'Hand',SKIN,[(x,H.y+.048,z+.012),(x,H.y+.075,z-.012),(x,H.y+.079,z-.037),(x,H.y+.053,z-.043)],[.014,.016,.014,.011],n=16)
 ell(side+'Hand',SKIN,H+Vector((s*.052,.048,.025)),(.024,.045,.024))
# head: shaped facial ring mesh, eye hollow, cheeks, chin, brow ridge
g='Head';zc=1.77
levels=[(1.598,.045,.057,.006),(1.614,.076,.085,.014),(1.643,.103,.106,.012),(1.68,.114,.111,.008),(1.72,.124,.111,.001),(1.75,.128,.112,-.001),(1.78,.124,.111,-.004),(1.811,.124,.113,-.008),(1.846,.117,.112,-.013),(1.88,.096,.098,-.017),(1.914,.051,.056,-.017),(1.922,.012,.014,-.015)]
vs=[];fs=[];uv=[];N=64
for j,(z,rx,ry,cy) in enumerate(levels):
 for i in range(N+1):
  a=2*pi*i/N;x=rx*cos(a);y=cy+ry*sin(a)
  if sin(a)>0:
   eye=math.exp(-((abs(x)-.057)/.035)**2-((z-1.782)/.025)**2)
   cheek=math.exp(-((abs(x)-.076)/.038)**2-((z-1.718)/.036)**2)
   y+=(-.021*eye+.014*cheek)*sin(a)**2
  vs.append((x,y,z));uv.append((i/N,j/(len(levels)-1)))
for j in range(len(levels)-1):
 for i in range(N):a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1))
fs += [tuple(reversed(range(N))),tuple((len(levels)-1)*(N+1)+i for i in range(N))]
add(g,SKIN,vs,fs,uv)
# nose loft, subtle cheek/eye sockets
loft(g,SKIN,[(0,.091,1.702),(0,.121,1.713),(0,.150,1.735),(0,.132,1.756),(0,.106,1.79)],[.026,.036,.034,.023,.014],[.014,.020,.023,.015,.010],n=32)
for s in [-1,1]:
 ell(g,SKIN,(s*.025,.134,1.721),(.020,.022,.015))
 ell(g,INNER,(s*.026,.151,1.715),(.008,.003,.004),16,10)
 # expressive eye, whites mostly tucked into almond eyelid
 x=s*.059;y=.097;z=1.779
 ell(g,WHITE,(x,y+.002,z),(.035,.023,.016),36,20)
 ell(g,IRIS,(x+s*.002,y+.024,z-.002),(.0145,.005,.013),28,16)
 ell(g,BLACK,(x+s*.002,y+.029,z-.002),(.0075,.0025,.008),20,12)
 ell(g,GLOSS,(x-.004,y+.031,z+.006),(.003,.001,.003),12,8)
 upper=[(x-.036,y-.003,z),(x-.024,y+.017,z+.012),(x,y+.023,z+.015),(x+.024,y+.016,z+.012),(x+.036,y-.003,z)]
 lower=[(x-.036,y-.003,z),(x-.023,y+.017,z-.010),(x,y+.021,z-.014),(x+.023,y+.017,z-.010),(x+.036,y-.003,z)]
 curve(g,SKIN,upper,.0045);curve(g,SKIN,lower,.0035)
 # brow and furrow 
 loft(g,HAIR,[(s*.024,.111,1.814),(s*.047,.119,1.826),(s*.075,.112,1.826),(s*.10,.086,1.815)],[.008,.011,.010,.003],n=12)
 ell(g,SKIN,(s*.125,-.002,1.748),(.026,.037,.048))
 ell(g,INNER,(s*.144,.006,1.752),(.009,.024,.032))
 curve(g,SKIN,[(s*.143,.024,1.723),(s*.149,.029,1.75),(s*.149,.017,1.778),(s*.136,-.012,1.78)],.006)
# lip, subtle confident smile and iconic curled moustache
ell(g,LIP,(0,.095,1.674),(.042,.012,.010),28,12)
curve(g,BLACK,[(-.048,.106,1.689),(-.024,.112,1.683),(0,.114,1.682),(.024,.112,1.685),(.048,.106,1.693)],.003)
for s in [-1,1]:
 pts=[(0,.132,1.704),(s*.022,.136,1.709),(s*.045,.125,1.694),(s*.069,.104,1.693),(s*.085,.084,1.704),(s*.084,.080,1.716)]
 loft(g,HAIR,pts,[.009,.015,.013,.010,.007,.002],n=20)
 for q in range(1):
  curve(g,HIGHLIGHT,[(x,y+.008,z+.003*q) for x,y,z in pts[1:-1]],.0012,n=6)
# carved clumps of dark wavy hair, exposed sides/back
ell(g,HAIR,(0,-.058,1.796),(.127,.087,.100))
for s in [-1,1]:
 for j in range(5):
  x=s*(.103+.016*sin(j*.7));z=1.805-j*.022
  loft(g,HAIR,[(x,-.06,z+.035),(x+s*.023,-.026,z+.01),(x+s*.024,-.010,z-.012),(x+s*.008,-.024,z-.03)],[.019,.025,.024,.009],[.025,.027,.025,.01],n=18)
 for j in range(3):
  x=s*(.055+j*.027);loft(g,HAIR,[(x,.080,1.875),(x+s*.018,.108,1.846),(x+s*.023,.094,1.827)],[.019,.022,.009],n=18)
for j in range(8):
 x=(j-3.5)*.029;loft(g,HAIR,[(x,-.08,1.79),(x,-.13,1.73),(x+.012,-.11,1.682)],[.027,.028,.010],n=18)
# iron kettle helmet, wide curved brim, inlaid blue band. Keep eyes visible.
helmet_before={k:len(v[0]) for k,v in batches.items()}
loft(g,STEEL,[(0,-.009,1.852),(0,-.01,1.885),(0,-.014,1.93),(0,-.018,1.978),(0,-.02,2.01),(0,-.02,2.027)],[.135,.140,.127,.098,.057,.003],[.130,.132,.122,.092,.057,.003],n=64)
loft(g,TEAM,[(0,-.009,1.853),(0,-.01,1.875),(0,-.012,1.898)],[.146,.146,.142],[.135,.136,.132],n=64)
ring(g,EDGE,0,-.009,1.852,.146,.135,.0035);ring(g,EDGE,0,-.012,1.899,.142,.132,.003)
loft(g,STEEL,[(0,0,1.805),(0,0,1.81),(0,-.005,1.83),(0,-.010,1.855)],[.204,.205,.178,.139],[.184,.185,.158,.132],n=64,cap=False)
ring(g,EDGE,0,0,1.807,.204,.184,.006)
for i in range(10):
 a=i*2*pi/10;ell(g,BRASS,(.147*cos(a),-.01+.137*sin(a),1.868),(.007,.007,.007),12,8)
for key,b in batches.items():
 if key[0]=='Head' and key[1] in (STEEL,TEAM,EDGE,BRASS):
  for i in range(helmet_before.get(key,0),len(b[0])):
   x,y,z=b[0][i];b[0][i]=(x,y,z+.052)
# quiver behind left shoulder, hollow rolled leather rim and 4 fletched bolts
flat_ribbon('Chest',DARK,[(-.16,-.095,1.53),(-.10,-.155,1.47),(-.02,-.167,1.37),(.06,-.151,1.25),(.13,-.14,1.16)],.069)
q0=Vector((.12,-.205,1.16));q1=Vector((.27,-.245,1.59));loft('Chest',DARK,[q0,q0.lerp(q1,.1),q1],[.064,.074,.080],n=32)
loft('Chest',LEATHER,[q1.lerp(q0,.08),q1,q1+(q1-q0).normalized()*.018],[.083,.085,.082],n=32,cap=False)
for i in range(4):
 x=.21+i*.032; y=-.226+(i%2)*.028;b=Vector((x,y,1.52));t=Vector((x+.05,y-.013,1.77+(i%2)*.04));tube('Chest',WOOD,b,t,.005)
 for j in range(3):
  a=j*2*pi/3;d=Vector((cos(a),sin(a),0))*.027
  add('Chest',FLETCH,[t-Vector((0,0,.03)),t-Vector((0,0,.045))+d,t-Vector((0,0,.12))+d,t-Vector((0,0,.14))],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)])
# stylized crossbow, diagonally oriented. Coordinates in local prop frame then baked to mesh.
C=orig['Crossbow'];D=Vector((-.94,.28,-.20)).normalized();U=Vector((0,0,1));V=D.cross(U).normalized();U=V.cross(D).normalized()
def P(a,b=0,c=0):return C+D*a+V*b+U*c
g='Crossbow'
loft(g,WOOD,[P(-.35,0,-.035),P(-.27,0,-.031),P(-.09,0,0),P(.19),P(.40)],[.031,.040,.038,.030,.024],[.054,.058,.050,.038,.027],n=24)
for s in [-1,1]:
 curve(g,DARK,[P(-.32,s*.029,-.006),P(-.10,s*.032,.015),P(.16,s*.024,.02),P(.37,s*.021,.015)],.0035)
 curve(g,STEEL,[P(-.09,s*.012,.044),P(.13,s*.01,.039),P(.38,s*.01,.030)],.004)
 # curved steel bow limbs, tips sweep backward
 pts=[P(.32,0,-.012),P(.35,s*.09,-.019),P(.33,s*.18,-.011),P(.25,s*.26,.004),P(.15,s*.31,.027),P(.11,s*.32,.042)]
 loft(g,EDGE,pts,[.022,.023,.02,.018,.012,.008],[.013,.014,.013,.010,.009,.006],n=18)
 ell(g,BRASS,pts[-1],(.011,.011,.011),16,8)
 curve(g,STRING,[pts[-1],P(-.085,0,.048)],.0033)
# fitting and decorative ring at stock end (game prop)
curve(g,EDGE,[P(.40,-.036,-.02),P(.46,-.04,-.04),P(.47,.04,-.04),P(.40,.036,-.02)],.008)
# visible loaded game projectile (separate animated placeholder)
tube('Bolt',WOOD,P(-.07,0,.052),P(.43,0,.052),.005)
loft('Bolt',EDGE,[P(.41,0,.052),P(.43,0,.052),P(.47,0,.052)],[.012,.011,.002],n=12)
# build mesh by material/group; UV normal texture and face orientation
for (g,k),(vs,fs,uv) in batches.items():
 mesh=bpy.data.meshes.new(g+'_'+k);mesh.from_pydata(vs,[],fs);mesh.update();layer=mesh.uv_layers.new(name='SurfaceUV')
 for lp in mesh.loops:layer.data[lp.index].uv=uv[lp.vertex_index]
 o=bpy.data.objects.new(g+'_'+k,mesh);bpy.context.collection.objects.link(o);o.parent=nodes[g];o.location=(0,0,0);o.data.materials.append(M[k])
 for p in mesh.polygons:p.use_smooth=True
 bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT');o.select_set(False)
# Merge facial skin surfaces with voxel sculpting, then smooth. Face details remain separate.
face=bpy.data.objects.get('Head_WarmSkin')
if face:
 bpy.context.view_layer.objects.active=face;face.select_set(True)
 mod=face.modifiers.new('Unified facial sculpt','REMESH');mod.mode='VOXEL';mod.voxel_size=.0033;mod.use_smooth_shade=True
 bpy.ops.object.modifier_apply(modifier=mod.name);sm=face.modifiers.new('Skin softening','SMOOTH');sm.factor=.65;sm.iterations=4;bpy.ops.object.modifier_apply(modifier=sm.name);dec=face.modifiers.new('Game mesh','DECIMATE');dec.ratio=.50;bpy.ops.object.modifier_apply(modifier=dec.name);
 for p in face.data.polygons:p.use_smooth=True
 face.select_set(False)
# Native articulated clips. Lower limbs use analytic two-segment IK so support toes
# are fixed relative to travelling world during stance, with clearance during swing.
rest={n:o.location.copy() for n,o in nodes.items()}
def reset():
 for n,o in nodes.items():o.location=rest[n];o.rotation_quaternion=Quaternion();o.scale=(1,1,1)
def qrot(axis,r):return Quaternion(axis,r)
def leg(side,phase,cycle,travel,bob,run):
 # Stance: straight backwards at constant velocity. Swing: smooth recovery, knee flexed.
 stance=.48 if run else .62; p=phase%1
 distance=travel*stance
 if p<stance:
  y=distance*.5-travel*p;z=.19
 else:
  u=(p-stance)/(1-stance);y=-distance*.5+distance*(u*u*(3-2*u));z=.19+(.145 if run else .095)*sin(pi*u)**1.4
 h=orig[side+'Hip']+Vector((0,0,bob));a=orig[side+'Ankle']+Vector((0,y,z-.19));d=a-h
 l1=(orig[side+'Knee']-orig[side+'Hip']).length;l2=(orig[side+'Ankle']-orig[side+'Knee']).length
 L=min(d.length,l1+l2-.002);axis=d.normalized();bend=Vector((0,1,0))-axis*axis.y;bend.normalize()
 t=(l1*l1-l2*l2+L*L)/(2*L);K=h+axis*t+bend*sqrt(max(0,l1*l1-t*t));A=h+axis*L
 Q1=(orig[side+'Knee']-orig[side+'Hip']).rotation_difference(K-h)
 Q2=(orig[side+'Ankle']-orig[side+'Knee']).rotation_difference(A-K)
 nodes[side+'Hip'].rotation_quaternion=Q1;nodes[side+'Knee'].rotation_quaternion=Q1.inverted()@Q2
 nodes[side+'Ankle'].rotation_quaternion=Q2.inverted()@qrot((1,0,0),(-.15*sin(pi*(p-stance)/(1-stance)) if p>stance else 0))
def pose(kind,t):
 reset()
 if kind in ('Walk','Run'):
  run=kind=='Run';cycle=.56 if run else .88;p=t/cycle;travel=(2.0 if run else 1.1)*cycle
  bob=(-.035 if run else -.050)+(.027 if run else .014)*cos(4*pi*p)
  nodes['Pelvis'].location.z+=bob
  for side,offset in [('L',0),('R',.5)]:leg(side,p+offset,cycle,travel,bob,run)
  nodes['Chest'].rotation_quaternion=qrot((1,0,0),.14 if run else .055)@qrot((0,0,1),.065*sin(2*pi*p));nodes['Head'].rotation_quaternion=qrot((1,0,0),-.10 if run else -.025)
 elif kind=='Attack':
  # Both hands and prop share chest motion; aim, brief recoil, return.
  u=t/1.30
  if u<.35:aim=sin(pi/2*u/.35)
  elif u<.56:aim=1
  else:aim=max(0,1-(u-.56)/.44)
  recoil=.075*math.exp(-((u-.53)/.043)**2)
  nodes['Chest'].rotation_quaternion=qrot((1,0,0),-.10*aim+recoil)@qrot((0,0,1),-.09*aim)
  nodes['Head'].rotation_quaternion=qrot((1,0,0),.07*aim)
  Q=qrot((0,0,1),-1.10*aim)@qrot((1,0,0),.035*aim)
  shift=Vector((.025*aim,-.075*aim,.115*aim))
  nodes['Crossbow'].location=rest['Crossbow']+shift;nodes['Crossbow'].rotation_quaternion=Q
  for side,s in [('R',1),('L',-1)]:
   S=orig[side+'Shoulder'];E0=orig[side+'Elbow'];H0=orig[side+'Hand']
   H=C+shift+Q@(H0-C);delta=H-S;L=delta.length;axis=delta.normalized()
   l1=(E0-S).length;l2=(H0-E0).length
   L=min(L,l1+l2-.001)
   default=E0-S;d=default-axis*default.dot(axis)
   # elbow naturally opens outwards while tracking the two-hand hold
   d.normalize();a=(l1*l1-l2*l2+L*L)/(2*L);E=S+axis*a+d*sqrt(max(0,l1*l1-a*a))
   nodes[side+'Shoulder'].rotation_quaternion=(E0-S).rotation_difference(E-S)
   nodes[side+'Elbow'].location=rest[side+'Elbow']+(E-E0)
   nodes[side+'Elbow'].rotation_quaternion=(H0-E0).rotation_difference(H-E)
   nodes[side+'Hand'].location=rest[side+'Hand']+(H-H0);nodes[side+'Hand'].rotation_quaternion=Q
  # game projectile visual only; hide after the release frame
  if u>=.51:nodes['Bolt'].location+=D*min(3,(u-.51)*8)
  nodes['Bolt'].scale=(1,1,1) if u<.67 else (.001,.001,.001)
 else:
  nodes['Chest'].rotation_quaternion=qrot((1,0,0),.014*sin(t*2*pi/2.5));nodes['Head'].rotation_quaternion=qrot((0,0,1),.023*sin(t*2*pi/2.5))
def bake():
 for k,d in [('Idle',2.5),('Walk',.88),('Run',.56),('Attack',1.30)]:
  for o in nodes.values():
   if o.animation_data:o.animation_data.action=None
  n=round(d*60)
  for i in range(n+1):
   pose(k,d*i/n);f=i
   for name,o in nodes.items():
    if name=='Besteiro':continue
    for p in ('location','rotation_quaternion','scale'):o.keyframe_insert(p,frame=f,group=name)
  for name,o in nodes.items():
   if o.animation_data and o.animation_data.action:
    ac=o.animation_data.action;ac.name=k+'_'+name
    for fc in ac.fcurves:
     for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    track=o.animation_data.nla_tracks.new();track.name=k;track.strips.new(k,0,ac);track.mute=True;o.animation_data.action=None
 # previous tracks must be preserved while successive clips baked
# Saved source includes materials, articulated nodal rig and animations.
# Export NLA tracks with matching track names aggregated across connected nodes.
bake();reset()
scene=bpy.context.scene;scene.render.fps=60
for o in bpy.context.scene.objects:o.select_set(o.type in {'MESH','EMPTY'})
bpy.context.preferences.filepaths.save_version=0;bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(DOC/'Besteiro.blend'),compress=True)
for o in nodes.values():
 if o.animation_data:
  for tr in o.animation_data.nla_tracks:tr.mute=False
# separate clips in one GLB; no lights/camera/stage
bpy.ops.export_scene.gltf(filepath=str(OUT/'Besteiro.glb'),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='NLA_TRACKS',export_force_sampling=True,export_frame_range=False,export_anim_slide_to_zero=True,export_apply=True,export_optimize_animation_size=False)
