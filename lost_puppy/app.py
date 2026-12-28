"""Window, input, drawing and the main loop."""

import asyncio
import math

import pygame

from . import maze, web
from .assets import WALL_NAMES, Assets
from .camera import Camera
from .scores import Scores
from .session import (BONE_POINTS, HINT_COST, LEVELS, SECOND_POINTS, START_LIVES, Session)

WINDOW = (960, 680)
MIN_WINDOW = (420, 360)
TILES_ACROSS = 11  # tiles visible along the shorter side
STEP_SECONDS = 0.13
HINT_SECONDS = 4.0

INK = (30, 41, 36)
CREAM = (255, 249, 232)
MUTED = (178, 196, 184)
SAND = ((236, 217, 174), (231, 211, 166))
HEDGE = (62, 112, 66)
HEDGE_SHADE = (44, 84, 50)
GREEN = (88, 180, 96)
AMBER = (240, 173, 62)
RED = (226, 82, 76)
GOLD = (255, 209, 92)

KEYS = {
    pygame.K_LEFT: (0, -1), pygame.K_a: (0, -1),
    pygame.K_RIGHT: (0, 1), pygame.K_d: (0, 1),
    pygame.K_UP: (-1, 0), pygame.K_w: (-1, 0),
    pygame.K_DOWN: (1, 0), pygame.K_s: (1, 0),
}


