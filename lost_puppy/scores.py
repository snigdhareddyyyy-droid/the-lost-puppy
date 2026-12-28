"""Best score and best level times, kept in a JSON file or the browser."""

import json
from pathlib import Path

from . import web

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "highscores.json"


class Scores:
    def __init__(self, path=DEFAULT_PATH):
        self.path = web.BrowserStorage() if web.IN_BROWSER else Path(path)
        self.best_score = 0
        self.best_times = {}
        try:
            data = json.loads(self.path.read_text())
            self.best_score = int(data["best_score"])
            self.best_times = {str(k): float(v) for k, v in data["best_times"].items()}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass  # missing or damaged file: start fresh

    def record_score(self, score):
        if score <= self.best_score:
            return False
        self.best_score = score
        self._save()
        return True

    def record_time(self, level_name, seconds):
        if seconds >= self.best_times.get(level_name, float("inf")):
            return False
        self.best_times[level_name] = round(seconds, 1)
        self._save()
        return True

    def _save(self):
        data = {"best_score": self.best_score, "best_times": self.best_times}
        try:
            self.path.write_text(json.dumps(data, indent=2))
        except OSError:
            pass  # a read-only folder should not stop the game
