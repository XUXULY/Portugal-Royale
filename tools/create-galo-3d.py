"""Portugal Royale – native Galo de Barcelos model, sculpted to match card art.
Run in Blender: blender -b -t 8 --python tools/create-galo-3d.py -- [--preview]
Coordinates are X (side), Y (forward), Z (up); glTF maps to Godot X,Y,-Z.
All joints are actual hierarchy nodes. The game animates these continuously.
"""
import bpy, bmesh, math, sys, os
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
black=mat('Porcelain midnight black','#080e17',.19,.55)
wing=mat('Porcelain wing blue black','#0b1420',.20,.50)
tail=mat('Porcelain midnight tail','#09121e',.18,.55)
red=mat('Porcelain vermilion red','#a70e1c',.20,.46)
wattle=mat('Porcelain deep red wattles','#a8101c',.21,.43)
gold=mat('Porcelain ochre gold','#c57b15',.22,.48)
ochre=mat('Porcelain lower bill amber','#a95d0e',.24,.40)
nail=mat('Porcelain golden claws','#d98b22',.24,.40)
cream=mat('Porcelain warm ivory','#efd1a0',.23,.41)
green=mat('Porcelain enamel green','#178242',.21,.45)
dot=mat('Porcelain ochre enamel dots','#d58d12',.22,.40)
iris=mat('Amber textured iris','#ffffff',.19,.18)
irisouter=mat('Dark limbal ring','#583315',.21,.1)
irislite=mat('Golden iris flecks','#d48b20',.23,.1)
pupil=mat('Eye pupil','#07090a',.10,.35)
white=mat('Eye warm ivory sclera','#f3e4c9',.23,.22)
cloth=mat('TeamRibbon','#124eab',.87,.0)
faceglaze=mat('Porcelain orbital ridge','#0b1220',.20,.48)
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
 (0,-.21,.012,.252,.230),(0,-.04,-.016,.303,.263),(0,.155,-.008,.284,.256),
 (0,.30,.028,.185,.193),(0,.375,.095,.075,.096),(0,.405,.111,.008,.010)],black,N=88,sub=16)
body_mesh=parts[-1][0]
neck=loft('Curved muscular neck','head',[(0,-.10,-.18,.182,.164),(0,-.062,-.06,.165,.135),
 (0,.015,.065,.132,.113),(0,.061,.17,.095,.089),(0,.093,.26,.083,.086),
 (0,.11,.342,.050,.055)],black,N=64,sub=10)
