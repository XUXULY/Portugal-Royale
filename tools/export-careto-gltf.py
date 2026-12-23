import json,struct,sys,os
from pathlib import Path
src=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
r=src.read_bytes();n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);b=memoryview(r)[28+n:]
views=g['bufferViews'];images=g['images'];image_views={i['bufferView'] for i in images if 'bufferView' in i}
for i,img in enumerate(images):
 if 'bufferView' not in img:continue
 v=views[img.pop('bufferView')];a=v.get('byteOffset',0);ext='.png' if img['mimeType']=='image/png' else '.jpg';path=f'texture-{i:02d}{ext}'
 data=bytes(b[a:a+v['byteLength']])
 match=next((x for x in out.glob('*-normal.png') if x.read_bytes()==data),None)
 if match: path=match.name
 else: (out/path).write_bytes(data)
 img['uri']=path;img.pop('mimeType',None)
# Preserve every accessor and image byte. Split only at bufferView boundaries.
new=[];remap={};buffers=[];binary=bytearray();num=0
for k,v in enumerate(views):
 if k in image_views:continue
 a=v.get('byteOffset',0);size=v['byteLength']
 if binary and len(binary)+size+4>4_800_000:
  path=f'geometry-{num:02d}.bin';(out/path).write_bytes(binary);buffers.append({'uri':path,'byteLength':len(binary)});num+=1;binary=bytearray()
 while len(binary)%4:binary.append(0)
 v=dict(v);v['buffer']=num;v['byteOffset']=len(binary);binary.extend(b[a:a+size]);remap[k]=len(new);new.append(v)
if binary:
 path=f'geometry-{num:02d}.bin';(out/path).write_bytes(binary);buffers.append({'uri':path,'byteLength':len(binary)})
for a in g['accessors']:
 if 'bufferView' in a:a['bufferView']=remap[a['bufferView']]
 if 'sparse' in a:
  for v in ['indices','values']:a['sparse'][v]['bufferView']=remap[a['sparse'][v]['bufferView']]
g['buffers']=buffers;g['bufferViews']=new
(out/'careto.gltf').write_text(json.dumps(g,separators=(',',':')))
print('gltf files',[(p.name,p.stat().st_size) for p in out.iterdir()])
