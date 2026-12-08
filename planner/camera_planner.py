from __future__ import annotations

def stage_camera(format_: dict, mode: str = "front_stage") -> dict:
    orientation = format_.get("orientation", "vertical")
    if orientation == "horizontal":
        return {"mode": mode, "pos": [0, 2.5, 7.0], "target": [0, 1.25, 0], "lens": 45, "safe_x": 2.2}
    if orientation == "square":
        return {"mode": mode, "pos": [0, 2.4, 6.4], "target": [0, 1.35, 0], "lens": 52, "safe_x": 1.55}
    return {"mode": mode, "pos": [0, 2.65, 6.5], "target": [0, 1.45, 0], "lens": 58, "safe_x": 1.2}
