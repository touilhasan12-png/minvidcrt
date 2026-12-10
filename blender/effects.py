"""Explosion: flash core, expanding smoke puffs and flying block debris (no volumes, EEVEE-cheap)."""
import bpy, math, random


def _emit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0]); return m


def _diffuse(name, color):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = 1
    return m


def _vis(o, start, stop):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=max(0, start - 1))
    o.hide_render = False; o.keyframe_insert('hide_render', frame=start)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=stop)


def _cube(size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=size, location=loc); o = bpy.context.object
    o.data.materials.append(mat); return o


def explosion(pos, frame, collection=None):
    rng = random.Random(42)
    x, y, z = pos
    core_mat = _emit('blast_core', (1, .55, .12, 1), 14)
    # Blocky fireball: one emissive cube that expands and collapses.
    core = _cube(.4, pos, core_mat)
    core.scale = (.2, .2, .2); core.keyframe_insert('scale', frame=frame)
    core.scale = (6, 6, 5); core.keyframe_insert('scale', frame=frame + 3)
    core.scale = (.1, .1, .1); core.keyframe_insert('scale', frame=frame + 10)
    _vis(core, frame, frame + 11)
    # Flash light.
    ld = bpy.data.lights.new('blast_light', 'POINT'); ld.color = (1, .6, .25); ld.shadow_soft_size = 1
    lo = bpy.data.objects.new('blast_light', ld); bpy.context.scene.collection.objects.link(lo); lo.location = (x, y - .5, z + .5)
    for f, e in ((frame - 1, 0), (frame, 6000), (frame + 4, 1500), (frame + 12, 0)):
        ld.energy = e; ld.keyframe_insert('energy', frame=max(1, f))
    # Grey smoke puffs that rise and grow.
    smoke = _diffuse('blast_smoke', (.55, .55, .55, 1))
    for i in range(9):
        a = i / 9 * math.tau
        p = _cube(.5, (x + math.cos(a) * .3, y + math.sin(a) * .3, z), smoke)
        p.scale = (.2, .2, .2); p.keyframe_insert('scale', frame=frame + 1); p.keyframe_insert('location', frame=frame + 1)
        p.location = (x + math.cos(a) * 1.6, y + math.sin(a) * 1.0, z + 1.2 + rng.random() * 1.2)
        s = 1.6 + rng.random(); p.scale = (s, s, s)
        p.keyframe_insert('scale', frame=frame + 14); p.keyframe_insert('location', frame=frame + 14)
        p.scale = (.05, .05, .05); p.keyframe_insert('scale', frame=frame + 34)
        _vis(p, frame + 1, frame + 35)
    # Block debris (TNT red, sand, dirt) flying on ballistic arcs.
    mats = [_diffuse('deb_red', (.8, .05, .03, 1)), _diffuse('deb_sand', (.9, .82, .6, 1)), _diffuse('deb_dirt', (.42, .25, .1, 1))]
    for i in range(18):
        a = rng.random() * math.tau; sp = 1.5 + rng.random() * 2.5; up = 2 + rng.random() * 2
        d = _cube(.18, pos, mats[i % 3])
        for k in range(0, 21, 4):
            t = k / fps if (fps := bpy.context.scene.render.fps) else k / 24
            d.location = (x + math.cos(a) * sp * t, y + math.sin(a) * sp * t * .6, max(1.05, z + up * t - 4.9 * t * t))
            d.rotation_euler = (k * .4, k * .3, 0)
            d.keyframe_insert('location', frame=frame + k); d.keyframe_insert('rotation_euler', frame=frame + k)
        _vis(d, frame, frame + 30)
    print(f'[voxelstory] explosion at frame {frame}: fireball + light + 9 smoke + 18 debris')
