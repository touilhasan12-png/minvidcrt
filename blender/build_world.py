"""Procedural voxel world using one culled mesh instead of thousands of cube objects."""
import math, random
import bpy
from materials import get_material

TEMPLATES={
 'forest_village':{'ground':'grass','sub':'dirt','accent':'stone','trees':14,'houses':2,'water':True,'hills':1.4},
 'lava_cave':{'ground':'stone','sub':'black','accent':'lava','trees':0,'houses':0,'water':False,'hills':2.4,'lava_pool':True},
 'cozy_cabin':{'ground':'grass','sub':'dirt','accent':'wood','trees':8,'houses':1,'water':False,'hills':0.8},
 'desert_temple':{'ground':'sand','sub':'sand','accent':'stone','trees':2,'houses':1,'water':False,'hills':1.0},
 'snow_mountain':{'ground':'white','sub':'stone','accent':'stone','trees':10,'houses':0,'water':False,'hills':3.0},
 'deep_cave':{'ground':'stone','sub':'black','accent':'cyan_glow','trees':0,'houses':0,'water':True,'hills':2.0},
 'floating_islands':{'ground':'grass','sub':'dirt','accent':'stone','trees':6,'houses':0,'water':False,'hills':1.0,'floating':True},
 'abandoned_mine':{'ground':'dirt','sub':'stone','accent':'wood','trees':1,'houses':1,'water':False,'hills':1.2},
}
# Face corners are counter-clockwise when viewed from outside.
FACES=(
 ((1,0,0),((1,0,0),(1,1,0),(1,1,1),(1,0,1))),
 ((-1,0,0),((0,1,0),(0,0,0),(0,0,1),(0,1,1))),
 ((0,1,0),((1,1,0),(0,1,0),(0,1,1),(1,1,1))),
 ((0,-1,0),((0,0,0),(1,0,0),(1,0,1),(0,0,1))),
 ((0,0,1),((0,0,1),(1,0,1),(1,1,1),(0,1,1))),
 ((0,0,-1),((0,1,0),(1,1,0),(1,0,0),(0,0,0))),
)
class WorldBuilder:
 def __init__(self,palette,max_blocks=18000,seed=7):
  self.palette=palette; self.max_blocks=max_blocks; self.count=0; self.rng=random.Random(seed); self.height_map={}; self.blocks={}; self.collection=bpy.data.collections.new('World'); bpy.context.scene.collection.children.link(self.collection)
 def add_block(self,x,y,z,material_name):
  key=(int(x),int(y),int(z))
  if key not in self.blocks and self.count>=self.max_blocks: return None
  if key not in self.blocks: self.count+=1
  self.blocks[key]=str(material_name).lower(); return key
 def terrain_height(self,x,y,hills):
  return int(round((math.sin(x*.28)*math.cos(y*.23)+.5*math.sin(x*.11+1.3)*math.cos(y*.17-.7))*hills))
 def build(self,template_id,size=26):
  tpl=TEMPLATES.get(template_id,TEMPLATES['forest_village']); half=size//2; hills=tpl.get('hills',1.0)
  for x in range(-half,half):
   for y in range(-half,half):
    h=self.terrain_height(x,y,hills); self.height_map[(x,y)]=h; self.add_block(x,y,h,tpl['ground']); self.add_block(x,y,h-1,tpl['sub'])
  if tpl.get('water'): self._water(half)
  if tpl.get('lava_pool'): self._pool('lava')
  for _ in range(tpl.get('trees',0)): self._tree(half)
  for i in range(tpl.get('houses',0)): self._house(tpl,i)
  self.flush_mesh(); return self.collection
 def flush_mesh(self):
  verts=[]; polys=[]; mat_ids=[]; names=sorted(set(self.blocks.values())); mats=[get_material(n,self.palette) for n in names]; indices={n:i for i,n in enumerate(names)}
  for (x,y,z),material in self.blocks.items():
   for (dx,dy,dz),corners in FACES:
    if (x+dx,y+dy,z+dz) in self.blocks: continue
    base=len(verts); verts.extend([(x+cx,y+cy,z+cz) for cx,cy,cz in corners]); polys.append((base,base+1,base+2,base+3)); mat_ids.append(indices[material])
  mesh=bpy.data.meshes.new('VoxelWorldMesh'); mesh.from_pydata(verts,[],polys); mesh.materials.clear()
  for mat in mats: mesh.materials.append(mat)
  for poly,idx in zip(mesh.polygons,mat_ids): poly.material_index=idx; poly.use_smooth=False
  mesh.update(); obj=bpy.data.objects.new('VoxelWorld',mesh); self.collection.objects.link(obj)
  print(f'[voxelstory] optimized voxels: {self.count} blocks -> {len(polys)} visible quads, 1 object')
  return obj
 def ground_at(self,x,y): return self.height_map.get((int(x),int(y)),0)+1
 def _water(self,half):
  cx=self.rng.randint(-half+5,half-5); cy=self.rng.randint(-half+5,half-5)
  for x in range(cx-3,cx+4):
   for y in range(cy-3,cy+4):
    if (x-cx)**2+(y-cy)**2<=9: self.add_block(x,y,self.height_map.get((x,y),0),'water')
 def _pool(self,material):
  for x in range(-4,5):
   for y in range(-4,5):
    if abs(x)+abs(y)<=6: self.add_block(x,y,self.height_map.get((x,y),0),material)
 def _tree(self,half):
  x=self.rng.randint(-half+2,half-3); y=self.rng.randint(-half+2,half-3)
  if abs(x)<4 and abs(y)<5:return
  base=self.height_map.get((x,y),0)+1; trunk=self.rng.randint(3,5)
  for i in range(trunk): self.add_block(x,y,base+i,'wood')
  top=base+trunk
  for dx in range(-2,3):
   for dy in range(-2,3):
    for dz in range(3):
     if abs(dx)+abs(dy)+dz<=3:self.add_block(x+dx,y+dy,top+dz,'leaf')
 def _house(self,tpl,index):
  x0=7+index*9; y0=5+index*3; base=self.height_map.get((x0,y0),0)+1; w=d=5; height=4; wall=tpl.get('accent','wood')
  for dx in range(w):
   for dy in range(d):
    for dz in range(height):
     if (dx in (0,w-1) or dy in (0,d-1)) and not (dx==w//2 and dy==0 and dz<2): self.add_block(x0+dx,y0+dy,base+dz,wall)
  for dx in range(-1,w+1):
   for dy in range(-1,d+1): self.add_block(x0+dx,y0+dy,base+height,'stone')

def add_prop(obj_spec,palette,world_builder):
 pos=obj_spec.get('position',[0,1,-4]); x=float(pos[0]); y=float(pos[2]) if len(pos)>2 else 0.; ground=world_builder.ground_at(round(x),round(y)); z=ground+max(.5,float(pos[1]))
 bpy.ops.mesh.primitive_cube_add(size=1.,location=(x,y,z)); obj=bpy.context.active_object; obj.name=obj_spec.get('id','prop'); obj.data.materials.append(get_material(obj_spec.get('color','cyan_glow'),palette))
 if 'glow' in obj_spec.get('type',''):
  data=bpy.data.lights.new(f'{obj.name}_light','POINT'); data.energy=400; data.color=(.2,.9,1.); light=bpy.data.objects.new(f'{obj.name}_light',data); light.location=obj.location; bpy.context.scene.collection.objects.link(light)
 return obj
