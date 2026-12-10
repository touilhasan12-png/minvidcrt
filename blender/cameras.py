"""Shot-driven camera with cuts, push-ins and reaction framing."""
import bpy
from mathutils import Vector

def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def shot(cam,frame,loc,target,lens):
    cam.location=loc;cam.data.lens=lens;aim(cam,target);cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame);cam.data.keyframe_insert('lens',frame=frame)
    if cam.animation_data and cam.animation_data.action and hasattr(cam.animation_data.action,'fcurves'):
        for fc in cam.animation_data.action.fcurves:
            for p in fc.keyframe_points:p.interpolation='CONSTANT'

def setup_camera(story,scene,rcfg,actors=None):
    fps=scene.render.fps; d=bpy.data.cameras.new('MainCam');d.sensor_fit='HORIZONTAL';d.clip_start=.05;d.clip_end=300
    cam=bpy.data.objects.new('MainCam',d);scene.collection.objects.link(cam);scene.camera=cam
    # Establish village, follow entrances, reveal TNT, punch in on blast, then reaction.
    shot(cam,1,(0,-15,6.4),(0,1,2.0),43)
    shot(cam,round(2.7*fps),(-5.8,-8.3,3.3),(-1.4,.2,2.0),55)
    shot(cam,round(4.1*fps),(5.4,-7.2,2.8),(1.1,.0,1.7),58)
    shot(cam,round(5.8*fps),(0,-7.1,2.65),(0,-.05,1.65),64)
    shot(cam,round(7.4*fps),(0,-8.9,3.35),(-.25,.05,2.0),52)
    blast=next((int(e['frame']) for e in story.get('_timeline_events',[]) if e.get('type')=='tnt_explosion'),round(8.2*fps))
    shot(cam,blast,(.2,-6.0,2.25),(.1,-.1,1.65),70)
    shot(cam,min(scene.frame_end,blast+8),(-2.9,-6.6,3.25),(-1.0,.15,2.3),62)
    shot(cam,scene.frame_end,(0,-10.5,4.0),(-.4,.15,2.2),50)
    print('[voxelstory] camera shot plan=8 cuts with village establish/action/reaction')
    return cam
