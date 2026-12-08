"""Camera creation and animation inside Blender.

Presets are duplicated here so Blender does not need to import the engine
package (Blender ships its own Python without PyYAML/jsonschema).
"""

import math
import random

import bpy

CAMERA_PRESETS = {
    "wide_establishing": {"lens": 28, "start": (0.0, -14.0, 6.0), "end": (0.0, -11.0, 5.0), "dof": False},
    "slow_dolly_forward": {"lens": 32, "start": (0.0, -12.0, 3.5), "end": (0.0, -8.0, 3.0), "dof": True},
    "low_angle_hero": {"lens": 35, "start": (1.5, -5.0, 0.6), "end": (0.8, -4.2, 0.8), "dof": True},
    "medium_two_shot": {"lens": 45, "start": (3.5, -6.0, 2.0), "end": (2.5, -6.0, 2.0), "dof": True},
    "over_the_shoulder": {"lens": 50, "start": (-1.2, -2.5, 2.2), "end": (-1.0, -2.3, 2.1), "dof": True},
    "close_up_reaction": {"lens": 65, "start": (0.4, -3.2, 2.0), "end": (0.2, -2.6, 1.9), "dof": True},
    "orbit_reveal": {"lens": 35, "start": (-7.0, -7.0, 3.5), "end": (7.0, -7.0, 4.5), "dof": True, "orbit": True},
    "crane_up_reveal": {"lens": 30, "start": (0.0, -9.0, 1.5), "end": (0.0, -10.0, 8.0), "dof": False},
    "chase_follow": {"lens": 28, "start": (0.0, -5.0, 2.2), "end": (0.0, -4.5, 2.0), "dof": False, "shake": 0.06},
    "top_down_map": {"lens": 24, "start": (0.0, -2.0, 22.0), "end": (0.0, -2.0, 18.0), "dof": False},
}

MOVEMENT_MODIFIERS = {
    "static": {"scale": 0.0},
    "slow_dolly_forward": {"scale": 1.0},
    "slow_push_in": {"scale": 0.7},
    "gentle_orbit": {"scale": 0.6, "orbit": True},
    "slow_orbit": {"scale": 1.0, "orbit": True},
    "crane_up": {"scale": 1.0},
    "handheld": {"scale": 0.5, "shake": 0.08},
    "follow": {"scale": 1.0},
    "pan_left": {"scale": 0.4, "pan": -1},
    "pan_right": {"scale": 0.4, "pan": 1},
}


def resolve_preset(shot, movement, orientation):
    preset = dict(CAMERA_PRESETS.get(shot, CAMERA_PRESETS["wide_establishing"]))
    mod = MOVEMENT_MODIFIERS.get(movement, MOVEMENT_MODIFIERS["slow_dolly_forward"])
    preset["move_scale"] = mod.get("scale", 1.0)
    preset["orbit"] = bool(preset.get("orbit") or mod.get("orbit"))
    preset["shake"] = max(preset.get("shake", 0.0), mod.get("shake", 0.0))
    preset["pan"] = mod.get("pan", 0)
    if orientation == "vertical":
        preset["lens"] += 10
        preset["target_offset_z"] = 0.6
        preset["distance_scale"] = 1.25
    elif orientation == "square":
        preset["lens"] += 5
        preset["target_offset_z"] = 0.4
        preset["distance_scale"] = 1.1
    else:
        preset["target_offset_z"] = 0.2
        preset["distance_scale"] = 1.0
    return preset


def create_scene_camera(name, target_obj, preset, start_frame, end_frame, dof_distance=8.0, seed=3):
    """Create an animated camera that tracks `target_obj` for the given frames."""
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = preset["lens"]
    cam_data.clip_start = 0.05
    cam_data.clip_end = 400
    if preset.get("dof"):
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = target_obj
        cam_data.dof.aperture_fstop = 2.4
    cam = bpy.data.objects.new(name, cam_data)
    bpy.context.scene.collection.objects.link(cam)

    track_target = bpy.data.objects.new(f"{name}_target", None)
    track_target.empty_display_size = 0.4
    bpy.context.scene.collection.objects.link(track_target)
    constraint_target = track_target

    copy_loc = track_target.constraints.new("COPY_LOCATION")
    copy_loc.target = target_obj
    copy_loc.use_offset = True
    track_target.location = (0, 0, preset.get("target_offset_z", 0.2) + 1.2)

    track = cam.constraints.new("TRACK_TO")
    track.target = constraint_target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    base = target_obj.location
    ds = preset.get("distance_scale", 1.0)
    scale = preset.get("move_scale", 1.0)
    sx, sy, sz = preset["start"]
    ex, ey, ez = preset["end"]
    ex = sx + (ex - sx) * scale
    ey = sy + (ey - sy) * scale
    ez = sz + (ez - sz) * scale

    rng = random.Random(seed)
    shake = preset.get("shake", 0.0)
    frames = [start_frame, (start_frame + end_frame) // 2, end_frame]

    for i, frame in enumerate(frames):
        t = i / max(1, len(frames) - 1)
        if preset.get("orbit"):
            radius = math.hypot(sx, sy) * ds
            angle0 = math.atan2(sy, sx)
            angle = angle0 + math.radians(55) * t * max(0.4, scale)
            x = base.x + math.cos(angle) * radius
            y = base.y + math.sin(angle) * radius
            z = base.z + (sz + (ez - sz) * t)
        else:
            x = base.x + (sx + (ex - sx) * t) * ds + preset.get("pan", 0) * t * 2.0
            y = base.y + (sy + (ey - sy) * t) * ds
            z = base.z + (sz + (ez - sz) * t)
        if shake:
            x += rng.uniform(-shake, shake)
            z += rng.uniform(-shake, shake)
        cam.location = (x, y, z)
        cam.keyframe_insert("location", frame=frame)

    _ease(cam)
    return cam


def _ease(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        for kp in fcurve.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.easing = "EASE_IN_OUT"


def bind_camera_marker(scene, cam, frame, name):
    marker = scene.timeline_markers.new(name, frame=max(1, frame))
    marker.camera = cam
    return marker
