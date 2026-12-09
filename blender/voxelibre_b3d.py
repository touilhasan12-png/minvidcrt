"""Import real VoxeLibre B3D meshes and textures, then animate their root in Blender.

The GreenXenith add-on is loaded as an external GPL-2.0 integration. Its
animation importer is intentionally not relied on; MinVidCRT authors root
motion itself. If import fails, callers may use the procedural fallback.
"""
from __future__ import annotations
import json, math, os, pathlib, sys, traceback
import bpy
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
ADDON_PARENT = TOOLS / "blender-addons"
VOX = pathlib.Path(os.environ.get("VOXELIBRE_PATH", pathlib.Path.home()/".luanti/games/voxelibre"))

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


def _find(name: str) -> pathlib.Path | None:
    hits = list(VOX.rglob(name)) if VOX.exists() else []
    return hits[0] if hits else None


def _register_addon():
    if str(ADDON_PARENT) not in sys.path:
        sys.path.insert(0, str(ADDON_PARENT))
    import io_scene_b3d
    try:
        io_scene_b3d.register()
    except Exception as exc:
        if "already registered" not in str(exc).lower():
            # Blender may retain operator registration after script reload.
            if not hasattr(bpy.ops.import_scene, "b3d"):
                raise
    return io_scene_b3d


def _pixel_material(name: str, texture: pathlib.Path):
    key = "VL_" + name
    mat = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    image = bpy.data.images.get(texture.name) or bpy.data.images.load(str(texture), check_existing=True)
    tex.image = image
    tex.interpolation = "Closest"
    tex.extension = "REPEAT"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Alpha" in tex.outputs and "Alpha" in bsdf.inputs:
        links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = .92
    try: bsdf.inputs["Specular IOR Level"].default_value = .04
    except Exception: pass
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    try: mat.surface_render_method = "DITHERED"
    except Exception: pass
    return mat


def _bounds(objects):
    points=[]
    for obj in objects:
        if obj.type == "MESH":
            points.extend(obj.matrix_world @ Vector(c) for c in obj.bound_box)
    if not points: return None
    lo=Vector((min(p.x for p in points),min(p.y for p in points),min(p.z for p in points)))
    hi=Vector((max(p.x for p in points),max(p.y for p in points),max(p.z for p in points)))
    return lo,hi


def import_actor(kind: str, actor_id: str, location=(0,0,0)):
    kind = "chicken" if "chicken" in kind.lower() else "villager"
    spec=ASSETS[kind]
    model=_find(spec["model"])
    texture=next((_find(n) for n in spec["textures"] if _find(n)),None)
    if not model or not texture:
        raise FileNotFoundError(f"VoxeLibre asset missing: model={model}, texture={texture}, root={VOX}")
    _register_addon()
    before=set(bpy.data.objects)
    bpy.ops.import_scene.b3d(filepath=str(model), use_image_search=True, use_apply_transform=True)
    imported=[o for o in bpy.data.objects if o not in before]
    meshes=[o for o in imported if o.type=="MESH"]
    if not meshes:
        raise RuntimeError(f"B3D imported no mesh: {model}")
    root=bpy.data.objects.new(actor_id,None)
    bpy.context.scene.collection.objects.link(root)
    # Preserve importer hierarchy. Only top-level imported objects become root children.
    imported_set=set(imported)
    for obj in imported:
        if obj.parent not in imported_set:
            obj.parent=root
    mat=_pixel_material(kind,texture)
    for obj in meshes:
        obj.name=f"{actor_id}_{obj.name}"
        obj.data.materials.clear();obj.data.materials.append(mat)
        for poly in obj.data.polygons: poly.material_index=0
    bpy.context.view_layer.update()
    bounds=_bounds(meshes)
    if not bounds: raise RuntimeError("Imported B3D has no measurable bounds")
    lo,hi=bounds;height=max(.001,hi.z-lo.z)
    scale=spec["height"]/height
    root.scale=(scale,scale,scale)
    bpy.context.view_layer.update()
    lo2,hi2=_bounds(meshes)
    # Put feet at root Z=0 and centre horizontally.
    centre=(lo2+hi2)*.5
    for obj in list(root.children):
        obj.location.x-=centre.x
        obj.location.y-=centre.y
        obj.location.z-=lo2.z
    root.location=location
    root["asset_source"]="VoxeLibre"
    root["asset_model"]=spec["model"]
    root["asset_texture"]=texture.name
    root["motion_source"]="Blender root keyframes"
    print(f"[voxelstory] REAL VOXELIBRE actor={actor_id} model={model.name} texture={texture.name} meshes={len(meshes)}")
    return root


def animate_walk(root, start, end, fps=24, distance=.35):
    base=root.location.copy()
    root.keyframe_insert("location",frame=start)
    root.location.y+=distance
    root.keyframe_insert("location",frame=end)
    # Block-world bob, authored independently of B3D animation.
    for frame in range(start,min(end,start+fps*2)+1,max(2,fps//4)):
        root.location.z=base.z + (.055 if (frame//max(1,fps//4))%2 else 0)
        root.keyframe_insert("location",frame=frame)
    root.location.z=base.z


def report_actor(root):
    meshes=[o for o in root.children_recursive if o.type=="MESH"]
    return {"id":root.name,"source":root.get("asset_source","fallback"),"model":root.get("asset_model",""),"texture":root.get("asset_texture",""),"meshes":len(meshes),"uv_meshes":sum(bool(o.data.uv_layers) for o in meshes),"materials":sum(len(o.data.materials) for o in meshes)}
