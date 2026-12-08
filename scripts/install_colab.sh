#!/usr/bin/env bash
# Installs everything MinVidCRT / VoxelStory Engine needs inside Google Colab.
# Safe to re-run. Optional components never abort the install.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS="$ROOT/.tools"
mkdir -p "$TOOLS" "$ROOT/outputs"/{audio,lipsync,subtitles,renders,final}

ALLOW_CPU="${ALLOW_CPU:-0}"
if ! command -v nvidia-smi >/dev/null 2>&1; then
  if [[ "$ALLOW_CPU" != "1" ]]; then
    echo "ERROR: NVIDIA GPU was not detected. In Colab choose Runtime > Change runtime type > T4 GPU." >&2
    exit 2
  fi
  echo "WARNING: no GPU detected, continuing because ALLOW_CPU=1"
else
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
fi

PYBIN="$(command -v python3 || command -v python)"
PYVER="$($PYBIN -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
echo "[setup] python $PYVER at $PYBIN"

echo "[setup] installing system packages"
sudo apt-get update -qq -o APT::Update::Error-Mode=any >/dev/null 2>&1 || sudo apt-get update -qq || true
sudo apt-get install -y -qq ffmpeg espeak-ng libsndfile1 wget xz-utils unzip \
  libgl1 libglvnd0 libegl1 libgles2 libx11-6 libxi6 libxrender1 libxkbcommon0 >/dev/null

# ---------------------------------------------------------------------------
# NVIDIA EGL for headless Eevee on the T4 (NO xvfb).
# The NVIDIA EGL library ships with the Colab driver but is usually NOT
# registered with the EGL loader, so Blender falls back to llvmpipe (CPU).
# Registering 10_nvidia.json makes Eevee render on the T4 (~0.55 s/frame).
# ---------------------------------------------------------------------------
echo "[setup] configuring NVIDIA EGL for headless Eevee"
sudo mkdir -p /usr/share/glvnd/egl_vendor.d
sudo tee /usr/share/glvnd/egl_vendor.d/10_nvidia.json >/dev/null <<'JSON'
{
    "file_format_version" : "1.0.0",
    "ICD" : {
        "library_path" : "libEGL_nvidia.so.0"
    }
}
JSON
if ! ldconfig -p | grep -q 'libEGL_nvidia.so.0'; then
  echo "[setup] NOTE: libEGL_nvidia.so.0 not in ldconfig cache; it usually lives in /usr/lib64-nvidia."
  if [[ -d /usr/lib64-nvidia ]]; then
    echo "/usr/lib64-nvidia" | sudo tee /etc/ld.so.conf.d/zz_nvidia.conf >/dev/null
    sudo ldconfig || true
  fi
fi
echo "[setup] EGL vendor files registered:"
ls -1 /usr/share/glvnd/egl_vendor.d/ | sed 's/^/[setup]   /'

echo "[setup] installing core python packages"
"$PYBIN" -m pip install -q --upgrade pip
if ! "$PYBIN" -m pip install -q -r "$ROOT/requirements.txt"; then
  echo "ERROR: core python dependencies failed to install." >&2
  exit 3
fi

# Optional: Kokoro neural TTS. Never fatal: espeak-ng is the guaranteed fallback.
SKIP_TTS="${SKIP_TTS:-0}"
TTS_ENGINE="espeak-ng"
if [[ "$SKIP_TTS" == "1" ]]; then
  echo "[setup] SKIP_TTS=1, using espeak-ng voices"
else
  echo "[setup] trying optional Kokoro neural voices (python $PYVER)"
  if "$PYBIN" -m pip install -q -r "$ROOT/requirements-tts.txt" 2>/dev/null; then
    if "$PYBIN" -c "import kokoro" >/dev/null 2>&1; then
      TTS_ENGINE="kokoro"
      echo "[setup] Kokoro installed"
    fi
  fi
  if [[ "$TTS_ENGINE" != "kokoro" ]]; then
    echo "[setup] Kokoro is not available for python $PYVER. Falling back to espeak-ng voices."
    echo "[setup] The pipeline still produces a complete video with dialogue audio."
  fi
fi

