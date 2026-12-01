"""Copy redistribution notices from the exact build environment."""
import importlib.metadata as meta
import json
from pathlib import Path
import shutil
import sys

out=Path("dist/VisualClick/THIRD_PARTY_LICENSES")
out.mkdir(parents=True,exist_ok=True)
packages=["numpy","opencv-python-headless","Pillow","cryptography","cffi","pycparser","pyinstaller","altgraph","packaging","pyinstaller-hooks-contrib","pefile","pywin32-ctypes"]
sbom=[]
for name in packages:
    dist=meta.distribution(name)
    copied=[]
    for item in dist.files or []:
        if any(word in item.name.lower() for word in ("license","copying","notice")) and ("dist-info" in str(item) or item.name.lower().startswith(("license","copying","notice"))):
            source=Path(dist.locate_file(item))
            if source.is_file():
                target=out/name/str(item).replace("..","_")
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source,target)
                copied.append(str(target.relative_to(out)))
    if not copied:
        raise RuntimeError(f"No redistribution notice found: {name}")
    sbom.append(dict(name=name,version=dist.version,notices=copied))
base=Path(sys.base_prefix)
for source in [base/"LICENSE.txt",*base.glob("tcl/**/license.terms")]:
    if source.is_file():
        target=out/"python-tcl-tk"/source.relative_to(base)
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
(out/"components.json").write_text(json.dumps(sbom,indent=2),encoding="utf-8")
