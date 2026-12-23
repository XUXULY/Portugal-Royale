"""Preserve the linear base color factor of Blender's neutral glaze texture.
Blender 4.3 exports the texture from a multiply node but can omit the color
factor. This correction restores only material factors, with no geometry edits.
"""
from pathlib import Path
import struct,json,sys
COLORS={
 'Porcelain midnight black':'0a111c','Porcelain vermilion red':'c20e21',
 'Porcelain ochre gold':'f2a317','Porcelain lower bill amber':'d08312',
 'Porcelain orbital ridge':'0b1220','Porcelain deep red wattles':'b80e20',
 'TeamRibbon':'155bbc','Porcelain midnight tail':'09121e',
}
def linear(hex):
 c=[int(hex[i:i+2],16)/255 for i in (0,2,4)]
 return [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c]+[1.0]
def fix(path):
 r=Path(path).read_bytes();n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);b=r[20+n:]
 count=0
 for m in g['materials']:
  if m['name'] in COLORS:
   m['pbrMetallicRoughness']['baseColorFactor']=linear(COLORS[m['name']]);count+=1
 j=json.dumps(g,separators=(',',':'),allow_nan=False).encode();j+=b' '*((-len(j))%4)
 out=struct.pack('<4sII',b'glTF',2,12+8+len(j)+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+b
 Path(path).write_bytes(out);print('Color factors restored:',count)
if __name__=='__main__':fix(sys.argv[1])
