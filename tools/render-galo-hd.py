"""Portugal Royale – original high-poly ceramic rooster. Blender 4.x offline renderer.
Run: blender -b -t 9 --python tools/render-galo-hd.py -- [--preview]
Render tiles in batches with linked geometry and consistent orthographic lighting.
"""
import bpy, math, sys, os, time
from mathutils import Vector, Matrix
from math import sin,cos,pi,sqrt
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ.get("GALO_RENDER_DIR","/tmp/galo-hd"))
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.samples=20
scene.cycles.use_denoising=False; scene.cycles.max_bounces=3
scene.cycles.diffuse_bounces=1; scene.cycles.glossy_bounces=2
scene.cycles.transmission_bounces=0; scene.cycles.use_adaptive_sampling=True
scene.cycles.adaptive_threshold=.075
scene.render.film_transparent=True; scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGBA'; scene.render.image_settings.color_depth='8'
scene.render.resolution_percentage=100
scene.world.color=(.28,.28,.28)
scene.world.use_nodes=True
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.48,.57,.72,1)
scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.55
scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.35
def rgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)
def mat(name,h,rough=.27,metal=0,coat=.45):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb(h),1);p.inputs['Roughness'].default_value=rough
    p.inputs['Metallic'].default_value=metal;p.inputs['Coat Weight'].default_value=coat
    p.inputs['Coat Roughness'].default_value=.19
    return m
black=mat('Obsidian glaze','#242936',.29,0,.62)
wing=mat('Blue-black porcelain','#323c4a',.27,0,.6)
tail=mat('Indigo glazed tail','#303440',.25,0,.65)
red=mat('Vermilion enamel','#dc253b',.26,0,.53)
darkred=mat('Crimson relief','#9c172c',.29,0,.5)
warmred=mat('Coral enamel','#f15445',.29,0,.43)
gold=mat('Honey ceramic','#ffb82d',.29,.13,.48)
ochre=mat('Golden brown','#b86c1c',.3,.12,.43)
cream=mat('Ivory slip','#fff0ca',.33,0,.32)
green=mat('Emerald slip','#29ae65',.31,0,.34)
turq=mat('Turquoise slip','#43c2b9',.32,0,.35)
iris=mat('Amber iris','#e3a32b',.23,.1,.4)
pupil=mat('Black eye','#090b15',.12,0,.6)
teamBlue=mat('Blue silk ribbon','#2789f4',.50,0,.16)
teamRed=mat('Red silk ribbon','#ef3648',.50,0,.16)
teamMat=teamBlue
parts=[]
def add(name,verts,faces,material,group):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update()
    mesh.materials.append(material)
    for p in mesh.polygons:p.use_smooth=True
    parts.append((mesh,group,material==teamBlue))
    return mesh
# High-resolution parametric ellipsoids. Coordinates in a rooster's local joint space,
# x is left/right, y is forward, z is up. Convert y to Blender's camera-facing -Y.
def ell(name,group,cen,r,material,rx=0,ry=0,rz=0,N=32,M=18):
    rot=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')
    vv=[]
    for j in range(M+1):
        a=pi*j/M
        for i in range(N):
            b=2*pi*i/N
            v=rot@Vector((r[0]*sin(a)*cos(b),r[1]*sin(a)*sin(b),r[2]*cos(a)))
            vv.append(tuple(v+Vector(cen)))
    ff=[(j*N+i,(j+1)*N+i,(j+1)*N+(i+1)%N,j*N+(i+1)%N) for j in range(M) for i in range(N)]
    return add(name,vv,ff,material,group)
