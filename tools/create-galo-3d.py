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
black=mat('Midnight blue ceramic glaze','#17232f',.19,.57)
wing=mat('Polished navy wing','#192938',.20,.58)
tail=mat('Deep blue lacquered feathers','#14222f',.20,.58)
red=mat('Scarlet comb and heart','#d92332',.24,.36)
wattle=mat('Living scarlet wattles','#c72329',.32,.22)
gold=mat('Warm honey beak and legs','#ffb920',.26,.28)
ochre=mat('Golden lower bill','#dc8e16',.33,.16)
nail=mat('Honey claw tips','#f6ae22',.28,.25)
cream=mat('Warm ivory','#fff2c9',.29,.34)
green=mat('Leaf green enamel','#28a34a',.26,.38)
dot=mat('Ochre enamel dots','#ffbe22',.23,.42)
iris=mat('Amber eye','#dc9025',.25,.25)
irisouter=mat('Dark limbal ring','#5b381d',.25,.1)
irislite=mat('Golden iris flecks','#ffc451',.27,.1)
pupil=mat('Deep pupil','#0a1016',.10,.35)
white=mat('Warm eye white','#fff6db',.25,.22)
cloth=mat('TeamRibbon','#176bdf',.53,.04)
parts=[]
def add(name,vs,fs,m,group):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    mesh.materials.append(m)
    for p in mesh.polygons:p.use_smooth=True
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

# Chest is fuller and lower like the card illustration, with a round muscular silhouette.
ell('Full round chest','body',(0,.016,.018),(.325,.365,.282),black,N=72,M=44)
# The neck has a broad overlapping lower section; the collar conceals the transition.
neck=loft('Flexible sculpted neck','head',[(0,-.065,-.20,.19,.175),(0,-.045,-.065,.169,.158),(0,.018,.075,.132,.122),(0,.07,.22,.115,.112),(0,.10,.34,.075,.078)],black,N=60,sub=10)
ell('Rounded skull','head',(0,.09,.294),(.173,.180,.159),black,N=64,M=42)
# Large, tapered pointed bill and separately articulated lower mandible.
loft('Golden upper beak','head',[(0,.204,.31,.095,.073),(0,.252,.304,.085,.064),(0,.318,.283,.057,.044),(0,.382,.244,.006,.007)],gold,N=56,sub=10)
loft('Lower moving beak','jaw',[(0,.005,-.004,.074,.026),(0,.064,-.024,.061,.024),(0,.125,-.023,.038,.018),(0,.169,-.005,.004,.004)],ochre,N=42,sub=9)
for s in (-1,1):
    ell('Inset nostril','head',(s*.060,.272,.340),(.010,.019,.005),ochre,rz=-s*.32,N=24,M=14)
    ell('Soft wattle lobe','wattle',(s*.038,.018,-.044),(.043,.047,.080),wattle,rx=-.17,ry=s*.10,N=44,M=28)

# Larger, red, organically shaped upright comb. These lobes overlap inside the base.
ell('Comb cushion','comb',(0,-.025,.004),(.064,.174,.059),red,N=48,M=28)
for y,z,yy,zz,rot in [(-.143,.047,.070,.102,-.45),(-.088,.107,.076,.124,-.30),(-.015,.156,.074,.151,-.13),(.057,.122,.066,.123,.14),(.116,.060,.064,.091,.36)]:
    ell('Rounded scarlet comb lobe','comb',(0,y,z),(.062,yy,zz),red,rx=rot,N=48,M=32)

# A genuinely moving spherical eye with a separate iris, pupil and upper eyelid.
# Local forward is +Y. Eye socket axes are angled toward the face on either side.
R=.077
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
    # Orient outward regardless of cap axis.
    v0,v1,v2=[Vector(vv[i]) for i in ff[N][:3]]
    if (v1-v0).cross(v2-v0).dot(v0)<0:ff=[tuple(reversed(f)) for f in ff]
    return add(name,vv,ff,material,g)

