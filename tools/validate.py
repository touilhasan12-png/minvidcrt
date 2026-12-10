"""Validate a scene dict: duplicate uuid, uv out of 64x64, unknown bone,
channel without bone, non-positive dimension."""
import sys

def validate(scene):
    errs=[]; seen=set()
    bones=set()
    def walk(nodes):
        for n in nodes:
            if "children" in n and "name" in n and "origin" in n and not isinstance(n.get("children"),type(None)):
                if any("name" in c for c in n["children"] if isinstance(c,dict)) or True:
                    bones.add(n["name"])
            if "children" in n:
                sub=[c for c in n["children"] if isinstance(c,dict) and "children" in c]
                walk(sub)
    walk(scene["outliner"])
    for e in scene["elements"]:
        u=e["uuid"]
        if u in seen: errs.append(f"duplicate uuid {u}")
        seen.add(u)
        for ax in range(3):
            if e["to"][ax]-e["from"][ax]<=0: errs.append(f"dim<=0 in {e['name']} axis {ax}")
        for f,fd in e["faces"].items():
            x,y,w,h=fd["uv"]
            if x<0 or y<0 or x+w>64 or y+h>64: errs.append(f"uv out of atlas in {e['name']}.{f}")
        if e.get("bone") and e["bone"] not in bones: errs.append(f"unknown bone {e['bone']} on {e['name']}")
    for aname,a in scene.get("animations",{}).items():
        for bn in a.get("animators",{}):
            if bn not in bones: errs.append(f"channel for undefined bone {bn}")
    return errs
if __name__=="__main__":
    from scenes import village
    e=validate(village.build())
    print("OK" if not e else "\n".join(e)); sys.exit(1 if e else 0)
