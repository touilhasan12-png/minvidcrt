"""Configuration loading and format resolution.

Priority order for video format:
1. CLI overrides
2. story JSON meta.format
3. config.yaml video section
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

ROOT = Path(__file__).resolve().parents[1]

ORIENTATION_PRESETS = {
    "vertical": (1080, 1920),
    "horizontal": (1920, 1080),
    "square": (1080, 1080),
}

DEFAULT_CONFIG: Dict[str, Any] = {
    "video": {
        "orientation": "vertical",
        "width": 1080,
        "height": 1920,
        "fps": 24,
        "duration_limit_seconds": 60,
    },
    "render": {
        "engine": "CYCLES",
        "device": "CUDA",
        "force_gpu": True,
        "samples": 96,
        "denoise": True,
        "resolution_percentage": 100,
        "tile_size": 256,
        "output_format": "FFMPEG",
        "codec": "H264",
        "container": "MPEG4",
    },
    "quality": {
        "profile": "colab_t4_balanced",
        "max_texture_size": 1024,
        "max_particles": 2500,
        "max_blocks": 18000,
        "max_shadow_lights": 3,
        "motion_blur": True,
    },
    "profiles": {},
    "style": {
        "visual_style": "cinematic voxel adventure",
        "color_grade": "warm_contrast",
        "safe_branding": True,
    },
    "paths": {
        "normalized_story": "outputs/normalized_story.json",
        "audio_dir": "outputs/audio",
        "lipsync_dir": "outputs/lipsync",
        "subtitles_dir": "outputs/subtitles",
        "renders_dir": "outputs/renders",
        "final_dir": "outputs/final",
    },
}


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_config(path: Optional[str | Path] = None) -> Dict[str, Any]:
    """Load config.yaml and merge it over DEFAULT_CONFIG."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if path is None:
        path = ROOT / "config.yaml"
    path = Path(path)
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            user_cfg = yaml.safe_load(f) or {}
        cfg = _deep_merge(cfg, user_cfg)
    cfg = apply_profile(cfg)
    return cfg


def apply_profile(cfg: Dict[str, Any], profile_name: Optional[str] = None) -> Dict[str, Any]:
    """Copy profile values (samples, max_blocks, ...) into render/quality sections."""
    cfg = copy.deepcopy(cfg)
    name = profile_name or cfg.get("quality", {}).get("profile")
    profile = (cfg.get("profiles") or {}).get(name)
    if not profile:
        return cfg
    cfg["quality"]["profile"] = name
    for key in ("samples", "resolution_percentage", "denoise"):
        if key in profile:
            cfg["render"][key] = profile[key]
    for key in ("max_blocks", "max_shadow_lights", "motion_blur"):
        if key in profile:
            cfg["quality"][key] = profile[key]
    return cfg


def resolve_format(
    cfg: Dict[str, Any],
    story: Dict[str, Any],
    orientation: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
    fps: Optional[int] = None,
) -> Dict[str, Any]:
    """Return the final {orientation, width, height, fps} using the priority rules."""
    video = dict(cfg.get("video", {}))
    story_fmt = ((story.get("meta") or {}).get("format") or {})

    final_orientation = orientation or story_fmt.get("orientation") or video.get("orientation", "vertical")
    if final_orientation not in ORIENTATION_PRESETS:
        final_orientation = "vertical"

    # Width/height: CLI > story > config > orientation preset
    final_width = width or story_fmt.get("width") or video.get("width")
    final_height = height or story_fmt.get("height") or video.get("height")

    # If orientation was changed explicitly but sizes were not, use preset sizes
    if orientation and not (width and height):
        final_width, final_height = ORIENTATION_PRESETS[orientation]
    elif not final_width or not final_height:
        final_width, final_height = ORIENTATION_PRESETS[final_orientation]

    # Fix mismatched orientation and dimensions
    if final_orientation == "vertical" and final_width > final_height:
        final_width, final_height = final_height, final_width
    elif final_orientation == "horizontal" and final_height > final_width:
        final_width, final_height = final_height, final_width
    elif final_orientation == "square":
        side = min(final_width, final_height)
        final_width = final_height = side

    final_fps = int(fps or story_fmt.get("fps") or video.get("fps", 24))
    final_fps = max(12, min(60, final_fps))

    # Even dimensions for H.264
    final_width = int(final_width) - (int(final_width) % 2)
    final_height = int(final_height) - (int(final_height) % 2)

    return {
        "orientation": final_orientation,
        "width": final_width,
        "height": final_height,
        "fps": final_fps,
    }
