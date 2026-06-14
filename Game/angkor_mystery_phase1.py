"""
Angkor Mystery: បណ្តាសាផែនទីបុរាណ
Phase 1 - Main Menu + Basic Gameplay
Single-file Pygame implementation with safe asset fallbacks.

Requirements implemented:
- 1280x720 window, 60 FPS cap
- State system: 'MAIN_MENU' and 'GAMEPLAY'
- Main Menu: background (loads 'menu_background.png' if present), title, "Press ENTER to Play"
- Gameplay: tiled jungle background (loads 'jungle_background.png' if present)
- Player: `Player` class representing Jayavarman VII with smooth 4-directional movement (WASD + arrows)
- Asset fallbacks: uses generated Surfaces if image files are absent
- Comprehensive inline comments for future expansion
"""

import os
import sys
import math
import pygame

# ---------------------------
# Config / Constants
# ---------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60

# Game states
"""
Angkor Mystery: បណ្តាសាផែនទីបុរាណ
Phase 1 - Main Menu + Basic Gameplay
Single-file Pygame implementation with safe asset fallbacks.

Requirements implemented:
- 1280x720 window, 60 FPS cap
- State system: 'MAIN_MENU' and 'GAMEPLAY'
- Main Menu: background (loads 'menu_background.png' if present), title, "Press ENTER to Play"
- Gameplay: tiled jungle background (loads 'jungle_background.png' if present)
- Player: `Player` class representing Jayavarman VII with smooth 4-directional movement (WASD + arrows)
- Asset fallbacks: uses generated Surfaces if image files are absent
- Comprehensive inline comments for future expansion
"""

import os
import sys
import math
import pygame

# ---------------------------
# Config / Constants
# ---------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60

# Game states
STATE_MAIN_MENU = "MAIN_MENU"
STATE_GAMEPLAY = "GAMEPLAY"

# Asset filenames (place assets in the workspace Image game folder)
MENU_BG_FILE = "menu_background.png"
JUNGLE_BG_FILE = "jungle_background.png"
BACKGROUND1_FILE = "Background Level1.png"
BACKGROUND2_FILE = "Background Level2.png"
BACKGROUND3_FILE = "Background Level3.png"
BACKGROUND4_FILE = "Background Level4.png"
BACKGROUND5_FILE = "Boss1 Place-01.jpg"
BACKGROUND6_FILE = "Background Level6.png"
PLAYER_WALK_SPRITE_FILE = "main_character_walk.png"
PLAYER_SKILL_SPRITE_FILE = "main_character_skills.png"
PLAYER_BASIC_ATTACK_SPRITE_FILE = "main_character_basic_attack.png"
MINION_ELEPHANT_SPRITE_FILE = "Minion Elephant.png"
MINION_ELEPHANT_ABILITY_FILE = "Minion Elephant Ability.png"
MINION_ELEPHANT_FRAME_DIR = "minion_elephant_walk_frames"
BOSS_LEVEL1_SPRITE_FILE = "Boss level1.png"
SUB_BOSS_LEVEL1_SPRITE_FILE = "Sub Boss Level1.png"
SUB_BOSS_LEVEL1_ATTACK_FILE = "Sub Boss Basic Attack Level1.png"
SUB_BOSS_LEVEL1_ABILITY_FILE = "Sub Boss Ability Level1.png"
ERAWAN_BOSS_SPRITE_FILE = "erawan boss1.png"
ERAWAN_BOSS_ATTACK_FILE = "erawan boss1 attack.png"
ERAWAN_BOSS_DEAD_LEFT_FILE = os.path.join("erawan_walk", "Left_dead.png")
ERAWAN_BOSS_DEAD_RIGHT_FILE = os.path.join("erawan_walk", "Right_Dead.png")
BOSS_LEVEL2_SIZE = (220, 220)
BOSS_LEVEL2_HITBOX_SIZE = (100, 80)
BOSS_LEVEL2_MAX_HP = 2000
BOSS_LEVEL2_SPEED = 140
BOSS_LEVEL2_DAMAGE = 80
BOSS_LEVEL2_SPRITE_FILE = "Boss level2.png"
BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE = "boss_level2_basic_attack_left.png"
BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE = "boss_level2_basic_attack_right.png"
BOSS_LEVEL2_SKILL_ATTACK_FILE = "boss_level2_attack_skill.png"

ERAWAN_TUSK_FILE = "erawan_tusk.png"
BACKGROUND5_FILE = "Boss1 Place-01.jpg"

# Derived paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, os.pardir, "Image game"))
AUDIO_DIR = os.path.normpath(os.path.join(SCRIPT_DIR, os.pardir, "Audio"))

# ---------------------------
# Audio / Sound Manager
# ---------------------------
class AudioManager:
    """
    Manages loading and playing of game music (BGM) and sound effects (SFX) safely.
    Handles missing audio files and mixer initialization errors gracefully.
    """
    _instance = None

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.enabled = False
        self.sfx_cache = {}
        self.current_bgm = None
        
        # Initialize mixer
        try:
            pygame.mixer.init()
            self.enabled = True
        except Exception as e:
            print(f"Warning: Audio mixer failed to initialize. Game will play silently. Error: {e}")

    def play_bgm(self, filename, loops=-1):
        if not self.enabled:
            return
            
        # Avoid restarting the same track if already playing
        if self.current_bgm == filename:
            return
            
        bgm_path = os.path.join(AUDIO_DIR, "bgm", filename)
        if not os.path.exists(bgm_path):
            bgm_path = os.path.join(AUDIO_DIR, filename)
            
        if not os.path.exists(bgm_path):
            self.stop_bgm()
            self.current_bgm = None
            return

        try:
            pygame.mixer.music.load(bgm_path)
            pygame.mixer.music.play(loops)
            self.current_bgm = filename
        except Exception as e:
            print(f"Error playing BGM {filename}: {e}")
            self.current_bgm = None

    def stop_bgm(self):
        if not self.enabled:
            return
        try:
            pygame.mixer.music.stop()
            self.current_bgm = None
        except Exception as e:
            print(f"Error stopping BGM: {e}")

    def play_sfx(self, filename):
        if not self.enabled:
            return
            
        # Check cache first
        sound = self.sfx_cache.get(filename)
        if sound is None:
            sfx_path = os.path.join(AUDIO_DIR, "sfx", filename)
            if not os.path.exists(sfx_path):
                sfx_path = os.path.join(AUDIO_DIR, filename)
                
            if not os.path.exists(sfx_path):
                return
                
            try:
                sound = pygame.mixer.Sound(sfx_path)
                self.sfx_cache[filename] = sound
            except Exception as e:
                print(f"Error loading SFX {filename}: {e}")
                return

        try:
            sound.play()
        except Exception as e:
            print(f"Error playing SFX {filename}: {e}")

# Player settings
PLAYER_SPEED = 300  # pixels per second
PLAYER_SIZE = (128, 128)  # rendered frame size for the extracted character sheet
PLAYER_ACTION_SIZE = (192, 192)  # larger canvas for sword arcs and skill effects
PLAYER_HITBOX_SIZE = (48, 64)  # body-sized collision box inside the rendered frame
PLAYER_SHADOW_SIZE = (54, 18)
PLAYER_SHADOW_ALPHA = 95
PLAYER_NAME = "Jayavarman VII"
PLAYER_MAX_HP = 250
PLAYER_BASE_DAMAGE = 35
PLAYER_SKILL_DAMAGE = 55
PLAYER_ARMOR_HP = 0

# Walking animations: 4 directions x 7 frames each
PLAYER_WALK_COLS = 7
PLAYER_WALK_ROWS = 4
PLAYER_WALK_SPEED = 0.12  # seconds per animation frame

# Skill animations: 8 skills x 7 frames each
PLAYER_SKILL_COLS = 7
PLAYER_SKILL_ROWS = 8
PLAYER_SKILL_SPEED = 0.08  # seconds per animation frame
PLAYER_BASIC_ATTACK_COLS = 7
PLAYER_BASIC_ATTACK_SPEED = 0.06  # seconds per animation frame

PLAYER_DIRECTIONS = ["down", "left", "right", "up"]

MINION_SIZE = (128, 128)
MINION_HITBOX_SIZE = (66, 70)
MINION_SPEED = 105
MINION_MAX_HP = 80
MINION_TOUCH_DAMAGE = 10
MINION_ABILITY_DAMAGE = 16
MINION_ATTACK_RANGE = 62
MINION_ABILITY_RANGE = 190
MINION_ATTACK_COOLDOWN = 1.25
MINION_ABILITY_COOLDOWN = 4.0
ITEM_SIZE = 34
LEVEL_COMPLETE_DISPLAY_TIME = 3.0
LEVEL3_MINION_MAX_HP = 150
LEVEL3_MINION_TOUCH_DAMAGE = 18
LEVEL3_MINION_ABILITY_DAMAGE = 28
LEVEL3_MINION_SPEED = 125
BOSS_LEVEL1_SIZE = (172, 172)
BOSS_LEVEL1_HITBOX_SIZE = (64, 86)
BOSS_LEVEL1_SPEED = 72
SUB_BOSS_LEVEL1_SIZE = (128, 128)
SUB_BOSS_LEVEL1_HITBOX_SIZE = (48, 64)
SUB_BOSS_LEVEL1_MAX_HP = 520
SUB_BOSS_LEVEL1_SPEED = 188
SUB_BOSS_LEVEL1_TOUCH_DAMAGE = 36
SUB_BOSS_LEVEL1_ABILITY_DAMAGE = 52
SUB_BOSS_LEVEL1_ATTACK_RANGE = 70
SUB_BOSS_LEVEL1_ABILITY_RANGE = 220
SUB_BOSS_LEVEL1_ATTACK_COOLDOWN = 0.75
SUB_BOSS_LEVEL1_ABILITY_COOLDOWN = 2.6
SUB_BOSS_LEVEL1_SUMMON_TIME = 1.8

ERAWAN_BOSS_SIZE = (280, 280)
ERAWAN_BOSS_HITBOX_SIZE = (180, 90)
ERAWAN_BOSS_SPEED = 45.0
ERAWAN_BOSS_MAX_HP = 1500
ERAWAN_BOSS_TOUCH_DAMAGE = 45
ERAWAN_BOSS_ATTACK_DAMAGE = 65
ERAWAN_BOSS_ATTACK_RANGE = 75
ERAWAN_BOSS_ATTACK_COOLDOWN = 0.85

PLAYER_DAMAGE_FLASH_TIME = 0.18

# Active skill names, key bindings, sprite rows, and cooldowns.
SKILLS = {
    pygame.K_e: {"name": "Sword Slash", "row": 0, "cooldown": 3.0, "key_label": "E"},
    pygame.K_q: {"name": "Spin Slash", "row": 1, "cooldown": 3.0, "key_label": "Q"},
    pygame.K_x: {"name": "Healing Aura", "row": 6, "cooldown": 5.0, "key_label": "X"},
}

# ---------------------------
# Utility: Safe asset loading
# ---------------------------
def load_image_safe(filename, fallback_size=(64, 64), fallback_color=(120, 120, 120), convert_alpha=True):
    """
    Try to load an image from `filename`. If `filename` is not absolute, search in ASSET_DIR.
    On failure, return a simple Surface filled with `fallback_color` sized `fallback_size`.
    """
    if not os.path.isabs(filename):
        filename = os.path.join(ASSET_DIR, filename)

    try:
        image = pygame.image.load(filename)
        if convert_alpha:
            image = image.convert_alpha()
        else:
            image = image.convert()
        return image
    except Exception:
        surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color + (255,))
        return surf 


def slice_spritesheet(sheet, cols, rows, target_size=None):
    """Split a sprite sheet into a flat list of frames."""
    sw, sh = sheet.get_size()
    frame_width = sw // cols
    frame_height = sh // rows
    frames = []
    for row in range(rows):
        for col in range(cols):
            rect = pygame.Rect(col * frame_width, row * frame_height, frame_width, frame_height)
            frame = sheet.subsurface(rect).copy()
            if target_size is not None and frame.get_size() != target_size:
                frame = pygame.transform.smoothscale(frame, target_size)
            frames.append(frame)
    return frames


