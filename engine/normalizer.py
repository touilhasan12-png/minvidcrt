"""Repair weak model JSON while preserving events needed by the factory."""
from __future__ import annotations
import copy,re
from engine.config import resolve_format
KNOWN={'forest_village','lava_cave','cozy_cabin','desert_temple','snow_mountain','deep_cave','floating_islands','abandoned_mine'}

def normalize_story(raw,cfg,fmt_override=None):
 s=copy.deepcopy(raw or {});meta=s.setdefault('meta',{});meta['title']=str(meta.get('title') or 'Untitled Block Story')[:120];meta['language']='en';meta['format']=resolve_format(cfg,s,**(fmt_override or {}));meta.setdefault('style',{'visual_style':'block-world comedy','tone':'family friendly'})
 chars=s.get('characters') or [{'id':'villager','name':'Villager','type':'villager'}];out=[]
 for i,c in enumerate(chars[:6]):
  cid=re.sub(r'[^A-Za-z0-9_-]','_',str(c.get('id') or c.get('name') or f'actor_{i}')).lower();v=dict(c.get('voice') or {});v.setdefault('type','old_male' if 'villager' in cid else 'young_male');v.setdefault('speed',1.0);v.setdefault('seed',42+i*81)
  out.append({'id':cid,'name':str(c.get('name') or cid.title())[:40],'type':str(c.get('type') or cid),'appearance':dict(c.get('appearance') or {}),'voice':v})
 s['characters']=out;ids={c['id'] for c in out}
 world=dict(s.get('world') or {});templ=str(world.get('template') or 'forest_village').lower().replace(' ','_');world['template']=templ if templ in KNOWN else 'forest_village';world.setdefault('time_of_day','noon');world.setdefault('weather','clear');world.setdefault('objects',[]);s['world']=world
 scenes=[];total=0.0;limit=float(cfg['video'].get('duration_limit_seconds',60))
 for i,sc in enumerate((s.get('scenes') or [])[:12]):
  if total>=limit:break
  d=[]
  for x in sc.get('dialogue') or []:
   line=str(x.get('line') or x.get('text') or '').strip();speaker=str(x.get('character') or x.get('speaker') or out[0]['id']).lower();speaker=speaker if speaker in ids else out[0]['id']
   if line:d.append({'character':speaker,'line':line[:240]})
  duration=max(2.0,min(30.0,float(sc.get('duration') or 6)));duration=min(duration,limit-total);cam=sc.get('camera') if isinstance(sc.get('camera'),dict) else {};cam={'shot':cam.get('shot') or cam.get('mode') or 'front_stage','movement':cam.get('movement') or 'slow_push_in','focus':cam.get('focus') or out[0]['id']}
  events=[]
  for ev in sc.get('events') or []:
   if not isinstance(ev,dict):continue
   typ=str(ev.get('type') or '');t=max(0.0,min(duration,float(ev.get('time',0))));e={'time':t,'type':typ}
   if typ=='tnt_explosion':e['power']=min(2.5,max(0.1,float(ev.get('power',2.2))))
   events.append(e)
  scenes.append({'id':str(sc.get('id') or f'scene_{i+1:02d}'),'duration':round(duration,3),'location':str(sc.get('location') or world['template']),'camera':cam,'action':str(sc.get('action') or 'Actors perform on a wooden stage.'),'dialogue':d,'events':events});total+=duration
 if not scenes:scenes=[{'id':'scene_01','duration':10.9,'location':'wooden_stage','camera':{'shot':'front_stage','movement':'slow_push_in','focus':out[0]['id']},'action':'A comic demonstration goes wrong.','dialogue':[],'events':[{'time':5.42,'type':'tnt_explosion','power':2.2},{'time':6.2,'type':'chicken_fall_on_head'}]}];total=10.9
 s['scenes']=scenes;meta['format']['duration_seconds']=round(total,3);s['music']=dict(s.get('music') or {'mood':'light comedy','volume':.12});subs=dict(s.get('subtitles') or {});s['subtitles']={'enabled':bool(subs.get('enabled',True)),'style':str(subs.get('style') or 'clean_white_with_shadow')};return s
