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

def find_render(silent: Path, started: float) -> Path | None:
    """Blender may append frame ranges to movie names; find the fresh file."""
    if silent.exists() and silent.stat().st_size > 0: return silent
    folder=silent.parent
    if not folder.exists(): return None
    fresh=[p for p in folder.glob(silent.stem+'*') if p.suffix.lower() in {'.mp4','.mkv','.mov','.avi'} and p.stat().st_mtime>=started-1 and p.stat().st_size>0]
    if not fresh: return None
    best=max(fresh,key=lambda p:p.stat().st_mtime)
    if best!=silent: shutil.move(str(best),str(silent))
    return silent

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
    silent.parent.mkdir(parents=True,exist_ok=True)
    if silent.exists(): silent.unlink()
    # --python-exit-code makes Blender return non-zero when the script raises.
    cmd=[blender_bin(a.blender),'-b','--python-exit-code','1','-P',str(ROOT/'blender/main_scene.py'),'--','--story',str(normalized),'--timeline',str(timeline_path),'--render-config',str(render_cfg),'--lipsync',str(lipsync_path),'--output',str(silent)]
    if a.preview: cmd.append('--preview')
    if a.save_blend: cmd += ['--save-blend',a.save_blend]
    print('[render] starting Blender'); render_started=time.time()
    rc=subprocess.run(cmd,cwd=ROOT).returncode
    if rc!=0:
        print(f'\n[error] Blender failed (exit code {rc}). Read the Blender traceback above; FFmpeg was skipped.',file=sys.stderr); return 2
    if find_render(silent,render_started) is None:
        print(f'\n[error] Blender finished but no video was written to {silent}. FFmpeg was skipped.',file=sys.stderr); return 3
    print(f'[render] silent video: {silent} ({silent.stat().st_size/1e6:.1f} MB) in {time.time()-render_started:.1f}s')
    final=assemble(silent,manifest_path,srt,a.output,burn_subtitles=story['subtitles']['enabled'])
    print(f'[done] {final} | {time.time()-started:.1f}s'); return 0
if __name__=='__main__': raise SystemExit(main())
