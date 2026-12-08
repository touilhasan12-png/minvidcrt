# VoxelStory Engine (minvidcrt)

A deterministic voxel cinematic video generator for Google Colab GPU rendering. It accepts a strict English JSON story script, validates and repairs it, builds a procedural blocky world in Blender, renders on GPU, and exports a final MP4 with voice and subtitles.

The language model only writes the story JSON. This repository is the director, animator, camera operator, renderer and editor. That is why the output quality stays the same even when a weak model writes the script.

## Pipeline

```text
any model  ->  English story JSON
           ->  validator (repairs fences, trailing commas, smart quotes)
           ->  normalizer (fills gaps, picks cameras, clamps durations, strips trademarks)
           ->  planner (frame-accurate timeline)
           ->  TTS + lip sync + SRT
           ->  Blender Cycles GPU render
           ->  FFmpeg mix and subtitle burn
           ->  outputs/final/final_video.mp4
```

## Quick start in Colab

Set **Runtime > Change runtime type > T4 GPU** first.

```python
!git clone https://github.com/touilhasan12-png/minvidcrt.git
%cd minvidcrt
!bash scripts/install_colab.sh
```

```python
!source .env.colab && python scripts/run_pipeline.py \
  --script schemas/examples/short_vertical.json \
  --config config.yaml \
  --output outputs/final/final_video.mp4
```

```python
from IPython.display import Video
Video("outputs/final/final_video.mp4", embed=True)
```

`colab.ipynb` in the repository root has the same steps as ready cells, including a cell where you paste your own JSON.

The installer downloads Blender 4.2.5, FFmpeg, espeak-ng and Rhubarb Lip Sync into `.tools/`, then writes `.env.colab` with `BLENDER_BIN`.

## Where to change the video size

Three places, highest priority first.

**1. Command line (strongest)**

```bash
python scripts/run_pipeline.py --script input_story.json --orientation horizontal --width 1920 --height 1080 --fps 24
```

**2. Story JSON — `meta.format`**

```json
"format": { "orientation": "vertical", "width": 1080, "height": 1920, "fps": 24 }
```

**3. `config.yaml` — `video` section (default for everything)**

```yaml
video:
  orientation: vertical
  width: 1080
  height: 1920
  fps: 24
  duration_limit_seconds: 60
```

Ready sizes:

| Use | Width | Height | Orientation |
|---|---:|---:|---|
| YouTube, landscape | 1920 | 1080 | horizontal |
| TikTok, Shorts, Reels | 1080 | 1920 | vertical |
| Square feed | 1080 | 1080 | square |
| Fast vertical test | 720 | 1280 | vertical |
| Fast landscape test | 1280 | 720 | horizontal |

If you pass `--orientation` without width and height, the engine uses the matching preset automatically and forces even dimensions for H.264.

## Render quality on T4

Change the profile in `config.yaml`:

```yaml
quality:
  profile: colab_t4_balanced   # colab_t4_fast | colab_t4_balanced | colab_t4_quality
```

| Profile | Samples | Resolution | Max blocks | Motion blur |
|---|---:|---:|---:|---|
| colab_t4_fast | 48 | 80% | 9000 | off |
| colab_t4_balanced | 96 | 100% | 18000 | on |
| colab_t4_quality | 160 | 100% | 26000 | on |

GPU is forced by default. `render.force_gpu: true` makes the pipeline stop with a clear message if no CUDA device is found, so you never waste an hour on a silent CPU render. Use `--allow-cpu` only for debugging.

## Giving the script to a model

Paste `prompts/story_generator.txt` as the system prompt of any model, then ask for a story. The model returns JSON only. The engine does the rest.

The normalizer protects you when the model is weak:

- missing camera, shot or movement is replaced by a preset chosen from the action text
- unknown world template is mapped to the closest real template
- unknown colors are snapped to the voxel palette
- long dialogue lines are split
- scene durations are clamped so dialogue always fits
- scenes beyond the duration limit are dropped
- trademark terms (Minecraft, Mojang, Steve, Creeper, Enderman, Nether) are rewritten to original voxel terms

## Commands

Validate only:

```bash
python scripts/validate_script.py --script schemas/examples/short_vertical.json --write-normalized outputs/normalized_preview.json
```

Fast 30-frame preview:

```bash
python scripts/run_pipeline.py --script schemas/examples/short_vertical.json --preview --skip-audio
```

Render with Blender directly:

```bash
blender -b -P blender/main_scene.py -- \
  --story outputs/normalized_story.json \
  --timeline outputs/timeline.json \
  --render-config outputs/render_config.json \
  --lipsync outputs/lipsync/lipsync.json \
  --output outputs/renders/silent.mp4
```

