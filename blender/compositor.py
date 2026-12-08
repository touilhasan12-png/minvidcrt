"""Compositor: glare, grading and contrast.

Hard rule: the compositor is cosmetic. If any node API differs between
Blender builds we degrade gracefully instead of killing the render.
"""

import bpy

# Blender's Color Balance node expects 3-component RGB vectors (not RGBA).
GRADES = {
    "warm_contrast": {
        "lift": (0.98, 0.98, 1.02),
        "gamma": (1.02, 1.00, 0.98),
        "gain": (1.06, 1.02, 0.98),
    },
    "cold_night": {
        "lift": (0.98, 1.00, 1.05),
        "gamma": (0.98, 1.00, 1.04),
        "gain": (0.96, 1.00, 1.10),
    },
    "neutral": {
        "lift": (1.00, 1.00, 1.00),
        "gamma": (1.00, 1.00, 1.00),
        "gain": (1.00, 1.00, 1.00),
    },
    "golden_hour": {
        "lift": (1.01, 0.99, 0.97),
        "gamma": (1.04, 1.00, 0.95),
        "gain": (1.10, 1.03, 0.92),
    },
    "cave_teal": {
        "lift": (0.97, 1.00, 1.04),
        "gamma": (0.97, 1.01, 1.05),
        "gain": (0.94, 1.02, 1.12),
    },
}


def _rgb3(value):
    """Coerce any sequence to a 3-float RGB tuple."""
    seq = list(value)[:3]
    while len(seq) < 3:
        seq.append(1.0)
    return (float(seq[0]), float(seq[1]), float(seq[2]))


def _set_vec(node, attr, value):
    """Set a vector property, tolerating 3 vs 4 component API differences."""
    rgb = _rgb3(value)
    try:
        setattr(node, attr, rgb)
        return True
    except (ValueError, TypeError):
        pass
    try:
        setattr(node, attr, rgb + (1.0,))
        return True
    except (ValueError, TypeError):
        print(f"[voxelstory] compositor: skipped {attr}")
        return False


def _set_input(node, names, value):
    for name in names:
        socket = node.inputs.get(name)
        if socket is not None:
            try:
                socket.default_value = value
                return True
            except (ValueError, TypeError):
                continue
    return False


def setup_compositor(color_grade="warm_contrast", enable_glare=True):
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    tree.nodes.clear()

    render_layers = tree.nodes.new("CompositorNodeRLayers")
    render_layers.location = (-600, 0)
    composite = tree.nodes.new("CompositorNodeComposite")
    composite.location = (900, 0)

    last = render_layers.outputs["Image"]

    if enable_glare:
        try:
            glare = tree.nodes.new("CompositorNodeGlare")
            glare.location = (-300, 0)
            glare.glare_type = "FOG_GLOW"
            glare.quality = "MEDIUM"
            for attr, val in (("threshold", 0.85), ("size", 7), ("mix", 0.0)):
                try:
                    setattr(glare, attr, val)
                except (AttributeError, TypeError, ValueError):
                    _set_input(glare, [attr.capitalize()], val)
            tree.links.new(last, glare.inputs["Image"])
            last = glare.outputs["Image"]
        except Exception as exc:  # noqa: BLE001 - cosmetic only
            print(f"[voxelstory] compositor: glare disabled ({exc})")

    grade_values = GRADES.get(color_grade, GRADES["warm_contrast"])
    try:
        grade = tree.nodes.new("CompositorNodeColorBalance")
        grade.location = (0, 0)
        try:
            grade.correction_method = "LIFT_GAMMA_GAIN"
        except (AttributeError, TypeError, ValueError):
            pass
        ok = True
        for attr in ("lift", "gamma", "gain"):
            ok = _set_vec(grade, attr, grade_values[attr]) and ok
        if ok:
            tree.links.new(last, grade.inputs["Image"])
            last = grade.outputs["Image"]
        else:
            tree.nodes.remove(grade)
    except Exception as exc:  # noqa: BLE001 - cosmetic only
        print(f"[voxelstory] compositor: color balance disabled ({exc})")

    try:
        contrast = tree.nodes.new("CompositorNodeBrightContrast")
        contrast.location = (400, 0)
        _set_input(contrast, ["Contrast"], 4.0)
        _set_input(contrast, ["Bright", "Brightness"], 0.0)
        tree.links.new(last, contrast.inputs["Image"])
        last = contrast.outputs["Image"]
    except Exception as exc:  # noqa: BLE001 - cosmetic only
        print(f"[voxelstory] compositor: contrast disabled ({exc})")

    tree.links.new(last, composite.inputs["Image"])
    print(f"[voxelstory] compositor ready: grade={color_grade} glare={enable_glare}")
    return tree
