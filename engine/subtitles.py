"""SRT subtitle generation from the planner timeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict


def _ts(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(timeline: Dict[str, Any], story: Dict[str, Any], out_path: str | Path) -> Path:
    names = {c["id"]: c["name"] for c in story["characters"]}
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    blocks = []
    for i, line in enumerate(timeline["lines"], start=1):
        speaker = names.get(line["character"], "")
        text = f"{speaker}: {line['line']}" if speaker else line["line"]
        blocks.append(f"{i}\n{_ts(line['start'])} --> {_ts(line['end'])}\n{text}\n")
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path
