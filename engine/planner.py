"""Frame-accurate scene/dialogue/event timeline."""
WORDS_PER_SECOND=2.6; GAP=.45
def estimate(line,speed=1):return max(1.2,len(line.split())/(WORDS_PER_SECOND*speed)+.3)
def build_timeline(story):
 fmt=story['meta']['format'];fps=int(fmt['fps']);voices={c['id']:c.get('voice',{}) for c in story['characters']};cursor=0;scenes=[];lines=[];events=[]
 for sc in story['scenes']:
  start=cursor;end=start+float(sc['duration']);t=start+.6;sl=[]
  for i,d in enumerate(sc.get('dialogue',[])):
   dur=min(estimate(d['line'],float(voices.get(d['character'],{}).get('speed',1))),max(.8,end-.2-t))
   if t>=end-.2:break
   e={'scene_id':sc['id'],'index':i,'character':d['character'],'line':d['line'],'start':round(t,3),'end':round(t+dur,3),'start_frame':round(t*fps),'end_frame':round((t+dur)*fps),'audio_file':f"{sc['id']}_{i:02d}_{d['character']}.wav"};sl.append(e);lines.append(e);t+=dur+GAP
  se=[]
  for ev in sc.get('events',[]):
   x=dict(ev);x['absolute_time']=round(start+float(ev.get('time',0)),3);x['frame']=max(1,round(x['absolute_time']*fps));events.append(x);se.append(x)
  scenes.append({'id':sc['id'],'start':round(start,3),'end':round(end,3),'start_frame':round(start*fps),'end_frame':round(end*fps),'camera':sc['camera'],'location':sc['location'],'action':sc['action'],'lines':sl,'events':se});cursor=end
 return {'fps':fps,'width':int(fmt['width']),'height':int(fmt['height']),'orientation':fmt['orientation'],'total_seconds':round(cursor,3),'total_frames':round(cursor*fps),'scenes':scenes,'lines':lines,'events':events}
