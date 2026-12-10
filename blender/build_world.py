"""Detailed voxel village set built with shared meshes for fast Eevee rendering."""
import bpy
import minecraft_materials as mc

_MESHES = {}

def cube(x, y, z, size=1.0, name='block', mat='stone', scale=None):
    dims = tuple(scale or (size, size, size))
    key = (dims, mat)
    mesh = _MESHES.get(key)
    if mesh is None:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        proto = bpy.context.object; proto.dimensions = dims
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mesh = proto.data; mesh.name = f'vm_{mat}_{len(_MESHES)}'; mc.apply(proto, mat)
        bpy.data.objects.remove(proto, do_unlink=True); _MESHES[key] = mesh
    obj = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(obj)
    obj.location = (x + dims[0]/2, y + dims[1]/2, z + dims[2]/2)
    return obj

def _house(x, y, w=5, d=4, h=3):
    out=[]
    for ix in range(w):
        for iy in range(d): out.append(cube(x+ix,y+iy,0,name='house_floor',mat='wood_planks'))
    for iz in range(1,h+1):
        for ix in range(w):
            for iy in (0,d-1):
                if not (iy==0 and ix in (w//2,w//2+1) and iz<3):
                    out.append(cube(x+ix,y+iy,iz,name='house_wall',mat='wood_planks'))
        for iy in range(1,d-1):
            for ix in (0,w-1): out.append(cube(x+ix,y+iy,iz,name='house_wall',mat='cobblestone' if iz==1 else 'wood_planks'))
    for ix in range(-1,w+1):
        for iy in range(-1,d+1):
            roof_z=h+1 + (1 if ix in (1,w-2) else 0)
            if iy in (-1,d): out.append(cube(x+ix,y+iy,roof_z,name='roof',mat='wood_log'))
    return out

def build_stage():
    """Village square with a raised demonstration dais, lamp posts and market detail."""
    out=[]
    # stone plaza and central oak dais
    for x in range(-5,6):
        for y in range(-3,5): out.append(cube(x,y,0,name='village_plaza',mat='cobblestone' if (x+y)%4 else 'stone'))
    for x in range(-3,4):
        for y in range(-1,3): out.append(cube(x,y,1,name='demo_dais',mat='wood_planks'))
    # stairs face the camera
    for x in range(-2,3): out.append(cube(x,-2,0,name='dais_step',mat='wood_planks'))
    # safety rails/posts create depth without blocking actors
    for x in (-3,3):
        for z in range(2,5): out.append(cube(x,2,z,name='banner_post',mat='wood_log',scale=(.35,.35,1)))
    for x in range(-2,3): out.append(cube(x,2,4,name='banner_beam',mat='wood_log'))
    # distant houses frame the square
    out += _house(-10,5,5,4,3); out += _house(6,6,5,4,3)
    # hay and stone props
    for x,y in [(-5,2),(-5,3),(5,3)]: out.append(cube(x,y,1,name='hay_bale',mat='wood_planks'))
    return out

def build_ground(radius=12):
    out=[]
    for x in range(-radius,radius):
        for y in range(-6,radius):
            if -6 <= x <= 5 and -4 <= y <= 10: continue
            mat='grass' if (x*7+y*3)%11 else 'dirt'
            out.append(cube(x,y,-1,name='terrain',mat=mat))
    # winding village path toward camera
    for y in range(-6,0):
        width=2 if y<-2 else 3
        for x in range(-width,width+1): out.append(cube(x,y,-1,name='village_path',mat='dirt'))
    # shallow pond at camera-right, rimmed with stone
    for x in range(7,10):
        for y in range(-1,3): out.append(cube(x,y,-.85,name='pond',mat='stone',scale=(1,1,.15)))
    return out

def build_tree(x,y,height=5):
    out=[]
    for z in range(0,height): out.append(cube(x,y,z,name='oak_log',mat='wood_log'))
    for dx in range(-2,3):
        for dy in range(-2,3):
            for dz in range(2):
                if abs(dx)+abs(dy)+dz < 4: out.append(cube(x+dx,y+dy,height-1+dz,name='oak_leaves',mat='leaves'))
    out.append(cube(x,y,height+1,name='oak_leaves',mat='leaves'))
    return out

def build_village():
    out=build_stage()+build_ground(12)
    for x,y,h in [(-9,-1,5),(9,4,6),(-8,9,6),(10,-3,5)]: out += build_tree(x,y,h)
    print(f'[voxelstory] professional village built: blocks={len(out)} shared_meshes={len(_MESHES)}')
    return out
