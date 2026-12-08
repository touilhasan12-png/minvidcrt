#!/usr/bin/env python3
"""Acceptance gate: a video that fails these checks is rejected."""
from __future__ import annotations
import argparse, json, subprocess, sys
from pathlib import Path

def probe(path: str) -> dict:
    try:
        out = subprocess.check_output([
            "ffprobe", "-v", "error", "-print_format", "json",
            "-show_format", "-show_streams", path], text=True)
        return json.loads(out)
    except Exception as e:
        return {"error": str(e)}

def check(video: str, expect_seconds: float, width: int, height: int, tolerance: float = 0.5) -> list[dict]:
    results = []
    p = Path(video)
    results.append({"check": "file_exists", "pass": p.exists() and p.stat().st_size > 10000,
                    "detail": f"{p.stat().st_size/1e6:.2f} MB" if p.exists() else "missing"})
    if not p.exists(): return results
    info = probe(video)
    vstreams = [s for s in info.get("streams", []) if s.get("codec_type") == "video"]
    astreams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
    results.append({"check": "has_video_stream", "pass": bool(vstreams), "detail": str(len(vstreams))})
    results.append({"check": "has_audio_stream", "pass": bool(astreams), "detail": str(len(astreams))})
    if vstreams:
        v = vstreams[0]
        results.append({"check": "resolution", "pass": int(v.get("width", 0)) == width and int(v.get("height", 0)) == height,
                        "detail": f"{v.get('width')}x{v.get('height')} expected {width}x{height}"})
    dur = float(info.get("format", {}).get("duration", 0))
    results.append({"check": "duration", "pass": abs(dur - expect_seconds) <= max(tolerance, expect_seconds * 0.12),
                    "detail": f"{dur:.2f}s expected ~{expect_seconds:.2f}s"})
    results.append({"check": "min_length_6s", "pass": dur >= 6.0, "detail": f"{dur:.2f}s"})
    return results

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True); ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--width", type=int, required=True); ap.add_argument("--height", type=int, required=True)
    ap.add_argument("--report", default="outputs/acceptance/report.json")
    a = ap.parse_args()
    rows = check(a.video, a.seconds, a.width, a.height)
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(rows, indent=2), encoding="utf-8")
    failed = [r for r in rows if not r["pass"]]
    print("\n=== ACCEPTANCE REPORT ===")
    for r in rows:
        print(f"  [{'PASS' if r['pass'] else 'FAIL'}] {r['check']}: {r['detail']}")
    if failed:
        print(f"\nتحذير: {len(failed)} فحص فشل.", file=sys.stderr); return 1
    print("\nكل الفحوص ناجحة.")
    return 0

if __name__ == "__main__": raise SystemExit(main())
