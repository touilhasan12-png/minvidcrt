"""Deterministic front-stage camera that frames the real actors."""
import bpy
from mathutils import Vector


def _look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def _cast_bounds(actors):
    pts = []
    for root in (actors or {}).values():
        meshes = [o for o in root.children_recursive if o.type == 'MESH'] if hasattr(root, 'children_recursive') else []
        for o in meshes:
            pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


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

    bpy.context.view_layer.update()
    bounds = _cast_bounds(actors)
    if bounds:
        lo, hi = bounds
        centre_x = (lo.x + hi.x) * .5
        # Head room for the chicken launch arc above the villager.
        top = hi.z + 2.6
        bottom = min(lo.z, 1.0) - .6
        height = max(2.5, top - bottom)
        target_z = bottom + height * .52
        # Vertical frame is narrow: distance is driven by height, not width.
        dist = height * (1.55 if vertical else 1.05) + 3.2
    else:
        centre_x, target_z, dist = 0.0, 2.0, 10.5 if vertical else 11.8

    cam.location = (centre_x, -dist, target_z + 1.15)
    target = (centre_x, 0.25, target_z)
    _look_at(cam, target)
    scene.camera = cam
    scene.frame_set(1)
    cam.keyframe_insert('location', frame=1)
    cam.keyframe_insert('rotation_euler', frame=1)
    cam.location.y += 0.55
    _look_at(cam, target)
    cam.keyframe_insert('location', frame=scene.frame_end)
    cam.keyframe_insert('rotation_euler', frame=scene.frame_end)
    print(f'[voxelstory] camera={tuple(round(v,2) for v in cam.location)} target={tuple(round(v,2) for v in target)} vertical={vertical}')
    return cam
