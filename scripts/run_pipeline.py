#!/usr/bin/env python3
"""VoxelStory pipeline: English JSON -> voxel cinematic MP4, GPU only."""
from __future__ import annotations
import argparse,json,os,re,shutil,subprocess,sys,time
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

EGL_JSON=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json');EGL_DIR=EGL_JSON.parent
EGL_PAYLOAD='{\n    "file_format_version" : "1.0.0",\n    "ICD" : {\n        "library_path" : "libEGL_nvidia.so.0"\n    }\n}\n'
EEVEE_ENGINES={'BLENDER_EEVEE','BLENDER_EEVEE_NEXT','EEVEE','EEVEE_NEXT'}
# DISPLAY is deliberately NOT tested: modern Blender supports headless EGL.
CPU_FALLBACK_MARKERS=('egl_bad_match','egl error','llvmpipe','softpipe','swrast','mesa')
FRAME_RE=re.compile(r'Fra:(\d+).*?Time:([0-9:.]+)',re.IGNORECASE)
EEVEE_MAX_WARM_FRAME_SECONDS=5.0

def dump(path,obj):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def blender_bin(explicit=None):
 for p in [explicit,os.getenv('BLENDER_BIN'),str(ROOT/'.tools/blender/blender'),shutil.which('blender')]:
  if p and Path(p).exists():return str(Path(p).resolve())
 raise RuntimeError('Blender not found. Run: bash scripts/install_colab.sh')
def gpu_guard(force=True):
 if shutil.which('nvidia-smi'):
  name=subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip();print('[gpu]',name)
  if force and 'T4' not in name.upper():raise RuntimeError(f'Tesla T4 is required; detected: {name}')
  return name
 if force:raise RuntimeError('NVIDIA GPU not detected. In Colab: Runtime > Change runtime type > T4 GPU.')
def ensure_egl():
 if not EGL_JSON.exists():
  try:EGL_JSON.parent.mkdir(parents=True,exist_ok=True);EGL_JSON.write_text(EGL_PAYLOAD,encoding='utf-8')
  except PermissionError:
   subprocess.run(['sudo','mkdir','-p',str(EGL_JSON.parent)],check=False);subprocess.run(['sudo','tee',str(EGL_JSON)],input=EGL_PAYLOAD,text=True,stdout=subprocess.DEVNULL,check=False)
 files=sorted(p.name for p in EGL_DIR.glob('*.json')) if EGL_DIR.exists() else [];print('[gpu] EGL vendor files:',files or 'NONE')
 if '10_nvidia.json' not in files:raise RuntimeError('NVIDIA EGL registration failed: 10_nvidia.json is missing.')
def gpu_env():
 env=os.environ.copy();env['__EGL_VENDOR_LIBRARY_FILENAMES']=str(EGL_JSON);env['__GLX_VENDOR_LIBRARY_NAME']='nvidia';env['LIBGL_ALWAYS_SOFTWARE']='0';env['VOXELSTORY_FORCE_GPU']='1';env.pop('DISPLAY',None);return env
def parse_blender_time(value):
 try:
  parts=[float(x) for x in value.split(':')]
  return parts[0]*3600+parts[1]*60+parts[2] if len(parts)==3 else parts[0]*60+parts[1] if len(parts)==2 else parts[0]
 except (ValueError,IndexError):return 0.0
def find_render(silent,started):
 if silent.exists() and silent.stat().st_size>0:return silent
 fresh=[p for p in silent.parent.glob(silent.stem+'*') if p.suffix.lower() in {'.mp4','.mkv','.mov','.avi'} and p.stat().st_mtime>=started-1 and p.stat().st_size>0]
 if not fresh:return None
 best=max(fresh,key=lambda p:p.stat().st_mtime)
 if best!=silent:shutil.move(str(best),str(silent))
 return silent
