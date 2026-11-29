"""Measure title loading and the paced release loop on Windows Direct3D11."""
import argparse
from contextlib import nullcontext
import ctypes as ct
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from r7c2_performance import summary
from r7c2_window_qa import focus
import main
from front_menu import FrontRenderer
from release_game import launch
from sdl_input import poll_ready_events
from tools.chapter_art_play import session


def measure(output, *, desktop=False, startup_only=False):
    import sdl2 as s
    from pico2d import pico2d as canvas

    flags = canvas.SDL_GetWindowFlags
    create_window = canvas.SDL_CreateWindow
    open_canvas = canvas.open_canvas
    present = canvas.update_canvas
    title_draw = FrontRenderer.draw_screen
    pacer = main.FramePacer.remaining
    phase = None
    origin = perf_counter()
    report = dict(desktop_focus=desktop, startup={}, stages={})
    front_frames = 0

    def hidden(title, x, y, width, height, window_flags):
        return create_window(title,x,y,width,height,
                             window_flags & ~s.SDL_WINDOW_SHOWN | s.SDL_WINDOW_HIDDEN)

    def open_window(*args):
        s.SDL_SetHint(s.SDL_HINT_RENDER_DRIVER,b'direct3d11')
        open_canvas(*args)
        info = s.SDL_RendererInfo()
        assert canvas.window and canvas.renderer and canvas.audio_on
        assert not s.SDL_GetRendererInfo(canvas.renderer,ct.byref(info))
        assert info.name == b'direct3d11' and not info.flags & s.SDL_RENDERER_PRESENTVSYNC
        if desktop:
            focus(canvas.window)
        report['renderer'] = info.name.decode()
        report['startup']['canvas_ms'] = round((perf_counter()-origin)*1000,3)

    def check_focus():
        if desktop and not flags(canvas.window) & s.SDL_WINDOW_INPUT_FOCUS:
            raise RuntimeError('Windows lost native input focus')

    def send(kind, key=0):
        event = s.SDL_Event()
        event.type = kind
        if key:
            event.key.windowID = s.SDL_GetWindowID(canvas.window)
            event.key.keysym.sym = key
        assert s.SDL_PushEvent(ct.byref(event)) == 1

    def draw_front(front, screen, *args):
        nonlocal phase, front_frames
        check_focus()
        title_draw(front,screen,*args)
        if screen == 'chapters':
            phase = 'chapters'
            send(s.SDL_KEYDOWN,s.SDLK_ESCAPE)
        else:
            assert screen == 'main'
            phase = 'title'
            front_frames += 1
            if front_frames == 1:
                send(s.SDL_KEYDOWN,s.SDLK_RETURN)
            elif front_frames == 2 and startup_only:
                # NEW GAME has enabled CONTINUE, so CHAPTER SELECT is two rows down.
                send(s.SDL_KEYDOWN,s.SDLK_DOWN)
                send(s.SDL_KEYDOWN,s.SDLK_DOWN)
                send(s.SDL_KEYDOWN,s.SDLK_RETURN)
            else:
                send(s.SDL_QUIT)

    def display_frame():
        present()
        if phase == 'title':
            report['startup'].setdefault('title_ms',round((perf_counter()-origin)*1000,3))
        elif phase == 'chapters':
            report['startup']['chapter_select_ms'] = round((perf_counter()-action_times[1])*1000,3)

    def stage_loop(game, flow, app, entry):
        stage = game.stage_number
        parry_tick = {24:114,25:378}.get(stage)
        end_tick = {24:160,25:414}.get(stage,120)
        if startup_only:
            end_tick = 5
        sent = False
        frames = []
        tick = 0

        def poll(c):
            nonlocal tick,sent
            check_focus()
            tick = game.combat.tick
            if parry_tick is not None and not sent and parry_tick <= tick < parry_tick+4:
                send(s.SDL_KEYDOWN,s.SDLK_LALT)
                send(s.SDL_KEYUP,s.SDLK_LALT)
                sent = True
            if tick >= end_tick or not game.playing:
                send(s.SDL_KEYDOWN,s.SDLK_ESCAPE)
            assert len(frames) < 5000
            return poll_ready_events(c)

        def remaining(clock, elapsed, started=None):
            finished = perf_counter()
            frames.append((started,tick,elapsed*1000,finished))
            return pacer(clock,elapsed,started)

        with patch.object(main.FramePacer,'remaining',remaining):
            assert main.run_session(game,flow,default_art=True,app=app,poll_events=poll) == 'main'
        if startup_only:
            report['startup']['new_game_to_combat_ms'] = round((frames[0][3]-entry)*1000,3)
            return
        if parry_tick is not None:
            assert game.resolver.last_parry_result.status == 'perfect'

        def stats(indices):
            gaps = [(frames[i+1][0]-frames[i][0])*1000 for i in indices]
            seconds = sum(gaps)/1000
            return dict(interval_ms=summary(gaps),processing_ms=summary([frames[i][2] for i in indices]),
                        actual_fps=round(len(gaps)/seconds,2),
                        simulation_hz=round((frames[indices[-1]+1][1]-frames[indices[0]][1])/seconds,2))

        active = [i for i in range(len(frames)-1) if frames[i][1] >= 5]
        row = dict(entry_ms=round((frames[0][3]-entry)*1000,3),
                   first_frame_ms=round(frames[0][2],3),active=stats(active),last_tick=tick)
        if parry_tick is not None:
            row['impact'] = stats([i for i in active if parry_tick-4 <= frames[i][1] <= parry_tick+32])
        report['stages'][stage] = row

    def play(game, flow, *, default_art, app):
        nonlocal phase
        phase = 'combat'
        entry = action_times[0]
        stage_loop(game,flow,app,entry)
        if not startup_only:
            report['startup']['new_game_to_combat_ms'] = report['stages'][1]['entry_ms']
            for stage in range(2,26):
                game,flow = session(stage)
                stage_loop(game,flow,app,perf_counter())
        return 'main'

    action_times = []
    get_events = canvas.get_events

    def front_events():
        events = get_events()
        if phase == 'title' and any(e.type == s.SDL_KEYDOWN and e.key == s.SDLK_RETURN for e in events):
            action_times.append(perf_counter())
        return events

    window_patch = nullcontext() if desktop else patch.object(canvas,'SDL_CreateWindow',hidden)
    focus_patch = nullcontext() if desktop else patch.object(
        canvas,'SDL_GetWindowFlags',lambda win:flags(win)|s.SDL_WINDOW_INPUT_FOCUS)
    with TemporaryDirectory() as folder, window_patch, focus_patch, \
         patch.dict(os.environ,SDL_VIDEODRIVER='windows',SDL_AUDIODRIVER='dummy',CHECKMATE_AUDIO='1'), \
         patch.object(canvas,'open_canvas',open_window), patch.object(canvas,'update_canvas',display_frame), \
         patch.object(canvas,'get_events',front_events), patch.object(FrontRenderer,'draw_screen',draw_front):
        launch(main._new_stage_game,play,path=Path(folder)/'save.json')
    if startup_only:
        assert 'chapter_select_ms' in report['startup']
    output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--desktop',action='store_true',help='Require real Windows input focus')
    parser.add_argument('--startup-only',action='store_true',help='Sample in a fresh process')
    args = parser.parse_args()
    measure(args.output,desktop=args.desktop,startup_only=args.startup_only)
