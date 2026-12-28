"""Maze generation and path finding. No pygame in here, so it is easy to test."""

import random
from collections import deque

WALL, PATH = 1, 0
DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))


def generate(rows, cols, loops=0.0, rng=random):
    """Carve a maze with depth-first search.

    `rows` and `cols` must be odd. `loops` is the share of inner walls opened
    afterwards, which gives the player more than one route.
    """
    if rows % 2 == 0 or cols % 2 == 0:
        raise ValueError("rows and cols must be odd")

    grid = [[WALL] * cols for _ in range(rows)]
    grid[1][1] = PATH
    stack = [(1, 1)]
    while stack:
        row, col = stack[-1]
        options = [
            (dr, dc)
            for dr, dc in DIRECTIONS
            if 0 < row + 2 * dr < rows
            and 0 < col + 2 * dc < cols
            and grid[row + 2 * dr][col + 2 * dc] == WALL
        ]
        if not options:
            stack.pop()
            continue
        dr, dc = rng.choice(options)
        grid[row + dr][col + dc] = PATH
        grid[row + 2 * dr][col + 2 * dc] = PATH
        stack.append((row + 2 * dr, col + 2 * dc))

    # Walls that separate exactly two corridors can be opened safely.
    openable = [
        (r, c)
        for r in range(1, rows - 1)
        for c in range(1, cols - 1)
        if grid[r][c] == WALL and (r % 2) != (c % 2)
    ]
    for r, c in rng.sample(openable, int(len(openable) * loops)):
        grid[r][c] = PATH
    return grid


def solve(grid, start, goal):
    """Return the shortest list of cells after `start` up to and including `goal`."""
    came_from = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            break
        for dr, dc in DIRECTIONS:
            nxt = (cell[0] + dr, cell[1] + dc)
            if grid[nxt[0]][nxt[1]] == PATH and nxt not in came_from:
                came_from[nxt] = cell
                queue.append(nxt)
    if goal not in came_from:
        return []
    route, cell = [], goal
    while cell != start:
        route.append(cell)
        cell = came_from[cell]
    return route[::-1]
