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


def _safe(obj, attr, value):
    try:
        setattr(obj, attr, value)
        return True
    except (AttributeError, TypeError, ValueError):
        return False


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
        c = scene.cycles
        c.device = "GPU" if backend else "CPU"
        c.samples = int(render_cfg.get("samples", 96))
        c.use_denoising = bool(render_cfg.get("denoise", True))
        # OpenImageDenoise runs on CPU everywhere; OptiX denoiser needs OPTIX backend.
        _safe(c, "denoiser", "OPTIX" if backend == "OPTIX" else "OPENIMAGEDENOISE")
        _safe(c, "use_adaptive_sampling", True)
        _safe(c, "adaptive_threshold", 0.02)
        for attr, val in (("max_bounces", 6), ("diffuse_bounces", 3), ("glossy_bounces", 3),
                          ("transmission_bounces", 4), ("transparent_max_bounces", 6),
                          ("caustics_reflective", False), ("caustics_refractive", False)):
            _safe(c, attr, val)
        _safe(c, "use_auto_tile", True)
        _safe(c, "tile_size", int(render_cfg.get("tile_size", 256)))
    else:
        e = scene.eevee
        _safe(e, "taa_render_samples", int(render_cfg.get("samples", 64)))
        _safe(e, "use_gtao", True)

    scene.render.resolution_x = int(fmt["width"])
    scene.render.resolution_y = int(fmt["height"])
    scene.render.resolution_percentage = int(render_cfg.get("resolution_percentage", 100))
    scene.render.fps = int(fmt["fps"])
    scene.render.film_transparent = False
    scene.render.use_motion_blur = bool(quality_cfg.get("motion_blur", False))

    scene.render.image_settings.file_format = render_cfg.get("output_format", "FFMPEG")
    if scene.render.image_settings.file_format == "FFMPEG":
        ff = scene.render.ffmpeg
        ff.format = render_cfg.get("container", "MPEG4")
        ff.codec = render_cfg.get("codec", "H264")
        _safe(ff, "constant_rate_factor", "HIGH")
        _safe(ff, "ffmpeg_preset", "GOOD")
        _safe(ff, "gopsize", int(fmt["fps"]))
        _safe(ff, "audio_codec", "NONE")

    scene.render.use_file_extension = True
    scene.render.filepath = output_path

    # Blender 4.x ships AgX as the modern filmic look; fall back gracefully.
    for transform in ("AgX", "Filmic", "Standard"):
        if _safe(scene.view_settings, "view_transform", transform):
            break
    _safe(scene.view_settings, "look", "None")
    return backend
