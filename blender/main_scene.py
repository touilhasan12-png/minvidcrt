"""Blender entry point.

Usage:
    blender -b --python-exit-code 1 -P blender/main_scene.py -- \
        --story outputs/normalized_story.json \
        --timeline outputs/timeline.json \
        --render-config outputs/render_config.json \
        --output outputs/renders/silent.mp4

All inputs are plain JSON so Blender never needs PyYAML or jsonschema.
"""

import argparse
import json
import os
import sys
import traceback
import zlib

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.append(SCRIPT_DIR)

import build_characters  # noqa: E402
import build_world  # noqa: E402
import cameras  # noqa: E402
import lights  # noqa: E402
import render_settings  # noqa: E402
import compositor  # noqa: E402
import animate_scene  # noqa: E402


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    p = argparse.ArgumentParser(description="VoxelStory Blender renderer")
    p.add_argument("--story", required=True)
    p.add_argument("--timeline", required=True)
    p.add_argument("--render-config", required=True)
    p.add_argument("--lipsync", default=None)
    p.add_argument("--output", required=True)
    p.add_argument("--save-blend", default=None)
    p.add_argument("--preview", action="store_true", help="render only the first 30 frames")
    return p.parse_args(argv)


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


def stable_seed(text):
    """Deterministic seed (Python's hash() changes every run)."""
    return zlib.crc32(str(text).encode("utf-8")) % 9999


def main():
    args = parse_args()
    story = load_json(args.story)
    timeline = load_json(args.timeline)
    cfg = load_json(args.render_config)
    lipsync_map = load_json(args.lipsync) if args.lipsync and os.path.exists(args.lipsync) else {}

    palette_path = os.path.join(os.path.dirname(SCRIPT_DIR), "assets", "materials", "voxel_palette.json")
    palette = load_json(palette_path) if os.path.exists(palette_path) else {}

    fmt = {
        "width": timeline["width"],
        "height": timeline["height"],
        "fps": timeline["fps"],
        "orientation": timeline["orientation"],
    }

    clear_scene()
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = max(2, int(timeline["total_frames"]))
    if args.preview:
        scene.frame_end = min(scene.frame_end, 30)

    backend = render_settings.configure_render(cfg, fmt, os.path.abspath(args.output))
    print(f"[voxelstory] render backend: {backend or 'CPU'}")

    world_cfg = story["world"]
    lights.setup_world(
        time_of_day=world_cfg.get("time_of_day", "sunset"),
        weather=world_cfg.get("weather", "clear"),
        max_shadow_lights=int(cfg.get("quality", {}).get("max_shadow_lights", 3)),
    )

    builder = build_world.WorldBuilder(
        palette=palette,
        max_blocks=int(cfg.get("quality", {}).get("max_blocks", 18000)),
        seed=stable_seed(story["meta"]["title"]),
    )
    builder.build(world_cfg.get("template", "forest_village"))
    print(f"[voxelstory] world blocks: {builder.count}")

    props = {}
    for spec in world_cfg.get("objects", []):
        props[spec["id"]] = build_world.add_prop(spec, palette, builder)

    characters = {}
    positions = build_characters.stage_positions(len(story["characters"]))
    for spec, (px, py) in zip(story["characters"], positions):
        ground = builder.ground_at(round(px), round(py))
        characters[spec["id"]] = build_characters.build_character(
            spec, palette, location=(px, py, ground)
        )

    for scene_plan in timeline["scenes"]:
        action = animate_scene.apply_scene_actions(
            characters, scene_plan, timeline["fps"], lipsync_map
        )
        focus_id = scene_plan["camera"].get("focus")
        if focus_id in characters:
            target = characters[focus_id]["root"]
        elif focus_id in props:
            target = props[focus_id]
        else:
            target = next(iter(characters.values()))["root"]
        preset = cameras.resolve_preset(
            scene_plan["camera"].get("shot", "wide_establishing"),
            scene_plan["camera"].get("movement", "slow_dolly_forward"),
            timeline["orientation"],
        )
        cam = cameras.create_scene_camera(
            f"cam_{scene_plan['id']}",
            target,
            preset,
            max(1, int(scene_plan["start_frame"]) + 1),
            max(2, int(scene_plan["end_frame"])),
        )
        cameras.bind_camera_marker(scene, cam, int(scene_plan["start_frame"]) + 1, scene_plan["id"])
        if scene.camera is None:
            scene.camera = cam
        print(f"[voxelstory] scene {scene_plan['id']} action={action} shot={preset.get('lens')}mm")

    try:
        compositor.setup_compositor(
            color_grade=cfg.get("style", {}).get("color_grade", "warm_contrast"),
            enable_glare=True,
        )
    except Exception as exc:  # noqa: BLE001 - compositor is cosmetic, never block the render
        print(f"[voxelstory] WARNING compositor disabled: {exc}")
        scene.use_nodes = False

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))

    print(f"[voxelstory] rendering {scene.frame_end} frames at {fmt['width']}x{fmt['height']}")
    bpy.ops.render.render(animation=True)
    print("[voxelstory] render finished")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        sys.stderr.flush()
        sys.exit(1)
