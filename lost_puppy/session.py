"""Game rules: levels, lives, timer and scoring. No pygame in here."""

import math
import random
from dataclasses import dataclass

from . import maze

START_LIVES = 3
BONE_POINTS = 10
SECOND_POINTS = 5
LIFE_POINTS = 50
HINT_COST = 15
SAFE_SECONDS = 1.0  # no second penalty straight after losing a life


@dataclass(frozen=True)
class Level:
    name: str
    size: int
    bones: int
    seconds_per_step: float
    clear_points: int
    loops: float


LEVELS = (
    Level("Easy", 21, 5, 0.55, 100, 0.10),
    Level("Medium", 31, 8, 0.45, 200, 0.08),
    Level("Hard", 41, 12, 0.38, 300, 0.06),
)


class Session:
    """One run, from the chosen level until the last level or no lives left."""

    def __init__(self, level_index=0, rng=random):
        self.rng = rng
        self.score = 0
        self.lives = START_LIVES
        self.start_level(level_index)

    def start_level(self, index):
        self.level_index = index
        self.level = LEVELS[index]
        size = self.level.size
        self.grid = maze.generate(size, size, self.level.loops, self.rng)
        self.start = (1, 1)
        self.goal = (size - 2, size - 2)
        self.player = self.start

        # The limit depends on this maze's real length, so it is always fair.
        steps = len(maze.solve(self.grid, self.start, self.goal))
        self.time_limit = 15 + math.ceil(steps * self.level.seconds_per_step)
        self.time_left = float(self.time_limit)
        self.elapsed = 0.0

        free = [
            (r, c)
            for r in range(size)
            for c in range(size)
            if self.grid[r][c] == maze.PATH and (r, c) not in (self.start, self.goal)
        ]
        self.bones = set(self.rng.sample(free, self.level.bones))
        self.safe_for = 0.0
        self.state = "playing"  # playing, cleared or lost
        self.breakdown = []

    @property
    def is_last_level(self):
        return self.level_index == len(LEVELS) - 1

    @property
    def seconds_left(self):
        """Whole seconds, as shown on screen and as used for the time bonus."""
        return max(0, math.ceil(self.time_left))

    def is_open(self, dr, dc):
        row, col = self.player
        return self.grid[row + dr][col + dc] == maze.PATH

    def move(self, dr, dc, penalise=True):
        """Try one step. Returns moved, bone, cleared, hit, lost or blocked."""
        if self.state != "playing":
            return "blocked"
        if not self.is_open(dr, dc):
            if penalise and self.safe_for <= 0:
                return self._lose_life()
            return "blocked"
        self.player = (self.player[0] + dr, self.player[1] + dc)
        if self.player in self.bones:
            self.bones.remove(self.player)
            self.score += BONE_POINTS
            return "bone"
        if self.player == self.goal:
            self._clear_level()
            return "cleared"
        return "moved"

    def tick(self, dt):
        """Advance the clock. Returns hit or lost when time ran out, else None."""
        if self.state != "playing":
            return None
        self.elapsed += dt
        self.safe_for = max(0.0, self.safe_for - dt)
        self.time_left -= dt
        if self.time_left > 0:
            return None
        self.time_left = 0.0
        result = self._lose_life()
        if result == "hit":
            self.time_left = float(self.time_limit)
        return result

    def use_hint(self):
        """Pay for a hint and return the route to the exit, or [] if too poor."""
        if self.state != "playing" or self.score < HINT_COST:
            return []
        self.score -= HINT_COST
        return maze.solve(self.grid, self.player, self.goal)

    def _lose_life(self):
        self.lives -= 1
        self.safe_for = SAFE_SECONDS
        if self.lives <= 0:
            self.state = "lost"
            return "lost"
        return "hit"

    def _clear_level(self):
        self.state = "cleared"
        self.breakdown = [
            ("Level cleared", self.level.clear_points),
            (f"Time bonus ({self.seconds_left}s x {SECOND_POINTS})",
             self.seconds_left * SECOND_POINTS),
            (f"Lives bonus ({self.lives} x {LIFE_POINTS})", self.lives * LIFE_POINTS),
        ]
        self.score += sum(points for _, points in self.breakdown)
