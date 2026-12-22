import bpy,math,os
from math import sin,cos
from mathutils import Vector
# Render the exported GLB itself, not the pre-export Blender source.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=os.environ['GALO_360_GLB'])
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=16 if os.environ.get("GALO_DETAIL_ONLY") else 28;s.cycles.use_denoising=False;s.cycles.max_bounces=4;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.09
s.render.resolution_x=768 if os.environ.get("GALO_DETAIL_ONLY") else 1024;s.render.resolution_y=s.render.resolution_x;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.5
s.world.use_nodes=True
nodes=s.world.node_tree.nodes;links=s.world.node_tree.links
bg=nodes.get('Background');hdr=nodes.new('ShaderNodeTexEnvironment');hdr.image=bpy.data.images.load(str(__import__('pathlib').Path(__file__).resolve().parents[1]/'godot/assets/galo-studio.hdr'));links.new(hdr.outputs['Color'],bg.inputs['Color']);bg.inputs['Strength'].default_value=.55
# camera background stays neutral, not the environment image
lightpath=nodes.new('ShaderNodeLightPath');other=nodes.new('ShaderNodeBackground');other.inputs['Color'].default_value=(.105,.18,.23,1);other.inputs['Strength'].default_value=.8
mix=nodes.new('ShaderNodeMixShader');links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0]);links.new(bg.outputs[0],mix.inputs[1]);links.new(other.outputs[0],mix.inputs[2]);links.new(mix.outputs[0],nodes.get('World Output').inputs[0])
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def area(name,pos,energy,color,size):
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.color=color;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,0,.7))
area('Softbox warm front',(2.4,3.8,4.0),220,(1,.91,.80),2.5)
area('Blue rim',(-3,-2.5,2.4),180,(.59,.77,1),2.1)
area('Soft front fill',(-3,3,2),70,(.84,.93,1),2.5)
area('Overhead reflection',(0,-.8,4),105,(1,1,1),1.5)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015));plane=bpy.context.object;m=bpy.data.materials.new('Studio slate');m.diffuse_color=(.12,.19,.23,1);plane.data.materials.append(m)
bpy.ops.object.camera_add();cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.84
for i,tag in enumerate(('Left','Right')):
 leg=bpy.data.objects[tag+'Leg'];a=.28 if i==0 else -.28;leg.rotation_euler.x=a;leg.location.z=.384+.339*(math.cos(a)-1)+.008*math.sin(a)
 obj=bpy.data.objects[tag+'SeamlessLeg'];key=obj.data.shape_keys.key_blocks['AnkleBack' if a>0 else 'AnkleForward'];key.value=abs(a)/.65
# Inspect both lateral sides, front, and three-quarter views from the actual GLB.
angles=[0,45,90,135,180,225,270,315] if not os.environ.get("GALO_DETAIL_ONLY") else []
for az in angles:
 a=math.radians(az);cam.location=(3.8*sin(a),3.8*cos(a)-.11,1.30);aim(cam,(0,-.11,.75));s.render.filepath=str(__import__('pathlib').Path(os.environ['GALO_360_DIR'])/f'render-{az:03d}.png');bpy.ops.render.render(write_still=True)
cam.data.ortho_scale=.88
for az in [45,90,270,0,180] if os.environ.get("GALO_DETAIL_ONLY") else [45,90,180]:
 a=math.radians(az);cam.location=(3.8*sin(a),3.8*cos(a)+.11,1.43);aim(cam,(0,.24,1.04))
 s.render.filepath=str(__import__('pathlib').Path(os.environ['GALO_360_DIR'])/f'detail-{az:03d}.png');bpy.ops.render.render(write_still=True)