Run tests:

```bash
pytest -q
```

## Repository structure

```text
minvidcrt/
├── config.yaml              # default size, fps, render device, quality profiles
├── colab.ipynb              # click-to-run cells
├── requirements.txt
├── prompts/
│   └── story_generator.txt  # system prompt for any model
├── schemas/
│   ├── story.schema.json
│   └── examples/
├── scripts/
│   ├── install_colab.sh     # Blender + FFmpeg + espeak-ng + Rhubarb
│   ├── run_pipeline.py      # main entry point
│   ├── validate_script.py
│   ├── make_audio.py
│   ├── make_lipsync.py
│   └── assemble_video.py
├── engine/                  # config, validator, normalizer, planner, tts, lipsync, subtitles, safety
├── blender/                 # render_settings, build_world, build_characters, cameras, lights, animate_scene, compositor
├── assets/                  # voxel palette, world templates, character templates
├── integrations/            # MiEx, Mineways, MCprep notes (optional, user-owned assets only)
├── tests/
└── outputs/
```

## Story JSON contract

Required top-level keys: `meta`, `characters`, `world`, `scenes`.

World templates: `forest_village`, `lava_cave`, `cozy_cabin`, `desert_temple`, `snow_mountain`, `deep_cave`, `floating_islands`, `abandoned_mine`.

Camera shots: `wide_establishing`, `slow_dolly_forward`, `low_angle_hero`, `medium_two_shot`, `over_the_shoulder`, `close_up_reaction`, `orbit_reveal`, `crane_up_reveal`, `chase_follow`, `top_down_map`.

Camera movements: `static`, `slow_dolly_forward`, `slow_push_in`, `gentle_orbit`, `slow_orbit`, `crane_up`, `handheld`, `follow`, `pan_left`, `pan_right`.

Example:

```json
{
  "meta": {
    "title": "The Lost Block",
    "language": "en",
    "format": {"orientation": "vertical", "width": 1080, "height": 1920, "fps": 24, "duration_seconds": 28}
  },
  "characters": [
    {"id": "hero", "name": "Eli", "appearance": {"shirt_color": "blue", "hair_color": "brown"}, "voice": {"type": "young_male", "speed": 1.0}}
  ],
  "world": {
    "template": "forest_village",
    "time_of_day": "sunset",
    "weather": "clear",
    "objects": [{"type": "glowing_block", "id": "lost_block", "position": [0, 1, -4], "color": "cyan"}]
  },
  "scenes": [
    {
      "id": "scene_01",
      "duration": 8,
      "camera": {"shot": "wide_establishing", "movement": "slow_dolly_forward", "focus": "hero"},
      "action": "Eli walks through a blocky forest and notices a strange cyan glow between the trees.",
      "dialogue": [{"character": "hero", "line": "What is that light doing out here?"}]
    }
  ],
  "subtitles": {"enabled": true, "style": "clean_white_with_shadow"}
}
```

## Audio and lip sync

Voice falls back in this order so the pipeline never breaks:

1. Kokoro TTS if installed
2. espeak-ng (installed by the Colab script)
3. Silent track of the correct length

Lip sync uses Rhubarb when the binary is present, otherwise an amplitude envelope of the WAV.

Use `--skip-audio` for a silent render.

## Troubleshooting

| Problem | Fix |
|---|---|
| `NVIDIA GPU not detected` | Runtime > Change runtime type > T4 GPU, then rerun the installer |
| `Blender not found` | `bash scripts/install_colab.sh`, or pass `--blender /path/to/blender` |
| Render is very slow | Switch to `colab_t4_fast` or render at 720x1280 first |
| Video has no sound | Dialogue array was empty, or `--skip-audio` was used |
| Subtitles not burned | Set `subtitles.enabled` to true in the story JSON |
| Out of memory on T4 | Lower `max_blocks` and `samples`, turn motion blur off |

## Branding and assets

This repository ships no Mojang or Minecraft assets, textures, logos or characters. Everything rendered by default is original procedural voxel geometry. The safety layer rewrites protected terms in any model output.

Optional integrations under `integrations/` describe how to bring in worlds the user legally owns. Do not commit third-party game assets here.

Describe output as voxel cinematic, blocky adventure, or sandbox-style animation. Do not present it as official Minecraft content.

## License

MIT for repository code. Third-party tools (Blender, FFmpeg, Kokoro, Rhubarb, MiEx, Mineways, MCprep) keep their own licenses.
