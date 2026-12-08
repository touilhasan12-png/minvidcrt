"""Procedural blocky character builder.

Each character is an empty root with cube limbs parented to it, so the
animator can keyframe the root and the limbs independently.
"""

import bpy

from materials import get_material

PROPORTIONS = {
    "head": (0.8, 0.8, 0.8),
    "body": (0.8, 0.4, 1.2),
    "arm": (0.3, 0.3, 1.1),
    "leg": (0.35, 0.35, 1.1),
}


def _cube(name, size, location, material, parent=None, pivot_top=False):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.data.materials.append(material)
    if pivot_top:
        # move mesh down so the object origin sits at the top (shoulder/hip)
        for v in obj.data.vertices:
            v.co.z -= 0.5
    if parent:
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def build_character(spec, palette, location=(0.0, 0.0, 0.0)):
    """Build one blocky character. Returns a dict of its parts."""
    cid = spec["id"]
    app = spec.get("appearance", {})
    skin = get_material(app.get("skin_color", "sand"), palette)
    shirt = get_material(app.get("shirt_color", "blue"), palette)
    pants = get_material(app.get("pants_color", "dark gray"), palette)
    hair = get_material(app.get("hair_color", "brown"), palette)
    eye = get_material(app.get("eye_color", "blue"), palette)
    mouth_mat = get_material("black", palette)

    root = bpy.data.objects.new(f"char_{cid}", None)
    root.empty_display_size = 0.5
    root.location = location
    bpy.context.scene.collection.objects.link(root)

    hip_z = 1.1
    body = _cube(f"{cid}_body", PROPORTIONS["body"], (location[0], location[1], location[2] + hip_z + 0.6), shirt, root)
    head = _cube(f"{cid}_head", PROPORTIONS["head"], (location[0], location[1], location[2] + hip_z + 1.6), skin, root)
    hair_obj = _cube(f"{cid}_hair", (0.86, 0.86, 0.22), (location[0], location[1], location[2] + hip_z + 1.98), hair, head)

    eye_l = _cube(f"{cid}_eye_l", (0.12, 0.06, 0.12), (location[0] - 0.2, location[1] - 0.41, location[2] + hip_z + 1.72), eye, head)
    eye_r = _cube(f"{cid}_eye_r", (0.12, 0.06, 0.12), (location[0] + 0.2, location[1] - 0.41, location[2] + hip_z + 1.72), eye, head)
    mouth = _cube(f"{cid}_mouth", (0.26, 0.06, 0.06), (location[0], location[1] - 0.41, location[2] + hip_z + 1.44), mouth_mat, head)

    arm_l = _cube(f"{cid}_arm_l", PROPORTIONS["arm"], (location[0] - 0.55, location[1], location[2] + hip_z + 1.15), shirt, root, pivot_top=True)
    arm_r = _cube(f"{cid}_arm_r", PROPORTIONS["arm"], (location[0] + 0.55, location[1], location[2] + hip_z + 1.15), shirt, root, pivot_top=True)
    leg_l = _cube(f"{cid}_leg_l", PROPORTIONS["leg"], (location[0] - 0.2, location[1], location[2] + hip_z), pants, root, pivot_top=True)
    leg_r = _cube(f"{cid}_leg_r", PROPORTIONS["leg"], (location[0] + 0.2, location[1], location[2] + hip_z), pants, root, pivot_top=True)

    return {
        "id": cid,
        "root": root,
        "body": body,
        "head": head,
        "hair": hair_obj,
        "eyes": [eye_l, eye_r],
        "mouth": mouth,
        "arm_l": arm_l,
        "arm_r": arm_r,
        "leg_l": leg_l,
        "leg_r": leg_r,
        "height": hip_z + 2.1,
    }


def stage_positions(count):
    """Default blocking positions so characters never overlap."""
    layouts = {
        1: [(0.0, 0.0)],
        2: [(-1.5, 0.0), (1.5, 0.6)],
        3: [(-2.4, 0.2), (0.0, 0.0), (2.4, 0.4)],
        4: [(-3.0, 0.4), (-1.0, 0.0), (1.0, 0.2), (3.0, 0.6)],
    }
    if count in layouts:
        return layouts[count]
    return [(i * 2.0 - count, (i % 2) * 0.5) for i in range(count)]
