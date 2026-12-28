# The Lost Puppy

A maze game made with Python and Pygame. Guide the puppy through a forest maze
to its house, collect bones on the way, and get there before the timer runs out.

**[Play it in your browser](https://snigdhareddyyyy-droid.github.io/the-lost-puppy/)**
(needs a keyboard; the first load takes a few seconds)

![Playing the medium level](docs/playing.png)

| Menu | Levels | Level cleared |
| --- | --- | --- |
| ![Menu](docs/menu.png) | ![Levels](docs/levels.png) | ![Cleared](docs/cleared.png) |

## Features

- **Scrolling camera** that glides after the puppy and stops at the maze edges
- **Any window size**: resize freely or go full screen, and everything rescales
- **New maze every game**, with more than one route to the exit
- **Three levels**, from 21 x 21 to 41 x 41 tiles
- **Fair timer**: each limit is based on the length of that maze's shortest route
- **Mini-map, hints and pause**
- **Saved best score and best time per level**

## Run it on your computer

Needs Python 3.10 or newer.

```bash
git clone https://github.com/snigdhareddyyyy-droid/the-lost-puppy.git
cd the-lost-puppy
python3 -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Controls

| Key | Action |
| --- | --- |
| Arrow keys or WASD | Move (hold to run) |
| H | Show the way for a few seconds (costs 15 points) |
| Tab | Show or hide the mini-map |
| P or Esc | Pause |
| F or F11 | Full screen |
| M | Mute |

## Scoring

| Event | Points |
| --- | --- |
| Bone | +10 |
| Level cleared | +100 easy, +200 medium, +300 hard |
| Each second left | +5 |
| Each life left | +50 |
| Hint | -15 |

You have three lives. Walking into a wall from a standstill costs one, and so
does running out of time, which also restarts the clock. Running into a wall
while holding a key is safe.

## Code layout

| File | Purpose |
| --- | --- |
| `main.py` | Starts the game |
| `lost_puppy/maze.py` | Maze generation (depth-first search) and shortest path (breadth-first search) |
| `lost_puppy/session.py` | Rules: levels, lives, timer, score |
| `lost_puppy/camera.py` | Scrolling camera |
| `lost_puppy/app.py` | Window, input and drawing |
| `lost_puppy/assets.py` | Images, fonts and sound |
| `lost_puppy/scores.py` | Saved best results |
| `lost_puppy/web.py` | The parts that differ in a browser |
| `build_web.py` | Builds the browser version with [pygbag](https://pygame-web.github.io/) |

Run the tests with `python -m unittest`.
