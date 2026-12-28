"""The few things that work differently when the game runs in a browser."""

import platform
import random
import sys

IN_BROWSER = sys.platform == "emscripten"
STORAGE_KEY = "the-lost-puppy-scores"


def seed_random():
    """Browser Python starts with the same seed on every visit, so set our own."""
    random.seed(f"{platform.window.Date.now()} {platform.window.Math.random()}")


def page_size():
    window = platform.window
    return max(1, int(window.innerWidth)), max(1, int(window.innerHeight))


def fit_canvas():
    """Tell the page that the canvas has a new shape."""
    platform.window.window_resize()


def toggle_fullscreen():
    document = platform.window.document
    if document.fullscreenElement:
        document.exitFullscreen()
    else:
        document.documentElement.requestFullscreen()


class BrowserStorage:
    """Stands in for the score file's Path, using the browser's local storage."""

    def read_text(self):
        return str(platform.window.localStorage.getItem(STORAGE_KEY) or "")

    def write_text(self, text):
        platform.window.localStorage.setItem(STORAGE_KEY, text)
