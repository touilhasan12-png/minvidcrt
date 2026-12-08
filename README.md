# VoxelStory Engine (minvidcrt)

A deterministic voxel cinematic video generator for Google Colab GPU rendering. It accepts a strict English JSON story script, validates and repairs it, builds a procedural blocky world in Blender, renders on the T4 GPU, and exports a final MP4 with voice and subtitles.

The language model only writes the story JSON. This repository is the director, animator, camera operator, renderer and editor, so output quality stays the same even when a weak model writes the script.

## Open in Colab

https://colab.research.google.com/github/touilhasan12-png/minvidcrt/blob/main/colab.ipynb

1. Runtime > Change runtime type > **T4 GPU**
2. Run cells in order
3. Run with `PREVIEW = True` first (3 seconds), then `PREVIEW = False` for the full video

## Important: Colab render engine

Colab is headless. **Cycles + OptiX** is the default because it talks to the NVIDIA T4 through CUDA/OptiX directly.

Eevee Next is kept for local machines with a real GPU display/OpenGL context. On Colab it can show an `EGL_BAD_MATCH` warning and silently fall back to CPU software rendering, which is extremely slow. The pipeline now blocks headless Eevee unless `--allow-headless-eevee` is explicitly passed.

## Pipeline

```text
any model -> English story JSON
          -> validator + normalizer (repairs weak-model output)
          -> planner (frame-accurate timeline)
          -> TTS + lip sync + SRT
          -> Blender Cycles + OptiX on T4
          -> FFmpeg mix and subtitles
          -> outputs/final/final_video.mp4
```

## Where to change the video size

Highest priority first:

1. **Colab cell 2** (or CLI): `ORIENTATION`, `WIDTH`, `HEIGHT`, `FPS`
2. **Story JSON** `meta.format`
3. **`config.yaml`** `video:` section (default for everything)

| Use | Width | Height | Orientation |
|---|---:|---:|---|
| YouTube landscape | 1920 | 1080 | horizontal |
| TikTok, Shorts, Reels | 1080 | 1920 | vertical |
| Square | 1080 | 1080 | square |

## Speed profiles (T4)

Set `PROFILE` in Colab cell 2, `--profile` on the CLI, or `quality.profile` in `config.yaml`.

| Profile | Engine | Samples | Use |
|---|---|---:|---|
| cycles_optix (default) | Cycles + OptiX denoiser | 40 | Colab T4 final videos |
| cycles_quality | Cycles + OptiX | 96 | slow reference |
| eevee_fast | Eevee Next | 32 | local machine with display only |
| eevee_cinematic | Eevee Next | 64 | local machine with display only |

Speed optimizations applied:

- the whole voxel world is one mesh with hidden faces removed (instead of thousands of cube objects)
- persistent data: scene is built once, not every frame
- OptiX backend and GPU denoiser on T4 for Cycles
- tile size 2048, light tree off, 2-3 bounces, motion blur off
- headless Eevee is blocked by default because it can run on CPU in Colab

Details: `docs/PERFORMANCE.md`.

## Commands

```bash
# 3-second preview on Colab T4
python scripts/run_pipeline.py --script input_story.json --preview --profile cycles_optix

# full video, landscape
python scripts/run_pipeline.py --script input_story.json --profile cycles_optix --orientation horizontal --width 1920 --height 1080

# slower reference quality
python scripts/run_pipeline.py --script input_story.json --profile cycles_quality
```

## Giving the script to a model

Paste `prompts/story_generator.txt` as the system prompt of any model. It returns JSON only; the engine does the rest. The normalizer fills missing cameras, snaps colours to the palette, clamps durations, splits long lines and rewrites trademark terms.

## Branding and assets

No Mojang or Minecraft assets are shipped. Everything is original procedural voxel geometry. Describe output as voxel cinematic or blocky adventure, not official Minecraft content.

## License

MIT for repository code. Blender, FFmpeg, Kokoro, Rhubarb, MiEx, Mineways and MCprep keep their own licenses.
