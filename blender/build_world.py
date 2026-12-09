"""Procedural block-world fallback using linked meshes to minimize RAM and shader work."""
import bpy, random
import minecraft_materials as mc
_MESHES={}

def cube(x,y,z,size=1.0,name="block",mat="stone"):
    key=(float(size),mat)
    mesh=_MESHES.get(key)
    if mesh is None:
        bpy.ops.mesh.primitive_cube_add(size=size,location=(0,0,0))
        proto=bpy.context.object; mesh=proto.data; mesh.name=f"cube_{mat}_{size:g}"; mc.apply(proto,mat)
        bpy.data.objects.remove(proto,do_unlink=True); _MESHES[key]=mesh
    o=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(o);o.location=(x+size/2,y+size/2,z+size/2);return o

def build_stage():
    out=[]
    for x in range(-2,3):
      for y in range(-2,3): out.append(cube(x,y,0,mat="wood_planks"))
    for x in range(-2,3):
      for z in range(1,4): out.append(cube(x,-3,z,mat="wood_planks"))
    return out

def build_ground(radius=6):
    r=random.Random(42); out=[]
    for x in range(-radius,radius):
      for y in range(-radius,radius):
       if not(abs(x)<=2 and abs(y)<=2): out.append(cube(x,y,-1,mat=r.choice(["grass","grass","grass","dirt","stone"])))
    return out

def build_tree(x,y):
    out=[]
    for z in range(0,5): out.append(cube(x,y,z,mat="wood_log"))
    # Compact Minecraft-like canopy. Linked meshes keep memory low.
    for dx in range(-1,2):
      for dy in range(-1,2):
       for z in range(3,6): out.append(cube(x+dx,y+dy,z,mat="leaves"))
    return out
