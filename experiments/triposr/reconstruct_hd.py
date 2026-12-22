"""TripoSR 512-grid, 4K UV experiment, CPU only.

Neural reconstruction uses the original checkpoint at its native 512 image
conditioning size. Fine geometry is evaluated on a 512^3 narrow band around
the 192^3 coarse density surface, using bounded-size CPU batches.
Two 4K atlases: purely inferred colors, and occlusion-aware projection of the
original card on the visible surface. Back/occluded regions use neural color.
"""
import argparse, hashlib, json, os, sys, time, types, math
from pathlib import Path
import numpy as np
from PIL import Image
import torch, trimesh, rembg, xatlas, moderngl, cv2
import fast_simplification
from scipy import ndimage, optimize
from skimage.measure import marching_cubes

# Our streaming extraction uses skimage directly, so the upstream optional
# compiled torchmcubes module is never invoked.
adapter=types.ModuleType("torchmcubes")
def unused(*a,**k): raise RuntimeError("Use the explicit CPU surface extractor")
adapter.marching_cubes=unused
sys.modules["torchmcubes"]=adapter
from tsr.system import TSR
from tsr.utils import remove_background, resize_foreground, to_gradio_3d_orientation

p=argparse.ArgumentParser()
p.add_argument("source",type=Path);p.add_argument("output",type=Path)
p.add_argument("--resolution",type=int,default=512);p.add_argument("--texture",type=int,default=4096)
p.add_argument("--threads",type=int,default=4);p.add_argument("--coarse",type=int,default=192)
args=p.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
torch.set_num_threads(args.threads);torch.set_num_interop_threads(1)
start=time.monotonic()
def log(*s):print(round(time.monotonic()-start,1),*s,flush=True)

log("Prepare original resolution cutout")
with Image.open(args.source) as img:
    alpha=remove_background(img.convert("RGBA"),rembg.new_session("u2net"))
alpha=resize_foreground(alpha,.85)
source_rgba=np.asarray(alpha)
rgba=source_rgba.astype(np.float32)/255
rgb=Image.fromarray(np.uint8(255*(rgba[:,:,:3]*rgba[:,:,3:]+(1-rgba[:,:,3:])*.5)))
rgb.save(out/"galo-input-original.png")
log("Load official neural model")
model=TSR.from_pretrained("stabilityai/TripoSR","config.yaml","model.ckpt").eval().to("cpu")
model.renderer.set_chunk_size(32768)
with torch.inference_mode(): code=model([rgb],device="cpu")[0]
radius=float(model.renderer.cfg.radius);threshold=math.log(25.0)
bias=float(model.renderer.cfg.density_bias)
BATCH=32768
def query(positions,kind):
    with torch.inference_mode():
        val=model.renderer.query_triplane(model.decoder,torch.from_numpy(np.ascontiguousarray(positions,dtype=np.float32)),code)
        return (val["density"].reshape(-1)+bias-threshold if kind=="field" else val["color"]).cpu().numpy()

