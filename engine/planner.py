"""Scene planner: converts a normalized story into a frame-accurate timeline.

Output structure is consumed by the Blender side (blender/animate_scene.py)
and by the subtitle / audio generators.
"""

from __future__ import annotations

from typing import Any, Dict, List

WORDS_PER_SECOND = 2.6
LINE_GAP_SECONDS = 0.45


def estimate_line_seconds(line: str, speed: float = 1.0) -> float:
    words = max(1, len(line.split()))
    return max(1.2, words / (WORDS_PER_SECOND * speed) + 0.3)


def build_timeline(story: Dict[str, Any]) -> Dict[str, Any]:
    fmt = story["meta"]["format"]
    fps = int(fmt["fps"])
    voices = {c["id"]: c.get("voice", {}) for c in story["characters"]}

    scenes_out: List[Dict[str, Any]] = []
    lines_out: List[Dict[str, Any]] = []
    cursor = 0.0

    for scene in story["scenes"]:
        start = cursor
        end = start + float(scene["duration"])
        t = start + 0.6  # small lead-in before first line
        scene_lines = []
        for idx, d in enumerate(scene.get("dialogue", [])):
            speed = float(voices.get(d["character"], {}).get("speed", 1.0) or 1.0)
            dur = estimate_line_seconds(d["line"], speed)
            if t + dur > end - 0.2:
                dur = max(0.8, end - 0.2 - t)
                if dur <= 0.8 and t >= end - 0.2:
                    break
            entry = {
                "scene_id": scene["id"],
                "index": idx,
                "character": d["character"],
                "line": d["line"],
                "start": round(t, 3),
                "end": round(t + dur, 3),
                "start_frame": int(round(t * fps)),
                "end_frame": int(round((t + dur) * fps)),
                "audio_file": f"{scene['id']}_{idx:02d}_{d['character']}.wav",
            }
            scene_lines.append(entry)
            lines_out.append(entry)
            t += dur + LINE_GAP_SECONDS
        scenes_out.append({
            "id": scene["id"],
            "start": round(start, 3),
            "end": round(end, 3),
            "start_frame": int(round(start * fps)),
            "end_frame": int(round(end * fps)),
            "camera": scene["camera"],
            "location": scene["location"],
            "action": scene["action"],
            "lines": scene_lines,
        })
        cursor = end

    return {
        "fps": fps,
        "width": int(fmt["width"]),
        "height": int(fmt["height"]),
        "orientation": fmt["orientation"],
        "total_seconds": round(cursor, 3),
        "total_frames": int(round(cursor * fps)),
        "scenes": scenes_out,
        "lines": lines_out,
    }
