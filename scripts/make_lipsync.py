#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from engine.lipsync import analyze

def build_lipsync(manifest):
    result={}
    for item in manifest:
        data=analyze(item['path'],item['line']); key=f"{item['scene_id']}_{item['index']:02d}"
        result[key]=data['cues']; print(f"[lipsync] {key}: {data['engine']} ({len(data['cues'])} cues)")
    return result

def main():
    p=argparse.ArgumentParser(); p.add_argument('--manifest',required=True); p.add_argument('--output',required=True); a=p.parse_args()
    data=build_lipsync(json.loads(Path(a.manifest).read_text())); Path(a.output).write_text(json.dumps(data,indent=2),encoding='utf-8')
if __name__=='__main__': main()
