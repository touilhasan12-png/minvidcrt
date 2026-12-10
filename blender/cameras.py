"""Cinematic camera blocking: establishing, dialogue push-in, blast shake, reaction."""
import math
import bpy
from mathutils import Vector

def _look(obj,point): obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def _kf(cam,frame,loc,target,lens=None,interp='BEZIER'):
    cam.location=loc
    if lens is not None: cam.data.lens=lens; cam.data.keyframe_insert('lens',frame=frame)
    _look(cam,target); cam.keyframe_insert('location',frame=frame); cam.keyframe_insert('rotation_euler',frame=frame)
    if cam.animation_data and cam.animation_data.action:
        for fc in cam.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                if round(k.co.x)==frame: k.interpolation=interp

def setup_camera(story,scene,rcfg,actors=None,timeline=None):
    vertical=story.get('meta',{}).get('format',{}).get('orientation','vertical')=='vertical'
    data=bpy.data.cameras.new('CinematicCamera'); data.lens=42 if vertical else 48; data.sensor_fit='HORIZONTAL'; data.clip_start=.05; data.clip_end=300
    cam=bpy.data.objects.new('CinematicCamera',data); scene.collection.objects.link(cam); scene.camera=cam
    fps=scene.render.fps; end=scene.frame_end
    events=(timeline or {}).get('events',[])
    blast=next((int(e['frame']) for e in events if e.get('type')=='tnt_explosion'),int(fps*7.2))
    # Start wide enough to show both actors entering the detailed village.
    _kf(cam,1,(0,-15.2,6.8),(0,.5,2.7),38)
    _kf(cam,int(fps*2.5),(0,-12.4,5.6),(0,.35,3.0),46)
    # Dialogue medium shot.
    _kf(cam,max(int(fps*3),blast-18),(-.25,-10.8,4.7),(-.25,.2,3.05),52)
    # Two-frame impact shake, then reaction framing including airborne chicken.
    _kf(cam,blast,(-.14,-10.45,4.82),(.05,.1,3.2),48,'LINEAR')
    _kf(cam,blast+2,(.16,-10.6,4.68),(0,.1,3.35),48,'LINEAR')
    _kf(cam,blast+5,(0,-10.7,4.8),(0,.15,3.65),46)
    _kf(cam,min(end,blast+int(fps*1.4)),(-.7,-9.8,5.15),(-.65,.15,3.85),55)
    _kf(cam,end,(-.65,-9.25,4.85),(-.7,.15,3.45),58)
    print(f'[voxelstory] cinematic camera: 7 keys blast_frame={blast} vertical={vertical}')
    return cam
