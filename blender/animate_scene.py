"""Animation layer: idle, walk, talk, point, surprise, plus mouth cues.

The animator reads the planner timeline and the scene action text, picks an
action preset per scene, and keyframes the character parts.
"""

import math

import bpy

ACTION_KEYWORDS = {
    "walk": ["walk", "walks", "moves", "approaches", "steps"],
    "run": ["run", "runs", "escapes", "chase", "rushes", "sprint"],
    "point": ["point", "points", "shows", "warns", "stop"],
    "surprise": ["surprised", "shocked", "gasp", "notices", "strange", "glow"],
    "idle": ["stands", "waits", "looks", "watches"],
}

MOUTH_OPEN = {"A": 0.1, "B": 0.35, "C": 0.6, "D": 0.9, "E": 0.7, "F": 0.5, "G": 0.4, "H": 0.45, "X": 0.0}


def pick_action(text):
    low = (text or "").lower()
    for action, words in ACTION_KEYWORDS.items():
        for w in words:
            if w in low:
                return action
    return "idle"


def _key(obj, path, frame, value=None):
    if value is not None:
        setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame)


def animate_idle(char, start, end, fps):
    root = char["root"]
    body = char["body"]
    period = max(6, int(fps * 1.6))
    frame = start
    up = True
    base_z = body.location.z
    while frame <= end:
        body.location.z = base_z + (0.045 if up else -0.02)
        body.keyframe_insert("location", frame=frame)
        root.rotation_euler.z += 0.0
        root.keyframe_insert("rotation_euler", frame=frame)
        up = not up
        frame += period // 2
    _swing(char["arm_l"], start, end, fps, amplitude=0.08, period=2.4)
    _swing(char["arm_r"], start, end, fps, amplitude=-0.08, period=2.4)


def animate_walk(char, start, end, fps, distance=4.0, speed=1.0):
    root = char["root"]
    x0, y0, z0 = root.location
    root.location = (x0, y0, z0)
    root.keyframe_insert("location", frame=start)
    root.location = (x0, y0 + distance * speed, z0)
    root.keyframe_insert("location", frame=end)
    cycle = max(8, int(fps * 0.55 / max(0.4, speed)))
    _swing(char["leg_l"], start, end, fps, amplitude=0.55 * speed, period=cycle / fps)
    _swing(char["leg_r"], start, end, fps, amplitude=-0.55 * speed, period=cycle / fps)
    _swing(char["arm_l"], start, end, fps, amplitude=-0.45 * speed, period=cycle / fps)
    _swing(char["arm_r"], start, end, fps, amplitude=0.45 * speed, period=cycle / fps)


def animate_point(char, start, end, fps):
    arm = char["arm_r"]
    mid = start + int((end - start) * 0.25)
    hold = start + int((end - start) * 0.8)
    arm.rotation_euler.x = 0.0
    arm.keyframe_insert("rotation_euler", frame=start)
    arm.rotation_euler.x = math.radians(-95)
    arm.keyframe_insert("rotation_euler", frame=mid)
    arm.keyframe_insert("rotation_euler", frame=hold)
    arm.rotation_euler.x = 0.0
    arm.keyframe_insert("rotation_euler", frame=end)
    animate_idle(char, start, end, fps)


def animate_surprise(char, start, end, fps):
    root = char["root"]
    head = char["head"]
    hit = start + max(2, int(fps * 0.3))
    x, y, z = root.location
    root.keyframe_insert("location", frame=start)
    root.location = (x, y - 0.35, z)
    root.keyframe_insert("location", frame=hit)
    root.location = (x, y - 0.1, z)
    root.keyframe_insert("location", frame=min(end, hit + int(fps * 0.6)))
    head.rotation_euler.x = 0.0
    head.keyframe_insert("rotation_euler", frame=start)
    head.rotation_euler.x = math.radians(-12)
    head.keyframe_insert("rotation_euler", frame=hit)
    head.rotation_euler.x = 0.0
    head.keyframe_insert("rotation_euler", frame=end)
    for arm, sign in ((char["arm_l"], 1), (char["arm_r"], -1)):
        arm.rotation_euler.x = 0.0
        arm.keyframe_insert("rotation_euler", frame=start)
        arm.rotation_euler.x = math.radians(-55 * 1)
        arm.rotation_euler.y = math.radians(18 * sign)
        arm.keyframe_insert("rotation_euler", frame=hit)
        arm.rotation_euler.x = 0.0
        arm.rotation_euler.y = 0.0
        arm.keyframe_insert("rotation_euler", frame=end)


def _swing(obj, start, end, fps, amplitude=0.4, period=0.8):
    step = max(2, int(fps * period / 2))
    frame = start
    sign = 1
    while frame <= end:
        obj.rotation_euler.x = amplitude * sign
        obj.keyframe_insert("rotation_euler", frame=frame)
        sign *= -1
        frame += step
    obj.rotation_euler.x = 0.0
    obj.keyframe_insert("rotation_euler", frame=end)


def animate_talk(char, lines, fps, lipsync_map=None):
    """Open and close the mouth across each dialogue line."""
    mouth = char["mouth"]
    base_scale = tuple(mouth.scale)
    for line in lines:
        start_f = int(line["start_frame"])
        end_f = int(line["end_frame"])
        cues = (lipsync_map or {}).get(f"{line['scene_id']}_{line['index']:02d}")
        mouth.scale = base_scale
        mouth.keyframe_insert("scale", frame=max(1, start_f - 1))
        if cues:
            for cue in cues:
                f = start_f + int(cue["start"] * fps)
                if f > end_f:
                    break
                openness = MOUTH_OPEN.get(cue["value"], 0.4)
                mouth.scale = (base_scale[0], base_scale[1], base_scale[2] * (1.0 + openness * 4.0))
                mouth.keyframe_insert("scale", frame=f)
        else:
            f = start_f
            step = max(2, int(fps * 0.11))
            open_state = True
            while f <= end_f:
                factor = 3.2 if open_state else 1.0
                mouth.scale = (base_scale[0], base_scale[1], base_scale[2] * factor)
                mouth.keyframe_insert("scale", frame=f)
                open_state = not open_state
                f += step
        mouth.scale = base_scale
        mouth.keyframe_insert("scale", frame=end_f + 1)


def apply_scene_actions(characters, scene_plan, fps, lipsync_map=None):
    """Apply an action preset to every character for one scene."""
    start = max(1, int(scene_plan["start_frame"]) + 1)
    end = max(start + 1, int(scene_plan["end_frame"]))
    action = pick_action(scene_plan.get("action", ""))
    speakers = {l["character"] for l in scene_plan.get("lines", [])}

    for cid, char in characters.items():
        if action == "walk" and (not speakers or cid in speakers):
            animate_walk(char, start, end, fps, distance=3.0, speed=1.0)
        elif action == "run" and (not speakers or cid in speakers):
            animate_walk(char, start, end, fps, distance=7.0, speed=1.8)
        elif action == "point" and cid in speakers:
            animate_point(char, start, end, fps)
        elif action == "surprise":
            animate_surprise(char, start, end, fps)
        else:
            animate_idle(char, start, end, fps)

    for cid in speakers:
        char = characters.get(cid)
        if not char:
            continue
        lines = [l for l in scene_plan["lines"] if l["character"] == cid]
        animate_talk(char, lines, fps, lipsync_map)
    return action
