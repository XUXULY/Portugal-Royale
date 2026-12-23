"""Offline checks for approved, unchanged glTFs and the Unity motion/physics data."""
import gzip, json, math, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ASSET=ROOT/'Assets'/'DockBit'
class R:
    def __init__(self,path,magic):
        self.b=gzip.decompress(path.read_bytes());self.i=4
        assert self.b[:4]==magic
    def read(self,s):
        x=struct.unpack_from('<'+s,self.b,self.i);self.i+=struct.calcsize('<'+s)
        return x
    def u(self):return self.read('I')[0]
    def string(self):
        n=self.u();b=self.b[self.i:self.i+n];self.i+=n;return b.decode()
    def end(self): assert self.i==len(self.b)
def model(kind,name):
    folder=ASSET/'Models'/kind;data=json.loads((folder/name).read_text())
    for b in data['buffers']:assert (folder/b['uri']).stat().st_size==b['byteLength']
    for i in data['images']:assert (folder/i['uri']).is_file()
    return data
galo=model('galo-360','galo-360.gltf');careto=model('careto','careto.gltf')
assert len(galo['nodes'])==50 and len(careto['nodes'])==105
assert sum(len(m.get('extras',{}).get('targetNames',[])) for m in galo['meshes'])==16
assert len(json.loads((ASSET/'Data/careto-materials.json').read_text())['nodes'])==78
r=R(ASSET/'Data/careto-motion.bytes',b'DBM1')
n=r.u();names=[r.string() for _ in range(n)]
assert n==16 and set(names)<=set(x['name'] for x in careto['nodes'])
durations={'idle':2,'walk':.88,'run':2*math.pi/(2.3*5.5),'attack':.8,'defeat':math.pi/6}
for _ in range(r.u()):
    clip=r.string();duration=r.read('f')[0];frames=r.u()
    assert abs(duration-durations[clip])<1e-6 and frames>=math.ceil(duration*239)
    first,last=None,None
    for i in range(frames):
        frame=[]
        for _ in range(n):
            x=r.read('10f');assert all(math.isfinite(a) for a in x)
            assert abs(sum(v*v for v in x[3:7])-1)<1e-4 and all(v>0 for v in x[7:])
            frame.append(x)
        if i==0:first=frame
        last=frame
    if clip in ('idle','walk','run'):
        assert max(abs(a-b) for x,y in zip(first,last) for a,b in zip(x,y))<.0002,clip
    print('motion',clip,frames,round(duration,4),'s')
r.end()
r=R(ASSET/'Data/galo-fields.bytes',b'DBF1')
assert r.u()==3
for _ in range(3):
    name=r.string();origin=r.read('3f');dims=r.read('3I');step,quant=r.read('2f');size=r.u()
    assert name in {n['name'] for n in galo['nodes']}
    assert size==math.prod(dims)*2 and step>0 and quant>0
    values=r.read(str(size//2)+'h');assert min(values)<0<max(values)
    print('collision',name,dims)
r.end()
r=R(ASSET/'Data/galo-flaps.bytes',b'DBC1')
assert r.u()==2
for _ in range(2):
    name=r.string();count=r.u();assert count>1000
    for _ in range(count):
        vertex=r.read('8f');bones=r.read('4I');weights=r.read('4f')
        assert all(math.isfinite(v) for v in vertex) and min(bones)>=0 and max(bones)<45
        assert abs(sum(weights)-1)<5e-5 and min(weights)>=-1e-6
    idx=r.u();assert idx%3==0
    faces=r.read(str(idx)+'I');assert max(faces)<count and min(faces)>=0
    assert r.u()==45
    rest=r.read(str(45*3)+'f');assert all(math.isfinite(v) for v in rest)
    print('cloth',name,count,'vertices',idx//3,'triangles, 45 particles')
r.end()
print('PASS: models, source references, motion samples, fields, cloth weights and geometry.')
