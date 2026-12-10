"""Minimal Blockbench 4.5 java_block writer, Python stdlib only."""
import base64, json, uuid
from pathlib import Path
FACES=("north","east","south","west","up","down")

def uid(): return str(uuid.uuid4())

def element(name, lo, hi, bone, uv=(0,0,8,8), rotation=(0,0,0), origin=None):
    origin=origin or [(lo[i]+hi[i])/2 for i in range(3)]
    return {"name":name,"from":list(lo),"to":list(hi),"origin":list(origin),
      "rotation":list(rotation),"uuid":uid(),"bone":bone,
      "faces":{f:{"uv":list(uv),"texture":0} for f in FACES}}

def bone(name, origin, children=None):
    return {"name":name,"origin":list(origin),"rotation":[0,0,0],"uuid":uid(),"children":children or []}

def model(name,elements,outliner,texture_path,animations=None):
    raw=Path(texture_path).read_bytes(); data="data:image/png;base64,"+base64.b64encode(raw).decode()
    return {"meta":{"format_version":"4.5","model_format":"java_block","box_uv":False},
      "name":name,"resolution":{"width":64,"height":64},"elements":elements,"outliner":outliner,
      "textures":[{"path":"atlas.png","name":"atlas.png","folder":"","namespace":"","id":"0","particle":False,
      "render_mode":"default","visible":True,"mode":"bitmap","saved":True,"uuid":uid(),"source":data}],
      "animations":animations or {}}

def write(path,obj):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(obj,indent=2,separators=(",",": ")),encoding="utf-8")
