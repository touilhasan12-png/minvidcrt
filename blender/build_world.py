"""Compact Minecraft-like stage built on Blender Z-up coordinates."""
import bpy
import minecraft_materials as mc

_MESHES = {}


def cube(x, y, z, size=1.0, name='block', mat='stone'):
    key = (float(size), mat)
    mesh = _MESHES.get(key)
    if mesh is None:
        bpy.ops.mesh.primitive_cube_add(size=size, location=(0, 0, 0))
        proto = bpy.context.object
        mesh = proto.data
        mesh.name = f'blockmesh_{mat}_{size:g}'
        mc.apply(proto, mat)
        bpy.data.objects.remove(proto, do_unlink=True)
        _MESHES[key] = mesh
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (x + size / 2, y + size / 2, z + size / 2)
    return obj


def build_stage():
    out = []
    # 7x6 wooden platform, top surface at Z=1.
    for x in range(-3, 4):
        for y in range(-2, 4):
            out.append(cube(x, y, 0, name='oak_plank', mat='wood_planks'))
    # Recognisable stone-and-log backdrop behind the actors, never in front of camera.
    for x in range(-4, 5):
        out.append(cube(x, 4, 0, name='back_stone', mat='cobblestone'))
        for z in range(1, 4):
            mat = 'wood_log' if x in (-4, 4) else 'wood_planks'
            out.append(cube(x, 4, z, name='backdrop', mat=mat))
    return out


def build_ground(radius=8):
    out = []
    # Grass plane around the stage. Keep the colour pattern deterministic.
    for x in range(-radius, radius):
        for y in range(-5, radius):
            if -4 <= x <= 3 and -3 <= y <= 4:
                continue
            out.append(cube(x, y, -1, name='grass_block', mat='grass'))
    return out


def build_tree(x, y):
    out = []
    for z in range(0, 5):
        out.append(cube(x, y, z, name='oak_log', mat='wood_log'))
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            for z in range(4, 7):
                if abs(dx) + abs(dy) < 3:
                    out.append(cube(x + dx, y + dy, z, name='oak_leaves', mat='leaves'))
    return out
