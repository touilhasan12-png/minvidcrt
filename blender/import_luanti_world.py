"""Import Luanti stage/motion and build recognisable block-world actors.
Luanti uses X/Y-up/Z. Blender's OBJ importer converts Y-up to Blender Z-up.
"""
import bpy, json, pathlib
import minecraft_materials as mc


def import_stage(path):
    p=pathlib.Path(path)
    if not p.exists(): return None
    # Explicit source axes. Do not rotate again after import.
    bpy.ops.wm.obj_import(filepath=str(p), forward_axis='NEGATIVE_Z', up_axis='Y')
    selected=list(bpy.context.selected_objects)
    root=bpy.data.objects.new("LuantiStage",None); bpy.context.scene.collection.objects.link(root)
    for o in selected:
        o.parent=root
        if hasattr(o.data,"materials") and not o.data.materials: mc.apply(o,"wood_planks")
    return root


def _cube(name, size, loc, material, parent):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.parent=parent; mc.apply(o,material); return o


def _villager(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_legs',(0.62,0.42,0.75),(0,0,0.38),'dark',root)
    _cube(aid+'_robe',(0.86,0.50,1.05),(0,0,1.12),'villager',root)
    _cube(aid+'_head',(0.72,0.68,0.72),(0,-0.01,2.02),'skin',root)
    _cube(aid+'_nose',(0.18,0.24,0.30),(0,-0.43,1.96),'nose',root)
    _cube(aid+'_brow',(0.48,0.07,0.08),(0,-0.36,2.17),'dark',root)
    _cube(aid+'_eye_l',(0.09,0.07,0.09),(-0.17,-0.37,2.10),'eye',root)
    _cube(aid+'_eye_r',(0.09,0.07,0.09),(0.17,-0.37,2.10),'eye',root)
    # Folded arms, the instantly recognisable villager silhouette.
    _cube(aid+'_arm_l',(0.24,0.28,0.90),(-0.48,-0.04,1.25),'villager',root).rotation_euler[1]=-0.45
    _cube(aid+'_arm_r',(0.24,0.28,0.90),(0.48,-0.04,1.25),'villager',root).rotation_euler[1]=0.45
    _cube(aid+'_hands',(0.58,0.30,0.23),(0,-0.35,1.05),'skin',root)
    return root


def _chicken(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_body',(0.72,0.62,0.68),(0,0,0.56),'chicken',root)
    _cube(aid+'_head',(0.50,0.48,0.50),(0,-0.12,1.08),'chicken',root)
    _cube(aid+'_beak',(0.25,0.22,0.18),(0,-0.43,1.02),'beak',root)
    _cube(aid+'_wattle',(0.13,0.15,0.23),(0,-0.39,0.86),'red',root)
    _cube(aid+'_comb',(0.16,0.22,0.17),(0,-0.12,1.41),'red',root)
    _cube(aid+'_eye_l',(0.07,0.06,0.07),(-0.15,-0.37,1.14),'eye',root)
    _cube(aid+'_eye_r',(0.07,0.06,0.07),(0.15,-0.37,1.14),'eye',root)
    _cube(aid+'_wing_l',(0.12,0.48,0.42),(-0.41,0,0.60),'chicken_shadow',root)
    _cube(aid+'_wing_r',(0.12,0.48,0.42),(0.41,0,0.60),'chicken_shadow',root)
    _cube(aid+'_leg_l',(0.08,0.08,0.32),(-0.18,0,0.08),'beak',root)
    _cube(aid+'_leg_r',(0.08,0.08,0.32),(0.18,0,0.08),'beak',root)
    return root


def _tnt(aid):
    root=bpy.data.objects.new(aid,None); bpy.context.scene.collection.objects.link(root)
    _cube(aid+'_body',(0.9,0.9,0.9),(0,0,0.45),'tnt_side',root)
    _cube(aid+'_band',(0.92,0.92,0.23),(0,0,0.45),'tnt_top',root)
    return root


def _actor(aid):
    low=aid.lower()
    if 'chicken' in low: return _chicken(aid)
    if 'tnt' in low: return _tnt(aid)
    return _villager(aid)


def apply_motion(motion,fps=24):
    if isinstance(motion,str): motion=json.loads(pathlib.Path(motion).read_text())
    placed={}
    for aid,data in motion.items():
      frames=data.get("frames",[])
      if not frames: continue
      o=_actor(aid)
      for row in frames:
        p=row["pos"]; x=p.get("x",0) if isinstance(p,dict) else p[0]; up=p.get("y",0) if isinstance(p,dict) else p[1]; depth=p.get("z",0) if isinstance(p,dict) else p[2]
        fr=max(1,int(row["frame"])+1); o.location=(x,depth,up); o.rotation_euler[2]=-float(row.get("yaw",0)); o.keyframe_insert("location",frame=fr); o.keyframe_insert("rotation_euler",frame=fr)
      if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
          for kp in fc.keyframe_points: kp.interpolation='BEZIER'
      placed[aid]=o
    return placed
