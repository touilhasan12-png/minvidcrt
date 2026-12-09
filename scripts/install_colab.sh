#!/usr/bin/env bash
# MinVidCRT Colab installer. T4 GPU is mandatory.
# Luanti reference capture uses Xvfb/openbox. Blender Eevee/Cycles render uses NVIDIA EGL/OptiX without Xvfb.
# NOTE: no `pipefail` and no `| head -1`: closing a pipe early killed the producer with SIGPIPE (exit 141).
set -eu
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS="$ROOT/.tools"
mkdir -p "$TOOLS" "$ROOT/outputs"/{audio,lipsync,subtitles,renders,final,luanti_logs,motion,world_obj,acceptance,luanti,model_test}

fail(){ echo "خطأ: $*" >&2; exit 2; }
first(){ sed -n 1p; }   # reads all input, never closes the pipe early

command -v nvidia-smi >/dev/null || fail "لم يتم العثور على NVIDIA GPU. فعّل Runtime > Change runtime type > T4 GPU."
GPU="$(nvidia-smi --query-gpu=name --format=csv,noheader | first)"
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
 sudo ldconfig >/dev/null 2>&1 || true
fi
echo "[setup] EGL vendor files registered:"
for f in /usr/share/glvnd/egl_vendor.d/*; do echo "[setup]   $(basename "$f")"; done

# Luanti stable. Ubuntu package is still named minetest in the official PPA.
echo "[setup] installing Luanti stable"
sudo add-apt-repository -y ppa:minetestdevs/stable >/dev/null 2>&1 || true
sudo apt-get update -qq -o APT::Update::Error-Mode=any || true
sudo apt-get install -y -qq minetest >/dev/null || fail "تعذر تثبيت Luanti من ppa:minetestdevs/stable"
LUANTI_BIN="$(command -v luanti || command -v minetest || true)"
[[ -n "$LUANTI_BIN" ]] || fail "لم يُعثر على luanti/minetest بعد التثبيت"
LUANTI_VERSION="$($LUANTI_BIN --version 2>&1 | first || true)"; echo "[setup] $LUANTI_VERSION"
LUANTI_NUM="$(echo "$LUANTI_VERSION" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | first || true)"
$PYBIN - "${LUANTI_NUM:-0.0.0}" <<'PY'
import sys
v=tuple(map(int,(sys.argv[1] or '0.0.0').split('.')))
if v < (5,10,0): raise SystemExit('Luanti >= 5.10 is required (found %s)' % sys.argv[1])
PY

# Pinned VoxeLibre. Prefer the requested ContentDB archive, then the GitHub mirror.
VOXELIBRE_VERSION="${VOXELIBRE_VERSION:-0.92.4}"
GAMES="$HOME/.luanti/games"; VOX="$GAMES/voxelibre"; mkdir -p "$GAMES"
if [[ ! -f "$VOX/game.conf" ]]; then
 echo "[setup] installing VoxeLibre $VOXELIBRE_VERSION"
 TMP="$TOOLS/voxelibre.zip"; rm -f "$TMP"; rm -rf "$VOX" "$TOOLS/voxelibre-src"
 if wget -q -O "$TMP" "https://cdn.content.luanti.org/uploads/3e11bd7181.zip" && unzip -tq "$TMP" >/dev/null 2>&1; then
   unzip -q "$TMP" -d "$TOOLS/voxelibre-src"
   SRC="$(find "$TOOLS/voxelibre-src" -maxdepth 3 -name game.conf -printf '%h\n' | first || true)"
   if [[ -n "$SRC" ]]; then mv "$SRC" "$VOX"; fi
 fi
 if [[ ! -f "$VOX/game.conf" ]]; then
   rm -rf "$VOX"
   git clone -q --depth 1 --branch "$VOXELIBRE_VERSION" https://github.com/VoxeLibre/VoxeLibre.git "$VOX" 2>/dev/null || \
   git clone -q --depth 1 https://github.com/VoxeLibre/VoxeLibre.git "$VOX"
 fi
fi
[[ -f "$VOX/game.conf" ]] || fail "فشل تثبيت VoxeLibre"

# Verify the exact mob assets the Blender stage imports.
VL_MODELS="$VOX/mods/ENTITIES/mobs_mc/models"
for m in mobs_mc_villager.b3d mobs_mc_chicken.b3d; do
  found="$(find "$VOX" -name "$m" -print | first || true)"
  [[ -n "$found" ]] || fail "نموذج VoxeLibre مفقود: $m"
  echo "[setup] VoxeLibre model: $m"
done
for t in mobs_mc_villager_farmer.png mobs_mc_chicken.png; do
  found="$(find "$VOX" -name "$t" -print | first || true)"
  [[ -n "$found" ]] || echo "[setup] WARNING: texture not found: $t"
done

# io_scene_b3d (GPL-2.0, GreenXenith fork: supports Blender 2.8x-4.x).
# Cloned as an external integration and loaded programmatically; no GUI install.
ADDONS="$TOOLS/blender-addons"; mkdir -p "$ADDONS"
if [[ ! -d "$ADDONS/io_scene_b3d/.git" ]]; then
  rm -rf "$ADDONS/io_scene_b3d"
  git clone -q --depth 1 https://github.com/GreenXenith/io_scene_b3d.git "$ADDONS/io_scene_b3d" || fail "تعذر تحميل io_scene_b3d"
else
  git -C "$ADDONS/io_scene_b3d" pull --ff-only -q || true
fi
[[ -f "$ADDONS/io_scene_b3d/import_b3d.py" ]] || fail "io_scene_b3d غير مكتمل"
echo "[setup] io_scene_b3d ready (GPL-2.0, GreenXenith)"

# Meshport is LGPL-3.0+, kept as an external integration with attribution.
MESHPORT="$TOOLS/meshport"
if [[ ! -d "$MESHPORT/.git" ]]; then git clone -q --depth 1 https://github.com/random-geek/meshport.git "$MESHPORT" || echo "[setup] meshport clone failed (optional)"; else git -C "$MESHPORT" pull --ff-only -q || true; fi

# Blender version: 4.2.3 is the proven Colab/T4/EGL baseline from the user's test.
BLENDER_VERSION="${BLENDER_VERSION:-4.2.3}"; SERIES="${BLENDER_VERSION%.*}"
BDIR="$TOOLS/blender-$BLENDER_VERSION-linux-x64"
if [[ ! -x "$BDIR/blender" ]]; then
 echo "[setup] downloading Blender $BLENDER_VERSION"
 wget -q -O "$TOOLS/blender.tar.xz" "https://download.blender.org/release/Blender${SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
 tar -xf "$TOOLS/blender.tar.xz" -C "$TOOLS"; rm -f "$TOOLS/blender.tar.xz"
fi
ln -sfn "$BDIR" "$TOOLS/blender"
BLENDER_LINE="$("$TOOLS/blender/blender" --version 2>/dev/null | first || true)"; echo "[setup] $BLENDER_LINE"

"$PYBIN" -m pip install -q --upgrade pip
"$PYBIN" -m pip install -q -r "$ROOT/requirements.txt"

# Chatterbox was developed/tested on Python 3.11. Colab Python 3.13 gets an isolated 3.11 env.
TTS_ENGINE=espeak-ng; CHATTERBOX_PY=""
if [[ "${SKIP_CHATTERBOX:-0}" != 1 ]]; then
 echo "[setup] preparing Chatterbox Default Voice (seed 42)"
 sudo apt-get install -y -qq python3.11 python3.11-venv >/dev/null 2>&1 || true
 if command -v python3.11 >/dev/null; then
  python3.11 -m venv "$TOOLS/chatterbox-venv" || true
  if [[ -x "$TOOLS/chatterbox-venv/bin/pip" ]]; then
   "$TOOLS/chatterbox-venv/bin/pip" install -q --upgrade pip || true
   if "$TOOLS/chatterbox-venv/bin/pip" install -q chatterbox-tts; then TTS_ENGINE=chatterbox; CHATTERBOX_PY="$TOOLS/chatterbox-venv/bin/python"; fi
  fi
 fi
fi
[[ "$TTS_ENGINE" == chatterbox ]] || echo "[setup] Chatterbox unavailable; espeak-ng remains an explicit emergency fallback."

# Rhubarb.
RHUBARB="$TOOLS/rhubarb/rhubarb"
if [[ ! -x "$RHUBARB" ]]; then
 mkdir -p "$TOOLS/rhubarb"; wget -q -O "$TOOLS/rhubarb.zip" https://github.com/DanielSWolf/rhubarb-lip-sync/releases/download/v1.13.0/Rhubarb-Lip-Sync-1.13.0-Linux.zip || true
 if [[ -s "$TOOLS/rhubarb.zip" ]]; then unzip -q -o "$TOOLS/rhubarb.zip" -d "$TOOLS/rhubarb" || true; fi
 RHUBARB="$(find "$TOOLS/rhubarb" -type f -name rhubarb -print | first || true)"
 if [[ -n "$RHUBARB" ]]; then chmod +x "$RHUBARB"; fi
fi
RHUBARB_DIR="$(dirname "${RHUBARB:-$TOOLS/rhubarb/rhubarb}")"
echo "[setup] Rhubarb: ${RHUBARB:-missing}"

cat > "$ROOT/.env.colab" <<EOF
export MINVIDCRT_ROOT="$ROOT"
export BLENDER_BIN="$TOOLS/blender/blender"
export LUANTI_BIN="$LUANTI_BIN"
export VOXELIBRE_PATH="$VOX"
export MESHPORT_PATH="$MESHPORT"
export B3D_ADDON_PATH="$ADDONS"
export MINVIDCRT_TTS="$TTS_ENGINE"
export CHATTERBOX_PY="$CHATTERBOX_PY"
export PATH="$RHUBARB_DIR:\$PATH"
export __EGL_VENDOR_LIBRARY_FILENAMES="/usr/share/glvnd/egl_vendor.d/10_nvidia.json"
export __GLX_VENDOR_LIBRARY_NAME=nvidia
export LIBGL_ALWAYS_SOFTWARE=0
export MINVIDCRT_FORCE_GPU=1
export MINVIDCRT_STRICT_VOXELIBRE=1
EOF

echo "====================================================="
echo " MinVidCRT installation complete"
echo " GPU       : $GPU"
echo " Luanti    : $LUANTI_VERSION"
echo " VoxeLibre : $VOXELIBRE_VERSION"
echo " Blender   : $BLENDER_LINE"
echo " B3D addon : io_scene_b3d (GreenXenith, GPL-2.0)"
echo " EGL JSON  : /usr/share/glvnd/egl_vendor.d/10_nvidia.json"
echo " Voices    : $TTS_ENGINE (default seed 42)"
echo "====================================================="
