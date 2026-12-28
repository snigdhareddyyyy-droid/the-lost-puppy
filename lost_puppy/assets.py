"""Loads images and sounds, and caches images at the sizes being drawn."""

from pathlib import Path

import pygame

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WALL_NAMES = ("tree", "bush", "apple_tree", "stump", "rock")


class Assets:
    def __init__(self):
        self.originals = {p.stem: pygame.image.load(p).convert_alpha()
                          for p in ASSETS.iterdir() if p.suffix in (".png", ".jpg")}
        # The title art is black; brighten it so it reads on the background.
        self.originals["title"].fill((255, 246, 214), special_flags=pygame.BLEND_RGB_MAX)
        self.cache = {}
        self.fonts = {}
        self.muted = False
        self.bump = None
        if pygame.mixer.get_init():
            try:
                self.bump = pygame.mixer.Sound(ASSETS / "bump.ogg")
                pygame.mixer.music.load(ASSETS / "music.ogg")
                pygame.mixer.music.set_volume(0.5)
                pygame.mixer.music.play(-1)
            except pygame.error:
                self.bump = None

    def clear_cache(self):
        self.cache.clear()

    def fit(self, name, width, height, flip=False):
        """Scale to fit inside the box, keeping proportions."""
        key = (name, width, height, flip)
        if key not in self.cache:
            image = self.originals[name]
            k = min(width / image.get_width(), height / image.get_height())
            size = (max(1, round(image.get_width() * k)), max(1, round(image.get_height() * k)))
            image = pygame.transform.smoothscale(image, size)
            self.cache[key] = pygame.transform.flip(image, True, False) if flip else image
        return self.cache[key]

    def cover(self, name, size):
        """Scale to fill the whole area, cropping the overflow."""
        key = (name, size)
        if key not in self.cache:
            image = self.originals[name]
            k = max(size[0] / image.get_width(), size[1] / image.get_height())
            scaled = pygame.transform.smoothscale(
                image, (round(image.get_width() * k) + 1, round(image.get_height() * k) + 1))
            area = pygame.Rect((0, 0), size)
            area.center = scaled.get_rect().center
            self.cache[key] = scaled.subsurface(area.clip(scaled.get_rect())).convert()
        return self.cache[key]

    def font(self, size):
        size = max(10, int(size))
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

    def play_bump(self):
        if self.bump and not self.muted:
            self.bump.play()

    def toggle_mute(self):
        self.muted = not self.muted
        if pygame.mixer.get_init():
            pygame.mixer.music.set_volume(0 if self.muted else 0.5)
