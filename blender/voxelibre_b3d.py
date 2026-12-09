"""Import real VoxeLibre B3D meshes and textures, then animate their root in Blender.

The GreenXenith io_scene_b3d add-on (GPL-2.0) is loaded programmatically as an
external integration. Its animation importer is NOT relied on: MinVidCRT authors
all motion on the actor root itself (see choreography.py).

Hierarchy created per actor:
    root (empty)      <- the only thing animated: location / rotation
      model (empty)   <- scale + 180 deg yaw so the face looks at the camera (-Y)
        imported B3D objects
"""
from __future__ import annotations
import math, os, pathlib, sys
import bpy
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
ADDON_PARENT = pathlib.Path(os.environ.get("B3D_ADDON_PATH", TOOLS / "blender-addons"))
VOX = pathlib.Path(os.environ.get("VOXELIBRE_PATH", pathlib.Path.home() / ".luanti/games/voxelibre"))
# Luanti models face +Z, which becomes +Y after the importer's axis flip.
# The camera sits on -Y, so the model is turned 180 degrees. Override for testing.
FACING_YAW_DEG = float(os.environ.get("MINVIDCRT_B3D_YAW", "180"))

ASSETS = {
    "villager": {
        "model": "mobs_mc_villager.b3d",
        "textures": ["mobs_mc_villager_farmer.png", "mobs_mc_villager.png"],
        "height": 2.35,
    },
    "chicken": {
        "model": "mobs_mc_chicken.b3d",
        "textures": ["mobs_mc_chicken.png"],
        "height": 1.15,
    },
}


def _find(name: str):
    if not VOX.exists():
        return None
    for hit in VOX.rglob(name):
        return hit
    return None


def _register_addon():
    if str(ADDON_PARENT) not in sys.path:
        sys.path.insert(0, str(ADDON_PARENT))
    import io_scene_b3d
    try:
        io_scene_b3d.register()
    except Exception as exc:
        if not hasattr(bpy.ops.import_scene, "b3d"):
            raise RuntimeError(f"io_scene_b3d could not be registered: {exc}")
    return io_scene_b3d


def _pixel_material(name: str, texture: pathlib.Path):
    key = "VL_" + name
    mat = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(texture), check_existing=True)
    tex.interpolation = "Closest"  # hard pixels, no blur
    tex.extension = "CLIP"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = .92
    try:
        bsdf.inputs["Specular IOR Level"].default_value = .04
    except Exception:
        pass
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    try:
        mat.surface_render_method = "DITHERED"
    except Exception:
        pass
    try:
        mat.blend_method = "CLIP"
    except Exception:
        pass
    return mat


def _bounds(objects):
    pts = []
    for obj in objects:
        if obj.type == "MESH":
            pts.extend(obj.matrix_world @ Vector(c) for c in obj.bound_box)
    if not pts:
        return None
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def import_actor(kind: str, actor_id: str, location=(0, 0, 0)):
    kind = "chicken" if "chicken" in kind.lower() else "villager"
    spec = ASSETS[kind]
    model = _find(spec["model"])
    texture = next((t for t in (_find(n) for n in spec["textures"]) if t), None)
    if not model or not texture:
        raise FileNotFoundError(f"VoxeLibre asset missing: model={model}, texture={texture}, root={VOX}")
    _register_addon()
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.b3d(filepath=str(model), use_image_search=True, use_apply_transform=True)
    except Exception as exc:
        # The old importer sometimes fails in its armature step after the meshes
        # already exist. Keep the meshes: their motion is authored here anyway.
        print(f"[voxelstory] b3d importer raised {type(exc).__name__}: {exc} (checking for partial import)")
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"B3D imported no mesh: {model}")

    root = bpy.data.objects.new(actor_id, None)
    model_node = bpy.data.objects.new(actor_id + "_model", None)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.scene.collection.objects.link(model_node)
    model_node.parent = root
    model_node.rotation_euler[2] = math.radians(FACING_YAW_DEG)
    imported_set = set(imported)
    for obj in imported:
        if obj.parent not in imported_set:
            obj.parent = model_node
    mat = _pixel_material(kind, texture)
    for obj in meshes:
        obj.name = f"{actor_id}_{obj.name}"
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.material_index = 0
    bpy.context.view_layer.update()

    bounds = _bounds(meshes)
    if not bounds:
        raise RuntimeError("Imported B3D has no measurable bounds")
    lo, hi = bounds
    scale = spec["height"] / max(.001, hi.z - lo.z)
    model_node.scale = (scale, scale, scale)
    bpy.context.view_layer.update()
    lo2, hi2 = _bounds(meshes)
    centre = (lo2 + hi2) * .5
    # Feet on root Z=0, centred on root X/Y (compensate in world space).
    model_node.location = (-centre.x, -centre.y, -lo2.z)
    root.location = location
    root["asset_source"] = "VoxeLibre"
    root["asset_model"] = spec["model"]
    root["asset_texture"] = texture.name
    root["asset_height"] = spec["height"]
    print(f"[voxelstory] REAL VOXELIBRE actor={actor_id} model={model.name} texture={texture.name} meshes={len(meshes)} yaw={FACING_YAW_DEG}")
    return root


def report_actor(root):
    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    return {
        "id": root.name,
        "source": root.get("asset_source", "fallback"),
        "model": root.get("asset_model", ""),
        "texture": root.get("asset_texture", ""),
        "meshes": len(meshes),
        "uv_meshes": sum(bool(o.data.uv_layers) for o in meshes),
        "materials": sum(len(o.data.materials) for o in meshes),
    }
