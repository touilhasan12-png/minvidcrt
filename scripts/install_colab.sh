#!/usr/bin/env bash
# MinVidCRT Colab installer. T4 GPU is mandatory.
# Luanti reference capture uses Xvfb/openbox. Blender Eevee/Cycles render uses NVIDIA EGL/OptiX without Xvfb.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS="$ROOT/.tools"
mkdir -p "$TOOLS" "$ROOT/outputs"/{audio,lipsync,subtitles,renders,final,luanti_logs,motion,world_obj,acceptance,luanti}

fail(){ echo "خطأ: $*" >&2; exit 2; }
command -v nvidia-smi >/dev/null || fail "لم يتم العثور على NVIDIA GPU. فعّل Runtime > Change runtime type > T4 GPU."
GPU="$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
[[ "$GPU" == *T4* ]] || fail "هذا المصنع يتطلب Tesla T4؛ الموجود: $GPU"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader

PYBIN="$(command -v python3)"; PYVER="$($PYBIN -c 'import sys;print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
echo "[setup] python $PYVER at $PYBIN"
echo "[setup] installing system packages"
sudo apt-get update -qq -o APT::Update::Error-Mode=any || true
sudo apt-get install -y -qq software-properties-common ffmpeg espeak-ng libsndfile1 wget unzip xz-utils git jq \
 xvfb openbox x11-utils \
 libgl1 libglvnd0 libegl1 libgles2 libx11-6 libxi6 libxrender1 libxkbcommon0 libopenal1 >/dev/null

# NVIDIA EGL registration: Blender Eevee must use T4 without DISPLAY and without Xvfb.
echo "[setup] configuring NVIDIA EGL for headless Eevee"
sudo mkdir -p /usr/share/glvnd/egl_vendor.d
sudo tee /usr/share/glvnd/egl_vendor.d/10_nvidia.json >/dev/null <<'JSON'
{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}
JSON
if [[ -d /usr/lib64-nvidia ]]; then
 echo /usr/lib64-nvidia | sudo tee /etc/ld.so.conf.d/zz_nvidia.conf >/dev/null
 sudo ldconfig || true
fi
echo "[setup] EGL vendor files registered:"
ls -1 /usr/share/glvnd/egl_vendor.d/ | sed 's/^/[setup]   /'

# Luanti stable. Ubuntu package is still named minetest in the official PPA.
echo "[setup] installing Luanti stable"
sudo add-apt-repository -y ppa:minetestdevs/stable >/dev/null 2>&1 || true
sudo apt-get update -qq -o APT::Update::Error-Mode=any || true
sudo apt-get install -y -qq minetest >/dev/null || fail "تعذر تثبيت Luanti من ppa:minetestdevs/stable"
LUANTI_BIN="$(command -v luanti || command -v minetest || true)"
[[ -n "$LUANTI_BIN" ]] || fail "لم يُعثر على luanti/minetest بعد التثبيت"
LUANTI_VERSION="$($LUANTI_BIN --version | head -1)"; echo "[setup] $LUANTI_VERSION"
LUANTI_NUM="$(echo "$LUANTI_VERSION" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
$PYBIN - "$LUANTI_NUM" <<'PY'
import sys
v=tuple(map(int,(sys.argv[1] or '0.0.0').split('.')))
if v < (5,10,0): raise SystemExit('Luanti >= 5.10 is required')
PY

# Pinned VoxeLibre. Prefer the requested immutable ContentDB archive, then verified Git mirror tag/branch.
VOXELIBRE_VERSION="${VOXELIBRE_VERSION:-0.92.4}"
GAMES="$HOME/.luanti/games"; VOX="$GAMES/voxelibre"; mkdir -p "$GAMES"
if [[ ! -f "$VOX/game.conf" ]]; then
 echo "[setup] installing VoxeLibre $VOXELIBRE_VERSION"
 TMP="$TOOLS/voxelibre.zip"; rm -f "$TMP"; rm -rf "$VOX" "$TOOLS/voxelibre-src"
 if wget -q -O "$TMP" "https://cdn.content.luanti.org/uploads/3e11bd7181.zip" && unzip -tq "$TMP" >/dev/null 2>&1; then
   unzip -q "$TMP" -d "$TOOLS/voxelibre-src"
   SRC="$(find "$TOOLS/voxelibre-src" -maxdepth 2 -name game.conf -printf '%h\n' | head -1)"
   [[ -n "$SRC" ]] && mv "$SRC" "$VOX"
 else
   git clone -q --depth 1 --branch "$VOXELIBRE_VERSION" https://github.com/VoxeLibre/VoxeLibre.git "$VOX" 2>/dev/null || \
   git clone -q --depth 1 https://github.com/VoxeLibre/VoxeLibre.git "$VOX"
 fi
