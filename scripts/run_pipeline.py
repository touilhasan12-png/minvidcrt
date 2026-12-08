#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from engine.config import load_config
from engine.normalizer import normalize_story
from engine.planner import build_timeline
from engine.subtitles import write_srt
from engine.validator import assert_valid, load_story_file
from scripts.make_audio import build_audio
from scripts.make_lipsync import build_lipsync
from scripts.assemble_video import assemble

def dump(path,obj): path=Path(path); path.parent.mkdir(parents=True,exist_ok=True); path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def blender_bin(explicit=None):
    choices=[explicit,os.getenv('BLENDER_BIN'),str(ROOT/'.tools/blender/blender'),shutil.which('blender')]
    for p in choices:
        if p and Path(p).exists(): return str(Path(p).resolve())
    raise RuntimeError('Blender not found. Run: bash scripts/install_colab.sh')
def gpu_guard(force=True):
    if shutil.which('nvidia-smi'):
        text=subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip(); print('[gpu]',text); return
    if force: raise RuntimeError('NVIDIA GPU not detected. Enable a T4 GPU runtime in Colab.')

def main():
    p=argparse.ArgumentParser(description='Generate a complete voxel cinematic from an English JSON story')
    p.add_argument('--script',required=True); p.add_argument('--config',default=str(ROOT/'config.yaml')); p.add_argument('--output',default=str(ROOT/'outputs/final/final_video.mp4'))
    p.add_argument('--orientation',choices=['vertical','horizontal','square']); p.add_argument('--width',type=int); p.add_argument('--height',type=int); p.add_argument('--fps',type=int); p.add_argument('--blender'); p.add_argument('--preview',action='store_true'); p.add_argument('--skip-audio',action='store_true'); p.add_argument('--save-blend'); p.add_argument('--allow-cpu',action='store_true')
    a=p.parse_args(); started=time.time(); cfg=load_config(a.config)
    if a.allow_cpu: cfg['render']['force_gpu']=False
    gpu_guard(bool(cfg['render'].get('force_gpu',True)))
    raw=load_story_file(a.script); overrides={k:v for k,v in {'orientation':a.orientation,'width':a.width,'height':a.height,'fps':a.fps}.items() if v is not None}
    story=normalize_story(raw,cfg,overrides); assert_valid(story); timeline=build_timeline(story)
    out=ROOT/'outputs'; normalized=out/'normalized_story.json'; timeline_path=out/'timeline.json'; render_cfg=out/'render_config.json'; manifest_path=out/'audio_manifest.json'; lipsync_path=out/'lipsync/lipsync.json'; srt=out/'subtitles/subtitles.srt'; silent=out/'renders/silent.mp4'
    dump(normalized,story); dump(timeline_path,timeline); dump(render_cfg,cfg); write_srt(timeline,story,srt)
    manifest=[]
    if not a.skip_audio:
        manifest=build_audio(story,timeline,out/'audio'); dump(manifest_path,manifest); dump(lipsync_path,build_lipsync(manifest))
    else: dump(manifest_path,[]); dump(lipsync_path,{})
    cmd=[blender_bin(a.blender),'-b','-P',str(ROOT/'blender/main_scene.py'),'--','--story',str(normalized),'--timeline',str(timeline_path),'--render-config',str(render_cfg),'--lipsync',str(lipsync_path),'--output',str(silent)]
    if a.preview: cmd.append('--preview')
    if a.save_blend: cmd += ['--save-blend',a.save_blend]
    print('[render] starting Blender'); subprocess.run(cmd,check=True,cwd=ROOT)
    final=assemble(silent,manifest_path,srt,a.output,burn_subtitles=story['subtitles']['enabled'])
    print(f'[done] {final} | {time.time()-started:.1f}s'); return 0
if __name__=='__main__': raise SystemExit(main())
