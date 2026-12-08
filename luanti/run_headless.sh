#!/usr/bin/env bash
# Run Luanti + VoxeLibre headlessly on Colab T4 via Xvfb for ffmpeg capture.
# Then export stage.obj and motion.jsonl.
# No DISPLAY means we MUST use Xvfb here (unlike Blender Eevee which uses EGL).
set -euo pipefail

script "${1:-}"  # allow being sourced; real entry is below
: <<'ARGS_DOCS'
Usage:  bash luanti/run_headless.sh <skit.json> <output_dir> [<width>] [<height>] [<fps>] [<duration_seconds>]
ARGS_DOCS

SKIT="${1:?skit JSON required}"; OUTDIR="${2:?output dir required}"
W="${3:-720}"; H="${4:-1280}"; FPS="${5:-24}"; DURATION="${6:-11}"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.."; pwd)"
source "$ROOT/.env.colab" 2>/dev/null || true

LUANTI_BIN="${LUANTI_BIN:-$(command -v luanti || command -v minetest)}"
VOXELIBRE_PATH="${VOXELIBRE_PATH:-$HOME/.luanti/games/voxelibre}"
MESHPORT_PATH="${MESHPORT_PATH:-$ROOT/.tools/meshport}"
SKIT_MOD="$ROOT/luanti/mods/minvid_skit"
MESHPORT_MOD="$ROOT/luanti/mods/minvid_meshport"

command -v nvidia-smi >/dev/null || { echo "خطأ: T4 GPU غير موجود"; exit 2; }
sudo apt-get install -y -qq xvfb openbox >/dev/null 2>&1 || true

WORLD="$OUTDIR/world"; mkdir -p "$WORLD" "$OUTDIR/capture"

# Map meta: required by Luanti; must end with [end_of_params]
mkdir -p "$WORLD"; cat > "$WORLD/map_meta.txt" <<EOF
[world_params]
gameid = voxelibre
backend = sqlite3
[end_of_params]
EOF

# World config: include our mods
mkdir -p "$WORLD/worldmods"
ln -sfn "$SKIT_MOD" "$WORLD/worldmods/minvid_skit"
ln -sfn "$MESHPORT_MOD" "$WORLD/worldmods/minvid_meshport"
# If system Meshport exists, also link it for richer OBJ export
[[ -d "$MESHPORT_PATH" ]] && ln -sfn "$MESHPORT_PATH" "$WORLD/worldmods/meshport_system" || true

DISP=:97
sudo Xvfb $DISP -screen 0 "${W}x${H}x24" &
XVFB_PID=$!
sleep 1.2

SAFE_D=$(python3 -c "d=float('$DURATION'); print(int(d)+3)")

timeout "${SAFE_D}" env DISPLAY=$DISP \
  "$LUANTI_BIN" --go \
    --gameid voxelibre \
    --worldpath "$WORLD" \
    --worldname skit \
    --config /dev/null \
  2>&1 | tee "$OUTDIR/luanti.log" || true

# Motion log and camera
cp "$WORLD/minvid_motion.jsonl" "$OUTDIR/motion.jsonl" 2>/dev/null || echo "[]" > "$OUTDIR/motion.jsonl"
cp "$WORLD/minvid_camera.json" "$OUTDIR/camera.json" 2>/dev/null || echo "{}" > "$OUTDIR/camera.json"
cp "$WORLD/minvid_mesh/stage.obj" "$OUTDIR/stage.obj" 2>/dev/null || true
cp "$WORLD/minvid_mesh/stage.mtl" "$OUTDIR/stage.mtl" 2>/dev/null || true

kill $XVFB_PID 2>/dev/null || true
echo "[luanti] done. motion=$(wc -l < $OUTDIR/motion.jsonl) frames"
