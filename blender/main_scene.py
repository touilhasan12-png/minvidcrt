"""Blender entry point: always creates a visible Minecraft-like scene."""
import sys,json,argparse,pathlib,os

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
from build_world import build_stage,build_ground,build_tree
from import_luanti_world import import_stage,apply_motion,spawn_story_actors
story=json.loads(pathlib.Path(a.story).read_text());timeline=json.loads(pathlib.Path(a.timeline).read_text());cfg=json.loads(pathlib.Path(a.render_config).read_text())
fmt=story['meta']['format'];fps=int(fmt['fps']);end=int(timeline['total_frames']);end=min(end,max(1,int(a.preview_seconds*fps))) if a.preview_seconds else end
bpy.ops.wm.read_factory_settings(use_empty=True);scene=bpy.context.scene;scene.render.resolution_x=int(fmt['width']);scene.render.resolution_y=int(fmt['height']);scene.render.resolution_percentage=100;scene.render.fps=fps;scene.frame_start=1;scene.frame_end=end
setup(cfg,scene)
# Always build the controlled stage. An imported OBJ may be added behind it, never instead of it.
build_stage();build_ground(radius=8)
for x,y in [(-6,5),(5,6)]:build_tree(x,y)
if a.luanti_stage and pathlib.Path(a.luanti_stage).exists():
    import_stage(a.luanti_stage);print('[voxelstory] imported Luanti stage')
actors={}
if a.luanti_motion and pathlib.Path(a.luanti_motion).exists():
    from luanti.convert_motion import load,convert
    actors=apply_motion(convert(load(a.luanti_motion),fps),fps)
if not actors: actors=spawn_story_actors(story)
# Guarantee TNT exists for the scripted explosion.
if 'tnt' not in actors:
    extra=spawn_story_actors({'characters':[]});actors['tnt']=extra['tnt']
world=bpy.data.worlds.new('BlueBlockSky');world.use_nodes=True;scene.world=world
bg=world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(0.40,0.64,0.95,1);bg.inputs['Strength'].default_value=.75
add_lights(scene);setup_camera(story,scene,cfg,actors)
if os.getenv('MINVIDCRT_DISABLE_COMPOSITOR','0')!='1':setup_compositor(scene,cfg)
# Scripted event animation.
for ev in timeline.get('events',[]):
    fr=max(1,int(ev.get('frame',1)))
    if fr>scene.frame_end:continue
    if ev.get('type')=='tnt_explosion':
        from effects import explosion
        tnt=actors.get('tnt');pos=tuple(tnt.location) if tnt else (0,-.15,1.45)
        if tnt:
            tnt.hide_render=False;tnt.keyframe_insert('hide_render',frame=max(1,fr-1));tnt.hide_render=True;tnt.keyframe_insert('hide_render',frame=fr+1)
        explosion((pos[0],pos[1],pos[2]+.45),fr)
    elif ev.get('type')=='chicken_fall_on_head':
        chicken=next((v for k,v in actors.items() if 'chicken' in k.lower()),None)
        villager=next((v for k,v in actors.items() if 'villager' in k.lower()),None)
        if chicken and villager:
            chicken.keyframe_insert('location',frame=max(1,fr-10));chicken.location=(villager.location.x,villager.location.y,villager.location.z+2.7);chicken.keyframe_insert('location',frame=fr)
if a.save_blend:bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
pathlib.Path(a.output).parent.mkdir(parents=True,exist_ok=True);scene.render.filepath=a.output;scene.render.image_settings.file_format='FFMPEG';scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='MEDIUM'
print(f'[voxelstory] rendering visible scene actors={list(actors)} frames={scene.frame_start}-{scene.frame_end}')
bpy.ops.render.render(animation=True)
