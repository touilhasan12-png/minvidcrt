"""Color grading and lens effects compositor."""
from __future__ import annotations
import bpy

def setup_compositor(scene: bpy.types.Scene, rcfg: dict | None = None):
    try:
        scene.use_nodes = True; tree = scene.node_tree; tree.nodes.clear()
        rl = tree.nodes.new("CompositorNodeRLayers"); rl.location = (-300, 0)
        grade = tree.nodes.new("CompositorNodeColorBalance"); grade.location = (0, 0)
        # RGB tuples only (3 values). DO NOT use 4-tuples here.
        grade.lift  = (0.98, 0.98, 1.02)
        grade.gamma = (1.00, 1.00, 0.98)
        grade.gain  = (1.05, 1.02, 0.95)
        glare = tree.nodes.new("CompositorNodeGlare"); glare.location = (220, 0)
        glare.glare_type = "BLOOM"; glare.quality = "MEDIUM"; glare.threshold = 0.9; glare.mix = 0.08
        output = tree.nodes.new("CompositorNodeComposite"); output.location = (480, 0)
        L = tree.links
        L.new(rl.outputs["Image"], grade.inputs["Image"])
        L.new(grade.outputs["Image"], glare.inputs["Image"])
        L.new(glare.outputs["Image"], output.inputs["Image"])
        print("[voxelstory] compositor ready: grade=warm_contrast glare=True")
    except Exception as e:
        print(f"[voxelstory] compositor warning (continuing without grade): {e}")
