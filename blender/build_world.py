"""Procedural voxel world builder.

Builds ground, terrain noise, trees, simple structures and props from a
world template id. Block count is capped by quality.max_blocks.

NOTE: Every Blender object gets its own *object-level* material slot so that
      a single shared Mesh (.data) can be reused for all blocks while each
      block still shows the correct colour.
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


def _make_block_mesh():
    """Return a plain 1x1x1 cube mesh (not linked to the scene)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -9999))
    src = bpy.context.active_object
    mesh = src.data.copy()
    bpy.data.objects.remove(src, do_unlink=True)
    # Clear any default materials so each object gets its own
    mesh.materials.clear()
    return mesh


class WorldBuilder:
    def __init__(self, palette, max_blocks=18000, seed=7):
        self.palette = palette
        self.max_blocks = max_blocks
        self.count = 0
        self.rng = random.Random(seed)
        self.collection = bpy.data.collections.new("World")
        bpy.context.scene.collection.children.link(self.collection)
        self.height_map = {}
        self._block_mesh = _make_block_mesh()

    def add_block(self, x, y, z, material_name):
        if self.count >= self.max_blocks:
            return None
        # Create a fresh copy of the mesh for this block so materials are isolated
        mesh = self._block_mesh.copy()
        mat = get_material(material_name, self.palette)
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(f"blk_{self.count}", mesh)
        obj.location = (x + 0.5, y + 0.5, z + 0.5)
        self.collection.objects.link(obj)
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
            if self.count >= self.max_blocks:
                print(f"[voxelstory] max_blocks {self.max_blocks} reached during terrain.")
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
        cx = self.rng.randint(-half + 5, half - 5)
        cy = self.rng.randint(-half + 5, half - 5)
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
        w, d, h_walls = 5, 5, 4
        wall = tpl.get("accent", "wood")
        for dx in range(w):
            for dy in range(d):
                for dz in range(h_walls):
                    edge = dx in (0, w - 1) or dy in (0, d - 1)
                    is_door = dx == w // 2 and dy == 0 and dz < 2
                    if edge and not is_door:
                        self.add_block(x0 + dx, y0 + dy, base + dz, wall)
        # Roof slab
        for dx in range(-1, w + 1):
            for dy in range(-1, d + 1):
                self.add_block(x0 + dx, y0 + dy, base + h_walls, "stone")


def add_prop(obj_spec, palette, world_builder):
    """Add a story object (glowing block, chest, etc.) and return the Blender object."""
    pos = obj_spec.get("position", [0, 1, -4])
    x = float(pos[0])
    y = float(pos[2]) if len(pos) > 2 else 0.0
    z_offset = float(pos[1])
    ground = world_builder.ground_at(round(x), round(y))
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, ground + max(0.5, z_offset)))
    obj = bpy.context.active_object
    obj.name = obj_spec.get("id", "prop")
    obj.data.materials.clear()
    obj.data.materials.append(get_material(obj_spec.get("color", "cyan_glow"), palette))
    # Attach a point light so glowing props emit cinematic light
    obj_type = obj_spec.get("type", "")
    if "glow" in obj_type or obj_type.endswith("glowing_block"):
        light_data = bpy.data.lights.new(name=f"{obj.name}_light", type="POINT")
        light_data.energy = 400
        light_data.color = (0.2, 0.9, 1.0)
        light_obj = bpy.data.objects.new(f"{obj.name}_light", light_data)
        light_obj.location = obj.location
        bpy.context.scene.collection.objects.link(light_obj)
    return obj
