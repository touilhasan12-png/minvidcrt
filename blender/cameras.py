"""Deterministic front-stage camera that frames the entire block scene."""
import bpy
from mathutils import Vector


def _look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def setup_camera(story, scene, rcfg, actors=None):
    fmt = story.get('meta', {}).get('format', {})
    vertical = fmt.get('orientation', 'vertical') == 'vertical'
    data = bpy.data.cameras.new('MainCam')
    data.lens = 46 if vertical else 50
    data.sensor_fit = 'HORIZONTAL'
    data.dof.use_dof = False
    data.clip_start = 0.05
    data.clip_end = 300
    cam = bpy.data.objects.new('MainCam', data)
    scene.collection.objects.link(cam)
    # Actor faces point toward -Y, therefore the camera must be on -Y.
    cam.location = (0.0, -10.5 if vertical else -11.8, 3.25)
    target = (0.0, 0.25, 2.0)
    _look_at(cam, target)
    scene.camera = cam
    # Very small push-in. Recalculate rotation at both ends to keep the cast centred.
    scene.frame_set(1)
    cam.keyframe_insert('location', frame=1)
    cam.keyframe_insert('rotation_euler', frame=1)
    cam.location.y += 0.55
    _look_at(cam, target)
    cam.keyframe_insert('location', frame=scene.frame_end)
    cam.keyframe_insert('rotation_euler', frame=scene.frame_end)
    print(f'[voxelstory] camera={tuple(round(v,2) for v in cam.location)} target={target} vertical={vertical}')
    return cam