# ---------------------------------------------------------------------------
# Blender 4.5.x LTS (current LTS, supported 2 years). Newer than 4.2.5 and
# stable; keeps the BLENDER_EEVEE_NEXT engine name used by the pipeline.
# Override with BLENDER_VERSION=5.3.0 if you want the newest stable series.
# ---------------------------------------------------------------------------
BLENDER_VERSION="${BLENDER_VERSION:-4.5.1}"
BLENDER_SERIES="$(echo "$BLENDER_VERSION" | cut -d. -f1,2)"
BLENDER_DIR="$TOOLS/blender-$BLENDER_VERSION-linux-x64"
if [[ ! -x "$BLENDER_DIR/blender" ]]; then
  ARCHIVE="$TOOLS/blender.tar.xz"
  URL="https://download.blender.org/release/Blender${BLENDER_SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  echo "[setup] downloading Blender $BLENDER_VERSION"
  if ! wget -q --show-progress -O "$ARCHIVE" "$URL"; then
    echo "ERROR: could not download Blender from $URL" >&2
    exit 4
  fi
  tar -xf "$ARCHIVE" -C "$TOOLS"
  rm -f "$ARCHIVE"
fi
ln -sfn "$BLENDER_DIR" "$TOOLS/blender"
"$TOOLS/blender/blender" --version | head -n 1
# Report the Eevee engine name this build exposes (for the record).
"$TOOLS/blender/blender" -b --factory-startup --python-expr \
  "import bpy;print('[setup] Blender version tuple:',bpy.app.version);print('[setup] Eevee engine name:', 'BLENDER_EEVEE' if bpy.app.version>=(5,0,0) else 'BLENDER_EEVEE_NEXT')" \
  2>/dev/null | grep '\[setup\]' || true

# Optional: Rhubarb Lip Sync. Falls back to the built-in amplitude analyser.
RHUBARB_BIN=""
if [[ -x "$TOOLS/rhubarb/rhubarb" ]]; then
  RHUBARB_BIN="$TOOLS/rhubarb/rhubarb"
else
  RHUBARB_BIN="$(find "$TOOLS/rhubarb" -type f -name rhubarb -print -quit 2>/dev/null || true)"
fi
if [[ -z "$RHUBARB_BIN" ]]; then
  RHUBARB_VERSION="${RHUBARB_VERSION:-1.13.0}"
  echo "[setup] downloading Rhubarb Lip Sync $RHUBARB_VERSION"
  wget -q -O "$TOOLS/rhubarb.zip" "https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v${RHUBARB_VERSION}/Rhubarb-Lip-Sync-${RHUBARB_VERSION}-Linux.zip" || true
  if [[ -s "$TOOLS/rhubarb.zip" ]]; then
    rm -rf "$TOOLS/rhubarb"; mkdir -p "$TOOLS/rhubarb"
    unzip -q -o "$TOOLS/rhubarb.zip" -d "$TOOLS/rhubarb" || true
    rm -f "$TOOLS/rhubarb.zip"
    RHUBARB_BIN="$(find "$TOOLS/rhubarb" -type f -name rhubarb -print -quit || true)"
    [[ -n "$RHUBARB_BIN" ]] && chmod +x "$RHUBARB_BIN"
  fi
fi
if [[ -n "$RHUBARB_BIN" ]]; then
  RHUBARB_DIR="$(dirname "$RHUBARB_BIN")"
  echo "[setup] Rhubarb ready"
else
  RHUBARB_DIR="$TOOLS/rhubarb"
  echo "[setup] Rhubarb unavailable, using the built-in amplitude lip sync"
fi

cat > "$ROOT/.env.colab" <<EOF
export VOXELSTORY_ROOT="$ROOT"
export BLENDER_BIN="$TOOLS/blender/blender"
export VOXELSTORY_TTS="$TTS_ENGINE"
export PATH="$RHUBARB_DIR:\$PATH"
export __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
export __GLX_VENDOR_LIBRARY_NAME="nvidia"
export LIBGL_ALWAYS_SOFTWARE="0"
export VOXELSTORY_FORCE_GPU="1"
EOF

echo
echo "====================================================="
echo " Installation complete"
echo " GPU      : $(command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi --query-gpu=name --format=csv,noheader | head -n1 || echo 'none')"
echo " Blender  : $("$TOOLS/blender/blender" --version | head -n1)"
echo " EGL JSON : /usr/share/glvnd/egl_vendor.d/10_nvidia.json"
echo " Voices   : $TTS_ENGINE"
echo " Lip sync : $([[ -n \"$RHUBARB_BIN\" ]] && echo rhubarb || echo builtin)"
echo "====================================================="
echo "Next: source .env.colab && python scripts/run_pipeline.py --script schemas/examples/short_vertical.json"
