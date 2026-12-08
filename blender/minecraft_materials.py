"""Original block-world materials with pixel-like colour variation."""
from __future__ import annotations
import bpy

_PALETTE = {
 "grass":(0.26,0.62,0.22,1),"grass_top":(0.18,0.72,0.17,1),"grass_side":(0.26,0.62,0.22,1),
 "dirt":(0.42,0.26,0.10,1),"stone":(0.50,0.50,0.50,1),"cobblestone":(0.42,0.42,0.42,1),
 "wood_log":(0.42,0.28,0.12,1),"wood_planks":(0.72,0.56,0.26,1),"sand":(0.88,0.82,0.60,1),
 "water":(0.09,0.42,0.86,1),"leaves":(0.12,0.42,0.08,1),"glass":(0.70,0.90,0.95,.35),
 "tnt_side":(0.88,0.06,0.05,1),"tnt_top":(0.94,0.88,0.70,1),"villager":(0.40,0.18,0.07,1),
 "skin":(0.62,0.36,0.20,1),"nose":(0.54,0.27,0.13,1),"dark":(0.08,0.05,0.035,1),"eye":(0.08,0.18,0.10,1),
 "chicken":(0.95,0.95,0.91,1),"chicken_shadow":(0.72,0.72,0.68,1),"beak":(0.96,0.55,0.04,1),"red":(0.72,0.03,0.025,1),
 "sky_top":(0.37,0.56,1.00,1),"sky_bottom":(0.68,0.84,1.00,1),
}
_cache={}

def get(name,alpha=None):
 key=f"{name}_{alpha}" if alpha is not None else name
 if key in _cache:return _cache[key]
 rgba=_PALETTE.get(name,(.6,.6,.6,1));rgba=(*rgba[:3],alpha) if alpha is not None else rgba
 mat=bpy.data.materials.new(name=key);mat.use_nodes=True;nt=mat.node_tree;bsdf=nt.nodes.get('Principled BSDF')
 if bsdf:
  bsdf.inputs['Base Color'].default_value=rgba;bsdf.inputs['Roughness'].default_value=.92
  try:bsdf.inputs['Specular IOR Level'].default_value=.08
  except Exception:pass
  if rgba[3]<1:
   bsdf.inputs['Alpha'].default_value=rgba[3]
   try:mat.surface_render_method='DITHERED'
   except Exception:pass
 # Pixel-like variation using snapped Voronoi cells; original, no game textures.
 if name not in {'eye','dark','red','beak','tnt_top','skin','nose'} and bsdf:
  tex=nt.nodes.new('ShaderNodeTexVoronoi');tex.voronoi_dimensions='3D';tex.distance='EUCLIDEAN';tex.inputs['Scale'].default_value=10
  ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='CONSTANT'
  base=rgba[:3];lo=tuple(max(0,c*.72) for c in base);hi=tuple(min(1,c*1.12) for c in base)
  ramp.color_ramp.elements[0].position=.38;ramp.color_ramp.elements[0].color=(*lo,rgba[3]);ramp.color_ramp.elements[1].position=.62;ramp.color_ramp.elements[1].color=(*hi,rgba[3])
  nt.links.new(tex.outputs['Distance'],ramp.inputs['Fac']);nt.links.new(ramp.outputs['Color'],bsdf.inputs['Base Color'])
 _cache[key]=mat;return mat

def apply(obj,name,alpha=None):obj.data.materials.clear();obj.data.materials.append(get(name,alpha))
