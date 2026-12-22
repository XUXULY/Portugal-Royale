"""Preserve approved non-leg geometry byte-for-byte in an updated Galo GLB.

Usage: python tools/preserve-galo-approved.py approved.glb godot/assets/galo.glb
The generator can reorder Boolean surface indices; this restores all approved
primitives without ever copying a previous leg/foot/toe drawable.
"""
import json, struct, sys, copy
from pathlib import Path

def read(path):
    raw=Path(path).read_bytes()
    size,kind=struct.unpack_from('<II',raw,12)
    d=json.loads(raw[20:20+size])
    b=bytearray(raw[28+size:])
    return d,b

def approved(name):
    return not any(x in name for x in ('Leg','Foot','Toe'))

old,ob=read(sys.argv[1])
new,nb=read(sys.argv[2])
nm={n['name']:n for n in new['nodes']}
mat={m['name']:i for i,m in enumerate(new['materials'])}
av={}; bv={}
def transfer_accessor(i):
    if i in av:return av[i]
    a=copy.deepcopy(old['accessors'][i]);vi=a['bufferView']
    if vi not in bv:
        v=copy.deepcopy(old['bufferViews'][vi])
        start=v.get('byteOffset',0)
        data=ob[start:start+v['byteLength']]
        while len(nb)%4:nb.append(0)
        v['byteOffset']=len(nb)
        nb.extend(data)
        bv[vi]=len(new['bufferViews']);new['bufferViews'].append(v)
    a['bufferView']=bv[vi]
    av[i]=len(new['accessors']);new['accessors'].append(a)
    return av[i]
def token(d,b,i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
    return bytes(b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])
for n in old['nodes']:
    if 'mesh' not in n or not approved(n['name']):continue
    dest=nm[n['name']]
    before=old['meshes'][n['mesh']]
    after=new['meshes'][dest['mesh']]
    assert len(before['primitives'])==len(after['primitives'])
    for p,q in zip(before['primitives'],after['primitives']):
        assert old['materials'][p['material']]['name']==new['materials'][q['material']]['name']
        if all(token(old,ob,i)==token(new,nb,q['attributes'][k]) for k,i in p['attributes'].items()) and token(old,ob,p['indices'])==token(new,nb,q['indices']):continue
        q['attributes']={k:transfer_accessor(i) for k,i in p['attributes'].items()}
        q['indices']=transfer_accessor(p['indices'])
        print('Restored approved primitive:',n['name'],old['materials'][p['material']]['name'])
    for k in ('translation','rotation','scale','matrix'):
        assert n.get(k)==dest.get(k),(n['name'],k)
    for p,q in zip(before['primitives'],after['primitives']):
        assert all(token(old,ob,i)==token(new,nb,q['attributes'][k]) for k,i in p['attributes'].items())
        assert token(old,ob,p['indices'])==token(new,nb,q['indices'])
while len(nb)%4:nb.append(0)
new['buffers'][0]['byteLength']=len(nb)
j=json.dumps(new,separators=(',',':')).encode()
j+=b' '*((-len(j))%4)
raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(nb))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(nb),b'BIN\x00')+nb
Path(sys.argv[2]).write_bytes(raw)
print('All approved non-leg primitive data verified.')
