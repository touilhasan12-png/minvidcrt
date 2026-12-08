"""Camera presets shared by planner and Blender.

Each preset gives a lens, a start/end offset relative to the focus target,
and depth-of-field settings. Vertical framing uses a longer lens and
places the subject in the upper third.
"""

from __future__ import annotations

from typing import Any, Dict

# offsets are (x, y, z) relative to target in Blender world units (Z up)
CAMERA_PRESETS: Dict[str, Dict[str, Any]] = {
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

MOVEMENT_MODIFIERS: Dict[str, Dict[str, Any]] = {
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


def get_camera_plan(shot: str, movement: str, orientation: str) -> Dict[str, Any]:
    preset = dict(CAMERA_PRESETS.get(shot, CAMERA_PRESETS["wide_establishing"]))
    mod = MOVEMENT_MODIFIERS.get(movement, MOVEMENT_MODIFIERS["slow_dolly_forward"])
    preset["movement"] = movement
    preset["move_scale"] = mod.get("scale", 1.0)
    preset["orbit"] = bool(preset.get("orbit") or mod.get("orbit"))
    preset["shake"] = max(preset.get("shake", 0.0), mod.get("shake", 0.0))
    preset["pan"] = mod.get("pan", 0)
    if orientation == "vertical":
        preset["lens"] = preset["lens"] + 10
        preset["target_offset_z"] = 0.6  # subject sits in the upper third
        preset["distance_scale"] = 1.25
    else:
        preset["target_offset_z"] = 0.2
        preset["distance_scale"] = 1.0
    return preset
