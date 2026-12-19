"""Build the supported Python-based Windows install/update archive."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys
root=Path(__file__).resolve().parents[2]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'dist'/'RenderFarm_Studio_Windows_0.9.24.zip'
out.parent.mkdir(parents=True,exist_ok=True)
if any(p.is_file() and p.suffix.lower() in {'.vbs', '.vbe', '.wsf'} for p in root.rglob('*')):
    raise SystemExit('Legacy Windows Script Host files are forbidden in release packages.')
with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(root.rglob('*')):
        rel=p.relative_to(root)
        if p.is_file() and not any(x in ('.git','__pycache__','dist','.pytest_cache') for x in rel.parts) and p.suffix!='.pyc':
            z.write(p,Path('RenderFarm-Studio-0.9.24')/rel)
print(out)


