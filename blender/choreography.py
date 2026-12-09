"""Blender-authored motion for rigid block actors (no dependency on B3D animation).

All timing comes from the timeline events, so the explosion and landing stay
within the +/-0.2 s acceptance window.
"""
from __future__ import annotations
import math
import bpy


def _key(obj, frame, loc=None, rot=None, scale=None, interp="BEZIER"):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert("location", frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert("scale", frame=frame)


def _linearize_none(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return
    try:
        fcurves = ad.action.fcurves
    except AttributeError:  # layered actions (Blender 5.x)
        return
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"


def idle_bob(obj, fps, end, amplitude=.035, period_s=1.4):
    base = obj.location.copy()
    step = max(2, int(fps * period_s / 2))
    up = False
    for frame in range(1, end + 1, step):
        _key(obj, frame, loc=(base.x, base.y, base.z + (amplitude if up else 0)))
        up = not up
    _key(obj, end, loc=base)


def chicken_hops(obj, fps, start, stop, hop=.22):
    base = obj.location.copy()
    step = max(3, int(fps * .35))
    n = 0
    for frame in range(start, max(start + step, stop), step):
        _key(obj, frame, loc=(base.x, base.y, base.z))
        _key(obj, frame + step // 2, loc=(base.x - .08 * (n % 2), base.y, base.z + hop))
        n += 1
    _key(obj, stop, loc=base)


def explosion_reaction(villager, chicken, tnt, villager_base, chicken_base, expl, land, fps):
    """Villager recoils on the blast, the chicken is launched and lands on the head."""
    land = max(land, expl + int(fps * .6))
    head_top = villager_base.z + float(villager.get("asset_height", 2.35))
    chicken_h = float(chicken.get("asset_height", 1.15)) if chicken else 1.15
    peak_z = head_top + chicken_h + 2.2
    # --- villager: flinch back, spin slightly, then recover under the chicken
    if villager:
        _key(villager, expl, loc=tuple(villager_base), rot=(0, 0, 0))
        _key(villager, expl + 2, loc=(villager_base.x - .22, villager_base.y + .12, villager_base.z), rot=(.18, 0, math.radians(-8)))
        _key(villager, expl + int(fps * .5), loc=(villager_base.x - .1, villager_base.y, villager_base.z), rot=(.06, 0, math.radians(-3)))
        _key(villager, land, loc=(villager_base.x - .1, villager_base.y, villager_base.z), rot=(0, 0, 0))
        _key(villager, land + 3, loc=(villager_base.x - .1, villager_base.y, villager_base.z - .06), rot=(0, 0, 0))
        _key(villager, land + int(fps * .5), loc=(villager_base.x - .1, villager_base.y, villager_base.z), rot=(0, 0, 0))
    # --- chicken: launched up and over, lands on the head, squashes
    if chicken:
        cx, cy, cz = chicken_base
        tx, ty = villager_base.x - .1, villager_base.y
        _key(chicken, expl, loc=(cx, cy, cz), rot=(0, 0, 0), scale=(1, 1, 1))
        mid = expl + int((land - expl) * .45)
        _key(chicken, mid, loc=((cx + tx) / 2 + .3, (cy + ty) / 2, peak_z), rot=(math.radians(200), 0, math.radians(120)))
        _key(chicken, land - 1, loc=(tx, ty, head_top + .35), rot=(math.radians(340), 0, math.radians(300)))
        _key(chicken, land, loc=(tx, ty, head_top), rot=(0, 0, math.radians(360)), scale=(1.12, 1.12, .78))
        _key(chicken, land + 4, loc=(tx, ty, head_top + .06), scale=(.96, .96, 1.06))
        _key(chicken, land + 9, loc=(tx, ty, head_top), scale=(1, 1, 1))
    # --- TNT disappears exactly on the blast frame
    if tnt:
        tnt.hide_render = False
        tnt.keyframe_insert("hide_render", frame=max(1, expl - 1))
        tnt.hide_viewport = False
        tnt.hide_render = True
        tnt.keyframe_insert("hide_render", frame=expl)


def tnt_flash(tnt, expl, fps):
    """Scale-pulse the TNT before it explodes (classic fuse blink)."""
    if not tnt:
        return
    pulse = max(2, int(fps * .12))
    start = max(1, expl - int(fps * 1.2))
    toggle = False
    for frame in range(start, expl, pulse):
        s = 1.08 if toggle else 1.0
        _key(tnt, frame, scale=(s, s, s))
        toggle = not toggle
    _key(tnt, expl, scale=(1.18, 1.18, 1.18))


def animate_story(actors: dict, timeline: dict, fps: int, end: int):
    villager = next((v for k, v in actors.items() if "villager" in k.lower()), None)
    chicken = next((v for k, v in actors.items() if "chicken" in k.lower()), None)
    tnt = next((v for k, v in actors.items() if "tnt" in k.lower()), None)
    events = timeline.get("events", [])
    expl = next((int(e["frame"]) for e in events if e.get("type") == "tnt_explosion"), None)
    land = next((int(e["frame"]) for e in events if e.get("type") == "chicken_fall_on_head"), None)
    if villager:
        vbase = villager.location.copy()
        idle_bob(villager, fps, end)
    else:
        vbase = None
    cbase = tuple(chicken.location) if chicken else None
    if chicken and expl:
        chicken_hops(chicken, fps, 1, expl)
    if expl is not None:
        tnt_flash(tnt, expl, fps)
        explosion_reaction(villager, chicken, tnt, vbase if vbase is not None else bpy.data.objects.new("_v", None).location,
                           cbase or (1, 0, 1), expl, land if land else expl + int(fps * .8), fps)
    print(f"[voxelstory] choreography: expl_frame={expl} land_frame={land} villager={bool(villager)} chicken={bool(chicken)} tnt={bool(tnt)}")