# Organic curved, tapered loft, smoothed by Catmull-Rom interpolation; cross section
# lies in the normal plane to the drawn centreline.
def loft(name,group,ctl,material,N=24,sub=5):
    rows=[]
    for i in range(len(ctl)-1):
        a,b,c,d=[ctl[min(len(ctl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub; rows.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t**3) for k in range(5)))
    rows.append(ctl[-1]);vv=[];ff=[]
    for j,row in enumerate(rows):
        p=Vector(row[:3]); tangent=Vector(rows[min(len(rows)-1,j+1)][:3])-Vector(rows[max(0,j-1)][:3]);tangent.normalize()
        cross=Vector((1,0,0));cross=(cross-tangent*cross.dot(tangent)).normalized()
        other=tangent.cross(cross).normalized()
        for i in range(N):
            a=2*pi*i/N;vv.append(tuple(p+cross*max(.001,row[3])*cos(a)+other*max(.001,row[4])*sin(a)))
    for j in range(len(rows)-1):
        for i in range(N):ff.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    ff.extend([tuple(range(N-1,-1,-1)),tuple((len(rows)-1)*N+i for i in range(N))])
    return add(name,vv,ff,material,group)
# Bellied body and chest. All decorative painting follows the actual porcelain curve.
ell('Rounded ceramic body','body',(0,-.015,.035),(.277,.320,.25),black,N=64,M=36)
neck=loft('Sculpted bowed neck','head',[(0,-.05,-.13,.14,.15),(0,-.025,-.005,.148,.132),(0,.035,.15,.113,.112),(0,.08,.28,.097,.098),(0,.095,.34,.06,.062)],black,N=48,sub=8)
# Team ribbon hugs the neck's actual curved surface and follows the head joint.
# There is intentionally no team colour on the legs. A narrow, softly rolled
# cloth edge and a small front knot keep the full 360-degree band readable.
from mathutils.bvhtree import BVHTree
neck_tree=BVHTree.FromPolygons([v.co.copy() for v in neck.vertices],
    [tuple(p.vertices) for p in neck.polygons],all_triangles=False)
def ribbon_surface(a,z,lift):
    radial=Vector((cos(a),sin(a),0))
    origin=Vector((0,.026,z))+radial*.5
    co,normal,idx,dist=neck_tree.ray_cast(origin,-radial,1.0)
    if co is None:raise RuntimeError('Ribbon projection missed neck')
    return tuple(co+radial*lift)
rv=[];rf=[];RN=96;RM=14
for j in range(RM+1):
    t=j/RM
    for i in range(RN):
        a=i*2*pi/RN
        # The ribbon is 8 cm wide in model space; soft folds are sculpted in.
        z=.126+(t-.5)*.084+.003*sin(2*a)+.002*cos(5*a)
        lift=.004+.0035*sin(pi*t)+.002*cos(6*a)*sin(pi*t)**2
        rv.append(ribbon_surface(a,z,lift))
for j in range(RM):
    for i in range(RN):
        rf.append((j*RN+i,j*RN+(i+1)%RN,(j+1)*RN+(i+1)%RN,(j+1)*RN+i))
add('Continuous satin neck ribbon',rv,rf,teamBlue,'head')
# Tiny tied ends at the front sit beneath the wattle, still on the same joint.
kx,ky,kz=ribbon_surface(pi/2,.116,.012)
ell('Ribbon knot','head',(kx,ky,kz),(.034,.024,.029),teamBlue,N=32,M=18)
for sign in (-1,1):
    loft('Folded ribbon end','head',[(sign*.012,ky,.112,.021,.009),(sign*.041,ky+.004,.086,.029,.010),(sign*.060,ky-.006,.048,.027,.008),(sign*.064,ky-.013,.038,.007,.004)],teamBlue,N=24,sub=6)
ell('Expressive head','head',(0,.10,.305),(.122,.142,.118),black,N=48,M=28)
# Beak: real curvature, not a low-poly cone.
loft('Sculpted golden upper bill','head',[(0,.195,.319,.071,.061),(0,.24,.307,.06,.049),(0,.30,.286,.041,.033),(0,.35,.264,.006,.007)],gold,N=40,sub=8)
loft('Lower bill','head',[(0,.198,.274,.051,.030),(0,.25,.251,.041,.022),(0,.318,.259,.004,.005)],ochre,N=32,sub=7)
ell('Red hanging wattle','head',(0,.194,.204),(.067,.042,.080),red,rx=.2,N=36,M=22)
for s in [-1,1]:
    ell('Wattle lobe','head',(s*.039,.188,.19),(.036,.039,.060),darkred,rx=-.13)
# Broad, individually sculpted rounded lobes, all united at the base.
ell('Comb base','head',(0,.068,.402),(.045,.15,.047),darkred,N=48,M=25)
for y,z,ryy,rzz,rot in [(-.055,.44,.060,.079,-.34),(.007,.485,.053,.098,-.18),(.072,.511,.052,.095,.08),(.131,.468,.055,.073,.3),(.176,.429,.043,.045,.34)]:
    ell('Curved red crest','head',(0,y,z),(.041,ryy,rzz),red,rx=rot,N=40,M=25)
# lively amber eyes, with sculpted brow and a little nostril.
for s in [-1,1]:
    ell('Golden eye plate','head',(s*.096,.162,.336),(.041,.064,.067),ochre,rz=-s*.32)
    ell('Ivory eye','head',(s*.121,.175,.342),(.034,.051,.055),cream,rz=-s*.30)
    ell('Amber iris','head',(s*.143,.194,.341),(.022,.035,.041),iris,rz=-s*.38)
    ell('Glossy pupil','head',(s*.155,.202,.343),(.014,.023,.030),pupil,rz=-s*.38)
    ell('Catchlight','head',(s*.165,.207,.357),(.005,.010,.011),cream,rz=-s*.36,N=18,M=12)
    ell('Determined eyebrow','head',(s*.119,.163,.391),(.034,.066,.020),black,rx=s*.02,rz=-s*.32,N=32,M=16)
    ell('Nostril','head',(s*.057,.251,.319),(.008,.015,.006),ochre,rz=-s*.30,N=16,M=10)
# Wing relief. The small rounded scallops flow backwards and make a feather-shaped edge.
for s in [-1,1]:
    ell('Wing enamel','body',(s*.185,-.025,.035),(.116,.250,.186),wing,N=48,M=30)
    for i in range(3):
        ell('Wing scallop','body',(s*(.22-.016*i),-.17+.085*i,-.063-.021*i),(.069,.11,.053),wing,rx=-.26,N=28,M=18)
    # Paint the curved wing surface. For crisp arcs, tessellate the solid motif in rings.
    def surface(y,z,lift):
        u=(y+.025)/.250;v=(z-.035)/.186
        return s*(.185+.116*sqrt(max(.025,1-u*u-v*v))+lift)
    def decal(name,points,origin,scale,material,lift=.0018):
        cy,cz=origin;vv=[];n=len(points);rings=8
        vv.append((surface(cy,cz,lift),cy,cz))
        for j in range(1,rings+1):
            t=j/rings
            for y,z in points:
                yy=cy+y*scale*t;zz=cz+z*scale*t;vv.append((surface(yy,zz,lift),yy,zz))
        ff=[(0,1+i,1+(i+1)%n) for i in range(n)]
        for j in range(rings-1):
            a=1+j*n;b=a+n
            for i in range(n):ff.append((a+i,b+i,b+(i+1)%n,a+(i+1)%n))
        if s<0:ff=[tuple(reversed(f)) for f in ff]
        add(name,vv,ff,material,'body')
    heart=[(16*sin(t)**3/18,(13*cos(t)-5*cos(2*t)-2*cos(3*t)-cos(4*t))/18) for t in [i*2*pi/96 for i in range(96)]]
    decal('Ivory heart outline',heart,(-.024,.042),.153,cream,.003)
    decal('Red heart',heart,(-.024,.042),.131,red,.005)
    def dot(y,z,r,m):
        decal('Painted blossom dot',[(cos(i*2*pi/28),sin(i*2*pi/28)) for i in range(28)],(y,z),r,m,.004)
    for y,z in [(-.16,.128),(.118,.132),(-.176,-.01),(.14,-.018),(-.113,-.083),(.063,-.103)]:
        dot(y,z,.017,gold)
    for y,z in [(-.097,.161),(.051,.165),(-.159,.062),(.164,.059)]: dot(y,z,.010,cream)
    # Flower and two ornamental leaves, placed below the heart.
    for y,z,q in [(-.13,-.055,-.5),(.112,-.055,.5)]:
        pts=[(0,-1),(-.32,-.4),(-.38,.2),(0,1),(.38,.2),(.32,-.4)]
        decal('Green decorative leaf',[(a*cos(q)-b*sin(q),a*sin(q)+b*cos(q)) for a,b in pts],(y,z),.045,green)
# layered tail feathers. Deliberately rounded and thick sculpture, not slabs.
# The stylized fan curves outward through six gently overlapping lacquered plumes.
feathers=[
 ([(-.018,-.015,.0,.08,.05),(-.035,-.16,.13,.10,.078),(-.045,-.26,.34,.085,.078),(-.02,-.25,.57,.064,.065),(-.01,-.16,.666,.006,.008)],tail),
 ([(0,-.04,.015,.075,.05),(0,-.20,.12,.105,.08),(0,-.36,.28,.092,.078),(0,-.40,.48,.074,.068),(0,-.34,.625,.007,.008)],black),
 ([(0,-.05,.02,.080,.045),(0,-.22,.08,.11,.077),(0,-.42,.19,.099,.085),(0,-.53,.35,.078,.073),(0,-.52,.49,.006,.007)],tail),
 ([(0,-.07,.01,.078,.05),(0,-.23,.04,.11,.07),(0,-.43,.10,.103,.071),(0,-.59,.22,.077,.064),(0,-.65,.33,.007,.008)],black),
 ([(0,-.05,.0,.08,.04),(0,-.24,.015,.11,.064),(0,-.45,.035,.095,.069),(0,-.62,.105,.069,.056),(0,-.69,.195,.006,.009)],tail),
]
for i,(ctl,m) in enumerate(feathers):
    loft('Curved tail plume %d'%i,'tail',ctl,m,N=44,sub=9)
# Surface-projected porcelain paint, not floating decorations.
from mathutils.bvhtree import BVHTree
tv=[];tf=[]
for mesh,group,_ in parts:
    if group!='tail':continue
    off=len(tv);tv.extend(v.co.copy() for v in mesh.vertices)
    tf.extend(tuple(off+i for i in p.vertices) for p in mesh.polygons)
tree=BVHTree.FromPolygons(tv,tf,all_triangles=False)
def tailpaint(s,y,z,ry,rz,m,name='Tail painted dot',angle=0):
    vertices=[];faces=[];N=32;R=5
    def point(a,b):
        yy=y+a*cos(angle)-b*sin(angle);zz=z+a*sin(angle)+b*cos(angle)
        pos,n,idx,dist=tree.ray_cast(Vector((s*.8,yy,zz)),Vector((-s,0,0)),2)
        return tuple(pos+Vector((s*.0017,0,0))) if pos is not None else None
    center=point(0,0)
    if center is None:return
    vertices.append(center)
    for k in range(1,R+1):
        for i in range(N):
            t=i*2*pi/N;v=point(ry*k/R*cos(t),rz*k/R*sin(t))
            if v is None:return
            vertices.append(v)
    faces.extend((0,1+i,1+(i+1)%N) for i in range(N))
    for j in range(R-1):
        a=1+j*N;b=a+N
        faces.extend((a+i,b+i,b+(i+1)%N,a+(i+1)%N) for i in range(N))
    if s<0:faces=[tuple(reversed(f)) for f in faces]
    add(name,vertices,faces,m,'tail')
for s in [-1,1]:
    for y,z,r in [(-.18,.48,.015),(-.27,.39,.015),(-.365,.475,.017),(-.45,.32,.017),(-.565,.175,.014),(-.585,.115,.012),(-.28,.535,.013),(-.49,.38,.012)]:
        tailpaint(s,y,z,r,r,gold)
    for y,z in [(-.23,.365),(-.355,.27),(-.46,.17)]:
        for i in range(5):
            a=i*2*pi/5
            tailpaint(s,y+.021*cos(a),z+.021*sin(a),.014,.016,cream,'Ivory flower petal',a)
        tailpaint(s,y,z,.015,.015,red,'Red flower centre')
    for y,z in [(-.27,.19),(-.40,.11),(-.14,.31),(-.48,.24),(-.30,.46)]:
        tailpaint(s,y,z,.017,.031,green,'Green painted leaf',-.65)
# Feet – identical golden ceramic on both teams.
for side in ('left','right'):
    ell('Feathered thigh',side,(0,0,-.003),(.086,.090,.096),black,N=32,M=20)
    loft('Golden shank',side,[(0,0,-.055,.042,.043),(0,.012,-.13,.036,.038),(0,.011,-.21,.029,.035),(0,.025,-.257,.052,.036)],gold,N=28,sub=7)
    ell('Foot pad',side,(0,.033,-.266),(.065,.067,.037),gold,N=32,M=20)
    for x,y in [(-.05,.103),(0,.129),(.05,.103)]:
        loft('Rounded toe',side,[(0,.026,-.267,.026,.026),(x*.6,.066,-.277,.026,.024),(x,y,-.278,.018,.018),(x,y+.018,-.276,.003,.004)],gold,N=24,sub=6)
        ell('Toe tip',side,(x,y+.01,-.278),(.016,.017,.015),ochre,N=18,M=10)
# Common rig, exactly the timing and pose values of the prior approved animation.
def translate(v):return Matrix.Translation(Vector(v))
def r(axis,a):return Matrix.Rotation(a,4,axis)
def pose(c,d):
    walk=c<12;idle=12<=c<16
    w=c/12*2*pi if walk else (c-12)/4*2*pi if idle else 0
    b=f=0
    if c>=16:
        t=(c-16)*.36/7
        if t<.13:b=1-(1-t/.13)**2
        elif t<.19:b=1-(t-.13)/.06;f=(t-.13)/.06
        elif t<.25:f=1
        elif t<.36:q=(t-.25)/(.36-.25); f=1-q*q*(3-2*q)
    stride=sin(w) if walk else 0
    bounce=.018+.024*abs(stride) if walk else 0
    # Pose in x,forward,z coordinates; use same joint transforms converted to Blender axes.
    base=translate((0,0,bounce/1.62))
    body=base@translate((0,0,.42))@r('X',.3*b-.55*f)@r('Y',-stride*.045)
    head=body@translate((0,.13+(sin(w*2)*.025 if walk else 0),.20))@r('X',.3*b-.75*f)@r('Z',-sin(w)*.22 if idle else 0)
    tail=body@translate((0,-.17,.10))@r('Y',-sin(w)*.075)
    p={'body':body,'head':head,'tail':tail}
    for side,sign,x in [('left',1,-.095),('right',-1,.095)]:
        a=stride*sign*.64; y=.30
        if walk:
            sole=-.30*cos(a)-.068*sin(a)
            y=-sole-bounce/1.62+.092*max(0,-cos(w)*sign)
        p[side]=base@translate((x,.02,y))@r('X',-a)
    # Mirror forward axis and rotate the entire rooster around up; 0 faces the viewer.
    flip=Matrix.Diagonal((1,-1,1,1))
    transform=r('Z',d*2*pi/16)@flip@Matrix.Scale(1.62,4)
    return {k:transform@v for k,v in p.items()}
# Merge each part by group and material to limit scene objects and preserve mesh normals.
from collections import defaultdict
groups=defaultdict(list)
for mesh,g,is_team in parts:groups[(g,is_team,mesh.materials[0].name)].append(mesh)
merged=[]
for (g,it,m),meshes in groups.items():
    verts=[];faces=[]
    for mesh in meshes:
        n=len(verts);verts.extend(tuple(v.co) for v in mesh.vertices)
        faces.extend(tuple(n+i for i in p.vertices) for p in mesh.polygons)
    mesh=bpy.data.meshes.new(g+' '+m);mesh.from_pydata(verts,[],faces);mesh.update();mesh.materials.append(bpy.data.materials[m])
    for p in mesh.polygons:p.use_smooth=True
    merged.append((mesh,g,it))
# Native game export: preserve the exact joint hierarchy and mesh geometry.
# Blender's glTF exporter converts X,Y(front),Z(up) to Godot X,Y(up),-Z(front).
if '--godot' in sys.argv:
    destination=ROOT/'godot'/'assets'/'galo.glb'
    destination.parent.mkdir(parents=True,exist_ok=True)
    def joint(name,parent=None,loc=(0,0,0)):
        node=bpy.data.objects.new(name,None);scene.collection.objects.link(node)
        node.parent=parent;node.location=loc
        return node
    rig=joint('Rig')
    body=joint('Body',rig,(0,0,.42))
    joints={'body':body,'head':joint('Head',body,(0,.13,.20)),
            'tail':joint('Tail',body,(0,-.17,.10)),
            'left':joint('LeftLeg',rig,(-.095,.02,.30)),
            'right':joint('RightLeg',rig,(.095,.02,.30))}
    # Merge material groups into one drawable object per joint, with one
    # separate mesh for the team ribbon. The material is set at runtime.
    for group in joints:
        for is_ribbon in (False,True):
            source=[(m,it) for m,g,it in merged if g==group and it==is_ribbon]
            if not source:continue
            verts=[];faces=[];slots=[];indices=[]
            for mesh,_ in source:
                off=len(verts);verts.extend(tuple(v.co) for v in mesh.vertices)
                faces.extend(tuple(off+i for i in p.vertices) for p in mesh.polygons)
                slots.append(mesh.materials[0]);indices.extend([len(slots)-1]*len(mesh.polygons))
            mesh=bpy.data.meshes.new(group+'Ribbon' if is_ribbon else group+'Geometry')
            mesh.from_pydata(verts,[],faces);mesh.update()
            for material in slots:mesh.materials.append(material)
            for poly,idx in zip(mesh.polygons,indices):poly.use_smooth=True;poly.material_index=idx
            obj=bpy.data.objects.new('TeamRibbon' if is_ribbon else group.capitalize()+'Mesh',mesh)
            scene.collection.objects.link(obj);obj.parent=joints[group]
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_animations=False,export_materials='EXPORT',export_yup=True)
    print('GODOT GLB',destination,destination.stat().st_size,flush=True)
    sys.exit(0)