for tag,s in [('left',-1),('right',1)]:
    socket=tag+'_socket';eye=tag+'_eye';lid=tag+'_lid';brow=tag+'_brow'
    # The shallow black eye rim is part of the socket and moves with the head.
    ell('Dark sculpted eye surround',socket,(0,-.024,0),(.086,.052,.086),black,N=48,M=28)
    ell('Live eyeball',eye,(0,0,0),(R,R,R),white,N=52,M=32)
    cap('Iris outer ring',eye,R+.0014,.60,irisouter)
    cap('Amber iris',eye,R+.0021,.54,iris)
    cap('Inner golden iris',eye,R+.0028,.35,irislite)
    cap('Black pupil',eye,R+.0035,.29,pupil)
    # A couple of tiny catchlights follow the actual spherical eye.
    ell('Eye catchlight',eye,(-.014,.078,.018),(.008,.003,.008),white,N=24,M=16)
    ell('Small eye catchlight',eye,(.013,.079,-.012),(.003,.002,.003),white,N=18,M=12)
    cap('Upper moving eyelid',lid,R+.007,1.14,black,'z',N=52,M=15)
    cap('Lower eyelid',socket,R+.006,.83,black,'-z',N=44,M=13)
    # Wide sweeping expressive black brow, lower at the inner corner.
    brow_curve=[(-.076,.001,.009,.009,.010),(-.054,.031,.023,.017,.021),(0,.053,.009,.024,.024),(.052,.031,-.018,.021,.020),(.073,.004,-.027,.007,.008)]
    loft('Curved determined eyebrow',brow,[(-s*x,y,z,a,b) for x,y,z,a,b in brow_curve],black,N=32,sub=8)

# Fabric band follows the actual neck surface with irregular cloth folds.
tree=BVHTree.FromPolygons([v.co.copy() for v in neck.vertices],[tuple(p.vertices) for p in neck.polygons])
def ribbon_surface(a,z,lift):
    radial=Vector((cos(a),sin(a),0)); origin=Vector((0,.015,z))+radial*.5
    co,normal,idx,dist=tree.ray_cast(origin,-radial,1.0)
    if co is None:raise RuntimeError('Neck projection missed')
    return tuple(co+radial*lift)
rv=[];rf=[];RN=112;RM=20
for j in range(RM+1):
    t=j/RM
    for i in range(RN):
        a=i*2*pi/RN;z=.119+(t-.5)*.107+.006*sin(2*a)+.003*cos(5*a)
        rv.append(ribbon_surface(a,z,.006+.005*sin(pi*t)+.002*cos(9*a)*sin(pi*t)**2))
for j in range(RM):
    for i in range(RN):rf.append((j*RN+i,j*RN+(i+1)%RN,(j+1)*RN+(i+1)%RN,(j+1)*RN+i))
add('Soft blue cloth neck band',rv,rf,cloth,'head')
knot_pos=ribbon_surface(pi/2,.095,.019)
ell('Rounded cloth knot','head',knot_pos,(.044,.027,.035),cloth,N=42,M=24)
for s,tg in [(-1,'ribbon_left'),(1,'ribbon_right')]:
    loft('Satin ribbon tail',tg,[(0,0,0,.026,.015),(s*.039,.011,-.038,.036,.014),(s*.067,.003,-.077,.036,.011),(s*.069,-.010,-.111,.007,.005)],cloth,N=34,sub=8)

