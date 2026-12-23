import bpy,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
def tree(o,mat=None):
    polys=[p for p in o.data.polygons if mat is None or o.data.materials[p.material_index].name==mat]
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in polys])
h=bpy.data.objects['HeadMesh']
bill=tree(h,'Porcelain ochre gold')
for blink in [i*.05 for i in range(30)]:
    for s in ['Left','Right']:
        bpy.data.objects[s+'Lid'].rotation_euler.x=-.07-blink
    bpy.context.view_layer.update()
    result=[(s+o,len(bill.overlap(tree(bpy.data.objects[s+o])))) for s in ['Left','Right'] for o in ['LidMesh','BrowMesh','SocketMesh']]
    if any(n for _,n in result):raise RuntimeError('Beak intersection at blink '+str(blink)+': '+str(result))
print('No intersections with upper bill in 30 sampled eyelid poses')
crown=bpy.data.objects['CombMesh'];tail=bpy.data.objects['TailMesh']
print('Comb to head intersections',len(tree(crown).overlap(tree(h,'Porcelain midnight black'))))
# Count tail geometry components; five feathers expected.
import bmesh
for o in [tail,crown]:
    bm=bmesh.new();bm.from_mesh(o.data);todo=set(bm.verts);counts=[]
    while todo:
        todo1=[todo.pop()];count=0
        while todo1:
            v=todo1.pop();count+=1
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in todo:todo.remove(w);todo1.append(w)
        counts.append(count)
    print(o.name,'components',len(counts),'sizes',counts,'boundary',sum(e.is_boundary for e in bm.edges))
    assert len(counts)==(5 if o==tail else 1)
    assert not any(e.is_boundary for e in bm.edges)
