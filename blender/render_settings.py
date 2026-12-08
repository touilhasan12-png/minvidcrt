"""Fast, deterministic Blender render configuration for Eevee/EGL and Cycles/OptiX."""
import os
import bpy

DEVICE_ORDER=("OPTIX","CUDA","HIP","ONEAPI","METAL")
def _safe(obj,attr,value):
    try: setattr(obj,attr,value); return True
    except (AttributeError,TypeError,ValueError): return False

def _require_t4_runtime():
    if os.environ.get('VOXELSTORY_FORCE_GPU','1')!='1': return
    if not os.path.exists('/proc/driver/nvidia/version'):
        raise RuntimeError('NVIDIA driver is unavailable. Select a T4 GPU runtime in Colab.')

def enable_gpu(preferred="OPTIX",force=True):
    _require_t4_runtime()
    cprefs=bpy.context.preferences.addons['cycles'].preferences
    order=[preferred]+[x for x in DEVICE_ORDER if x!=preferred]
    errors=[]
    for backend in order:
        try:
            cprefs.compute_device_type=backend
            cprefs.get_devices()
        except Exception as exc:
            errors.append(f"{backend}: {exc}"); continue
        devices=[d for d in cprefs.devices if d.type==backend]
        if not devices:
            errors.append(f"{backend}: no devices"); continue
        for device in cprefs.devices:
            device.use=(device.type==backend)
        enabled=[d.name for d in cprefs.devices if d.use and d.type==backend]
        cpu_enabled=[d.name for d in cprefs.devices if d.use and d.type=='CPU']
        if enabled and not cpu_enabled:
            print(f"[voxelstory] GPU REQUIRED/CONFIRMED: backend={backend} devices={enabled}; CPU disabled")
            return backend
    msg='No Cycles GPU found. Enable T4 GPU in Colab. Tried: '+', '.join(errors)
    if force: raise RuntimeError(msg)
    print('[voxelstory] WARNING:',msg); return None

def _set_eevee(scene,render_cfg):
    _require_t4_runtime()
    # Blender 4.2 uses BLENDER_EEVEE_NEXT. Blender 5.x uses BLENDER_EEVEE.
    version=bpy.app.version
    engine='BLENDER_EEVEE' if version >= (5,0,0) else 'BLENDER_EEVEE_NEXT'
    scene.render.engine=engine
    eevee=getattr(scene,'eevee',None)
    if eevee:
        for attr,value in (
            ('taa_render_samples',int(render_cfg.get('samples',64))),
            ('use_gtao',True),('gtao_distance',3.0),('gtao_factor',1.25),
            ('use_soft_shadows',True),('use_raytracing',True),
        ): _safe(eevee,attr,value)
    egl_json=os.environ.get('__EGL_VENDOR_LIBRARY_FILENAMES','')
    if '10_nvidia.json' not in egl_json or not os.path.exists('/usr/share/glvnd/egl_vendor.d/10_nvidia.json'):
        raise RuntimeError('NVIDIA EGL is not configured. Re-run scripts/install_colab.sh.')
    print(f"[voxelstory] GPU REQUIRED/CONFIRMED: engine={engine}, NVIDIA EGL={egl_json}, samples={render_cfg.get('samples',64)}")
    return engine

def configure_render(cfg,fmt,output_path):
    scene=bpy.context.scene; r=cfg.get('render',{}); q=cfg.get('quality',{})
    requested=str(r.get('engine','BLENDER_EEVEE_NEXT')).upper(); backend=None
    if requested in {'BLENDER_EEVEE','BLENDER_EEVEE_NEXT','EEVEE','EEVEE_NEXT'}:
        backend=_set_eevee(scene,r)
    else:
        scene.render.engine='CYCLES'
        backend=enable_gpu(str(r.get('device','OPTIX')).upper(),bool(r.get('force_gpu',True)))
        c=scene.cycles; c.device='GPU'; c.samples=int(r.get('samples',64)); c.use_denoising=bool(r.get('denoise',True))
        # OIDN on the T4 is markedly faster here than CPU OIDN. Blender 4.2 supports denoising_use_gpu.
        _safe(c,'denoiser','OPENIMAGEDENOISE')
        _safe(c,'denoising_use_gpu',True)
        _safe(c,'use_adaptive_sampling',True); _safe(c,'adaptive_threshold',float(r.get('adaptive_threshold',0.05)))
        for attr,key,default in (('max_bounces','max_bounces',4),('diffuse_bounces','diffuse_bounces',2),('glossy_bounces','glossy_bounces',2),('transmission_bounces','transmission_bounces',2),('transparent_max_bounces','transparent_max_bounces',3)):
            _safe(c,attr,int(r.get(key,default)))
        for attr in ('caustics_reflective','caustics_refractive','use_light_tree'): _safe(c,attr,False)
        _safe(c,'use_auto_tile',True); _safe(c,'tile_size',int(r.get('tile_size',2048)))
        print(f"[voxelstory] Cycles GPU: {backend}, samples={c.samples}, adaptive_threshold={getattr(c,'adaptive_threshold','?')}, denoiser=OIDN, denoising_use_gpu={getattr(c,'denoising_use_gpu','?')}")
    scene.render.use_persistent_data=bool(r.get('persistent_data',True))
    scene.render.resolution_x=int(fmt['width']); scene.render.resolution_y=int(fmt['height']); scene.render.resolution_percentage=int(r.get('resolution_percentage',100)); scene.render.fps=int(fmt['fps'])
    scene.render.film_transparent=False; scene.render.use_motion_blur=bool(q.get('motion_blur',False))
    scene.render.image_settings.file_format=r.get('output_format','FFMPEG')
    if scene.render.image_settings.file_format=='FFMPEG':
        ff=scene.render.ffmpeg; ff.format=r.get('container','MPEG4'); ff.codec=r.get('codec','H264')
        _safe(ff,'constant_rate_factor','HIGH'); _safe(ff,'ffmpeg_preset','GOOD'); _safe(ff,'gopsize',int(fmt['fps'])); _safe(ff,'audio_codec','NONE')
    scene.render.use_file_extension=True; scene.render.filepath=output_path
    for transform in ('AgX','Filmic','Standard'):
        if _safe(scene.view_settings,'view_transform',transform): break
    _safe(scene.view_settings,'look','Medium High Contrast') or _safe(scene.view_settings,'look','None')
    return backend