# Wings are full curved shapes, articulated independently; the paint follows wing geometry.
for s,tag in [(-1,'left_wing'),(1,'right_wing')]:
    # Coordinates are local to the wing shoulder.
    wx=s*.028;wy=-.047;wz=-.042
    wr=(.157,.295,.212)
    ell('Glossy sculpted wing',tag,(wx,wy,wz),wr,wing,N=64,M=38)
    for j in range(3):
        ell('Rounded feather relief',tag,(s*(.035-.011*j),-.232+.068*j,-.124-.025*j),(.091,.118,.053),wing,rx=-.22,N=38,M=20)
    def surface(y,z,lift):
        u=(y-wy)/wr[1];v=(z-wz)/wr[2]
        return wx+s*(wr[0]*sqrt(max(.025,1-u*u-v*v))+lift)
    def decal(name,points,origin,scale,material,lift=.002):
        cy,cz=origin;vv=[];n=len(points);rings=5;vv.append((surface(cy,cz,lift),cy,cz))
        for j in range(1,rings+1):
            t=j/rings
            for y,z in points:
                yy=cy+y*scale*t;zz=cz+z*scale*t;vv.append((surface(yy,zz,lift),yy,zz))
        ff=[(0,1+i,1+(i+1)%n) for i in range(n)]
        for j in range(rings-1):
            a=1+j*n;b=a+n
            for i in range(n):ff.append((a+i,b+i,b+(i+1)%n,a+(i+1)%n))
        if s<0:ff=[tuple(reversed(f)) for f in ff]
        add(name,vv,ff,material,tag)
    heart=[(16*sin(t)**3/18,(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/18) for t in [i*2*pi/96 for i in range(96)]]
    decal('Ivory heart outline',heart,(-.055,-.035),.188,cream,.003)
    decal('Crimson heart',heart,(-.055,-.035),.164,red,.005)
    circle=[(cos(i*2*pi/32),sin(i*2*pi/32)) for i in range(32)]
    for y,z in [(-.211,.037),(-.195,.098),(-.155,.132),(-.100,.146),(.066,.121),(.125,.080),(.14,.021),(.109,-.041),(-.22,-.027)]:
        decal('Golden ceramic dot',circle,(y,z),.015,dot,.004)
    leaf=[(sin(t)*.32*(.8+.2*cos(t)),cos(t)) for t in [i*2*pi/48 for i in range(48)]]
    for y,z,a in [(-.154,-.148,-.90),(.046,-.157,.94)]:
        decal('Enamel leaf',[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in leaf],(y,z),.047,green,.004)

# Taller sweeping, well separated curved fan, matching the portrait silhouette.
feathers=[
 [(0,.010,-.005,.083,.05),(0,-.13,.14,.12,.08),(0,-.23,.37,.11,.08),(0,-.19,.65,.077,.074),(0,-.075,.790,.005,.006)],
 [(0,-.025,.010,.082,.05),(0,-.18,.13,.115,.08),(0,-.34,.33,.111,.084),(0,-.37,.57,.091,.076),(0,-.27,.729,.005,.006)],
 [(0,-.04,.005,.083,.05),(0,-.21,.09,.116,.08),(0,-.45,.25,.107,.085),(0,-.53,.46,.085,.074),(0,-.48,.605,.006,.008)],
 [(0,-.055,0,.085,.05),(0,-.23,.046,.117,.077),(0,-.48,.16,.109,.081),(0,-.65,.32,.085,.075),(0,-.65,.49,.005,.007)],
 [(0,-.07,-.005,.084,.05),(0,-.26,.020,.115,.075),(0,-.51,.075,.107,.077),(0,-.70,.20,.084,.063),(0,-.75,.34,.006,.007)],
]
for i,c in enumerate(feathers):loft('Fan feather %d'%i,'tail',c,tail if i%2==0 else black,N=48,sub=10)
tv=[];tf=[]
for mesh,group in parts:
    if group!='tail':continue
    off=len(tv);tv.extend(v.co.copy() for v in mesh.vertices)
    tf.extend(tuple(off+i for i in p.vertices) for p in mesh.polygons)
tree=BVHTree.FromPolygons(tv,tf)
def tailpaint(s,y,z,ry,rz,m,name='Tail painted dot',angle=0):
    vertices=[];faces=[];N=26;RINGS=4
    def point(a,b):
        yy=y+a*cos(angle)-b*sin(angle);zz=z+a*sin(angle)+b*cos(angle)
        pos,n,idx,dist=tree.ray_cast(Vector((s*.8,yy,zz)),Vector((-s,0,0)),2)
        return tuple(pos+Vector((s*.002,0,0))) if pos is not None else None
    center=point(0,0)
    if center is None:return
    vertices.append(center)
    for k in range(1,RINGS+1):
        for i in range(N):
            t=i*2*pi/N;v=point(ry*k/RINGS*cos(t),rz*k/RINGS*sin(t))
            if v is None:return
            vertices.append(v)
    faces.extend((0,1+i,1+(i+1)%N) for i in range(N))
    for j in range(RINGS-1):
        a=1+j*N;b=a+N
        faces.extend((a+i,b+i,b+(i+1)%N,a+(i+1)%N) for i in range(N))
    if s<0:faces=[tuple(reversed(f)) for f in faces]
    add(name,vertices,faces,m,'tail')
for s in (-1,1):
    for y,z,r in [(-.14,.66,.024),(-.24,.60,.023),(-.33,.56,.021),(-.43,.44,.024),(-.54,.37,.022),(-.65,.26,.023),(-.43,.28,.018),(-.59,.18,.019)]:
        tailpaint(s,y,z,r,r,dot)
    for y,z in [(-.195,.48),(-.35,.40),(-.50,.24)]:
        for i in range(5):
            a=i*2*pi/5
            tailpaint(s,y+.026*cos(a),z+.026*sin(a),.018,.021,cream,'Ivory flower petal',a)
        tailpaint(s,y,z,.017,.017,red,'Red flower centre')
    for y,z in [(-.25,.29),(-.39,.23),(-.16,.58),(-.55,.29),(-.33,.48)]:
        tailpaint(s,y,z,.019,.043,green,'Green enamel leaf',-.85)

# More substantial feet like the card. Upper thighs and shanks move from hips;
# independent feet pivot at the ankle to plant toes naturally during the stride.
for tag in ('left','right'):
    ell('Rounded upper thigh',tag,(0,0,-.025),(.100,.112,.103),black,N=40,M=25)
    loft('Golden tapered shank',tag,[(0,.003,-.104,.050,.047),(0,.015,-.147,.045,.045),(0,.010,-.204,.039,.037),(0,.024,-.251,.051,.041)],gold,N=38,sub=8)
    ft=tag+'_foot'
    ell('Broad golden foot pad',ft,(0,.032,-.015),(.077,.086,.049),gold,N=44,M=27)
    for x,y in [(-.065,.122),(0,.154),(.065,.122)]:
        loft('Smooth curved toe',ft,[(0,.023,-.010,.033,.031),(x*.65,.070,-.021,.031,.027),(x,y,-.023,.023,.022),(x,y+.018,-.025,.008,.008)],gold,N=34,sub=8)
        ell('Rounded amber nail',ft,(x,y+.009,-.020),(.020,.028,.021),nail,rx=.30,N=32,M=18)
    loft('Short rear toe',ft,[(0,.017,-.015,.028,.027),(0,-.028,-.021,.024,.021),(0,-.066,-.025,.004,.004)],gold,N=32,sub=8)

# Rig hierarchy and baked mesh layout.
def joint(name,parent=None,loc=(0,0,0),rz=0):
    n=bpy.data.objects.new(name,None);scene.collection.objects.link(n);n.parent=parent;n.location=loc;n.rotation_euler.z=rz;return n
rig=joint('Rig');body=joint('Body',rig,(0,0,.43));head=joint('Head',body,(0,.15,.195))
joints={'body':body,'head':head,'tail':joint('Tail',body,(0,-.20,.10)),
        'jaw':joint('Jaw',head,(0,.211,.253)),
        'wattle':joint('Wattles',head,(0,.232,.226)),
        'comb':joint('Comb',head,(0,.058,.416)),
        'ribbon_left':joint('RibbonLeft',head,knot_pos),
        'ribbon_right':joint('RibbonRight',head,knot_pos)}
for tag,s in [('left',-1),('right',1)]:
    capname=tag.capitalize()
    joints[tag]=joint(capname+'Leg',rig,(s*.117,.015,.305))
    joints[tag+'_foot']=joint(capname+'Foot',joints[tag],(0,.026,-.252))
    joints[tag+'_wing']=joint(capname+'Wing',body,(s*.185,.030,.045))
    socket=joint(capname+'Socket',head,(s*.116,.166,.333),-s*.79)
    joints[tag+'_socket']=socket
    joints[tag+'_eye']=joint(capname+'Eye',socket,rz=s*.30)
    joints[tag+'_lid']=joint(capname+'Lid',socket);joints[tag+'_lid'].rotation_euler.x=-.19
    joints[tag+'_brow']=joint(capname+'Brow',socket,(0,.004,.048))

groups=defaultdict(list)
for mesh,g in parts:groups[(g,mesh.materials[0].name)].append(mesh)
# One drawable mesh per joint (material surfaces grouped). Keep the ribbon band
# separate; three meshes share the same team material and can change at runtime.
bygroup=defaultdict(list)
for (g,mname),meshes in groups.items():
    bygroup[(g,mname==cloth.name)].append((mname,meshes))
for (g,iscloth),entries in bygroup.items():
    vv=[];ff=[];slots=[];indices=[]
    for mname,meshes in entries:
        slots.append(bpy.data.materials[mname]);idx=len(slots)-1
        for mesh in meshes:
            n=len(vv);vv.extend(tuple(v.co) for v in mesh.vertices)
            ff.extend(tuple(n+i for i in p.vertices) for p in mesh.polygons)
            indices.extend([idx]*len(mesh.polygons))
    name=('TeamRibbon' if g=='head' else joints[g].name+'Cloth') if iscloth else joints[g].name+'Mesh'
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vv,[],ff);mesh.update()
    for m in slots:mesh.materials.append(m)
    for p,idx in zip(mesh.polygons,indices):p.use_smooth=True;p.material_index=idx
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj);obj.parent=joints[g]

