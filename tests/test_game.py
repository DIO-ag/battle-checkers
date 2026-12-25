"""Portability and gameplay smoke tests. Run with: python -m unittest discover -s tests -v"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

# Use SDL's headless drivers so the tests also run on CI machines without a monitor or sound card.
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402
from PIL import Image, ImageSequence  # noqa: E402

import main  # noqa: E402


class AssetTests(unittest.TestCase):
    IMAGES = {
        ("bg_images", "bg_1.jpg"): (1920, 1080),
        ("bg_images", "bg_2.jpg"): (474, 266),
        ("bg_images", "bg_3.jpg"): (474, 266),
        ("icons", "btn.jpg"): (500, 478),
        ("animations", "loading.gif"): (480, 205),
    }

    def test_all_runtime_assets_are_present_and_decodable(self):
        for parts, expected_size in self.IMAGES.items():
            with self.subTest(asset=parts):
                with Image.open(main.asset_path(*parts)) as image:
                    self.assertEqual(image.size, expected_size)
                    for frame in ImageSequence.Iterator(image):
                        frame.load()

        owns_mixer = pygame.mixer.get_init() is None
        if owns_mixer:
            pygame.mixer.init()
        try:
            for parts in (("mp3", "wenever.mp3"), ("mp3", "xuan.mp3"), ("sfx", "otto.mp3")):
                with self.subTest(asset=parts):
                    sound = pygame.mixer.Sound(main.asset_path(*parts))
                    self.assertGreater(sound.get_length(), 0)
        finally:
            if owns_mixer:
                pygame.quit()

    def test_asset_paths_do_not_depend_on_working_directory(self):
        original_directory = os.getcwd()
        with tempfile.TemporaryDirectory() as temporary_directory:
            try:
                os.chdir(temporary_directory)
                resolved = Path(main.asset_path("icons", "btn.jpg"))
                expected = ROOT / "assets" / "icons" / "btn.jpg"
                self.assertEqual(resolved.resolve(), expected.resolve())
                self.assertTrue(resolved.is_file())
            finally:
                os.chdir(original_directory)


class GameTests(unittest.TestCase):
    def setUp(self):
        self.board = main.CheckersBoard()

    def tearDown(self):
        pygame.quit()

    def test_initial_match_state(self):
        red, blue = self.board.pieces
        self.assertEqual(len(self.board.pieces), 2)
        self.assertEqual(red.color[0], self.board.RED)
        self.assertEqual(blue.color[0], self.board.BLUE)
        self.assertEqual((red.hp, blue.hp), (3, 3))
        self.assertEqual(self.board.current_turn, "RED")
        self.assertEqual(self.board.moves_left, 1)
        self.assertEqual(self.board.screen.get_size(), (1000, 1000))

    def test_board_and_status_render_in_a_headless_window(self):
        self.board.drawBoard()
        self.board.draw_turn_info()
        self.board.show_warning("射击测试 / Shooting test")
        self.board.draw_warning()
        pygame.display.flip()

        surface = pygame.display.get_surface()
        colors = {
            tuple(surface.get_at((x, y)))[:3]
            for x in range(0, self.board.BOARDSIZE, 20)
            for y in range(0, self.board.BOARDSIZE, 20)
        }
        self.assertIn(self.board.YELLOW, colors)
        self.assertIn(self.board.RED, colors)
        self.assertIn(self.board.BLUE, colors)

    def test_turn_switch_resets_turn_resources(self):
        self.board.moves_left = 0
        self.board.selected_piece = self.board.pieces[0]
        self.board.pieces[0].can_shoot = False

        self.board.switch_turn()

        self.assertEqual(self.board.current_turn, "BLUE")
        self.assertEqual(self.board.moves_left, 1)
        self.assertIsNone(self.board.selected_piece)
        self.assertTrue(all(piece.can_shoot for piece in self.board.pieces))

    def test_bullet_hit_reduces_health_and_is_removed(self):
        shooter, target = self.board.pieces
        incoming = main.Bullet(
            (target.center[0] - self.board.bullet_step_distance, target.center[1]),
            (1.0, 0.0),
            self.board.bullet_step_distance,
            shooter,
            self.board.bullet_max_steps,
        )
        self.board.bullets.append(incoming)

        self.board.switch_turn()

        self.assertEqual(target.hp, 2)
        self.assertEqual(self.board.bullets, [])

    def test_ai_takes_a_turn_and_returns_control_to_player(self):
        blue = self.board.pieces[1]
        starting_position = list(blue.center)
        self.board.switch_turn()  # 红方结束移动后进入蓝方回合
        self.assertEqual(self.board.current_turn, "BLUE")

        self.board.ai_think()

        self.assertEqual(self.board.current_turn, "RED")
        self.assertEqual(len(self.board.bullets), 1)
        self.assertLess(blue.center[0], starting_position[0])
        self.assertTrue(all(piece.can_shoot for piece in self.board.pieces))


class LifecycleTests(unittest.TestCase):
    class FakeLauncher:
        def __init__(self, start_requested):
            self.start_requested = start_requested

        def run(self):
            pass

    class FakeGame:
        def __init__(self):
            self.started = False

        def main(self):
            self.started = True

    def test_start_button_launches_the_game(self):
        launcher = self.FakeLauncher(start_requested=True)
        game = self.FakeGame()
        with mock.patch.object(main, "EnhancedStartWindow", return_value=launcher):
            with mock.patch.object(main, "CheckersBoard", return_value=game):
                main.main()
        self.assertTrue(game.started)

    def test_closing_the_launcher_does_not_start_a_match(self):
        launcher = self.FakeLauncher(start_requested=False)
        game = self.FakeGame()
        with mock.patch.object(main, "EnhancedStartWindow", return_value=launcher):
            with mock.patch.object(main, "CheckersBoard", return_value=game):
                main.main()
        self.assertFalse(game.started)


if __name__ == "__main__":
    unittest.main(verbosity=2)
