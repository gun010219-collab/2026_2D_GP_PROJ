"""Build and verify the Windows x64 onedir beta from the tracked runtime assets."""
import argparse
from hashlib import file_digest
from importlib.metadata import distribution, version
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pefile
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAME = 'CHECKMATE'
ARCHIVE = 'CHECKMATE_v0.9.0_BETA_Windows_x64.zip'
SDL_DLLS = ('SDL2.dll', 'SDL2_gfx.dll', 'SDL2_image.dll', 'SDL2_mixer.dll',
            'SDL2_ttf.dll', 'libogg-0.dll')
DOCS = ('README.txt', 'LICENSES.txt', 'CHANGELOG.txt')


def digest(path):
    with path.open('rb') as handle:
        return file_digest(handle, 'sha256').hexdigest()


def runtime_files():
    sys.path.insert(0, str(ROOT))
    from chapter_art_renderer import CHAPTER_PROFILES
    from game_audio import BOSS_TRACKS, PRIORITIES, RENEWED_CUES, THEMED_SFX, TRACKS
    from sprite_animation import SpriteCatalog
    from stage10_art_renderer import FILES as STAGE10
    from stage11_art_renderer import FILES as STAGE11
    from stage12_art_renderer import FILES as STAGE12
    from stage13_art_renderer import FILES as STAGE13
    from stage5_art_renderer import FILES as STAGE5
    from stage6_art_renderer import FILES as STAGE6
    from stage7_art_renderer import FILES as STAGE7
    from stage8_art_renderer import FILES as STAGE8
    from ui_theme import SPRITES

    files = {ROOT/'stage_data.json', ROOT/'assets/vfx/combat_atlas.png'}
    for profile in CHAPTER_PROFILES.values():
        files.update(ROOT/path for path in profile.surfaces.values())
        files.update(ROOT/piece.sprite for piece in profile.pieces.values())
    for paths in (STAGE5,STAGE6,STAGE7,STAGE8,STAGE10,STAGE11,STAGE12,STAGE13):
        files.update(ROOT/path for path in paths.values())
    ui = ROOT/'assets/ui'
    files.update(ui/(name+'.png') for name in SPRITES)
    files.update(ui/'fonts'/name for name in ('Cinzel.ttf','SourceSans3-Regular.ttf'))
    sprites = ROOT/'assets/sprite_animation'
    manifests = [sprites/'manifest.json']
    for tier in (4,5,6):
        armor = sprites/'armor_tiers'/f'hp{tier}'
        manifests.append(armor/'manifest.json')
        files.add(armor/'player.png')
    for manifest in manifests:
        files.add(manifest)
        files.update(a.path for a in SpriteCatalog.read(manifest).atlases.values())
    audio = ROOT/'assets/audio'
    files.update(audio/'bgm'/(name+'.wav') for name in TRACKS)
    files.update(audio/'renewal'/(name+'.ogg') for name in (*TRACKS[1:6],*BOSS_TRACKS))
    files.update(audio/'sfx'/(name+'.wav') for name in PRIORITIES)
    files.update(audio/'combat_sfx'/(name+'.wav') for name in (*RENEWED_CUES,*THEMED_SFX))
    tracked = set(subprocess.check_output(['git','ls-files','-z','assets','stage_data.json'],
                                         cwd=ROOT).decode('utf-8').split('\0'))
    for path in files:
        if not path.is_file() or path.relative_to(ROOT).as_posix() not in tracked:
            raise RuntimeError(f'Missing or untracked runtime file: {path}')
    return sorted(files)


