"""Render actual GLB, not concept art. Blender CPU Cycles."""
import bpy, math, sys, json, struct
from pathlib import Path
from mathutils import Vector, Quaternion
ROOT=Path(__file__).resolve().parents[2];DOC=ROOT/'docs/experiments/besteiro';GLB=ROOT/'unity/Assets/DockBit/Models/besteiro/Besteiro.glb'
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.context.scene.render.fps=60; bpy.ops.import_scene.gltf(filepath=str(GLB))
scene=bpy.context.scene
rig=[o for o in scene.objects if o.animation_data]
print('Imported animations',[(o.name,[t.name for t in o.animation_data.nla_tracks]) for o in rig],flush=True)
for o in rig:
 o.animation_data.action=None
 for tr in o.animation_data.nla_tracks:tr.mute=True
raw=GLB.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);byname={n['name']:n for n in doc['nodes']}
def base(o):
 n=byname[o.name];x,y,z=n.get('translation',(0,0,0));qx,qy,qz,qw=n.get('rotation',(0,0,0,1));sx,sy,sz=n.get('scale',(1,1,1))
 return Vector((x,-z,y)),Quaternion((qw,qx,-qz,qy)),Vector((sx,sz,sy))
rest={o.name:base(o) for o in rig}
def pose(kind,frame):
 for o in rig:
  o.animation_data.action=None
  for tr in o.animation_data.nla_tracks:tr.mute=True
 for o in rig:
  l,q,s=rest[o.name];o.location=l;o.rotation_quaternion=q;o.scale=s
 for o in rig:
  for tr in o.animation_data.nla_tracks:tr.mute=tr.name!=kind
 scene.frame_set(frame)
 bpy.context.view_layer.update()
def area(name,loc,energy,col,size,target=(0,0,1.08)):
 data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.color=col;data.shape='DISK';data.size=size
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=1.05,depth=.075,location=(0,0,-.045));floor=bpy.context.object;floor.name='Preview platform';mat=bpy.data.materials.new('Slate');mat.diffuse_color=(.09,.15,.18,1);floor.data.materials.append(mat)
bevel=floor.modifiers.new('Soft edge','BEVEL');bevel.width=.025;bevel.segments=3;floor.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=2.40;scene.camera=cam
area('Key',(3,5,5),570,(1,.84,.68),3.0);area('Fill',(-4,3,2.5),340,(.62,.79,1),3.0);area('Rim',(1,-4,4),720,(1,.84,.62),2.1)
scene.world.use_nodes=True;scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.105,.18,.23,1);scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.55
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=44;scene.cycles.use_denoising=False
scene.render.resolution_x=720;scene.render.resolution_y=850;scene.render.resolution_percentage=100
scene.render.fps=60
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
def render(name,loc,kind='Idle',frame=1,red=False):
 pose(kind,frame);m=bpy.data.materials.get('BesteiroTeamTextile');m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.38,.025,.032,1) if red else (.014,.074,.33,1)
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1.03))-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(DOC/name)
 bpy.ops.render.render(write_still=True)
render('azul-frente.png',(3.0,6.6,2.6))
render('azul-costas.png',(-3,-6,2.6))
render('vermelho-perfil.png',(-6,2.1,2.6),red=True)
render('corrida.png',(4.7,4.7,2.4),'Run',8)
render('ataque.png',(-3.2,6.3,2.5),'Attack',39)
