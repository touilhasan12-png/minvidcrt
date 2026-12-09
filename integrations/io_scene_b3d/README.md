# io_scene_b3d (external integration)

MinVidCRT imports real VoxeLibre actor meshes with the **GreenXenith fork** of
`io_scene_b3d`.

- Upstream: https://github.com/GreenXenith/io_scene_b3d
- License: **GPL-2.0**
- Supported Blender: 2.8x, 2.9x, 3.x, 4.x (per upstream README)
- Installed by `scripts/install_colab.sh` into `.tools/blender-addons/io_scene_b3d`
- Loaded programmatically in `blender/voxelibre_b3d.py` (no GUI install)

## What we use and what we do not

| Part | Used | Why |
|---|---|---|
| Mesh import | yes | gives the authentic VoxeLibre silhouette and UVs |
| UV import | yes | needed so the real 64x64 mob PNG lands correctly |
| Material import | no | replaced by a nearest-neighbour pixel shader in `voxelibre_b3d._pixel_material` |
| Armature / animation import | **no** | upstream README states animation is not implemented in 1.0; Luanti docs note no importer reliably preserves B3D animation |

## Motion policy

All actor motion is authored in Blender on the actor **root** empty
(`blender/choreography.py`): idle bob, chicken hops, blast recoil, launch arc,
landing squash. This is deterministic, event-timed from `timeline.json`, and
independent of whatever the B3D animation data contains.

## Assets

Actor meshes and textures come from the installed VoxeLibre game
(`$VOXELIBRE_PATH`), not from this repository. VoxeLibre is GPL-3.0 / CC-BY-SA
depending on the asset; see the VoxeLibre repository for per-asset credits.
No Mojang/Minecraft assets are used or redistributed.

## Verifying

```bash
source .env.colab
python scripts/test_voxelibre_assets.py
```

Passes only when both actors import with UVs, bind the real PNG, and render on
the T4 through NVIDIA EGL with no `llvmpipe` / `Mesa` / `EGL_BAD_MATCH` in the log.
