"""A camera that glides after the player and stops at the maze edges.

Positions are in tiles, not pixels, so resizing the window cannot break them.
"""

import math


class Camera:
    SPEED = 7.0

    def __init__(self):
        self.x = self.y = 0.0

    @staticmethod
    def _target(focus, view, world):
        if view >= world:
            return (world - view) / 2  # the maze fits: centre it
        return min(max(focus - view / 2, 0), world - view)

    def follow(self, focus, view, world, dt=None):
        """Move towards `focus`. With dt=None, jump there at once."""
        tx = self._target(focus[0], view[0], world[0])
        ty = self._target(focus[1], view[1], world[1])
        blend = 1.0 if dt is None else 1 - math.exp(-self.SPEED * dt)
        self.x += (tx - self.x) * blend
        self.y += (ty - self.y) * blend