destination=ROOT/'godot'/'assets'/'galo.glb'
if '--preview-only' not in sys.argv:
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_animations=False,export_materials='EXPORT',export_yup=True)
    print('GODOT GLB',destination,destination.stat().st_size,flush=True)
if '--preview' in sys.argv or '--preview-only' in sys.argv:
    scene.render.engine='CYCLES';scene.cycles.samples=44;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5
    scene.render.resolution_x=850;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.13,.24,.34,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.48
    def aim(obj,point):obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
    def area(name,loc,energy,color,size):
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=color;data.shape='DISK';data.size=size
        o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;aim(o,(0,0,.65))
    area('Warm softbox',(-2.2,3.8,4.0),330,(1,.83,.62),2.6)
    area('Cool rim',(3.0,-2.5,2.4),430,(.44,.72,1),2.2)
    area('Soft frontal fill',(3,3,2),120,(.66,.85,1),2.5)
    area('White upper reflection',(-.4,-1,4),160,(1,1,1),1.6)
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.005))
    ground=bpy.context.object;ground.data.materials.append(mat('Preview slate','#264858',.7,0))
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.82
    for name,pos in [('portrait',(3.2,2.6,1.55)),('front',(0,4.5,1.35)),('back',(2.5,-3.6,1.6)),('blink',(3.2,2.6,1.55)),('peck',(3.2,2.6,1.55))]:
        for tag,sgn in [('left',-1),('right',1)]:
            leg=joints[tag];foot=joints[tag+'_foot']
            leg.rotation_euler.x=-sgn*.26 if name=='portrait' else 0
            leg.location.z=.307 if name!='portrait' else .305+.015*(sgn==-1)
            foot.rotation_euler.x=-leg.rotation_euler.x*.78
        for tag in ('left','right'):
            joints[tag+'_lid'].rotation_euler.x=-1.44 if name=='blink' else -.19
        if name=='peck':
            body.rotation_euler.x=-.55;head.rotation_euler.x=-.75
            joints['jaw'].rotation_euler.x=-.40
        cam.location=pos;aim(cam,(0,-.10,.67));scene.render.filepath=str(OUT/(name+'.png'));bpy.ops.render.render(write_still=True)
