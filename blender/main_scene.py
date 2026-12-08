"""Blender entry point for deterministic VoxelStory rendering."""
import argparse,json,os,sys,traceback,zlib
import bpy
SCRIPT_DIR=os.path.dirname(os.path.abspath(__file__)); sys.path.append(SCRIPT_DIR) if SCRIPT_DIR not in sys.path else None
import build_characters,build_world,cameras,lights,render_settings,compositor,animate_scene

def parse_args():
 argv=sys.argv; argv=argv[argv.index('--')+1:] if '--' in argv else []; p=argparse.ArgumentParser();
 p.add_argument('--story',required=True); p.add_argument('--timeline',required=True); p.add_argument('--render-config',required=True); p.add_argument('--lipsync'); p.add_argument('--output',required=True); p.add_argument('--save-blend'); p.add_argument('--preview-seconds',type=float,default=0.0); return p.parse_args(argv)
def load_json(path):
 with open(path,'r',encoding='utf-8') as f:return json.load(f)
def clear_scene(): bpy.ops.wm.read_factory_settings(use_empty=True)
def stable_seed(text):return zlib.crc32(str(text).encode())%9999
def main():
 a=parse_args(); story=load_json(a.story); timeline=load_json(a.timeline); cfg=load_json(a.render_config); lip=load_json(a.lipsync) if a.lipsync and os.path.exists(a.lipsync) else {}; root=os.path.dirname(SCRIPT_DIR); pp=os.path.join(root,'assets/materials/voxel_palette.json'); palette=load_json(pp) if os.path.exists(pp) else {}; fmt={k:timeline[k] for k in ('width','height','fps','orientation')}
 clear_scene(); scene=bpy.context.scene; scene.frame_start=1; scene.frame_end=max(2,int(timeline['total_frames']))
 if a.preview_seconds>0: scene.frame_end=min(scene.frame_end,max(2,int(a.preview_seconds*fmt['fps'])))
 backend=render_settings.configure_render(cfg,fmt,os.path.abspath(a.output)); print(f'[voxelstory] render backend: {backend}')
 wc=story['world']; lights.setup_world(wc.get('time_of_day','sunset'),wc.get('weather','clear'),int(cfg.get('quality',{}).get('max_shadow_lights',3)))
 builder=build_world.WorldBuilder(palette,int(cfg.get('quality',{}).get('max_blocks',18000)),stable_seed(story['meta']['title'])); builder.build(wc.get('template','forest_village')); print(f'[voxelstory] world blocks: {builder.count}')
 props={spec['id']:build_world.add_prop(spec,palette,builder) for spec in wc.get('objects',[])}; characters={}; positions=build_characters.stage_positions(len(story['characters']))
 for spec,(px,py) in zip(story['characters'],positions): characters[spec['id']]=build_characters.build_character(spec,palette,(px,py,builder.ground_at(round(px),round(py))))
 for plan in timeline['scenes']:
  action=animate_scene.apply_scene_actions(characters,plan,timeline['fps'],lip); focus=plan['camera'].get('focus'); target=characters[focus]['root'] if focus in characters else props.get(focus) or next(iter(characters.values()))['root']; preset=cameras.resolve_preset(plan['camera'].get('shot','wide_establishing'),plan['camera'].get('movement','slow_dolly_forward'),timeline['orientation']); cam=cameras.create_scene_camera(f"cam_{plan['id']}",target,preset,max(1,int(plan['start_frame'])+1),max(2,int(plan['end_frame']))); cameras.bind_camera_marker(scene,cam,int(plan['start_frame'])+1,plan['id']); scene.camera=scene.camera or cam; print(f"[voxelstory] scene {plan['id']} action={action} shot={preset.get('lens')}mm")
 try: compositor.setup_compositor(cfg.get('style',{}).get('color_grade','warm_contrast'),True)
 except Exception as exc: print(f'[voxelstory] WARNING compositor disabled: {exc}'); scene.use_nodes=False
 if a.save_blend:bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend))
 print(f"[voxelstory] rendering {scene.frame_end} frames at {fmt['width']}x{fmt['height']}"); bpy.ops.render.render(animation=True); print('[voxelstory] render finished')
if __name__=='__main__':
 try:main()
 except Exception:traceback.print_exc();sys.exit(1)
