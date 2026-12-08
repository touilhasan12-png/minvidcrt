"""Procedural Minecraft-like fallback world using Blender Z as height."""
import bpy, random
import minecraft_materials as mc

def cube(x,y,z,size=1.0,name="block",mat="stone"):
    bpy.ops.mesh.primitive_cube_add(size=size,location=(x+size/2,y+size/2,z+size/2)); o=bpy.context.object; o.name=name; mc.apply(o,mat); return o

def build_stage():
    out=[]
    for x in range(-2,3):
      for y in range(-2,3): out.append(cube(x,y,0,mat="wood_planks"))
    for x in range(-2,3):
      for z in range(1,4): out.append(cube(x,-3,z,mat="wood_planks"))
    return out

def build_ground(radius=8):
    r=random.Random(42); out=[]
    for x in range(-radius,radius):
      for y in range(-radius,radius):
       if not(abs(x)<=2 and abs(y)<=2): out.append(cube(x,y,-1,mat=r.choice(["grass","grass","grass","dirt","stone"])))
    return out

def build_tree(x,y):
    out=[]
    for z in range(0,5): out.append(cube(x,y,z,mat="wood_log"))
    for dx in range(-2,3):
      for dy in range(-2,3):
       for z in range(3,6): out.append(cube(x+dx,y+dy,z,mat="leaves"))
    return out
