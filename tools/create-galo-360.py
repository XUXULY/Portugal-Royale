"""Portugal Royale – Galo de Barcelos, rebuilt against the eight-view turnaround.
Reference constraints: profile contour, front facial and stance widths, and rear tail volume.
The eight concept views are approximate, not calibrated photographs.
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
OUT=Path(os.environ.get("GALO_360_DIR","/tmp/galo360"))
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
black=mat('Porcelain midnight black','#0a111c',.21,.48)
wing=mat('Porcelain wing blue black','#0b1420',.20,.50)
tail=mat('Porcelain midnight tail','#09121e',.18,.55)
red=mat('Porcelain vermilion red','#c20e21',.19,.50)
wattle=mat('Porcelain deep red wattles','#b80e20',.22,.47)
gold=mat('Porcelain ochre gold','#f2a317',.22,.45)
ochre=mat('Porcelain lower bill amber','#d08312',.24,.40)
nail=mat('Porcelain golden claws','#d98b22',.24,.40)
cream=mat('Porcelain warm ivory','#efd1a0',.23,.41)
green=mat('Porcelain enamel green','#178242',.21,.45)
dot=mat('Porcelain ochre enamel dots','#d58d12',.22,.40)
iris=mat('Amber textured iris','#ffffff',.19,.18)
irisouter=mat('Dark limbal ring','#583315',.21,.1)
irislite=mat('Golden iris flecks','#d48b20',.23,.1)
pupil=mat('Eye pupil','#07090a',.10,.35)
white=mat('Eye warm ivory sclera','#f3e4c9',.23,.22)
cloth=mat('TeamRibbon','#155bbc',.96,.0)
cloth.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.12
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
loft('Living rooster torso','body',[(0,-.43,.101,.008,.018),(0,-.34,.075,.164,.170),
 (0,-.21,.018,.281,.245),(0,-.04,.000,.335,.283),(0,.155,.018,.306,.267),
 (0,.30,.045,.216,.199),(0,.395,.097,.083,.101),(0,.422,.112,.008,.010)],black,N=88,sub=16)
body_mesh=parts[-1][0]
neck=loft('Curved muscular neck','head',[(0,-.10,-.18,.187,.178),(0,-.062,-.06,.168,.151),
 (0,.015,.065,.137,.121),(0,.061,.17,.108,.103),(0,.093,.26,.095,.093),(0,.11,.342,.058,.061)],black,N=64,sub=10)
skull=ell('Organic rounded skull and cheeks','head',(0,.095,.298),(.169,.173,.154),black,rx=-.13,N=100,M=68)
# The eyes are actually recessed into two boolean-cut sockets. The old
# separate protruding eyeballs gave the character an artificial toy look.
# Eye axis follows the curved head, with a gentle outward glance.
EYE_R=.081
socket_centers={side:Vector((side*.099,.151,.334)) for side in (-1,1)}
socket_angles={side:-side*.80 for side in (-1,1)}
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
    shape=Rz@tilt@Matrix.Diagonal(Vector((.077,.071,.050)))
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
            x=width*1.24*sin(a)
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
    (.192,.066,.336,.278),(.222,.077,.366,.276),(.251,.074,.361,.271),
    (.285,.059,.340,.265),(.322,.036,.311,.257),(.352,.016,.280,.250),(.368,.0015,.254,.249)],gold)
# A separate lower jaw pivots during the bicada. In repose it stays flush
# beneath the upper bill; its forward edge never looks like a second beak.
sculpt_bill('Flush articulating lower bill','jaw',[
    (.207,.061,.283,.250),(.230,.075,.282,.247),(.261,.070,.278,.244),(.291,.053,.273,.242),(.323,.032,.265,.244),(.345,.012,.255,.246),(.359,.0015,.250,.247)],ochre,origin=(0,.212,.253),lower=True)
clean_closed(bill)
bill_tree=BVHTree.FromPolygons([v.co.copy() for v in bill.vertices],[tuple(p.vertices) for p in bill.polygons])
bill_obj=bpy.data.objects.new('Temp golden bill',bill);scene.collection.objects.link(bill_obj)
for side in (-1,1):
    y=.275;z=.318
    co,normal,idx,d=bill_tree.ray_cast(Vector((side*.30,y,z)),Vector((-side,0,0)),.6)
    if co is None:raise RuntimeError('Nostril projection missed bill')
    normal=normal.normalized()
    if normal.x*side<0:normal=-normal
    # Oval nostril is cut into the sloping visible plane, with its dark
    # interior embedded below the edge, so it remains visible from the side.
    rot=Vector((0,0,1)).rotation_difference(normal).to_matrix()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=42,ring_count=26,location=co)
    cutter=bpy.context.object
    for v in cutter.data.vertices:v.co=rot@Vector((v.co.x*.0066,v.co.y*.0105,v.co.z*.0085))
    bpy.context.view_layer.objects.active=bill_obj
    mod=bill_obj.modifiers.new('Nostril indentation','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
    mid=co-normal*.006
    hole=ell('Dark sunken nostril','head',(0,0,0),(.0056,.0088,.0042),irisouter,N=44,M=28)
    for v in hole.vertices:v.co=mid+rot@v.co
    hole.update()
    # Longer teardrop wattles with rounded bottoms and narrow rooted top.
    loft('Long teardrop red wattle','wattle',[(side*.030,.001,.030,.020,.025),
       (side*.041,.024,-.006,.032,.038),(side*.049,.026,-.058,.043,.041),
       (side*.046,.010,-.107,.036,.033),(side*.038,.002,-.132,.003,.004)],
       wattle,N=58,sub=12)
    ell('Subtle ear contour','head',(side*.112,.030,.245),(.018,.034,.038),black,rx=.3,N=44,M=26)

bill=bill_obj.data
for i,(mesh,group) in enumerate(parts):
    if mesh.name.startswith('Tapered card upper bill'):
        parts[i]=(bill,group);break
for f in bill.polygons:f.use_smooth=True
bpy.data.objects.remove(bill_obj,do_unlink=True)
# Thin warm dark mouth edge; actual curved, embedded detail follows surface.
for side in (-1,1):
    ctl=[]
    for j in range(19):
        t=j/18;y=.211+.142*t;z=.278-.027*t+.003*sin(pi*t)
        co,n,idx,d=bill_tree.ray_cast(Vector((side*.35,y,z)),Vector((-side,0,0)),.7)
        if co is not None:
            r=.0005+.0018*sin(pi*t)**.7;co.x+=side*.0006
            ctl.append((*co,r,r))
    if len(ctl)>4:loft('Embedded warm mouth seam','head',ctl,irisouter,N=22,sub=5)

# Red fleshy comb grown out of the curved scalp, not an ornament hovering
# on a pivot. Project every root section onto the actual skull surface.
# All rings extend into the black skull and share its transform.
# Front/back are tapered into the scalp. Rounded irregular lobes retain
# the identity of the card, with a continuous broad, fleshy root.
def interp_rows(ctrl,sub=6):
    out=[]
    for i in range(len(ctrl)-1):
        a,b,c,d=[ctrl[min(len(ctrl)-1,max(0,k))] for k in (i-1,i,i+1,i+2)]
        for j in range(sub):
            t=j/sub;out.append(tuple(.5*(2*b[k]+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t*t+(-a[k]+3*b[k]-3*c[k]+d[k])*t*t*t) for k in range(len(b))))
    return out+[ctrl[-1]]
# Single anatomically recognisable rooster comb. Its serrated side silhouette
# and narrow, softly rounded cross section are one continuous manifold surface.
# No stack of spherical lobes, and absolutely no lateral bulbs.
comb_profile=[
    # forward axis, bottom edge, upper edge, half thickness
    (-.145,.414,.426,.003),(-.132,.398,.479,.022),
    (-.107,.388,.514,.041),(-.084,.385,.476,.048),
    (-.067,.389,.535,.053),(-.044,.392,.576,.056),
    (-.022,.395,.527,.055),(-.004,.398,.573,.056),
    (.020,.400,.646,.054),(.039,.402,.658,.052),
    (.058,.403,.622,.051),(.078,.403,.552,.050),
    (.098,.404,.577,.051),(.120,.398,.608,.050),
    (.139,.397,.577,.047),(.155,.391,.521,.047),
    (.176,.386,.541,.045),(.191,.380,.554,.044),
    (.209,.371,.523,.036),(.230,.363,.463,.024),
    (.245,.368,.388,.003)
]
rows=interp_rows(comb_profile,8)
vv=[];ff=[];N=72
for y,base,top,w in rows:
    top=max(base+.004,top);w=max(.0015,w)
    for i in range(N):
        a=2*pi*i/N
        t=.5+.5*cos(a)
        # Comb is thicker near its base, tapering to a soft fleshy ridge
        # on each tooth. Ridge remains vertically flattened from the front.
        x=w*sin(a)*(.92+.20*sin(pi*t)-.35*t)
        x+=.003*sin(14*y)*sin(pi*t)
        vv.append((x,y,base+(top-base)*t))
for j in range(len(rows)-1):
    for i in range(N):
        k=j*N+i;l=j*N+(i+1)%N
        ff.append((k,l,l+N,k+N))
ff.extend([tuple(range(N-1,-1,-1)),tuple((len(rows)-1)*N+i for i in range(N))])
crown=add('Sculpted continuous serrated five-point comb',vv,ff,red,'comb')
clean_closed(crown)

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
    vv=[];ff=[];uv=[];N=88;M=24;theta=.55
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
            sx=.071*cos(a)
            if side*sx<0:sx*=.77
            sz=(.044 if sin(a)>0 else .052)*sin(a)+side*.30*sx-.004
            rr=R+.0028
            inner=Vector((sx,sqrt(max(.0002,rr*rr-sx*sx-sz*sz)),sz))
            ox=sx*(1.12 if side*sx<0 else 1.28);oz=sz*1.32
            world_origin=center+Rz@Vector((ox,.24,oz))
            co,n,idx,d=skull_skin.ray_cast(world_origin,Rz@Vector((0,-1,0)),.45)
            if co is None:
                outer=Vector((ox,-.012,oz))
            else:
                outer=inv@(co-center)+Vector((0,.0013,0))
            v=inner.lerp(outer,t)
            # Cover the sclera all the way around the almond opening. A
            # straight chord through the sphere would leave white slivers
            # showing through the edge of the eyelid.
            sphere=(R+.0034)**2-v.x*v.x-v.z*v.z
            if sphere>0:
                v.y=max(v.y,sqrt(sphere))
            v.y+=.0025*sin(pi*t)
            vv.append(tuple(v))
    for j in range(K):
        for i in range(N):
            ff.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
    add('Continuous ceramic eye socket rim',vv,ff,faceglaze,socket)
    # A thin stationary orbital hood wraps the upper globe. It fills the
    # space between the sloped almond aperture and the scalp, so the
    # shortened eyelid cannot reveal an unintended white wedge above the eye.
    # This is separate from the moving lid, and remains masked by the brow.
    hoodv=[];hoodf=[];HN=90;HK=25
    r=R+.00235
    for j in range(HK+1):
        t=j/HK
        for i in range(HN+1):
            a=pi*i/HN
            sx=.071*cos(a)
            if side*sx<0:sx*=.77
            sz=.044*sin(a)+side*.30*sx-.004
            direction=Vector((sx,sz)).normalized()
            inner_angle=math.asin(min(.999,math.hypot(sx,sz)/r))
            theta=inner_angle+(pi*.5-inner_angle)*t
            x,z=direction*(r*sin(theta))
            y=r*cos(theta)
            hoodv.append((x,y,z))
    for j in range(HK):
        for i in range(HN):
            k=j*(HN+1)+i
            hoodf.append((k,k+1,k+HN+2,k+HN+1))
    # Trim precisely to the beak's surface, not a front-view visual guess.
    # Areas obscured inside the bill are removed with a small clearance.
    safe=[]
    for v in hoodv:
        p=center+Rz@Vector(v)
        q,n,i,d=bill_tree.ray_cast(Vector((side*.35,p.y,p.z)),Vector((-side,0,0)),.7)
        nearest,n,ix,dist=bill_tree.find_nearest(p)
        safe.append((q is None or side*(p.x-q.x)>.0022) and (dist is None or dist>.0022))
    hoodf=[f for f in hoodf if all(safe[i] for i in f)]
    used=sorted({i for f in hoodf for i in f});index={v:i for i,v in enumerate(used)}
    add('Upper orbital porcelain hood',[hoodv[i] for i in used],[tuple(index[i] for i in f) for f in hoodf],faceglaze,socket)
    # A thin rounded lower eyelid follows the actual sphere. It is embedded
    # in the orbital rim and covers the exposed perimeter of the sclera.
    ctl=[]
    for j in range(19):
        t=j/18;a=pi+t*pi
        x=.068*cos(a)
        if side*x<0:x*=.77
        z=.046*sin(a)+side*.32*x-.004
        y=sqrt(max(.0006,(R+.003)**2-x*x-z*z))
        width=.0015+.0045*sin(pi*t)**.65
        ctl.append((x,y+.0004,z,width,width*.92))
    loft('Smooth lower socket eyelid fold',socket,ctl,faceglaze,N=42,sub=6)

    # Thin eyelid follows the optical sphere, not an external bulb.
    upper_lid=cap('Sloping close-fitting upper eyelid',lid,R+.0031,1.22,faceglaze,'z',N=88,M=34)
    # The upper lid slopes down towards the beak, not a circular eyelid
    # floating above a wide-open eye. It is still a genuine moving joint.
    tilt=Matrix.Rotation(-side*.30,3,'Y')
    for v in upper_lid.vertices:
        v.co=tilt@v.co
        if side*v.co.x<-.033:
            # Taper the nasal edge but keep it on the eye's curvature;
            # even a fully closed eyelid cannot reach the golden bill.
            oldx=v.co.x
            v.co.x=side*(-.033+(side*oldx+.033)*.12)
            scale=sqrt(max(.00001,(R+.0031)**2-v.co.x**2)/max(.00001,v.co.y**2+v.co.z**2))
            v.co.y*=scale;v.co.z*=scale
    upper_lid.update()
    # Swept determined brow as in the illustration. Buried tips merge with
    # its orbit; front end lowered towards the beak for a confident expression.
    vv=[];ff=[];N=48;M=36
    for j in range(M+1):
        u=-1+2*j/M
        x=side*u*(.055 if u<0 else .084)
        z=.025+.029*(1-u*u)+.025*u
        shape=sin(pi*j/M)**.65
        radius=.007+.020*shape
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
        pleat=.0058*sin(3.4*pi*t+2*a+.55*sin(a*3))+.0027*sin(8*pi*t+4*a)
        lift=.012+pleat+.005*sin(pi*t)+.003*cos(9*a)*sin(pi*t)**2
        rv.append(ribbon_surface(a,z,lift));ru.append((i/RN*3.1,t*.64))
for j in range(RM):
    for i in range(RN):
        k=j*(RN+1)+i;rf.append((k,k+1,k+RN+2,k+RN+1))
# Inner layer and round stitched folded edges: the fabric has real thickness.
outer_count=len(rv)
for v in list(rv):
    radial=Vector((v[0],v[1]-.026,0)).normalized()
    rv.append(tuple(Vector(v)-radial*.0022))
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
            v=p+radial*(.0014*cos(a))+Vector((0,0,.0014*sin(a)))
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
clothell('Gathered twisted fabric knot','head',knot_pos,(.043,.029,.036),.58)
# The ends are sheets, curved and twisted, not tubes. A two-layer mesh creates
# visible edge thickness; a crease runs down each end.
for side,tg in [(-1,'ribbon_left'),(1,'ribbon_right')]:
    vv=[];ff=[];uv=[];N=18;M=28
    for layer in (0,1):
        for j in range(M+1):
            t=j/M
            # flare away from the knot, then hang naturally with soft curled tips
            cx=side*(.010+(.102 if side==1 else .097)*t-.011*t*t)
            cz=-.010-(.111 if side==1 else .124)*t-.008*sin(pi*t)
            cy=.004+.035*sin(pi*t)-.006*t+(.014*sin(t*4.7))
            width=.002+.046*sin(pi*t)**.73
            for k in range(N+1):
                u=2*k/N-1
                w=width*u
                # perpendicular to diagonal length, with a folded central ridge
                px=cx+w*.74; pz=cz+side*w*.67
                py=cy+.014*cos(u*pi*1.6+t*3.0)*sin(pi*t)+.013*u*sin(t*4.7)+.003*sin(10*u+7*t)*sin(pi*t)+(.0011 if layer==0 else -.0011)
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
    core=loft('Smooth rounded sculpted wing',tag,[(side*.020,.127,.013,.012,.030),
       (side*.052,.066,-.004,.106,.192),(side*.076,-.086,-.035,.130,.218),
       (side*.060,-.267,-.058,.112,.180),(side*.020,-.420,-.102,.041,.070),
       (side*.002,-.452,-.107,.003,.006)],painted_wing,N=100,sub=17)
    layer=core.uv_layers.new(name='UVMap')
    for loop in core.loops:
        v=core.vertices[loop.vertex_index].co
        layer.data[loop.index].uv=((v.y+.48)/.66,(v.z+.26)/.54)
    # Two smooth feather tips integrated into the rear of the folded wing,
    # behind the main painted panel just as in the illustration.
    for k in range(2):
        loft('Smooth folded rear feather',tag,[(side*.046,-.12,-.12+k*.045,.039,.049),
            (side*.072,-.23,-.150+k*.048,.039,.052),
            (side*.061,-.34,-.151+k*.042,.028,.034),
            (side*.035,-.419,-.141+k*.038,.005,.009)],black,N=64,sub=12)

# The card's neck has smooth glazed sculpting: no floating feather patches.

# Long, natural rooster sickle feathers sweep up and then curve backward, mixed
# with shorter saddle feathers and a fanned tail. Thin feather edges are organic.
# Main tail feathers still keep the famous Barcelos silhouette.
# (x image, y image, lateral center, x radius, profile radius),
# y radius in world units. Shared tail roots embedded in the rump.
profile_paths=[
 [(376,476,0,.033,.040),(360,427,0,.075,.086),(360,340,0,.097,.086),(335,250,0,.105,.093),(340,166,0,.090,.079),(385,101,0,.058,.058),(433,72,0,.020,.024),(459,59,0,.002,.003)],
 [(360,480,0,.032,.039),(315,424,-.006,.080,.086),(275,335,-.010,.098,.085),(283,240,-.012,.094,.084),(298,155,-.009,.077,.073),(331,78,-.004,.048,.045),(361,41,0,.015,.019),(375,27,0,.002,.003)],
 [(344,479,0,.031,.040),(268,420,.013,.075,.089),(218,342,.019,.091,.087),(196,255,.021,.083,.078),(204,178,.017,.068,.064),(231,113,.008,.039,.041),(248,79,0,.002,.003)],
 [(331,481,0,.032,.040),(229,447,-.018,.072,.081),(156,384,-.030,.086,.080),(135,313,-.030,.081,.072),(126,250,-.022,.052,.054),(137,181,0,.002,.003)],
 [(327,487,0,.031,.040),(215,468,.017,.070,.080),(148,425,.031,.083,.077),(109,375,.026,.057,.058),(82,329,0,.002,.003)],
]
def from_profile(row):
    px,py,x,rx,rz=row
    return (x,(px-520)*1.50/823+.27,(850-py)*1.50/823-.64,rx,rz)
feathers=[[from_profile(row) for row in path] for path in profile_paths]
main_tail_meshes=[]
for i,c in enumerate(feathers):
    c=[(x*.58,y,z,a*.74,b) for x,y,z,a,b in c]
    main_tail_meshes.append(loft('Pointed sculpted tail feather %d'%i,'tail',[(x,y,z,a,b) for x,y,z,a,b in c],tail if i%2==0 else black,N=82,sub=19))
# Exactly five overlapping sickle feathers, in a compact near-planar fan
# matching the narrow rear view of the turnaround, not eleven radial plumes.
# 4K unlit enamel artwork follows actual UV coordinates of the feather
# surfaces. Unlike projected 3D decals, no motifs bridge separate feathers.
painted_tail=mat('Porcelain painted tail artwork','#ffffff',.19,.55)
for mesh in main_tail_meshes:
    mesh.materials.clear();mesh.materials.append(painted_tail)
    layer=mesh.uv_layers.new(name='UVMap')
    for loop in mesh.loops:
        v=mesh.vertices[loop.vertex_index].co
        layer.data[loop.index].uv=((v.y+.70)/1.0,(v.z+.10)/1.07)

# Seamless sculpted ceramic legs: each gold leg, heel and three toes is
# a single manifold surface. Bake deformation targets so ankle and toe
# animation can bend the continuous sculpt without detached geometry.
leg_sculpts={}
foot_origin=Vector((0,-.008,-.339))
for tag in ('left','right'):
    sign=-1 if tag=='left' else 1
    foot_origin=Vector((sign*.070,-.008,-.339))
    loft('Rounded feathered thigh',tag,[(0,.012,.042,.103,.119),(sign*.013,.018,-.044,.100,.102),
     (sign*.030,-.018,-.106,.082,.080),(sign*.040,-.033,-.157,.059,.056)],black,N=58,sub=11)
    start=len(parts)
    loft('Smooth thickening ceramic shank',tag,[(sign*.040,-.033,-.122,.058,.052),
       (sign*.048,-.047,-.166,.066,.061),(sign*.055,-.040,-.218,.063,.057),
       (sign*.064,-.023,-.271,.057,.050),(sign*.069,-.009,-.317,.064,.060),
       (sign*.070,.002,-.345,.070,.056),(sign*.071,.009,-.362,.049,.028),
       (sign*.071,.010,-.373,.008,.006)],gold,N=88,sub=22)
    ell('Broad sculpted heel and foot',tag,(0,.022,-.002),(.086,.082,.046),gold,N=80,M=52)
    for k,(x,y) in enumerate([(-.111,.111),(0,.138),(.111,.111)]):
        # The card shows stout, softly splayed, fully rounded digits, rather
        # than thin bird claws, with no contrasting separate nail pieces.
        loft('Soft rounded toe'+str(k),tag,[(x*.13,.012,-.005,.046,.039),
          (x*.36,.043,-.004,.048,.045),(x*.67,y-.039,-.005,.044,.045),
          (x*.92,y-.011,-.008,.040,.041),(x,y,-.012,.032,.035),
          (x*1.025,y+.012,-.017,.018,.025),(x*1.030,y+.020,-.019,.001,.002)],
          gold,N=80,sub=16)
        ell('Rounded enamel claw tip',tag,(x,y+.010,-.004),(.020,.025,.030),gold,N=42,M=28)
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
    obj.data.name=tag.capitalize()+'SeamlessLegGeometry'
    leg_sculpts[tag]=obj

# Rig hierarchy and baked mesh layout.
def joint(name,parent=None,loc=(0,0,0),rz=0):
    n=bpy.data.objects.new(name,None);scene.collection.objects.link(n);n.parent=parent;n.location=loc;n.rotation_euler.z=rz;return n
rig=joint('Rig');body=joint('Body',rig,(0,0,.53));head=joint('Head',body,(0,.19,.185))
joints={'body':body,'head':head,'tail':joint('Tail',body,(0,-.27,.11)),
        'jaw':joint('Jaw',head,(0,.212,.253)),
        'wattle':joint('Wattles',head,(0,.215,.226)),
        'comb':joint('Comb',head),
        'ribbon_left':joint('RibbonLeft',head,knot_pos),
        'ribbon_right':joint('RibbonRight',head,knot_pos)}
for tag,s in [('left',-1),('right',1)]:
    capname=tag.capitalize()
    joints[tag]=joint(capname+'Leg',rig,(s*.202,.006,.384))
    leg_sculpts[tag].parent=joints[tag]
    joints[tag+'_foot']=joint(capname+'Foot',joints[tag],(s*.070,-.008,-.339))
    for k,x in enumerate((-.083,0,.083)):
        tg=tag+'_toe_'+str(k)
        pos=Vector((x*.16,.014,-.012))
        joints[tg]=joint(capname+'Toe'+str(k),joints[tag+'_foot'],pos)
        for mesh,group in parts:
            if group==tg:
                for v in mesh.vertices:v.co-=pos
                mesh.update()
    joints[tag+'_wing']=joint(capname+'Wing',body,(s*.195,.120,.070))
    socket=joint(capname+'Socket',head,socket_centers[s],socket_angles[s])
    joints[tag+'_socket']=socket
    joints[tag+'_eye']=joint(capname+'Eye',socket,rz=s*.41)
    joints[tag+'_lid']=joint(capname+'Lid',socket);joints[tag+'_lid'].rotation_euler.x=-.06
    joints[tag+'_brow']=joint(capname+'Brow',socket)

# Keep sculpted articulating geometry efficient. Blender's collapse modifier
# respects UV/material surfaces; microdetails remain in textures. No decimation
# of the optical eyes, lids, or cloth tips (and never of the leg morph targets).
for i,(mesh,g) in enumerate(parts):
    if len(mesh.polygons)<1700 or any(k in g for k in ('eye','lid','brow','socket','ribbon')):continue
    ratio=.50 if g in ('head','body','tail','comb','left_wing','right_wing','jaw') else .67
    o=bpy.data.objects.new('Temp optimize sculpt',mesh);scene.collection.objects.link(o)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    mod=o.modifiers.new('Preserve smooth silhouette','DECIMATE');mod.ratio=ratio
    bpy.ops.object.modifier_apply(modifier=mod.name);parts[i]=(o.data,g)
    for f in o.data.polygons:f.use_smooth=True
    bpy.data.objects.remove(o,do_unlink=True)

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

destination=OUT/'galo-360.glb'
# Assign UVs to smooth solid ceramic surfaces; fine craze texture is not
# card lighting. Use real UVs for each area, with per-face dominant projection
# only for microtexture (paint artwork already has independent continuous UVs).
for obj in list(scene.objects):
    if obj.type!='MESH':continue
    mesh=obj.data
    layer=mesh.uv_layers.active
    if layer is None:layer=mesh.uv_layers.new(name='UVMap')
    for f in mesh.polygons:
        m=mesh.materials[f.material_index]
        if m==painted_wing or m==painted_tail or m==cloth or m==iris:continue
        n=f.normal;axis=max(range(3),key=lambda a:abs(n[a]));axes=[a for a in range(3) if a!=axis]
        for idx in f.loop_indices:
            v=mesh.vertices[mesh.loops[idx].vertex_index].co
            layer.data[idx].uv=(v[axes[0]]*3.1,v[axes[1]]*3.1)
# Existing original glaze and fabric micro-detail, not baked light/shadows.
assets=ROOT/'godot/assets'
def load_tex(name,noncolor=False):
    i=bpy.data.images.load(str(assets/name),check_existing=True)
    if noncolor:i.colorspace_settings.name='Non-Color'
    return i
por_rough=load_tex('porcelain-roughness.png',True);por_normal=load_tex('porcelain-normal.png',True)
weave=load_tex('fabric-360-weave.png');fabric_normal=load_tex('fabric-360-normal.png',True)
# High-fidelity 4K wing painting generated separately from the eight views.
wing_tex=bpy.data.images.load(str(OUT/'wing-artwork-360.png'));tail_tex=bpy.data.images.load(str(OUT/'tail-artwork-360.png'));wing_rough=por_rough
por_albedo=load_tex('porcelain-albedo.png')
for m in list(bpy.data.materials):
    if not m.use_nodes:continue
    nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get('Principled BSDF')
    if m.name.startswith('Porcelain'):
        node=nodes.new('ShaderNodeTexImage');node.image=por_rough;links.new(node.outputs['Color'],bs.inputs['Roughness'])
        normal=nodes.new('ShaderNodeTexImage');normal.image=por_normal;nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=.22;links.new(normal.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        if m in (painted_wing,painted_tail):
            tex=nodes.new('ShaderNodeTexImage');tex.image=wing_tex if m==painted_wing else tail_tex;links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        elif m in (black,red,gold,wattle,ochre,faceglaze,tail):
            col=tuple(bs.inputs['Base Color'].default_value);tex=nodes.new('ShaderNodeTexImage');tex.image=por_albedo
            mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[1].default_value=col;links.new(tex.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bs.inputs['Base Color'])
    elif m==cloth:
        # glTF uses base-color factor + the woven neutral texture so the
        # runtime can tint the blue/red scarf without changing porcelain.
        tex=nodes.new('ShaderNodeTexImage');tex.image=weave
        mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MULTIPLY';mix.inputs[0].default_value=1;mix.inputs[1].default_value=(*rgb('#155bbc'),1);links.new(tex.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bs.inputs['Base Color'])
        normal=nodes.new('ShaderNodeTexImage');normal.image=fabric_normal;nm=nodes.new('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=1.0;links.new(normal.outputs['Color'],nm.inputs['Color']);links.new(nm.outputs['Normal'],bs.inputs['Normal'])
# Store the isolated editable Blender source, with original textures packed.
for i in bpy.data.images:
    if i.source=='FILE':i.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'galo-360.blend'))
if '--preview-only' not in sys.argv:
    bpy.ops.export_scene.gltf(filepath=str(destination),export_format='GLB',export_animations=False,export_materials='EXPORT',export_yup=True)
    import runpy
    runpy.run_path(str(ROOT/'tools/fix-galo-360-colors.py'))['fix'](destination)
    print('GODOT GLB',destination,destination.stat().st_size,flush=True)
if '--preview' in sys.argv or '--preview-only' in sys.argv:
    scene.render.engine='CYCLES';scene.cycles.samples=20;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5
    scene.render.resolution_x=800;scene.render.resolution_y=800;scene.render.resolution_percentage=100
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
    for azimuth in (0,45,90,135,180,225,270,315):
        a=math.radians(azimuth);cam.location=(3.8*sin(a),3.8*cos(a)-.14,1.37)
        aim(cam,(0,-.14,.75));cam.data.ortho_scale=1.79
        scene.render.filepath=str(OUT/('view-%03d.png'%azimuth));bpy.ops.render.render(write_still=True)
