"""Open the generated mesh in Blender without changing the approved game GLB.
Retain the original neural mesh and an editable, lightly smoothed study.
"""
import bpy
import sys
from pathlib import Path
from mathutils import Vector

args=sys.argv[sys.argv.index("--")+1:]
source,output=map(Path,args[:2])
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(source))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
if not meshes:
    raise RuntimeError("GLB did not contain a mesh")
original=bpy.data.collections.new("TripoSR - geometria original")
study=bpy.data.collections.new("Blender - estudo de suavização")
bpy.context.scene.collection.children.link(original)
bpy.context.scene.collection.children.link(study)
for obj in meshes:
    for collection in list(obj.users_collection):
        collection.objects.unlink(obj)
    original.objects.link(obj)
    obj.name="TripoSR - malha original"
    dup=obj.copy()
    dup.data=obj.data.copy()
    study.objects.link(dup)
    dup.name="Estudo - transições suaves"
    for p in dup.data.polygons:p.use_smooth=True
    # Non-destructive Laplacian fairing leaves the raw result available.
    mod=dup.modifiers.new("Suavização ligeira (editável)", "LAPLACIANSMOOTH")
    mod.iterations=3
    mod.lambda_factor=0.16
    mod.use_volume_preserve=True
    print(f"Imported {len(obj.data.vertices)} vertices, {len(obj.data.polygons)} faces")
    dup.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
study.hide_viewport=True
study.hide_render=True
bpy.context.scene.world.color=(0.12,0.12,0.12)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            area.spaces.active.shading.type="MATERIAL"
            area.spaces.active.region_3d.view_distance=2.2
            area.spaces.active.region_3d.view_location=Vector((0,0,0))
output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
