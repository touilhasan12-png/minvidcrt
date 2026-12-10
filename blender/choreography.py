"""Readable, energetic root animation for VoxeLibre actors.

Imported B3D skeletal clips are unreliable in Blender 4.2, so every actor is
animated on its root: walk cycles with bob + sway, pecks, recoil, launch arc,
squash on landing. Timing comes from timeline events (+/-0.2 s acceptance).

Facing convention: root yaw 0 faces -Y (toward the camera). A move direction
(dx, dy) therefore needs yaw = atan2(dx, -dy).
"""
import math


def key(o, f, loc=None, rot=None, scale=None, interp='BEZIER'):
    f = max(1, int(f))
    if loc is not None:
        o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None:
        o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None:
        o.scale = scale; o.keyframe_insert('scale', frame=f)
    ad = o.animation_data
    if ad and ad.action and hasattr(ad.action, 'fcurves'):
        for fc in ad.action.fcurves:
            for p in fc.keyframe_points:
                if p.co[0] == f:
                    p.interpolation = interp


def facing(a, b):
    return math.atan2(b[0] - a[0], -(b[1] - a[1]))


def walk(o, start, end, a, b, bob=.09, steps=6):
    yaw = facing(a, b)
    key(o, start, a, (0, 0, yaw))
    n = steps * 2
    for i in range(1, n):
        t = i / n
        f = round(start + (end - start) * t)
        z = a[2] + (bob if i % 2 else 0)
        sway = math.radians(5 if i % 4 == 1 else (-5 if i % 4 == 3 else 0))
        key(o, f, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, z), (0, sway, yaw))
    key(o, end, b, (0, 0, yaw))


def animate_story(actors, timeline, fps, end):
    v = next((x for k, x in actors.items() if 'villager' in k.lower()), None)
    c = next((x for k, x in actors.items() if 'chicken' in k.lower()), None)
    t = next((x for k, x in actors.items() if 'tnt' in k.lower()), None)
    events = timeline.get('events', [])
    expl = next((int(e['frame']) for e in events if e.get('type') == 'tnt_explosion'), round(8.2 * fps))
    land = next((int(e['frame']) for e in events if e.get('type') == 'chicken_fall_on_head'), expl + round(.95 * fps))
    land = max(land, expl + round(.6 * fps))
    F = lambda s: round(s * fps)
    Z = 1.02
    vstart, vstop, vnear = (-4.6, -1.2, Z), (-1.7, .2, Z), (-.85, -.05, Z)
    cstart, cstop, cnear = (4.6, -1.1, Z), (1.55, .05, Z), (.45, -.05, Z)

    # --- Villager: walks in, presents to camera, gestures, steps toward the chicken, recoils.
    if v:
        walk(v, 1, F(2.6), vstart, vstop, .08, 7)
        key(v, F(2.9), vstop, (0, 0, 0))                                   # turns to camera
        key(v, F(3.4), (vstop[0], vstop[1], Z + .06), (math.radians(-6), 0, 0))  # proud lean
        key(v, F(3.9), vstop, (0, 0, 0))
        key(v, F(4.6), vstop, (0, 0, facing(vstop, cstop)))               # notices chicken
        key(v, F(5.0), (vstop[0], vstop[1], Z + .12), (0, 0, facing(vstop, cstop)))  # startled hop
        key(v, F(5.2), vstop, (0, 0, facing(vstop, cstop)))
        walk(v, F(5.6), F(7.2), vstop, vnear, .07, 5)
        key(v, F(7.6), vnear, (0, math.radians(8), facing(vnear, cnear)))  # finger-wag tilt
        key(v, F(7.9), vnear, (0, math.radians(-8), facing(vnear, cnear)))
        key(v, expl, vnear, (0, 0, 0))
        key(v, expl + 3, (vnear[0] - .55, vnear[1] + .3, Z + .28), (math.radians(20), 0, math.radians(-22)))
        key(v, expl + 10, (vnear[0] - .4, vnear[1] + .25, Z), (math.radians(6), 0, math.radians(-8)))
        key(v, land, (vnear[0] - .4, vnear[1] + .25, Z), (0, 0, 0))
        key(v, land + 3, (vnear[0] - .4, vnear[1] + .25, Z - .07), (0, 0, 0), (1.04, 1.04, .94))
        key(v, land + 9, (vnear[0] - .4, vnear[1] + .25, Z), (0, 0, 0), (1, 1, 1))
        for i in range(3):  # dazed head shake until the end
            f = land + 12 + i * 8
            if f < end:
                key(v, f, (vnear[0] - .4, vnear[1] + .25, Z), (0, 0, math.radians(10 if i % 2 else -10)))
        if land + 40 < end:
            key(v, land + 40, (vnear[0] - .4, vnear[1] + .25, Z), (0, 0, 0))

    # --- Chicken: struts in, pecks the ground, wanders to the TNT, pecks the fuse, launched.
    if c:
        walk(c, 1, F(3.2), cstart, cstop, .14, 9)
        for n in range(4):
            f = F(3.35 + n * .36)
            key(c, f, cstop, (math.radians(28), 0, facing(cstart, cstop)))
            key(c, f + 4, (cstop[0], cstop[1], Z + .1), (0, 0, facing(cstart, cstop)))
        walk(c, F(5.1), F(6.4), cstop, cnear, .12, 5)
        for n in range(3):  # pecks the TNT fuse
            f = F(6.6 + n * .38)
            key(c, f, cnear, (math.radians(32), 0, facing(cnear, (.15, -.2, Z))))
            key(c, f + 4, cnear, (0, 0, facing(cnear, (.15, -.2, Z))))
        key(c, F(7.9), cnear, (0, 0, 0), (1, 1, 1))                       # freezes, looks at camera
        key(c, expl, cnear, (0, 0, 0), (1, 1, 1))
        top = Z + float(v.get('asset_height', 2.35)) if v else Z + 2.35
        head = (vnear[0] - .4, vnear[1] + .25)
        mid = expl + max(5, (land - expl) // 2)
        key(c, expl + 2, (cnear[0], cnear[1], Z + .8), (math.radians(60), 0, math.radians(40)), (.9, .9, 1.2))
        key(c, mid, ((cnear[0] + head[0]) / 2, (cnear[1] + head[1]) / 2, top + 2.4), (math.radians(220), 0, math.radians(160)), (1, 1, 1))
        key(c, land - 1, (head[0], head[1], top + .3), (math.radians(350), 0, math.radians(330)))
        key(c, land, (head[0], head[1], top), (0, 0, math.radians(360)), (1.18, 1.18, .72))
        key(c, land + 5, (head[0], head[1], top + .08), (0, 0, math.radians(360)), (.95, .95, 1.08))
        key(c, land + 10, (head[0], head[1], top), (0, 0, math.radians(360)), (1, 1, 1))

    # --- TNT: pulses faster and faster, then vanishes on the blast frame.
    if t:
        base = (.15, -.2, Z)
        key(t, 1, base, (0, 0, 0), (1, 1, 1))
        start = max(2, expl - F(1.6))
        f = start; on = False; gap = 6
        while f < expl:
            key(t, f, base, (0, 0, 0), (1.13, 1.13, 1.13) if on else (1, 1, 1), 'CONSTANT')
            on = not on; f += gap; gap = max(2, gap - 1 if not on else gap)
        t.hide_render = False; t.keyframe_insert('hide_render', frame=max(1, expl - 1))
        t.hide_render = True; t.keyframe_insert('hide_render', frame=expl)
    print(f'[voxelstory] cinematic choreography expl={expl} land={land} moving_villager={bool(v)} moving_chicken={bool(c)}')