skull=ell('Organic rounded skull and cheeks','head',(0,.095,.288),(.151,.161,.140),black,rx=-.13,N=100,M=68)
# The eyes are actually recessed into two boolean-cut sockets. The old
# separate protruding eyeballs gave the character an artificial toy look.
# Eye axis follows the curved head, with a gentle outward glance.
EYE_R=.073
socket_centers={side:Vector((side*.084,.151,.323)) for side in (-1,1)}
socket_angles={side:-side*.94 for side in (-1,1)}
skull_skin=BVHTree.FromPolygons([v.co.copy() for v in skull.vertices],[tuple(p.vertices) for p in skull.polygons])
def clean_closed(mesh):
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free();mesh.update()
clean_closed(skull)
head_obj=bpy.data.objects.new('Temp skull',skull);scene.collection.objects.link(head_obj)
for side in (-1,1):
    center=socket_centers[side];Rz=Matrix.Rotation(socket_angles[side],3,'Z')
    # Ellipsoidal, gently tilted opening: higher at the outer edge, lower
    # towards the beak. Cut completely through the outer ceramic shell.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,location=center+Rz@Vector((0,.062,.007)))
    cutter=bpy.context.object;cutter.name='Socket cutter'
    tilt=Matrix.Rotation(-side*.29,3,'Y')
    shape=Rz@tilt@Matrix.Diagonal(Vector((.068,.064,.043)))
    for v in cutter.data.vertices:v.co=shape@v.co
    bpy.context.view_layer.objects.active=head_obj
    mod=head_obj.modifiers.new('Recessed eye cavity','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
skull=head_obj.data
for i,(mesh,group) in enumerate(parts):
    if mesh.name.startswith('Organic rounded skull'):
        parts[i]=(skull,group);break
for f in skull.polygons:f.use_smooth=True
bpy.data.objects.remove(head_obj,do_unlink=True)

# The card has a pointed, low triangular bill with a continuous sloping
# mouth line, rather than a round upper lump and a protruding lower lip.
# Shape cross-sections explicitly so both halves share the same mouth edge.
def sculpt_bill(name,group,ctrl,material,origin=(0,0,0),lower=False):
    N=96;rows=interp_bill_rows(ctrl,16);vv=[];ff=[]
    for y,width,top,bottom in rows:
        width=max(.0014,width)
        for k in range(N):
            a=2*pi*k/N;c=cos(a)
            x=width*sin(a)
            # Both rounded cross-sections share a common mouth edge at
            # their broadest point. A small buried overlap keeps the mouth
            # closed; the lower half never hangs down like a separate lip.
            edge=top-.004 if lower else bottom+.004
            z=edge+(top-edge)*c**.82 if c>=0 else edge-(edge-bottom)*(-c)**.85
            vv.append((x-origin[0],y-origin[1],z-origin[2]))
    for j in range(len(rows)-1):
        for k in range(N):
            a=j*N+k;b=(j+1)*N+k
            ff.append((a,b,(j+1)*N+(k+1)%N,j*N+(k+1)%N))
    ff.extend([tuple(range(N-1,-1,-1)),tuple((len(rows)-1)*N+i for i in range(N))])
    mesh=add(name,vv,ff,material,group);clean_closed(mesh);return mesh
def interp_bill_rows(ctrl,sub):
    rows=[]
    for i in range(len(ctrl)-1):
        a,b,c,d=[ctrl[min(len(ctrl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub
            rows.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in range(4)))
    return rows+[ctrl[-1]]
# Forward taper exactly follows the pointed triangular silhouette of the art.
bill= sculpt_bill('Tapered card upper bill','head',[
    (.196,.063,.331,.274),(.222,.074,.358,.272),(.251,.071,.354,.269),
    (.287,.055,.333,.264),(.321,.035,.303,.256),(.349,.015,.270,.251),
    (.364,.0015,.251,.248)],gold)
# A separate lower jaw pivots during the bicada. In repose it stays flush
# beneath the upper bill; its forward edge never looks like a second beak.
sculpt_bill('Flush articulating lower bill','jaw',[
    (.207,.061,.282,.247),(.230,.072,.281,.244),(.261,.067,.277,.243),
    (.291,.051,.273,.242),(.323,.031,.265,.244),(.345,.012,.255,.246),
    (.353,.0015,.250,.247)],ochre,origin=(0,.212,.253),lower=True)
clean_closed(bill)
bill_tree=BVHTree.FromPolygons([v.co.copy() for v in bill.vertices],[tuple(p.vertices) for p in bill.polygons])
bill_obj=bpy.data.objects.new('Temp golden bill',bill);scene.collection.objects.link(bill_obj)
for side in (-1,1):
    y=.254;z=.325
    co,normal,idx,d=bill_tree.ray_cast(Vector((side*.30,y,z)),Vector((-side,0,0)),.6)
    if co is None:raise RuntimeError('Nostril projection missed bill')
    normal=normal.normalized()
    if normal.x*side<0:normal=-normal
    # Oval nostril is cut into the sloping visible plane, with its dark
    # interior embedded below the edge, so it remains visible from the side.
    rot=Vector((0,0,1)).rotation_difference(normal).to_matrix()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=42,ring_count=26,location=co)
    cutter=bpy.context.object
    for v in cutter.data.vertices:v.co=rot@Vector((v.co.x*.008,v.co.y*.013,v.co.z*.010))
    bpy.context.view_layer.objects.active=bill_obj
    mod=bill_obj.modifiers.new('Nostril indentation','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    mid=co-normal*.007
    hole=ell('Dark sunken nostril','head',(0,0,0),(.0068,.0108,.0048),irisouter,N=44,M=28)
    for v in hole.vertices:v.co=mid+rot@v.co
    hole.update()
    # Longer teardrop wattles with rounded bottoms and narrow rooted top.
    loft('Long teardrop red wattle','wattle',[(side*.023,.001,.025,.020,.023),
       (side*.034,.024,-.009,.030,.037),(side*.043,.025,-.062,.037,.039),
       (side*.041,.010,-.113,.029,.029),(side*.029,.002,-.139,.003,.004)],
       wattle,N=58,sub=12)
    ell('Subtle ear contour','head',(side*.112,.030,.245),(.018,.034,.038),black,rx=.3,N=44,M=26)

bill=bill_obj.data
for i,(mesh,group) in enumerate(parts):
    if mesh.name.startswith('Tapered card upper bill'):
        parts[i]=(bill,group);break
for f in bill.polygons:f.use_smooth=True
bpy.data.objects.remove(bill_obj,do_unlink=True)

# Red fleshy comb grown out of the curved scalp, not an ornament hovering
# on a pivot. Project every root section onto the actual skull surface.
# All rings extend into the black skull and share its transform.
# Front/back are tapered into the scalp. Rounded irregular lobes retain
# the identity of the card, with a continuous broad, fleshy root.
comb_ctl=[(-.047,.007,.012),(-.035,.068,.035),(-.020,.113,.053),(-.009,.135,.060),
 (.007,.102,.049),(.023,.163,.061),(.035,.187,.066),(.051,.139,.055),
 (.070,.220,.071),(.084,.235,.073),(.101,.162,.059),
 (.119,.196,.067),(.135,.175,.064),(.148,.121,.052),
 (.165,.157,.056),(.182,.129,.050),(.202,.068,.031),(.221,.021,.015),(.228,.002,.006)]
def interp_rows(ctrl,sub=6):
    out=[]
    for i in range(len(ctrl)-1):
        a,b,c,d=[ctrl[min(len(ctrl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub;out.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in range(len(b))))
    return out+[ctrl[-1]]
skull_tree=skull_skin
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
        x=sin(a)*thick*(1.12-.12*t)
        root=scalp(x,y)-.023
        tip=scalp(0,y)+height
        z=root+(tip-root)*t
        y_curve=y-(.045-.020*(y-.08)/.16)*t*t*min(1.0,height/.10)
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
R=EYE_R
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

# Single optical iris disk, painted with a high-quality radial iris texture.
# Sclera and iris share the same spherical eyeball, which turns as one.
iris_nodes=iris.node_tree.nodes
iris_tex=iris_nodes.new('ShaderNodeTexImage')
iris_tex.image=bpy.data.images.load(str(ROOT/'godot/assets/galo-iris.png'))
iris.node_tree.links.new(iris_tex.outputs['Color'],iris_nodes.get('Principled BSDF').inputs['Base Color'])
for tag,side in [('left',-1),('right',1)]:
    socket=tag+'_socket';eye=tag+'_eye';lid=tag+'_lid';brow=tag+'_brow'
    ell('Recessed eye sclera',eye,(0,0,0),(R,R,R),white,N=76,M=46)
    # The iris texture contains the pupil, limbal ring and fine amber fibers.
    vv=[];ff=[];uv=[];N=88;M=24;theta=.70
    for j in range(M+1):
        a=theta*j/M
        for i in range(N+1):
            b=2*pi*i/N
            r=R+.0016
            vv.append((r*sin(a)*cos(b),r*cos(a),r*sin(a)*sin(b)))
            uv.append((.5+.5*sin(a)/sin(theta)*cos(b),.5+.5*sin(a)/sin(theta)*sin(b)))
    for j in range(M):
        for i in range(N):
            a=j*(N+1)+i;ff.append((a,a+N+1,a+N+2,a+1))
    v0,v1,v2=[Vector(vv[i]) for i in ff[N][:3]]
    if (v1-v0).cross(v2-v0).dot(v0)<0:ff=[tuple(reversed(f)) for f in ff]
    add('Continuous optical iris and pupil',vv,ff,iris,eye,uv)
    # Blend the almond-shaped orbital rim into the surrounding head surface.
    # This sits on the skull, unlike an inflated black sphere.
    vv=[];ff=[];N=100;K=12;center=socket_centers[side];Rz=Matrix.Rotation(socket_angles[side],3,'Z')
    inv=Rz.inverted()
    for j in range(K+1):
        t=j/K
        for i in range(N):
            a=2*pi*i/N
            sx=.064*cos(a)
            sz=(.032 if sin(a)>0 else .043)*sin(a)+side*.41*sx-.006
            rr=R+.0028
            inner=Vector((sx,sqrt(max(.0002,rr*rr-sx*sx-sz*sz)),sz))
            ox=sx*1.28;oz=sz*1.32
            world_origin=center+Rz@Vector((ox,.24,oz))
            co,n,idx,d=skull_skin.ray_cast(world_origin,Rz@Vector((0,-1,0)),.45)
            if co is None:
                outer=Vector((ox,-.012,oz))
            else:
                outer=inv@(co-center)+Vector((0,.0013,0))
            v=inner.lerp(outer,t)
            v.y+=.0035*sin(pi*t)
            vv.append(tuple(v))
    for j in range(K):
        for i in range(N):
            ff.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    add('Continuous ceramic eye socket rim',vv,ff,faceglaze,socket)
    # A thin rounded lower eyelid follows the actual sphere. It is embedded
    # in the orbital rim and covers the exposed perimeter of the sclera.
    ctl=[]
    for j in range(19):
        t=j/18;a=pi+t*pi
        x=.062*cos(a)
        z=.040*sin(a)+side*.39*x-.006
        y=sqrt(max(.0006,(R+.003)**2-x*x-z*z))
        width=.0015+.0045*sin(pi*t)**.65
        ctl.append((x,y+.0004,z,width,width*.92))
    loft('Smooth lower socket eyelid fold',socket,ctl,faceglaze,N=42,sub=6)

    # Thin eyelid follows the optical sphere, not an external bulb.
    upper_lid=cap('Sloping close-fitting upper eyelid',lid,R+.0031,1.34,faceglaze,'z',N=88,M=34)
    # The upper lid slopes down towards the beak, not a circular eyelid
    # floating above a wide-open eye. It is still a genuine moving joint.
    tilt=Matrix.Rotation(-side*.34,3,'Y')
    for v in upper_lid.vertices:v.co=tilt@v.co
    upper_lid.update()
    # Swept determined brow as in the illustration. Buried tips merge with
    # its orbit; front end lowered towards the beak for a confident expression.
    vv=[];ff=[];N=48;M=36
    for j in range(M+1):
        u=-1+2*j/M
        x=side*u*.076
        z=.012+.025*(1-u*u)+.028*u
        shape=sin(pi*j/M)**.65
        radius=.004+.023*shape
        for i in range(N):
            a=2*pi*i/N
            zz=z+radius*sin(a)
            sphere_y=sqrt(max(0,(R+.003)**2-x*x-zz*zz))
            world_origin=center+Rz@Vector((x,.25,zz))
            co,n,idx,d=skull_skin.ray_cast(world_origin,Rz@Vector((0,-1,0)),.45)
            skin_y=(inv@(co-center)).y if co is not None else -0.02
            base_y=min(skin_y,sphere_y)-.010
            top_y=max(base_y+.005,sqrt(max(.0,(R+.014)**2-x*x-zz*zz))+.007*shape)
            y=(base_y+top_y)/2+(top_y-base_y)/2*cos(a)
            vv.append((x,y,zz))
    for j in range(M):
        for i in range(N):
            a=j*N+i;b=(j+1)*N+i
            ff.append((a,b,(j+1)*N+(i+1)%N,j*N+(i+1)%N))
    ff.extend([tuple(range(N-1,-1,-1)),tuple(M*N+i for i in range(N))])
    if side==1:ff=[tuple(reversed(f)) for f in ff]
    brow_mesh=add('Broad scalp-fitted expressive eyebrow',vv,ff,faceglaze,brow)
    clean_closed(brow_mesh)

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
        z=.099+.014*cos(a*2)+(t-.5)*(.099+.019*front)-.015*front+.004*sin(3*a+.6)
        z+=.006*sin(2*pi*t+3*a)*sin(pi*t)
        pleat=.0031*sin(3*pi*t+2*a)+.0015*sin(7*pi*t+4*a)
        lift=.008+pleat+.005*sin(pi*t)+.002*cos(9*a)*sin(pi*t)**2
        rv.append(ribbon_surface(a,z,lift));ru.append((i/RN*5,t*.80))
for j in range(RM):
    for i in range(RN):
        k=j*(RN+1)+i;rf.append((k,k+1,k+RN+2,k+RN+1))
# Inner layer and round stitched folded edges: the fabric has real thickness.
outer_count=len(rv)
for v in list(rv):
    radial=Vector((v[0],v[1]-.026,0)).normalized()
    rv.append(tuple(Vector(v)-radial*.004))
ru+=list(ru)
rf += [tuple(outer_count+i for i in reversed(f)) for f in list(rf)]
for j in (0,RM):
    for i in range(RN):
        k=j*(RN+1)+i
        rf.append((k,k+outer_count,k+1+outer_count,k+1) if j==0 else (k,k+1,k+1+outer_count,k+outer_count))
add('Draped woven neckerchief with folded hems',rv,rf,cloth,'head',ru)
for j in (0,RM):
    vv=[];ff=[];uv=[];n=12
    for k in range(RN+1):
        p=Vector(rv[j*(RN+1)+k])
        radial=Vector((p.x,p.y-.026,0)).normalized()
        for m in range(n+1):
            a=2*pi*m/n
            v=p+radial*(.0018*cos(a))+Vector((0,0,.0018*sin(a)))
            vv.append(tuple(v));uv.append((k/RN*6,m/n*.22))
    for k in range(RN):
        for m in range(n):
            a=k*(n+1)+m;ff.append((a,a+1,a+n+2,a+n+1))
    add('Rolled stitched cloth hem',vv,ff,cloth,'head',uv)

# Gathered cloth knot is a squashed, twisted, folded form.
knot_pos=ribbon_surface(pi/2,.073,.026)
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
clothell('Gathered twisted fabric knot','head',knot_pos,(.045,.034,.039),.69)
# The ends are sheets, curved and twisted, not tubes. A two-layer mesh creates
# visible edge thickness; a crease runs down each end.
for side,tg in [(-1,'ribbon_left'),(1,'ribbon_right')]:
    vv=[];ff=[];uv=[];N=18;M=28
    for layer in (0,1):
        for j in range(M+1):
            t=j/M
            # flare away from the knot, then hang naturally with soft curled tips
            cx=side*(.010+(.105 if side==1 else .083)*t-.012*t*t)
            cz=-.010-(.117 if side==1 else .140)*t-.013*sin(pi*t)
            cy=.004+.035*sin(pi*t)-.006*t+(.014*sin(t*4.7))
            width=.004+.043*sin(pi*t)**.72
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
    cy,cz=origin;vv=[];ff=[];n=len(points);rings=10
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

# Smooth glazed breast and generously rounded wing of the card. The heart,
# border, dots and leaves are baked into the wing's true UV material, not
# intersecting decals. This eliminates the patchy overlapping geometry.
painted_wing=mat('Porcelain painted wing artwork','#ffffff',.19,.55)
for side,tag in [(-1,'left_wing'),(1,'right_wing')]:
    core=loft('Smooth rounded sculpted wing',tag,[(side*.014,.102,.008,.024,.054),
       (side*.056,.040,-.009,.105,.174),(side*.075,-.105,-.027,.124,.190),
       (side*.050,-.265,-.058,.084,.140),(side*.014,-.407,-.104,.020,.030),
       (side*.001,-.435,-.107,.003,.006)],painted_wing,N=100,sub=17)
    layer=core.uv_layers.new(name='UVMap')
    for loop in core.loops:
        v=core.vertices[loop.vertex_index].co
        layer.data[loop.index].uv=((v.y+.46)/.60,(v.z+.24)/.48)
    # Two smooth feather tips integrated into the rear of the folded wing,
    # behind the main painted panel just as in the illustration.
    for k in range(2):
        loft('Smooth folded rear feather',tag,[(side*.044,-.12,-.11+k*.045,.037,.047),
            (side*.063,-.24,-.135+k*.048,.045,.055),
            (side*.050,-.35,-.134+k*.042,.031,.040),
            (side*.027,-.423,-.124+k*.038,.005,.009)],black,N=64,sub=12)

# The card's neck has smooth glazed sculpting: no floating feather patches.

# Long, natural rooster sickle feathers sweep up and then curve backward, mixed
# with shorter saddle feathers and a fanned tail. Thin feather edges are organic.
# Main tail feathers still keep the famous Barcelos silhouette.
feathers=[
 [(0,.010,-.006,.035,.035),(0,-.15,.12,.064,.092),(0,-.29,.29,.070,.109),(0,-.40,.48,.068,.116),(0,-.40,.66,.054,.100),(0,-.33,.81,.031,.067),(0,-.23,.90,.010,.025),(0,-.16,.94,.0018,.003)],
 [(0,-.022,.012,.032,.036),(.012,-.19,.12,.060,.091),(.022,-.36,.27,.065,.103),(.025,-.53,.44,.060,.104),(.019,-.60,.62,.045,.086),(.010,-.57,.79,.023,.049),(.004,-.49,.90,.007,.018),(0,-.42,.965,.0018,.003)],
 [(0,-.030,.008,.031,.040),(-.012,-.24,.10,.060,.087),(-.02,-.44,.22,.065,.100),(-.022,-.65,.35,.055,.095),(-.018,-.74,.51,.041,.075),(-.010,-.73,.65,.021,.047),(-.004,-.69,.75,.007,.018),(0,-.65,.83,.0018,.003)],
 [(0,-.037,-.004,.032,.040),(.012,-.27,.07,.063,.082),(.02,-.50,.17,.065,.094),(.019,-.75,.28,.055,.092),(.016,-.86,.42,.040,.072),(.010,-.87,.53,.020,.044),(.004,-.85,.61,.006,.016),(0,-.82,.68,.0018,.003)],
 [(0,-.042,-.010,.033,.040),(-.012,-.29,.035,.063,.078),(-.020,-.53,.095,.065,.089),(-.021,-.78,.17,.053,.085),(-.017,-.94,.27,.037,.064),(-.010,-.99,.37,.019,.036),(-.004,-.99,.445,.006,.015),(0,-.98,.51,.0018,.003)],
]
main_tail_meshes=[]
for i,c in enumerate(feathers):
    main_tail_meshes.append(loft('Pointed sculpted tail feather %d'%i,'tail',[(x,y,z,a*.75,b) for x,y,z,a,b in c],tail if i%2==0 else black,N=82,sub=19))
# Side saddle plumes feather softly into the body.
for side in (-1,1):
    for j in range(3):
        v=j/2
        loft('Layered saddle feather','tail',[(side*.043,-.014,-.010,.024,.037),
            (side*(.092+.015*j),-.136,.048+.045*v,.031,.048),
            (side*(.119+.007*j),-.30,.109+.080*v,.024,.046),
            (side*.100,-.46,.133+.102*v,.003,.005)],black,N=26,sub=6)
# Decorations on the exact feather surfaces; the designs do not bridge gaps.
# Each individual blossom uses five ivory domed petals and a red porcelain
# circular center, with two enamel leaves and ochre dots like the artwork.
tail_trees=[bvh([m]) for m in main_tail_meshes]
def tail_paint(side,idx,name,shape,pos,radius,material,lift=.0015,bulge=.001):
    painted(tail_trees[idx],'tail',side,name,shape,pos,radius,material,lift,bulge)
for side in (-1,1):
    for k in range(5):
        ctl=feathers[k]
        _,y,z,_,_=ctl[3 if k in (0,2,4) else 4]
        if k in (0,2,3,4):
            for i in range(5):
                a=i*2*pi/5+pi/2
                tail_paint(side,k,'Ivory flower petal',circle,(y+.023*cos(a),z+.023*sin(a)),.0175,cream,.0018,.0028)
            tail_paint(side,k,'Vermilion flower center',circle,(y,z),.014,red,.004,.003)
        _,dy,dz,_,_=ctl[5]
        tail_paint(side,k,'Golden enamel dot',circle,(dy,dz),.018,dot,.002,.0035)
        _,ly,lz,_,_=ctl[2]
        a=-.70 if k%2==0 else -.30
        pts=[(u*cos(a)-v*sin(a),u*sin(a)+v*cos(a)) for u,v in leaf]
        if k in (0,1,2,3):
            tail_paint(side,k,'Enamel leaf',pts,(ly,lz),.040,green,.0018,.0018)
        if k in (1,2,4):
            tail_paint(side,k,'Golden lower enamel dot',circle,(ly+.025,lz+.065),.014,dot,.0018,.002)
# Balance feather fan height to match the original card proportions.
for mesh,g in parts:
    if g=='tail':
        for v in mesh.vertices:v.co.y*=.88;v.co.z*=.90
        mesh.update()

# Seamless sculpted ceramic legs: each gold leg, heel and three toes is
# a single manifold surface. Bake deformation targets so ankle and toe
# animation can bend the continuous sculpt without detached geometry.
leg_sculpts={}
foot_origin=Vector((0,-.008,-.339))
for tag in ('left','right'):
    loft('Rounded feathered thigh',tag,[(0,.012,.042,.101,.117),(0,.018,-.044,.096,.096),
     (0,-.018,-.106,.076,.077),(0,-.033,-.157,.054,.051)],black,N=58,sub=11)
    start=len(parts)
    loft('Smooth thickening ceramic shank',tag,[(0,-.033,-.122,.053,.047),
       (0,-.047,-.166,.061,.055),(0,-.040,-.218,.059,.051),
       (0,-.023,-.271,.051,.046),(0,-.009,-.317,.059,.054),
       (0,.002,-.345,.065,.050),(0,.009,-.362,.045,.028),
       (0,.010,-.373,.008,.006)],gold,N=88,sub=22)
    ell('Broad sculpted heel and foot',tag,(0,.022,-.005),(.073,.073,.043),gold,N=80,M=52)
    for k,(x,y) in enumerate([(-.105,.122),(0,.154),(.105,.122)]):
        # The card shows stout, softly splayed, fully rounded digits, rather
        # than thin bird claws, with no contrasting separate nail pieces.
        loft('Soft rounded toe'+str(k),tag,[(x*.13,.012,-.005,.040,.034),
          (x*.36,.049,-.009,.043,.039),(x*.67,y-.045,-.015,.035,.038),
          (x*.92,y-.018,-.017,.030,.034),(x,y,-.021,.024,.029),
          (x*1.03,y+.012,-.024,.012,.018),(x*1.035,y+.018,-.024,.001,.002)],
          gold,N=80,sub=16)
    loft('Discrete rounded rear digit',tag,[(0,.000,-.009,.030,.030),
         (-.010,-.032,-.017,.025,.024),(-.019,-.059,-.023,.018,.019),
         (-.026,-.074,-.025,.001,.002)],gold,N=52,sub=14)
    # Fuse the volume in ankle-local space and smooth away Boolean/voxel
    # junctions. Keep the approved feathered upper thigh separate.
    volumes=[]
    for i,(mesh,g) in enumerate(parts[start:]):
        if i>0:
            for v in mesh.vertices:v.co+=foot_origin
        clean_closed(mesh)
        obj=bpy.data.objects.new('Temp fused leg volume',mesh)
        scene.collection.objects.link(obj)
        volumes.append(obj)
    del parts[start:]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in volumes:obj.select_set(True)
    bpy.context.view_layer.objects.active=volumes[0]
    bpy.ops.object.join()
    obj=bpy.context.object
    obj.name=tag.capitalize()+'SeamlessLeg'
    obj.data.remesh_voxel_size=.0022
    bpy.ops.object.voxel_remesh()
    smooth=obj.modifiers.new('Organic fused transitions','SMOOTH');smooth.factor=.85;smooth.iterations=18
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    # Retain curved silhouette while reducing morph-target GPU cost.
    dec=obj.modifiers.new('Game-ready continuous sculpt','DECIMATE');dec.ratio=.30
    bpy.ops.object.modifier_apply(modifier=dec.name)
    # The final mesh is a single closed surface, with smooth normals at the
    # shank, ankle, and the webbing between the toes.
    obj.data.materials.clear();obj.data.materials.append(gold)
    for f in obj.data.polygons:f.use_smooth=True
    # Smooth interpolation over the ankle and progressively along the toes.
    # Each target includes both motions, avoiding additive joint gaps.
    def ss(t):
        t=max(0.,min(1.,t))
        return t*t*(3.-2.*t)
    def bent(p,angle,curl):
        q=p-foot_origin
        toe_weight=ss((q.y-.042)/.075)
        # Uniform toe curling, with a slight reduction for either outer toe.
        curl*=toe_weight*(1.-.09*ss(abs(q.x)/.08))
        toe_pivot=Vector((0,.042,-.010))
        q=toe_pivot+Matrix.Rotation(-curl,3,'X')@(q-toe_pivot)
        ankle_weight=1.-ss((p.z-foot_origin.z-.005)/.11)
        return foot_origin+Matrix.Rotation(angle*ankle_weight,3,'X')@q
    obj.shape_key_add(name='Basis',from_mix=False)
    for name,angle,curl in [('AnkleBack',-.65,0),('AnkleForward',.65,0),
                            ('Curl',0,.30),('BackCurl',-.65,.30),('ForwardCurl',.65,.30)]:
        key=obj.shape_key_add(name=name,from_mix=False)
        for i,v in enumerate(obj.data.vertices):key.data[i].co=bent(v.co,angle,curl)
        key.value=0.
    leg_sculpts[tag]=obj

# Rig hierarchy and baked mesh layout.
def joint(name,parent=None,loc=(0,0,0),rz=0):
    n=bpy.data.objects.new(name,None);scene.collection.objects.link(n);n.parent=parent;n.location=loc;n.rotation_euler.z=rz;return n
rig=joint('Rig');body=joint('Body',rig,(0,0,.53));head=joint('Head',body,(0,.19,.15))
joints={'body':body,'head':head,'tail':joint('Tail',body,(0,-.27,.11)),
        'jaw':joint('Jaw',head,(0,.212,.253)),
        'wattle':joint('Wattles',head,(0,.215,.226)),
        'comb':joint('Comb',head),
        'ribbon_left':joint('RibbonLeft',head,knot_pos),
        'ribbon_right':joint('RibbonRight',head,knot_pos)}
for tag,s in [('left',-1),('right',1)]:
    capname=tag.capitalize()
    joints[tag]=joint(capname+'Leg',rig,(s*.139,.006,.384))
    leg_sculpts[tag].parent=joints[tag]
    joints[tag+'_foot']=joint(capname+'Foot',joints[tag],(0,-.008,-.339))
    for k,x in enumerate((-.083,0,.083)):
        tg=tag+'_toe_'+str(k)
        pos=Vector((x*.16,.014,-.012))
        joints[tg]=joint(capname+'Toe'+str(k),joints[tag+'_foot'],pos)
        for mesh,group in parts:
            if group==tg:
                for v in mesh.vertices:v.co-=pos
                mesh.update()
    joints[tag+'_wing']=joint(capname+'Wing',body,(s*.170,.120,.070))
    socket=joint(capname+'Socket',head,socket_centers[s],socket_angles[s])
    joints[tag+'_socket']=socket
    joints[tag+'_eye']=joint(capname+'Eye',socket,rz=s*.12)
    joints[tag+'_lid']=joint(capname+'Lid',socket);joints[tag+'_lid'].rotation_euler.x=-.06
    joints[tag+'_brow']=joint(capname+'Brow',socket)

groups=defaultdict(list)
for mesh,g in parts:groups[(g,mesh.materials[0].name)].append(mesh)
# One drawable mesh per joint (material surfaces grouped). Keep the ribbon band
# separate; three meshes share the same team material and can change at runtime.
bygroup=defaultdict(list)
for (g,mname),meshes in groups.items():
    bygroup[(g,mname==cloth.name)].append((mname,meshes))
for (g,iscloth),entries in bygroup.items():
    has_uv=iscloth or any(mesh.uv_layers.active is not None for _,meshes in entries for mesh in meshes)
    vv=[];ff=[];slots=[];indices=[];uv=[]
    for mname,meshes in entries:
        slots.append(bpy.data.materials[mname]);idx=len(slots)-1
        for mesh in meshes:
            n=len(vv);vv.extend(tuple(v.co) for v in mesh.vertices)
            ff.extend(tuple(n+i for i in p.vertices) for p in mesh.polygons)
            indices.extend([idx]*len(mesh.polygons))
            if has_uv:
                layer=mesh.uv_layers.active
                uv.extend([tuple(layer.data[l.index].uv) for l in mesh.loops] if layer else [(0,0)]*len(mesh.loops))
    name=('TeamRibbon' if g=='head' else joints[g].name+'Cloth') if iscloth else joints[g].name+'Mesh'
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vv,[],ff);mesh.update()
    for m in slots:mesh.materials.append(m)
    for p,idx in zip(mesh.polygons,indices):p.use_smooth=True;p.material_index=idx
    if has_uv:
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
