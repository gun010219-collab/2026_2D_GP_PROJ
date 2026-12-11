from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from config import WINDOW_HEIGHT
from release_game import ReleaseGame
from settings_menu import AUDIO_ROWS, SettingsMenu


class FrontSettingsInputTests(unittest.TestCase):
    def setUp(self):
        self.app = ReleaseGame.__new__(ReleaseGame)
        self.app.menu = SettingsMenu()
        self.app.menu.is_open = True
        self.app.ending = None
        self.app.store = Mock()
        self.app.front = Mock()
        self.app.settings_renderer = Mock()
        self.app.display = Mock()
        self.app.audio = Mock()
        self.app.save_settings = Mock()
        self.canvas = self.app.canvas = Mock(
            SDL_QUIT=1,
            SDL_MOUSEMOTION=2,
            SDL_MOUSEBUTTONDOWN=3,
            SDL_BUTTON_LEFT=1,
            SDL_KEYDOWN=4,
            SDLK_F11=5,
            SDLK_ESCAPE=6,
            SDL_WINDOW_INPUT_FOCUS=1,
        )
        self.canvas.SDL_GetWindowFlags.return_value = self.canvas.SDL_WINDOW_INPUT_FOCUS
        self.motion = SimpleNamespace(type=self.canvas.SDL_MOUSEMOTION)
        self.escape = SimpleNamespace(type=self.canvas.SDL_KEYDOWN, key=self.canvas.SDLK_ESCAPE)
        self.quit = SimpleNamespace(type=self.canvas.SDL_QUIT)

    def run_batches(self, *batches):
        self.canvas.get_events.side_effect = batches
        with patch('release_game.sleep'):
            self.assertEqual(self.app.front_loop('main', False), 'exit')
        self.assertEqual(self.canvas.get_events.call_count, len(batches))

    def test_mouse_motion_does_not_drop_volume_click(self):
        plus = AUDIO_ROWS['bgm'][1]
        click = SimpleNamespace(
            type=self.canvas.SDL_MOUSEBUTTONDOWN, button=self.canvas.SDL_BUTTON_LEFT,
            x=plus.left, y=WINDOW_HEIGHT - 1 - plus.bottom,
        )
        initial_volume = self.app.menu.audio.bgm

        self.run_batches([self.motion, click], [self.quit])

        self.assertEqual(self.app.menu.audio.bgm, initial_volume + 5)
        self.app.save_settings.assert_called_once_with()
        self.app.audio.play.assert_called_once_with('ui_select')

    def test_mouse_motion_does_not_drop_escape_or_allow_it_to_reach_title(self):
        self.run_batches([self.motion, self.escape, self.escape], [self.quit])

        self.assertFalse(self.app.menu.is_open)
        self.app.audio.play.assert_called_once_with('ui_select')
