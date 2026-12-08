#!/usr/bin/env bash
# Record Luanti via ffmpeg x11grab on Xvfb.
# Run this after skit_t0 marker file appears (marker = skit is ready).
set -euo pipefail
DISP="${1:-:97}"; W="${2:-720}"; H="${3:-1280}"; FPS="${4:-24}"; DUR="${5:-11}"; OUT="${6:-outputs/luanti_capture/raw.mp4}"
mkdir -p "$(dirname "$OUT")"
ffmpeg -y -f x11grab -video_size "${W}x${H}" -framerate "$FPS" \
  -probesize 10M -analyzeduration 2M \
  -i "$DISP.0" -t "$DUR" \
  -c:v libx264 -pix_fmt yuv420p -crf 20 -preset fast \
  "$OUT" 2>&1 | tail -4
echo "[capture] saved $OUT"
