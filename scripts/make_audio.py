#!/usr/bin/env python3
"""Dialogue audio with per-character deterministic voices."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from engine.tts import synthesize_line

def build_audio(story, timeline, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    voices = {c["id"]: c.get("voice", {}) for c in story.get("characters", [])}
    manifest = []
    for line in timeline.get("lines", []):
        path = out / line["audio_file"]
        expected = max(0.8, line["end"] - line["start"])
        cid = line["character"]
        info = synthesize_line(line["line"], voices.get(cid, {}), path, expected, character_id=cid)
        manifest.append({**line, **info})
        print(f"[audio] {cid}: {info['engine']} seed={info['seed']} -> {path.name}")
    return manifest

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--story", required=True); p.add_argument("--timeline", required=True)
    p.add_argument("--out-dir", required=True); p.add_argument("--manifest", required=True)
    a = p.parse_args()
    story = json.loads(Path(a.story).read_text(encoding="utf-8"))
    timeline = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    data = build_audio(story, timeline, a.out_dir)
    Path(a.manifest).write_text(json.dumps(data, indent=2), encoding="utf-8")

if __name__ == "__main__": main()
