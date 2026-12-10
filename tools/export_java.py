"""Export a Minecraft Java resource pack from the built model."""
import json,shutil
from pathlib import Path
NS="minvid"; NAME="village"
def main():
    root=Path("out/java_pack"); (root/f"assets/{NS}/models/item").mkdir(parents=True,exist_ok=True)
    (root/f"assets/{NS}/textures/item").mkdir(parents=True,exist_ok=True)
    (root/"pack.mcmeta").write_text(json.dumps({"pack":{"pack_format":34,"description":f"{NAME} model pack"}},indent=2))
    bb=json.loads(Path(f"out/{NAME}/{NAME}.bbmodel").read_text(encoding="utf-8"))
    els=[{"from":e["from"],"to":e["to"],"rotation":{"origin":e["origin"],"axis":"y","angle":0},
          "faces":{f:{"uv":fd["uv"],"texture":"#0"} for f,fd in e["faces"].items()}} for e in bb["elements"][:1024]]
    (root/f"assets/{NS}/models/item/{NAME}.json").write_text(json.dumps(
        {"credit":"built from code","texture_size":[64,64],"textures":{"0":f"{NS}:item/{NAME}","particle":f"{NS}:item/{NAME}"},
         "elements":els,"display":{"gui":{"rotation":[30,45,0],"translation":[0,0,0],"scale":[0.5,0.5,0.5]}}},indent=2))
    shutil.copy(f"out/{NAME}/atlas.png",root/f"assets/{NS}/textures/item/{NAME}.png")
    (root/"INSTALL.md").write_text("# Install\n\n1. Zip the contents of this folder (pack.mcmeta at the zip root).\n"
        "2. Drop the zip into `.minecraft/resourcepacks`.\n3. Enable it in Options > Resource Packs.\n"
        f"4. The model is `{NS}:item/{NAME}`.\n")
    print(root)
if __name__=="__main__": main()
