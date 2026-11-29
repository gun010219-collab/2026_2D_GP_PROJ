"""Repeat the real Stage 24 and 25 loops and attribute concentrated frame costs."""
import argparse
import ast
from contextlib import ExitStack, contextmanager, nullcontext
import ctypes as ct
import gc
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns
from types import FunctionType
from unittest.mock import patch

from r7c2_performance import summary, window
from r7c2_window_qa import focus
import main
import stage5_art_renderer
from actor_animation import ActorAnimation
from attack_telegraph import TelegraphRenderer
from chapter_art_renderer import LiveArenaArtPath
from combat_vfx import CombatVFX
from combat_vfx_renderer import VFXRenderer
from game import StageGame
from game_audio import AudioManager, MixerAudio
from game_renderer import GameFlowRenderer
from release_game import ReleaseGame
from sdl_input import poll_ready_events
from sprite_atlas import SpriteAtlases
from tools.chapter_art_play import session
from vfx_atlas import VFXAtlas
from ui_theme import UITheme


def measure(output, *, desktop, repeats, profile, variants, resume=False):
    import sdl2 as s
    from sdl2 import sdlimage, sdlmixer as mix

    report = dict(desktop=desktop,profile=profile,runs=[])
    first_repeat = 0
    if resume:
        report = json.loads(output.read_bytes())
        assert report['desktop'] == desktop and report['profile'] == profile
        first_repeat, incomplete = divmod(len(report['runs']),2*len(variants))
        expected = {(stage,name) for stage in (24,25) for name,_ in variants}
        assert not incomplete and first_repeat < repeats
        for repeat in range(1,first_repeat+1):
            actual = {(r['stage'],r['variant']) for r in report['runs'] if r['repeat']==repeat}
            assert actual == expected
    os.environ.update(SDL_VIDEODRIVER='windows', SDL_AUDIODRIVER='dummy', CHECKMATE_AUDIO='1')
    if desktop:
        from pico2d import pico2d as canvas
        s.SDL_SetHint(s.SDL_HINT_RENDER_DRIVER,b'direct3d11')
        canvas.open_canvas(1440,900)
        canvas.hide_lattice()
        focus(canvas.window)
    else:
        canvas = window()
        assert not s.SDL_InitSubSystem(s.SDL_INIT_AUDIO)
        assert not mix.Mix_OpenAudio(44100,mix.MIX_DEFAULT_FORMAT,2,1024)
        canvas.audio_on = True

    flags = canvas.SDL_GetWindowFlags
    info = s.SDL_RendererInfo()
    assert not s.SDL_GetRendererInfo(canvas.renderer,ct.byref(info))
    assert info.name == b'direct3d11' and not info.flags & s.SDL_RENDERER_PRESENTVSYNC

    def tap(key):
        for kind in (s.SDL_KEYDOWN,s.SDL_KEYUP):
            event = s.SDL_Event()
            event.type = kind
            event.key.windowID = s.SDL_GetWindowID(canvas.window)
            event.key.keysym.sym = key
            assert s.SDL_PushEvent(ct.byref(event)) == 1

    def run(stage, app):
        game,flow = session(stage)
        key_at,end_tick = (114,160) if stage == 24 else (378,414)
        samples, costs = [], {}
        sent = False
        tick = gc_start = cpu_start = 0
        cycles_start = ct.c_ulonglong()
        cycles_end = ct.c_ulonglong()
        kernel = ct.windll.kernel32
        kernel.GetCurrentThread.restype = ct.c_void_p
        kernel.QueryThreadCycleTime.argtypes = (ct.c_void_p,ct.POINTER(ct.c_ulonglong))
        thread = kernel.GetCurrentThread()

        def collect(phase, _):
            nonlocal gc_start
            if phase == 'start':
                gc_start = perf_counter_ns()
            elif gc_start:
                costs['gc'] = costs.get('gc',0)+perf_counter_ns()-gc_start

        def poll(canvas):
            nonlocal sent,tick,cpu_start
            cpu_start = thread_time_ns()
            if profile:
                assert kernel.QueryThreadCycleTime(thread,ct.byref(cycles_start))
            costs.clear()
            tick = game.combat.tick
            if desktop and not flags(canvas.window)&s.SDL_WINDOW_INPUT_FOCUS:
                raise RuntimeError('Lost native Windows input focus while sampling')
            if not sent and key_at <= tick < key_at+4:
                tap(s.SDLK_LALT)
                sent = True
            if tick >= end_tick:
                event = s.SDL_Event()
                event.type = s.SDL_QUIT
                assert s.SDL_PushEvent(ct.byref(event)) == 1
            assert game.playing and len(samples)<4000
            start = perf_counter_ns()
            events = poll_ready_events(canvas)
            costs['poll'] = perf_counter_ns()-start
            return events

        pacer = main.FramePacer.remaining

        def remaining(clock,elapsed,started=None):
            segments = {name:round(value/1e6,5) for name,value in costs.items()}
            segments['thread_cpu'] = (thread_time_ns()-cpu_start)/1e6
            if profile:
                assert kernel.QueryThreadCycleTime(thread,ct.byref(cycles_end))
                segments['thread_cycles'] = cycles_end.value-cycles_start.value
            samples.append(dict(tick=tick,start=started,work=elapsed*1000,segments=segments))
            return pacer(clock,elapsed,started)

        def wrap(stack, owner, method, name):
            original = getattr(owner,method)

            def timed(*args,**kwargs):
                start = perf_counter_ns()
                try:
                    return original(*args,**kwargs)
                finally:
                    costs[name] = costs.get(name,0)+perf_counter_ns()-start
                    if name == 'texture_io':
                        costs['texture_calls'] = costs.get('texture_calls',0)+1000000
                    if name == 'geometry_submit':
                        costs['geometry_calls'] = costs.get('geometry_calls',0)+1000000
            stack.enter_context(patch.object(owner,method,timed))

        with ExitStack() as stack:
            stack.enter_context(patch.object(main.FramePacer,'remaining',remaining))
            if profile:
                for owner,method,name in (
                    (StageGame,'advance','catchup'),(StageGame,'resolve_current_tick','resolve'),
                    (ActorAnimation,'update','animation'),(CombatVFX,'update','vfx_update'),
                    (AudioManager,'update','audio'),(MixerAudio,'_load_sound','audio_load'),
                    (LiveArenaArtPath,'draw','world'),(VFXRenderer,'draw','vfx_draw'),
                    (VFXAtlas,'flush','vfx_atlas_submit'),(SpriteAtlases,'draw','sprites'),
                    (TelegraphRenderer,'draw','warnings'),(canvas,'update_canvas','present'),
                    (stage5_art_renderer,'polygon','board_polygons'),
                    (stage5_art_renderer,'draw_board_tiles','board_tile_batch'),
                    (s,'SDL_RenderGeometry','geometry_submit'),(canvas,'SDL_RenderClear','clear'),
                    (canvas,'SDL_SetWindowTitle','title_updates'),
                    (GameFlowRenderer,'draw_stage_label','hud'),(UITheme,'_text_texture','text'),
                    (canvas,'load_image','texture_io'),(canvas,'SDL_CreateTextureFromSurface','texture_io'),
                    (sdlimage,'IMG_LoadTexture','texture_io'),
                ):
                    wrap(stack,owner,method,name)
                gc.callbacks.append(collect)
                stack.callback(gc.callbacks.remove,collect)
            assert main.run_session(game,flow,default_art=True,app=app,poll_events=poll)=='exit'
        assert game.resolver.last_parry_result.status == 'perfect'
        active = [i for i,row in enumerate(samples[:-1]) if row['tick']>=5]
        hot = [i for i in active if key_at-4<=samples[i]['tick']<=key_at+32]

        def stats(indices):
            gaps = [(samples[i+1]['start']-samples[i]['start'])*1000 for i in indices]
            elapsed = sum(gaps)/1000
            hz = (samples[indices[-1]+1]['tick']-samples[indices[0]]['tick'])/elapsed
            return dict(processing=summary([samples[i]['work'] for i in indices]),
                        intervals=summary(gaps),fps=len(gaps)/elapsed,hz=hz)

        return dict(stage=stage,active=stats(active),impact=stats(hot),
                    hot=[{k:v for k,v in samples[i].items() if k!='start'} for i in hot])

    try:
        with TemporaryDirectory() as folder, (nullcontext() if desktop else patch.object(
            canvas,'SDL_GetWindowFlags',lambda win:flags(win)|s.SDL_WINDOW_INPUT_FOCUS)):
            for i in range(first_repeat,repeats):
                modes = variants if i%2==0 else tuple(reversed(variants))
                for name,variant in modes:
                    with variant():
                        app = ReleaseGame(canvas,Path(folder)/'save.json',main._new_stage_game)
                        try:
                            stages = (24,25) if i%2==0 else (25,24)
                            for stage in stages:
                                result = run(stage,app)
                                report['runs'].append(dict(repeat=i+1,variant=name,**result))
                        finally:
                            app.close()
                output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    finally:
        canvas.close_canvas()


