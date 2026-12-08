# Mineways integration notes

Mineways can export user-owned Java world sections to OBJ. Use it only when the user has the right to use the exported world and textures.

Recommended workflow:

1. Export a small set section as OBJ.
2. Keep polygon count low and remove unseen blocks.
3. Place files under `assets/external/worlds/<world_name>/`.
4. Add an import branch in `blender/build_world.py` if `world.template` starts with `external:`.

The default engine remains procedural so Colab T4 renders stay predictable.
