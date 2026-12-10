# Code-built Blockbench factory (stdlib only)

Everything is generated from Python data: no three.js, no trimesh, no Pillow.

| File | Role |
|---|---|
| `tools/bblib.py` | writes `.bbmodel` 4.5 `java_block` with embedded base64 texture |
| `tools/texture.py` | 64x64 pixel-art atlas, PNG written by hand with `zlib` + `struct` |
| `scenes/village.py` | world (ground, house, trees, gold), rigged hero, 10s animation, camera keys |
| `tools/validate.py` | duplicate uuid, uv outside 64x64, unknown bone, orphan channel, dim <= 0 |
| `tools/scene_render.py` | lookAt + perspective, bone hierarchy, z-buffer triangles, n.l lighting |
| `tools/build_all.py` | atlas -> validate -> `out/<scene>/<name>.bbmodel` |
| `tools/build_preview.py` | single offline `preview.html` with hand-written WebGL |
| `tools/export_java.py` | `pack.mcmeta`, item model, texture, `INSTALL.md` |

## Run locally

```bash
python -m tools.build_all
python -m tools.validate
python -m tools.scene_render --stills
python -m tools.scene_render --frames --width 360 --height 640
ffmpeg -y -framerate 24 -i out/frames/%04d.png -c:v libx264 -pix_fmt yuv420p \
  -crf 18 -movflags +faststart -vf scale=720:1280:flags=neighbor out/scene.mp4
python -m tools.build_preview
python -m tools.export_java
```

## Acceptance

- `.bbmodel` opens in Blockbench with the texture embedded.
- Video is 10.0 s, 240 frames at 24 fps, 720x1280 vertical.
- Camera keys keep the hero inside frame for the whole shot.
- `preview.html` is one file and runs with no network.
