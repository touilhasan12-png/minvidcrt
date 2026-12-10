"""Cinematic voxel village set: terrain, path, houses, market, pond and layered skyline."""
import bpy
import minecraft_materials as mc

_MESHES={}
def cube(x,y,z,size=1.0,name='block',mat='stone',scale=None):
    dims=scale or (size,size,size); key=(tuple(float(v) for v in dims),mat)
    mesh=_MESHES.get(key)
    if mesh is None:
        bpy.ops.mesh.primitive_cube_add(size=1); p=bpy.context.object; p.dimensions=dims
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); mesh=p.data; mc.apply(p,mat)
        bpy.data.objects.remove(p,do_unlink=True); _MESHES[key]=mesh
    o=bpy.data.objects.new(name,mesh); bpy.context.scene.collection.objects.link(o); o.location=(x+dims[0]/2,y+dims[1]/2,z+dims[2]/2); return o

def house(x,y,w=5,d=4,h=3):
    out=[]
    for ix in range(w):
        for iy in range(d): out.append(cube(x+ix,y+iy,0,name='house_floor',mat='wood_planks'))
    for iz in range(1,h+1):
        for ix in range(w):
            for iy in (0,d-1):
                if not (iy==0 and ix==w//2 and iz<3): out.append(cube(x+ix,y+iy,iz,name='house_wall',mat='wood_planks'))
        for iy in range(1,d-1):
            for ix in (0,w-1): out.append(cube(x+ix,y+iy,iz,name='house_log' if iz%2 else 'cobblestone',mat='wood_log' if iz%2 else 'cobblestone'))
    for layer in range(3):
        for ix in range(-layer,w+layer):
            for side in (-layer,d-1+layer): out.append(cube(x+ix,y+side,h+1+layer,name='roof',mat='dark'))
    return out

def build_stage():
    out=[]
    # Central stone village square and a winding path toward camera.
    for x in range(-5,6):
        for y in range(-2,5): out.append(cube(x,y,0,name='village_square',mat='cobblestone'))
    for y in range(-10,-2):
        width=2 if y<-6 else 3
        for x in range(-width,width+1): out.append(cube(x,y,0,name='village_path',mat='dirt' if (x+y)%3 else 'cobblestone'))
    # Market stalls frame the action without forming a flat brown wall.
    for sx in (-5,3):
        for x in range(sx,sx+3):
            for y in range(1,4): out.append(cube(x,y,1,name='stall_deck',mat='wood_planks'))
        for px in (sx,sx+2):
            for z in range(2,5): out.append(cube(px,3,z,name='stall_post',mat='wood_log'))
        for x in range(sx,sx+3): out.append(cube(x,3,5,name='stall_roof',mat='tnt_side' if sx<0 else 'leaves'))
    house(-10,6,5,4,3); house(6,7,5,4,3)
    # Well in the deep background.
    for x,y in [(-1,6),(0,6),(1,6),(-1,8),(0,8),(1,8),(-2,7),(2,7)]: out.append(cube(x,y,0,name='well',mat='cobblestone'))
    for x in (-2,2):
        for z in range(1,4): out.append(cube(x,7,z,name='well_post',mat='wood_log'))
    return out

def build_ground(radius=14):
    out=[]
    for x in range(-radius,radius):
        for y in range(-11,radius):
            if -5<=x<=5 and -10<=y<=4: continue
            out.append(cube(x,y,-1,name='grass_block',mat='grass'))
    # Small stone-edged pond on the right foreground.
    for x in range(7,11):
        for y in range(-5,-1): out.append(cube(x,y,-.65,name='pond',mat='stone',scale=(1,1,.18)))
    return out

def build_tree(x,y):
    out=[]
    for z in range(0,5): out.append(cube(x,y,z,name='oak_log',mat='wood_log'))
    for dx in range(-2,3):
        for dy in range(-2,3):
            for z in range(4,7):
                if abs(dx)+abs(dy)+(z-4)<5: out.append(cube(x+dx,y+dy,z,name='oak_leaves',mat='leaves'))
    return out