def get_grid(n):
    field=np.empty((n,n,n),np.float32);flat=field.ravel()
    for lo in range(0,n**3,BATCH):
        hi=min(n**3,lo+BATCH);i=np.arange(lo,hi,dtype=np.int64)
        points=np.stack((i//(n*n),(i//n)%n,i%n),1).astype(np.float32)
        points=points*(2*radius/(n-1))-radius
        flat[lo:hi]=query(points,"field")
    return field

log("Coarse density field",args.coarse)
coarse=get_grid(args.coarse)
n=args.resolution
# A broad five-cell envelope around every coarse sign change is fully
# re-evaluated at the target grid, not merely interpolated/upsampled.
band=(ndimage.maximum_filter(coarse,size=5)>0)&(ndimage.minimum_filter(coarse,size=5)<0)
field=ndimage.zoom(coarse,n/args.coarse,order=1,mode="nearest",prefilter=False)
mask=ndimage.zoom(band,n/args.coarse,order=0,mode="nearest",prefilter=False)
assert field.shape==(n,n,n)
refined=0
log("512-grid neural narrow-band evaluation")
for x in range(n):
    y,z=np.where(mask[x])
    for lo in range(0,len(y),BATCH):
        yy=y[lo:lo+BATCH];zz=z[lo:lo+BATCH]
        pts=np.column_stack((np.full(len(yy),x),yy,zz)).astype(np.float32)*(2*radius/(n-1))-radius
        field[x,yy,zz]=query(pts,"field");refined+=len(yy)
    if x%64==0:log("Slice",x,"fine samples",refined)
del mask,coarse
log("Extract full 512-grid surface")
verts,faces,_,_=marching_cubes(field,0,allow_degenerate=False,gradient_direction="descent")
del field
verts=verts*(2*radius/(n-1))-radius
dense_count=len(faces)
mesh=trimesh.Trimesh(verts,faces,process=True)
mesh.fix_normals(multibody=True)
# Preserve a dense reference mesh before simplifying for game-quality UVs.
dense=mesh.copy()
to_gradio_3d_orientation(dense)
dense.export(out/"galo-hd-dense.glb")
if len(mesh.faces)>160000:
    v,f=fast_simplification.simplify(mesh.vertices.astype(np.float64),mesh.faces.astype(np.int32),target_count=160000)
    mesh=trimesh.Trimesh(v,f,process=True);mesh.fix_normals(multibody=True)
log("UV chart generation",len(mesh.vertices),len(mesh.faces))
atlas=xatlas.Atlas();atlas.add_mesh(mesh.vertices.astype(np.float32),mesh.faces.astype(np.uint32))
opts=xatlas.PackOptions();opts.resolution=args.texture;opts.padding=8;opts.bilinear=True
atlas.generate(pack_options=opts)
vmapping,ix,uv=atlas[0]
xyz=mesh.vertices[vmapping].astype(np.float32)
normals=mesh.vertex_normals[vmapping].astype(np.float32)
ix=ix.astype(np.int32);uv=uv.astype(np.float32)
R=args.texture
try:ctx=moderngl.create_standalone_context(backend="egl")
except Exception:ctx=moderngl.create_standalone_context()
log("Rasterize 4K UV position and normal atlas")
prog=ctx.program(vertex_shader="""#version 330
in vec2 uv; in vec3 pos; in vec3 nor;
out vec3 p;out vec3 n;
void main(){p=pos;n=nor;gl_Position=vec4(uv*2.-1.,0.,1.);}
""",fragment_shader="""#version 330
in vec3 p; in vec3 n;
layout(location=0) out vec4 position;
layout(location=1) out vec4 normal;
void main(){position=vec4(p,1.);normal=vec4(normalize(n),1.);}
""")
vbuv=ctx.buffer(uv.tobytes());vbp=ctx.buffer(xyz.tobytes());vbn=ctx.buffer(normals.tobytes());ib=ctx.buffer(ix.tobytes())
vao=ctx.vertex_array(prog,[(vbuv,"2f","uv"),(vbp,"3f","pos"),(vbn,"3f","nor")],ib)
fbo=ctx.framebuffer([ctx.texture((R,R),4,dtype="f4"),ctx.texture((R,R),4,dtype="f4")])
fbo.use();fbo.clear(0,0,0,0);vao.render()
positions=np.frombuffer(fbo.color_attachments[0].read(),np.float32).reshape(-1,4)
norm=np.frombuffer(fbo.color_attachments[1].read(),np.float32).reshape(-1,4)
fbo.release();vao.release()
valid=np.flatnonzero(positions[:,3]>.5)
neural=np.zeros((R*R,3),np.uint8)
log("Bake 4K neural texture at",len(valid),"surface texels")
for lo in range(0,len(valid),BATCH):
    idx=valid[lo:lo+BATCH]
    neural[idx]=np.uint8(np.clip(query(positions[idx,:3],"color")*255+.5,0,255))
log("Fit original reference projection to silhouette")
# Render the real reconstructed geometry into a source-facing depth buffer.
proj_prog=ctx.program(vertex_shader="""#version 330
in vec3 pos;
uniform vec3 front; uniform vec3 right;uniform vec3 up;
uniform float scale;uniform float k;uniform vec2 shift;
out float d;
void main(){
d=dot(pos,front);
float w=1.-k*d;
gl_Position=vec4(2.*scale*dot(pos,right)+2.*shift.x*w,
                 2.*scale*dot(pos,up)+2.*shift.y*w,-.5*d,w);
}
""",fragment_shader="""#version 330
in float d; out vec4 color;
void main(){color=vec4(d,0.,0.,1.);}
""")
proj_vb=ctx.buffer(mesh.vertices.astype(np.float32).tobytes());proj_ib=ctx.buffer(mesh.faces.astype(np.int32).tobytes())
proj_vao=ctx.vertex_array(proj_prog,[(proj_vb,"3f","pos")],proj_ib)
def axes(q):
    yaw,pitch=q[:2]
    front=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)],np.float32)
    right=np.array([-np.sin(yaw),np.cos(yaw),0],np.float32);up=np.cross(front,right)
    return front,right,up
