"""Branding safety: keep output generic voxel style and avoid trademark terms."""

from __future__ import annotations

import re
from typing import Any

REPLACEMENTS = [
    (re.compile(r"\bminecraft\b", re.IGNORECASE), "voxel world"),
    (re.compile(r"\bmojang\b", re.IGNORECASE), "the studio"),
    (re.compile(r"\bcreeper\b", re.IGNORECASE), "green walker"),
    (re.compile(r"\benderman\b", re.IGNORECASE), "tall shadow"),
    (re.compile(r"\bender\s*dragon\b", re.IGNORECASE), "void dragon"),
    (re.compile(r"\bsteve\b", re.IGNORECASE), "Eli"),
    (re.compile(r"\bherobrine\b", re.IGNORECASE), "the pale figure"),
    (re.compile(r"\bnether\b", re.IGNORECASE), "lava realm"),
]


def sanitize_text(text: str) -> str:
    for pattern, repl in REPLACEMENTS:
        text = pattern.sub(repl, text)
    return text


def sanitize_story(obj: Any) -> Any:
    """Recursively sanitize every string in the story."""
    if isinstance(obj, str):
        return sanitize_text(obj)
    if isinstance(obj, list):
        return [sanitize_story(v) for v in obj]
    if isinstance(obj, dict):
        return {k: sanitize_story(v) for k, v in obj.items()}
    return obj
