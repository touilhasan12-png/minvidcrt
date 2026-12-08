"""Build a Minecraft-like voxel world in Blender if no Luanti OBJ is available."""
from __future__ import annotations
import bpy, math, random
from pathlib import Path
from . import minecraft_materials as mc

def _cube(x: float, y: float, z: float, size: float = 1.0, name: str = "block", mat: str = "stone") -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=size, location=(x + size/2, y + size/2, z + size/2))
    obj = bpy.context.active_object; obj.name = name; mc.apply(obj, mat); return obj

def build_stage(world_cfg: dict | None = None) -> list[bpy.types.Object]:
    """5×5 wooden stage with 3-block backdrop + floor, deterministic."""
    objs=[]
    for x in range(-2, 3):
        for z in range(-2, 3): objs.append(_cube(x, 0, z, mat="wood_planks"))
    for x in range(-2, 3):
        for y in range(1, 4): objs.append(_cube(x, y, -2.5, mat="wood_planks"))
    return objs

def build_ground(radius: int = 8) -> list[bpy.types.Object]:
    seed = 42; rng = random.Random(seed); objs=[]
    for x in range(-radius, radius):
        for z in range(-radius, radius):
            if abs(x) <= 2 and abs(z) <= 2: continue
            mat = rng.choice(["grass", "grass", "grass", "dirt", "stone"])
            objs.append(_cube(x, -1, z, mat=mat))
    return objs

def build_tree(x: float, z: float) -> list[bpy.types.Object]:
    objs=[]
    for y in range(0, 5): objs.append(_cube(x, y, z, mat="wood_log"))
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in range(3, 6): objs.append(_cube(x+dx, dy, z+dz, mat="leaves"))
    return objs

def build_full_world(scene_cfg: dict | None = None) -> list[bpy.types.Object]:
    all_objs = build_stage() + build_ground()
    for tx, tz in [(-5, -5), (5, -5), (-6, 4), (6, 4), (0, 7)]: all_objs += build_tree(tx, tz)
    return all_objs

def merge_all_world_objects(objs: list[bpy.types.Object]) -> bpy.types.Object:
    for obj in objs: obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0] if objs else None
    bpy.ops.object.join(); return bpy.context.active_object
