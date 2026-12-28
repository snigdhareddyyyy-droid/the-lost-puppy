"""Plays the real game without a window, using ordinary key events."""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from lost_puppy import maze
from lost_puppy.app import App
from lost_puppy.scores import Scores

ARROWS = {(0, 1): pygame.K_RIGHT, (0, -1): pygame.K_LEFT,
          (1, 0): pygame.K_DOWN, (-1, 0): pygame.K_UP}


class AppTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.app = App(scores=Scores(Path(self.folder.name) / "s.json"))

    def tearDown(self):
        pygame.quit()
        self.folder.cleanup()

    def press(self, key, release=True):
        self.app.handle(pygame.event.Event(pygame.KEYDOWN, key=key))
        if release:
            self.app.handle(pygame.event.Event(pygame.KEYUP, key=key))

    def finish_level(self):
        s = self.app.session
        for row, col in maze.solve(s.grid, s.player, s.goal):
            self.press(ARROWS[row - s.player[0], col - s.player[1]])
            for _ in range(9):
                self.app.update(1 / 60)
            if self.app.scene == "playing":
                x, y = self.app.to_screen(*self.app.drawn)
                self.assertTrue(-1 <= x <= self.app.w - self.app.tile + 1, x)
                self.assertTrue(self.app.hud_h - 1 <= y <= self.app.h - self.app.tile + 1, y)

    def test_full_run_keeps_the_puppy_in_view(self):
        self.press(pygame.K_RETURN)
        self.press(pygame.K_1)
        for scene in ("cleared", "cleared", "won"):
            self.finish_level()
            self.assertEqual(self.app.scene, scene)
            self.assertEqual(self.app.scores.best_score, self.app.session.score)
            self.app.draw()
            if scene == "cleared":
                self.press(pygame.K_RETURN)

    def test_every_screen_draws_at_many_sizes(self):
        for size in ((420, 360), (500, 900), (1280, 720), (2560, 1080)):
            self.app.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            self.app.handle(pygame.event.Event(pygame.VIDEORESIZE, w=size[0], h=size[1], size=size))
            self.app.play(0)
            for scene in ("menu", "levels", "playing", "paused", "cleared", "lost", "won"):
                self.app.scene = scene
                self.app.draw()
                bounds = pygame.Rect((0, 0), size)
                rects = [rect for rect, _ in self.app.buttons]
                for i, rect in enumerate(rects):
                    self.assertTrue(bounds.contains(rect), (size, scene, rect))
                    self.assertEqual(rect.collidelist(rects[i + 1:]), -1, (size, scene))

    def test_pause_stops_the_clock(self):
        self.app.play(0)
        self.press(pygame.K_p)
        before = self.app.session.time_left
        self.app.update(5)
        self.assertEqual(self.app.session.time_left, before)

    def test_a_quick_second_tap_is_remembered(self):
        self.app.play(0)
        s = self.app.session
        direction = next(d for d in ARROWS if s.is_open(*d))
        self.press(ARROWS[direction])
        self.press(ARROWS[direction])
        for _ in range(30):
            self.app.update(1 / 60)
        self.assertEqual(s.player, (1 + 2 * direction[0], 1 + 2 * direction[1]))

    def test_holding_a_key_stops_at_walls_without_penalty(self):
        self.app.play(0)
        s = self.app.session
        direction = next(d for d in ARROWS if s.is_open(*d))
        self.press(ARROWS[direction], release=False)
        for _ in range(300):
            self.app.update(1 / 60)
        self.assertEqual(s.lives, 3)
        self.assertFalse(s.is_open(*direction))


if __name__ == "__main__":
    unittest.main()