def run_blender(cmd,silent,is_eevee=False,abort_on_cpu=True):
 """First Eevee frame may compile shaders; from frame 2, >5 s rejects GPU path."""
 started=time.time();bad=False;reason=''
 proc=subprocess.Popen(cmd,cwd=ROOT,env=gpu_env(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 for line in proc.stdout:
  sys.stdout.write(line);sys.stdout.flush();low=line.lower();marker=next((m for m in CPU_FALLBACK_MARKERS if m in low),None)
  if marker:bad=True;reason=f'software marker: {marker}'
  if is_eevee:
   match=FRAME_RE.search(line)
   if match and int(match.group(1))>=2:
    seconds=parse_blender_time(match.group(2))
    if seconds>EEVEE_MAX_WARM_FRAME_SECONDS:bad=True;reason=f'frame {match.group(1)} exceeded 5s ({seconds:.2f}s)'
  if abort_on_cpu and bad:
   print(f'\n[gpu] Eevee GPU verification failed: {reason}. Stopping.',file=sys.stderr);proc.kill();break
 proc.wait();return proc.returncode,find_render(silent,started),time.time()-started,bad,reason
def main():
 p=argparse.ArgumentParser(description='Generate a voxel cinematic from English JSON (GPU only)')
 p.add_argument('--script',required=True);p.add_argument('--config',default=str(ROOT/'config.yaml'));p.add_argument('--output',default=str(ROOT/'outputs/final/final_video.mp4'));p.add_argument('--profile',choices=['eevee_fast','eevee_cinematic','cycles_optix','cycles_quality']);p.add_argument('--orientation',choices=['vertical','horizontal','square']);p.add_argument('--width',type=int);p.add_argument('--height',type=int);p.add_argument('--fps',type=int);p.add_argument('--blender');p.add_argument('--preview',action='store_true');p.add_argument('--preview-seconds',type=float,default=3.0);p.add_argument('--skip-audio',action='store_true');p.add_argument('--save-blend');p.add_argument('--allow-cpu',action='store_true');p.add_argument('--no-fallback',action='store_true');a=p.parse_args();started=time.time();cfg=load_config(a.config,a.profile)
 if a.allow_cpu:cfg['render']['force_gpu']=False
 gpu_guard(bool(cfg['render'].get('force_gpu',True)));is_eevee=str(cfg['render'].get('engine','')).upper() in EEVEE_ENGINES
 if is_eevee:ensure_egl()
 raw=load_story_file(a.script);overrides={k:v for k,v in {'orientation':a.orientation,'width':a.width,'height':a.height,'fps':a.fps}.items() if v is not None};story=normalize_story(raw,cfg,overrides);assert_valid(story);timeline=build_timeline(story)
 out=ROOT/'outputs';normalized=out/'normalized_story.json';tp=out/'timeline.json';rcfg=out/'render_config.json';manifestp=out/'audio_manifest.json';lipp=out/'lipsync/lipsync.json';srt=out/'subtitles/subtitles.srt';silent=out/'renders/silent.mp4';dump(normalized,story);dump(tp,timeline);dump(rcfg,cfg);write_srt(timeline,story,srt);manifest=[]
 if not a.skip_audio:manifest=build_audio(story,timeline,out/'audio');dump(manifestp,manifest);dump(lipp,build_lipsync(manifest))
 else:dump(manifestp,[]);dump(lipp,{})
 silent.parent.mkdir(parents=True,exist_ok=True);silent.unlink(missing_ok=True)
 def build_cmd():
  cmd=[blender_bin(a.blender),'-b','--factory-startup','--python-exit-code','1','-P',str(ROOT/'blender/main_scene.py'),'--','--story',str(normalized),'--timeline',str(tp),'--render-config',str(rcfg),'--lipsync',str(lipp),'--output',str(silent)]
  if a.preview:cmd+=['--preview-seconds',str(a.preview_seconds)]
  if a.save_blend:cmd+=['--save-blend',a.save_blend]
  return cmd
 print(f"[render] profile={cfg['quality']['profile']} engine={cfg['render']['engine']}");rc,file,elapsed,bad,reason=run_blender(build_cmd(),silent,is_eevee,not a.allow_cpu)
 if (rc!=0 or file is None or bad) and is_eevee and not a.no_fallback:
  print(f'\n[render] Eevee GPU path rejected ({reason or f"exit {rc}"}). Retrying with Cycles + OptiX + GPU OIDN.',file=sys.stderr);cfg=load_config(a.config,'cycles_optix');dump(rcfg,cfg);silent.unlink(missing_ok=True);print(f"[render] profile={cfg['quality']['profile']} engine={cfg['render']['engine']}");rc,file,elapsed,bad,reason=run_blender(build_cmd(),silent,False,not a.allow_cpu)
 if rc!=0 or file is None:print(f'\n[error] Blender produced no video (exit {rc}); FFmpeg skipped.',file=sys.stderr);return 2
 frames=max(1,int(timeline['total_frames']) if not a.preview else int(a.preview_seconds*timeline['fps']));print(f'[render] silent video: {silent} ({silent.stat().st_size/1e6:.1f} MB) in {elapsed:.1f}s | {elapsed/frames:.2f}s per frame');final=assemble(silent,manifestp,srt,a.output,burn_subtitles=story['subtitles']['enabled']);print(f'[done] {final} | {time.time()-started:.1f}s');return 0
if __name__=='__main__':raise SystemExit(main())
