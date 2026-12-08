#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine.config import load_config
from engine.normalizer import normalize_story
from engine.planner import build_timeline
from engine.subtitles import write_srt
from engine.validator import assert_valid,load_story_file
from scripts.make_audio import build_audio
from scripts.make_lipsync import build_lipsync
from scripts.assemble_video import assemble

def dump(path,obj):path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def blender_bin(explicit=None):
 for p in [explicit,os.getenv('BLENDER_BIN'),str(ROOT/'.tools/blender/blender'),shutil.which('blender')]:
  if p and Path(p).exists():return str(Path(p).resolve())
 raise RuntimeError('Blender not found. Run: bash scripts/install_colab.sh')
def gpu_guard(force=True):
 if shutil.which('nvidia-smi'):
  print('[gpu]',subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip());return
 if force:raise RuntimeError('NVIDIA GPU not detected. Enable a T4 GPU runtime in Colab.')
def find_render(silent,started):
 if silent.exists() and silent.stat().st_size>0:return silent
 fresh=[p for p in silent.parent.glob(silent.stem+'*') if p.suffix.lower() in {'.mp4','.mkv','.mov','.avi'} and p.stat().st_mtime>=started-1 and p.stat().st_size>0]
 if not fresh:return None
 best=max(fresh,key=lambda p:p.stat().st_mtime)
 if best!=silent:shutil.move(str(best),str(silent))
 return silent
def render(cmd,silent):
 started=time.time();rc=subprocess.run(cmd,cwd=ROOT).returncode
 return rc,find_render(silent,started),time.time()-started
def main():
 p=argparse.ArgumentParser(description='Generate a voxel cinematic from English JSON');p.add_argument('--script',required=True);p.add_argument('--config',default=str(ROOT/'config.yaml'));p.add_argument('--output',default=str(ROOT/'outputs/final/final_video.mp4'));p.add_argument('--profile',choices=['eevee_fast','eevee_cinematic','cycles_optix','cycles_quality']);p.add_argument('--orientation',choices=['vertical','horizontal','square']);p.add_argument('--width',type=int);p.add_argument('--height',type=int);p.add_argument('--fps',type=int);p.add_argument('--blender');p.add_argument('--preview',action='store_true');p.add_argument('--preview-seconds',type=float,default=3.0);p.add_argument('--skip-audio',action='store_true');p.add_argument('--save-blend');p.add_argument('--allow-cpu',action='store_true');p.add_argument('--allow-headless-eevee',action='store_true',help='Permit Eevee without DISPLAY; may silently use slow software rendering');a=p.parse_args();started=time.time();cfg=load_config(a.config,a.profile)
 if a.allow_cpu:cfg['render']['force_gpu']=False
 if cfg['render']['engine']=='BLENDER_EEVEE_NEXT' and not os.environ.get('DISPLAY') and not a.allow_headless_eevee:
  print('[render] Headless runtime detected: Eevee needs EGL/OpenGL and may fall back to CPU. Switching to Cycles/OptiX.')
  cfg=load_config(a.config,'cycles_optix')
 gpu_guard(bool(cfg['render'].get('force_gpu',True)));raw=load_story_file(a.script);overrides={k:v for k,v in {'orientation':a.orientation,'width':a.width,'height':a.height,'fps':a.fps}.items() if v is not None};story=normalize_story(raw,cfg,overrides);assert_valid(story);timeline=build_timeline(story)
 out=ROOT/'outputs';normalized=out/'normalized_story.json';tp=out/'timeline.json';rcfg=out/'render_config.json';manifestp=out/'audio_manifest.json';lipp=out/'lipsync/lipsync.json';srt=out/'subtitles/subtitles.srt';silent=out/'renders/silent.mp4';dump(normalized,story);dump(tp,timeline);dump(rcfg,cfg);write_srt(timeline,story,srt);manifest=[]
 if not a.skip_audio:manifest=build_audio(story,timeline,out/'audio');dump(manifestp,manifest);dump(lipp,build_lipsync(manifest))
 else:dump(manifestp,[]);dump(lipp,{})
 silent.parent.mkdir(parents=True,exist_ok=True);silent.unlink(missing_ok=True);cmd=[blender_bin(a.blender),'-b','--python-exit-code','1','-P',str(ROOT/'blender/main_scene.py'),'--','--story',str(normalized),'--timeline',str(tp),'--render-config',str(rcfg),'--lipsync',str(lipp),'--output',str(silent)]
 if a.preview:cmd+=['--preview-seconds',str(a.preview_seconds)]
 if a.save_blend:cmd+=['--save-blend',a.save_blend]
 print(f"[render] profile={cfg['quality']['profile']} engine={cfg['render']['engine']}");res,file,elapsed=render(cmd,silent)
 if res!=0 or file is None:print(f'\n[error] Blender failed or wrote no video (exit {res}); FFmpeg skipped.',file=sys.stderr);return 2
 print(f'[render] silent video: {silent} ({silent.stat().st_size/1e6:.1f} MB) in {elapsed:.1f}s');final=assemble(silent,manifestp,srt,a.output,burn_subtitles=story['subtitles']['enabled']);print(f'[done] {final} | {time.time()-started:.1f}s');return 0
if __name__=='__main__':raise SystemExit(main())
