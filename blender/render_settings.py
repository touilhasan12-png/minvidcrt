"""Render configuration for Blender, with forced GPU when available.

Works on Colab T4 (CUDA) and falls back to OPTIX / CPU with a clear message.
"""

import bpy

DEVICE_ORDER = ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]


def enable_gpu(preferred="CUDA", force=True):
    """Enable GPU compute devices in Cycles preferences. Returns the backend used."""
    prefs = bpy.context.preferences
    cprefs = prefs.addons["cycles"].preferences

    order = [preferred] + [d for d in DEVICE_ORDER if d != preferred]
    chosen = None
    for backend in order:
        try:
            cprefs.compute_device_type = backend
        except TypeError:
            continue
        try:
            cprefs.get_devices()
        except Exception:
            pass
        gpus = [d for d in cprefs.devices if d.type == backend]
        if gpus:
            chosen = backend
            break

    if chosen is None:
        msg = "No GPU compute device found. Enable a GPU runtime in Colab (Runtime > Change runtime type > T4 GPU)."
        if force:
            raise RuntimeError(msg)
        print("[voxelstory] WARNING:", msg)
        return None

    for device in cprefs.devices:
        device.use = device.type == chosen
    names = [d.name for d in cprefs.devices if d.use]
    print(f"[voxelstory] GPU backend: {chosen} -> {names}")
    return chosen


def configure_render(cfg, fmt, output_path):
    """Apply engine, device, sampling, resolution and output settings."""
    scene = bpy.context.scene
    render_cfg = cfg.get("render", {})
    quality_cfg = cfg.get("quality", {})

    scene.render.engine = render_cfg.get("engine", "CYCLES")

    backend = None
    if scene.render.engine == "CYCLES":
        backend = enable_gpu(
            preferred=render_cfg.get("device", "CUDA"),
            force=bool(render_cfg.get("force_gpu", True)),
        )
        scene.cycles.device = "GPU" if backend else "CPU"
        scene.cycles.samples = int(render_cfg.get("samples", 96))
        scene.cycles.use_denoising = bool(render_cfg.get("denoise", True))
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.max_bounces = 6
        scene.cycles.diffuse_bounces = 3
        scene.cycles.glossy_bounces = 3
        scene.cycles.transmission_bounces = 4
        scene.cycles.transparent_max_bounces = 6
        scene.cycles.caustics_reflective = False
        scene.cycles.caustics_refractive = False
        try:
            scene.cycles.use_auto_tile = True
            scene.cycles.tile_size = int(render_cfg.get("tile_size", 256))
        except AttributeError:
            pass
    else:
        try:
            scene.eevee.taa_render_samples = int(render_cfg.get("samples", 64))
            scene.eevee.use_gtao = True
            scene.eevee.use_bloom = True
            scene.eevee.use_soft_shadows = True
        except AttributeError:
            pass

    scene.render.resolution_x = int(fmt["width"])
    scene.render.resolution_y = int(fmt["height"])
    scene.render.resolution_percentage = int(render_cfg.get("resolution_percentage", 100))
    scene.render.fps = int(fmt["fps"])
    scene.render.film_transparent = False
    scene.render.use_motion_blur = bool(quality_cfg.get("motion_blur", False))

    scene.render.image_settings.file_format = render_cfg.get("output_format", "FFMPEG")
    if scene.render.image_settings.file_format == "FFMPEG":
        scene.render.ffmpeg.format = render_cfg.get("container", "MPEG4")
        scene.render.ffmpeg.codec = render_cfg.get("codec", "H264")
        scene.render.ffmpeg.constant_rate_factor = "HIGH"
        scene.render.ffmpeg.ffmpeg_preset = "GOOD"
        scene.render.ffmpeg.gopsize = int(fmt["fps"])
        scene.render.ffmpeg.audio_codec = "NONE"

    scene.render.filepath = output_path
    scene.view_settings.view_transform = "Filmic" if _has_filmic() else "Standard"
    scene.view_settings.look = "None"
    return backend


def _has_filmic():
    try:
        return "Filmic" in [t.name for t in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items]
    except Exception:
        return True
