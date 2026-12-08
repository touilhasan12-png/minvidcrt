"""Blender entry point. Imports Luanti stage/motion or builds a safe fallback."""
import sys,json,argparse,pathlib

def args():
 v=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
 p=argparse.ArgumentParser();p.add_argument('--story',required=True);p.add_argument('--timeline',required=True);p.add_argument('--render-config',required=True);p.add_argument('--lipsync',default='');p.add_argument('--output',required=True);p.add_argument('--preview-seconds',type=float,default=0);p.add_argument('--save-blend',default='');p.add_argument('--luanti-motion',default='');p.add_argument('--luanti-stage',default='');return p.parse_args(v)
a=args();ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'blender'))
import bpy
import minecraft_materials as mc
from render_settings import setup
from compositor import setup_compositor
from lights import add_lights
from cameras import setup_camera
story=json.loads(pathlib.Path(a.story).read_text());timeline=json.loads(pathlib.Path(a.timeline).read_text());cfg=json.loads(pathlib.Path(a.render_config).read_text())
fmt=story['meta']['format'];fps=int(fmt['fps']);end=int(timeline['total_frames']);end=min(end,max(1,int(a.preview_seconds*fps))) if a.preview_seconds else end
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.resolution_x=int(fmt['width']);scene.render.resolution_y=int(fmt['height']);scene.render.resolution_percentage=100;scene.render.fps=fps;scene.frame_start=1;scene.frame_end=end
setup(cfg,scene);actors={}
if a.luanti_stage and pathlib.Path(a.luanti_stage).exists():
 from import_luanti_world import import_stage,apply_motion
 import_stage(a.luanti_stage)
 if a.luanti_motion and pathlib.Path(a.luanti_motion).exists():
  from luanti.convert_motion import load,convert
  actors=apply_motion(convert(load(a.luanti_motion),fps),fps)
 print('[voxelstory] mode=luanti stage+motion')
else:
 from build_world import build_stage,build_ground,build_tree
 build_stage();build_ground()
 for x,y in [(-5,-5),(5,-5),(-6,4),(6,4)]:build_tree(x,y)
 print('[voxelstory] mode=procedural fallback')
world=bpy.data.worlds.new('BlockSky');world.use_nodes=True;scene.world=world;world.node_tree.nodes['Background'].inputs['Color'].default_value=mc._PALETTE['sky_top'];world.node_tree.nodes['Background'].inputs['Strength'].default_value=.8
add_lights(scene);setup_camera(story,scene,cfg);setup_compositor(scene,cfg)
# Use absolute timeline frames, not scene-local event times.
for ev in timeline.get('events',[]):
 if ev.get('type')=='tnt_explosion':
  from effects import explosion,add_smoke_volume
  tnt=actors.get('tnt');pos=tuple(tnt.location) if tnt else (0,-.8,1.5);fr=max(1,int(ev.get('frame',1)))
  explosion(pos,fr);add_smoke_volume(pos,fr+2)
if a.save_blend:bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
pathlib.Path(a.output).parent.mkdir(parents=True,exist_ok=True);scene.render.filepath=a.output;scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='MEDIUM';bpy.ops.render.render(animation=True)
