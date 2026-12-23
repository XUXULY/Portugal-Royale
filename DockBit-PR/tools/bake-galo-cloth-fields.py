"""Bake collision fields from the *unchanged* approved V3 glTF in its local axes.
Run: blender -b -t 4 --python tools/bake-galo-cloth-fields.py -- /tmp/galo-cloth-fields.json
Then use godot --headless --path godot --script res://tests/bake_galo_cloth_fields.gd -- /tmp/galo-cloth-fields.json
"""
import base64, json, math, struct, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh

root=Path(__file__).resolve().parents[1]
folder=root/'godot/assets/galo-360'
gltf=json.loads((folder/'galo-360.gltf').read_text())
buffers=[(folder/b['uri']).read_bytes() for b in gltf['buffers']]
def accessor(i):
    a=gltf['accessors'][i]; v=gltf['bufferViews'][a['bufferView']]
    fmt={5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']]
    n={'SCALAR':1,'VEC3':3}[a['type']]
    size=struct.calcsize('<'+fmt*n); stride=v.get('byteStride',size)
    offset=v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+fmt*n,buffers[v['buffer']],offset+j*stride) for j in range(a['count'])]

def components(name):
    node=next(n for n in gltf['nodes'] if n['name']==name)
    verts=[]; faces=[]
    for p in gltf['meshes'][node['mesh']]['primitives']:
        if name=='HeadMesh' and gltf['materials'][p['material']]['name']!='Porcelain midnight black':
            continue
        offset=len(verts)
        verts+=accessor(p['attributes']['POSITION'])
        idx=[v[0]+offset for v in accessor(p['indices'])]
        faces += [idx[i:i+3] for i in range(0,len(idx),3)]
    bm=bmesh.new()
    for v in verts: bm.verts.new(v)
    bm.verts.ensure_lookup_table()
    for f in faces:
        try: bm.faces.new([bm.verts[i] for i in f])
        except ValueError: pass
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.000002)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    remaining=set(bm.verts); trees=[]; bounds=[]
    while remaining:
        todo=[remaining.pop()]; connected=[]
        while todo:
            v=todo.pop(); connected.append(v)
            for e in v.link_edges:
                w=e.other_vert(v)
                if w in remaining: remaining.remove(w);todo.append(w)
        fs=set(f for v in connected for f in v.link_faces)
        if len(fs)<8: continue
        coords=[v.co.copy() for v in connected]; imap={v:i for i,v in enumerate(connected)}
        polygons=[[imap[v] for v in f.verts] for f in fs]
        trees.append(BVHTree.FromPolygons(coords,polygons,all_triangles=True))
        bounds.extend(coords)
    bm.free()
    return trees,bounds

out=[]
for name,step in [('BodyMesh',.009),('HeadMesh',.008),('WattlesMesh',.006)]:
    trees,coords=components(name)
    margin=.034
    lo=[min(v[i] for v in coords)-margin for i in range(3)]
    hi=[max(v[i] for v in coords)+margin for i in range(3)]
    dims=[math.ceil((hi[i]-lo[i])/step)+1 for i in range(3)]
    quant=.0001; data=bytearray() # retain full interior distances; cap far exterior only
    for z in range(dims[2]):
        for y in range(dims[1]):
            for x in range(dims[0]):
                v=Vector((lo[0]+x*step,lo[1]+y*step,lo[2]+z*step))
                signed=10.
                for tree in trees:
                    co,n,_,d=tree.find_nearest(v)
                    if co is not None: signed=min(signed,d if (v-co).dot(n)>=0 else -d)
                data.extend(struct.pack('<h',max(-32767,min(round(.038/quant),round(signed/quant)))))
    print(name,len(trees),dims,len(data),flush=True)
    out.append(dict(name=name,origin=lo,dims=dims,step=step,quant=quant,data=base64.b64encode(data).decode()))
Path(sys.argv[sys.argv.index('--')+1]).write_text(json.dumps(out))