def render_proj(q,fbo,dim):
    front,right,up=axes(q)
    for name,value in (("front",front),("right",right),("up",up),("shift",q[4:6])):
        proj_prog[name].value=tuple(float(v) for v in value)
    proj_prog["scale"].value=float(q[2]);proj_prog["k"].value=float(q[3])
    fbo.use();ctx.enable(moderngl.DEPTH_TEST);fbo.clear(0,0,0,0,depth=1);proj_vao.render()
    return np.frombuffer(fbo.color_attachments[0].read(),np.float32).reshape(dim,dim,4)
D=256;small=ctx.framebuffer([ctx.texture((D,D),4,dtype="f4")],ctx.depth_renderbuffer((D,D)))
target=cv2.resize(source_rgba[:,:,3],(D,D),interpolation=cv2.INTER_AREA)[::-1] > 128
def loss(q):
    im=render_proj(q,small,D)[:,:,3]>.5
    iou=np.count_nonzero(im&target)/max(1,np.count_nonzero(im|target))
    return 1-iou+.015*(q[0]**2+q[1]**2)
initial=np.array([0.,0.,.78,.526,0.,0.])
fit=optimize.minimize(loss,initial,method="Powell",bounds=[(-.25,.25),(-.25,.25),(.45,1.2),(0,.70),(-.13,.13),(-.13,.13)],options={"maxfev":150,"xtol":.002,"ftol":.0005})
q=fit.x if loss(fit.x)<loss(initial) else initial
iou=1-loss(q)+.015*(q[0]**2+q[1]**2);small.release()
log("Silhouette intersection over union",round(iou,4),"fit",q.tolist())
P=1024
depth_fbo=ctx.framebuffer([ctx.texture((P,P),4,dtype="f4")],ctx.depth_renderbuffer((P,P)))
depth=render_proj(q,depth_fbo,P).copy()
depth_fbo.release()
front,right,up=axes(q)
h,w=source_rgba.shape[:2]
distance=cv2.distanceTransform((source_rgba[:,:,3]>175).astype(np.uint8),cv2.DIST_L2,5)
hybrid=neural.copy();projected=0
def sample(im,x,y,inter=cv2.INTER_LINEAR):
    # OpenCV limits map dimensions; each query batch is a 2D array, then restored.
    n=len(x);pad=(-n)%256
    X=np.pad(x,(0,pad),mode="edge").astype(np.float32).reshape(-1,256)
    Y=np.pad(y,(0,pad),mode="edge").astype(np.float32).reshape(-1,256)
    result=cv2.remap(im,X,Y,interpolation=inter,borderMode=cv2.BORDER_CONSTANT)
    return result.reshape((-1,)+im.shape[2:])[:n]
