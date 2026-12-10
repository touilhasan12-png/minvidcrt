"""Run every scene: atlas -> validate -> .bbmodel."""
import sys
from pathlib import Path
from tools import bblib,texture,validate
from scenes import village
SCENES=[village]
def main():
    bad=0
    for m in SCENES:
        s=m.build(); out=Path("out")/s["name"]; out.mkdir(parents=True,exist_ok=True)
        tex=texture.atlas(out/"atlas.png")
        errs=validate.validate(s)
        if errs:
            print(f"[{s['name']}] FAIL"); print("\n".join(errs)); bad=1; continue
        bblib.write(out/f"{s['name']}.bbmodel",bblib.model(s["name"],s["elements"],s["outliner"],tex,s["animations"]))
        texture.atlas("out/atlas.png")
        print(f"[{s['name']}] ok: {len(s['elements'])} elements, {s['duration']}s @ {s['fps']}fps")
    return bad
if __name__=="__main__": sys.exit(main())
