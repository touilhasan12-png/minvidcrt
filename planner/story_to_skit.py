#!/usr/bin/env python3
import argparse,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from planner.collision_guard import separate_actors
from planner.camera_planner import stage_camera
from planner.timing import clamp_duration

def make(story):
 fmt=story['meta']['format']; chars=story.get('characters',[]);actors=[]
 for i,c in enumerate(chars):
  typ=(c.get('type') or c.get('id') or 'villager').lower();typ='chicken' if 'chicken' in typ else 'villager'
  actors.append({'id':c['id'],'type':typ,'pos':[-.75+1.6*i,1.05,0],'yaw':180})
 if not actors:actors=[{'id':'villager','type':'villager','pos':[-.75,1.05,0],'yaw':180}]
 if not any(a['type']=='chicken' for a in actors):actors.append({'id':'chicken','type':'chicken','pos':[.85,1.05,0],'yaw':180})
 actors.append({'id':'tnt','type':'tnt','pos':[0,1.05,-.8],'yaw':0});actors=separate_actors(actors)
 events=[]
 for sc in story.get('scenes',[]):events.extend(sc.get('events') or [])
 if not events:events=[{'time':5.42,'type':'tnt_explosion','power':2.2},{'time':6.2,'type':'chicken_fall_on_head'}]
 duration=clamp_duration(fmt.get('duration_seconds',10.9),6,60)
 return {'duration':duration,'fps':fmt['fps'],'actors':actors,'events':events,'camera':stage_camera(fmt)}
def lua(obj):
 def val(v):
  if v is None:return 'nil'
  if isinstance(v,bool):return 'true' if v else 'false'
  if isinstance(v,(int,float)):return repr(v)
  if isinstance(v,str):return json.dumps(v)
  if isinstance(v,list):return '{'+','.join(val(x) for x in v)+'}'
  return '{'+','.join('['+json.dumps(str(k))+']='+val(x) for k,x in v.items())+'}'
 return 'return '+val(obj)+'\n'
def main():
 p=argparse.ArgumentParser();p.add_argument('--story',required=True);p.add_argument('--json-out',required=True);p.add_argument('--lua-out',required=True);a=p.parse_args();s=make(json.loads(pathlib.Path(a.story).read_text()));pathlib.Path(a.json_out).parent.mkdir(parents=True,exist_ok=True);pathlib.Path(a.json_out).write_text(json.dumps(s,indent=2));pathlib.Path(a.lua_out).write_text(lua(s));print(f"[planner] {len(s['actors'])} actors {len(s['events'])} events duration={s['duration']}")
if __name__=='__main__':main()
