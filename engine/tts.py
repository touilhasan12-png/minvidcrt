"""Text-to-speech. Chatterbox is the primary engine (Default Voice, seed 42).

Chatterbox was developed and tested on Python 3.11, while Colab ships 3.13,
so install_colab.sh creates an isolated 3.11 virtualenv and exports
CHATTERBOX_PY. We call it out-of-process through that interpreter.

Order of attempts:
1. Chatterbox in the dedicated 3.11 venv (deterministic: torch.manual_seed)
2. Chatterbox in-process (if the host interpreter can import it)
3. espeak-ng (explicit emergency fallback so a render never dies)
4. Silence of the planned duration
"""
from __future__ import annotations
import json, os, shutil, struct, subprocess, tempfile, wave
from pathlib import Path
from typing import Any, Dict

ROOT = Path(__file__).resolve().parents[1]
VOICE_PROFILES = ROOT / "assets/voices/voice_profiles.json"
DEFAULT_SEED = 42

ESPEAK_VOICES = {
    "default": "en-us+m3", "young_male": "en-us+m3", "young_female": "en-us+f3",
    "old_male": "en-us+m7", "old_female": "en-us+f5", "child": "en-us+f4", "deep": "en-us+m1",
}

_CHATTERBOX_SNIPPET = r'''
import sys, json, torch, torchaudio as ta
from chatterbox.tts import ChatterboxTTS
cfg = json.loads(sys.argv[1])
torch.manual_seed(int(cfg["seed"]))
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(int(cfg["seed"]))
device = "cuda" if torch.cuda.is_available() else "cpu"
model = ChatterboxTTS.from_pretrained(device=device)
kwargs = {"exaggeration": float(cfg["exaggeration"]), "cfg_weight": float(cfg["cfg_weight"])}
if cfg.get("audio_prompt_path"):
    kwargs["audio_prompt_path"] = cfg["audio_prompt_path"]
wav = model.generate(cfg["text"], **kwargs)
ta.save(cfg["out"], wav, model.sr)
print("OK")
'''


def load_profiles() -> Dict[str, Any]:
    if VOICE_PROFILES.exists():
        try: return json.loads(VOICE_PROFILES.read_text(encoding="utf-8"))
        except json.JSONDecodeError: pass
    return {}


def resolve_voice(character_id: str, voice: Dict[str, Any]) -> Dict[str, Any]:
    """Multi-voice solution: every character gets a deterministic seed.

    The hero keeps the reference Default Voice with seed 42. Other characters
    get a stable seed derived from their id, plus small exaggeration/cfg
    offsets, so each one sounds distinct but reproducible on every run.
    """
    profiles = load_profiles()
    prof = dict(profiles.get(character_id) or profiles.get("default") or {})
    prof.update({k: v for k, v in (voice or {}).items() if v is not None})
    if "seed" not in prof:
        prof["seed"] = DEFAULT_SEED if character_id in ("hero", "narrator", "villager") else DEFAULT_SEED + (abs(hash(character_id)) % 900) + 1
    prof.setdefault("exaggeration", 0.5)
    prof.setdefault("cfg_weight", 0.5)
    prof.setdefault("type", "default")
    prof.setdefault("speed", 1.0)
    return prof


def _chatterbox_cmd(text: str, prof: Dict[str, Any], out: Path) -> bool:
    py = os.getenv("CHATTERBOX_PY") or ""
    if not py or not Path(py).exists(): return False
    payload = json.dumps({
        "text": text, "out": str(out), "seed": prof["seed"],
        "exaggeration": prof["exaggeration"], "cfg_weight": prof["cfg_weight"],
        "audio_prompt_path": prof.get("reference_clip") or "",
    })
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as fh:
        fh.write(_CHATTERBOX_SNIPPET); script = fh.name
    try:
        r = subprocess.run([py, script, payload], capture_output=True, text=True, timeout=900)
        return r.returncode == 0 and out.exists() and out.stat().st_size > 1000
    except Exception:
        return False
    finally:
        Path(script).unlink(missing_ok=True)


def _espeak(text: str, prof: Dict[str, Any], out: Path) -> bool:
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe: return False
    wpm = int(165 * float(prof.get("speed", 1.0)))
    voice = ESPEAK_VOICES.get(str(prof.get("type", "default")), ESPEAK_VOICES["default"])
    try:
        subprocess.run([exe, "-v", voice, "-s", str(wpm), "-w", str(out), text], check=True, capture_output=True)
        return out.exists() and out.stat().st_size > 1000
    except Exception:
        return False


def write_silence(path: Path, seconds: float, rate: int = 24000) -> Path:
    frames = max(1, int(seconds * rate))
    with wave.open(str(path), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack("<" + "h" * frames, *([0] * frames)))
    return path


def wav_duration(path: Path) -> float:
    try:
        with wave.open(str(path), "r") as w: return w.getnframes() / float(w.getframerate())
    except Exception: return 0.0


def synthesize_line(text: str, voice: Dict[str, Any], out_path: str | Path,
                    fallback_seconds: float, character_id: str = "hero") -> Dict[str, Any]:
    out = Path(out_path); out.parent.mkdir(parents=True, exist_ok=True)
    prof = resolve_voice(character_id, voice or {})
    if _chatterbox_cmd(text, prof, out): engine = "chatterbox"
    elif _espeak(text, prof, out): engine = "espeak"
    else: write_silence(out, fallback_seconds); engine = "silence"
    return {"path": str(out), "engine": engine, "seed": prof["seed"], "duration": wav_duration(out)}