def clock_text(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


class App:
    def __init__(self, size=WINDOW, scores=None):
        pygame.init()
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error:
            pass  # no sound device: play silently
        pygame.display.set_caption("The Lost Puppy")
        if web.IN_BROWSER:
            web.seed_random()
            size = web.page_size()
        self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.fullscreen = False
        self.assets = Assets()
        pygame.display.set_icon(self.assets.fit("puppy", 64, 64))
        self.scores = scores or Scores()
        self.clock = pygame.time.Clock()
        self.camera = Camera()
        self.session = None
        self.scene = "menu"  # menu, levels, playing, paused, cleared, lost, won
        self.running = True
        self.buttons = []
        self.show_map = True
        self.new_best = False
        self.layout()
        if web.IN_BROWSER:
            web.fit_canvas()

    # ---------------------------------------------------------------- sizing

    def layout(self):
        """Work out every size from the current window."""
        self.w, self.h = self.screen.get_size()
        self.ui = max(0.45, min(self.w / 960, self.h / 680, 2.0))
        self.hud_h = round(76 * self.ui)
        view_h = max(1, self.h - self.hud_h)
        self.tile = max(24, min(self.w, view_h) // TILES_ACROSS)
        self.view = (self.w / self.tile, view_h / self.tile)
        self.assets.clear_cache()
        if self.session:
            self.follow()

    def follow_page_size(self):
        """In a browser the canvas always fills the page."""
        size = web.page_size()
        if size != self.screen.get_size():
            self.screen = pygame.display.set_mode(size)
            self.layout()
            web.fit_canvas()

    def toggle_fullscreen(self):
        if web.IN_BROWSER:
            web.toggle_fullscreen()  # follow_page_size does the rest
            return
        self.fullscreen = not self.fullscreen
        window = pygame.Window.from_display_module()
        if self.fullscreen:
            window.set_fullscreen(desktop=True)
        else:
            window.set_windowed()  # returns to the previous size
        self.screen = pygame.display.get_surface()
        self.layout()

    def px(self, value):
        return round(value * self.ui)

    # -------------------------------------------------------------- game flow

    def play(self, index):
        self.session = Session(index)
        self.enter_level()

    def next_level(self):
        self.session.start_level(self.session.level_index + 1)
        self.enter_level()

    def enter_level(self):
        self.scene = "playing"
        self.assets.clear_cache()  # drops the previous level's map
        self.held = []
        self.queued = None  # a quick tap made while still taking a step
        self.cooldown = 0.0
        self.drawn = [float(v) for v in self.session.player]  # animated position
        self.facing_left = False
        self.hint, self.hint_for = [], 0.0
        self.message, self.message_for = "", 0.0
        self.flash = 0.0
        self.new_best = False
        self.follow()

    def follow(self, dt=None):
        focus = (self.drawn[1] + 0.5, self.drawn[0] + 0.5)
        size = self.session.level.size
        self.camera.follow(focus, self.view, (size, size), dt)

    def say(self, text):
        self.message, self.message_for = text, 1.8

    def pause(self):
        if self.scene == "playing":
            self.scene = "paused"
            self.held = []
            self.queued = None

    def resume(self):
        self.scene = "playing"

    def finish(self, scene):
        self.scene = scene
        self.held = []
        self.flash = 0.0
        self.drawn = [float(v) for v in self.session.player]
        # Saved after every level, so quitting between levels keeps the score.
        self.new_best = self.scores.record_score(self.session.score)

    def step(self, direction, penalise):
        dr, dc = direction
        if dc:
            self.facing_left = dc < 0
        result = self.session.move(dr, dc, penalise)
        if result in ("moved", "bone", "cleared"):
            self.cooldown = STEP_SECONDS
        if result == "bone":
            self.say(f"+{BONE_POINTS} bone!")
        elif result == "cleared":
            self.scores.record_time(self.session.level.name, self.session.elapsed)
            self.finish("won" if self.session.is_last_level else "cleared")
        self.after_hit(result, "Ouch! You hit a wall")
        return result

    def after_hit(self, result, text):
        if result in ("hit", "lost"):
            self.assets.play_bump()
            self.flash = 0.35
        if result == "hit":
            self.say(f"{text}: -1 life")
        elif result == "lost":
            self.finish("lost")

    def ask_hint(self):
        route = self.session.use_hint()
        if route:
            self.hint, self.hint_for = route[:14], HINT_SECONDS
            self.say(f"Follow the dots: -{HINT_COST} points")
        else:
            self.say(f"A hint costs {HINT_COST} points")

    # ------------------------------------------------------------------ input

    def handle(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.VIDEORESIZE and not web.IN_BROWSER:
            if not self.fullscreen and (event.w < MIN_WINDOW[0] or event.h < MIN_WINDOW[1]):
                size = (max(event.w, MIN_WINDOW[0]), max(event.h, MIN_WINDOW[1]))
                self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
            else:
                self.screen = pygame.display.get_surface()
            self.layout()
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.pause()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action in self.buttons:
                if rect.collidepoint(event.pos):
                    action()
                    break
        elif event.type == pygame.KEYUP and event.key in KEYS and self.session:
            if event.key in self.held:
                self.held.remove(event.key)
        elif event.type == pygame.KEYDOWN:
            self.key(event.key)

    def key(self, key):
        if key in (pygame.K_f, pygame.K_F11):
            self.toggle_fullscreen()
        elif key == pygame.K_m:
            self.assets.toggle_mute()
        elif self.scene == "playing":
            if key in KEYS:
                # Only a deliberate press from standstill can cost a life;
                # turning a moment too early while running does not.
                standing = self.cooldown <= 0 and not self.held
                if key not in self.held:
                    self.held.append(key)
                if standing:
                    self.step(KEYS[key], penalise=True)
                else:
                    self.queued = key
            elif key in (pygame.K_ESCAPE, pygame.K_p):
                self.pause()
            elif key == pygame.K_h:
                self.ask_hint()
            elif key == pygame.K_TAB:
                self.show_map = not self.show_map
        else:
            action = self.shortcuts().get(key)
            if action:
                action()

    def go(self, scene):
        self.scene = scene

    def quit(self):
        # A web page cannot close itself, so quitting means the menu there.
        self.running = web.IN_BROWSER
        self.scene = "menu"

    def shortcuts(self):
        enter, esc = pygame.K_RETURN, pygame.K_ESCAPE
        levels = lambda: self.go("levels")
        menu = lambda: self.go("menu")
        retry = lambda: self.play(self.session.level_index)
        return {
            "menu": {enter: levels, pygame.K_a: levels, pygame.K_q: self.quit, esc: self.quit},
            "levels": {pygame.K_1: lambda: self.play(0), pygame.K_2: lambda: self.play(1),
                       pygame.K_3: lambda: self.play(2), esc: menu},
            "paused": {enter: self.resume, esc: self.resume, pygame.K_p: self.resume,
                       pygame.K_r: retry, pygame.K_q: menu},
            "cleared": {enter: self.next_level, pygame.K_q: menu, esc: menu},
            "lost": {enter: retry, pygame.K_p: levels, pygame.K_q: menu, esc: menu},
            "won": {enter: levels, pygame.K_p: levels, pygame.K_q: menu, esc: menu},
        }[self.scene]

    # ----------------------------------------------------------------- update

    def update(self, dt):
        if self.scene != "playing":
            return
        self.after_hit(self.session.tick(dt), "Time's up")
        if self.scene != "playing":
            return
        self.cooldown -= dt
        if self.cooldown <= 0:
            # Newest key first, falling back to older ones that are still held.
            keys = self.held + ([self.queued] if self.queued else [])
            self.queued = None
            for key in reversed(keys):
                if self.session.is_open(*KEYS[key]):
                    self.step(KEYS[key], penalise=False)
                    break
        for axis in (0, 1):
            gap = self.session.player[axis] - self.drawn[axis]
            reach = dt / STEP_SECONDS
            self.drawn[axis] += max(-reach, min(reach, gap))
        self.hint_for = max(0.0, self.hint_for - dt)
        self.message_for = max(0.0, self.message_for - dt)
        self.flash = max(0.0, self.flash - dt)
        self.follow(dt)

    # ---------------------------------------------------------------- drawing

    def text(self, text, size, color, center=None, max_width=None, **anchor):
        """Draw text, shrinking it when it would not fit."""
        size = self.px(size)
        font = self.assets.font(size)
        if max_width and font.size(text)[0] > max_width:
            font = self.assets.font(size * max_width / font.size(text)[0])
        image = font.render(text, True, color)
        rect = image.get_rect(center=center) if center else image.get_rect(**anchor)
        self.screen.blit(image, rect)
        return rect

    def panel(self, rect, color=INK, alpha=225):
        surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(surface, (*color, alpha), surface.get_rect(), border_radius=self.px(18))
        self.screen.blit(surface, rect)

    def button(self, label, center, action, width=300, color=GREEN, detail=None):
        rect = pygame.Rect(0, 0, self.px(width), self.px(62 if detail else 50))
        rect.center = center
        hover = rect.collidepoint(pygame.mouse.get_pos())
        shade = tuple(min(255, c + 22) for c in color) if hover else color
        pygame.draw.rect(self.screen, shade, rect, border_radius=self.px(14))
        room = rect.width - self.px(24)
        if detail:
            self.text(label, 24, INK, (rect.centerx, rect.y + self.px(21)), room)
            self.text(detail, 16, INK, (rect.centerx, rect.y + self.px(44)), room)
        else:
            self.text(label, 24, INK, rect.center, room)
        self.buttons.append((rect, action))

    def draw(self):
        self.buttons = []
        if self.scene in ("menu", "levels"):
            getattr(self, "draw_" + self.scene)()
        else:
            self.draw_world()
            self.draw_hud()
            if self.scene != "playing":
                self.draw_overlay()
        pygame.display.flip()

    def draw_menu(self):
        self.screen.blit(self.assets.cover("menu_background", (self.w, self.h)), (0, 0))
        cx = self.w // 2
        box = pygame.Rect(0, 0, self.px(460), self.px(560))
        box.center = (cx, self.h // 2)
        self.panel(box)
        title = self.assets.fit("title", self.px(360), self.px(190))
        self.screen.blit(title, title.get_rect(midtop=(cx, box.y + self.px(34))))
        puppy = self.assets.fit("puppy", self.px(180), self.px(170))
        self.screen.blit(puppy, puppy.get_rect(center=(cx, box.y + self.px(225))))
        self.text(f"Best score  {self.scores.best_score}", 24, GOLD, (cx, box.y + self.px(345)))
        self.button("Play  (Enter)", (cx, box.y + self.px(405)), lambda: self.go("levels"))
        if not web.IN_BROWSER:
            self.button("Quit  (Q)", (cx, box.y + self.px(467)), self.quit, color=MUTED)
        self.text("F  full screen      M  music and sound", 16, MUTED, (cx, box.y + self.px(525)))

    def draw_levels(self):
        self.screen.blit(self.assets.cover("forest_background", (self.w, self.h)), (0, 0))
        cx = self.w // 2
        box = pygame.Rect(0, 0, self.px(600), self.px(620))
        box.center = (cx, self.h // 2)
        self.panel(box)
        room = box.width - self.px(50)
        self.text("Choose a level", 38, CREAM, (cx, box.y + self.px(48)))
        self.text("Guide the puppy to the house in the far corner.", 19, MUTED,
                  (cx, box.y + self.px(88)), room)
        for i, level in enumerate(LEVELS):
            best = self.scores.best_times.get(level.name)
            detail = f"{level.size} x {level.size} maze, {level.bones} bones"
            detail += f", best time {best:.1f}s" if best else ""
            self.button(f"{i + 1}   {level.name}", (cx, box.y + self.px(148 + i * 74)),
                        lambda i=i: self.play(i), 440, (GREEN, AMBER, RED)[i], detail)
        lines = (
            "Move: arrow keys or WASD, hold to run",
            f"Bones: +{BONE_POINTS} each     Time left: +{SECOND_POINTS} per second",
            "Walking into a wall or running out of time costs a life",
            f"H  hint (-{HINT_COST} points)     Tab  map     P  pause",
        )
        for i, line in enumerate(lines):
            self.text(line, 18, CREAM, (cx, box.y + self.px(378 + i * 32)), room)
        self.button("Back  (Esc)", (cx, box.y + self.px(560)), lambda: self.go("menu"), 220, MUTED)

    def to_screen(self, row, col):
        return (round((col - self.camera.x) * self.tile),
                round((row - self.camera.y) * self.tile) + self.hud_h)

    def draw_world(self):
        s, t = self.session, self.tile
        self.screen.fill(HEDGE_SHADE)
        size = s.level.size
        first_col, first_row = max(0, math.floor(self.camera.x)), max(0, math.floor(self.camera.y))
        last_col = min(size, math.ceil(self.camera.x + self.view[0]) + 1)
        last_row = min(size, math.ceil(self.camera.y + self.view[1]) + 1)

        for row in range(first_row, last_row):
            for col in range(first_col, last_col):
                x, y = self.to_screen(row, col)
                # One spare pixel hides hairline gaps while scrolling.
                cell = pygame.Rect(x, y, t + 1, t + 1)
                if s.grid[row][col] == maze.PATH:
                    pygame.draw.rect(self.screen, SAND[(row + col) % 2], cell)
                    continue
                pygame.draw.rect(self.screen, HEDGE, cell)
                name = WALL_NAMES[(row * 7 + col * 13 + row * col) % len(WALL_NAMES)]
                image = self.assets.fit(name, int(t * 0.94), int(t * 0.94))
                self.screen.blit(image, image.get_rect(center=(x + t // 2, y + t // 2)))

        self.draw_house()
        if self.hint_for > 0:
            for row, col in self.hint:
                x, y = self.to_screen(row, col)
                pygame.draw.circle(self.screen, RED, (x + t // 2, y + t // 2), max(3, t // 9))

        bob = math.sin(pygame.time.get_ticks() / 250) * t * 0.05
        for row, col in s.bones:
            x, y = self.to_screen(row, col)
            image = self.assets.fit("bone", int(t * 0.62), int(t * 0.62))
            self.screen.blit(image, image.get_rect(center=(x + t // 2, y + t // 2 + bob)))

        # The puppy blinks while it is safe from a second penalty.
        if s.safe_for <= 0 or int(s.safe_for * 10) % 2 == 0:
            x, y = self.to_screen(*self.drawn)
            image = self.assets.fit("puppy", int(t * 0.92), int(t * 0.92), self.facing_left)
            self.screen.blit(image, image.get_rect(center=(x + t // 2, y + t // 2)))

        if self.show_map:
            self.draw_map()
        if self.message_for > 0 and self.scene == "playing":
            width = self.assets.font(self.px(22)).size(self.message)[0] + self.px(40)
            box = pygame.Rect(0, 0, min(width, self.w - 10), self.px(42))
            box.midbottom = (self.w // 2, self.h - self.px(20))
            self.panel(box)
            self.text(self.message, 22, CREAM, box.center, box.width - self.px(20))
        if self.flash > 0:
            tint = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            tint.fill((*RED, int(150 * self.flash / 0.35)))
            self.screen.blit(tint, (0, 0))

    def draw_house(self):
        t = self.tile
        x, y = self.to_screen(*self.session.goal)
        glow = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 300)
        pygame.draw.rect(self.screen, GOLD, (x, y, t, t), max(2, int(t * (0.05 + 0.05 * glow))))

        def at(px, py):
            return x + t * px, y + t * py

        pygame.draw.rect(self.screen, (190, 110, 62), (*at(0.22, 0.45), t * 0.56, t * 0.4))
        pygame.draw.polygon(self.screen, RED, [at(0.12, 0.48), at(0.5, 0.14), at(0.88, 0.48)])
        pygame.draw.circle(self.screen, INK, at(0.5, 0.67), t * 0.12)
        pygame.draw.rect(self.screen, INK, (*at(0.38, 0.67), t * 0.24 + 1, t * 0.18))

    def draw_map(self):
        s = self.session
        size = s.level.size
        dot = max(2, round(min(self.w, self.h) * 0.24 / size))
        side = dot * size
        pad = self.px(8)
        box = pygame.Rect(self.w - side - 3 * pad, self.hud_h + pad, side + 2 * pad, side + 2 * pad)
        x, y = self.to_screen(*self.drawn)
        if box.colliderect((x - self.tile, y - self.tile, self.tile * 3, self.tile * 3)):
            box.x = pad  # swap sides rather than cover the puppy
        key = ("map", id(s.grid), dot)
        if key not in self.assets.cache:
            image = pygame.Surface((side, side))
            image.fill(HEDGE_SHADE)
            for row in range(size):
                for col in range(size):
                    if s.grid[row][col] == maze.PATH:
                        image.fill(SAND[0], (col * dot, row * dot, dot, dot))
            self.assets.cache[key] = image
        self.panel(box, alpha=200)
        self.screen.blit(self.assets.cache[key], (box.x + pad, box.y + pad))
        for (row, col), color in ((s.goal, GOLD), (s.player, RED)):
            center = (box.x + pad + (col + 0.5) * dot, box.y + pad + (row + 0.5) * dot)
            pygame.draw.circle(self.screen, INK, center, dot * 1.6 + 1)
            pygame.draw.circle(self.screen, color, center, dot * 1.6)

    def draw_heart(self, cx, cy, r, color):
        pygame.draw.circle(self.screen, color, (cx - r * 0.5, cy - r * 0.3), r * 0.56)
        pygame.draw.circle(self.screen, color, (cx + r * 0.5, cy - r * 0.3), r * 0.56)
        pygame.draw.polygon(self.screen, color, [
            (cx - r * 0.98, cy - r * 0.02), (cx + r * 0.98, cy - r * 0.02), (cx, cy + r)])

    def draw_hud(self):
        s = self.session
        pygame.draw.rect(self.screen, INK, (0, 0, self.w, self.hud_h))
        low = s.seconds_left <= 10
        found = s.level.bones - len(s.bones)
        cells = (
            ("SCORE", str(s.score), CREAM),
            ("LEVEL", s.level.name, CREAM),
            ("TIME LEFT", clock_text(s.seconds_left), RED if low else CREAM),
            ("BONES", f"{found} / {s.level.bones}", CREAM),
            ("LIVES", None, RED),
        )
        width = self.w / len(cells)
        for i, (label, value, color) in enumerate(cells):
            cx = round(width * (i + 0.5))
            self.text(label, 14, MUTED, (cx, self.px(17)), width - self.px(10))
            if value is not None:
                self.text(value, 30, color, (cx, self.px(44)), width - self.px(10))
                continue
            for n in range(START_LIVES):
                heart = RED if n < s.lives else (72, 86, 79)
                self.draw_heart(cx + (n - 1) * self.px(30), self.px(43), self.px(11), heart)

        share = s.time_left / s.time_limit
        color = RED if low else AMBER if share < 0.4 else GREEN
        bar = self.px(7)
        pygame.draw.rect(self.screen, (58, 72, 65), (0, self.hud_h - bar, self.w, bar))
        pygame.draw.rect(self.screen, color, (0, self.hud_h - bar, round(self.w * share), bar))

    def draw_overlay(self):
        s = self.session
        shade = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
        shade.fill((*INK, 150))
        self.screen.blit(shade, (0, 0))
        cx = self.w // 2
        box = pygame.Rect(0, 0, self.px(520), self.px(490))
        box.center = (cx, self.h // 2)
        self.panel(box, alpha=245)

        menu = lambda: self.go("menu")
        levels = lambda: self.go("levels")
        retry = lambda: self.play(s.level_index)
        title, color, buttons = {
            "paused": ("Paused", CREAM, [("Resume  (Enter)", self.resume),
                                         ("New maze  (R)", retry), ("Main menu  (Q)", menu)]),
            "cleared": (f"{s.level.name} cleared!", GREEN,
                        [("Next level  (Enter)", self.next_level), ("Main menu  (Q)", menu)]),
            "lost": ("Game over", RED, [("Try again  (Enter)", retry),
                                        ("Choose level  (P)", levels), ("Main menu  (Q)", menu)]),
            "won": ("The puppy is home!", GOLD, [("Play again  (Enter)", levels),
                                                 ("Main menu  (Q)", menu)]),
        }[self.scene]
        self.text(title, 42, color, (cx, box.y + self.px(56)), box.width - self.px(40))

        y = box.y + self.px(108)
        rows = s.breakdown if self.scene in ("cleared", "won") else []
        for label, points in rows:
            self.text(label, 20, MUTED, midleft=(box.x + self.px(60), y))
            self.text(f"+{points}", 20, CREAM, midright=(box.right - self.px(60), y))
            y += self.px(32)
        y += self.px(16)
        self.text(f"Score  {s.score}", 32, CREAM, (cx, y))
        note = "New best score!" if self.new_best else f"Best score  {self.scores.best_score}"
        self.text(note, 20, GOLD, (cx, y + self.px(36)))

        y = box.bottom - self.px(44 + 60 * (len(buttons) - 1))
        for i, (label, action) in enumerate(buttons):
            self.button(label, (cx, y + self.px(60) * i), action, color=GREEN if i == 0 else MUTED)

    # ------------------------------------------------------------------- loop

    async def run(self):
        while self.running:
            # Cap dt so dragging the window cannot eat a chunk of the timer.
            dt = min(self.clock.tick(60) / 1000, 0.1)
            for event in pygame.event.get():
                self.handle(event)
            if web.IN_BROWSER:
                self.follow_page_size()
            self.update(dt)
            self.draw()
            await asyncio.sleep(0)  # lets the browser show the frame
        pygame.quit()
