"""Check both release credit layouts and the actual Hangul font through SDL."""
import os
import unittest
from unittest.mock import patch

from front_menu import FrontRenderer, buttons
from save_manager import SaveData
from settings_menu import Rect
from settings_renderer import SettingsRenderer
from tools.stage5_art_preview import open_preview


class FrontCreditsTests(unittest.TestCase):
    def test_both_credits_render_solo_creator_with_hangul_glyphs(self):
        from pico2d import pico2d as canvas
        from sdl2.sdlttf import TTF_GlyphIsProvided

        expected = [
            'CREDITS', 'CREATED & DIRECTED BY', '박건',
            'Game Design · Programming', 'Art Direction · Game Production',
            'SOLO GAME PROJECT', 'Thank you for playing.',
        ]
        data = SaveData()
        self.assertEqual(buttons('credits',data)[0].rect,Rect(539,120,362,56))
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy'):
            open_preview(canvas,capture=True)
            try:
                for themed in (True,False):
                    with self.subTest(themed=themed):
                        ui = SettingsRenderer(canvas,themed=themed)
                        front = None
                        rasterize = canvas.TTF_RenderUTF8_Blended
                        glyphs = []

                        def render(font,text,color):
                            if text.decode('utf-8') == '박건':
                                glyphs.extend(TTF_GlyphIsProvided(font,ord(char)) for char in '박건')
                            return rasterize(font,text,color)

                        try:
                            with patch.object(canvas,'TTF_RenderUTF8_Blended',side_effect=render):
                                front = FrontRenderer(canvas,ui)
                                target, method = (ui.theme,'text') if themed else (front,'title')
                                with patch.object(target,method,wraps=getattr(target,method)) as drawn:
                                    front.draw_screen('credits',data,'',0)
                                rows = sorted((call.args for call in drawn.call_args_list),
                                              key=lambda args:args[2],reverse=True)
                            self.assertEqual([row[0] for row in rows if row[0]!='RETURN'],expected)
                            self.assertEqual(len(glyphs),2)
                            self.assertTrue(all(glyphs),glyphs)
                            self.assertEqual(len(set(glyphs)),2)
                        finally:
                            if front is not None:
                                front.close()
                            ui.close()
            finally:
                canvas.close_canvas()
                canvas.window = canvas.renderer = None
