#!/usr/bin/env python3
"""Convert Luanti motion.jsonl -> Blender-ready motion JSON."""
from __future__ import annotations
import argparse, json, pathlib, sys

def load(path: str):
    rows=[]
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line=line.strip()
        if line:
            try: rows.append(json.loads(line))
            except json.JSONDecodeError: pass
    return rows

def convert(rows, fps=24):
    actors={}
    for row in rows:
        t=float(row.get("t",0)); frame=int(round(t*fps))
        for aid, state in (row.get("actors") or {}).items():
            if aid not in actors: actors[aid]={"frames":[]}
            actors[aid]["frames"].append({"frame":frame,"pos":state["pos"],"yaw":state.get("yaw",0)})
    return actors

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input",required=True); ap.add_argument("--output",required=True); ap.add_argument("--fps",type=int,default=24)
    a=ap.parse_args(); rows=load(a.input); motion=convert(rows,a.fps)
    pathlib.Path(a.output).parent.mkdir(parents=True,exist_ok=True); pathlib.Path(a.output).write_text(json.dumps(motion,indent=2),encoding="utf-8")
    print(f"[motion] {len(motion)} actors -> {a.output}")
if __name__=="__main__": main()
