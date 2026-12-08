"""Force GPU rendering. EEVEE via NVIDIA EGL; Cycles via OptiX + GPU OIDN."""
from __future__ import annotations
import bpy

EEVEE_ENGINES = {"BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"}

def setup(rcfg: dict, scene: bpy.types.Scene):
    qual = rcfg.get("quality", {}); prof = rcfg.get("profiles", {}).get(qual.get("profile", ""), {})
    merged = {**rcfg.get("render", {}), **prof}
    engine = str(merged.get("engine", "BLENDER_EEVEE_NEXT")).upper()
    # Blender 5+ renames BLENDER_EEVEE_NEXT to BLENDER_EEVEE
    if engine == "BLENDER_EEVEE_NEXT" and bpy.app.version >= (5, 0, 0): engine = "BLENDER_EEVEE"
    if engine == "BLENDER_EEVEE" and bpy.app.version < (5, 0, 0): engine = "BLENDER_EEVEE_NEXT"
    scene.render.engine = engine
    is_eevee = engine in EEVEE_ENGINES
    print(f"[voxelstory] render backend: {engine}")
    if is_eevee:
        try: eevee = scene.eevee
        except AttributeError: eevee = getattr(scene, "eevee", None)
        if eevee:
            eevee.taa_render_samples = int(merged.get("samples", 64))
            eevee.use_bloom = True; eevee.use_soft_shadows = True
            eevee.shadow_cube_size = "1024"; eevee.shadow_cascade_size = "1024"
    else:
        scene.cycles.samples = int(merged.get("samples", 64))
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = float(merged.get("adaptive_threshold", 0.05))
        scene.cycles.max_bounces = int(merged.get("max_bounces", 4))
        scene.cycles.diffuse_bounces = int(merged.get("diffuse_bounces", 2))
        scene.cycles.glossy_bounces = int(merged.get("glossy_bounces", 2))
        scene.cycles.use_light_tree = False
        scene.cycles.caustics_reflective = False; scene.cycles.caustics_refractive = False
        scene.cycles.use_denoising = True
        scene.cycles.denoising_prefilter = "ACCURATE"
        try:
            scene.cycles.denoiser = "OPTIX"
            scene.cycles.denoising_use_gpu = True
        except AttributeError:
            try: scene.cycles.denoiser = "OPENIMAGEDENOISE"
            except AttributeError: pass
        prefs = bpy.context.preferences.addons.get("cycles")
        if prefs:
            cprefs = prefs.preferences
            for backend in ("OPTIX", "CUDA"):
                try: cprefs.compute_device_type = backend; break
                except Exception: continue
            cprefs.get_devices()
            gpu_found = False
            for d in cprefs.devices:
                if d.type in {"OPTIX", "CUDA", "HIP", "ONEAPI"}: d.use = True; gpu_found = True
                else: d.use = False
            if not gpu_found: raise RuntimeError("لم يُعثر على GPU للرندر. تحقق أن T4 مفعّل في Colab.")
            scene.cycles.device = "GPU"
            print(f"[voxelstory] GPU CONFIRMED: Cycles OptiX/CUDA on T4")
    scene.render.tile_x = int(merged.get("tile_size", 2048)); scene.render.tile_y = int(merged.get("tile_size", 2048))
    scene.cycles.use_persistent_data = True
    scene.render.use_motion_blur = bool(merged.get("motion_blur", False))
    print(f"[voxelstory] engine={engine} samples={merged.get('samples')} persistent_data=True")
