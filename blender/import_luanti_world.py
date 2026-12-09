"""Luanti stage import plus visible block-world actors."""
import bpy, json, pathlib
import minecraft_materials as mc


def import_stage(path):
    p=pathlib.Path(path)
    if not p.exists(): return None
    bpy.ops.wm.obj_import(filepath=str(p), forward_axis='NEGATIVE_Z', up_axis='Y')
    selected=list(bpy.context.selected_objects)
    root=bpy.data.objects.new('LuantiStage',None); bpy.context.scene.collection.objects.link(root)
    for o in selected:
        o.parent=root
        if hasattr(o.data,'materials') and not o.data.materials: mc.apply(o,'wood_planks')
    return root


def _cube(name,size,loc,material,parent):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.parent=parent; mc.apply(o,material); return o


def _villager(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_legs',(.62,.42,.75),(0,0,.38),'dark',root)
    _cube(aid+'_robe',(.86,.50,1.05),(0,0,1.12),'villager',root)
    _cube(aid+'_head',(.76,.70,.76),(0,-.01,2.02),'skin',root)
    _cube(aid+'_nose',(.19,.25,.31),(0,-.45,1.96),'nose',root)
    _cube(aid+'_brow',(.50,.075,.09),(0,-.38,2.19),'dark',root)
    _cube(aid+'_eye_l',(.10,.075,.10),(-.18,-.39,2.10),'eye',root)
    _cube(aid+'_eye_r',(.10,.075,.10),(.18,-.39,2.10),'eye',root)
    _cube(aid+'_arm_l',(.24,.28,.90),(-.48,-.04,1.25),'villager',root).rotation_euler[1]=-.45
    _cube(aid+'_arm_r',(.24,.28,.90),(.48,-.04,1.25),'villager',root).rotation_euler[1]=.45
    _cube(aid+'_hands',(.58,.30,.23),(0,-.36,1.05),'skin',root)
    return root


def _chicken(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_body',(.72,.62,.68),(0,0,.56),'chicken',root)
    _cube(aid+'_head',(.50,.48,.50),(0,-.12,1.08),'chicken',root)
    _cube(aid+'_beak',(.25,.22,.18),(0,-.43,1.02),'beak',root)
    _cube(aid+'_wattle',(.13,.15,.23),(0,-.39,.86),'red',root)
    _cube(aid+'_comb',(.16,.22,.17),(0,-.12,1.41),'red',root)
    _cube(aid+'_eye_l',(.07,.06,.07),(-.15,-.37,1.14),'eye',root)
    _cube(aid+'_eye_r',(.07,.06,.07),(.15,-.37,1.14),'eye',root)
    _cube(aid+'_wing_l',(.12,.48,.42),(-.41,0,.60),'chicken_shadow',root)
    _cube(aid+'_wing_r',(.12,.48,.42),(.41,0,.60),'chicken_shadow',root)
    _cube(aid+'_leg_l',(.08,.08,.32),(-.18,0,.08),'beak',root)
    _cube(aid+'_leg_r',(.08,.08,.32),(.18,0,.08),'beak',root)
    return root


def _tnt(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_body',(.9,.9,.9),(0,0,.45),'tnt_side',root)
    _cube(aid+'_band',(.92,.92,.23),(0,-.465,.45),'tnt_top',root)
    return root


def create_actor(aid, actor_type='villager'):
    low=(actor_type+' '+aid).lower()
    if 'chicken' in low: return _chicken(aid)
    if 'tnt' in low: return _tnt(aid)
    return _villager(aid)


def spawn_story_actors(story):
    actors={}; chars=story.get('characters',[])
    # Fixed stage positions guarantee every actor appears in camera.
    positions=[(-1.05,0.0,1.02),(1.05,.10,1.02),(0.0,1.10,1.02)]
    for i,c in enumerate(chars[:3]):
        aid=c.get('id',f'actor_{i}'); o=create_actor(aid,c.get('type',aid)); o.location=positions[i]; actors[aid]=o
    if not any('chicken' in k.lower() for k in actors):
        o=create_actor('chicken','chicken');o.location=(1.05,.10,1.02);actors['chicken']=o
    if not any('tnt' in k.lower() for k in actors):
        o=create_actor('tnt','tnt');o.location=(0.15,-.15,1.02);actors['tnt']=o
    print('[voxelstory] visible actors:',[(k,tuple(round(v,2) for v in o.location)) for k,o in actors.items()])
    return actors


def apply_motion(motion,fps=24):
    if isinstance(motion,str): motion=json.loads(pathlib.Path(motion).read_text())
    placed={}
    # Recenter Luanti coordinates around the first actor so raw world positions cannot leave camera.
    origin=None
    for aid,data in motion.items():
        frames=data.get('frames',[])
        if frames and origin is None:
            p=frames[0]['pos']; origin=(p.get('x',0),p.get('y',0),p.get('z',0)) if isinstance(p,dict) else tuple(p)
    origin=origin or (0,0,0)
    for index,(aid,data) in enumerate(motion.items()):
        frames=data.get('frames',[])
        if not frames: continue
        o=create_actor(aid,aid)
        for row in frames:
            p=row['pos'];x=p.get('x',0) if isinstance(p,dict) else p[0];up=p.get('y',0) if isinstance(p,dict) else p[1];depth=p.get('z',0) if isinstance(p,dict) else p[2]
            fr=max(1,int(row['frame'])+1)
            o.location=(x-origin[0], depth-origin[2], 1.02+up-origin[1]);o.rotation_euler[2]=-float(row.get('yaw',0))
            o.keyframe_insert('location',frame=fr);o.keyframe_insert('rotation_euler',frame=fr)
        placed[aid]=o
    return placed