def create_icon(path):
    with Image.open(ROOT/'assets/ui/wordmark.png') as source:
        logo = source.convert('RGBA')
    logo = logo.crop(logo.getbbox())
    logo.thumbnail((242,242), Image.Resampling.LANCZOS)
    icon = Image.new('RGBA',(256,256))
    icon.alpha_composite(logo,((256-logo.width)//2,(256-logo.height)//2))
    icon.save(path, sizes=[(n,n) for n in (16,24,32,48,64,128,256)])


def copy_licenses(bundle):
    notices = bundle/'LICENSES'
    notices.mkdir()
    shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',notices/'Python.txt')
    for name in ('pico2d','PySDL2','pysdl2-dll','PyInstaller'):
        package = distribution(name)
        files = []
        for file in package.files:
            if not file.parts[0].endswith('.dist-info'):
                continue
            rel = Path(*file.parts[1:])
            if rel.parts[0]=='licenses':
                files.append((file,Path(*rel.parts[1:])))
            elif rel.name in ('LICENSE','LICENSE.txt','COPYING.txt'):
                files.append((file,rel))
        if not files:
            raise RuntimeError(f'No license notice for {name}')
        for source,rel in files:
            target = notices/name/rel
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(package.locate_file(source),target)
    shutil.copytree(HERE/'notices',notices/'SDL-components')
    for file in ('Cinzel-OFL.txt','SourceSans3-OFL.txt'):
        target = notices/'fonts'/file
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT/'assets/ui/fonts'/file,target)
    shutil.copyfile(ROOT/'docs/ASSET_CREDITS.md',notices/'ASSET_CREDITS.txt')
    shutil.copyfile(HERE/'MUSIC_CREDITS.txt',notices/'MUSIC_CREDITS.txt')


def check_bundle(bundle, files):
    exe = bundle/'CHECKMATE.exe'
    image = pefile.PE(str(exe))
    if image.FILE_HEADER.Machine != 0x8664 or image.OPTIONAL_HEADER.Subsystem != 2:
        raise RuntimeError('CHECKMATE.exe must be Windows GUI x64')
    if not any(entry.id==pefile.RESOURCE_TYPE['RT_GROUP_ICON']
               for entry in image.DIRECTORY_ENTRY_RESOURCE.entries):
        raise RuntimeError('EXE icon is missing')
    internal = bundle/'_internal'
    for path in files:
        packed = internal/path.relative_to(ROOT)
        if digest(path)!=digest(packed):
            raise RuntimeError(f'Packed data differs: {packed}')
    dll_dir = internal/'sdl2dll/dll'
    for dll in SDL_DLLS:
        if not (dll_dir/dll).is_file():
            raise RuntimeError(f'Missing SDL dependency: {dll}')
    if not (internal/'python313.dll').is_file():
        raise RuntimeError('Missing bundled Python runtime')
    for file in bundle.rglob('*'):
        if file.is_file() and (file.suffix.lower() in {'.py','.pyc','.spec','.pptx','.pdf','.sf2'}
                               or file.name.startswith(('save.json','save.bak','save-recovery-'))):
            raise RuntimeError(f'Unexpected distribution file: {file}')


def build(output, *, qa=False):
    if sys.platform!='win32' or struct.calcsize('P')!=8 or sys.version_info[:3]!=(3,13,7):
        raise RuntimeError('Use Windows x64 CPython 3.13.7 for this build')
    name = 'CHECKMATE-QA' if qa else NAME
    bundle = output/name
    archive = output/ARCHIVE
    checksum = output/(ARCHIVE+'.sha256')
    if bundle.exists() or (not qa and (archive.exists() or checksum.exists())):
        raise FileExistsError('Use a new output directory for the beta build')
    output.mkdir(parents=True,exist_ok=True)
    files = runtime_files()
    pkg = distribution('pysdl2-dll')
    native = Path(pkg.locate_file('sdl2dll/dll'))
    work = ROOT/'build'
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(prefix='d1-',dir=work) as folder:
        folder = Path(folder)
        icon = folder/'checkmate.ico'
        create_icon(icon)
        inputs = folder/'inputs.json'
        inputs.write_text(json.dumps(dict(icon=str(icon),
            datas=[(str(p),str(p.relative_to(ROOT).parent)) for p in files],
            binaries=[(str(native/dll),'sdl2dll/dll') for dll in SDL_DLLS])),encoding='utf-8')
        command = [sys.executable,'-m','PyInstaller','--noconfirm','--distpath',str(output),
                   '--workpath',str(folder/'work'),str(HERE/'CHECKMATE.spec'),'--','--inputs',str(inputs)]
        if qa:
            command.append('--qa')
        env = {**os.environ,'SOURCE_DATE_EPOCH':'1795996800','PYTHONHASHSEED':'0'}
        subprocess.run(command,cwd=ROOT,env=env,check=True)
    if qa:
        print(bundle)
        return
    check_bundle(bundle,files)
    copy_licenses(bundle)
    for doc in DOCS:
        shutil.copyfile(HERE/doc,bundle/doc)

    with ZipFile(archive,'x',compression=ZIP_DEFLATED) as packed:
        for file in sorted(item for item in bundle.rglob('*') if item.is_file()):
            entry = ZipInfo(file.relative_to(output).as_posix(),date_time=(2026,11,30,0,0,0))
            entry.compress_type = ZIP_DEFLATED
            with file.open('rb') as src, packed.open(entry,'w') as dst:
                shutil.copyfileobj(src,dst)
    with ZipFile(archive) as packed:
        if bad := packed.testzip():
            raise RuntimeError(f'ZIP verification failed: {bad}')
    sha = digest(archive)
    checksum.write_text(f'{sha}  {archive.name}\n',encoding='ascii')
    print(f'PyInstaller {version("pyinstaller")}, {len(files)} runtime data files')
    print(f'{archive} [{archive.stat().st_size} bytes]\nSHA-256 {sha}')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'dist/r7-d1')
    parser.add_argument('--qa',action='store_true',help='Build a separate, local QA executable')
    args = parser.parse_args()
    build(args.output.resolve(),qa=args.qa)
