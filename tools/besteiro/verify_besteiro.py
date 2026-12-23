"""Structural and kinematic validation of the exported GLB; only stdlib + numpy."""
from pathlib import Path
import json,struct,math
import numpy as np
root=Path(__file__).resolve().parents[2]
f=root/'unity/Assets/DockBit/Models/besteiro/Besteiro.glb'
raw=f.read_bytes();magic,version,size=struct.unpack_from('<4sII',raw)
assert magic==b'glTF' and version==2 and size==len(raw)
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);data=raw[28+n:]
assert len(g['buffers'])==1 and g['buffers'][0]['byteLength']<=len(data)
types={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16};dtypes={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4',5120:'i1',5122:'<i2'}
def arr(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];dt=np.dtype(dtypes[a['componentType']]);width=types[a['type']]
 off=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',width*dt.itemsize)
 x=np.ndarray((a['count'],width),dtype=dt,buffer=data,offset=off,strides=(stride,dt.itemsize))
 assert np.isfinite(x).all(); return x
for i in range(len(g['accessors'])):arr(i)
triangles=sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])
assert 20000<triangles<250000
assert len(g['images'])>=5 and all('bufferView' in x for x in g['images'])
materials=[m['name'] for m in g['materials']];assert 'BesteiroTeamTextile' in materials
nodes=g['nodes'];lookup={a['name']:i for i,a in enumerate(nodes)};parents={c:i for i,a in enumerate(nodes) for c in a.get('children',[])}
animations={a['name']:a for a in g['animations']};assert set(animations)=={'Idle','Walk','Run','Attack'}
def quat_matrix(q):
 x,y,z,w=q/np.linalg.norm(q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def evaluate(name,t):
 a=animations[name];values=[{'translation':np.array(n.get('translation',[0,0,0.]),float),'rotation':np.array(n.get('rotation',[0,0,0,1.]),float),'scale':np.array(n.get('scale',[1,1,1.]),float)} for n in nodes]
 for ch in a['channels']:
  s=a['samplers'][ch['sampler']];ts=arr(s['input'])[:,0];ys=arr(s['output']);assert len(ts)==len(ys) and np.all(np.diff(ts)>0)
  i=max(0,min(len(ts)-2,np.searchsorted(ts,t)-1));u=np.clip((t-ts[i])/(ts[i+1]-ts[i]),0,1);y=ys[i];z=ys[i+1]
  path=ch['target']['path']
  if path=='rotation' and np.dot(y,z)<0:z=-z
  values[ch['target']['node']][path]=y*(1-u)+z*u
 mats={}
 def mat(i):
  if i not in mats:
   a=values[i];m=np.eye(4);m[:3,:3]=quat_matrix(a['rotation'])@np.diag(a['scale']);m[:3,3]=a['translation'];mats[i]=mat(parents[i])@m if i in parents else m
  return mats[i]
 return {k:mat(i) for k,i in lookup.items()}
def duration(a):return max(float(arr(s['input'])[-1,0]) for s in a['samplers'])
reports={}
for kind in ['Walk','Run']:
 d=duration(animations[kind]);samples=[evaluate(kind,t) for t in np.linspace(0,d,121)]
 L=np.array([p['LAnkle'][:3,3] for p in samples]);R=np.array([p['RAnkle'][:3,3] for p in samples])
 # Y vertical, -Z forward. Alternate foot swing; loop returns near start.
 assert max(L[:,1])-min(L[:,1])>.07 and max(R[:,1])-min(R[:,1])>.07
 assert np.max(np.abs(L[0]-L[-1]))<.035 and np.max(np.abs(R[0]-R[-1]))<.035
 assert (L[30,1]-R[30,1])*(L[90,1]-R[90,1])<0
 for side in ['L','R']:
  lens=np.array([[np.linalg.norm(p[side+'Knee'][:3,3]-p[side+'Hip'][:3,3]),np.linalg.norm(p[side+'Ankle'][:3,3]-p[side+'Knee'][:3,3])] for p in samples]);assert np.ptp(lens,axis=0).max()<.002
 reports[kind]={'duration':round(d,3),'left_swing_m':round(float(np.ptp(L[:,1])),3),'right_swing_m':round(float(np.ptp(R[:,1])),3),'cycle_closes':True}
d=duration(animations['Attack']);samples=[evaluate('Attack',t) for t in np.linspace(0,d,101)]
p0=samples[0];grips={s:np.linalg.inv(p0['Crossbow'])@p0[s+'Hand'] for s in ['L','R']}
max_grip=0.
for p in samples:
 for side in ['L','R']:
  q=np.linalg.inv(p['Crossbow'])@p[side+'Hand'];max_grip=max(max_grip,float(np.linalg.norm(q[:3,3]-grips[side][:3,3])))
assert max_grip<.003
# The weapon rotates and rises while the two hand anchors remain attached.
assert np.linalg.norm(samples[38]['Crossbow'][:3,3]-p0['Crossbow'][:3,3])>.04
assert all(np.linalg.norm(p['LAnkle'][:3,3]-p0['LAnkle'][:3,3])<.001 for p in samples)
reports['Attack']={'duration':round(d,3),'max_grip_drift_m':round(max_grip,5),'legs_stationary':True}
print(json.dumps({'file':f.name,'bytes':len(raw),'triangles':triangles,'mesh_nodes':len(g['meshes']),'materials':len(materials),'embedded_images':len(g['images']),'clips':reports},indent=2))
