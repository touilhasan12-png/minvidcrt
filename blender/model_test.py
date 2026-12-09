"""Headless Blender test: import real VoxeLibre B3D actors and render one still each."""
import sys, json, pathlib, argparse, math


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    return p.parse_args(argv)


a = parse()
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "blender"))

import bpy
from mathutils import Vector
from voxelibre_b3d import import_actor, report_actor

OUT = pathlib.Path(a.out)
OUT.mkdir(parents=True, exist_ok=True)
report = {"blender": list(bpy.app.version), "actors": {}}

for kind in ("villager", "chicken"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if bpy.app.version < (5, 0, 0) else "BLENDER_EEVEE"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.film_transparent = False
    eevee = getattr(scene, "eevee", None)
    if eevee:
        for prop in ("taa_render_samples", "taa_samples"):
            if hasattr(eevee, prop):
                setattr(eevee, prop, 32)

    root = import_actor(kind, kind)
    info = report_actor(root)

    meshes = [o for o in root.children_recursive if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre = (lo + hi) * .5
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, .01)
    info["bounds"] = {"min": [round(v, 3) for v in lo], "max": [round(v, 3) for v in hi]}

    world = bpy.data.worlds.new("TestSky")
    world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.40, 0.64, 0.95, 1)
    bg.inputs["Strength"].default_value = 1.0

    sun_data = bpy.data.lights.new("Sun", type="SUN")
    sun_data.energy = 4.0
    sun = bpy.data.objects.new("Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(52), 0, math.radians(35))

    cam_data = bpy.data.cameras.new("TestCam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("TestCam", cam_data)
    scene.collection.objects.link(cam)
    dist = span * 3.2 + 1.0
    cam.location = (centre.x, centre.y - dist, centre.z + span * .25)
    cam.rotation_euler = (Vector(centre) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    scene.render.filepath = str(OUT / f"{kind}.png")
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)

    # A purple result means Blender could not bind the VoxeLibre PNG.
    textured = any(
        n.type == "TEX_IMAGE" and n.image is not None
        for o in meshes for m in o.data.materials if m and m.use_nodes
        for n in m.node_tree.nodes
    )
    info["textured"] = textured
    info["ok"] = bool(info["meshes"]) and bool(info["uv_meshes"]) and textured
    report["actors"][kind] = info
    print(f"[model_test] {kind}: {json.dumps(info)}")

(OUT / "import_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
failed = [k for k, v in report["actors"].items() if not v["ok"]]
if failed:
    raise SystemExit(f"VoxeLibre asset test failed for: {failed}")
print("[model_test] all actors imported with UVs and real textures")
