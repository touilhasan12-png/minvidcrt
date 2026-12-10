"""Shot-driven camera: hard cuts between shots, slow push-in inside each shot."""
import bpy
from mathutils import Vector


def _aim(o, p):
    o.rotation_euler = (Vector(p) - o.location).to_track_quat('-Z', 'Y').to_euler()


def _key(cam, frame, loc, target, lens):
    cam.location = loc; cam.data.lens = lens; _aim(cam, target)
    cam.keyframe_insert('location', frame=frame); cam.keyframe_insert('rotation_euler', frame=frame)
    cam.data.keyframe_insert('lens', frame=frame)


def _linear(idblock):
    ad = idblock.animation_data
    if ad and ad.action and hasattr(ad.action, 'fcurves'):
        for fc in ad.action.fcurves:
            for p in fc.keyframe_points:
                p.interpolation = 'LINEAR'


def setup_camera(story, scene, rcfg, actors=None):
    fps = scene.render.fps; end = scene.frame_end
    vertical = story.get('meta', {}).get('format', {}).get('orientation', 'vertical') == 'vertical'
    d = bpy.data.cameras.new('MainCam'); d.sensor_fit = 'HORIZONTAL'; d.clip_start = .05; d.clip_end = 300
    cam = bpy.data.objects.new('MainCam', d); scene.collection.objects.link(cam); scene.camera = cam
    events = story.get('_timeline_events', [])
    blast = next((int(e['frame']) for e in events if e.get('type') == 'tnt_explosion'), round(8.2 * fps))
    land = next((int(e['frame']) for e in events if e.get('type') == 'chicken_fall_on_head'), blast + round(.95 * fps))
    k = 1.0 if vertical else .78  # horizontal frames are wider: pull lenses in
    F = lambda s: max(1, round(s * fps))
    # (start_frame, camera, target, lens). Each shot pushes in 10% toward its target.
    shots = [
        (1,          (0, -16, 6.8),      (0, 1, 2.2),        40),   # establish village
        (F(1.6),     (-7.2, -6.2, 2.9),  (-2.6, -.4, 2.0),   50),   # villager walking
        (F(3.2),     (5.6, -6.8, 2.5),   (1.6, 0, 1.6),      58),   # chicken pecking
        (F(4.6),     (-3.6, -6.4, 2.6),  (-1.5, .2, 2.2),    62),   # villager notices
        (F(6.5),     (1.6, -4.6, 1.9),   (.35, -.1, 1.45),   70),   # chicken pecks fuse (low angle)
        (F(7.6),     (0, -8.4, 3.0),     (-.3, -.05, 1.9),   52),   # standoff two-shot
        (blast,      (.3, -5.6, 2.1),    (.15, -.2, 1.6),    66),   # blast punch-in
        (blast + 6,  (-1.0, -9.5, 4.2),  (-.8, .1, 3.2),     44),   # follow the launch
        (land,       (-1.4, -5.2, 3.6),  (-1.25, .2, 3.4),   60),   # chicken on head
    ]
    shots = [s for s in shots if s[0] <= end]
    for i, (f, loc, tgt, lens) in enumerate(shots):
        nxt = shots[i + 1][0] if i + 1 < len(shots) else end + 1
        _key(cam, f, loc, tgt, lens * k)
        last = max(f, nxt - 1)
        if last > f:
            L, T = Vector(loc), Vector(tgt)
            _key(cam, last, tuple(L + (T - L) * .10), tgt, lens * k)
    _linear(cam); _linear(d)
    print(f'[voxelstory] camera shots={len(shots)} blast={blast} land={land} vertical={vertical}')
    return cam