def baseline_board(revision):
    path = Path(stage5_art_renderer.__file__)
    source = subprocess.check_output(['git','show',f'{revision}:{path.name}'],cwd=path.parent)
    module = ast.parse(source).body
    renderer = next(node for node in module
                    if isinstance(node,ast.ClassDef) and node.name=='Stage5ArtRenderer')
    polygon = next(node for node in module if isinstance(node,ast.FunctionDef) and node.name=='polygon')
    draw_world = next(node for node in renderer.body
                      if isinstance(node,ast.FunctionDef) and node.name=='draw_world')
    namespace = {}
    exec(compile(ast.Module(body=[polygon,draw_world],type_ignores=[]),str(path),'exec'),namespace)
    globals_for_board = vars(stage5_art_renderer)
    draw = FunctionType(namespace['draw_world'].__code__,globals_for_board)
    submit = FunctionType(namespace['polygon'].__code__,globals_for_board,
                          argdefs=namespace['polygon'].__defaults__)

    @contextmanager
    def original():
        with patch.object(stage5_art_renderer,'polygon',submit), \
             patch.object(stage5_art_renderer.Stage5ArtRenderer,'draw_world',draw):
            yield
    return original


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--desktop',action='store_true')
    parser.add_argument('--profile',action='store_true')
    parser.add_argument('--repeats',type=int,default=4)
    parser.add_argument('--baseline',help='Compare with the board rendering method from a local Git revision')
    parser.add_argument('--resume',action='store_true',help='Resume after the last complete repeat')
    args = parser.parse_args()
    variants = (('current',nullcontext),)
    if args.baseline:
        variants = (('before',baseline_board(args.baseline)),('after',nullcontext))
    measure(args.output,desktop=args.desktop,repeats=args.repeats,profile=args.profile,
            variants=variants,resume=args.resume)
