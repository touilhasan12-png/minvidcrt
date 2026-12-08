#!/usr/bin/env python3
"""Machine-readable final media checks."""
import argparse,json,subprocess,sys
from pathlib import Path
def probe(p):return json.loads(subprocess.check_output(['ffprobe','-v','error','-print_format','json','-show_format','-show_streams',p],text=True))
def main():
 p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--seconds',type=float,required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--report',default='outputs/acceptance/report.json');p.add_argument('--preview',action='store_true');a=p.parse_args();path=Path(a.video);rows=[{'check':'file_exists','pass':path.exists() and path.stat().st_size>10000,'detail':str(path)}]
 if path.exists():
  x=probe(str(path));vs=[s for s in x['streams'] if s['codec_type']=='video'];au=[s for s in x['streams'] if s['codec_type']=='audio'];rows += [{'check':'video','pass':bool(vs),'detail':str(len(vs))},{'check':'audio','pass':bool(au),'detail':str(len(au))}]
  if vs:rows.append({'check':'resolution','pass':int(vs[0]['width'])==a.width and int(vs[0]['height'])==a.height,'detail':f"{vs[0]['width']}x{vs[0]['height']}"})
  dur=float(x['format'].get('duration',0));rows.append({'check':'duration','pass':abs(dur-a.seconds)<=max(.6,a.seconds*.12),'detail':f'{dur:.2f}s'});rows.append({'check':'minimum_length','pass':a.preview or dur>=6,'detail':'preview exemption' if a.preview else f'{dur:.2f}s'})
 Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(rows,indent=2));
 for r in rows:print(f"[{'PASS' if r['pass'] else 'FAIL'}] {r['check']}: {r['detail']}")
 return 1 if any(not r['pass'] for r in rows) else 0
if __name__=='__main__':raise SystemExit(main())
