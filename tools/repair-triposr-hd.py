"""Repair only nonfinite/zero surface normals in GLB exports and accessor
bounds. Preserve positions, UVs, face indices, and embedded texture bytes.
"""
import json, struct, sys
from pathlib import Path
import numpy as np
for path in map(Path,sys.argv[1:]):
    raw=path.read_bytes();js_size,kind=struct.unpack_from("<II",raw,12)
    d=json.loads(raw[20:20+js_size]);data=bytearray(raw[28+js_size:])
    def arr(i):
        a=d["accessors"][i];v=d["bufferViews"][a["bufferView"]]
        nc={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        dt={5126:"<f4",5125:"<u4",5123:"<u2"}[a["componentType"]]
        assert "byteStride" not in v
        return np.frombuffer(data,dt,count=a["count"]*nc,offset=v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,nc)
    repaired=0
    for m in d.get("meshes",[]):
        for prim in m["primitives"]:
            at=prim["attributes"]
            if "NORMAL" not in at:continue
            n=arr(at["NORMAL"]);p=arr(at["POSITION"]);f=arr(prim["indices"]).reshape(-1,3)
            bad=~np.isfinite(n).all(axis=1)|(np.linalg.norm(n,axis=1)<1e-6)
            if np.any(bad):
                good=~bad
                for index in np.where(bad)[0]:
                    tri=f[np.any(f==index,axis=1)]
                    v=np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]).sum(axis=0)
                    if not np.isfinite(v).all() or np.linalg.norm(v)<1e-8:
                        v=n[np.flatnonzero(good)[np.argmin(np.sum((p[good]-p[index])**2,axis=1))]]
                    n[index]=v/max(np.linalg.norm(v),1e-8)
                repaired+=int(bad.sum())
            a=d["accessors"][at["NORMAL"]]
            a["min"]=n.min(axis=0).tolist();a["max"]=n.max(axis=0).tolist()
            assert np.isfinite(n).all()
    j=json.dumps(d,separators=(",",":"),allow_nan=False).encode()
    j+=b" "*((-len(j))%4);data+=b"\x00"*((-len(data))%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,12+8+len(j)+8+len(data))+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(data),b"BIN\x00")+data)
    print(path,": repaired",repaired,"normal vectors; geometry and textures unchanged")
