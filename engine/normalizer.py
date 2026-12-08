"""Normalizer: turns any (possibly weak) model output into a complete, safe story.

Rules:
- fill missing fields with defaults
- clamp durations to config limit
- pick camera presets based on scene mood keywords
- resolve unknown colors to palette colors
- resolve unknown world templates
- split long dialogue lines
- remove dialogue from unknown characters
- sanitize trademark terms
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any, Dict, List

from engine.safety import sanitize_story
from engine.config import resolve_format

ROOT = Path(__file__).resolve().parents[1]
PALETTE_PATH = ROOT / "assets" / "materials" / "voxel_palette.json"

KNOWN_TEMPLATES = {
    "forest_village", "lava_cave", "cozy_cabin", "desert_temple",
    "snow_mountain", "deep_cave", "floating_islands", "abandoned_mine",
}
TEMPLATE_ALIASES = {
    "forest": "forest_village", "village": "forest_village", "woods": "forest_village",
    "cave": "deep_cave", "mine": "abandoned_mine", "lava": "lava_cave", "nether": "lava_cave",
    "desert": "desert_temple", "snow": "snow_mountain", "mountain": "snow_mountain",
    "island": "floating_islands", "sky": "floating_islands", "cabin": "cozy_cabin", "house": "cozy_cabin",
}

SHOTS = {
    "wide_establishing", "slow_dolly_forward", "low_angle_hero", "medium_two_shot",
    "over_the_shoulder", "close_up_reaction", "orbit_reveal", "crane_up_reveal",
    "chase_follow", "top_down_map",
}
MOVEMENTS = {
    "static", "slow_dolly_forward", "slow_push_in", "gentle_orbit", "slow_orbit",
    "crane_up", "handheld", "follow", "pan_left", "pan_right",
}

MOOD_CAMERA = {
    "run": ("chase_follow", "follow"),
    "chase": ("chase_follow", "follow"),
    "fight": ("low_angle_hero", "handheld"),
    "reveal": ("orbit_reveal", "slow_orbit"),
    "rises": ("crane_up_reveal", "crane_up"),
    "glow": ("orbit_reveal", "slow_orbit"),
    "warns": ("medium_two_shot", "gentle_orbit"),
    "says": ("medium_two_shot", "gentle_orbit"),
    "looks": ("close_up_reaction", "slow_push_in"),
    "notices": ("close_up_reaction", "slow_push_in"),
    "walks": ("wide_establishing", "slow_dolly_forward"),
    "stands": ("wide_establishing", "slow_dolly_forward"),
}

TIMES = {"morning", "noon", "sunset", "night", "dawn"}
WEATHERS = {"clear", "rain", "snow", "fog"}

MAX_LINE_CHARS = 90


def _load_palette() -> Dict[str, List[float]]:
    with PALETTE_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def resolve_color(name: Any, palette: Dict[str, Any], fallback: str = "blue") -> str:
    if not isinstance(name, str):
        return fallback
    key = name.strip().lower()
    if key in palette:
        return key
    # partial match: "dark brown" -> brown, "light blue" -> blue
    for pal in palette:
        if pal in key:
            return pal
    return fallback


def resolve_template(name: Any) -> str:
    if isinstance(name, str):
        key = name.strip().lower().replace(" ", "_")
        if key in KNOWN_TEMPLATES:
            return key
        for alias, target in TEMPLATE_ALIASES.items():
            if alias in key:
                return target
    return "forest_village"


def pick_camera(action: str, has_dialogue: bool) -> Dict[str, str]:
    text = (action or "").lower()
    for word, (shot, move) in MOOD_CAMERA.items():
        if word in text:
            return {"shot": shot, "movement": move}
    if has_dialogue:
        return {"shot": "medium_two_shot", "movement": "gentle_orbit"}
    return {"shot": "wide_establishing", "movement": "slow_dolly_forward"}


def split_line(line: str, max_chars: int = MAX_LINE_CHARS) -> List[str]:
    line = re.sub(r"\s+", " ", line.strip())
    if len(line) <= max_chars:
        return [line]
    parts, current = [], ""
    for word in line.split(" "):
        if len(current) + len(word) + 1 > max_chars and current:
            parts.append(current)
            current = word
        else:
            current = f"{current} {word}".strip()
    if current:
        parts.append(current)
    return parts


def normalize_story(story: Dict[str, Any], cfg: Dict[str, Any], fmt_override: Dict[str, Any] | None = None) -> Dict[str, Any]:
    story = copy.deepcopy(story or {})
    palette = _load_palette()

    # ---- meta ----
    meta = story.setdefault("meta", {})
    meta["title"] = str(meta.get("title") or "Untitled Voxel Story")[:120]
    meta["language"] = "en"
    fmt = resolve_format(cfg, story, **(fmt_override or {}))
    limit = float(cfg["video"].get("duration_limit_seconds", 60))
    meta.setdefault("format", {})
    meta["format"].update(fmt)
    meta.setdefault("style", {})
    meta["style"].setdefault("visual_style", cfg["style"]["visual_style"])
    meta["style"].setdefault("tone", "family friendly adventure")

    # ---- characters ----
    chars = story.get("characters") or []
    if not isinstance(chars, list) or not chars:
        chars = [{"id": "hero", "name": "Eli"}]
    norm_chars = []
    seen = set()
    for i, ch in enumerate(chars[:6]):
        if not isinstance(ch, dict):
            continue
        cid = re.sub(r"[^a-zA-Z0-9_\-]", "_", str(ch.get("id") or ch.get("name") or f"char_{i+1}")).lower()
        if cid in seen:
            cid = f"{cid}_{i+1}"
        seen.add(cid)
        app = ch.get("appearance") or {}
        default_shirts = ["blue", "purple", "red", "yellow", "orange", "cyan_glow"]
        norm_chars.append({
            "id": cid,
            "name": str(ch.get("name") or cid.title())[:40],
            "type": "blocky_human",
            "appearance": {
                "shirt_color": resolve_color(app.get("shirt_color"), palette, default_shirts[i % len(default_shirts)]),
                "pants_color": resolve_color(app.get("pants_color"), palette, "dark gray"),
                "hair_color": resolve_color(app.get("hair_color"), palette, "brown"),
                "eye_color": resolve_color(app.get("eye_color"), palette, "blue"),
                "skin_color": resolve_color(app.get("skin_color"), palette, "sand"),
            },
            "voice": {
                "type": str((ch.get("voice") or {}).get("type") or ("young_female" if i % 2 else "young_male")),
                "speed": float((ch.get("voice") or {}).get("speed") or 1.0),
            },
        })
    story["characters"] = norm_chars
    char_ids = {c["id"] for c in norm_chars}
    name_to_id = {c["name"].lower(): c["id"] for c in norm_chars}

    # ---- world ----
    world = story.get("world") or {}
    if not isinstance(world, dict):
        world = {}
    tod = str(world.get("time_of_day") or "sunset").lower()
    weather = str(world.get("weather") or "clear").lower()
    objects = []
    for o in (world.get("objects") or [])[:12]:
        if not isinstance(o, dict):
            continue
        pos = o.get("position") or [0, 1, -4]
        if not (isinstance(pos, list) and len(pos) == 3):
            pos = [0, 1, -4]
        objects.append({
            "type": str(o.get("type") or "glowing_block"),
            "id": re.sub(r"[^a-zA-Z0-9_\-]", "_", str(o.get("id") or f"object_{len(objects)+1}")).lower(),
            "position": [float(p) for p in pos],
            "color": resolve_color(o.get("color"), palette, "cyan_glow"),
        })
    story["world"] = {
        "template": resolve_template(world.get("template") or world.get("location")),
        "time_of_day": tod if tod in TIMES else "sunset",
        "weather": weather if weather in WEATHERS else "clear",
        "mood": str(world.get("mood") or "warm cinematic"),
        "objects": objects,
    }
    object_ids = {o["id"] for o in objects}

    # ---- scenes ----
    scenes = story.get("scenes") or []
    if not isinstance(scenes, list) or not scenes:
        scenes = [{"id": "scene_01", "duration": 8, "action": "The hero stands in a blocky world and looks around."}]
    norm_scenes = []
    total = 0.0
    for i, sc in enumerate(scenes[:12]):
        if not isinstance(sc, dict):
            continue
        action = str(sc.get("action") or sc.get("description") or "The characters look around.")
        # dialogue
        dialogue = []
        for d in (sc.get("dialogue") or []):
            if not isinstance(d, dict):
                continue
            speaker = str(d.get("character") or d.get("speaker") or "").lower()
            speaker_id = speaker if speaker in char_ids else name_to_id.get(speaker)
            if not speaker_id:
                speaker_id = norm_chars[0]["id"]
            line = str(d.get("line") or d.get("text") or "").strip()
            if not line:
                continue
            for chunk in split_line(line):
                dialogue.append({"character": speaker_id, "line": chunk})
        # duration: respect requested, but ensure dialogue fits (~2.6 words/sec)
        words = sum(len(d["line"].split()) for d in dialogue)
        min_needed = max(2.0, words / 2.6 + 1.0)
        try:
            dur = float(sc.get("duration") or 6)
        except (TypeError, ValueError):
            dur = 6.0
        dur = max(min_needed, min(30.0, dur))
        if total + dur > limit:
            dur = max(0.0, limit - total)
        if dur < 2.0:
            break
        total += dur
        # camera
        cam = sc.get("camera") or {}
        auto = pick_camera(action, bool(dialogue))
        shot = cam.get("shot") if cam.get("shot") in SHOTS else auto["shot"]
        move = cam.get("movement") if cam.get("movement") in MOVEMENTS else auto["movement"]
        focus = str(cam.get("focus") or "").lower()
        if focus not in char_ids and focus not in object_ids:
            focus = dialogue[0]["character"] if dialogue else norm_chars[0]["id"]
        norm_scenes.append({
            "id": re.sub(r"[^a-zA-Z0-9_\-]", "_", str(sc.get("id") or f"scene_{i+1:02d}")).lower(),
            "duration": round(dur, 2),
            "location": str(sc.get("location") or story["world"]["template"]),
            "camera": {"shot": shot, "movement": move, "focus": focus},
            "action": action,
            "dialogue": dialogue,
        })
    story["scenes"] = norm_scenes
    meta["format"]["duration_seconds"] = round(total, 2)

    # ---- music / subtitles ----
    music = story.get("music") or {}
    story["music"] = {
        "mood": str(music.get("mood") or "soft adventure"),
        "volume": float(min(1.0, max(0.0, music.get("volume", 0.18) or 0.18))),
    }
    subs = story.get("subtitles") or {}
    story["subtitles"] = {
        "enabled": bool(subs.get("enabled", True)),
        "style": str(subs.get("style") or "clean_white_with_shadow"),
    }

    return sanitize_story(story)
