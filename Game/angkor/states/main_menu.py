"""
angkor/states/main_menu.py
MainMenu game state.
"""

import os
import sys
import math
import pygame

from angkor import constants as C
from angkor.audio  import AudioManager
from angkor.utils  import (
    load_image_safe, slice_spritesheet, center_on_canvas,
    extract_sprite_from_white_cell, extract_full_sprite_cell,
    clean_and_scale_sprite, make_directional_action_frames,
)
from angkor.exceptions import AngkorError, ImageLoadError


class MainMenu:
    """
    Rich 2D pixel-art main menu with animated particles, torch effects,
    character showcase, and navigable buttons.
    """

    MENU_ITEMS = ["Play", "Controls", "Credits", "Quit"]
    # Gold palette
    COLOR_GOLD        = (255, 215, 80)
    COLOR_GOLD_DIM    = (180, 145, 40)
    COLOR_AMBER       = (255, 175, 40)
    COLOR_CREAM       = (240, 228, 196)
    COLOR_DARK        = (12,  10,  8)
    COLOR_STONE       = (58,  52,  44)
    COLOR_MOSS        = (38,  72,  38)
    COLOR_BG_OVERLAY  = (6,   4,   2, 170)

    # Pixel font sizes (SysFont fallback)
    TITLE_SIZE  = 52
    BUTTON_SIZE = 28
    HINT_SIZE   = 18

    def __init__(self, screen, font_title, font_ui):
        self.screen   = screen
        self.font_title = font_title
        self.font_ui    = font_ui

        # ── Fonts ──────────────────────────────────────────────────
        try:
            self.font_big    = pygame.font.SysFont("couriernew", self.TITLE_SIZE,  bold=True)
            self.font_btn    = pygame.font.SysFont("couriernew", self.BUTTON_SIZE, bold=True)
            self.font_small  = pygame.font.SysFont("couriernew", self.HINT_SIZE)
            self.font_khmer  = pygame.font.SysFont("serif",      26, bold=True)
        except Exception:
            self.font_big   = pygame.font.Font(None, self.TITLE_SIZE)
            self.font_btn   = pygame.font.Font(None, self.BUTTON_SIZE)
            self.font_small = pygame.font.Font(None, self.HINT_SIZE)
            self.font_khmer = pygame.font.Font(None, 26)

        # ── Background ─────────────────────────────────────────────
        bg_path = os.path.join(C.ASSET_DIR, C.BACKGROUND1_FILE)
        if os.path.exists(bg_path):
            bg = load_image_safe(C.BACKGROUND1_FILE,
                                 fallback_size=(C.WIDTH, C.HEIGHT),
                                 fallback_color=(20, 40, 20))
        else:
            bg = load_image_safe(MENU_BG_FILE,
                                 fallback_size=(C.WIDTH, C.HEIGHT),
                                 fallback_color=(20, 40, 20))
        if bg.get_size() != (C.WIDTH, C.HEIGHT):
            bg = pygame.transform.smoothscale(bg, (C.WIDTH, C.HEIGHT))
        self.background = bg

        # ── Dark overlay (pixel-art darkness feel) ─────────────────
        self.overlay = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((6, 4, 2, 165))

        # ── Scanline overlay (CRT pixel feel) ──────────────────────
        self.scanlines = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        for y in range(0, C.HEIGHT, 2):
            pygame.draw.line(self.scanlines, (0, 0, 0, 28), (0, y), (C.WIDTH, y))

        # ── Character sprite (walk sheet, facing right) ─────────────
        walk_sheet = load_image_safe(C.PLAYER_WALK_SPRITE_FILE,
                                     fallback_size=C.PLAYER_SIZE,
                                     fallback_color=(200, 180, 160))
        frames = slice_spritesheet(walk_sheet, C.PLAYER_WALK_COLS, C.PLAYER_WALK_ROWS,
                                   target_size=(110, 110))
        # row index 2 = right-facing
        self.char_frames = frames[C.PLAYER_WALK_COLS * 2 : C.PLAYER_WALK_COLS * 3]
        self.char_frame_idx = 0
        self.char_anim_t    = 0.0
        self.char_bob_t     = 0.0

        # ── Particles ──────────────────────────────────────────────
        import random
        self._rng = random.Random(42)
        self.particles = [self._spawn_particle() for _ in range(60)]

        # ── Torch / fire emitters ──────────────────────────────────
        # Two torch positions on the left/right of the panel
        self.torch_positions = [(295, 205), (985, 205)]
        self.torch_t = 0.0
        self.torch_sparks = []   # list of [x,y, vx,vy, life, max_life, color]

        # ── Stone border tile size ─────────────────────────────────
        self.tile = 8   # pixel size of border tiles

        # ── Panel geometry ─────────────────────────────────────────
        self.panel_rect = pygame.Rect(260, 180, 760, 370)

        # ── Button geometry ────────────────────────────────────────
        btn_w, btn_h = 240, 44
        btn_x = C.WIDTH // 2 - btn_w // 2
        btn_start_y = 295
        btn_gap = 58
        self.btn_rects = [
            pygame.Rect(btn_x, btn_start_y + i * btn_gap, btn_w, btn_h)
            for i in range(len(self.MENU_ITEMS))
        ]

        # ── State ──────────────────────────────────────────────────
        self.selected_idx   = 0
        self.hover_idx      = -1
        self.time_t         = 0.0
        self.blink_t        = 0.0
        self.action_taken   = None   # 'play' | 'quit' | None
        self.show_controls  = False
        self.show_credits   = False

        # ── Pre-render title surfaces ───────────────────────────────
        self._title_en = "ANGKOR  MYSTERY"
        self._title_kh = u"\u1794\u178e\u17d2\u178f\u17b6\u179f\u17b6\u1795\u17d2\u178f\u17b9\u1794\u17bb\u179a\u17b6\u178e"

    # ── Particle helpers ───────────────────────────────────────────
    def _spawn_particle(self):
        import random
        rng = self._rng
        x    = rng.uniform(0, C.WIDTH)
        y    = rng.uniform(0, C.HEIGHT)
        vy   = rng.uniform(-18, -6)   # float upward
        life = rng.uniform(1.5, 5.0)
        size = rng.choice([1, 1, 1, 2, 2])
        kind = rng.choice(["dust", "dust", "ember", "lotus"])
        return {"x": x, "y": y, "vy": vy, "vx": rng.uniform(-4, 4),
                "life": life, "max": life, "size": size, "kind": kind}

    def _update_particles(self, dt):
        next_particles = []
        for p in self.particles:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["life"] -= dt
            if p["life"] > 0 and 0 <= p["x"] <= C.WIDTH:
                next_particles.append(p)
            else:
                next_particles.append(self._spawn_particle())
        self.particles = next_particles

    def _draw_particles(self):
        for p in self.particles:
            frac = p["life"] / p["max"]
            alpha = int(frac * 160)
            r, g, b = (220, 180, 80) if p["kind"] == "ember" else \
                      (190, 220, 160) if p["kind"] == "lotus" else \
                      (140, 160, 120)
            surf = pygame.Surface((p["size"]*2, p["size"]*2), pygame.SRCALPHA)
            pygame.draw.rect(surf, (r, g, b, alpha), surf.get_rect())
            self.screen.blit(surf, (int(p["x"]), int(p["y"])))

    # ── Torch helpers ──────────────────────────────────────────────
    def _update_torches(self, dt):
        import random, math
        self.torch_t += dt
        # Emit new sparks
        for (tx, ty) in self.torch_positions:
            if self._rng.random() < 0.55:
                angle = self._rng.uniform(math.pi * 1.1, math.pi * 1.9)
                speed = self._rng.uniform(25, 75)
                vx = math.cos(angle) * speed
                vy = math.sin(angle) * speed - 30
                life = self._rng.uniform(0.3, 0.8)
                r = self._rng.randint(220, 255)
                g = self._rng.randint(100, 200)
                self.torch_sparks.append(
                    [tx, ty - 8, vx, vy, life, life, (r, g, 20)])
        # Update sparks
        next_sparks = []
        for sp in self.torch_sparks:
            sp[4] -= dt
            if sp[4] > 0:
                sp[0] += sp[2] * dt
                sp[1] += sp[3] * dt
                sp[3] += 60 * dt  # gravity
                next_sparks.append(sp)
        self.torch_sparks = next_sparks[:200]

    def _draw_torches(self):
        import math
        for (tx, ty) in self.torch_positions:
            flicker = math.sin(self.torch_t * 7.3 + tx) * 0.3 + 0.7
            # Torch body (pixel stack)
            body_color = (130, 80, 30)
            pygame.draw.rect(self.screen, body_color, (tx - 4, ty, 8, 22))
            pygame.draw.rect(self.screen, (100, 60, 20), (tx - 5, ty + 4, 10, 14))
            # Flame layers (large → small, bottom → top)
            for layer, (fw, fh, fr, fg, fb) in enumerate([
                (14, 18, 255, 140, 20),
                (10, 14, 255, 200, 40),
                (6,  10, 255, 240, 100),
                (3,  6,  255, 255, 220),
            ]):
                a = int(200 * flicker)
                offset_x = int(math.sin(self.torch_t * 9 + layer) * 2)
                flame = pygame.Surface((fw, fh), pygame.SRCALPHA)
                pygame.draw.ellipse(flame, (fr, fg, fb, a), flame.get_rect())
                self.screen.blit(flame, (tx - fw//2 + offset_x, ty - fh + 4 + layer*2))
        # Draw sparks
        for sp in self.torch_sparks:
            frac = sp[4] / sp[5]
            alpha = int(frac * 220)
            r, g, b = sp[6]
            surf = pygame.Surface((2, 2), pygame.SRCALPHA)
            surf.fill((r, g, b, alpha))
            self.screen.blit(surf, (int(sp[0]), int(sp[1])))

    # ── Pixel border ───────────────────────────────────────────────
    def _draw_pixel_border(self, rect, color_outer, color_inner, thickness=2):
        """Draw a crisp pixel-art style double border."""
        t = self.tile
        r = rect
        # Outer border
        pygame.draw.rect(self.screen, color_outer,
                         (r.x - thickness, r.y - thickness,
                          r.w + thickness*2, r.h + thickness*2), thickness)
        # Corner accent pixels
        for cx, cy in [(r.x-thickness, r.y-thickness),
                       (r.right, r.y-thickness),
                       (r.x-thickness, r.bottom),
                       (r.right, r.bottom)]:
            pygame.draw.rect(self.screen, color_inner, (cx-2, cy-2, 6, 6))

        # Inner glow line
        pygame.draw.rect(self.screen, color_inner, r, 1)

    # ── Button drawing ─────────────────────────────────────────────
    def _draw_button(self, rect, label, selected, hovered):
        # Background fill
        if selected:
            bg_col = (80, 55, 10)
            border_col = self.COLOR_GOLD
            text_col   = self.COLOR_GOLD
        elif hovered:
            bg_col = (50, 38, 8)
            border_col = self.COLOR_AMBER
            text_col   = self.COLOR_AMBER
        else:
            bg_col = (22, 18, 8)
            border_col = (100, 85, 50)
            text_col   = self.COLOR_CREAM

        # Fill
        pygame.draw.rect(self.screen, bg_col, rect)
        # Border
        pygame.draw.rect(self.screen, border_col, rect, 2)
        # Corner accent pixels (pixel art style)
        for cx, cy in [rect.topleft, rect.topright,
                       rect.bottomleft, rect.bottomright]:
            pygame.draw.rect(self.screen, border_col, (cx-1, cy-1, 3, 3))

        # Selector arrow
        if selected:
            arrow_x = rect.x - 22
            arrow_y = rect.centery
            pygame.draw.polygon(self.screen, self.COLOR_GOLD, [
                (arrow_x, arrow_y - 6),
                (arrow_x + 12, arrow_y),
                (arrow_x, arrow_y + 6),
            ])

        # Label
        shadow_surf = self.font_btn.render(label, True, (0, 0, 0))
        text_surf   = self.font_btn.render(label, True, text_col)
        tx = rect.centerx - text_surf.get_width() // 2
        ty = rect.centery - text_surf.get_height() // 2
        self.screen.blit(shadow_surf, (tx + 2, ty + 2))
        self.screen.blit(text_surf,   (tx, ty))

    # ── Sub-screens ────────────────────────────────────────────────
    def _draw_subscreen(self, title, lines):
        """Draw a dark overlay panel with title + lines."""
        panel = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 200))
        self.screen.blit(panel, (0, 0))
        box = pygame.Rect(240, 120, 800, 480)
        pygame.draw.rect(self.screen, (18, 14, 8), box)
        pygame.draw.rect(self.screen, self.COLOR_GOLD, box, 3)
        # Title
        ts = self.font_btn.render(title, True, self.COLOR_GOLD)
        self.screen.blit(ts, (box.centerx - ts.get_width()//2, box.y + 18))
        pygame.draw.line(self.screen, self.COLOR_GOLD_DIM,
                         (box.x + 20, box.y + 52), (box.right - 20, box.y + 52), 1)
        # Content lines
        y = box.y + 68
        for ln in lines:
            if ln.startswith("##"):   # section header
                surf = self.font_btn.render(ln[2:], True, self.COLOR_AMBER)
            else:
                surf = self.font_small.render(ln, True, self.COLOR_CREAM)
            self.screen.blit(surf, (box.x + 30, y))
            y += surf.get_height() + 6
        # Back hint
        hint = self.font_small.render("[ ESC / BACKSPACE ] Back", True, self.COLOR_GOLD_DIM)
        self.screen.blit(hint, (box.centerx - hint.get_width()//2, box.bottom - 30))

    # ── Update ─────────────────────────────────────────────────────
    def update(self, dt):
        self.time_t  += dt
        self.blink_t += dt
        self.char_anim_t += dt
        self.char_bob_t  += dt
        if self.char_anim_t >= 0.14:
            self.char_anim_t -= 0.14
            self.char_frame_idx = (self.char_frame_idx + 1) % len(self.char_frames)
        self._update_particles(dt)
        self._update_torches(dt)

    def handle_event(self, event):
        """Returns 'play' if user started game, 'quit' if quit, else None."""
        if self.show_controls or self.show_credits:
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                self.show_controls = False
                self.show_credits  = False
            return None

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected_idx = (self.selected_idx + 1) % len(self.MENU_ITEMS)
                AudioManager.get_instance().play_sfx("pickup.wav")
            elif event.key in (pygame.K_UP, pygame.K_w):
                self.selected_idx = (self.selected_idx - 1) % len(self.MENU_ITEMS)
                AudioManager.get_instance().play_sfx("pickup.wav")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self._activate(self.selected_idx)

        elif event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            self.hover_idx = -1
            for i, r in enumerate(self.btn_rects):
                if r.collidepoint(mx, my):
                    self.hover_idx = i
                    break

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            for i, r in enumerate(self.btn_rects):
                if r.collidepoint(mx, my):
                    self.selected_idx = i
                    return self._activate(i)

        return None

    def _activate(self, idx):
        label = self.MENU_ITEMS[idx]
        if label == "Play":
            return "play"
        elif label == "Controls":
            self.show_controls = True
        elif label == "Credits":
            self.show_credits = True
        elif label == "Quit":
            return "quit"
        return None

    # ── Render ─────────────────────────────────────────────────────
    def render(self):
        import math

        # 1. Background
        self.screen.blit(self.background, (0, 0))
        self.screen.blit(self.overlay, (0, 0))

        # 2. Particles (behind panel)
        self._draw_particles()

        # 3. Torches
        self._draw_torches()

        # 4. Main panel background
        panel = self.panel_rect
        panel_surf = pygame.Surface((panel.w, panel.h), pygame.SRCALPHA)
        panel_surf.fill((10, 7, 3, 210))
        self.screen.blit(panel_surf, panel.topleft)

        # 5. Pixel border (double stone border)
        pygame.draw.rect(self.screen, (60, 48, 22), panel, 3)
        pygame.draw.rect(self.screen, self.COLOR_GOLD_DIM,
                         panel.inflate(8, 8), 2)
        # Corner ornaments
        for cx, cy in [panel.topleft, panel.topright,
                       panel.bottomleft, panel.bottomright]:
            pygame.draw.rect(self.screen, self.COLOR_GOLD, (cx-4, cy-4, 8, 8))

        # 6. Horizontal decorative divider (below title area)
        div_y = panel.y + 118
        pygame.draw.line(self.screen, self.COLOR_GOLD_DIM,
                         (panel.x + 16, div_y), (panel.right - 16, div_y), 1)
        # Small diamond on divider
        dm = (panel.centerx, div_y)
        pygame.draw.polygon(self.screen, self.COLOR_GOLD, [
            (dm[0]-6, dm[1]), (dm[0], dm[1]-6),
            (dm[0]+6, dm[1]), (dm[0], dm[1]+6)
        ])

        # 7. Animated title
        shimmer = abs(math.sin(self.time_t * 1.4))
        r = int(255)
        g = int(180 + shimmer * 55)
        b = int(40  + shimmer * 30)
        title_color  = (r, g, b)
        shadow_color = (30, 20, 0)

        # English title
        t1 = self.font_big.render(self._title_en, True, title_color)
        t1s = self.font_big.render(self._title_en, True, shadow_color)
        tx = panel.centerx - t1.get_width() // 2
        ty = panel.y + 26
        self.screen.blit(t1s, (tx + 3, ty + 3))
        self.screen.blit(t1,  (tx, ty))

        # Khmer subtitle
        t2 = self.font_khmer.render(self._title_kh, True, self.COLOR_CREAM)
        self.screen.blit(t2, (panel.centerx - t2.get_width()//2, ty + t1.get_height() + 2))

        # 8. Character sprite (floating bob on the left)
        char_img = self.char_frames[self.char_frame_idx]
        bob = math.sin(self.char_bob_t * 2.5) * 5
        char_x = panel.x - 60
        char_y = panel.y + 120 + int(bob)
        # Shadow ellipse under character
        sh = pygame.Surface((80, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0,0,0,80), sh.get_rect())
        self.screen.blit(sh, (char_x + 15, char_y + 105))
        self.screen.blit(char_img, (char_x, char_y))

        # 9. Buttons
        for i, (rect, label) in enumerate(zip(self.btn_rects, self.MENU_ITEMS)):
            selected = (i == self.selected_idx)
            hovered  = (i == self.hover_idx)
            self._draw_button(rect, label, selected, hovered)

        # 10. Keyboard hint
        if self.blink_t % 1.2 < 0.85:
            hint = self.font_small.render(
                "[W/S] Navigate   [ENTER] Select   [ESC] Quit",
                True, (160, 140, 90))
            self.screen.blit(hint,
                             (panel.centerx - hint.get_width()//2,
                              panel.bottom - 30))

        # 11. Version tag
        ver = self.font_small.render("v1.0  Phase 1", True, (80, 70, 50))
        self.screen.blit(ver, (C.WIDTH - ver.get_width() - 10, C.HEIGHT - 20))

        # 12. Scanlines (CRT effect)
        self.screen.blit(self.scanlines, (0, 0))

        # 13. Sub-screens overlay
        if self.show_controls:
            self._draw_subscreen("CONTROLS", [
                "##Movement",
                "  WASD / Arrow Keys  ..........  Move",
                "##Combat",
                "  SPACE / Left Click  ............  Basic Attack",
                "  E  ............................  Sword Slash (CD: 3s)",
                "  Q  ............................  Spin Slash  (CD: 3s)",
                "  X  ............................  Healing Aura (CD: 5s)",
                "##Interface",
                "  ESC  .........................  Quit Game",
            ])
        elif self.show_credits:
            self._draw_subscreen("CREDITS", [
                "##Development",
                "  Game Design  ...  Angkor Mystery Team",
                "  Programming  ...  Angkor Mystery Team",
                "  Art & Sprites  .  Angkor Mystery Team",
                "##Engine",
                "  Pygame-CE 2.5",
                "##Special Thanks",
                "  Inspired by the ancient Khmer civilization",
                "  and the temples of Angkor Wat, Cambodia.",
            ])

# ---------------------------
# Gameplay state
# ---------------------------