# Orthographic camera/elevation exactly matching the previous sprite projection.
elev=.53
UP=Vector((0,sin(elev),cos(elev))); RIGHT=Vector((1,0,0)); CAM=Vector((0,-cos(elev),sin(elev)))
bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.type='ORTHO'
camera.rotation_euler=(-CAM).to_track_quat('-Z','Y').to_euler()
# Three broad directional light sources, identical across atlas cells.
def sun(name,direction,energy,color,angle):
    data=bpy.data.lights.new(name,'SUN');data.energy=energy;data.color=color;data.angle=angle
    o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
sun('Warm soft key',(0.55,.65,-1),2.65,(1,.89,.73),.31)
sun('Cool fill',(-.75,.65,-.3),1.05,(.65,.82,1),.45)
sun('Porcelain edge',(-.35,-.65,-.75),2.2,(.79,.89,1),.22)
# Each tile is 272 x 288 at double previous density, same world size & anchor.
W,H,PPU,AX,AY=272,288,88,136,224
# Separation in camera-depth alternates to avoid neighboring figures casting shadows.
def sheet(team,frames,cols,rows,filename,preview=False):
    for o in list(scene.objects):
        if o.name.startswith('tile_'):bpy.data.objects.remove(o,do_unlink=True)
    for i,(d,c) in enumerate(frames):
        x=i%cols;y=i//cols
        shift=RIGHT*((x+.5-cols/2)*W/PPU)+UP*((rows/2-y-.5)*H/PPU+(AY-H/2)/PPU*-1)
        # tilt depth so far-separated tile poses do not shadow one another
        shift+=CAM*((x%2)*.08+(y%2)*.08)
        pp=pose(c,d)
        for mesh,group,is_team in merged:
            o=bpy.data.objects.new('tile_'+str(i),mesh);scene.collection.objects.link(o);o.matrix_world=translate(shift)@pp[group]
            if is_team and team:
                o.material_slots[0].link='OBJECT';o.material_slots[0].material=teamRed
    camera.location=CAM*40
    camera.data.ortho_scale=cols*W/PPU
    scene.render.resolution_x=cols*W;scene.render.resolution_y=rows*H
    if preview:
        scene.render.resolution_x*=2;scene.render.resolution_y*=2
        scene.cycles.samples=48
    scene.render.filepath=str(filename)
    bpy.ops.render.render(write_still=True)
    print('SHEET',filename,flush=True)
if '--preview' in sys.argv:
    sheet(0,[(2,12),(4,12),(0,12),(8,12),(12,12),(4,3),(4,9),(4,21)],4,2,OUT/'preview.png',True)
else:
    # Render one 24-frame direction per batch. 6 x 4 keeps memory bounded.
    for team in (0,1):
        for d in range(16):
            path=OUT/f'{team}-{d:02d}.png'
            if path.exists():continue
            sheet(team,[(d,c) for c in range(24)],6,4,path)
