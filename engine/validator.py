"""Strict JSON Schema validation plus tolerant JSON loading.

Small models often wrap JSON in markdown fences or add trailing commas.
The loader repairs the common mistakes before validating.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "story.schema.json"


class StoryValidationError(Exception):
    pass


def load_schema() -> Dict[str, Any]:
    with SCHEMA_PATH.open("r", encoding="utf-8") as f:
        return json.load(f)


def repair_json_text(text: str) -> str:
    """Strip markdown fences, comments and trailing commas."""
    text = text.strip()
    # Remove ```json ... ``` fences
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    # Take only the outermost object
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    # Remove // line comments
    text = re.sub(r"^\s*//.*$", "", text, flags=re.MULTILINE)
    # Remove trailing commas
    text = re.sub(r",\s*([}\]])", r"\1", text)
    # Smart quotes to straight quotes
    text = text.replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'")
    return text


def load_story_text(text: str) -> Dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        repaired = repair_json_text(text)
        try:
            return json.loads(repaired)
        except json.JSONDecodeError as exc:
            raise StoryValidationError(f"Could not parse story JSON: {exc}") from exc


def load_story_file(path: str | Path) -> Dict[str, Any]:
    path = Path(path)
    if not path.exists():
        raise StoryValidationError(f"Story file not found: {path}")
    return load_story_text(path.read_text(encoding="utf-8"))


def validate_story(story: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Return (is_valid, list_of_error_messages)."""
    validator = Draft202012Validator(load_schema())
    errors = []
    for err in sorted(validator.iter_errors(story), key=lambda e: list(e.path)):
        location = "/".join(str(p) for p in err.path) or "<root>"
        errors.append(f"{location}: {err.message}")
    return (len(errors) == 0, errors)


def assert_valid(story: Dict[str, Any]) -> None:
    ok, errors = validate_story(story)
    if not ok:
        raise StoryValidationError("Story JSON failed validation:\n  - " + "\n  - ".join(errors))
