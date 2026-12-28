import random
import tempfile
import unittest
from pathlib import Path

from lost_puppy import maze
from lost_puppy.camera import Camera
from lost_puppy.scores import Scores
from lost_puppy.session import LEVELS, Session


def walk(session, route):
    for row, col in route:
        result = session.move(row - session.player[0], col - session.player[1])
    return result


class MazeTests(unittest.TestCase):
    def test_every_path_cell_is_reachable(self):
        for seed in range(20):
            grid = maze.generate(21, 31, 0.1, random.Random(seed))
            for r, row in enumerate(grid):
                for c, cell in enumerate(row):
                    if cell == maze.PATH and (r, c) != (1, 1):
                        self.assertTrue(maze.solve(grid, (1, 1), (r, c)))

    def test_border_is_solid(self):
        grid = maze.generate(21, 21, 0.2, random.Random(1))
        self.assertTrue(all(grid[0]) and all(grid[-1]))
        self.assertTrue(all(row[0] and row[-1] for row in grid))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.s = Session(0, random.Random(3))

    def test_walking_alone_scores_nothing(self):
        self.s.bones.clear()
        step = maze.solve(self.s.grid, self.s.player, self.s.goal)[0]
        walk(self.s, [step, (1, 1), step])
        self.assertEqual(self.s.score, 0)

    def test_bone_scores_once(self):
        step = maze.solve(self.s.grid, self.s.player, self.s.goal)[0]
        self.s.bones = {step}
        walk(self.s, [step, (1, 1), step])
        self.assertEqual(self.s.score, 10)

    def test_wall_costs_one_life_then_a_safe_moment(self):
        self.assertEqual(self.s.move(-1, 0), "hit")
        self.assertEqual(self.s.move(-1, 0), "blocked")
        self.assertEqual(self.s.lives, 2)
        self.s.tick(1.1)
        self.assertEqual(self.s.move(-1, 0), "hit")
        self.s.tick(1.1)
        self.assertEqual(self.s.move(-1, 0), "lost")

    def test_timeout_costs_a_life_and_restarts_the_clock(self):
        self.assertEqual(self.s.tick(self.s.time_limit), "hit")
        self.assertEqual(self.s.time_left, self.s.time_limit)
        self.s.tick(self.s.time_limit)
        self.assertEqual(self.s.tick(self.s.time_limit), "lost")
        self.assertEqual((self.s.lives, self.s.seconds_left), (0, 0))

    def test_clear_bonus_matches_breakdown(self):
        self.s.bones.clear()
        self.s.tick(5)
        self.assertEqual(walk(self.s, maze.solve(self.s.grid, (1, 1), self.s.goal)), "cleared")
        expected = 100 + (self.s.time_limit - 5) * 5 + 3 * 50
        self.assertEqual(self.s.score, expected)
        self.assertEqual(sum(p for _, p in self.s.breakdown), expected)

    def test_hint_needs_points(self):
        self.assertEqual(self.s.use_hint(), [])
        self.s.score = 20
        self.assertTrue(self.s.use_hint())
        self.assertEqual(self.s.score, 5)


class CameraTests(unittest.TestCase):
    def test_stops_at_edges_and_centres_small_worlds(self):
        cam = Camera()
        cam.follow((0, 0), (10, 10), (30, 30))
        self.assertEqual((cam.x, cam.y), (0, 0))
        cam.follow((30, 15), (10, 10), (30, 30))
        self.assertEqual((cam.x, cam.y), (20, 10))
        cam.follow((5, 5), (40, 10), (30, 30))
        self.assertEqual(cam.x, -5)


class ScoresTests(unittest.TestCase):
    def test_saves_only_improvements_and_survives_bad_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "s.json"
            path.write_text("[not json")
            scores = Scores(path)
            self.assertTrue(scores.record_score(50))
            self.assertFalse(scores.record_score(40))
            scores.record_time("Easy", 12.34)
            again = Scores(path)
            self.assertEqual((again.best_score, again.best_times), (50, {"Easy": 12.3}))
