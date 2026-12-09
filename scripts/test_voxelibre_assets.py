#!/usr/bin/env python3
"""Acceptance gate: import real VoxeLibre actors in Blender and render stills.

Run this BEFORE the pipeline. It proves four things:
  1. io_scene_b3d loads inside headless Blender 4.x
  2. the villager and chicken B3D meshes import with UVs
  3. the real VoxeLibre PNG textures are bound (no purple)
  4. Eevee renders on the T4 through NVIDIA EGL (no llvmpipe, no Mesa)
"""
import os, pathlib, shutil, subprocess, sys, re, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/model_test"
EGL = pathlib.Path("/usr/share/glvnd/egl_vendor.d/10_nvidia.json")
SOFT = ("llvmpipe", "swrast", "softpipe", "mesa", "egl_bad_match", "egl error")


def blender_bin():
    for cand in (os.getenv("BLENDER_BIN"), str(ROOT / ".tools/blender/blender"), shutil.which("blender")):
        if cand and pathlib.Path(cand).exists():
            return str(pathlib.Path(cand).resolve())
    raise SystemExit("Blender missing; run scripts/install_colab.sh first")


def main():
    if not shutil.which("nvidia-smi"):
        raise SystemExit("فعّل GPU من نوع T4 قبل تشغيل هذه الخلية.")
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], text=True).strip()
    if "T4" not in gpu.upper():
        raise SystemExit(f"Tesla T4 إجباري؛ الموجود: {gpu}")
    print("[gpu]", gpu)
    if not EGL.exists():
        raise SystemExit("10_nvidia.json مفقود؛ أعد تشغيل خلية التثبيت.")
    OUT.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["__EGL_VENDOR_LIBRARY_FILENAMES"] = str(EGL)
    env["__GLX_VENDOR_LIBRARY_NAME"] = "nvidia"
    env["LIBGL_ALWAYS_SOFTWARE"] = "0"
    env.pop("DISPLAY", None)
    cmd = [blender_bin(), "-b", "--factory-startup", "--python-exit-code", "1",
           "-P", str(ROOT / "blender/model_test.py"), "--", "--out", str(OUT)]
    start = time.time()
    proc = subprocess.run(cmd, cwd=ROOT, env=env, text=True, capture_output=True)
    log = (proc.stdout or "") + (proc.stderr or "")
    (OUT / "import_log.txt").write_text(log, encoding="utf-8")
    print(log[-4000:])
    soft = [m for m in SOFT if m in log.lower()]
    print(f"[test] elapsed={time.time()-start:.1f}s exit={proc.returncode}")
    if soft:
        print(f"[FAIL] software rendering markers found: {soft}")
        return 2
    if proc.returncode:
        print("[FAIL] Blender exited non-zero; see outputs/model_test/import_log.txt")
        return proc.returncode
    missing = [n for n in ("villager.png", "chicken.png", "import_report.json") if not (OUT / n).exists()]
    if missing:
        print(f"[FAIL] missing outputs: {missing}")
        return 3
    print("[PASS] real VoxeLibre actors imported and rendered on the T4")
    print("       outputs/model_test/villager.png")
    print("       outputs/model_test/chicken.png")
    print("       outputs/model_test/import_report.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