def center_on_canvas(frame, canvas_size):
    """Pad a frame onto a larger transparent canvas without changing the visual scale."""
    canvas = pygame.Surface(canvas_size, pygame.SRCALPHA)
    rect = frame.get_rect(center=(canvas_size[0] // 2, canvas_size[1] // 2))
    canvas.blit(frame, rect.topleft)
    return canvas


def extract_sprite_from_white_cell(
    sheet,
    rect,
    target_size,
    skip_top_ratio=0.18,
    padding=8,
    largest_component=True,
    bg_threshold=190,
):
    """Extract a sprite from a labeled white sheet cell and make the white background transparent."""
    cell = sheet.subsurface(rect).copy()
    scan_top = int(cell.get_height() * skip_top_ratio)
    width, height = cell.get_size()
    visited = set()
    best_bounds = None
    union_bounds = None
    best_size = 0

    def is_sprite_pixel(px, py):
        r, g, b, a = cell.get_at((px, py))
        return a > 10 and not (r > bg_threshold and g > bg_threshold and b > bg_threshold)

    for y in range(scan_top, height):
        for x in range(width):
            if (x, y) in visited or not is_sprite_pixel(x, y):
                continue

            stack = [(x, y)]
            visited.add((x, y))
            bounds = [x, y, x, y]
            component_size = 0
            while stack:
                px, py = stack.pop()
                component_size += 1
                bounds[0] = min(bounds[0], px)
                bounds[1] = min(bounds[1], py)
                bounds[2] = max(bounds[2], px)
                bounds[3] = max(bounds[3], py)

                for nx, ny in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if nx < 0 or nx >= width or ny < scan_top or ny >= height or (nx, ny) in visited:
                        continue
                    if is_sprite_pixel(nx, ny):
                        visited.add((nx, ny))
                        stack.append((nx, ny))

            if component_size > best_size:
                best_size = component_size
                best_bounds = bounds
            if component_size > 18:
                if union_bounds is None:
                    union_bounds = bounds[:]
                else:
                    union_bounds[0] = min(union_bounds[0], bounds[0])
                    union_bounds[1] = min(union_bounds[1], bounds[1])
                    union_bounds[2] = max(union_bounds[2], bounds[2])
                    union_bounds[3] = max(union_bounds[3], bounds[3])

    selected_bounds = best_bounds if largest_component else union_bounds
    if selected_bounds is None:
        return pygame.transform.smoothscale(cell, target_size)

    left = max(0, selected_bounds[0] - padding)
    top = max(0, selected_bounds[1] - padding)
    right = min(cell.get_width(), selected_bounds[2] + padding + 1)
    bottom = min(cell.get_height(), selected_bounds[3] + padding + 1)
    sprite = cell.subsurface(pygame.Rect(left, top, right - left, bottom - top)).copy()

    for y in range(sprite.get_height()):
        for x in range(sprite.get_width()):
            r, g, b, a = sprite.get_at((x, y))
            if r > bg_threshold and g > bg_threshold and b > bg_threshold:
                sprite.set_at((x, y), (255, 255, 255, 0))

    return pygame.transform.smoothscale(sprite, target_size)

def extract_full_sprite_cell(sheet, rect, target_size, bg_threshold=240):
    """Extract a cell without bounding box cropping. Preserves aspect ratio."""
    cell = sheet.subsurface(rect).copy()
    bg_color = sheet.get_at((0, 0))
    
    # If the sheet is already transparent, don't perform destructive color-keying or connected components filtering
    is_already_transparent = bg_color[3] < 255
    
    if is_already_transparent:
        min_x, min_y = cell.get_width(), cell.get_height()
        max_x, max_y = -1, -1
        for y in range(cell.get_height()):
            for x in range(cell.get_width()):
                r, g, b, a = cell.get_at((x, y))
                if a <= 10:
                    cell.set_at((x, y), (r, g, b, 0))
                else:
                    min_x = min(min_x, x)
                    min_y = min(min_y, y)
                    max_x = max(max_x, x)
                    max_y = max(max_y, y)
        if max_x >= min_x and max_y >= min_y:
            bounding_rect = pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
            cell = cell.subsurface(bounding_rect).copy()
    else:
        for y in range(cell.get_height()):
            for x in range(cell.get_width()):
                r, g, b, a = cell.get_at((x, y))
                dr = abs(r - bg_color.r)
                dg = abs(g - bg_color.g)
                db = abs(b - bg_color.b)
                if dr < 20 and dg < 20 and db < 20:
                    cell.set_at((x, y), (255, 255, 255, 0))
                elif r > bg_threshold and g > bg_threshold and b > bg_threshold:
                    cell.set_at((x, y), (255, 255, 255, 0))
                    
        mask = pygame.mask.from_surface(cell)
        comps = mask.connected_components()
        if comps:
            largest = max(comps, key=lambda c: c.count())
            for y in range(cell.get_height()):
                for x in range(cell.get_width()):
                    if not largest.get_at((x, y)):
                        cell.set_at((x, y), (255, 255, 255, 0))
            bounding_rect = largest.get_bounding_rects()[0]
            cell = cell.subsurface(bounding_rect).copy()
                
    cell_w, cell_h = cell.get_size()
    target_w, target_h = target_size
    scale = min(target_w / cell_w, target_h / cell_h)
    new_w = max(1, int(cell_w * scale))
    new_h = max(1, int(cell_h * scale))
    
    scaled_cell = pygame.transform.smoothscale(cell, (new_w, new_h))
    final_surface = pygame.Surface(target_size, pygame.SRCALPHA)
    final_rect = scaled_cell.get_rect(midbottom=(target_w // 2, target_h))
    final_surface.blit(scaled_cell, final_rect.topleft)
    return final_surface


def clean_and_scale_sprite(surface, target_size, crop=True):
    """Clean faint alpha noise and scale preserving aspect ratio centered on midbottom or center."""
    cell = surface.copy()
    if crop:
        min_x, min_y = cell.get_width(), cell.get_height()
        max_x, max_y = -1, -1
        for y in range(cell.get_height()):
            for x in range(cell.get_width()):
                r, g, b, a = cell.get_at((x, y))
                if a <= 10:
                    cell.set_at((x, y), (r, g, b, 0))
                else:
                    min_x = min(min_x, x)
                    min_y = min(min_y, y)
                    max_x = max(max_x, x)
                    max_y = max(max_y, y)
                    
        if max_x >= min_x and max_y >= min_y:
            bounding_rect = pygame.Rect(min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)
            cell = cell.subsurface(bounding_rect).copy()
        
    cell_w, cell_h = cell.get_size()
    target_w, target_h = target_size
    scale = min(target_w / cell_w, target_h / cell_h)
    new_w = max(1, int(cell_w * scale))
    new_h = max(1, int(cell_h * scale))
    
    scaled_cell = pygame.transform.smoothscale(cell, (new_w, new_h))
    final_surface = pygame.Surface(target_size, pygame.SRCALPHA)
    if crop:
        final_rect = scaled_cell.get_rect(midbottom=(target_w // 2, target_h))
    else:
        final_rect = scaled_cell.get_rect(center=(target_w // 2, target_h // 2))
    final_surface.blit(scaled_cell, final_rect.topleft)
    return final_surface


def make_directional_action_frames(frames, directional=True):
    """Create down/left/right/up variants from right-facing action frames."""
    right_frames = [center_on_canvas(frame, PLAYER_ACTION_SIZE) for frame in frames]
    if not directional:
        return {direction: right_frames for direction in range(len(PLAYER_DIRECTIONS))}

    return {
        0: [center_on_canvas(pygame.transform.rotate(frame, -90), PLAYER_ACTION_SIZE) for frame in frames],
        1: [center_on_canvas(pygame.transform.flip(frame, True, False), PLAYER_ACTION_SIZE) for frame in frames],
        2: right_frames,
        3: [center_on_canvas(pygame.transform.rotate(frame, 90), PLAYER_ACTION_SIZE) for frame in frames],
    }

# ---------------------------
# Player class
# ---------------------------
class Player:
    """
    Top-down player representing Jayavarman VII.
    Handles movement, animation (walking and skills), boundary collision, and rendering.
    """
    def __init__(self, pos, speed=PLAYER_SPEED, walk_sprite_sheet=None, skill_sprite_sheet=None, basic_attack_sprite_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.speed = float(speed)
        self.name = PLAYER_NAME
        self.max_hp = PLAYER_MAX_HP
        self.hp = PLAYER_MAX_HP
        self.damage = PLAYER_BASE_DAMAGE
        self.armor_hp = PLAYER_ARMOR_HP
        self.render_scale = 1.0
        self.moving = False
        self.direction_index = 0  # 0=down,1=left,2=right,3=up
        self.walk_anim_timer = 0.0
        self.walk_anim_frame = 0

        # Skill system
        self.current_skill = None
        self.skill_anim_timer = 0.0
        self.skill_anim_frame = 0
        self.skill_in_progress = False
        self.skill_cooldowns = {key: 0.0 for key in SKILLS}
        self.basic_attack_anim_timer = 0.0
        self.basic_attack_anim_frame = 0
        self.basic_attack_in_progress = False
        self.action_serial = 0
        self.damage_flash_timer = 0.0

        # Load walk animations (4 directions x 7 frames)
        if walk_sprite_sheet is not None and walk_sprite_sheet.get_width() > PLAYER_SIZE[0] and walk_sprite_sheet.get_height() > PLAYER_SIZE[1]:
            self.walk_frames = slice_spritesheet(walk_sprite_sheet, PLAYER_WALK_COLS, PLAYER_WALK_ROWS, target_size=PLAYER_SIZE)
        else:
            frame = pygame.Surface(PLAYER_SIZE, pygame.SRCALPHA)
            frame.fill((200, 180, 160))
            pygame.draw.rect(frame, (120, 60, 20), (6, 10, 36, 20))
            self.walk_frames = [frame] * (PLAYER_WALK_COLS * PLAYER_WALK_ROWS)

        # Load skill animations (8 skills x 7 frames)
        if skill_sprite_sheet is not None and skill_sprite_sheet.get_width() > PLAYER_SIZE[0] and skill_sprite_sheet.get_height() > PLAYER_SIZE[1]:
            self.skill_frames = slice_spritesheet(skill_sprite_sheet, PLAYER_SKILL_COLS, PLAYER_SKILL_ROWS, target_size=PLAYER_SIZE)
        else:
            frame = pygame.Surface(PLAYER_SIZE, pygame.SRCALPHA)
            frame.fill((200, 100, 100))
            pygame.draw.rect(frame, (120, 30, 30), (6, 10, 36, 20))
            self.skill_frames = [frame] * (PLAYER_SKILL_COLS * PLAYER_SKILL_ROWS)

        self.skill_direction_frames = {}
        for row in range(PLAYER_SKILL_ROWS):
            start = row * PLAYER_SKILL_COLS
            row_frames = self.skill_frames[start:start + PLAYER_SKILL_COLS]
            self.skill_direction_frames[row] = make_directional_action_frames(
                row_frames,
                directional=row in (0, 1),
            )

        # Load basic attack animation (1 action x 7 frames)
        if basic_attack_sprite_sheet is not None and basic_attack_sprite_sheet.get_width() > PLAYER_SIZE[0]:
            basic_attack_frames = slice_spritesheet(
                basic_attack_sprite_sheet,
                PLAYER_BASIC_ATTACK_COLS,
                1,
                target_size=PLAYER_SIZE,
            )
        else:
            basic_attack_frames = self.skill_frames[:PLAYER_BASIC_ATTACK_COLS]
        self.basic_attack_direction_frames = make_directional_action_frames(basic_attack_frames)
        self.basic_attack_frames = self.basic_attack_direction_frames[self.direction_index]

        self.image = self.walk_frames[0]
        self.rect = self._get_image_rect(self.image)
        self.collision_rect = self._get_collision_rect_at(self.x, self.y)
        self.shadow = self._create_shadow_surface()

    def handle_input_and_move(self, dt, walkable_rects=None, horizontal_only=False):
        """
        Continuous input handling using pygame.key.get_pressed().
        Movement vector is normalized to avoid faster diagonal movement.
        dt is in seconds.
        """
        keys = pygame.key.get_pressed()
        self._update_skill_cooldowns(dt)
        
        # Check for skill activation (if not already executing an action)
        if not self.skill_in_progress and not self.basic_attack_in_progress:
            mouse_buttons = pygame.mouse.get_pressed(num_buttons=3)
            if keys[pygame.K_SPACE] or mouse_buttons[0]:
                if mouse_buttons[0]:
                    self._face_mouse_position()
                self._activate_basic_attack()
                return

            for key, skill_info in SKILLS.items():
                if keys[key] and self.skill_cooldowns[key] <= 0.0:
                    self._activate_skill(key, skill_info)
                    return
        else:
            self.moving = False
            self._update_animation(dt)
            return

        dx = dy = 0.0

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += 1.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += 1.0
        if horizontal_only:
            dy = 0.0

        if dx != 0 or dy != 0:
            length = math.hypot(dx, dy)
            dx /= length
            dy /= length
            moved = self._move(dx * self.speed * dt, dy * self.speed * dt, walkable_rects)
            self.moving = moved
            if moved:
                self._update_direction(dx, dy)
        else:
            self.moving = False

        self._update_animation(dt)

    def _update_skill_cooldowns(self, dt):
        for key in self.skill_cooldowns:
            self.skill_cooldowns[key] = max(0.0, self.skill_cooldowns[key] - dt)
        self.damage_flash_timer = max(0.0, self.damage_flash_timer - dt)

    def _activate_skill(self, key, skill_info):
        """Activate a skill animation"""
        self.current_skill = skill_info
        self.skill_in_progress = True
        self.skill_anim_timer = 0.0
        self.skill_anim_frame = 0
        self.skill_cooldowns[key] = skill_info["cooldown"]
        self.moving = False
        self.action_serial += 1
        
        if skill_info["name"] == "Healing Aura":
            AudioManager.get_instance().play_sfx("player_heal.wav")
        else:
            AudioManager.get_instance().play_sfx("player_skill.wav")

    def _activate_basic_attack(self):
        """Activate the basic attack animation."""
        self.basic_attack_in_progress = True
        self.basic_attack_anim_timer = 0.0
        self.basic_attack_anim_frame = 0
        self.basic_attack_frames = self.basic_attack_direction_frames[self.direction_index]
        self.moving = False
        self.action_serial += 1
        AudioManager.get_instance().play_sfx("player_attack.wav")

    def get_attack_rect(self):
        """Return the current attack area while an offensive action is active."""
        if self.basic_attack_in_progress:
            reach = 76
            width = 74
            height = 74
        elif self.skill_in_progress and self.current_skill and self.current_skill["name"] != "Healing Aura":
            reach = 92
            width = 112
            height = 112
        else:
            return None

        rect = pygame.Rect(0, 0, width, height)
        if self.direction_index == 0:
            rect.midtop = self.collision_rect.midbottom
            rect.y += reach - height
        elif self.direction_index == 3:
            rect.midbottom = self.collision_rect.midtop
            rect.y -= reach - height
        elif self.direction_index == 1:
            rect.midright = self.collision_rect.midleft
            rect.x -= reach - width
        else:
            rect.midleft = self.collision_rect.midright
            rect.x += reach - width
        return rect

    def take_damage(self, amount):
        prevented = min(self.armor_hp, amount)
        self.armor_hp -= prevented
        damage_taken = amount - prevented
        if amount > 0:
            self.damage_flash_timer = PLAYER_DAMAGE_FLASH_TIME
            AudioManager.get_instance().play_sfx("player_hit.wav")
        self.hp = max(0, self.hp - damage_taken)

    def apply_reward(self, reward_type):
        if reward_type == "hp":
            self.max_hp = 1000
            self.hp = self.max_hp
        elif reward_type == "sword":
            self.damage += 25
        elif reward_type == "armor":
            self.armor_hp += 50
        elif reward_type == "erawan_tusk":
            self.armor_hp += 500
        elif reward_type == "ability":
            # For example, reduce all active cooldowns instantly and buff future usage, or just heal to full and give an invisible buff.
            # We'll set a special flag that could be used for buffing skill damage
            pass

    def _move(self, dx, dy, walkable_rects=None):
        target_x = self.x + dx
        target_y = self.y + dy
        next_rect = self._get_collision_rect_at(target_x, target_y)

        if walkable_rects is not None:
            if self._is_inside_walkable(next_rect, walkable_rects):
                self.x = target_x
                self.y = target_y
                self._clamp_to_screen()
                return True
            self._clamp_to_screen()
            return False

        self.x = target_x
        self.y = target_y
        self._clamp_to_screen()
        return True

    def _is_inside_walkable(self, rect, walkable_rects):
        return any(area.contains(rect) for area in walkable_rects)

    def _update_direction(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction_index = 2 if dx > 0 else 1
        else:
            self.direction_index = 0 if dy > 0 else 3

    def _face_mouse_position(self):
        mouse_x, mouse_y = pygame.mouse.get_pos()
        base_rect = pygame.Rect(int(self.x), int(self.y), *PLAYER_SIZE)
        dx = mouse_x - base_rect.centerx
        dy = mouse_y - base_rect.centery
        if dx != 0 or dy != 0:
            self._update_direction(dx, dy)

    def _update_animation(self, dt):
        # Handle basic attack animation
        if self.basic_attack_in_progress:
            self.basic_attack_anim_timer += dt
            if self.basic_attack_anim_timer >= PLAYER_BASIC_ATTACK_SPEED:
                self.basic_attack_anim_timer -= PLAYER_BASIC_ATTACK_SPEED
                self.basic_attack_anim_frame += 1

                if self.basic_attack_anim_frame >= PLAYER_BASIC_ATTACK_COLS:
                    self.basic_attack_in_progress = False
                    self.basic_attack_anim_frame = 0
                    self.image = self.walk_frames[self.direction_index * PLAYER_WALK_COLS]
                else:
                    self.image = self.basic_attack_frames[self.basic_attack_anim_frame]
            else:
                self.image = self.basic_attack_frames[self.basic_attack_anim_frame]

        # Handle skill animation
        elif self.skill_in_progress and self.current_skill is not None:
            self.skill_anim_timer += dt
            if self.skill_anim_timer >= PLAYER_SKILL_SPEED:
                self.skill_anim_timer -= PLAYER_SKILL_SPEED
                self.skill_anim_frame += 1
                
                # Check if skill animation is complete
                if self.skill_anim_frame >= PLAYER_SKILL_COLS:
                    self.skill_in_progress = False
                    self.current_skill = None
                    self.skill_anim_frame = 0
                    return

            # Display skill frame
            skill_row = self.current_skill["row"]
            skill_frames = self.skill_direction_frames[skill_row][self.direction_index]
            if self.skill_anim_frame < len(skill_frames):
                self.image = skill_frames[self.skill_anim_frame]
        else:
            # Handle walk animation
            if len(self.walk_frames) == 1:
                self.image = self.walk_frames[0]
                return

            if self.moving:
                self.walk_anim_timer += dt
                if self.walk_anim_timer >= PLAYER_WALK_SPEED:
                    self.walk_anim_timer -= PLAYER_WALK_SPEED
                    self.walk_anim_frame = (self.walk_anim_frame + 1) % PLAYER_WALK_COLS
            else:
                self.walk_anim_frame = 0
                self.walk_anim_timer = 0.0

            frame_index = self.direction_index * PLAYER_WALK_COLS + self.walk_anim_frame
            self.image = self.walk_frames[frame_index]

        self.rect = self._get_image_rect(self.image)
        self.collision_rect = self._get_collision_rect_at(self.x, self.y)

    def set_position(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.rect = self._get_image_rect(self.image)
        self.collision_rect = self._get_collision_rect_at(self.x, self.y)

    def set_render_scale(self, scale):
        self.render_scale = max(0.5, float(scale))

    def _clamp_to_screen(self):
        self.x = max(0, min(self.x, WIDTH - PLAYER_SIZE[0]))
        self.y = max(0, min(self.y, HEIGHT - PLAYER_SIZE[1]))
        self.rect = self._get_image_rect(self.image)
        self.collision_rect = self._get_collision_rect_at(self.x, self.y)

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *PLAYER_SIZE)
        hitbox = pygame.Rect(0, 0, *PLAYER_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_image_rect(self, image):
        base_rect = pygame.Rect(int(self.x), int(self.y), *PLAYER_SIZE)
        return image.get_rect(center=base_rect.center)

    def _create_shadow_surface(self):
        shadow = pygame.Surface(PLAYER_SHADOW_SIZE, pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, PLAYER_SHADOW_ALPHA), shadow.get_rect())
        return shadow

    def draw(self, surface):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 3))
        surface.blit(self.shadow, shadow_rect.topleft)
        draw_image = self.image
        draw_rect = self.rect
        if self.render_scale != 1.0:
            scaled_size = (
                int(self.image.get_width() * self.render_scale),
                int(self.image.get_height() * self.render_scale),
            )
            draw_image = pygame.transform.smoothscale(self.image, scaled_size)
            draw_rect = draw_image.get_rect(midbottom=self.rect.midbottom)
        surface.blit(draw_image, draw_rect.topleft)
        if self.damage_flash_timer > 0.0:
            flash = draw_image.copy()
            flash.fill((255, 35, 35, 0), special_flags=pygame.BLEND_RGBA_ADD)
            alpha = int(175 * (self.damage_flash_timer / PLAYER_DAMAGE_FLASH_TIME))
            flash.set_alpha(alpha)
            surface.blit(flash, draw_rect.topleft)


# ---------------------------
# Enemy and farm item classes
# ---------------------------
class FarmItem:
    """Pickup dropped by a minion to improve the main character."""
    COLORS = {
        "hp": (80, 230, 110),
        "sword": (245, 210, 80),
        "armor": (100, 190, 255),
        "erawan_tusk": (200, 200, 200),
        "ability": (200, 100, 255),
    }

    LABELS = {
        "hp": "HP",
        "sword": "DMG",
        "armor": "DEF",
        "ability": "SKILL",
        "armor": "+50",
        "erawan_tusk": "TUSK",
    }

    def __init__(self, pos, reward_type, image=None):
        self.reward_type = reward_type
        self.rect = pygame.Rect(0, 0, ITEM_SIZE, ITEM_SIZE)
        self.rect.center = pos
        self.pulse = 0.0
        self.image = image

    def update(self, dt, player):
        self.pulse += dt
        if self.rect.colliderect(player.collision_rect.inflate(16, 16)):
            player.apply_reward(self.reward_type)
            AudioManager.get_instance().play_sfx("pickup.wav")
            return True
        return False

    def draw(self, surface, font):
        color = self.COLORS[self.reward_type]
        bob = math.sin(self.pulse * 5.5) * 3
        draw_rect = self.rect.move(0, int(bob))
        
        if self.image:
            surface.blit(self.image, draw_rect.topleft)
        else:
            pygame.draw.circle(surface, (15, 20, 20), draw_rect.center, ITEM_SIZE // 2 + 3)
            pygame.draw.circle(surface, color, draw_rect.center, ITEM_SIZE // 2)
            label = font.render(self.LABELS[self.reward_type], True, (15, 20, 20))
            label_rect = label.get_rect(center=draw_rect.center)
            surface.blit(label, label_rect.topleft)


class ElephantMinion:
    """Weak level minion that tracks and attacks the player."""
    def __init__(
        self,
        pos,
        reward_type,
        walk_sheet=None,
        ability_sheet=None,
        max_hp=MINION_MAX_HP,
        speed=MINION_SPEED,
        touch_damage=MINION_TOUCH_DAMAGE,
        ability_damage=MINION_ABILITY_DAMAGE,
        horizontal_only=False,
        lane_y=None,
    ):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.reward_type = reward_type
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed
        self.touch_damage = touch_damage
        self.ability_damage = ability_damage
        self.horizontal_only = horizontal_only
        self.lane_y = lane_y
        self.direction_index = 0
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.4
        self.ability_cooldown = 1.5
        self.ability_flash = 0.0
        self.dead = False
        self.hit_actions = set()
        self.frames = self._load_walk_frames(walk_sheet)
        self.ability_frames = self._load_ability_frames(ability_sheet)
        self.image = self.frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_walk_frames(self, sheet):
        extracted_frames = self._load_extracted_walk_frames()
        if extracted_frames is not None:
            return extracted_frames

        if sheet is None or sheet.get_width() < 700 or sheet.get_height() < 700:
            frame = pygame.Surface(MINION_SIZE, pygame.SRCALPHA)
            frame.fill((70, 70, 70))
            pygame.draw.circle(frame, (180, 30, 30), (MINION_SIZE[0] // 2, MINION_SIZE[1] // 3), 8)
            return {direction: [frame] * 4 for direction in range(4)}

        cols = 7
        rows = 7
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        direction_cells = {
            0: [(0, col) for col in range(4)],
            1: [(4, col) for col in range(3, 7)],
            2: [(2, col) for col in range(4)],
            3: [(3, col) for col in range(3, 7)],
        }
        frames = {}
        for direction, cells in direction_cells.items():
            frames[direction] = []
            for row, col in cells:
                rect = pygame.Rect(col * cell_w + 22, row * cell_h + 58, cell_w - 44, cell_h - 82)
                rect.clamp_ip(sheet.get_rect())
                frame = sheet.subsurface(rect).copy()
                frame = pygame.transform.smoothscale(frame, MINION_SIZE)
                frames[direction].append(frame)
        return frames

    def _load_extracted_walk_frames(self):
        frame_dir = os.path.join(ASSET_DIR, MINION_ELEPHANT_FRAME_DIR)
        direction_names = {
            0: "down",
            1: "left",
            2: "right",
            3: "up",
        }
        if not os.path.isdir(frame_dir):
            return None

        frames = {}
        for direction, name in direction_names.items():
            direction_frames = []
            for frame_number in range(1, 8):
                path = os.path.join(frame_dir, f"{name}_{frame_number:02d}.png")
                if not os.path.exists(path):
                    return None
                frame = pygame.image.load(path).convert_alpha()
                if frame.get_size() != MINION_SIZE:
                    frame = pygame.transform.smoothscale(frame, MINION_SIZE)
                direction_frames.append(frame)
            frames[direction] = direction_frames
        return frames

    def _load_ability_frames(self, sheet):
        return []

    def update(self, dt, player, walkable_rects):
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.ability_cooldown = max(0.0, self.ability_cooldown - dt)
        self.ability_flash = max(0.0, self.ability_flash - dt)

        dx = player.collision_rect.centerx - self.collision_rect.centerx
        dy = player.collision_rect.centery - self.collision_rect.centery
        if self.horizontal_only:
            dy = 0.0
            if self.lane_y is not None:
                self.y = float(self.lane_y)
        distance = max(1.0, math.hypot(dx, dy))
        self._update_direction(dx, dy)

        if distance > MINION_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(self.touch_damage)
            self.attack_cooldown = MINION_ATTACK_COOLDOWN
            AudioManager.get_instance().play_sfx("minion_attack.wav")

        if distance <= MINION_ABILITY_RANGE and self.ability_cooldown <= 0.0:
            player.take_damage(self.ability_damage)
            self.ability_cooldown = MINION_ABILITY_COOLDOWN
            self.ability_flash = 0.35
            AudioManager.get_instance().play_sfx("minion_attack.wav")

        self.anim_timer += dt
        if self.anim_timer >= 0.14:
            self.anim_timer -= 0.14
            self.anim_frame = (self.anim_frame + 1) % len(self.frames[self.direction_index])
        self.image = self.frames[self.direction_index][self.anim_frame]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def take_damage(self, amount, action_id):
        if action_id in self.hit_actions:
            return False
        self.hit_actions.add(action_id)
        self.hp = max(0, self.hp - amount)
        self.dead = self.hp <= 0
        AudioManager.get_instance().play_sfx("hit.wav")
        return self.dead

    def _move(self, dx, dy, walkable_rects):
        moved = self._try_move(dx, dy, walkable_rects)
        if moved:
            return

        # Slide along walls/rect edges instead of freezing when diagonal chase is blocked.
        if abs(dx) > abs(dy):
            moved = self._try_move(dx, 0, walkable_rects) or self._try_move(0, dy, walkable_rects)
        else:
            moved = self._try_move(0, dy, walkable_rects) or self._try_move(dx, 0, walkable_rects)

        if not moved:
            self._nudge_inside_walkable(walkable_rects)

    def _try_move(self, dx, dy, walkable_rects):
        if dx == 0 and dy == 0:
            return False
        target_x = self.x + dx
        target_y = self.y + dy
        next_rect = self._get_collision_rect_at(target_x, target_y)
        if self._is_inside_walkable(next_rect, walkable_rects):
            self.x = target_x
            self.y = target_y
            return True
        return False

    def _is_inside_walkable(self, rect, walkable_rects):
        return any(area.contains(rect) for area in walkable_rects)

    def _nudge_inside_walkable(self, walkable_rects):
        if self._is_inside_walkable(self.collision_rect, walkable_rects):
            return

        nearest_area = min(
            walkable_rects,
            key=lambda area: (area.centerx - self.collision_rect.centerx) ** 2 + (area.centery - self.collision_rect.centery) ** 2,
        )
        target_center_x = max(nearest_area.left + 2, min(self.collision_rect.centerx, nearest_area.right - 2))
        target_center_y = max(nearest_area.top + 2, min(self.collision_rect.centery, nearest_area.bottom - 2))
        self.x += (target_center_x - self.collision_rect.centerx) * 0.08
        self.y += (target_center_y - self.collision_rect.centery) * 0.08

    def _update_direction(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction_index = 2 if dx > 0 else 1
        else:
            self.direction_index = 0 if dy > 0 else 3

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *MINION_SIZE)
        hitbox = pygame.Rect(0, 0, *MINION_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 10)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *MINION_SIZE)

    def _create_shadow_surface(self):
        shadow = pygame.Surface((62, 20), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 95), shadow.get_rect())
        return shadow

    def draw(self, surface, font):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 3))
        surface.blit(self.shadow, shadow_rect.topleft)
        if self.ability_flash > 0.0:
            radius = int(34 + (0.35 - self.ability_flash) * 120)
            alpha = int(140 * (self.ability_flash / 0.35))
            flash = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(flash, (160, 80, 240, alpha), (radius, radius), radius, 4)
            flash_rect = flash.get_rect(center=self.collision_rect.center)
            surface.blit(flash, flash_rect.topleft)
        surface.blit(self.image, self.rect.topleft)
        bar_rect = pygame.Rect(0, 0, 68, 8)
        bar_rect.midbottom = (self.rect.centerx, self.rect.top + 12)
        pygame.draw.rect(surface, (30, 20, 20), bar_rect)
        fill = bar_rect.copy()
        fill.width = int(bar_rect.width * (self.hp / self.max_hp))
        pygame.draw.rect(surface, (230, 70, 60), fill)
        name = font.render("Minion Elephant", True, (245, 220, 190))
        name_rect = name.get_rect(midbottom=(self.rect.centerx, bar_rect.top - 2))
        surface.blit(name, name_rect.topleft)


class BossLevel1:
    """Remote boss presence that patrols on the right side during the sub-boss fight."""
    def __init__(self, pos, sprite_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.base_x = float(pos[0])
        self.min_y = 250
        self.max_y = 315
        self.speed = BOSS_LEVEL1_SPEED
        self.direction_y = 1
        
        if sprite_sheet is not None:
            self.original_image = pygame.transform.smoothscale(sprite_sheet, BOSS_LEVEL1_SIZE)
        else:
            self.original_image = pygame.Surface(BOSS_LEVEL1_SIZE, pygame.SRCALPHA)
            self.original_image.fill((110, 35, 35, 255))
            
        self.image = self.original_image.copy()
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()
        self.alpha = 255.0
        self.fading_out = False

    def update(self, dt, sub_boss=None):
        if self.fading_out:
            self.alpha = max(0.0, self.alpha - 128.0 * dt)
            self.image = self.original_image.copy()
            self.image.set_alpha(int(self.alpha))
            
        self.y += self.direction_y * self.speed * dt
        if self.y <= self.min_y:
            self.y = self.min_y
            self.direction_y = 1
        elif self.y >= self.max_y:
            self.y = self.max_y
            self.direction_y = -1

        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def _get_collision_rect(self):
        frame_rect = pygame.Rect(int(self.x), int(self.y), *BOSS_LEVEL1_SIZE)
        hitbox = pygame.Rect(0, 0, *BOSS_LEVEL1_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *BOSS_LEVEL1_SIZE)

    def _create_shadow_surface(self):
        shadow = pygame.Surface((86, 24), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 100), shadow.get_rect())
        return shadow

    def draw(self, surface, font, sub_boss=None):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 4))
        surface.blit(self.shadow, shadow_rect.topleft)
        surface.blit(self.image, self.rect.topleft)

        name = font.render("Boss Level 1", True, (255, 205, 170))
        name_rect = name.get_rect(midbottom=(self.rect.centerx, self.rect.top + 10))
        surface.blit(name, name_rect.topleft)


class SubBossLevel1:
    """Fast medium-damage summoned fighter controlled by Boss Level 1."""
    def __init__(self, pos, walk_sheet=None, attack_sheet=None, ability_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = SUB_BOSS_LEVEL1_MAX_HP
        self.hp = self.max_hp
        self.speed = SUB_BOSS_LEVEL1_SPEED
        self.direction_index = 1
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.35
        self.ability_cooldown = 1.2
        self.ability_flash = 0.0
        self.summon_timer = SUB_BOSS_LEVEL1_SUMMON_TIME
        self.dead = False
        self.hit_actions = set()
        self.frames = self._load_walk_frames(walk_sheet)
        self.ability_frames = self._load_ability_frames(ability_sheet)
        self.image = self.frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_walk_frames(self, sheet):
        if sheet is None or sheet.get_width() < 500 or sheet.get_height() < 500:
            frame = pygame.Surface(SUB_BOSS_LEVEL1_SIZE, pygame.SRCALPHA)
            frame.fill((95, 78, 58, 255))
            return {direction: [frame] for direction in range(4)}

        cols = 7
        rows = 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = {}
        for direction in range(4):
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, direction * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(
                    extract_full_sprite_cell(sheet, rect, SUB_BOSS_LEVEL1_SIZE, bg_threshold=240)
                )
        return frames

    def _load_ability_frames(self, sheet):
        if sheet is None or sheet.get_width() < 800 or sheet.get_height() < 500:
            return []

        cols = 8
        rows = 2
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = []
        for row, cols_for_row in ((0, range(cols)), (1, range(cols))):
            for col in cols_for_row:
                rect = pygame.Rect(col * cell_w, row * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames.append(
                    extract_full_sprite_cell(sheet, rect, SUB_BOSS_LEVEL1_SIZE, bg_threshold=246)
                )
        return frames

    def update(self, dt, player, walkable_rects):
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)
        self.ability_cooldown = max(0.0, self.ability_cooldown - dt)
        self.ability_flash = max(0.0, self.ability_flash - dt)
        self.summon_timer = max(0.0, self.summon_timer - dt)

        dx = player.collision_rect.centerx - self.collision_rect.centerx
        dy = player.collision_rect.centery - self.collision_rect.centery
        distance = max(1.0, math.hypot(dx, dy))
        self._update_direction(dx, dy)

        if distance > SUB_BOSS_LEVEL1_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(SUB_BOSS_LEVEL1_TOUCH_DAMAGE)
            self.attack_cooldown = SUB_BOSS_LEVEL1_ATTACK_COOLDOWN
            self.ability_flash = 0.18
            AudioManager.get_instance().play_sfx("boss_attack.wav")

        if distance <= SUB_BOSS_LEVEL1_ABILITY_RANGE and self.ability_cooldown <= 0.0:
            player.take_damage(SUB_BOSS_LEVEL1_ABILITY_DAMAGE)
            self.ability_cooldown = SUB_BOSS_LEVEL1_ABILITY_COOLDOWN
            self.ability_flash = 0.42
            AudioManager.get_instance().play_sfx("boss_attack.wav")

        self.anim_timer += dt
        if self.anim_timer >= 0.1:
            self.anim_timer -= 0.1
            self.anim_frame = (self.anim_frame + 1) % len(self.frames[self.direction_index])
        if self._is_showing_ability_art():
            ability_index = 3 if self.summon_timer > 0.0 else 7
            ability_index = min(len(self.ability_frames) - 1, ability_index)
            self.image = self.ability_frames[ability_index]
        else:
            self.image = self.frames[self.direction_index][self.anim_frame]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def _is_showing_ability_art(self):
        return bool(self.ability_frames) and (self.summon_timer > 0.0 or self.ability_flash > 0.0)

    def take_damage(self, amount, action_id):
        if action_id in self.hit_actions:
            return False
        self.hit_actions.add(action_id)
        self.hp = max(0, self.hp - amount)
        self.dead = self.hp <= 0
        AudioManager.get_instance().play_sfx("hit.wav")
        return self.dead

    def _move(self, dx, dy, walkable_rects):
        if self._try_move(dx, dy, walkable_rects):
            return
        if abs(dx) > abs(dy):
            self._try_move(dx, 0, walkable_rects) or self._try_move(0, dy, walkable_rects)
        else:
            self._try_move(0, dy, walkable_rects) or self._try_move(dx, 0, walkable_rects)

    def _try_move(self, dx, dy, walkable_rects):
        target_x = self.x + dx
        target_y = self.y + dy
        next_rect = self._get_collision_rect_at(target_x, target_y)
        if any(area.contains(next_rect) for area in walkable_rects):
            self.x = target_x
            self.y = target_y
            return True
        return False

    def _update_direction(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction_index = 1 if dx > 0 else 2
        else:
            self.direction_index = 0 if dy > 0 else 3

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *SUB_BOSS_LEVEL1_SIZE)
        hitbox = pygame.Rect(0, 0, *SUB_BOSS_LEVEL1_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *SUB_BOSS_LEVEL1_SIZE)

    def _create_shadow_surface(self):
        shadow = pygame.Surface((82, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 95), shadow.get_rect())
        return shadow

    def draw(self, surface, font):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 3))
        surface.blit(self.shadow, shadow_rect.topleft)
        if self.ability_flash > 0.0 and not self._is_showing_ability_art():
            radius = int(34 + (0.42 - self.ability_flash) * 110)
            alpha = max(0, min(150, int(150 * (self.ability_flash / 0.42))))
            flash = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(flash, (150, 45, 210, alpha), (radius, radius), radius, 5)
            surface.blit(flash, flash.get_rect(center=self.collision_rect.center).topleft)
        surface.blit(self.image, self.rect.topleft)

        bar_rect = pygame.Rect(0, 0, 96, 10)
        bar_rect.midbottom = (self.rect.centerx, self.rect.top - 8)
        pygame.draw.rect(surface, (25, 15, 20), bar_rect)
        fill = bar_rect.copy()
        fill.width = int(bar_rect.width * (self.hp / self.max_hp))
        pygame.draw.rect(surface, (205, 55, 80), fill)
        name = font.render("Sub Boss Level 1", True, (245, 215, 195))
        name_rect = name.get_rect(midbottom=(self.rect.centerx, bar_rect.top - 2))
        surface.blit(name, name_rect.topleft)


class BossElephantErawan:
    """Level 5 boss. Chases player and drops Erawan Tusk upon death."""
    def __init__(self, pos, walk_sheet=None, attack_sheet=None, dead_left_img=None, dead_right_img=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = ERAWAN_BOSS_MAX_HP
        self.hp = self.max_hp
        self.speed = ERAWAN_BOSS_SPEED
        self.direction_index = 1
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.35
        self.dead = False
        self.dead_timer = 0.0
        self.hit_actions = set()
        self.frames = self._load_walk_frames(walk_sheet)
        self.attack_frames = self._load_attack_frames(attack_sheet)
        
        self.dead_left_image = pygame.transform.smoothscale(dead_left_img, ERAWAN_BOSS_SIZE) if dead_left_img else None
        self.dead_right_image = pygame.transform.smoothscale(dead_right_img, ERAWAN_BOSS_SIZE) if dead_right_img else None
        
        if not self.dead_left_image:
            self.dead_left_image = pygame.Surface(ERAWAN_BOSS_SIZE, pygame.SRCALPHA)
            self.dead_left_image.fill((80, 80, 80, 255))
        if not self.dead_right_image:
            self.dead_right_image = pygame.transform.flip(self.dead_left_image, True, False)
            
        self.image = self.frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_folder_frames(self, folder_name):
        folder_path = os.path.join(ASSET_DIR, folder_name)
        if not os.path.isdir(folder_path):
            return None
            
        try:
            files = os.listdir(folder_path)
        except Exception:
            return None
            
        direction_names = {
            0: "down",
            1: "left",
            2: "right",
            3: "up"
        }
        
        loaded_frames = {}
        for d, name in direction_names.items():
            matched_files = []
            for f in files:
                f_lower = f.lower()
                if f_lower.startswith(name + "_") and f_lower.endswith(".png"):
                    parts = f_lower[len(name)+1:-4]
                    try:
                        frame_num = int(parts)
                        matched_files.append((frame_num, f))
                    except ValueError:
                        pass
            if matched_files:
                matched_files.sort(key=lambda x: x[0])
                dir_frames = []
                for _, filename in matched_files:
                    path = os.path.join(folder_path, filename)
                    try:
                        frame = pygame.image.load(path).convert_alpha()
                        # crop=False preserves the pre-aligned layout authored by the artist
                        frame = clean_and_scale_sprite(frame, ERAWAN_BOSS_SIZE, crop=False)
                        dir_frames.append(frame)
                    except Exception:
                        pass
                if dir_frames:
                    loaded_frames[d] = dir_frames

        if not loaded_frames:
            return None

        # Resolve missing directions
        # 1. Flip left/right if one is present and the other is missing
        if 1 not in loaded_frames and 2 in loaded_frames:
            loaded_frames[1] = [pygame.transform.flip(f, True, False) for f in loaded_frames[2]]
        elif 2 not in loaded_frames and 1 in loaded_frames:
            loaded_frames[2] = [pygame.transform.flip(f, True, False) for f in loaded_frames[1]]

        # 2. Find any non-empty direction to serve as default for remaining empty directions
        first_avail = None
        for d in [1, 2, 0, 3]:  # Prefer side-views first
            if d in loaded_frames:
                first_avail = d
                break
        if first_avail is None:
            for d in [0, 1, 2, 3]:
                if d in loaded_frames:
                    first_avail = d
                    break

        # 3. Populate all empty directions
        for d in [0, 1, 2, 3]:
            if d not in loaded_frames:
                if d == 1 and 2 in loaded_frames:
                    loaded_frames[1] = [pygame.transform.flip(f, True, False) for f in loaded_frames[2]]
                elif d == 2 and 1 in loaded_frames:
                    loaded_frames[2] = [pygame.transform.flip(f, True, False) for f in loaded_frames[1]]
                else:
                    loaded_frames[d] = loaded_frames[first_avail]
                    
        return loaded_frames

    def _load_walk_frames(self, sheet):
        # Try loading from folder first
        folder_frames = self._load_folder_frames("erawan_walk")
        if folder_frames is not None:
            return folder_frames

        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(ERAWAN_BOSS_SIZE, pygame.SRCALPHA)
            frame.fill((100, 100, 100, 255))
            return {direction: [frame] for direction in range(4)}

        cols = 4
        rows = 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = {}
        for direction in range(4):
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, direction * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(
                    extract_full_sprite_cell(sheet, rect, ERAWAN_BOSS_SIZE, bg_threshold=240)
                )
        return frames

    def _load_attack_frames(self, sheet):
        # Try loading from folder first
        folder_frames = self._load_folder_frames("erawan_attack")
        if folder_frames is not None:
            return folder_frames

        if sheet is None or sheet.get_width() < 100:
            return {}

        cols = 7
        rows = 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = {}
        for direction in range(4):
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, direction * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(
                    extract_full_sprite_cell(sheet, rect, ERAWAN_BOSS_SIZE, bg_threshold=240)
                )
        return frames

    def update(self, dt, player, walkable_rects):
        if self.dead:
            self.dead_timer += dt
            if self.direction_index == 2:
                self.image = self.dead_right_image
            else:
                self.image = self.dead_left_image
            return

        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        dx = player.collision_rect.centerx - self.collision_rect.centerx
        dy = player.collision_rect.centery - self.collision_rect.centery
        distance = max(1.0, math.hypot(dx, dy))
        self._update_direction(dx, dy)

        is_attacking = False
        if distance > ERAWAN_BOSS_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(ERAWAN_BOSS_TOUCH_DAMAGE)
            self.attack_cooldown = ERAWAN_BOSS_ATTACK_COOLDOWN
            is_attacking = True
            AudioManager.get_instance().play_sfx("boss_attack.wav")

        self.anim_timer += dt
        if self.anim_timer >= 0.1:
            self.anim_timer -= 0.1
            self.anim_frame = (self.anim_frame + 1) % len(self.frames[self.direction_index])
            
        if is_attacking and self.attack_frames:
            self.image = self.attack_frames[self.direction_index][self.anim_frame % len(self.attack_frames[self.direction_index])]
        else:
            self.image = self.frames[self.direction_index][self.anim_frame]
            
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def take_damage(self, amount, action_id):
        if self.dead or action_id in self.hit_actions:
            return False
        self.hit_actions.add(action_id)
        self.hp = max(0, self.hp - amount)
        if self.hp <= 0:
            self.dead = True
        AudioManager.get_instance().play_sfx("hit.wav")
        return self.dead

    def _move(self, dx, dy, walkable_rects):
        if self._try_move(dx, dy, walkable_rects):
            return
        if abs(dx) > abs(dy):
            self._try_move(dx, 0, walkable_rects) or self._try_move(0, dy, walkable_rects)
        else:
            self._try_move(0, dy, walkable_rects) or self._try_move(dx, 0, walkable_rects)

    def _try_move(self, dx, dy, walkable_rects):
        target_x = self.x + dx
        target_y = self.y + dy
        next_rect = self._get_collision_rect_at(target_x, target_y)
        if any(area.contains(next_rect) for area in walkable_rects):
            self.x = target_x
            self.y = target_y
            return True
        return False

    def _update_direction(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction_index = 1 if dx > 0 else 2
        else:
            self.direction_index = 0 if dy > 0 else 3

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *ERAWAN_BOSS_SIZE)
        hitbox = pygame.Rect(0, 0, *ERAWAN_BOSS_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *ERAWAN_BOSS_SIZE)

    def _create_shadow_surface(self):
        shadow = pygame.Surface((100, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 120), shadow.get_rect())
        return shadow

    def draw(self, surface, font):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 3))
        surface.blit(self.shadow, shadow_rect.topleft)
        surface.blit(self.image, self.rect.topleft)

        if not self.dead:
            # Epic Boss Bar at the top of the screen
            bar_w = 600
            bar_h = 24
            bar_x = (WIDTH - bar_w) // 2
            bar_y = 40
            
            # Title
            title = font.render("Erawan - Guardian of the Forest", True, (255, 215, 0))
            surface.blit(title, (bar_x + bar_w // 2 - title.get_width() // 2, bar_y - 25))
            
            # Bar background and border
            pygame.draw.rect(surface, (255, 215, 0), (bar_x - 3, bar_y - 3, bar_w + 6, bar_h + 6), 3, border_radius=4)
            pygame.draw.rect(surface, (50, 10, 10), (bar_x, bar_y, bar_w, bar_h), border_radius=2)
            
            # Fill
            fill_w = int(bar_w * (self.hp / self.max_hp))
            if fill_w > 0:
                pygame.draw.rect(surface, (200, 20, 20), (bar_x, bar_y, fill_w, bar_h), border_radius=2)
                
            # HP Text
            hp_text = font.render(f"{int(self.hp)} / {int(self.max_hp)}", True, (255, 255, 255))
            surface.blit(hp_text, (bar_x + bar_w // 2 - hp_text.get_width() // 2, bar_y + 2))



class BossLevel2:
    """Boss Level 2 (Naga Demon King)."""
    def __init__(self, pos, walk_sheet=None, basic_atk_left_sheet=None, basic_atk_right_sheet=None, skill_atk_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = BOSS_LEVEL2_MAX_HP
        self.hp = self.max_hp
        self.speed = BOSS_LEVEL2_SPEED
        self.damage = BOSS_LEVEL2_DAMAGE
        self.direction_index = 0
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.0
        self.attacking = False
        self.using_skill = False
        self.dead = False
        self.hit_actions = set()
        
        self.walk_frames = self._load_walk_frames(walk_sheet)
        self.basic_attack_frames, self.skill_attack_frames = self._load_attack_frames(
            basic_atk_left_sheet, basic_atk_right_sheet, skill_atk_sheet
        )
        
        self.image = self.walk_frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_folder_frames(self, folder_name):
        folder_path = os.path.join(ASSET_DIR, folder_name)
        if not os.path.isdir(folder_path):
            return None
            
        try:
            files = os.listdir(folder_path)
        except Exception:
            return None
            
        direction_names = {
            0: "down",
            1: "left",
            2: "right",
            3: "up"
        }
        
        loaded_frames = {}
        for d, name in direction_names.items():
            matched_files = []
            for f in files:
                f_lower = f.lower()
                if f_lower.startswith(name + "_") and f_lower.endswith(".png"):
                    parts = f_lower[len(name)+1:-4]
                    try:
                        frame_num = int(parts)
                        matched_files.append((frame_num, f))
                    except ValueError:
                        pass
            if matched_files:
                matched_files.sort(key=lambda x: x[0])
                dir_frames = []
                for _, filename in matched_files:
                    path = os.path.join(folder_path, filename)
                    try:
                        frame = pygame.image.load(path).convert_alpha()
                        # crop=False preserves the pre-aligned layout authored by the artist
                        frame = clean_and_scale_sprite(frame, BOSS_LEVEL2_SIZE, crop=False)
                        dir_frames.append(frame)
                    except Exception:
                        pass
                if dir_frames:
                    loaded_frames[d] = dir_frames

        if not loaded_frames:
            return None

        # Resolve missing directions
        # 1. Flip left/right if one is present and the other is missing
        if 1 not in loaded_frames and 2 in loaded_frames:
            loaded_frames[1] = [pygame.transform.flip(f, True, False) for f in loaded_frames[2]]
        elif 2 not in loaded_frames and 1 in loaded_frames:
            loaded_frames[2] = [pygame.transform.flip(f, True, False) for f in loaded_frames[1]]

        # 2. Find any non-empty direction to serve as default for remaining empty directions
        first_avail = None
        for d in [1, 2, 0, 3]:  # Prefer side-views first
            if d in loaded_frames:
                first_avail = d
                break
        if first_avail is None:
            for d in [0, 1, 2, 3]:
                if d in loaded_frames:
                    first_avail = d
                    break

        # 3. Populate all empty directions
        for d in [0, 1, 2, 3]:
            if d not in loaded_frames:
                if d == 1 and 2 in loaded_frames:
                    loaded_frames[1] = [pygame.transform.flip(f, True, False) for f in loaded_frames[2]]
                elif d == 2 and 1 in loaded_frames:
                    loaded_frames[2] = [pygame.transform.flip(f, True, False) for f in loaded_frames[1]]
                else:
                    loaded_frames[d] = loaded_frames[first_avail]
                    
        return loaded_frames

    def _load_walk_frames(self, sheet):
        # Try loading from folder first
        folder_frames = self._load_folder_frames("boss_level2_walk")
        if folder_frames is not None:
            return folder_frames

        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
            frame.fill((80, 20, 100, 255))
            return {direction: [frame] for direction in range(4)}
            
        cols, rows = 7, 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        
        # Row mapping based on sheet: 0=Right, 1=Left, 2=Up, 3=Down
        # Game indices: 0=Down, 1=Left, 2=Right, 3=Up
        row_to_dir = {0: 2, 1: 1, 2: 3, 3: 0}
        
        frames = {}
        for row in range(4):
            direction = row_to_dir[row]
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, row * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
        return frames

    def _extract_12_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
            frame.fill((100, 20, 80, 255))
            return [frame] * 12
            
        cols, rows = 6, 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        
        frames = []
        # Row 1 (index 1)
        for col in range(cols):
            rect = pygame.Rect(col * cell_w, 1 * cell_h, cell_w, cell_h)
            rect.clamp_ip(sheet.get_rect())
            frames.append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
        # Row 2 (index 2)
        for col in range(cols):
            rect = pygame.Rect(col * cell_w, 2 * cell_h, cell_w, cell_h)
            rect.clamp_ip(sheet.get_rect())
            frames.append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
            
        return frames

    def _load_attack_frames(self, basic_atk_left_sheet, basic_atk_right_sheet, skill_atk_sheet):
        # Try loading basic folder first
        basic_folder = self._load_folder_frames("boss_level2_basic")
        if basic_folder is None:
            basic_l = self._extract_12_frames(basic_atk_left_sheet)
            basic_r = self._extract_12_frames(basic_atk_right_sheet)
            basic_folder = {
                0: basic_l,  # Down
                1: basic_l,  # Left
                2: basic_r,  # Right
                3: basic_r   # Up
            }

        # Try loading skill folder first
        skill_folder = self._load_folder_frames("boss_level2_skill")
        if skill_folder is None:
            skill_orig = self._extract_12_frames(skill_atk_sheet)
            skill_l = skill_orig
            skill_r = [pygame.transform.flip(f, True, False) for f in skill_orig]
            skill_folder = {
                0: skill_l,  # Down
                1: skill_l,  # Left
                2: skill_r,  # Right
                3: skill_r   # Up
            }
            
        return basic_folder, skill_folder

    def update(self, dt, player, walkable_rects):
        if self.dead:
            return

        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        dx = player.collision_rect.centerx - self.collision_rect.centerx
        dy = player.collision_rect.centery - self.collision_rect.centery
        distance = max(1.0, math.hypot(dx, dy))

        if not self.attacking:
            self._update_direction(dx, dy)
            if distance > 120.0 and self.attack_cooldown <= 0.0:
                # Skill Attack if far away
                self.attacking = True
                self.using_skill = True
                self.anim_frame = 0
                self.anim_timer = 0.0
            elif distance > 80.0:
                # Move towards player
                self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
                
                self.anim_timer += dt
                if self.anim_timer >= 0.1:
                    self.anim_timer -= 0.1
                    self.anim_frame = (self.anim_frame + 1) % len(self.walk_frames[self.direction_index])
                self.image = self.walk_frames[self.direction_index][self.anim_frame]
            else:
                # Basic Attack if close
                if self.attack_cooldown <= 0.0:
                    self.attacking = True
                    self.using_skill = False
                    self.anim_frame = 0
                    self.anim_timer = 0.0
                else:
                    self.image = self.walk_frames[self.direction_index][0]
        else:
            self.anim_timer += dt
            if self.anim_timer >= 0.08:
                self.anim_timer -= 0.08
                self.anim_frame += 1
                
                frames_to_use = self.skill_attack_frames if self.using_skill else self.basic_attack_frames
                
                damage_frame = len(frames_to_use[self.direction_index]) // 2
                if self.anim_frame == damage_frame: # Deal damage halfway through the attack
                    if self.using_skill:
                        if distance <= 400.0: # Huge range for skill
                            player.take_damage(self.damage * 1.5)
                            AudioManager.get_instance().play_sfx("boss_attack.wav")
                    else:
                        if distance <= 120.0:
                            player.take_damage(self.damage)
                            AudioManager.get_instance().play_sfx("boss_attack.wav")
                            
                if self.anim_frame >= len(frames_to_use[self.direction_index]):
                    self.attacking = False
                    self.attack_cooldown = 2.0 if self.using_skill else 1.0
                    self.anim_frame = 0
                else:
                    self.image = frames_to_use[self.direction_index][self.anim_frame]

        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def take_damage(self, amount, action_id):
        if self.dead or action_id in self.hit_actions:
            return False
        self.hit_actions.add(action_id)
        self.hp = max(0, self.hp - amount)
        if self.hp <= 0:
            self.dead = True
        AudioManager.get_instance().play_sfx("hit.wav")
        return self.dead

    def _move(self, dx, dy, walkable_rects):
        target_x = self.x + dx
        target_y = self.y + dy
        next_rect = self._get_collision_rect_at(target_x, target_y)
        if any(area.contains(next_rect) for area in walkable_rects):
            self.x = target_x
            self.y = target_y

    def _update_direction(self, dx, dy):
        if abs(dx) > abs(dy):
            self.direction_index = 1 if dx < 0 else 2
        else:
            self.direction_index = 3 if dy < 0 else 0

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *BOSS_LEVEL2_SIZE)
        hitbox = pygame.Rect(0, 0, *BOSS_LEVEL2_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *BOSS_LEVEL2_SIZE)

    def _create_shadow_surface(self):
        shadow = pygame.Surface((100, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 120), shadow.get_rect())
        return shadow

    def draw(self, surface, font):
        shadow_rect = self.shadow.get_rect(center=(self.collision_rect.centerx, self.collision_rect.bottom - 3))
        surface.blit(self.shadow, shadow_rect.topleft)
        surface.blit(self.image, self.rect.topleft)

        if not self.dead:
            bar_w = 600
            bar_h = 24
            bar_x = (1280 - bar_w) // 2
            bar_y = 40
            title = font.render("Asura - Lord of the Abyss", True, (255, 100, 100))
            surface.blit(title, (bar_x + bar_w // 2 - title.get_width() // 2, bar_y - 25))
            pygame.draw.rect(surface, (255, 100, 100), (bar_x - 3, bar_y - 3, bar_w + 6, bar_h + 6), 3, border_radius=4)
            pygame.draw.rect(surface, (50, 10, 10), (bar_x, bar_y, bar_w, bar_h), border_radius=2)
            fill_w = int(bar_w * (self.hp / self.max_hp))
            if fill_w > 0:
                pygame.draw.rect(surface, (200, 20, 20), (bar_x, bar_y, fill_w, bar_h), border_radius=2)
            hp_text = font.render(f"{int(self.hp)} / {int(self.max_hp)}", True, (255, 255, 255))
            surface.blit(hp_text, (bar_x + bar_w // 2 - hp_text.get_width() // 2, bar_y + 2))

# ---------------------------
# Main Menu UI
# ---------------------------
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
        bg_path = os.path.join(ASSET_DIR, BACKGROUND1_FILE)
        if os.path.exists(bg_path):
            bg = load_image_safe(BACKGROUND1_FILE,
                                 fallback_size=(WIDTH, HEIGHT),
                                 fallback_color=(20, 40, 20))
        else:
            bg = load_image_safe(MENU_BG_FILE,
                                 fallback_size=(WIDTH, HEIGHT),
                                 fallback_color=(20, 40, 20))
        if bg.get_size() != (WIDTH, HEIGHT):
            bg = pygame.transform.smoothscale(bg, (WIDTH, HEIGHT))
        self.background = bg

        # ── Dark overlay (pixel-art darkness feel) ─────────────────
        self.overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.overlay.fill((6, 4, 2, 165))

        # ── Scanline overlay (CRT pixel feel) ──────────────────────
        self.scanlines = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for y in range(0, HEIGHT, 2):
            pygame.draw.line(self.scanlines, (0, 0, 0, 28), (0, y), (WIDTH, y))

        # ── Character sprite (walk sheet, facing right) ─────────────
        walk_sheet = load_image_safe(PLAYER_WALK_SPRITE_FILE,
                                     fallback_size=PLAYER_SIZE,
                                     fallback_color=(200, 180, 160))
        frames = slice_spritesheet(walk_sheet, PLAYER_WALK_COLS, PLAYER_WALK_ROWS,
                                   target_size=(110, 110))
        # row index 2 = right-facing
        self.char_frames = frames[PLAYER_WALK_COLS * 2 : PLAYER_WALK_COLS * 3]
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
        btn_x = WIDTH // 2 - btn_w // 2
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
        x    = rng.uniform(0, WIDTH)
        y    = rng.uniform(0, HEIGHT)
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
            if p["life"] > 0 and 0 <= p["x"] <= WIDTH:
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
        panel = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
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
        self.screen.blit(ver, (WIDTH - ver.get_width() - 10, HEIGHT - 20))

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
class Gameplay:
    """
    Gameplay state: draws the level background and restricts movement to the walkable center.
    """
    def __init__(self, screen, font_ui):
        self.screen = screen
        self.font_ui = font_ui

        self.entry_rect = pygame.Rect(900, 140, 160, 230)
        self.level2_start_pos = (870, 220)
        self.level2_exit_rect = pygame.Rect(1020, 120, 160, 230)
        self.level3_bridge_rect = pygame.Rect(170, 238, 930, 92)
        self.level3_start_pos = (210, 190)
        self.level3_lane_y = 190
        self.level3_minion_lane_y = 192
        self.level3_total_minions = 3
        self.level3_exit_rect = pygame.Rect(1040, 238, 80, 92)
        self.level4_start_pos = (132, 410)
        self.level4_battle_player_pos = (255, 345)
        self.level4_middle_trigger_rect = pygame.Rect(500, 190, 180, 340)

        # Load both walking and skill sprite sheets
        self.walk_sheet = load_image_safe(PLAYER_WALK_SPRITE_FILE, fallback_size=PLAYER_SIZE, fallback_color=(200, 180, 160))
        self.skill_sheet = load_image_safe(PLAYER_SKILL_SPRITE_FILE, fallback_size=PLAYER_SIZE, fallback_color=(200, 100, 100))
        self.basic_attack_sheet = load_image_safe(PLAYER_BASIC_ATTACK_SPRITE_FILE, fallback_size=PLAYER_SIZE, fallback_color=(200, 100, 100))
        self.minion_walk_sheet = load_image_safe(MINION_ELEPHANT_SPRITE_FILE, fallback_size=MINION_SIZE, fallback_color=(70, 70, 70))
        self.minion_ability_sheet = load_image_safe(MINION_ELEPHANT_ABILITY_FILE, fallback_size=MINION_SIZE, fallback_color=(90, 70, 110))
        self.boss_level1_sheet = load_image_safe(BOSS_LEVEL1_SPRITE_FILE, fallback_size=BOSS_LEVEL1_SIZE, fallback_color=(110, 35, 35))
        self.sub_boss_level1_sheet = load_image_safe(SUB_BOSS_LEVEL1_SPRITE_FILE, fallback_size=SUB_BOSS_LEVEL1_SIZE, fallback_color=(95, 78, 58))
        self.sub_boss_level1_attack_sheet = load_image_safe(SUB_BOSS_LEVEL1_ATTACK_FILE, fallback_size=SUB_BOSS_LEVEL1_SIZE, fallback_color=(120, 70, 70))
        self.sub_boss_level1_ability_sheet = load_image_safe(SUB_BOSS_LEVEL1_ABILITY_FILE, fallback_size=SUB_BOSS_LEVEL1_SIZE, fallback_color=(110, 70, 130))
        self.erawan_sheet = load_image_safe(ERAWAN_BOSS_SPRITE_FILE, fallback_size=ERAWAN_BOSS_SIZE, fallback_color=(100, 100, 100))
        self.erawan_attack_sheet = load_image_safe(ERAWAN_BOSS_ATTACK_FILE, fallback_size=ERAWAN_BOSS_SIZE, fallback_color=(120, 100, 100))
        # Load Erawan dead images safely (Left and Right)
        left_dead_path = os.path.join(ASSET_DIR, ERAWAN_BOSS_DEAD_LEFT_FILE)
        if os.path.exists(left_dead_path):
            self.erawan_dead_left_img = load_image_safe(ERAWAN_BOSS_DEAD_LEFT_FILE, fallback_size=ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
        else:
            # Fallback to the legacy Elephant Boss Dead.png if Left Dead is not present yet
            self.erawan_dead_left_img = load_image_safe("Elephant Boss Dead.png", fallback_size=ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
            
        right_dead_path = os.path.join(ASSET_DIR, ERAWAN_BOSS_DEAD_RIGHT_FILE)
        if os.path.exists(right_dead_path):
            self.erawan_dead_right_img = load_image_safe(ERAWAN_BOSS_DEAD_RIGHT_FILE, fallback_size=ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
        else:
            # Fallback to horizontal flip of the left dead image
            self.erawan_dead_right_img = pygame.transform.flip(self.erawan_dead_left_img, True, False)
        self.erawan_tusk_img = load_image_safe(ERAWAN_TUSK_FILE, fallback_size=(ITEM_SIZE, ITEM_SIZE), fallback_color=(255, 255, 255))
        if self.erawan_tusk_img.get_size() != (ITEM_SIZE, ITEM_SIZE):
            self.erawan_tusk_img = pygame.transform.smoothscale(self.erawan_tusk_img, (ITEM_SIZE, ITEM_SIZE))


        self.boss2_sheet = load_image_safe(BOSS_LEVEL2_SPRITE_FILE, fallback_size=BOSS_LEVEL2_SIZE, fallback_color=(80, 20, 100))
        self.boss2_basic_atk_left_sheet = load_image_safe(BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE, fallback_size=(1536, 1024), fallback_color=(100, 20, 80))
        self.boss2_basic_atk_right_sheet = load_image_safe(BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE, fallback_size=(1536, 1024), fallback_color=(100, 20, 80))
        self.boss2_skill_atk_sheet = load_image_safe(BOSS_LEVEL2_SKILL_ATTACK_FILE, fallback_size=(1536, 1024), fallback_color=(80, 50, 100))
        self.reset_to_level1()

    def _update_level_bgm(self):
        audio = AudioManager.get_instance()
        if self.game_over:
            audio.play_bgm("gameover_bgm.wav")
        elif self.level_complete:
            audio.play_bgm("victory_bgm.wav", loops=0)
        elif self.level in (1, 2, 3):
            audio.play_bgm("jungle_bgm.wav")
        else:
            audio.play_bgm("boss_bgm.wav")

    def trigger_level_complete(self, timer=LEVEL_COMPLETE_DISPLAY_TIME):
        self.level_complete = True
        self.level_complete_timer = timer
        self._update_level_bgm()

    def _create_player(self):
        start_area = self.walkable_rects[0]
        start_pos = (start_area.centerx - PLAYER_SIZE[0] // 2, start_area.centery - PLAYER_SIZE[1] // 2)
        return Player(
            start_pos,
            speed=PLAYER_SPEED,
            walk_sprite_sheet=self.walk_sheet,
            skill_sprite_sheet=self.skill_sheet,
            basic_attack_sprite_sheet=self.basic_attack_sheet,
        )

    def reset_to_level1(self):
        self.level = 1
        self.level_complete = False
        self.level_complete_timer = 0.0
        self.level_finished = False
        self.level3_finished = False
        self.level4_finished = False
        self.level3_defeated_count = 0
        self.level3_next_minion_index = 0
        self.level4_boss_spawned = False
        self.level5_finished = False
        self.level5_boss_spawned = False
        self.level6_finished = False
        self.level6_boss_spawned = False
        self.game_over = False
        self.bridge_only = False
        self.minions_spawned = False
        self.level3_minions_spawned = False
        self.minions = []
        self.boss_level1 = None
        self.sub_boss_level1 = None
        self.erawan_boss = None
        self.level4_intro_timer = 0.0
        self.farm_items = []
        self.pickup_messages = []
        self.background = self._load_background(BACKGROUND1_FILE)
        self.walkable_rects = [
            pygame.Rect(240, 140, 800, 380),
            pygame.Rect(470, 520, 340, 160),
        ]
        self.player = self._create_player()
        self._update_level_bgm()

    def _load_background(self, filename):
        background = load_image_safe(filename, fallback_size=(WIDTH, HEIGHT), fallback_color=(40, 80, 40))
        if background.get_size() != (WIDTH, HEIGHT):
            background = pygame.transform.smoothscale(background, (WIDTH, HEIGHT))
        return background

    def update(self, dt):
        """
        Update gameplay logic. dt is in seconds.
        """
        if self.game_over:
            return

        if self.level_complete:
            self.level_complete_timer = max(0.0, self.level_complete_timer - dt)
            if self.level_complete_timer <= 0.0:
                self.level_complete = False
                self._update_level_bgm()
            return

        self.player.handle_input_and_move(dt, self.walkable_rects, horizontal_only=self.bridge_only)
        if self.bridge_only:
            self._lock_player_to_bridge()

        if self.level == 1:
            self._check_transition_to_level2()
        elif self.level == 2 and not self.level_finished:
            self._update_minion_fight(dt)
        elif self.level == 2 and self.level_finished:
            self._check_transition_to_level3()
        elif self.level == 3 and not self.level3_finished:
            self._update_minion_fight(dt)
        elif self.level == 3 and self.level3_finished:
            self._check_transition_to_level4()
        elif self.level == 4 and not self.level4_finished:
            self._update_level4(dt)
        elif self.level == 4 and self.level4_finished:
            self._check_transition_to_level5()
        elif self.level == 5 and not self.level5_finished:
            self._update_level5(dt)
        elif self.level == 5 and self.level5_finished:
            self._check_transition_to_level6()
        elif self.level == 6 and not self.level6_finished:
            self._update_level6(dt)

        if self.player.hp <= 0:
            self.game_over = True
            self._update_level_bgm()

    def _check_transition_to_level2(self):
        if self.entry_rect.colliderect(self.player.collision_rect):
            self.level = 2
            self.background = self._load_background(BACKGROUND2_FILE)
            self.walkable_rects = [
                pygame.Rect(220, 150, 840, 360),
                pygame.Rect(260, 520, 540, 180),
            ]
            self.player.set_position(*self.level2_start_pos)
            self._spawn_level2_minions()
            self._update_level_bgm()

    def _check_transition_to_level3(self):
        if self.level_complete:
            return
        if self.level2_exit_rect.colliderect(self.player.collision_rect):
            self.level = 3
            self.background = self._load_background(BACKGROUND3_FILE)
            self.walkable_rects = [self.level3_bridge_rect]
            self.bridge_only = True
            self.farm_items = []
            self.pickup_messages = []
            self.player.set_position(*self.level3_start_pos)
            self.player.direction_index = 2
            self.player.image = self.player.walk_frames[self.player.direction_index * PLAYER_WALK_COLS]
            self._spawn_level3_minions()
            self._update_level_bgm()

    def _check_transition_to_level4(self):
        if self.level3_exit_rect.colliderect(self.player.collision_rect):
            self.level = 4
            self.background = self._load_background(BACKGROUND4_FILE)
            self.walkable_rects = [
                pygame.Rect(90, 165, 1080, 420),
                pygame.Rect(170, 585, 820, 90),
            ]
            self.bridge_only = False
            self.farm_items = []
            self.pickup_messages = []
            self.minions = []
            self.player.set_position(*self.level4_start_pos)
            self.player.set_render_scale(1.0)
            self.player.direction_index = 2
            self.player.image = self.player.walk_frames[self.player.direction_index * PLAYER_WALK_COLS]
            self._update_level_bgm()

    def _lock_player_to_bridge(self):
        self.player.y = float(self.level3_lane_y)
        self.player.set_position(self.player.x, self.player.y)

    def _spawn_level2_minions(self):
        if self.minions_spawned:
            return
        self.minions_spawned = True
        spawn_data = [
            ((330, 260), "hp"),
            ((610, 430), "sword"),
            ((895, 285), "armor"),
        ]
        self.minions = [
            ElephantMinion(pos, reward_type, self.minion_walk_sheet, self.minion_ability_sheet)
            for pos, reward_type in spawn_data
        ]

    def _spawn_level3_minions(self):
        if self.level3_minions_spawned:
            return
        self.level3_minions_spawned = True
        self.level3_spawn_data = [
            ((950, self.level3_minion_lane_y), "sword"),
            ((950, self.level3_minion_lane_y), "hp"),
            ((950, self.level3_minion_lane_y), "armor"),
        ]
        self.minions = []
        self._spawn_next_level3_minion()

    def _spawn_next_level3_minion(self):
        if self.level3_next_minion_index >= self.level3_total_minions:
            return
        pos, reward_type = self.level3_spawn_data[self.level3_next_minion_index]
        self.level3_next_minion_index += 1
        self.minions = [
            ElephantMinion(
                pos,
                reward_type,
                self.minion_walk_sheet,
                self.minion_ability_sheet,
                max_hp=LEVEL3_MINION_MAX_HP,
                speed=LEVEL3_MINION_SPEED,
                touch_damage=LEVEL3_MINION_TOUCH_DAMAGE,
                ability_damage=LEVEL3_MINION_ABILITY_DAMAGE,
                horizontal_only=True,
                lane_y=self.level3_minion_lane_y,
            )
        ]

    def _update_minion_fight(self, dt):
        for minion in self.minions:
            minion.update(dt, self.player, self.walkable_rects)

        self._handle_player_hits()
        self._collect_farm_items(dt)

        if self.level == 3 and self.level3_minions_spawned and not self.minions:
            if self.level3_defeated_count >= self.level3_total_minions:
                self.level3_finished = True
                self.trigger_level_complete()
            else:
                self._spawn_next_level3_minion()
        elif self.level == 2 and self.minions_spawned and not self.minions:
            self.level_finished = True
            self.trigger_level_complete()

    def _update_level4(self, dt):
        if not self.level4_boss_spawned:
            if self.level4_middle_trigger_rect.colliderect(self.player.collision_rect):
                self._spawn_level4_boss_encounter()
            return

        if self.level4_intro_timer > 0.0:
            self.level4_intro_timer -= dt
            if self.level4_intro_timer <= 0.0:
                self.sub_boss_level1 = SubBossLevel1(
                    (535, 285),
                    self.sub_boss_level1_sheet,
                    self.sub_boss_level1_attack_sheet,
                    self.sub_boss_level1_ability_sheet,
                )

        if self.boss_level1 is not None:
            self.boss_level1.update(dt, self.sub_boss_level1)
            if self.boss_level1.fading_out and self.boss_level1.alpha <= 0:
                pos = self.boss_level1.collision_rect.center
                self.farm_items.append(FarmItem((pos[0] - 40, pos[1]), "hp"))
                self.farm_items.append(FarmItem((pos[0], pos[1] - 40), "sword"))
                self.farm_items.append(FarmItem((pos[0] + 40, pos[1]), "ability"))
                self.boss_level1 = None

        if self.sub_boss_level1 is not None:
            self.sub_boss_level1.update(dt, self.player, self.walkable_rects)

        self._handle_player_hits()
        self._collect_farm_items(dt)

        if self.boss_level1 is None and self.sub_boss_level1 is None and not self.farm_items:
            if not self.level4_finished:
                self.level4_finished = True
                self.trigger_level_complete()

    def _spawn_level4_boss_encounter(self):
        self.level4_boss_spawned = True
        self.player.set_position(*self.level4_battle_player_pos)
        self.player.set_render_scale(1.35)
        self.player.direction_index = 2
        self.player.image = self.player.walk_frames[self.player.direction_index * PLAYER_WALK_COLS]
        self.boss_level1 = BossLevel1((870, 250), self.boss_level1_sheet)
        self.sub_boss_level1 = None
        self.level4_intro_timer = 2.0

    def _check_transition_to_level5(self):
        self.level4_exit_rect = pygame.Rect(1050, 480, 200, 200)
        if self.level4_exit_rect.colliderect(self.player.collision_rect):
            self.level = 5
            self.background = self._load_background(BACKGROUND5_FILE)
            self.walkable_rects = [
                pygame.Rect(90, 165, 1080, 510),
            ]
            self.level5_start_pos = (150, 350)
            self.player.set_position(*self.level5_start_pos)
            self.player.set_render_scale(1.35)
            self.level5_boss_spawned = False
            self.farm_items = []
            self._update_level_bgm()

    def _update_level5(self, dt):
        if not self.level5_boss_spawned:
            self.level5_boss_spawned = True
            self.erawan_boss = BossElephantErawan(
                (550, 200),
                self.erawan_sheet,
                self.erawan_attack_sheet,
                self.erawan_dead_left_img,
                self.erawan_dead_right_img
            )

        if getattr(self, "erawan_boss", None) is not None:
            self.erawan_boss.update(dt, self.player, self.walkable_rects)
            if self.erawan_boss.dead and self.erawan_boss.dead_timer > 2.0:
                self.farm_items.append(FarmItem(self.erawan_boss.collision_rect.center, "erawan_tusk", self.erawan_tusk_img))
                self.erawan_boss = None

        self._handle_player_hits()
        self._collect_farm_items(dt)

        if getattr(self, "erawan_boss", None) is None and not self.farm_items:
            if not getattr(self, "level5_finished", False):
                self.level5_finished = True
                self.trigger_level_complete()

    def _check_transition_to_level6(self):
        self.level5_exit_rect = pygame.Rect(1050, 480, 200, 200)
        if self.level5_exit_rect.colliderect(self.player.collision_rect):
            self.level = 6
            self.background = self._load_background(BACKGROUND6_FILE)
            self.walkable_rects = [
                pygame.Rect(0, 290, 240, 140),     # Bridge temple on the left
                pygame.Rect(180, 120, 880, 480),   # Main stage
            ]
            self.level6_start_pos = (20, 280)      # Spawn player on the left bridge
            self.player.set_position(*self.level6_start_pos)
            self.player.set_render_scale(1.35)
            self.player.direction_index = 2        # Face right towards the stage
            self.player.image = self.player.walk_frames[self.player.direction_index * PLAYER_WALK_COLS]
            self.level6_boss_spawned = False
            self.farm_items = []
            self._update_level_bgm()


    def _update_level6(self, dt):
        if not self.level6_boss_spawned:
            self.level6_boss_spawned = True
            self.boss2 = BossLevel2(
                (530, 190),
                self.boss2_sheet,
                self.boss2_basic_atk_left_sheet,
                self.boss2_basic_atk_right_sheet,
                self.boss2_skill_atk_sheet
            )
            
        if getattr(self, "boss2", None) is not None:
            self.boss2.update(dt, self.player, self.walkable_rects)
            
            attack_rect = self.player.get_attack_rect()
            if attack_rect is not None:
                damage = self.player.damage
                if self.player.skill_in_progress and self.player.current_skill:
                    damage = max(damage, 300 + max(0, self.player.damage - 50))
                
                if attack_rect.colliderect(self.boss2.collision_rect):
                    self.boss2.take_damage(damage, self.player.action_serial)

            if self.boss2.dead:
                self.farm_items.append(FarmItem(self.boss2.collision_rect.center, "ability"))
                self.boss2 = None
            
        self._handle_player_hits()
        self._collect_farm_items(dt)
        
        if getattr(self, "boss2", None) is None and not self.farm_items:
            if not getattr(self, "level6_finished", False):
                self.level6_finished = True
                self.trigger_level_complete(3.0)

    def handle_keydown(self, key):
        if self.game_over and key == pygame.K_RETURN:
            self.reset_to_level1()

    def _handle_player_hits(self):
        attack_rect = self.player.get_attack_rect()
        if attack_rect is None:
            return

        defeated = []
        damage = self.player.damage
        if self.player.skill_in_progress and self.player.current_skill:
            damage = max(damage, PLAYER_SKILL_DAMAGE + max(0, self.player.damage - PLAYER_BASE_DAMAGE))

        for minion in self.minions:
            if attack_rect.colliderect(minion.collision_rect):
                if minion.take_damage(damage, self.player.action_serial):
                    defeated.append(minion)

        if self.sub_boss_level1 is not None and attack_rect.colliderect(self.sub_boss_level1.collision_rect):
            if self.sub_boss_level1.take_damage(damage, self.player.action_serial):
                self.sub_boss_level1 = None
                if self.boss_level1 is not None:
                    self.boss_level1.fading_out = True

        if getattr(self, "erawan_boss", None) is not None and not self.erawan_boss.dead:
            if attack_rect.colliderect(self.erawan_boss.collision_rect):
                self.erawan_boss.take_damage(damage, self.player.action_serial)

        for minion in defeated:
            self.minions.remove(minion)
            if self.level == 3:
                self.level3_defeated_count += 1
            self.farm_items.append(FarmItem(minion.collision_rect.center, minion.reward_type))

    def _collect_farm_items(self, dt):
        collected = []
        for item in self.farm_items:
            if item.update(dt, self.player):
                collected.append(item)
                self.pickup_messages.append([self._reward_message(item.reward_type), 2.0])

        for item in collected:
            self.farm_items.remove(item)

        for message in self.pickup_messages:
            message[1] -= dt
        self.pickup_messages = [message for message in self.pickup_messages if message[1] > 0.0]

    def _reward_message(self, reward_type):
        if reward_type == "hp":
            return "Farm Item: Max HP upgraded 250 -> 500"
        if reward_type == "sword":
            return "Farm Item: Sword damage upgraded"
        return "Farm Item: Armor +50 protect HP"

    def render(self):
        """
        Draw background, player, and any HUD/UI elements.
        """
        self.screen.blit(self.background, (0, 0))

        # Draw glowing exit zone for Level 4 and Level 5
        if (self.level == 4 and getattr(self, "level4_finished", False)) or (self.level == 5 and getattr(self, "level5_finished", False)):
            pulse_alpha = int(120 + math.sin(pygame.time.get_ticks() / 150.0) * 80)
            exit_surface = pygame.Surface((200, 200), pygame.SRCALPHA)
            pygame.draw.rect(exit_surface, (255, 255, 100, pulse_alpha // 2), exit_surface.get_rect(), border_radius=15)
            pygame.draw.rect(exit_surface, (255, 200, 50, pulse_alpha), exit_surface.get_rect(), width=6, border_radius=15)
            self.screen.blit(exit_surface, (1050, 480))
            
            exit_text = self.font_ui.render("NEXT LEVEL ->", True, (255, 255, 255))
            exit_text.set_alpha(pulse_alpha)
            self.screen.blit(exit_text, (1050 + 100 - exit_text.get_width() // 2, 480 + 100 - exit_text.get_height() // 2))

        for item in self.farm_items:
            item.draw(self.screen, self.font_ui)
        if self.boss_level1 is not None:
            self.boss_level1.draw(self.screen, self.font_ui, self.sub_boss_level1)
        for minion in self.minions:
            minion.draw(self.screen, self.font_ui)
        if self.sub_boss_level1 is not None:
            self.sub_boss_level1.draw(self.screen, self.font_ui)
        if getattr(self, "erawan_boss", None) is not None:
            self.erawan_boss.draw(self.screen, self.font_ui)
        if getattr(self, "boss2", None) is not None:
            self.boss2.draw(self.screen, self.font_ui)
        self.player.draw(self.screen)

        # Draw epic Player UI
        player_bar_w = 250
        player_bar_h = 24
        player_bar_x = 20
        player_bar_y = 40
        
        name_title = self.font_ui.render(f"{self.player.name} (HP: {int(self.player.hp)}/{int(self.player.max_hp)})", True, (255, 215, 0))
        self.screen.blit(name_title, (player_bar_x, player_bar_y - 25))
        
        pygame.draw.rect(self.screen, (255, 215, 0), (player_bar_x - 3, player_bar_y - 3, player_bar_w + 6, player_bar_h + 6), 3, border_radius=4)
        pygame.draw.rect(self.screen, (20, 50, 20), (player_bar_x, player_bar_y, player_bar_w, player_bar_h), border_radius=2)
        
        p_fill_w = int(player_bar_w * (self.player.hp / self.player.max_hp))
        if p_fill_w > 0:
            pygame.draw.rect(self.screen, (40, 200, 40), (player_bar_x, player_bar_y, p_fill_w, player_bar_h), border_radius=2)

        stat_surf = self.font_ui.render(f"Sword {self.player.damage}  Armor {self.player.armor_hp}", True, (150, 210, 255))
        self.screen.blit(stat_surf, (player_bar_x, player_bar_y + 35))

        if self.level == 2 and self.minions_spawned and not self.level_complete:
            objective = self.font_ui.render(f"Elephants defeated {3 - len(self.minions)}/3", True, (255, 230, 150))
            self.screen.blit(objective, (10, 96))
        elif self.level == 2 and self.level_finished:
            cave_hint = self.font_ui.render("Enter the black cave temple to continue", True, (255, 230, 150))
            self.screen.blit(cave_hint, (10, 96))
        elif self.level == 3 and not self.level3_finished:
            objective = self.font_ui.render(
                f"Bridge elephants defeated {self.level3_defeated_count}/{self.level3_total_minions}",
                True,
                (255, 230, 150),
            )
            self.screen.blit(objective, (10, 96))
        elif self.level == 3 and self.level3_finished:
            bridge_hint = self.font_ui.render("Walk to the right end of the bridge temple", True, (255, 230, 150))
            self.screen.blit(bridge_hint, (10, 96))
        elif self.level == 4 and not self.level4_boss_spawned:
            middle_hint = self.font_ui.render("Walk into the middle of the new place", True, (255, 230, 150))
            self.screen.blit(middle_hint, (10, 96))
        elif self.level == 4 and self.sub_boss_level1 is not None:
            objective = self.font_ui.render("Defeat Sub Boss Level 1", True, (255, 230, 150))
            self.screen.blit(objective, (10, 96))
        elif self.level == 4 and self.level4_finished:
            objective = self.font_ui.render("Walk up to transition to the next boss area!", True, (255, 230, 150))
            self.screen.blit(objective, (10, 96))

        for index, (message, _) in enumerate(self.pickup_messages):
            pickup_surf = self.font_ui.render(message, True, (170, 255, 185))
            self.screen.blit(pickup_surf, (10, 126 + index * 26))
        
        # Draw skill hints and cooldowns
        skill_parts = []
        for key, skill_info in SKILLS.items():
            remaining = self.player.skill_cooldowns.get(key, 0.0)
            if remaining > 0.0:
                skill_parts.append(f"{skill_info['key_label']}:{remaining:.1f}s")
            else:
                skill_parts.append(f"{skill_info['key_label']}:Ready")
        skill_text = "Skills " + "  ".join(skill_parts)
        skill_surf = self.font_ui.render(skill_text, True, (255, 200, 100))
        self.screen.blit(skill_surf, (WIDTH - skill_surf.get_width() - 10, HEIGHT - 30))
        
        # Display active skill name if performing
        if self.player.skill_in_progress and self.player.current_skill:
            skill_name = self.player.current_skill["name"]
            skill_display = self.font_ui.render(f"Using: {skill_name}", True, (255, 150, 150))
            self.screen.blit(skill_display, (WIDTH // 2 - 80, 20))

        if self.level_complete:
            complete_text = f"Complete Level {max(1, self.level - 1)}"
            if self.level == 4 and self.level4_finished:
                complete_text = "Complete Boss Level 1"
            if getattr(self, "level5_finished", False):
                complete_text = "Complete Boss Elephant Erawan!"
            complete_surf = pygame.font.SysFont("arial", 54, bold=True).render(complete_text, True, (255, 240, 160))
            complete_shadow = pygame.font.SysFont("arial", 54, bold=True).render(complete_text, True, (30, 20, 10))
            complete_rect = complete_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            self.screen.blit(complete_shadow, (complete_rect.x + 3, complete_rect.y + 3))
            self.screen.blit(complete_surf, complete_rect.topleft)

        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 145))
            self.screen.blit(overlay, (0, 0))

            game_over_surf = pygame.font.SysFont("arial", 64, bold=True).render("Game Over", True, (255, 85, 75))
            game_over_shadow = pygame.font.SysFont("arial", 64, bold=True).render("Game Over", True, (25, 0, 0))
            game_over_rect = game_over_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 28))
            self.screen.blit(game_over_shadow, (game_over_rect.x + 4, game_over_rect.y + 4))
            self.screen.blit(game_over_surf, game_over_rect.topleft)

            restart_surf = self.font_ui.render("Press ENTER to return to Background Level 1", True, (255, 235, 190))
            restart_rect = restart_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 44))
            self.screen.blit(restart_surf, restart_rect.topleft)

# ---------------------------
# Entrypoint: Main Game Loop
# ---------------------------
def main():
    # Initialize Pygame
    pygame.init()
    pygame.display.set_caption("Angkor Mystery: បណ្តាសាផែនទីបុរាណ")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    # Fonts - fall back to default if system font doesn't support Khmer; still display as best-effort
    try:
        font_title = pygame.font.SysFont("serif", 48, bold=True)
        font_ui = pygame.font.SysFont("arial", 24)
    except Exception:
        pygame.font.init()
        font_title = pygame.font.Font(None, 48)
        font_ui = pygame.font.Font(None, 24)

    # Instantiate states
    main_menu = MainMenu(screen, font_title, font_ui)
    gameplay = Gameplay(screen, font_ui)

    # Initialize audio and play Menu BGM
    AudioManager.get_instance().play_bgm("menu_bgm.wav")

    current_state = STATE_MAIN_MENU
    running = True

    # Main loop
    while running:
        # dt in seconds; tick() caps the frame rate
        dt_ms = clock.tick(FPS)
        dt = min(dt_ms / 1000.0, 0.05)   # cap dt to avoid spiral-of-death

        # ---------------------------
        # Event handling
        # ---------------------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                # Global ESC handling
                if event.key == pygame.K_ESCAPE:
                    if current_state == STATE_MAIN_MENU:
                        if main_menu.show_controls or main_menu.show_credits:
                            main_menu.show_controls = False
                            main_menu.show_credits  = False
                        else:
                            running = False
                    else:
                        running = False

            # Route events to menu
            if current_state == STATE_MAIN_MENU:
                result = main_menu.handle_event(event)
                if result == "play":
                    current_state = STATE_GAMEPLAY
                    gameplay._update_level_bgm()
                elif result == "quit":
                    running = False
            elif current_state == STATE_GAMEPLAY:
                if event.type == pygame.KEYDOWN:
                    gameplay.handle_keydown(event.key)

        # ---------------------------
        # State updates
        # ---------------------------
        if current_state == STATE_MAIN_MENU:
            main_menu.update(dt)
        elif current_state == STATE_GAMEPLAY:
            gameplay.update(dt)

        # ---------------------------
        # Rendering
        # ---------------------------
        if current_state == STATE_MAIN_MENU:
            main_menu.render()
        elif current_state == STATE_GAMEPLAY:
            gameplay.render()

        # Flip the display
        pygame.display.flip()

    # Clean up
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
