"""Low-cost 16x16 nearest-neighbour pixel materials for a Minecraft-like block world."""
import bpy, random

_PALETTE = {
 'grass':((0.18,0.55,0.10,1),(0.29,0.68,0.16,1),(0.10,0.38,0.06,1)),
 'dirt':((0.38,0.20,0.08,1),(0.52,0.30,0.12,1),(0.27,0.13,0.05,1)),
 'stone':((0.46,0.47,0.45,1),(0.61,0.61,0.58,1),(0.31,0.32,0.31,1)),
 'cobblestone':((0.35,0.36,0.34,1),(0.55,0.56,0.53,1),(0.22,0.23,0.22,1)),
 'wood_log':((0.31,0.18,0.07,1),(0.48,0.29,0.10,1),(0.20,0.10,0.035,1)),
 'wood_planks':((0.62,0.39,0.14,1),(0.78,0.55,0.23,1),(0.43,0.25,0.08,1)),
 'leaves':((0.08,0.34,0.055,1),(0.15,0.50,0.08,1),(0.04,0.22,0.03,1)),
 'tnt_side':((0.78,0.035,0.025,1),(0.98,0.11,0.06,1),(0.46,0.015,0.01,1)),
 'tnt_top':((0.82,0.75,0.54,1),(0.98,0.90,0.68,1),(0.54,0.46,0.29,1)),
 'villager':((0.34,0.12,0.035,1),(0.49,0.21,0.07,1),(0.20,0.06,0.02,1)),
 'skin':((0.55,0.28,0.13,1),(0.72,0.43,0.23,1),(0.38,0.17,0.07,1)),
 'nose':((0.48,0.21,0.09,1),(0.66,0.34,0.15,1),(0.31,0.11,0.035,1)),
 'dark':((0.055,0.035,0.02,1),(0.10,0.065,0.035,1),(0.02,0.012,0.008,1)),
 'eye':((0.03,0.09,0.025,1),(0.08,0.22,0.06,1),(0.01,0.025,0.008,1)),
 'chicken':((0.83,0.83,0.76,1),(1.0,0.99,0.91,1),(0.62,0.62,0.57,1)),
 'chicken_shadow':((0.60,0.60,0.55,1),(0.78,0.78,0.72,1),(0.42,0.42,0.38,1)),
 'beak':((0.90,0.40,0.015,1),(1.0,0.65,0.04,1),(0.67,0.24,0.005,1)),
 'red':((0.62,0.012,0.01,1),(0.88,0.025,0.018,1),(0.38,0.004,0.003,1)),
}
_cache = {}

def _image(name, colors):
    image = bpy.data.images.new(f'px_{name}', width=16, height=16, alpha=True)
    rng = random.Random('minvidcrt_' + name)
    pixels = []
    for y in range(16):
        for x in range(16):
            # Small square clusters and horizontal plank lines create visible pixel art.
            idx = 0
            if name == 'wood_planks' and y in (0,7,8,15): idx = 2
            elif name == 'wood_log' and x in (2,7,12): idx = 2
            elif name == 'cobblestone' and ((x//4 + y//4) % 2): idx = 1
            elif rng.random() < .20: idx = 1
            elif rng.random() < .16: idx = 2
            pixels.extend(colors[idx])
    image.pixels = pixels
    image.pack()
    return image

def get(name, alpha=None):
    key = f'{name}_{alpha}' if alpha is not None else name
    if key in _cache: return _cache[key]
    colors = _PALETTE.get(name, ((.5,.5,.5,1),(.62,.62,.62,1),(.35,.35,.35,1)))
    mat = bpy.data.materials.new(key); mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = _image(name, colors); tex.interpolation = 'Closest'; tex.extension = 'REPEAT'
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapping = nt.nodes.new('ShaderNodeMapping')
    # One 16x16 tile per generated-coordinate face. Hard nearest pixels, no blur.
    mapping.inputs['Scale'].default_value = (2.0,2.0,2.0)
    nt.links.new(coord.outputs['Generated'], mapping.inputs['Vector'])
    nt.links.new(mapping.outputs['Vector'], tex.inputs['Vector'])
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = .92
    try: bsdf.inputs['Specular IOR Level'].default_value = .06
    except Exception: pass
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    _cache[key] = mat
    return mat

def apply(obj, name, alpha=None):
    obj.data.materials.clear(); obj.data.materials.append(get(name, alpha))
