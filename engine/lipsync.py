"""Rhubarb Lip Sync wrapper with amplitude-based fallback.

If the `rhubarb` binary is available, it is used to produce mouth cues.
Otherwise a simple energy envelope of the WAV is used to open/close the mouth.
Output: list of {"start": s, "end": s, "value": "A".."X"} cues.
"""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List


def _rhubarb(wav: Path, text: str | None) -> List[Dict[str, Any]] | None:
    exe = shutil.which("rhubarb")
    if not exe:
        return None
    cmd = [exe, "-f", "json", str(wav)]
    if text:
        dialog = wav.with_suffix(".txt")
        dialog.write_text(text, encoding="utf-8")
        cmd += ["-d", str(dialog)]
    try:
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        data = json.loads(res.stdout)
        cues = data.get("mouthCues", [])
        return [{"start": c["start"], "end": c["end"], "value": c["value"]} for c in cues]
    except Exception:
        return None


def _envelope(wav: Path, window: float = 0.08) -> List[Dict[str, Any]]:
    try:
        with wave.open(str(wav), "r") as w:
            rate = w.getframerate()
            n = w.getnframes()
            raw = w.readframes(n)
            width = w.getsampwidth()
            channels = w.getnchannels()
    except Exception:
        return []
    if width != 2:
        return []
    samples = struct.unpack("<" + "h" * (len(raw) // 2), raw)
    if channels > 1:
        samples = samples[::channels]
    step = max(1, int(rate * window))
    cues = []
    peak = max(1, max(abs(s) for s in samples)) if samples else 1
    for i in range(0, len(samples), step):
        chunk = samples[i : i + step]
        if not chunk:
            continue
        rms = (sum(s * s for s in chunk) / len(chunk)) ** 0.5 / peak
        if rms < 0.05:
            value = "X"
        elif rms < 0.18:
            value = "B"
        elif rms < 0.35:
            value = "C"
        else:
            value = "D"
        cues.append({"start": i / rate, "end": min(len(samples), i + step) / rate, "value": value})
    return cues


def analyze(wav_path: str | Path, text: str | None = None) -> Dict[str, Any]:
    wav = Path(wav_path)
    cues = _rhubarb(wav, text)
    engine = "rhubarb"
    if cues is None:
        cues = _envelope(wav)
        engine = "envelope"
    return {"engine": engine, "cues": cues}
