"""Import Luanti OBJ and map Luanti (X,Y-up,Z) to Blender (X,Y,Z-up)."""
import bpy, json, math, pathlib
import minecraft_materials as mc

def import_stage(path):
    p=pathlib.Path(path)
    if not p.exists(): return None
    bpy.ops.wm.obj_import(filepath=str(p)); selected=list(bpy.context.selected_objects)
    root=bpy.data.objects.new("LuantiStage",None); bpy.context.scene.collection.objects.link(root)
    for o in selected:
        o.parent=root; o.rotation_euler[0]=math.radians(90)
        if hasattr(o.data,"materials") and not o.data.materials: mc.apply(o,"wood_planks")
    return root

def apply_motion(motion,fps=24):
    if isinstance(motion,str): motion=json.loads(pathlib.Path(motion).read_text())
    placed={}
    for aid,data in motion.items():
      frames=data.get("frames",[])
      if not frames: continue
      bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.name=aid
      typ="villager" if "villager" in aid else "chicken" if "chicken" in aid else "tnt_side"; mc.apply(o,typ)
      o.scale=(.38,.38,.9) if typ=="villager" else ((.45,.45,.45) if typ=="chicken" else (.5,.5,.5))
      for row in frames:
        p=row["pos"]; x=p.get("x",0) if isinstance(p,dict) else p[0]; up=p.get("y",0) if isinstance(p,dict) else p[1]; depth=p.get("z",0) if isinstance(p,dict) else p[2]
        fr=max(1,int(row["frame"])+1); o.location=(x,depth,up); o.rotation_euler[2]=-float(row.get("yaw",0)); o.keyframe_insert("location",frame=fr); o.keyframe_insert("rotation_euler",frame=fr)
      placed[aid]=o
    return placed
