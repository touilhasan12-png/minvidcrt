#!/usr/bin/env bash
# Luanti/VoxeLibre reference staging. Final render is Blender EGL/OptiX.
set -euo pipefail
SKIT="${1:?skit JSON required}"; OUTDIR="${2:?output dir required}"
W="${3:-720}"; H="${4:-1280}"; FPS="${5:-24}"; DURATION="${6:-10.9}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT/.env.colab"
GPU="$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
[[ "$GPU" == *T4* ]] || { echo "خطأ: يجب تفعيل Tesla T4" >&2; exit 2; }
LUANTI_BIN="${LUANTI_BIN:-$(command -v luanti || command -v minetest)}"
WORLD="$OUTDIR/world"; CAP="$OUTDIR/capture"; mkdir -p "$WORLD/worldmods" "$CAP"
cat > "$WORLD/world.mt" <<EOF
gameid = voxelibre
backend = sqlite3
creative_mode = true
enable_damage = false
server_announce = false
load_mod_minvid_skit = true
load_mod_minvid_meshport = true
EOF
cat > "$WORLD/map_meta.txt" <<'EOF'
[world_params]
mg_name = singlenode
seed = 42
water_level = -31000
chunksize = 5
[end_of_params]
EOF
ln -sfn "$ROOT/luanti/mods/minvid_skit" "$WORLD/worldmods/minvid_skit"
ln -sfn "$ROOT/luanti/mods/minvid_meshport" "$WORLD/worldmods/minvid_meshport"
rm -f "$WORLD/minvid_motion.jsonl" "$WORLD/skit_t0"
DISP=:99
Xvfb "$DISP" -screen 0 "${W}x${H}x24" -nolisten tcp >"$OUTDIR/xvfb.log" 2>&1 & XVFB_PID=$!
trap 'kill ${FF_PID:-0} ${LUANTI_PID:-0} ${XVFB_PID:-0} 2>/dev/null || true' EXIT
sleep 1
DISPLAY="$DISP" openbox >"$OUTDIR/openbox.log" 2>&1 &
env DISPLAY="$DISP" "$LUANTI_BIN" --go --gameid voxelibre --world "$WORLD" --name Cam --config /dev/null >"$OUTDIR/luanti.log" 2>&1 & LUANTI_PID=$!
for _ in $(seq 1 300); do [[ -f "$WORLD/skit_t0" ]] && break; kill -0 "$LUANTI_PID" 2>/dev/null || break; sleep .1; done
[[ -f "$WORLD/skit_t0" ]] || { tail -100 "$OUTDIR/luanti.log"; echo "[luanti] marker skit_t0 not created" >&2; exit 3; }
ffmpeg -hide_banner -loglevel warning -y -f x11grab -video_size "${W}x${H}" -framerate "$FPS" -i "$DISP" -t "$DURATION" -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p "$CAP/reference.mp4" >"$OUTDIR/ffmpeg.log" 2>&1 & FF_PID=$!
wait "$FF_PID"; wait "$LUANTI_PID" || true
cp "$WORLD/minvid_motion.jsonl" "$OUTDIR/motion.jsonl"
cp "$WORLD/minvid_camera.json" "$OUTDIR/camera.json" 2>/dev/null || echo '{}' > "$OUTDIR/camera.json"
cp "$WORLD/minvid_mesh/stage.obj" "$OUTDIR/stage.obj"
cp "$WORLD/minvid_mesh/stage.mtl" "$OUTDIR/stage.mtl" 2>/dev/null || true
echo "[luanti] reference=$CAP/reference.mp4 motion_rows=$(wc -l < "$OUTDIR/motion.jsonl") stage=$OUTDIR/stage.obj"
