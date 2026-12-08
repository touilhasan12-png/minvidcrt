"""Particle effects: explosion, smoke, chicken feathers."""
from __future__ import annotations
import bpy, math

def explosion(pos: tuple, frame: int, collection: bpy.types.Collection | None = None):
    # Icosphere-based explosion sphere
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.1, location=pos)
    obj = bpy.context.active_object; obj.name = "explosion_core"
    obj.hide_render = True; obj.keyframe_insert(data_path="hide_render", frame=frame - 1)
    obj.hide_render = False; obj.keyframe_insert(data_path="hide_render", frame=frame)
    bpy.context.scene.frame_set(frame + 1)
    obj.scale = (3.5, 3.5, 2.8); obj.keyframe_insert(data_path="scale", frame=frame + 1)
    bpy.context.scene.frame_set(frame + 8)
    obj.scale = (0.1, 0.1, 0.1); obj.keyframe_insert(data_path="scale", frame=frame + 8)
    obj.hide_render = True; obj.keyframe_insert(data_path="hide_render", frame=frame + 9)
    # Simple emission material for explosion
    mat = bpy.data.materials.new("explosion_mat"); mat.use_nodes = True
    mat.node_tree.nodes.clear(); emit = mat.node_tree.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (1.0, 0.45, 0.05, 1.0); emit.inputs["Strength"].default_value = 8.0
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(emit.outputs[0], out.inputs[0])
    obj.data.materials.clear(); obj.data.materials.append(mat)
    if collection: collection.objects.link(obj)

def add_smoke_volume(pos: tuple, start_frame: int):
    bpy.ops.mesh.primitive_cube_add(size=0.5, location=pos)
    vol = bpy.context.active_object; vol.name = "smoke_vol"
    vol.scale = (0.1, 0.1, 0.1); vol.keyframe_insert(data_path="scale", frame=start_frame)
    vol.scale = (2.5, 2.5, 3.0); vol.keyframe_insert(data_path="scale", frame=start_frame + 10)
    vol.scale = (4.0, 4.0, 5.0); vol.keyframe_insert(data_path="scale", frame=start_frame + 25)
    mat = bpy.data.materials.new("smoke_mat"); mat.use_nodes = True
    mat.node_tree.nodes.clear(); vol_node = mat.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    vol_node.inputs["Density"].default_value = 0.08; vol_node.inputs["Color"].default_value = (0.3, 0.3, 0.3, 1.0)
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(vol_node.outputs["Volume"], out.inputs["Volume"])
    vol.data.materials.clear(); vol.data.materials.append(mat)
