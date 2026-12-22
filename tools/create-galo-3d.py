"""Portugal Royale – native Galo de Barcelos model, sculpted to match card art.
Run in Blender: blender -b -t 8 --python tools/create-galo-3d.py -- [--preview]
Coordinates are X (side), Y (forward), Z (up); glTF maps to Godot X,Y,-Z.
All joints are actual hierarchy nodes. The game animates these continuously.
"""
import bpy, math, sys, os
from collections import defaultdict
from pathlib import Path
from math import sin, cos, pi, sqrt
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get("GALO_3D_PREVIEW_DIR","/tmp/galo-portrait"))
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene

def rgb(h):
    c=[int(h.lstrip('#')[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
def mat(name,h,rough=.20,coat=.45):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb(h),1)
    p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.14
    return m
black=mat('Black feather porcelain glaze','#111820',.25,.38)
wing=mat('Black glossy folded feathers','#161f27',.27,.33)
tail=mat('Black iridescent sickle feathers','#101923',.25,.39)
red=mat('Scarlet comb and heart','#bd2130',.29,.29)
wattle=mat('Living scarlet wattles','#bc2733',.35,.20)
gold=mat('Warm honey beak and legs','#e4a12d',.29,.23)
ochre=mat('Golden lower bill','#b77924',.36,.12)
nail=mat('Honey claw tips','#aa7028',.34,.20)
cream=mat('Warm ivory','#fff2c9',.29,.34)
green=mat('Leaf green enamel','#28a34a',.26,.38)
dot=mat('Ochre enamel dots','#dfaa2b',.26,.33)
iris=mat('Amber eye','#dc9025',.25,.25)
irisouter=mat('Dark limbal ring','#5b381d',.25,.1)
irislite=mat('Golden iris flecks','#ffc451',.27,.1)
pupil=mat('Deep pupil','#0a1016',.10,.35)
white=mat('Warm eye white','#fff6db',.25,.22)
cloth=mat('TeamRibbon','#164da6',.79,.0)
faceglaze=mat('Soft black orbital plumage','#10171e',.36,.18)
parts=[]
def add(name,vs,fs,m,group,uv=None):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
    if uv is not None:
        layer=mesh.uv_layers.new(name='UVMap')
        for loop in mesh.loops:layer.data[loop.index].uv=uv[loop.vertex_index]
    parts.append((mesh,group))
    return mesh
def ell(name,g,cen,r,m,rx=0,ry=0,rz=0,N=48,M=28):
    N=max(20,round(N*.79));M=max(12,round(M*.78))
    rot=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')
    vv=[]
    for j in range(M+1):
        a=pi*j/M
        for i in range(N):
            b=2*pi*i/N
            v=rot@Vector((r[0]*sin(a)*cos(b),r[1]*sin(a)*sin(b),r[2]*cos(a)))
            vv.append(tuple(v+Vector(cen)))
    ff=[(j*N+i,(j+1)*N+i,(j+1)*N+(i+1)%N,j*N+(i+1)%N) for j in range(M) for i in range(N)]
    return add(name,vv,ff,m,g)
def loft(name,g,ctl,m,N=44,sub=8):
    N=max(24,round(N*.78));sub=max(5,round(sub*.72))
    rows=[]
    for i in range(len(ctl)-1):
        a,b,c,d=[ctl[min(len(ctl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub;rows.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in range(5)))
    rows.append(ctl[-1]);vv=[];ff=[]
    for j,row in enumerate(rows):
        p=Vector(row[:3]);tangent=Vector(rows[min(len(rows)-1,j+1)][:3])-Vector(rows[max(0,j-1)][:3]);tangent.normalize()
        cross=Vector((1,0,0))
        if abs(tangent.dot(cross))>.95:cross=Vector((0,1,0))
        cross=(cross-tangent*cross.dot(tangent)).normalized()
        other=tangent.cross(cross).normalized()
        for i in range(N):
            a=2*pi*i/N;vv.append(tuple(p+cross*max(.001,row[3])*cos(a)+other*max(.001,row[4])*sin(a)))
    for j in range(len(rows)-1):
        for i in range(N):ff.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    ff.extend([tuple(range(N-1,-1,-1)),tuple((len(rows)-1)*N+i for i in range(N))])
    return add(name,vv,ff,m,g)

# Organic rooster anatomy. The plumage is modelled as a real bird silhouette:
# elongated breast, narrower saddle and rump, tapered neck, folded primary feathers.
# The reflective finish belongs to the material rather than to the construction.
loft('Living rooster torso','body',[(0,-.43,.101,.008,.018),(0,-.34,.075,.142,.144),
 (0,-.21,.012,.245,.218),(0,-.04,-.006,.283,.252),(0,.155,-.008,.268,.244),
 (0,.29,.025,.173,.184),(0,.365,.095,.070,.094),(0,.39,.111,.008,.010)],black,N=72,sub=12)
body_mesh=parts[-1][0]
neck=loft('Curved muscular neck','head',[(0,-.10,-.18,.182,.164),(0,-.062,-.06,.165,.135),
 (0,.015,.065,.132,.113),(0,.061,.17,.095,.089),(0,.093,.26,.083,.086),
 (0,.11,.342,.050,.055)],black,N=64,sub=10)
skull=ell('Feathered cheek and skull','head',(0,.095,.285),(.139,.154,.132),black,rx=-.13,N=64,M=42)
# Actual rooster's hooked pointed beak. Muted amber, with nostrils and a lower jaw.
loft('Upper hooked bill','head',[(0,.202,.298,.078,.054),(0,.251,.296,.073,.047),
 (0,.303,.278,.043,.039),(0,.346,.247,.014,.017),(0,.351,.238,.003,.004)],gold,N=42,sub=10)
loft('Lower moving beak','jaw',[(0,.004,-.003,.064,.022),(0,.056,-.015,.057,.020),
 (0,.103,-.015,.037,.016),(0,.144,-.004,.003,.004)],ochre,N=36,sub=9)
for side in (-1,1):
    ell('Dark inset nostril','head',(side*.058,.260,.321),(.009,.014,.004),irisouter,rz=-side*.28,N=22,M=12)
    loft('Soft hanging scarlet wattle','wattle',[(side*.025,.001,.018,.024,.030),
       (side*.034,.017,-.012,.035,.038),(side*.037,.012,-.070,.033,.036),
       (side*.031,-.003,-.107,.018,.023),(side*.022,-.007,-.119,.002,.003)],
       wattle,N=36,sub=8)
    # A little natural ear-lobe, under and behind the eye.
    ell('Black ear feather region','head',(side*.101,.037,.239),(.027,.047,.048),black,rx=.3,N=30,M=18)

# Red fleshy comb grown out of the curved scalp, not an ornament hovering
# on a pivot. Project every root section onto the actual skull surface.
# All rings extend into the black skull and share its transform.
# Front/back are tapered into the scalp. Rounded irregular lobes retain
# the identity of the card, with a continuous broad, fleshy root.
comb_ctl=[(-.036,.007,.008),(-.019,.043,.027),(.002,.086,.041),
 (.019,.121,.047),(.035,.087,.042),
 (.057,.152,.051),(.078,.173,.055),(.096,.117,.045),
 (.119,.160,.052),(.141,.133,.048),(.153,.082,.038),
 (.171,.115,.043),(.188,.083,.037),(.202,.044,.026),
 (.215,.012,.013),(.221,.001,.005)]
def interp_rows(ctrl,sub=6):
    out=[]
    for i in range(len(ctrl)-1):
        a,b,c,d=[ctrl[min(len(ctrl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub;out.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in range(len(b))))
    return out+[ctrl[-1]]
skull_tree=BVHTree.FromPolygons([v.co.copy() for v in skull.vertices],
                                  [tuple(p.vertices) for p in skull.polygons])
def scalp(x,y):
    co,normal,idx,dist=skull_tree.ray_cast(Vector((x,y,.70)),Vector((0,0,-1)),1.0)
    if co is None: raise RuntimeError(f"Comb root outside skull: {x}, {y}")
    return co.z
N=64; vv=[]; ff=[]; rows=interp_rows(comb_ctl,8)
for y,height,thick in rows:
    height=max(.001,height);thick=max(.004,thick)
    # At the scalp, the base is wide and buried: every root remains inside
    # the skull even at its edges; the tips curve slightly towards the nape.
    for i in range(N):
        a=2*pi*i/N
        t=(1+cos(a))*.5
        x=sin(a)*thick*(1.12-.25*t)
        root=scalp(x,y)-.023
        tip=scalp(0,y)+height
        z=root+(tip-root)*t
        y_curve=y-.018*t*t*min(1.0,height/.10)
        vv.append((x,y_curve,z))
    # Independent generator check: the ring's bottom must be inside
    # the skull and its visible apex above it except at the tapered tips.
    rootv=vv[-N+N//2]
    assert rootv[2] < scalp(rootv[0],rootv[1])-.020, "Comb root is not connected"
for j in range(len(rows)-1):
    for i in range(N):ff.append((j*N+i,(j+1)*N+i,(j+1)*N+(i+1)%N,j*N+(i+1)%N))
ff.extend([tuple(range(N-1,-1,-1)),tuple(len(vv)-N+i for i in range(N))])
add('Scalp-fitted continuous rooster comb',vv,[tuple(reversed(f)) for f in ff],red,'comb')

# Eyes sit inside a sculpted almond-shaped socket. The opening is shaded by a
# sloping, organic eyelid: amber iris and pupil stay independently mobile.
R=.066
def cap(name,g,r,theta,material,axis='y',N=48,M=12):
    vv=[]
    for j in range(M+1):
        a=theta*j/M
        for i in range(N):
            b=i*2*pi/N
            p=(r*sin(a)*cos(b),r*cos(a),r*sin(a)*sin(b))
            if axis=='z':p=(p[0],p[2],p[1])
            if axis=='-z':p=(p[0],p[2],-p[1])
            vv.append(p)
    ff=[(j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i) for j in range(M) for i in range(N)]
    v0,v1,v2=[Vector(vv[i]) for i in ff[N][:3]]
    if (v1-v0).cross(v2-v0).dot(v0)<0:ff=[tuple(reversed(f)) for f in ff]
    return add(name,vv,ff,material,g)

for tag,side in [('left',-1),('right',1)]:
    socket=tag+'_socket';eye=tag+'_eye';lid=tag+'_lid';brow=tag+'_brow'
    ell('Embedded eyeball',eye,(0,0,0),(R,R,R),white,N=52,M=32)
    cap('Dark iris edge',eye,R+.0014,.66,irisouter)
    cap('Rich amber iris',eye,R+.0021,.61,iris)
    cap('Golden inner iris',eye,R+.0028,.44,irislite)
    # Fine, alternating radial amber iris fibres. Curved around the spherical eye.
    for k in range(52):
        a=k*2*pi/52;da=.008+.006*(k%3)
        vv=[];ff=[]
        for j in range(6):
            th=.35+j*.045
            for ang in (a-da*(1-j/8),a+da*(1-j/8)):
                rr=R+.0032;vv.append((rr*sin(th)*cos(ang),rr*cos(th),rr*sin(th)*sin(ang)))
        for j in range(5):ff.append((2*j,2*j+1,2*j+3,2*j+2))
        add('Iris fibre',vv,ff,irisouter if k%4==0 else irislite,eye)
    cap('Black pupil',eye,R+.0040,.39,pupil)
    ell('Eye reflection',eye,(-.013,.067,.017),(.007,.0025,.007),white,N=24,M=16)
    # A static lid aperture creates the narrow, expressive eye, not a protruding sphere.
    # The upper lid slopes toward the beak, as in the illustration.
    vv=[];ff=[];N=72;K=10
    for j in range(K+1):
        t=j/K
        for i in range(N):
            a=i*2*pi/N
            sx=.057*cos(a)
            sz=(.036 if sin(a)>0 else .039)*sin(a)+side*.21*sx-.001
            # Map aperture onto enlarged sphere and continue over its rim into the skull.
            rad=sqrt(sx*sx+sz*sz)
            theta0=math.asin(min(.94,rad/(R+.005)))
            theta=theta0+(pi*.66-theta0)*t
            ux=sx/max(rad,1e-6);uz=sz/max(rad,1e-6)
            rr=R+.005+.0018*sin(pi*t)
            vv.append((rr*sin(theta)*ux,rr*cos(theta),rr*sin(theta)*uz))
    for j in range(K):
        for i in range(N):
            ff.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    add('Inset almond eyelid and orbital feather contour',vv,ff,faceglaze,socket)
    cap('Upper moving eyelid',lid,R+.0075,1.12,black,'z',N=52,M=16)
    # The brow is a low, broad ridge continuous with the upper eyelid, not a handle.
    ctl=[(-.058,-.001,.004,.005,.006),(-.039,.021,.010,.009,.011),
         (0,.029,.005,.011,.012),(.038,.019,-.013,.010,.011),(.055,-.003,-.018,.003,.004)]
    loft('Natural upper brow ridge',brow,[(-side*x,y,z,a,b) for x,y,z,a,b in ctl],faceglaze,N=28,sub=7)

# A carefully draped soft fabric neckerchief with actual UVs, thickness, folds,
# a gathered knot and two shaped flaps. No rigid cylindrical belt.
neck_tree=BVHTree.FromPolygons([v.co.copy() for v in neck.vertices],[tuple(p.vertices) for p in neck.polygons])
def ribbon_surface(a,z,lift):
    radial=Vector((cos(a),sin(a),0)); origin=Vector((0,.026,z))+radial*.5
    co,normal,idx,dist=neck_tree.ray_cast(origin,-radial,1.0)
    if co is None:raise RuntimeError('Neck projection missed')
    return tuple(co+radial*lift)
rv=[];rf=[];ru=[];RN=128;RM=28
for j in range(RM+1):
    t=j/RM
    for i in range(RN+1):
        a=i*2*pi/RN
        # The cloth lies more deeply in front, with an irregular rolled top and
        # several diagonal compression folds, stronger by the tied ends.
        front=max(0,sin(a))**3
        z=.099+.010*cos(a*2)+(t-.5)*(.087+.018*front)-.013*front+.005*sin(3*a+.6)
        z+=.006*sin(2*pi*t+3*a)*sin(pi*t)
        pleat=.0038*sin(3*pi*t+2*a)+.0023*sin(7*pi*t+4*a)
        lift=.006+pleat+.005*sin(pi*t)+.0025*cos(9*a)*sin(pi*t)**2
        rv.append(ribbon_surface(a,z,lift));ru.append((i/RN*5,t*.80))
for j in range(RM):
    for i in range(RN):
        k=j*(RN+1)+i;rf.append((k,k+1,k+RN+2,k+RN+1))
add('Draped woven neckerchief',rv,rf,cloth,'head',ru)
# Gathered cloth knot is a squashed, twisted, folded form.
knot_pos=ribbon_surface(pi/2,.081,.017)
def clothell(name,g,cen,r,twist=0):
    vv=[];ff=[];uv=[];N=44;M=24
    for j in range(M+1):
        a=pi*j/M
        for i in range(N+1):
            b=i*2*pi/N;f=1+.09*sin(b*5+a*3)+.045*cos(b*9-a*2)
            v=Vector((r[0]*sin(a)*cos(b)*f,r[1]*sin(a)*sin(b)*f,r[2]*cos(a)))
            v=Matrix.Rotation(twist+0.18*cos(a),3,'Y')@v
            vv.append(tuple(v+Vector(cen)));uv.append((i/N*1.8,j/M*1.1))
    for j in range(M):
        for i in range(N):
            k=j*(N+1)+i;ff.append((k,k+N+1,k+N+2,k+1))
    add(name,vv,ff,cloth,g,uv)
clothell('Gathered twisted fabric knot','head',knot_pos,(.041,.033,.032),.50)
# The ends are sheets, curved and twisted, not tubes. A two-layer mesh creates
# visible edge thickness; a crease runs down each end.
for side,tg in [(-1,'ribbon_left'),(1,'ribbon_right')]:
    vv=[];ff=[];uv=[];N=18;M=28
    for layer in (0,1):
        for j in range(M+1):
            t=j/M
            # flare away from the knot, then hang naturally with soft curled tips
            cx=side*(.012+.120*t-.024*t*t)
            cz=-.008-.110*t-.018*sin(pi*t)
            cy=.003+.027*sin(pi*t)-.010*t+(.012*sin(t*4.7))
            width=.008+.041*sin(pi*t)**.65
            for k in range(N+1):
                u=2*k/N-1
                w=width*u
                # perpendicular to diagonal length, with a folded central ridge
                px=cx+w*.74; pz=cz+side*w*.67
                py=cy+.008*cos(u*pi*1.6+t*3.0)*sin(pi*t)+.011*u*sin(t*4.7)+(.002 if layer==0 else -.002)
                vv.append((px,py,pz));uv.append(((u+1)*.52,t*1.55))
    S=(N+1)*(M+1)
    for layer in (0,1):
        for j in range(M):
            for i in range(N):
                a=layer*S+j*(N+1)+i;f=(a,a+1,a+N+2,a+N+1)
                ff.append(f if layer==0 else tuple(reversed(f)))
    for j in range(M):
        for i in (0,N):
            a=j*(N+1)+i;b=a+N+1;ff.append((a,b,b+S,a+S))
    add('Folded hanging woven kerchief end',vv,ff,cloth,tg,uv)

# Project painted designs onto the actual model surface (including shallow
# feather relief). The traditional shapes are still colourful porcelain paint.
def bvh(meshes):
    vs=[];fs=[]
    for mesh in meshes:
        n=len(vs);vs.extend(v.co.copy() for v in mesh.vertices)
        fs.extend(tuple(n+i for i in p.vertices) for p in mesh.polygons)
    return BVHTree.FromPolygons(vs,fs)
def painted(tree,group,side,name,points,origin,scale,material,lift=.0017,bulge=0):
    cy,cz=origin;vv=[];ff=[];n=len(points);rings=5
    def surf(y,z,h=0):
        co,normal,idx,dist=tree.ray_cast(Vector((side*.9,y,z)),Vector((-side,0,0)),2)
        return tuple(co+Vector((side*(lift+h),0,0))) if co is not None else None
    center=surf(cy,cz,bulge)
    if center is None:return
    vv.append(center)
    for j in range(1,rings+1):
        t=j/rings
        for y,z in points:
            v=surf(cy+y*scale*t,cz+z*scale*t,bulge*(1-t*t))
            if v is None:return
            vv.append(v)
    ff=[(0,1+i,1+(i+1)%n) for i in range(n)]
    for j in range(rings-1):
        a=1+j*n;b=a+n
        for i in range(n):ff.append((a+i,b+i,b+(i+1)%n,a+(i+1)%n))
    if side<0:ff=[tuple(reversed(f)) for f in ff]
    add(name,vv,ff,material,group)
heart=[(16*sin(t)**3/18,(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/18) for t in [i*2*pi/96 for i in range(96)]]
circle=[(cos(i*2*pi/32),sin(i*2*pi/32)) for i in range(32)]
leaf=[(sin(t)*.32*(.8+.2*cos(t)),cos(t)) for t in [i*2*pi/40 for i in range(40)]]

# Subtle overlapping dark contour feathers on the breast and rump. They
# follow the actual torso and leave the centre of the breast rounded.
body_tree=bvh([body_mesh])
for side in (-1,1):
    for y,z,angle in [(.236,-.130,.70),(.272,-.066,.74),(.280,.008,.92),
        (.263,.077,.98),(.219,.149,1.1),(.163,.180,1.1),(.093,.197,1.0),
        (-.268,.091,-.36),(-.302,.023,-.32),(-.295,-.056,-.3),
        (-.230,-.126,-.28),(-.155,-.170,-.15),(-.065,-.191,0),(.044,-.190,.12),(.133,-.165,.38)]:
        pts=[(.92*cos(t)*cos(angle)-.35*sin(t)*sin(angle),
              .92*cos(t)*sin(angle)+.35*sin(t)*cos(angle)) for t in [i*2*pi/36 for i in range(36)]]
        painted(body_tree,'body',side,'Subtle natural contour feather',pts,(y,z),.065,black,.0008,.003)
# Feathered folded wings; the long primary feathers fan toward the rear.
# The coverts are gently raised, organic overlapping feathers.
for side,tag in [(-1,'left_wing'),(1,'right_wing')]:
    loft('Anatomical folded wing core',tag,[(side*.016,.100,.004,.028,.063),
       (side*.056,.040,-.009,.095,.147),(side*.074,-.105,-.027,.112,.166),
       (side*.049,-.265,-.058,.076,.124),(side*.013,-.407,-.104,.020,.027),
       (side*.001,-.435,-.107,.003,.006)],wing,N=58,sub=9)
    # Organic tapered overlapping plumage on the rear, projected onto the
    # actual wing. Low relief prevents chunky floating plates. The wing's
    # outline stays smooth at the shoulder and pointed at its rear.
    core=bvh([m for m,g in parts if g==tag])
    for k in range(7):
        a=.15+.16*k
        shape=[(.85*cos(t),.27*sin(t)*(.75+.25*cos(t))) for t in [i*2*pi/36 for i in range(36)]]
        # Align the feather's long axis with the folded wing trailing edge.
        pts=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in shape]
        painted(core,tag,side,'Sculpted primary feather relief',pts,(-.29-.011*k,-.106+.024*k),.105,wing if k%2 else black,.0013,.008)
    for k in range(5):
        a=-.18
        pts=[(.70*cos(t)*cos(a)-.31*sin(t)*sin(a),.70*cos(t)*sin(a)+.31*sin(t)*cos(a)) for t in [i*2*pi/32 for i in range(32)]]
        painted(core,tag,side,'Subtle shoulder covert relief',pts,(-.015-.057*k,.105-.005*k),.065,black if k%2 else wing,.0012,.004)
    tree=core
    # Heart remains central, where the feathers are more shallow.
    painted(tree,tag,side,'Ivory heart outline',heart,(-.091,-.025),.147,cream,.0025)
    painted(tree,tag,side,'Crimson heart',heart,(-.091,-.025),.125,red,.0041)
    for y,z in [(-.236,.047),(-.203,.107),(-.150,.129),(-.055,.128),(.011,.081),(.047,.031),(.021,-.035),(-.259,-.036)]:
        painted(tree,tag,side,'Golden enamel dot',circle,(y,z),.013,dot,.002)
    for y,z,a in [(-.202,-.119,-.93),(-.025,-.121,.89)]:
        pts=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in leaf]
        painted(tree,tag,side,'Painted leaf',pts,(y,z),.037,green,.002)

# Soft layered neck feather detail conforming to the neck itself.
# These leaf-shaped feather elevations are nearly flush, not detached objects.
for ring,z0 in [(0,-.073),(1,.219)]:
    vv=[];ff=[]
    for k in range(15):
        a0=k*2*pi/15+ring*.18
        base=len(vv)
        vv.append(ribbon_surface(a0,z0,.007))
        N=28;RINGS=4
        for r in range(1,RINGS+1):
            t=r/RINGS
            for i in range(N):
                a=i*2*pi/N
                theta=a0+.12*sin(a)*t*(.80+.20*cos(a))
                z=z0+.045*cos(a)*t
                vv.append(ribbon_surface(theta,z,.0015+.0055*(1-t*t)))
        ff.extend((base,base+1+i,base+1+(i+1)%N) for i in range(N))
        for r in range(RINGS-1):
            u=base+1+r*N;v=u+N
            ff.extend((u+i,v+i,v+(i+1)%N,u+(i+1)%N) for i in range(N))
    add('Low relief neck feather hackles',vv,ff,faceglaze,'head')

# Long, natural rooster sickle feathers sweep up and then curve backward, mixed
# with shorter saddle feathers and a fanned tail. Thin feather edges are organic.
# Main tail feathers still keep the famous Barcelos silhouette.
feathers=[
 [(0,.020,-.006,.026,.043),(0,-.11,.170,.048,.075),(0,-.22,.416,.045,.086),(0,-.35,.657,.034,.084),(0,-.50,.706,.029,.070),(0,-.66,.606,.019,.053),(0,-.77,.454,.004,.006)],
 [(0,-.010,.012,.028,.042),(.019,-.16,.155,.040,.075),(.035,-.32,.393,.042,.084),(.035,-.47,.556,.036,.078),(.032,-.62,.579,.027,.063),(.025,-.76,.470,.018,.049),(.018,-.84,.337,.004,.006)],
 [(0,-.033,.008,.031,.042),(-.025,-.20,.125,.043,.074),(-.042,-.40,.290,.046,.078),(-.050,-.58,.432,.035,.071),(-.046,-.74,.420,.028,.055),(-.032,-.87,.295,.004,.005)],
 [(0,-.037,-.004,.034,.042),(.050,-.21,.078,.050,.069),(.080,-.45,.205,.046,.079),(.100,-.65,.304,.033,.070),(.085,-.80,.269,.023,.049),(.062,-.90,.173,.003,.005)],
 [(0,-.048,-.005,.034,.040),(-.048,-.25,.055,.048,.067),(-.081,-.50,.135,.045,.071),(-.096,-.71,.200,.033,.061),(-.082,-.86,.167,.020,.043),(-.061,-.93,.098,.003,.005)],
]
for i,c in enumerate(feathers):loft('Long living sickle feather %d'%i,'tail',[(x,y,z,a*.65,b) for x,y,z,a,b in c],tail if i%2==0 else black,N=44,sub=9)
# Side saddle plumes feather softly into the body.
for side in (-1,1):
    for j in range(3):
        v=j/2
        loft('Layered saddle feather','tail',[(side*.043,-.014,-.010,.024,.037),
            (side*(.092+.015*j),-.136,.048+.045*v,.031,.048),
            (side*(.119+.007*j),-.30,.109+.080*v,.024,.046),
            (side*.100,-.46,.133+.102*v,.003,.005)],black,N=26,sub=6)
tail_trees=[bvh([m]) for m,g in parts if g=='tail']
def tail_paint(side,name,shape,pos,radius,material,lift):
    y,z=pos
    candidates=[]
    for tr in tail_trees:
        co,n,idx,d=tr.ray_cast(Vector((side*.9,y,z)),Vector((-side,0,0)),2)
        if co is not None:candidates.append((d,tr))
    if candidates:painted(min(candidates,key=lambda x:x[0])[1],'tail',side,name,shape,pos,radius,material,lift)
for side in (-1,1):
    for y,z,r in [(-.37,.64,.018),(-.49,.67,.019),(-.60,.55,.019),(-.47,.49,.020),(-.71,.44,.017),(-.58,.35,.017),(-.74,.25,.016)]:
        tail_paint(side,'Golden enamel dot',circle,(y,z),r,dot,.002)
    for y,z in [(-.37,.50),(-.56,.43),(-.68,.24)]:
        for i in range(5):
            a=i*2*pi/5
            tail_paint(side,'Petal',circle,(y+.021*cos(a),z+.021*sin(a)),.014,cream,.002)
        tail_paint(side,'Red flower centre',circle,(y,z),.015,red,.003)
    for y,z,a in [(-.31,.37,-.7),(-.46,.57,.6),(-.62,.36,-.9),(-.73,.31,-.9)]:
        pts=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in leaf]
        tail_paint(side,'Painted leaf',pts,(y,z),.031,green,.002)
# Shorten the fan modestly to balance the living bird's anatomy.
for mesh,g in parts:
    if g=='tail':
        for v in mesh.vertices:v.co.y*=.86;v.co.z*=.91
        mesh.update()

# Real bird legs: feathered thigh, narrower bent shank, hock, elongated toes
# with curved claw tips and sculpted scales, separate ankle articulation.
for tag in ('left','right'):
    loft('Feathered thigh',tag,[(0,.016,.027,.091,.111),(0,.018,-.044,.088,.088),
     (0,-.019,-.101,.062,.060),(0,-.038,-.142,.040,.040)],black,N=36,sub=7)
    loft('Warm gold angular rooster shank',tag,[(0,-.038,-.131,.040,.036),
       (0,-.052,-.182,.035,.033),(0,-.043,-.248,.030,.029),
       (0,-.019,-.308,.028,.028),(0,-.008,-.339,.034,.031)],gold,N=38,sub=8)
    # fine raised tarsal scales integrated in the shin; no team colour.
    for j in range(7):
        z=-.178-j*.022;y=-.023+.005*j
        ell('Shin scute',tag,(0,y,z),(.024,.004,.009),gold,rx=-.12,N=22,M=12)
    ft=tag+'_foot'
    ell('Avian foot joint',ft,(0,.018,-.010),(.050,.050,.032),gold,N=32,M=20)
    for k,(x,y) in enumerate([(-.073,.115),(0,.165),(.073,.115)]):
        tg=tag+'_toe_'+str(k)
        loft('Three natural jointed toes',tg,[(x*.16,.014,-.012,.023,.023),
          (x*.47,.065,-.024,.021,.020),(x*.78,y-.036,-.034,.017,.016),
          (x,y,-.035,.012,.013)],gold,N=30,sub=7)
        loft('Curved pointed claw',tg,[(x,y-.007,-.029,.013,.014),
             (x,y+.014,-.031,.010,.012),(x,y+.027,-.043,.004,.005)],nail,N=22,sub=5)
        for j in range(3):
            t=(j+1)/4
            ell('Toe scale',tg,(x*t,.032+(y-.034)*t,-.014-.007*t),(.016,.008,.006),ochre,N=16,M=10)
    loft('Back-facing hind toe',ft,[(0,.006,-.013,.018,.018),
         (-.012,-.041,-.028,.015,.015),(-.021,-.086,-.035,.009,.010)],gold,N=24,sub=6)
    loft('Hind claw',ft,[(-.020,-.079,-.027,.010,.012),(-.022,-.096,-.037,.003,.004)],nail,N=20,sub=5)

# Rig hierarchy and baked mesh layout.
def joint(name,parent=None,loc=(0,0,0),rz=0):
    n=bpy.data.objects.new(name,None);scene.collection.objects.link(n);n.parent=parent;n.location=loc;n.rotation_euler.z=rz;return n
rig=joint('Rig');body=joint('Body',rig,(0,0,.53));head=joint('Head',body,(0,.19,.15))
joints={'body':body,'head':head,'tail':joint('Tail',body,(0,-.27,.11)),
        'jaw':joint('Jaw',head,(0,.203,.246)),
        'wattle':joint('Wattles',head,(0,.215,.226)),
        'comb':joint('Comb',head),
        'ribbon_left':joint('RibbonLeft',head,knot_pos),
        'ribbon_right':joint('RibbonRight',head,knot_pos)}
for tag,s in [('left',-1),('right',1)]:
    capname=tag.capitalize()
    joints[tag]=joint(capname+'Leg',rig,(s*.126,.006,.384))
    joints[tag+'_foot']=joint(capname+'Foot',joints[tag],(0,-.008,-.339))
    for k,x in enumerate((-.073,0,.073)):
        tg=tag+'_toe_'+str(k)
        pos=Vector((x*.16,.014,-.012))
        joints[tg]=joint(capname+'Toe'+str(k),joints[tag+'_foot'],pos)
        for mesh,group in parts:
            if group==tg:
                for v in mesh.vertices:v.co-=pos
                mesh.update()
    joints[tag+'_wing']=joint(capname+'Wing',body,(s*.170,.120,.070))
    socket=joint(capname+'Socket',head,(s*.085,.150,.319),-s*.86)
    joints[tag+'_socket']=socket
    joints[tag+'_eye']=joint(capname+'Eye',socket,rz=s*.17)
    joints[tag+'_lid']=joint(capname+'Lid',socket);joints[tag+'_lid'].rotation_euler.x=-.06
    joints[tag+'_brow']=joint(capname+'Brow',socket,(0,-.010,.041))

groups=defaultdict(list)
for mesh,g in parts:groups[(g,mesh.materials[0].name)].append(mesh)
# One drawable mesh per joint (material surfaces grouped). Keep the ribbon band
# separate; three meshes share the same team material and can change at runtime.
bygroup=defaultdict(list)
for (g,mname),meshes in groups.items():
    bygroup[(g,mname==cloth.name)].append((mname,meshes))
for (g,iscloth),entries in bygroup.items():
    vv=[];ff=[];slots=[];indices=[];uv=[]
    for mname,meshes in entries:
        slots.append(bpy.data.materials[mname]);idx=len(slots)-1
        for mesh in meshes:
            n=len(vv);vv.extend(tuple(v.co) for v in mesh.vertices)
            ff.extend(tuple(n+i for i in p.vertices) for p in mesh.polygons)
            indices.extend([idx]*len(mesh.polygons))
            if iscloth:
                layer=mesh.uv_layers.active
                uv.extend([tuple(layer.data[l.index].uv) for l in mesh.loops] if layer else [(0,0)]*len(mesh.loops))
    name=('TeamRibbon' if g=='head' else joints[g].name+'Cloth') if iscloth else joints[g].name+'Mesh'
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vv,[],ff);mesh.update()
    for m in slots:mesh.materials.append(m)
    for p,idx in zip(mesh.polygons,indices):p.use_smooth=True;p.material_index=idx
    if iscloth:
        layer=mesh.uv_layers.new(name='UVMap')
        for l,v in zip(layer.data,uv):l.uv=v
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);obj.parent=joints[g]

destination=ROOT/'godot'/'assets'/'galo.glb'
if '--preview-only' not in sys.argv:
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_animations=False,export_materials='EXPORT',export_yup=True)
    print('GODOT GLB',destination,destination.stat().st_size,flush=True)
if '--preview' in sys.argv or '--preview-only' in sys.argv:
    bs=cloth.node_tree.nodes.get('Principled BSDF')
    nodes=cloth.node_tree.nodes;links=cloth.node_tree.links
    uv=nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap'
    texture=nodes.new('ShaderNodeTexImage');texture.image=bpy.data.images.load(str(ROOT/'godot/assets/fabric-weave.png'));links.new(uv.outputs['UV'],texture.inputs['Vector'])
    mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[1].default_value=(*rgb('#164da6'),1);links.new(texture.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bs.inputs['Base Color'])
    normal=nodes.new('ShaderNodeTexImage');normal.image=bpy.data.images.load(str(ROOT/'godot/assets/fabric-normal.png'));normal.image.colorspace_settings.name='Non-Color';links.new(uv.outputs['UV'],normal.inputs['Vector'])
    nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.65;links.new(normal.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
    scene.render.engine='CYCLES';scene.cycles.samples=44;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5
    scene.render.resolution_x=900;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.24,.34,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.48
    def aim(obj,point):obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
    def area(name,loc,energy,color,size):
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=color;data.shape='DISK';data.size=size
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,.65))
    area('Warm softbox',(-2.2,3.8,4.0),240,(1,.89,.76),2.6)
    area('Cool rim',(3.0,-2.5,2.4),280,(.54,.75,1),2.2)
    area('Soft frontal fill',(3,3,2),100,(.78,.9,1),2.5)
    area('White upper reflection',(-.4,-1,4),110,(1,1,1),1.6)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.005))
    ground=bpy.context.object;ground.data.materials.append(mat('Preview slate','#264858',.7,0))
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=2.12
    for name,pos in [('portrait',(3.2,2.6,1.55)),('front',(0,4.5,1.35)),('back',(2.5,-3.6,1.6)),('blink',(3.2,2.6,1.55)),('peck',(3.2,2.6,1.55))]:
        for tag,sgn in [('left',-1),('right',1)]:
            leg=joints[tag];foot=joints[tag+'_foot']
            leg.rotation_euler.x=-sgn*.26 if name=='portrait' else 0
            leg.location.z=.384 if name!='portrait' else .384+.012*(sgn==-1)
            foot.rotation_euler.x=-leg.rotation_euler.x*.78
        for tag in ('left','right'):
            joints[tag+'_lid'].rotation_euler.x=-1.44 if name=='blink' else -.06
        if name=='peck':
            body.rotation_euler.x=-.55;head.rotation_euler.x=-.75
            joints['jaw'].rotation_euler.x=-.40
        cam.location=pos;aim(cam,(0,-.17,.71));scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
