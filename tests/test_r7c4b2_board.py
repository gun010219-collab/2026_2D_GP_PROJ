import unittest
from types import SimpleNamespace
from unittest.mock import patch

from board import is_light_tile
from stage5_art_renderer import _board_tile, _polygon_data, draw_board_tiles


class BoardBatchTests(unittest.TestCase):
    def test_board_batches_keep_the_original_vertices_uvs_and_triangles(self):
        canvas = SimpleNamespace(renderer=object())
        images = {name:SimpleNamespace(texture=object()) for name in ('light','dark')}
        with patch('sdl2.SDL_RenderGeometry',return_value=0) as submit:
            draw_board_tiles(canvas,images)
        self.assertEqual(submit.call_count,2)
        for light, name, call in zip((True,False),('light','dark'),submit.call_args_list):
            renderer,texture,vertices,count,indices,index_count = call.args
            self.assertIs(renderer,canvas.renderer)
            self.assertIs(texture,images[name].texture)
            self.assertEqual((count,index_count),(200,300))
            cells = [(col,row) for col in range(10) for row in range(10)
                     if is_light_tile(col,row)==light]
            for i,cell in enumerate(cells):
                original, triangles = _polygon_data(_board_tile(*cell),(255,255,255,255))
                self.assertEqual([bytes(v) for v in vertices[4*i:4*i+4]],
                                 [bytes(v) for v in original])
                self.assertEqual(indices[6*i:6*i+6],[4*i+index for index in triangles])
