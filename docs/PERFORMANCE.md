# Render performance

The default profile is `eevee_cinematic`: full output resolution, 64 Eevee Next samples, soft cinematic lighting, AgX colour management, compositor glow and no path-tracing noise. It is intended for voxel scenes where rasterisation looks close to Cycles while rendering far faster.

## Profiles

- `eevee_fast`: 32 samples. Use for drafts and long videos.
- `eevee_cinematic`: 64 samples at full resolution. Default final-render profile.
- `cycles_optix`: 40 adaptive samples, OptiX denoising, three bounces. Use for caves, glass and indirect-light scenes.
- `cycles_quality`: 96 samples and six bounces. Slow reference mode.

## Commands

Three-second preview:

```bash
python scripts/run_pipeline.py --script input_story.json --preview --profile eevee_fast
```

Fast final:

```bash
python scripts/run_pipeline.py --script input_story.json --profile eevee_cinematic
```

Cycles/OptiX final:

```bash
python scripts/run_pipeline.py --script input_story.json --profile cycles_optix
```

The world builder batches all static blocks into one mesh and emits only exposed faces. `use_persistent_data` is enabled, motion blur is disabled in fast profiles, and Cycles uses OptiX first on NVIDIA T4. If Eevee cannot start in a specific Blender build, the pipeline retries with `cycles_optix` automatically.
