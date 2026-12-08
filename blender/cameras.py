"""Cinematic cameras: front_stage, wide_establishing, orbit, etc."""
from __future__ import annotations
import bpy, math

SHOT_PRESETS = {
    "front_stage":       {"pos": (0, 2.65, 7.5), "rot": (-10, 0, 0), "lens": 58},
    "wide_establishing": {"pos": (0, 4.0, 11.0), "rot": (-16, 0, 0), "lens": 35},
    "close_up":          {"pos": (0, 2.0, 3.5),  "rot": (-5, 0, 0),  "lens": 85},
    "low_angle":         {"pos": (0, 0.5, 5.0),  "rot": (10, 0, 0),  "lens": 50},
    "over_shoulder":     {"pos": (0.9, 2.1, 4.0), "rot": (-8, 0, 5), "lens": 55},
    "top_down":          {"pos": (0, 10, 0.5),    "rot": (-88, 0, 0), "lens": 50},
}

def _vertical_fix(cam_data, orientation: str):
    if orientation == "vertical": cam_data.lens *= 1.28

def setup_camera(story: dict, scene: bpy.types.Scene, rcfg: dict):
    fmt = story.get("meta", {}).get("format", {})
    orientation = fmt.get("orientation", "vertical")
    first_scene = (story.get("scenes") or [{}])[0]
    cam_intent = first_scene.get("camera") or {}
    if isinstance(cam_intent, str): shot_name = cam_intent
    elif isinstance(cam_intent, dict): shot_name = cam_intent.get("mode") or cam_intent.get("shot") or "front_stage"
    else: shot_name = "front_stage"
    preset = SHOT_PRESETS.get(shot_name, SHOT_PRESETS["front_stage"])
    cam_data = bpy.data.cameras.new("MainCam")
    cam_data.lens = float(preset["lens"]); cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = 7.0; cam_data.dof.aperture_fstop = 8.0
    _vertical_fix(cam_data, orientation)
    cam_obj = bpy.data.objects.new("MainCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = preset["pos"]
    cam_obj.rotation_euler = tuple(math.radians(r) for r in preset["rot"])
    scene.camera = cam_obj
    # Subtle dolly push over the whole sequence
    scene.frame_set(1); cam_obj.keyframe_insert(data_path="location")
    scene.frame_set(scene.frame_end)
    cam_obj.location = (cam_obj.location[0], cam_obj.location[1], cam_obj.location[2] - 0.9)
    cam_obj.keyframe_insert(data_path="location")
    # Smooth the f-curve
    for action in bpy.data.actions:
        for fc in action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "BEZIER"
