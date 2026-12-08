"""Front-stage camera with correct Blender Z-up coordinates and safe framing."""
import bpy,math
from mathutils import Vector

def setup_camera(story,scene,rcfg):
 fmt=story.get('meta',{}).get('format',{});vertical=fmt.get('orientation','vertical')=='vertical'
 data=bpy.data.cameras.new('MainCam');data.lens=52 if vertical else 45;data.dof.use_dof=False
 cam=bpy.data.objects.new('MainCam',data);scene.collection.objects.link(cam);cam.location=(0,7.0,2.8 if vertical else 2.5)
 target=Vector((0,0,1.35));cam.rotation_euler=(target-Vector(cam.location)).to_track_quat('-Z','Y').to_euler();scene.camera=cam
 scene.frame_set(1);cam.keyframe_insert('location');scene.frame_set(scene.frame_end);cam.location.y-=.5;cam.keyframe_insert('location')
 return cam
