"""Blender entrypoint: build scene from Luanti motion or fallback world, then render."""
from __future__ import annotations
import sys, json, argparse, math, time, pathlib

def _parse():
    argv = sys.argv
    if "--" in argv: argv = argv[argv.index("--") + 1:]
    p=argparse.ArgumentParser()
    p.add_argument("--story",required=True); p.add_argument("--timeline",required=True)
    p.add_argument("--render-config",required=True,dest="render_config")
    p.add_argument("--lipsync",default=""); p.add_argument("--output",required=True)
    p.add_argument("--preview-seconds",type=float,default=0); p.add_argument("--save-blend",default="")
    p.add_argument("--luanti-motion",default="",dest="luanti_motion")
    p.add_argument("--luanti-stage",default="",dest="luanti_stage")
    return p.parse_args()

a = _parse()
ROOT = pathlib.Path(__file__).resolve().parent.parent

import bpy
sys.path.insert(0, str(ROOT / "blender"))
import minecraft_materials as mc
from render_settings import setup as setup_render
from compositor import setup_compositor
from lights import add_lights
from cameras import setup_camera

story = json.loads(pathlib.Path(a.story).read_text(encoding="utf-8"))
timeline = json.loads(pathlib.Path(a.timeline).read_text(encoding="utf-8"))
rcfg = json.loads(pathlib.Path(a.render_config).read_text(encoding="utf-8"))
lipsync = json.loads(pathlib.Path(a.lipsync).read_text(encoding="utf-8")) if a.lipsync and pathlib.Path(a.lipsync).exists() else {}

fmt = story.get("meta", {}).get("format", {})
w = int(fmt.get("width", 1080)); h = int(fmt.get("height", 1920)); fps = int(fmt.get("fps", 24))
total_frames = int(timeline.get("total_frames", fps * 10))
if a.preview_seconds > 0: total_frames = min(total_frames, int(a.preview_seconds * fps))

# Scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene; scene.name="VoxelScene"
scene.render.resolution_x = w; scene.render.resolution_y = h
scene.render.fps = fps; scene.frame_start = 1; scene.frame_end = total_frames

setup_render(rcfg, scene)

# World / Stage
has_luanti_stage = bool(a.luanti_stage) and pathlib.Path(a.luanti_stage).exists()
has_luanti_motion = bool(a.luanti_motion) and pathlib.Path(a.luanti_motion).exists()

if has_luanti_stage:
    from import_luanti_world import import_stage, apply_motion
    stage_obj = import_stage(a.luanti_stage)
    if has_luanti_motion:
        import luanti.convert_motion as cm
        motion_data = cm.convert(cm.load(a.luanti_motion), fps)
        apply_motion(motion_data, fps)
    print("[voxelstory] mode=luanti_import")
else:
    from build_world import build_stage, build_ground, build_tree
    from build_characters import build_characters
    all_objs = build_stage() + build_ground()
    for tx,tz in [(-5,-5),(5,-5),(-6,4),(6,4),(0,7)]: all_objs+=build_tree(tx,tz)
    build_characters(story, timeline, lipsync)
    print(f"[voxelstory] mode=procedural world_objects={len(all_objs)}")

# Sky
world = bpy.data.worlds.new("MinecraftSky"); scene.world = world
world.use_nodes = True; bg = world.node_tree.nodes.get("Background")
if bg: bg.inputs["Color"].default_value = mc._PALETTE["sky_top"]; bg.inputs["Strength"].default_value = 1.0

# Explosion effect
for sc in story.get("scenes", []):
    for ev in (sc.get("events") or []):
        if ev.get("type") == "tnt_explosion":
            from effects import explosion, add_smoke_volume
            boom_frame = int(round(float(ev.get("time", 5.42)) * fps))
            explosion((0, 1.5, -0.8), boom_frame)
            add_smoke_volume((0, 1.5, -0.8), boom_frame)

add_lights(scene)
setup_camera(story, scene, rcfg)
setup_compositor(scene, rcfg)

if a.save_blend: bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)

pathlib.Path(a.output).parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = a.output; scene.render.image_settings.file_format="FFMPEG"
scene.render.ffmpeg.format="MPEG4"; scene.render.ffmpeg.codec="H264"; scene.render.ffmpeg.constant_rate_factor="MEDIUM"
bpy.ops.render.render(animation=True)
