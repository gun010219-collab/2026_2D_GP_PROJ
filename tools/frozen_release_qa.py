"""Entry point for the separate frozen Windows QA build."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pico2d import pico2d as canvas
import sdl2 as s
from sdl2 import sdlmixer, sdlttf

from game_audio import MixerAudio
from tools.audio_review import verify
from tools.release_game_qa import run


def main(output,baseline):
    glyphs = []
    native = canvas.TTF_RenderUTF8_Blended
    reference = json.loads(baseline.read_bytes())['campaign']
    assert len(reference)==25 and sum(row[1]=='BOSS_CLEAR' for row in reference)==5

    def render(font,text,color):
        if text.decode('utf-8') == '박건':
            glyphs.extend(sdlttf.TTF_GlyphIsProvided(font,ord(char)) for char in '박건')
        return native(font,text,color)

    with TemporaryDirectory(prefix='checkmate-frozen-save-') as folder, \
         patch.object(canvas,'TTF_RenderUTF8_Blended',side_effect=render), \
         patch('tools.release_game_qa.release_campaign_rows',return_value=reference):
        report = run('direct3d11',output,folder)
    assert len(glyphs)==2 and all(glyphs) and glyphs[0]!=glyphs[1]
    assert report['continue_stage']==21 and 'credits' in report['frames']
    print('Frozen campaign, credits glyphs and save checks passed.',flush=True)

    os.environ['SDL_AUDIODRIVER'] = 'dummy'
    assert s.SDL_Init(s.SDL_INIT_AUDIO)==0
    try:
        assert sdlmixer.Mix_OpenAudio(44100,sdlmixer.MIX_DEFAULT_FORMAT,2,1024)==0
        try:
            verify(MixerAudio(sdlmixer))
        finally:
            sdlmixer.Mix_CloseAudio()
    finally:
        s.SDL_Quit()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--baseline',type=Path,required=True)
    args = parser.parse_args()
    main(args.output,args.baseline)
