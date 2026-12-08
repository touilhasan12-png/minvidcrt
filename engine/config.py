"""Configuration loading and video-format resolution."""
from __future__ import annotations
import copy
from pathlib import Path
from typing import Any, Dict, Optional
import yaml

ROOT = Path(__file__).resolve().parents[1]
ORIENTATION_PRESETS = {"vertical": (1080, 1920), "horizontal": (1920, 1080), "square": (1080, 1080)}
DEFAULT_CONFIG: Dict[str, Any] = {
    "video": {"orientation":"vertical","width":1080,"height":1920,"fps":24,"duration_limit_seconds":60},
    "render": {"engine":"BLENDER_EEVEE_NEXT","device":"OPTIX","force_gpu":True,"samples":64,"denoise":False,"resolution_percentage":100,"tile_size":2048,"persistent_data":True,"max_bounces":3,"diffuse_bounces":2,"glossy_bounces":2,"adaptive_threshold":0.02,"output_format":"FFMPEG","codec":"H264","container":"MPEG4"},
    "quality": {"profile":"eevee_cinematic","max_texture_size":1024,"max_particles":2500,"max_blocks":18000,"max_shadow_lights":3,"motion_blur":False,"merge_voxels":True,"cull_hidden_faces":True},
    "profiles": {},
    "style": {"visual_style":"cinematic voxel adventure","color_grade":"warm_contrast","safe_branding":True},
    "paths": {"normalized_story":"outputs/normalized_story.json","audio_dir":"outputs/audio","lipsync_dir":"outputs/lipsync","subtitles_dir":"outputs/subtitles","renders_dir":"outputs/renders","final_dir":"outputs/final"},
}

def _deep_merge(base, override):
    result=copy.deepcopy(base)
    for key,value in (override or {}).items():
        result[key]=_deep_merge(result[key],value) if isinstance(value,dict) and isinstance(result.get(key),dict) else value
    return result

def load_config(path: Optional[str|Path]=None, profile_name: Optional[str]=None):
    cfg=copy.deepcopy(DEFAULT_CONFIG); path=Path(path or ROOT/'config.yaml')
    if path.exists():
        with path.open('r',encoding='utf-8') as f: cfg=_deep_merge(cfg,yaml.safe_load(f) or {})
    return apply_profile(cfg,profile_name)

def apply_profile(cfg: Dict[str,Any], profile_name: Optional[str]=None):
    cfg=copy.deepcopy(cfg); name=profile_name or cfg.get('quality',{}).get('profile'); profile=(cfg.get('profiles') or {}).get(name)
    if not profile: return cfg
    cfg['quality']['profile']=name
    render_keys={'engine','device','samples','resolution_percentage','denoise','tile_size','persistent_data','max_bounces','diffuse_bounces','glossy_bounces','adaptive_threshold'}
    quality_keys={'max_blocks','max_shadow_lights','motion_blur','merge_voxels','cull_hidden_faces'}
    for key,value in profile.items():
        if key in render_keys: cfg['render'][key]=value
        elif key in quality_keys: cfg['quality'][key]=value
    return cfg

def resolve_format(cfg,story,orientation=None,width=None,height=None,fps=None):
    video=dict(cfg.get('video',{})); story_fmt=((story.get('meta') or {}).get('format') or {})
    final_orientation=orientation or story_fmt.get('orientation') or video.get('orientation','vertical')
    if final_orientation not in ORIENTATION_PRESETS: final_orientation='vertical'
    final_width=width or story_fmt.get('width') or video.get('width'); final_height=height or story_fmt.get('height') or video.get('height')
    if orientation and not (width and height): final_width,final_height=ORIENTATION_PRESETS[orientation]
    elif not final_width or not final_height: final_width,final_height=ORIENTATION_PRESETS[final_orientation]
    if final_orientation=='vertical' and final_width>final_height: final_width,final_height=final_height,final_width
    elif final_orientation=='horizontal' and final_height>final_width: final_width,final_height=final_height,final_width
    elif final_orientation=='square': final_width=final_height=min(final_width,final_height)
    final_fps=max(12,min(60,int(fps or story_fmt.get('fps') or video.get('fps',24))))
    return {'orientation':final_orientation,'width':int(final_width)-(int(final_width)%2),'height':int(final_height)-(int(final_height)%2),'fps':final_fps}
