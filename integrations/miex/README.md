# MiEx integration notes

MiEx is an optional path for users who legally own the source world and want to import a real block-world set instead of using the procedural templates.

Recommended workflow:

1. Export the user-owned world to USD with MiEx.
2. Place exported files under `assets/external/worlds/<world_name>/`.
3. Convert or link the USD into Blender before `WorldBuilder.build()`.
4. Keep procedural characters, cameras, subtitles and audio from VoxelStory Engine.

This repository does not ship game assets or textures.
