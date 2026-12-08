#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, shutil, subprocess
from pathlib import Path

def _subtitle_expr(path: Path) -> str:
    value=str(path.resolve()).replace('\\','/').replace(':','\\:').replace("'","\\'")
    return f"subtitles='{value}':force_style='FontName=DejaVu Sans,FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00101010,BorderStyle=1,Outline=2,Shadow=1,Alignment=2,MarginV=55'"

def assemble(video, manifest, subtitles, output, burn_subtitles=True):
    video=Path(video); output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    if not shutil.which('ffmpeg'): raise RuntimeError('ffmpeg is not installed')
    items=json.loads(Path(manifest).read_text()) if manifest and Path(manifest).exists() else []
    cmd=['ffmpeg','-y','-i',str(video)]
    for item in items: cmd += ['-i',item['path']]
    filters=[]
    for i,item in enumerate(items,1):
        delay=max(0,int(float(item['start'])*1000)); filters.append(f'[{i}:a]adelay={delay}:all=1,volume=1.0[a{i}]')
    vout='0:v'
    if burn_subtitles and subtitles and Path(subtitles).exists() and Path(subtitles).stat().st_size:
        filters.append(f'[0:v]{_subtitle_expr(Path(subtitles))}[vout]'); vout='vout'
    if items:
        ins=''.join(f'[a{i}]' for i in range(1,len(items)+1)); filters.append(f'{ins}amix=inputs={len(items)}:duration=longest:dropout_transition=0[aout]')
    if filters: cmd += ['-filter_complex',';'.join(filters)]
    cmd += ['-map',f'[{vout}]' if vout=='vout' else '0:v:0']
    if items: cmd += ['-map','[aout]','-c:a','aac','-b:a','192k']
    else: cmd += ['-an']
    cmd += ['-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart','-shortest',str(output)]
    subprocess.run(cmd,check=True); return output

def main():
    p=argparse.ArgumentParser(); p.add_argument('--video',required=True); p.add_argument('--manifest'); p.add_argument('--subtitles'); p.add_argument('--output',required=True); p.add_argument('--no-burn-subtitles',action='store_true'); a=p.parse_args()
    assemble(a.video,a.manifest,a.subtitles,a.output,not a.no_burn_subtitles)
if __name__=='__main__': main()
