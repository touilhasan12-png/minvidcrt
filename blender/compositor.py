"""Compositor: glare, vignette-friendly grading and color look."""

import bpy


def setup_compositor(color_grade="warm_contrast", enable_glare=True):
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    render_layers = tree.nodes.new("CompositorNodeRLayers")
    render_layers.location = (-600, 0)
    composite = tree.nodes.new("CompositorNodeComposite")
    composite.location = (600, 0)

    last = render_layers.outputs["Image"]

    if enable_glare:
        glare = tree.nodes.new("CompositorNodeGlare")
        glare.location = (-300, 0)
        glare.glare_type = "FOG_GLOW"
        glare.quality = "MEDIUM"
        glare.threshold = 0.85
        glare.size = 7
        tree.links.new(last, glare.inputs["Image"])
        last = glare.outputs["Image"]

    grade = tree.nodes.new("CompositorNodeColorBalance")
    grade.location = (0, 0)
    if color_grade == "warm_contrast":
        grade.lift = (0.98, 0.98, 1.02, 1.0)
        grade.gamma = (1.02, 1.0, 0.98, 1.0)
        grade.gain = (1.06, 1.02, 0.98, 1.0)
    elif color_grade == "cold_night":
        grade.lift = (0.98, 1.0, 1.05, 1.0)
        grade.gamma = (0.98, 1.0, 1.04, 1.0)
        grade.gain = (0.96, 1.0, 1.1, 1.0)
    tree.links.new(last, grade.inputs["Image"])
    last = grade.outputs["Image"]

    contrast = tree.nodes.new("CompositorNodeBrightContrast")
    contrast.location = (300, 0)
    contrast.inputs["Contrast"].default_value = 4.0
    contrast.inputs["Bright"].default_value = 0.0
    tree.links.new(last, contrast.inputs["Image"])
    tree.links.new(contrast.outputs["Image"], composite.inputs["Image"])
    return tree