# Build separate ceramic/fabric roughness selectors, conservative hue and
# location mask near the neck. No claim to fully separate anatomical meshes.
rough=np.full(R*R,65,np.uint8)
log("Project source photo on unoccluded, camera-facing texels")
for lo in range(0,len(valid),BATCH):
    idx=valid[lo:lo+BATCH];p=positions[idx,:3];nrm=norm[idx,:3]
    d=p@front;persp=1-q[3]*d
    u=.5+q[2]*(p@right)/persp+q[4]
    v=.5+q[2]*(p@up)/persp+q[5]
    dep=sample(depth,u*(P-1),v*(P-1),cv2.INTER_NEAREST)
    photo=sample(source_rgba,u*(w-1),(1-v)*(h-1))
    edge=sample(distance,u*(w-1),(1-v)*(h-1))
    facing=nrm@front
    visible=(dep[:,3]>.5)&(abs(dep[:,0]-d)<.018)&(photo[:,3]>175)
    # Fade at silhouettes/occlusions; retain neural texture for hidden areas.
    a=np.clip((facing-.13)/.52,0,1)*np.clip(edge/16,0,1)*visible
    if iou<.68:a*=0
    a*=.96
    hybrid[idx]=np.uint8(np.clip(neural[idx]*(1-a[:,None])+photo[:,:3]*a[:,None]+.5,0,255))
    projected+=int(np.sum(a>.45))
    c=hybrid[idx].astype(np.float32)
    fabric=(c[:,2]>c[:,0]*1.65)&(c[:,2]>c[:,1]*1.15)&(c[:,2]>100)&(u>.53)&(v>.34)&(v<.66)
    rough[idx[fabric]]=220
log("Projected texels",projected)
# Fill chart borders for mipmapping. Only extend a small distance from UV
# surface; unnamed empty atlas pixels do not contribute to any triangle.
valid_mask=np.zeros(R*R,bool);valid_mask[valid]=True
valid_mask=valid_mask.reshape(R,R)
dist,nearest=ndimage.distance_transform_edt(~valid_mask,return_indices=True)
pad=np.flatnonzero(((dist<=12)&~valid_mask).ravel())
nearest_flat=(nearest[0].astype(np.int64)*R+nearest[1]).ravel()[pad]
for data in (neural,hybrid,rough):data[pad]=data[nearest_flat]
del dist,nearest,nearest_flat,norm,positions,depth
rough_im=Image.fromarray(np.stack([np.full_like(rough,255),rough,np.zeros_like(rough)],axis=-1).reshape(R,R,3)[::-1])
rough_im.save(out/"galo-hd-roughness.png")
def export_texture(arr,name):
    tex=Image.fromarray(arr.reshape(R,R,3)[::-1])
    tex.save(out/(name+"-4k.png"),compress_level=4)
    mat=trimesh.visual.material.PBRMaterial(name="Glazed ceramic / approximate matte ribbon",baseColorTexture=tex,metallicRoughnessTexture=rough_im,metallicFactor=0.,roughnessFactor=1.,doubleSided=True)
    vis=trimesh.visual.texture.TextureVisuals(uv=uv,material=mat)
    textured=trimesh.Trimesh(vertices=xyz,faces=ix,vertex_normals=normals,visual=vis,process=False)
    to_gradio_3d_orientation(textured)
    textured.export(out/(name+".glb"))
export_texture(neural,"galo-hd-neural")
export_texture(hybrid,"galo-hd-projetado")
report={"model":"stabilityai/TripoSR","input_sha256":hashlib.sha256(args.source.read_bytes()).hexdigest(),"conditioning_image_size":512,"source_image_size":list(Image.open(args.source).size),"padded_original_size":[w,h],"coarse_grid":args.coarse,"surface_grid":n,"fine_neural_samples":refined,"dense_triangles":dense_count,"textured_triangles":len(ix),"uv_texture_size":[R,R],"uv_surface_texels":len(valid),"direct_source_projection_texels":projected,"projection_silhouette_iou":float(iou),"projection_params":q.tolist(),"rigged":False,"elapsed_seconds":round(time.monotonic()-start,2),"limitations":"Neural back/occluded region; visible-side projection bakes original highlights; approximate roughness mask, not a fully segmented garment."}
(out/"report-hd.json").write_text(json.dumps(report,indent=2))
log(json.dumps(report,indent=2))
