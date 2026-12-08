#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine.config import load_config
from engine.normalizer import normalize_story
from engine.validator import load_story_file, validate_story

def main():
    p=argparse.ArgumentParser(description="Validate and normalize a VoxelStory JSON script")
    p.add_argument("--script", required=True); p.add_argument("--config", default=str(ROOT/"config.yaml")); p.add_argument("--write-normalized")
    a=p.parse_args(); story=normalize_story(load_story_file(a.script), load_config(a.config))
    ok, errors=validate_story(story)
    if not ok:
        print("INVALID\n"+"\n".join(f"- {e}" for e in errors), file=sys.stderr); return 1
    if a.write_normalized: Path(a.write_normalized).write_text(json.dumps(story,indent=2),encoding="utf-8")
    print(f"VALID: {story['meta']['title']} | {len(story['scenes'])} scenes | {story['meta']['format']['duration_seconds']}s")
    return 0
if __name__=="__main__": raise SystemExit(main())
