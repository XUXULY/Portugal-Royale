"""Checks the real sculpt, including deforming eyelids and textile clearance.
Run with Blender on the saved source or an imported GLB."""
import bpy,math,bmesh
from math import sin,cos,pi
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
D=bpy.data.objects
head=D['Head'];body=D['Body'];rig=D['Rig']
def tree(o,mat=None):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=ev.to_mesh()
    vs=[o.matrix_world@v.co for v in m.vertices]
    polys=[tuple(p.vertices) for p in m.polygons if mat is None or m.materials[p.material_index].name==mat]
    t=BVHTree.FromPolygons(vs,polys);ev.to_mesh_clear();return t
def count(a,b):return len(a.overlap(b))
def morph(obj,weights):
    for k in obj.data.shape_keys.key_blocks:
        if k.name!='Basis':k.value=weights.get(k.name,0)
def pose(pitch,yaw=0,roll=0,shift=0,hshift=0,breath=0):
    # Godot YXZ Euler order converted to Blender coordinates.
    head.matrix_basis=Matrix.Translation((0,.19+shift,.185+hshift))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(pitch,4,'X')@Matrix.Rotation(-roll,4,'Y')
    body.scale=(1+.009*breath,1+.008*breath,1+.014*breath)
    bpy.context.view_layer.update()
h=D['HeadMesh']
pose(0)
# Root contact along the full visible longitudinal crest base.
ct=tree(D['CombMesh']);skull=tree(h,'Porcelain midnight black')
m=D['CombMesh'];ys=[v.co.y for v in m.data.vertices]
fails=[]
for i in range(1,80):
    y=min(ys)+(max(ys)-min(ys))*i/80
    o=head.matrix_world@Vector((0,y,0.01));up=head.matrix_world.to_3x3()@Vector((0,0,1))
    root=ct.ray_cast(o,up,1.0)[0];scalp=skull.ray_cast(head.matrix_world@Vector((0,y,.9)),-up,1.0)[0]
    if root is None or scalp is None or (scalp-root).dot(up)<.004:fails.append(y)
print('Comb root failures',len(fails),fails[:8])
eyeissues=[]
for q in [i/20 for i in range(21)]:
    for s in ['Left','Right']:
        l=D[s+'LidMesh'];morph(l,{'HalfBlink':1-abs(q*2-1),'Blink':max(0,q*2-1)})
    bpy.context.view_layer.update()
    bill=tree(h,'Porcelain ochre gold');skin=tree(h,'Porcelain midnight black')
    for s in ['Left','Right']:
        for k in ['LidMesh','EyeMesh','SocketMesh']:
            n=count(tree(D[s+k]),bill)
            if n:eyeissues.append((q,s+k,'beak',n))
        n=count(tree(D[s+'EyeMesh']),skin)
        if n:eyeissues.append((q,s,'eye/head',n))
print('Eye intersections',len(eyeissues),eyeissues[:12])
for s in ['Left','Right']:morph(D[s+'LidMesh'],{})
# Compare actual final meshes, evaluated under sampled walk, idle and attack.
cloths=[D['TeamRibbon'],D['RibbonLeftCloth'],D['RibbonRightCloth']]
samples=[('rest',0,0,0,0,0,0)]
for w in [i*pi/8 for i in range(16)]:
    b=sin(w*1.7)
    samples.append(('idle',.025*b,-sin(w)*.22,-.026*sin(w),0,.006*b,b))
    samples.append(('walk',.035*sin(w*2),0,-.026*sin(w),sin(w*2)*.025,.006*b,b))
for f,bk in [(i/10,0.) for i in range(11)]+[(0.,i/10) for i in range(1,11)]+[(i/10,1-i/10) for i in range(1,10)]:
    for b in [-1,1]:
        pitch=.3*bk-.75*f+.025*b
        samples.append(('attack',pitch,0,0,.100*f+.022*bk,.006*b+.080*f+.044*bk,b))
bad=[]
for k,ss in enumerate(samples):
    name,pitch,yaw,roll,shift,hshift,breath=ss
    pose(pitch,yaw,roll,shift,hshift,breath)
    bt=tree(D['BodyMesh']);ht=tree(h,'Porcelain midnight black')
    for f in [0.,1.]:
        for ob in cloths[1:]:morph(ob,{'Flutter':f})
        bpy.context.view_layer.update()
        for ob in cloths:
            ot=tree(ob)
            n=count(ot,bt);m=count(ot,ht)
            if n or m:bad.append((k,name,f,ob.name,n,m))
print('Cloth pose failures',len(bad),'/',len(samples)*2*3,bad[:30])
print('All test samples completed:',len(samples),'body poses;',len(samples)*2*3,'cloth combinations')
if fails or eyeissues or bad:raise RuntimeError('Geometry review has failed')
