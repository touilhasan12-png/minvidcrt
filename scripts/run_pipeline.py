#!/usr/bin/env python3
"""MinVid factory: English JSON -> Luanti staging -> Blender T4 render -> MP4."""
from __future__ import annotations
import argparse,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from engine.config import load_config
from engine.normalizer import normalize_story
from engine.planner import build_timeline
from engine.subtitles import write_srt
from engine.validator import assert_valid,load_story_file
from scripts.make_audio import build_audio
from scripts.make_lipsync import build_lipsync
from scripts.assemble_video import assemble
EGL=Path('/usr/share/glvnd/egl_vendor.d/10_nvidia.json')
MARKERS=('egl_bad_match','egl error','llvmpipe','softpipe','swrast','mesa')
FRAME=re.compile(r'Fra:(\d+).*?Time:([0-9:.]+)',re.I)

def dump(p,o): p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,indent=2),encoding='utf-8')
def gpu_guard():
 if not shutil.which('nvidia-smi'): raise RuntimeError('فعّل GPU من Runtime > Change runtime type > T4 GPU')
 name=subprocess.check_output(['nvidia-smi','--query-gpu=name','--format=csv,noheader'],text=True).strip()
 if 'T4' not in name.upper(): raise RuntimeError(f'Tesla T4 إجباري؛ الموجود: {name}')
 print('[gpu]',name)
def blender_bin(v=None):
 for x in (v,os.getenv('BLENDER_BIN'),str(ROOT/'.tools/blender/blender'),shutil.which('blender')):
  if x and Path(x).exists(): return str(Path(x).resolve())
 raise RuntimeError('Blender missing; run scripts/install_colab.sh')
def env_gpu():
 e=os.environ.copy();e['__EGL_VENDOR_LIBRARY_FILENAMES']=str(EGL);e['__GLX_VENDOR_LIBRARY_NAME']='nvidia';e['LIBGL_ALWAYS_SOFTWARE']='0';e.pop('DISPLAY',None);return e
def sec(v):
 p=[float(x) for x in v.split(':')];return p[-1]+(p[-2]*60 if len(p)>1 else 0)+(p[-3]*3600 if len(p)>2 else 0)
