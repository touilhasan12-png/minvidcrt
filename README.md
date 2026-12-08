# VoxelStory Engine

A deterministic voxel cinematic video generator designed for Google Colab GPU rendering. It accepts a strict English JSON story script, validates and normalizes it, builds a procedural blocky world in Blender, renders with GPU when available, and exports a final MP4.

The goal is simple: the language model only writes the story JSON. The repository acts as the director, animator, renderer, camera operator, and post-production pipeline.

## What this repo creates

- Short voxel / blocky cinematic videos
- Horizontal, vertical, or square output
- Procedural worlds inspired by sandbox block aesthetics
- Blocky characters with basic walk, idle, talk, point, and surprise actions
- Cinematic camera presets
- GPU rendering through Blender Cycles on Colab T4 when available
- Optional generated dialogue audio and subtitles

## Why not depend on Minecraft assets by default?

This project does not ship Mojang/Minecraft assets, logos, textures, or characters. The default renderer creates original voxel-style procedural assets. Optional integrations can be added later for user-owned exported worlds.

Use terms like:

- voxel cinematic
- blocky adventure world
- sandbox-style animation

Avoid presenting generated videos as official Minecraft content.

## Quick start in Google Colab

```python
!git clone https://github.com/touilhasan12-png/minvidcrt.git
%cd minvidcrt
!bash scripts/install_colab.sh
```

```python
SCRIPT_PATH = "schemas/examples/short_vertical.json"
```

```python
!python scripts/run_pipeline.py \
  --script "$SCRIPT_PATH" \
  --config config.yaml \
  --output outputs/final/final_video.mp4
```

```python
from IPython.display import Video
Video("outputs/final/final_video.mp4", embed=True)
```

## Change video size

Edit `config.yaml`:

```yaml
video:
  orientation: vertical
  width: 1080
  height: 1920
  fps: 24
```

Or override from the command line:

```bash
python scripts/run_pipeline.py \
  --script schemas/examples/short_vertical.json \
  --orientation horizontal \
  --width 1920 \
  --height 1080 \
  --fps 24 \
  --output outputs/final/final_video.mp4
```

Priority order:

1. Command-line arguments
2. JSON `meta.format`
3. `config.yaml`

## Repository structure

```text
minvidcrt/
├── config.yaml
├── colab.ipynb
├── requirements.txt
├── schemas/
├── scripts/
├── engine/
├── blender/
├── assets/
├── integrations/
├── tests/
└── outputs/
```

## Story JSON contract

The model must output English JSON only. It should not write Python, Blender code, Markdown, or explanations.

Required top-level fields:

- `meta`
- `characters`
- `world`
- `scenes`

Example:

```json
{
  "meta": {
    "title": "The Lost Block",
    "language": "en",
    "format": {
      "orientation": "vertical",
      "width": 1080,
      "height": 1920,
      "fps": 24,
      "duration_seconds": 35
    }
  },
  "characters": [
    {
      "id": "hero",
      "name": "Eli",
      "type": "blocky_human",
      "appearance": {
        "shirt_color": "blue",
        "pants_color": "dark gray",
        "hair_color": "brown",
        "eye_color": "green"
      },
      "voice": {
        "type": "young_male",
        "speed": 1.0
      }
    }
  ],
  "world": {
    "template": "forest_village",
    "time_of_day": "sunset",
    "weather": "clear",
    "mood": "warm cinematic"
  },
  "scenes": [
    {
      "id": "scene_01",
      "duration": 8,
      "location": "forest_path",
      "camera": {
        "shot": "wide_establishing",
        "movement": "slow_dolly_forward",
        "focus": "hero"
      },
      "action": "Eli walks through a blocky forest and notices a strange cyan glow between the trees.",
      "dialogue": [
        {
          "character": "hero",
          "line": "What is that light doing out here?"
        }
      ]
    }
  ]
}
```

## Main commands

Validate only:

```bash
python scripts/validate_script.py --script schemas/examples/short_vertical.json
```

Run full pipeline:

```bash
python scripts/run_pipeline.py --script schemas/examples/short_vertical.json --config config.yaml
```

Render with Blender directly:

```bash
blender -b -P blender/main_scene.py -- \
  --story outputs/normalized_story.json \
  --config config.yaml \
  --output outputs/final/final_video.mp4
```

## Current MVP status

Implemented:

- Strict schema
- Normalization layer
- Procedural Blender scene generation
- GPU render settings
- Basic world templates
- Basic block characters
- Camera presets
- Subtitle generation
- Colab installer

Planned:

- Better TTS voices
- Rhubarb lip sync integration
- More action presets
- Optional real world import through MiEx / Mineways
- MCprep-compatible workflow notes

## License

MIT for repository code. Third-party tools and optional assets keep their own licenses.
