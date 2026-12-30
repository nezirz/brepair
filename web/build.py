from pathlib import Path
import base64

root = Path(__file__).resolve().parent
page = (root / "page.html").read_text()
wasm = base64.b64encode((root.parent / "brepair.wasm").read_bytes()).decode()
(root.parent / "playground.html").write_text(
    page.replace("/* ENGINE */", (root / "engine.mjs").read_text()).replace("WASM_BASE64", wasm)
)
