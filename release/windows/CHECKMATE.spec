# Windows onedir build. Run build_beta.py to prepare validated content and icon.
import argparse
import json
from pathlib import Path

spec_options = argparse.ArgumentParser()
spec_options.add_argument('--inputs', type=Path, required=True)
spec_options.add_argument('--qa', action='store_true')
options = spec_options.parse_args()
inputs = json.loads(options.inputs.read_text(encoding='utf-8'))
here = Path(SPECPATH).resolve()
root = here.parents[1]
name = 'CHECKMATE-QA' if options.qa else 'CHECKMATE'
entry = root / ('tools/frozen_release_qa.py' if options.qa else 'main.py')

a = Analysis(
    [str(entry)],
    pathex=[str(root)],
    binaries=inputs['binaries'],
    datas=inputs['datas'],
    hiddenimports=['sdl2dll'],
    excludes=['tkinter', 'setuptools'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name=name,
    console=options.qa,
    icon=inputs['icon'],
    version=str(here / 'version_info.txt'),
    upx=False,
)
# Windows 11 supplies its own Universal CRT and API-set forwarders.
binaries = [item for item in a.binaries
            if not Path(item[0]).name.lower().startswith('api-ms-win-')
            and Path(item[0]).name.lower() != 'ucrtbase.dll']
bundle = COLLECT(exe, binaries, a.datas, name=name, upx=False)