def run_render(cmd,silent,eevee):
 silent.unlink(missing_ok=True); start=time.time(); bad=''; proc=subprocess.Popen(cmd,cwd=ROOT,env=env_gpu(),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
 assert proc.stdout is not None
 for line in proc.stdout:
  print(line,end='',flush=True); low=line.lower()
  marker=next((m for m in MARKERS if m in low),None)
  if marker: bad=f'software marker {marker}'
  m=FRAME.search(line)
  if eevee and m and int(m.group(1))>=2 and sec(m.group(2))>5: bad=f'frame {m.group(1)} took {sec(m.group(2)):.2f}s'
  if bad: proc.kill();break
 proc.wait(); return proc.returncode,(silent if silent.exists() and silent.stat().st_size else None),time.time()-start,bad

def main():
 p=argparse.ArgumentParser();p.add_argument('--script',required=True);p.add_argument('--config',default='config.yaml');p.add_argument('--output',default='outputs/final/final_video.mp4');p.add_argument('--profile',choices=['eevee_fast','eevee_cinematic','cycles_optix','cycles_quality'],default='eevee_cinematic');p.add_argument('--orientation',choices=['vertical','horizontal','square']);p.add_argument('--width',type=int);p.add_argument('--height',type=int);p.add_argument('--fps',type=int);p.add_argument('--preview',action='store_true');p.add_argument('--preview-seconds',type=float,default=3);p.add_argument('--skip-luanti',action='store_true');p.add_argument('--skip-audio',action='store_true');p.add_argument('--blender');p.add_argument('--save-blend');a=p.parse_args()
 gpu_guard(); cfg=load_config(a.config,a.profile)
 if str(cfg['render'].get('engine','')).upper().startswith('BLENDER_EEVEE') and not EGL.exists(): raise RuntimeError('10_nvidia.json missing; rerun install cell')
 overrides={k:v for k,v in {'orientation':a.orientation,'width':a.width,'height':a.height,'fps':a.fps}.items() if v is not None}
 story=normalize_story(load_story_file(a.script),cfg,overrides);assert_valid(story);timeline=build_timeline(story)
 out=ROOT/'outputs'; normalized=out/'normalized_story.json';tp=out/'timeline.json';rcfg=out/'render_config.json';manifest=out/'audio_manifest.json';lip=out/'lipsync/lipsync.json';srt=out/'subtitles/subtitles.srt';silent=out/'renders/silent.mp4'
 dump(normalized,story);dump(tp,timeline);dump(rcfg,cfg);write_srt(timeline,story,srt)
 if a.skip_audio: dump(manifest,[]);dump(lip,{})
 else:
  audio=build_audio(story,timeline,out/'audio');dump(manifest,audio);dump(lip,build_lipsync(audio))
 luanti=out/'luanti'; motion=luanti/'motion.jsonl'; stage=luanti/'stage.obj'
 if not a.skip_luanti:
  skit=luanti/'skit.json';gen=ROOT/'luanti/mods/minvid_skit/generated_skit.lua';luanti.mkdir(parents=True,exist_ok=True)
  subprocess.run([sys.executable,str(ROOT/'planner/story_to_skit.py'),'--story',str(normalized),'--json-out',str(skit),'--lua-out',str(gen)],check=True)
  duration=a.preview_seconds if a.preview else float(timeline['total_seconds']); fmt=story['meta']['format']
  try:
   subprocess.run(['bash',str(ROOT/'luanti/run_headless.sh'),str(skit),str(luanti),str(fmt['width']),str(fmt['height']),str(fmt['fps']),str(duration)],check=True)
  except subprocess.CalledProcessError as e:
   print(f'[luanti] staging failed ({e.returncode}); continuing with procedural Blender fallback')
 def command():
  c=[blender_bin(a.blender),'-b','--factory-startup','--python-exit-code','1','-P',str(ROOT/'blender/main_scene.py'),'--','--story',str(normalized),'--timeline',str(tp),'--render-config',str(rcfg),'--lipsync',str(lip),'--output',str(silent)]
  if motion.exists():c+=['--luanti-motion',str(motion)]
  if stage.exists():c+=['--luanti-stage',str(stage)]
  if a.preview:c+=['--preview-seconds',str(a.preview_seconds)]
  if a.save_blend:c+=['--save-blend',a.save_blend]
  return c
 eevee=str(cfg['render'].get('engine','')).upper().startswith('BLENDER_EEVEE');print(f"[render] profile={a.profile} engine={cfg['render']['engine']}")
 rc,file,elapsed,bad=run_render(command(),silent,eevee)
 if (rc or not file or bad) and eevee:
  print(f'[render] Eevee rejected ({bad or rc}); retry Cycles OptiX + GPU OIDN')
  cfg=load_config(a.config,'cycles_optix');dump(rcfg,cfg);rc,file,elapsed,bad=run_render(command(),silent,False)
 if rc or not file: raise RuntimeError(f'Blender failed; exit={rc}, reason={bad}')
 final=assemble(silent,manifest,srt,a.output,story['subtitles']['enabled']);expected=a.preview_seconds if a.preview else timeline['total_seconds'];fmt=story['meta']['format']
 acc=[sys.executable,str(ROOT/'scripts/acceptance.py'),'--video',str(final),'--seconds',str(expected),'--width',str(fmt['width']),'--height',str(fmt['height']),'--report',str(out/'acceptance/report.json')]
 if a.preview: acc.append('--preview')
 ar=subprocess.run(acc)
 if ar.returncode: print('[acceptance] warning: media checks failed; video was still written, see outputs/acceptance/report.json')
 print(f'[done] {final} render={elapsed:.1f}s');return 0
if __name__=='__main__':raise SystemExit(main())
