# MinVidCRT

A deterministic block-world video factory. You give any model one English JSON story. The repository does everything else: safety checks, Luanti/VoxeLibre staging, motion capture, Blender cinematic render on a Colab T4, voice, lip sync, subtitles and the final MP4.

The model never writes code and never touches the render. The repository is the director, camera operator, animator, renderer and editor, so output quality stays the same even when a weak model writes the script.

## Open in Colab

https://colab.research.google.com/github/touilhasan12-png/minvidcrt/blob/main/colab.ipynb

1. Runtime > Change runtime type > **T4 GPU** > Save
2. Run cell 1 (install), cell 2 (settings), cell 5 (render), cell 6 (view)
3. Start with `PREVIEW = True`, then set `PREVIEW = False` for the full video

T4 is mandatory. Every cell and every stage checks for it and stops with an Arabic message if it is missing.

## Pipeline

```text
any model -> English story JSON
          -> validator + normalizer (repairs weak-model output)
          -> planner (collision guard, frame-accurate timeline, generated Lua)
          -> Luanti + VoxeLibre staging in Colab (Xvfb capture, motion.jsonl, stage.obj)
          -> TTS (Chatterbox seed 42) + Rhubarb lip sync + SRT
          -> Blender on the T4: Eevee Next through NVIDIA EGL, Cycles + OptiX fallback
          -> FFmpeg mix and subtitles
          -> outputs/final/final_video.mp4
```

The model only writes the story. The repository decides framing, lighting, timing, motion, render settings and output.

## Where to change the video size

Highest priority first:

1. **Colab cell 2** (or CLI flags): `ORIENTATION`, `WIDTH`, `HEIGHT`, `FPS`
2. **Story JSON** `meta.format`
3. **`config.yaml`** `video:` section (default for everything)

| Use | Width | Height | Orientation |
|---|---:|---:|---|
| YouTube landscape | 1920 | 1080 | horizontal |
| TikTok, Shorts, Reels | 1080 | 1920 | vertical |
| Square | 1080 | 1080 | square |
| Fast test | 720 | 1280 | vertical |

## Render profiles (T4)

Set `PROFILE` in Colab cell 2, `--profile` on the CLI, or `quality.profile` in `config.yaml`.

| Profile | Engine | Samples | Use |
|---|---|---:|---|
| eevee_cinematic (default) | Eevee Next through NVIDIA EGL | 64 | fastest good-looking render on T4 |
| eevee_fast | Eevee Next through NVIDIA EGL | 32 | quick previews |
| cycles_optix | Cycles + OptiX, GPU OIDN | 64 | automatic fallback, indirect light |
| cycles_quality | Cycles + OptiX | 128 | slow reference quality |

### How GPU use is enforced

- `install_colab.sh` writes `/usr/share/glvnd/egl_vendor.d/10_nvidia.json` pointing at `libEGL_nvidia.so.0`, and prints the directory so you can confirm it.
- No xvfb is used for Blender. Eevee reaches the T4 through NVIDIA EGL directly.
- The pipeline reads the Blender log live. If it sees `llvmpipe`, `Mesa`, `swrast` or `EGL_BAD_MATCH`, or if any frame after the first takes more than 5 seconds, it kills the render and retries on `cycles_optix`.
- Cycles enables OptiX, OpenImageDenoise and `denoising_use_gpu = True`, and fails loudly if the T4 is not exposed to Blender.
- The first Eevee frame is slow once (shader compilation). Later frames are the real measurement.

Xvfb and openbox are installed, but only for the Luanti staging capture, never for Blender.

## Commands

```bash
# short preview on Colab T4
python scripts/run_pipeline.py --script schemas/examples/tnt_chicken_vertical.json --preview --preview-seconds 6

# full video, landscape
python scripts/run_pipeline.py --script input/story.json --orientation horizontal --width 1920 --height 1080

# skip the Luanti stage and render the procedural fallback only
python scripts/run_pipeline.py --script input/story.json --skip-luanti
```

## Giving the script to a model

Give the model `prompts/model_contract.md`. It returns JSON only. The normalizer then fills missing cameras, clamps durations, caps explosion power at 2.5, separates actors so nothing overlaps, splits long lines and rewrites trademark terms.

## Voices

Chatterbox is the primary engine with the default voice and seed 42. Extra characters get their own deterministic seed and small speed/pitch offsets, defined in `assets/voices/voice_profiles.json`. Chatterbox needs Python 3.11, so the installer builds an isolated 3.11 virtual environment for it on Colab. If that fails, espeak-ng is an explicit emergency fallback so the pipeline still finishes.

## Branding and assets

No Mojang or Minecraft assets are shipped in this repository. Staging uses Luanti with VoxeLibre, and the cinematic render uses original procedural geometry. Describe the output as block-world or voxel cinematic, not official Minecraft content.

## License

MIT for repository code. Luanti, VoxeLibre, Meshport (LGPL-3.0+), Blender, FFmpeg, Chatterbox and Rhubarb keep their own licenses.
