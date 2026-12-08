#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS="$ROOT/.tools"
mkdir -p "$TOOLS" "$ROOT/outputs"/{audio,lipsync,subtitles,renders,final}

if ! command -v nvidia-smi >/dev/null 2>&1; then
  echo "ERROR: NVIDIA GPU was not detected. In Colab choose Runtime > Change runtime type > T4 GPU." >&2
  exit 2
fi
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader

sudo apt-get update -qq
sudo apt-get install -y -qq ffmpeg espeak-ng libsndfile1 wget xz-utils unzip libgl1 libx11-6 libxi6 libxrender1 libxkbcommon0
python -m pip install -q --upgrade pip
python -m pip install -q -r "$ROOT/requirements.txt"

BLENDER_VERSION="${BLENDER_VERSION:-4.2.5}"
BLENDER_DIR="$TOOLS/blender-$BLENDER_VERSION-linux-x64"
if [[ ! -x "$BLENDER_DIR/blender" ]]; then
  ARCHIVE="$TOOLS/blender.tar.xz"
  URL="https://download.blender.org/release/Blender4.2/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  echo "Downloading Blender $BLENDER_VERSION..."
  wget -q --show-progress -O "$ARCHIVE" "$URL"
  tar -xf "$ARCHIVE" -C "$TOOLS"
  rm -f "$ARCHIVE"
fi
ln -sfn "$BLENDER_DIR" "$TOOLS/blender"

RHUBARB_BIN=""
if [[ -x "$TOOLS/rhubarb/rhubarb" ]]; then
  RHUBARB_BIN="$TOOLS/rhubarb/rhubarb"
else
  RHUBARB_VERSION="1.13.0"
  wget -q -O "$TOOLS/rhubarb.zip" "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v${RHUBARB_VERSION}/Rhubarb-Lip-Sync-${RHUBARB_VERSION}-Linux.zip" || true
  if [[ -s "$TOOLS/rhubarb.zip" ]]; then
    rm -rf "$TOOLS/rhubarb"
    mkdir -p "$TOOLS/rhubarb"
    unzip -q "$TOOLS/rhubarb.zip" -d "$TOOLS/rhubarb"
    rm -f "$TOOLS/rhubarb.zip"
    RHUBARB_BIN="$(find "$TOOLS/rhubarb" -type f -name rhubarb -print -quit || true)"
    if [[ -n "$RHUBARB_BIN" ]]; then chmod +x "$RHUBARB_BIN"; fi
  fi
fi
RHUBARB_DIR="$(dirname "${RHUBARB_BIN:-$TOOLS/rhubarb/rhubarb}")"

cat > "$ROOT/.env.colab" <<EOF
export VOXELSTORY_ROOT="$ROOT"
export BLENDER_BIN="$TOOLS/blender/blender"
export PATH="$RHUBARB_DIR:\$PATH"
EOF

echo "Installation complete. Run: source .env.colab && python scripts/run_pipeline.py --script schemas/examples/short_vertical.json"