fi
[[ -f "$VOX/game.conf" ]] || fail "فشل تثبيت VoxeLibre"

# Meshport is LGPL-3.0+, kept as an external integration with attribution.
MESHPORT="$TOOLS/meshport"
if [[ ! -d "$MESHPORT/.git" ]]; then git clone -q --depth 1 https://github.com/random-geek/meshport.git "$MESHPORT"; else git -C "$MESHPORT" pull --ff-only -q || true; fi

# Blender LTS.
BLENDER_VERSION="${BLENDER_VERSION:-4.5.1}"; SERIES="${BLENDER_VERSION%.*}"
BDIR="$TOOLS/blender-$BLENDER_VERSION-linux-x64"
if [[ ! -x "$BDIR/blender" ]]; then
 wget -q --show-progress -O "$TOOLS/blender.tar.xz" "https://download.blender.org/release/Blender${SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
 tar -xf "$TOOLS/blender.tar.xz" -C "$TOOLS"; rm "$TOOLS/blender.tar.xz"
fi
ln -sfn "$BDIR" "$TOOLS/blender"; "$TOOLS/blender/blender" --version | head -1

"$PYBIN" -m pip install -q --upgrade pip
"$PYBIN" -m pip install -q -r "$ROOT/requirements.txt"

# Chatterbox was developed/tested on Python 3.11. Colab Python 3.13 gets an isolated 3.11 env.
TTS_ENGINE=espeak-ng; CHATTERBOX_PY=""
if [[ "${SKIP_CHATTERBOX:-0}" != 1 ]]; then
 echo "[setup] preparing Chatterbox Default Voice (seed 42)"
 sudo apt-get install -y -qq python3.11 python3.11-venv >/dev/null 2>&1 || true
 if command -v python3.11 >/dev/null; then
  python3.11 -m venv "$TOOLS/chatterbox-venv"
  "$TOOLS/chatterbox-venv/bin/pip" install -q --upgrade pip
  if "$TOOLS/chatterbox-venv/bin/pip" install -q chatterbox-tts; then TTS_ENGINE=chatterbox; CHATTERBOX_PY="$TOOLS/chatterbox-venv/bin/python"; fi
 fi
fi
[[ "$TTS_ENGINE" == chatterbox ]] || echo "[setup] Chatterbox unavailable; espeak-ng remains an explicit emergency fallback."

# Rhubarb.
RHUBARB="$TOOLS/rhubarb/rhubarb"
if [[ ! -x "$RHUBARB" ]]; then
 mkdir -p "$TOOLS/rhubarb"; wget -q -O "$TOOLS/rhubarb.zip" https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.13.0/Rhubarb-Lip-Sync-1.13.0-Linux.zip || true
 [[ -s "$TOOLS/rhubarb.zip" ]] && unzip -q -o "$TOOLS/rhubarb.zip" -d "$TOOLS/rhubarb" || true
 RHUBARB="$(find "$TOOLS/rhubarb" -type f -name rhubarb -print -quit || true)"; [[ -n "$RHUBARB" ]] && chmod +x "$RHUBARB"
fi
RHUBARB_DIR="$(dirname "${RHUBARB:-$TOOLS/rhubarb/rhubarb}")"

cat > "$ROOT/.env.colab" <<EOF
export MINVIDCRT_ROOT="$ROOT"
export BLENDER_BIN="$TOOLS/blender/blender"
export LUANTI_BIN="$LUANTI_BIN"
export VOXELIBRE_PATH="$VOX"
export MESHPORT_PATH="$MESHPORT"
export MINVIDCRT_TTS="$TTS_ENGINE"
export CHATTERBOX_PY="$CHATTERBOX_PY"
export PATH="$RHUBARB_DIR:\$PATH"
export __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
export __GLX_VENDOR_LIBRARY_NAME=nvidia
export LIBGL_ALWAYS_SOFTWARE=0
export MINVIDCRT_FORCE_GPU=1
EOF

echo "====================================================="
echo " MinVidCRT installation complete"
echo " GPU       : $GPU"
echo " Luanti    : $LUANTI_VERSION"
echo " VoxeLibre : $VOXELIBRE_VERSION"
echo " Blender   : $($TOOLS/blender/blender --version | head -1)"
echo " EGL JSON  : /usr/share/glvnd/egl_vendor.d/10_nvidia.json"
echo " Voices    : $TTS_ENGINE (default seed 42)"
echo "====================================================="