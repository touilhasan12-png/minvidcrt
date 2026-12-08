"""Voxel material library for Blender."""

import bpy

FALLBACK_PALETTE = {
    "grass": (0.25, 0.62, 0.22, 1.0),
    "dirt": (0.34, 0.20, 0.10, 1.0),
    "stone": (0.45, 0.45, 0.43, 1.0),
    "wood": (0.48, 0.28, 0.10, 1.0),
    "leaf": (0.12, 0.44, 0.16, 1.0),
    "water": (0.10, 0.42, 0.85, 0.75),
    "sand": (0.82, 0.72, 0.45, 1.0),
    "lava": (1.0, 0.26, 0.02, 1.0),
    "cyan_glow": (0.0, 0.85, 1.0, 1.0),
    "white": (0.95, 0.95, 0.90, 1.0),
    "black": (0.02, 0.02, 0.025, 1.0),
}

EMISSIVE = {"lava": 6.0, "cyan_glow": 9.0, "glow": 8.0}
TRANSMISSIVE = {"water": 0.75}


def get_material(name, palette, roughness=0.9):
    """Create (or fetch) a voxel material by palette name."""
    key = str(name).lower()
    mat_name = f"vx_{key}"
    if mat_name in bpy.data.materials:
        return bpy.data.materials[mat_name]

    color = palette.get(key) or FALLBACK_PALETTE.get(key) or (0.6, 0.6, 0.6, 1.0)
    color = tuple(color) if len(color) == 4 else tuple(list(color) + [1.0])

    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)

    if key in EMISSIVE:
        emit = nodes.new("ShaderNodeEmission")
        emit.location = (100, 0)
        emit.inputs["Color"].default_value = color
        emit.inputs["Strength"].default_value = EMISSIVE[key]
        links.new(emit.outputs[0], out.inputs["Surface"])
        return mat

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    bsdf.inputs["Base Color"].default_value = color
    _set(bsdf, "Roughness", roughness)
    _set(bsdf, "Metallic", 0.0)
    _set(bsdf, "Specular", 0.2)
    _set(bsdf, "Specular IOR Level", 0.2)
    if key in TRANSMISSIVE:
        _set(bsdf, "Transmission", TRANSMISSIVE[key])
        _set(bsdf, "Transmission Weight", TRANSMISSIVE[key])
        _set(bsdf, "Roughness", 0.08)
        mat.blend_method = "BLEND"
    links.new(bsdf.outputs[0], out.inputs["Surface"])
    return mat


def _set(node, input_name, value):
    try:
        node.inputs[input_name].default_value = value
    except (KeyError, TypeError):
        pass
