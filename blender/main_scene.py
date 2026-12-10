"""Blender entry point: real VoxeLibre actors acting inside a cinematic voxel village."""
import sys, json, argparse, pathlib, os


def args():
    v = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--story', required=True); p.add_argument('--timeline', required=True); p.add_argument('--render-config', required=True)
    p.add_argument('--lipsync', default=''); p.add_argument('--output', required=True); p.add_argument('--preview-seconds', type=float, default=0)
    p.add_argument('--save-blend', default=''); p.add_argument('--luanti-motion', default=''); p.add_argument('--luanti-stage', default='')
    return p.parse_args(v)


a = args(); ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'blender'))
import bpy
from render_settings import setup
from compositor import setup_compositor
from lights import add_lights
from cameras import setup_camera
from build_world import build_stage, build_ground, build_tree, TREES
from import_luanti_world import spawn_story_actors, create_actor
from choreography import animate_story

story = json.loads(pathlib.Path(a.story).read_text()); timeline = json.loads(pathlib.Path(a.timeline).read_text()); cfg = json.loads(pathlib.Path(a.render_config).read_text())
fmt = story['meta']['format']; fps = int(fmt['fps']); end = int(timeline['total_frames'])
end = min(end, max(1, int(a.preview_seconds * fps))) if a.preview_seconds else end
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
scene.render.resolution_x = int(fmt['width']); scene.render.resolution_y = int(fmt['height']); scene.render.resolution_percentage = 100
scene.render.fps = fps; scene.frame_start = 1; scene.frame_end = end
setup(cfg, scene)

# The controlled village set is always the world. Luanti output is only a reference capture now,
# because its OBJ stage replaced the set with a flat brown box in earlier tests.
build_ground(); build_stage()
for x, y in TREES:
    build_tree(x, y)
print(f'[voxelstory] village set objects={len(scene.objects)}')

actors = spawn_story_actors(story)
if 'tnt' not in actors:
    t = create_actor('tnt', 'tnt'); t.location = (.15, -.2, 1.02); actors['tnt'] = t

world = bpy.data.worlds.new('BlueBlockSky'); world.use_nodes = True; scene.world = world
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.36, 0.60, 0.98, 1); bg.inputs['Strength'].default_value = .9
add_lights(scene)
story['_timeline_events'] = timeline.get('events', [])
setup_camera(story, scene, cfg, actors)
if os.getenv('MINVIDCRT_DISABLE_COMPOSITOR', '0') != '1':
    try:
        setup_compositor(scene, cfg)
    except Exception as exc:
        print(f'[voxelstory] compositor skipped: {exc}')

animate_story(actors, timeline, fps, end)

for ev in timeline.get('events', []):
    fr = max(1, int(ev.get('frame', 1)))
    if fr > scene.frame_end or ev.get('type') != 'tnt_explosion':
        continue
    from effects import explosion
    explosion((.65, .3, 1.5), fr)

if a.save_blend: bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
pathlib.Path(a.output).parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = a.output; scene.render.image_settings.file_format = 'FFMPEG'; scene.render.ffmpeg.format = 'MPEG4'; scene.render.ffmpeg.codec = 'H264'; scene.render.ffmpeg.constant_rate_factor = 'HIGH'
src = {k: v.get('asset_source', 'procedural') for k, v in actors.items()}
print(f'[voxelstory] actor sources={src}')
print(f'[voxelstory] rendering animated scene actors={list(actors)} frames={scene.frame_start}-{scene.frame_end}')
bpy.ops.render.render(animation=True)
