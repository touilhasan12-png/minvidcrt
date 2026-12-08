"""Blender 4.5-safe GPU setup: Eevee/NVIDIA EGL or Cycles OptiX + GPU OIDN."""
import bpy

def setup(rcfg, scene):
    merged={**rcfg.get("render",{}),**rcfg.get("profiles",{}).get(rcfg.get("quality",{}).get("profile",""),{})}
    engine=str(merged.get("engine","BLENDER_EEVEE_NEXT")).upper()
    if engine=="BLENDER_EEVEE_NEXT" and bpy.app.version>=(5,0,0): engine="BLENDER_EEVEE"
    if engine=="BLENDER_EEVEE" and bpy.app.version<(5,0,0): engine="BLENDER_EEVEE_NEXT"
    scene.render.engine=engine
    scene.render.resolution_percentage=int(merged.get("resolution_percentage",100))
    scene.render.use_persistent_data=bool(merged.get("persistent_data",True))
    scene.render.use_motion_blur=bool(merged.get("motion_blur",False))
    if engine=="CYCLES":
        c=scene.cycles; c.samples=int(merged.get("samples",64)); c.use_adaptive_sampling=True
        c.adaptive_threshold=float(merged.get("adaptive_threshold",.05)); c.max_bounces=int(merged.get("max_bounces",4))
        c.diffuse_bounces=int(merged.get("diffuse_bounces",2)); c.glossy_bounces=int(merged.get("glossy_bounces",2))
        c.caustics_reflective=False; c.caustics_refractive=False; c.use_denoising=True
        try: c.denoiser="OPENIMAGEDENOISE"
        except Exception: pass
        try: c.denoising_use_gpu=True
        except Exception: pass
        prefs=bpy.context.preferences.addons["cycles"].preferences
        selected=None
        for backend in ("OPTIX","CUDA"):
            try: prefs.compute_device_type=backend; prefs.get_devices(); selected=backend; break
            except Exception: continue
        devices=[]
        for d in prefs.devices:
            use=d.type in {"OPTIX","CUDA"} and "T4" in d.name.upper(); d.use=use
            if use: devices.append(f"{d.name}:{d.type}")
        if not devices: raise RuntimeError("Tesla T4 was not exposed to Blender Cycles")
        c.device="GPU"; print(f"[voxelstory] GPU CONFIRMED backend={selected} devices={devices} OIDN_GPU={getattr(c,'denoising_use_gpu',False)}")
    else:
        # Eevee sample properties differ by Blender release; set only when exposed.
        eevee=getattr(scene,"eevee",None)
        if eevee:
            for prop in ("taa_render_samples","taa_samples"):
                if hasattr(eevee,prop): setattr(eevee,prop,int(merged.get("samples",64)))
        print(f"[voxelstory] GPU REQUIRED engine={engine} NVIDIA_EGL=/usr/share/glvnd/egl_vendor.d/10_nvidia.json")
    print(f"[voxelstory] engine={engine} samples={merged.get('samples',64)} persistent_data={scene.render.use_persistent_data}")
