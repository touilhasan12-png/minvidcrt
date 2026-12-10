#!/usr/bin/env python3
"""Final media checks. Full renders must contain video, audio and visible temporal motion."""
import argparse,json,subprocess,sys,tempfile
from pathlib import Path
def probe(p):return json.loads(subprocess.check_output(['ffprobe','-v','error','-print_format','json','-show_format','-show_streams',p],text=True))
def motion_score(path,seconds):
    # Compare sparse 160px grayscale frames; a near-zero score catches frozen outputs.
    with tempfile.TemporaryDirectory() as td:
        out=Path(td)/'%03d.pgm';subprocess.run(['ffmpeg','-loglevel','error','-i',str(path),'-vf',f'fps=1,scale=160:-1,format=gray','-frames:v',str(max(3,int(seconds))),str(out)],check=False)
        frames=sorted(Path(td).glob('*.pgm'))
        if len(frames)<2:return 0.0
        vals=[]
        for a,b in zip(frames,frames[1:]):
            aa=a.read_bytes().split(b'\n',3)[-1];bb=b.read_bytes().split(b'\n',3)[-1];n=min(len(aa),len(bb));vals.append(sum(abs(aa[i]-bb[i]) for i in range(n))/max(1,n))
        return sum(vals)/len(vals)
def main():
 p=argparse.ArgumentParser();p.add_argument('--video',required=True);p.add_argument('--seconds',type=float,required=True);p.add_argument('--width',type=int,required=True);p.add_argument('--height',type=int,required=True);p.add_argument('--report',default='outputs/acceptance/report.json');p.add_argument('--preview',action='store_true');a=p.parse_args();path=Path(a.video);rows=[{'check':'file_exists','pass':path.exists() and path.stat().st_size>10000,'detail':str(path)}]
 if path.exists():
  x=probe(str(path));vs=[s for s in x['streams'] if s['codec_type']=='video'];au=[s for s in x['streams'] if s['codec_type']=='audio'];rows += [{'check':'video','pass':bool(vs),'detail':str(len(vs))},{'check':'audio','pass':a.preview or bool(au),'detail':str(len(au))}]
  if vs:rows.append({'check':'resolution','pass':int(vs[0]['width'])==a.width and int(vs[0]['height'])==a.height,'detail':f"{vs[0]['width']}x{vs[0]['height']}"})
  dur=float(x['format'].get('duration',0));rows.append({'check':'duration','pass':abs(dur-a.seconds)<=max(.6,a.seconds*.12),'detail':f'{dur:.2f}s'});rows.append({'check':'minimum_length','pass':a.preview or dur>=6,'detail':'preview exemption' if a.preview else f'{dur:.2f}s'})
  score=motion_score(path,dur);rows.append({'check':'temporal_motion','pass':score>=1.2,'detail':f'mean_pixel_delta={score:.2f}'})
 Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(json.dumps(rows,indent=2));
 for r in rows:print(f"[{'PASS' if r['pass'] else 'FAIL'}] {r['check']}: {r['detail']}")
 return 1 if any(not r['pass'] for r in rows) else 0
if __name__=='__main__':raise SystemExit(main())
