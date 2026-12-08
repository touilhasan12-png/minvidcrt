"""Procedural voxel world builder.

Builds ground, terrain noise, trees, simple structures and props from a
world template id. Block count is capped by quality.max_blocks.
"""

import math
import random

import bpy

from materials import get_material

TEMPLATES = {
    "forest_village": {
        "ground": "grass", "sub": "dirt", "accent": "stone",
        "trees": 14, "houses": 2, "water": True, "hills": 1.4,
    },
    "lava_cave": {
        "ground": "stone", "sub": "black", "accent": "lava",
        "trees": 0, "houses": 0, "water": False, "hills": 2.4, "lava_pool": True,
    },
    "cozy_cabin": {
        "ground": "grass", "sub": "dirt", "accent": "wood",
        "trees": 8, "houses": 1, "water": False, "hills": 0.8,
    },
    "desert_temple": {
        "ground": "sand", "sub": "sand", "accent": "stone",
        "trees": 2, "houses": 1, "water": False, "hills": 1.0,
    },
    "snow_mountain": {
        "ground": "white", "sub": "stone", "accent": "stone",
        "trees": 10, "houses": 0, "water": False, "hills": 3.0,
    },
    "deep_cave": {
        "ground": "stone", "sub": "black", "accent": "cyan_glow",
        "trees": 0, "houses": 0, "water": True, "hills": 2.0,
    },
    "floating_islands": {
        "ground": "grass", "sub": "dirt", "accent": "stone",
        "trees": 6, "houses": 0, "water": False, "hills": 1.0, "floating": True,
    },
    "abandoned_mine": {
        "ground": "dirt", "sub": "stone", "accent": "wood",
        "trees": 1, "houses": 1, "water": False, "hills": 1.2,
    },
}

_BLOCK_MESH = None


def _block_mesh():
    global _BLOCK_MESH
    if _BLOCK_MESH is None:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -999))
        src = bpy.context.active_object
        _BLOCK_MESH = src.data
        bpy.data.objects.remove(src, do_unlink=True)
    return _BLOCK_MESH


class WorldBuilder:
    def __init__(self, palette, max_blocks=18000, seed=7):
        self.palette = palette
        self.max_blocks = max_blocks
        self.count = 0
        self.rng = random.Random(seed)
        self.collection = bpy.data.collections.new("World")
        bpy.context.scene.collection.children.link(self.collection)
        self.height_map = {}

    def add_block(self, x, y, z, material):
        if self.count >= self.max_blocks:
            return None
        obj = bpy.data.objects.new(f"blk_{self.count}", _block_mesh())
        obj.location = (x + 0.5, y + 0.5, z + 0.5)
        obj.data = _block_mesh()
        self.collection.objects.link(obj)
        mat = get_material(material, self.palette)
        if obj.data.materials:
            pass
        obj.material_slots_update if False else None
        obj.data = _block_mesh()
        # per object material using slot override
        obj.material_slots.data.active_material_index = 0 if obj.material_slots else 0
        if not obj.data.materials:
            obj.data.materials.append(mat)
        else:
            obj.active_material = mat
        self.count += 1
        return obj

    def terrain_height(self, x, y, hills):
        n = (
            math.sin(x * 0.28) * math.cos(y * 0.23)
            + 0.5 * math.sin(x * 0.11 + 1.3) * math.cos(y * 0.17 - 0.7)
        )
        return int(round(n * hills))

    def build(self, template_id, size=26):
        tpl = TEMPLATES.get(template_id, TEMPLATES["forest_village"])
        half = size // 2
        hills = tpl.get("hills", 1.0)
        for x in range(-half, half):
            for y in range(-half, half):
                h = self.terrain_height(x, y, hills)
                self.height_map[(x, y)] = h
                self.add_block(x, y, h, tpl["ground"])
                self.add_block(x, y, h - 1, tpl["sub"])
                if self.count >= self.max_blocks:
                    break
        if tpl.get("water"):
            self._water(half, tpl)
        if tpl.get("lava_pool"):
            self._pool(half, "lava")
        for _ in range(tpl.get("trees", 0)):
            self._tree(half, tpl)
        for i in range(tpl.get("houses", 0)):
            self._house(half, tpl, i)
        return self.collection

    def ground_at(self, x, y):
        return self.height_map.get((int(x), int(y)), 0) + 1

    def _water(self, half, tpl):
        cx, cy = self.rng.randint(-half + 5, half - 5), self.rng.randint(-half + 5, half - 5)
        for x in range(cx - 3, cx + 4):
            for y in range(cy - 3, cy + 4):
                if (x - cx) ** 2 + (y - cy) ** 2 <= 9:
                    h = self.height_map.get((x, y), 0)
                    self.add_block(x, y, h, "water")

    def _pool(self, half, material):
        for x in range(-4, 5):
            for y in range(-4, 5):
                if abs(x) + abs(y) <= 6:
                    h = self.height_map.get((x, y), 0)
                    self.add_block(x, y, h, material)

    def _tree(self, half, tpl):
        x = self.rng.randint(-half + 2, half - 3)
        y = self.rng.randint(-half + 2, half - 3)
        if abs(x) < 4 and abs(y) < 5:
            return  # keep the stage clear for characters
        base = self.height_map.get((x, y), 0) + 1
        trunk = self.rng.randint(3, 5)
        for i in range(trunk):
            self.add_block(x, y, base + i, "wood")
        top = base + trunk
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                for dz in range(0, 3):
                    if abs(dx) + abs(dy) + dz <= 3:
                        self.add_block(x + dx, y + dy, top + dz, "leaf")

    def _house(self, half, tpl, index):
        x0 = 7 + index * 9
        y0 = 5 + index * 3
        base = self.height_map.get((x0, y0), 0) + 1
        w, d, h = 5, 5, 4
        wall = tpl.get("accent", "wood")
        for dx in range(w):
            for dy in range(d):
                for dz in range(h):
                    edge = dx in (0, w - 1) or dy in (0, d - 1)
                    if edge and not (dx == w // 2 and dy == 0 and dz < 2):
                        self.add_block(x0 + dx, y0 + dy, base + dz, wall)
        for dx in range(-1, w + 1):
            for dy in range(-1, d + 1):
                self.add_block(x0 + dx, y0 + dy, base + h, "stone")


def add_prop(obj_spec, palette, world_builder):
    """Add a story object (glowing block, chest, etc.) and return the object."""
    pos = obj_spec.get("position", [0, 1, -4])
    x, z, y = float(pos[0]), float(pos[1]), float(pos[2])
    ground = world_builder.ground_at(round(x), round(y))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, ground + max(0.5, z)))
    obj = bpy.context.active_object
    obj.name = obj_spec.get("id", "prop")
    obj.data.materials.append(get_material(obj_spec.get("color", "cyan_glow"), palette))
    if obj_spec.get("type", "").endswith("glowing_block") or "glow" in obj_spec.get("type", ""):
        light_data = bpy.data.lights.new(name=f"{obj.name}_light", type="POINT")
        light_data.energy = 400
        light_data.color = (0.2, 0.9, 1.0)
        light = bpy.data.objects.new(f"{obj.name}_light", light_data)
        light.location = obj.location
        bpy.context.scene.collection.objects.link(light)
    return obj
