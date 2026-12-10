"""Inline model JSON + base64 texture into one offline HTML file."""
import base64,json
from pathlib import Path
def main():
    tpl=Path("tools/preview_template.html").read_text(encoding="utf-8")
    model=json.loads(Path("out/village/village.bbmodel").read_text(encoding="utf-8"))
    tex=base64.b64encode(Path("out/village/atlas.png").read_bytes()).decode()
    html=tpl.replace("__MODEL_JSON__",json.dumps(model)).replace("__TEXTURE_B64__",tex)
    Path("out/preview.html").write_text(html,encoding="utf-8"); print("out/preview.html")
if __name__=="__main__": main()
