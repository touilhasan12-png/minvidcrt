"""Create pixel-art, Minecraft-like materials inside Blender."""
from __future__ import annotations
import bpy

_PALETTE = {
    "grass":       (0.26, 0.62, 0.22, 1),
    "grass_top":   (0.18, 0.72, 0.17, 1),
    "grass_side":  (0.26, 0.62, 0.22, 1),
    "dirt":        (0.42, 0.26, 0.10, 1),
    "stone":       (0.50, 0.50, 0.50, 1),
    "cobblestone": (0.42, 0.42, 0.42, 1),
    "wood_log":    (0.42, 0.28, 0.12, 1),
    "wood_planks": (0.72, 0.56, 0.26, 1),
    "sand":        (0.88, 0.82, 0.60, 1),
    "water":       (0.09, 0.42, 0.86, 1),
    "leaves":      (0.12, 0.42, 0.08, 1),
    "glass":       (0.70, 0.90, 0.95, 0.35),
    "tnt_side":    (0.88, 0.11, 0.11, 1),
    "tnt_top":     (1.00, 1.00, 1.00, 1),
    "villager":    (0.69, 0.35, 0.09, 1),
    "chicken":     (0.98, 0.98, 0.98, 1),
    "sky_top":     (0.37, 0.56, 1.00, 1),
    "sky_bottom":  (0.68, 0.84, 1.00, 1),
}

_cache: dict[str, bpy.types.Material] = {}

def get(name: str, alpha: float | None = None) -> bpy.types.Material:
    key = f"{name}_{alpha}" if alpha is not None else name
    if key in _cache: return _cache[key]
    rgba = _PALETTE.get(name, (0.6, 0.6, 0.6, 1))
    if alpha is not None: rgba = (*rgba[:3], alpha)
    mat = bpy.data.materials.new(name=key)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.95
        bsdf.inputs["Specular IOR Level"].default_value = 0.0 if "Specular IOR Level" in bsdf.inputs else None
        try: bsdf.inputs["Specular"].default_value = 0.0
        except KeyError: pass
        if rgba[3] < 1.0:
            bsdf.inputs["Alpha"].default_value = rgba[3]
            mat.blend_method = "BLEND"
    _cache[key] = mat
    return mat

def apply(obj, name: str, alpha: float | None = None):
    obj.data.materials.clear()
    obj.data.materials.append(get(name, alpha))
