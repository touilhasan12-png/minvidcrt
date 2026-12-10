"""Cinematic voxel village set: grass, path, square, market stalls, houses, well, forest ring."""
import bpy
import minecraft_materials as mc

_MESHES = {}


def cube(x, y, z, size=1.0, name='block', mat='stone', scale=None):
    dims = scale or (size, size, size)
    key = (tuple(float(v) for v in dims), mat)
    mesh = _MESHES.get(key)
    if mesh is None:
        bpy.ops.mesh.primitive_cube_add(size=1)
        p = bpy.context.object; p.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mesh = p.data; mesh.name = f'blk_{mat}_{dims[0]:g}x{dims[1]:g}x{dims[2]:g}'; mc.apply(p, mat)
        bpy.data.objects.remove(p, do_unlink=True); _MESHES[key] = mesh
    o = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(o)
    o.location = (x + dims[0] / 2, y + dims[1] / 2, z + dims[2] / 2)
    return o


def house(x, y, w=5, d=4, h=3):
    for ix in range(w):
        for iy in range(d):
            cube(x + ix, y + iy, 0, name='house_floor', mat='wood_planks')
    for iz in range(1, h + 1):
        for ix in range(w):
            for iy in (0, d - 1):
                door = iy == 0 and ix == w // 2 and iz < 3
                window = iy == 0 and ix in (1, w - 2) and iz == 2
                if door or window:
                    continue
                corner = ix in (0, w - 1)
                cube(x + ix, y + iy, iz, name='house_wall', mat='wood_log' if corner else ('cobblestone' if iz == 1 else 'wood_planks'))
        for iy in range(1, d - 1):
            for ix in (0, w - 1):
                cube(x + ix, y + iy, iz, name='house_wall', mat='cobblestone' if iz == 1 else 'wood_planks')
    for layer in range(3):  # stepped roof
        for ix in range(-1 + layer, w + 1 - layer):
            for iy in range(-1, d + 1):
                cube(x + ix, y + iy, h + 1 + layer, name='roof', mat='dark' if layer < 2 else 'wood_log')


def build_stage():
    # Stone village square where the action happens (top surface Z=1).
    for x in range(-6, 7):
        for y in range(-3, 5):
            cube(x, y, 0, name='square', mat='cobblestone' if (x * 7 + y * 3) % 5 else 'stone')
    # Dirt path from the camera side into the square.
    for y in range(-12, -3):
        for x in range(-2, 3):
            cube(x, y, 0, name='path', mat='dirt' if (x + y) % 4 else 'cobblestone')
    # Market stalls left and right, behind the actors' lanes (y >= 2).
    for sx, roof in ((-6, 'tnt_side'), (4, 'leaves')):
        for x in range(sx, sx + 3):
            for y in range(2, 4):
                cube(x, y, 1, name='stall_deck', mat='wood_planks', scale=(1, 1, .5))
        for px in (sx, sx + 2):
            for z in range(1, 4):
                cube(px, 4, z, name='stall_post', mat='wood_log')
        for x in range(sx - 1, sx + 4):
            for y in range(2, 5):
                cube(x, y, 4, name='stall_roof', mat=roof, scale=(1, 1, .4))
    # Houses and well in the background.
    house(-11, 7, 5, 4, 3); house(6, 8, 5, 4, 3); house(-3, 12, 6, 4, 4)
    for x, y in [(-1, 6), (0, 6), (1, 6), (-1, 8), (0, 8), (1, 8), (-1, 7), (1, 7)]:
        cube(x, y, 1, name='well', mat='cobblestone')
    for x in (-1, 1):
        for z in range(2, 4):
            cube(x, 6, z, name='well_post', mat='wood_log')
    for x in range(-1, 2):
        cube(x, 6, 4, name='well_roof', mat='wood_planks', scale=(1, 3, .5))
    # Raise the well base so it sits on the square level
    for x in range(-1, 2):
        for y in range(6, 9):
            cube(x, y, 0, name='well_base', mat='cobblestone')


def build_ground(radius=16):
    # Full grass carpet one block below the square; the square/path sit on top.
    for x in range(-radius, radius):
        for y in range(-14, radius + 2):
            cube(x, y, -1, name='grass_block', mat='grass')
    # Gentle hills behind the village break the flat horizon.
    for x in range(-radius, radius):
        h = 1 + (abs((x * 5) % 7 - 3) // 2)
        for z in range(0, h):
            cube(x, radius + 1, z, name='hill', mat='grass')
            if h > 2:
                cube(x, radius, z, name='hill', mat='grass')


def build_tree(x, y, h=5):
    for z in range(0, h):
        cube(x, y, z, name='oak_log', mat='wood_log')
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            for z in range(h - 1, h + 2):
                if abs(dx) + abs(dy) + (z - h + 1) < 4:
                    cube(x + dx, y + dy, z, name='oak_leaves', mat='leaves')


TREES = [(-13, 1), (12, 0), (-9, -8), (10, -9), (-14, 11), (13, 13), (-6, 15), (4, 15), (14, 5), (-15, -4)]
