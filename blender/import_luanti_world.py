"""Import Luanti stage.obj + motion.json into the current Blender scene."""
from __future__ import annotations
import bpy, json, math, pathlib
from . import minecraft_materials as mc

def import_stage(obj_path: str) -> bpy.types.Object | None:
    p = pathlib.Path(obj_path)
    if not p.exists(): print(f"[import] stage OBJ not found: {p}"); return None
    bpy.ops.wm.obj_import(filepath=str(p)); obj=bpy.context.selected_objects[-1] if bpy.context.selected_objects else None
    if obj: mc.apply(obj, "wood_planks")
    return obj

def apply_motion(motion_json: str | dict, fps: int = 24) -> dict[str, bpy.types.Object]:
    if isinstance(motion_json, str):
        motion = json.loads(pathlib.Path(motion_json).read_text(encoding="utf-8"))
    else:
        motion = motion_json
    placed: dict[str, bpy.types.Object] = {}
    for actor_id, data in motion.items():
        frames = data.get("frames") or []
        if not frames: continue
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = bpy.context.active_object; obj.name = actor_id
        mat_name = "villager" if "villager" in actor_id else ("chicken" if "chicken" in actor_id else "tnt_side")
        mc.apply(obj, mat_name)
        if actor_id == "villager":
            obj.scale = (0.75, 0.38, 1.80)
        elif actor_id == "chicken":
            obj.scale = (0.45, 0.45, 0.45)
        else:
            obj.scale = (1.0, 1.0, 1.0)
        for f in frames:
            fr = f["frame"]; pos = f["pos"]; yaw = f.get("yaw", 0)
            bpy.context.scene.frame_set(fr)
            obj.location = (pos["x"] if isinstance(pos, dict) else pos[0],
                            pos["y"] if isinstance(pos, dict) else pos[1],
                            pos["z"] if isinstance(pos, dict) else pos[2])
            obj.rotation_euler[2] = math.radians(yaw)
            obj.keyframe_insert(data_path="location", frame=fr)
            obj.keyframe_insert(data_path="rotation_euler", frame=fr)
        placed[actor_id] = obj
    return placed
