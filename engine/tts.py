"""Text-to-speech with graceful fallbacks.

Order of attempts:
1. Kokoro (if the `kokoro` package and weights are installed)
2. espeak-ng via subprocess (installed by install_colab.sh)
3. Silent WAV of the estimated duration (pipeline never breaks)
"""

from __future__ import annotations

import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict

KOKORO_VOICES = {
    "young_male": "am_adam",
    "young_female": "af_heart",
    "old_male": "am_michael",
    "old_female": "af_sarah",
    "child": "af_nicole",
    "deep": "am_onyx",
}

ESPEAK_VOICES = {
    "young_male": "en-us+m3",
    "young_female": "en-us+f3",
    "old_male": "en-us+m7",
    "old_female": "en-us+f5",
    "child": "en-us+f4",
    "deep": "en-us+m1",
}


def write_silence(path: Path, seconds: float, rate: int = 24000) -> Path:
    frames = int(seconds * rate)
    with wave.open(str(path), "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(struct.pack("<" + "h" * frames, *([0] * frames)))
    return path


def _try_kokoro(text: str, voice_type: str, speed: float, out: Path) -> bool:
    try:
        from kokoro import KPipeline  # type: ignore
        import soundfile as sf  # type: ignore
        import numpy as np  # type: ignore
    except Exception:
        return False
    try:
        pipeline = _try_kokoro.pipeline  # type: ignore[attr-defined]
    except AttributeError:
        pipeline = KPipeline(lang_code="a")
        _try_kokoro.pipeline = pipeline  # type: ignore[attr-defined]
    try:
        chunks = []
        for _, _, audio in pipeline(text, voice=KOKORO_VOICES.get(voice_type, "am_adam"), speed=speed):
            chunks.append(audio)
        if not chunks:
            return False
        sf.write(str(out), np.concatenate(chunks), 24000)
        return True
    except Exception:
        return False


def _try_espeak(text: str, voice_type: str, speed: float, out: Path) -> bool:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        return False
    wpm = int(165 * speed)
    try:
        subprocess.run(
            [exe, "-v", ESPEAK_VOICES.get(voice_type, "en-us+m3"), "-s", str(wpm), "-w", str(out), text],
            check=True, capture_output=True,
        )
        return out.exists() and out.stat().st_size > 1000
    except Exception:
        return False


def synthesize_line(text: str, voice: Dict[str, Any], out_path: str | Path, fallback_seconds: float) -> Dict[str, Any]:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    vtype = str(voice.get("type") or "young_male")
    speed = float(voice.get("speed") or 1.0)
    engine = "silence"
    if _try_kokoro(text, vtype, speed, out):
        engine = "kokoro"
    elif _try_espeak(text, vtype, speed, out):
        engine = "espeak"
    else:
        write_silence(out, fallback_seconds)
    return {"path": str(out), "engine": engine, "duration": wav_duration(out)}


def wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "r") as w:
            return w.getnframes() / float(w.getframerate())
    except Exception:
        return 0.0
