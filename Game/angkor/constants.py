"""
angkor/constants.py
===================
All game-wide constants: window settings, asset filenames,
entity stats, animation parameters, and derived paths.

Import with:
    from angkor.constants import WIDTH, HEIGHT, ASSET_DIR, ...
"""

import os
import sys
import pygame   # needed for pygame.K_* key constants in SKILLS

# ── Window / timing ───────────────────────────────────────────────────────────
WIDTH:  int = 1280
HEIGHT: int = 720
FPS:    int = 60

# ── Game state tags ────────────────────────────────────────────────────────────
STATE_MAIN_MENU = "MAIN_MENU"
STATE_GAMEPLAY  = "GAMEPLAY"

# ── Asset filenames (relative to ASSET_DIR) ───────────────────────────────────
MENU_BG_FILE                    = "menu_background.png"
JUNGLE_BG_FILE                  = "jungle_background.png"
BACKGROUND1_FILE                = "Background Level1.png"
BACKGROUND2_FILE                = "Background Level2.png"
BACKGROUND3_FILE                = "Background Level3.png"
BACKGROUND4_FILE                = "Background Level4.png"
BACKGROUND5_FILE                = "Boss1 Place-01.jpg"
BACKGROUND6_FILE                = "Background Level6.png"

PLAYER_WALK_SPRITE_FILE         = "main_character_walk.png"
PLAYER_SKILL_SPRITE_FILE        = "main_character_skills.png"
PLAYER_BASIC_ATTACK_SPRITE_FILE = "main_character_basic_attack.png"

MINION_ELEPHANT_SPRITE_FILE     = "Minion Elephant.png"
MINION_ELEPHANT_ABILITY_FILE    = "Minion Elephant Ability.png"
MINION_ELEPHANT_FRAME_DIR       = "minion_elephant_walk_frames"

BOSS_LEVEL1_SPRITE_FILE         = "Boss level1.png"
SUB_BOSS_LEVEL1_SPRITE_FILE     = "Sub Boss Level1.png"
SUB_BOSS_LEVEL1_ATTACK_FILE     = "Sub Boss Basic Attack Level1.png"
SUB_BOSS_LEVEL1_ABILITY_FILE    = "Sub Boss Ability Level1.png"

ERAWAN_BOSS_SPRITE_FILE         = "erawan boss1.png"
ERAWAN_BOSS_ATTACK_FILE         = "erawan boss1 attack.png"
ERAWAN_BOSS_DEAD_LEFT_FILE      = os.path.join("erawan_walk", "Left_dead.png")
ERAWAN_BOSS_DEAD_RIGHT_FILE     = os.path.join("erawan_walk", "Right_Dead.png")
ERAWAN_TUSK_FILE                = "erawan_tusk.png"

BOSS_LEVEL2_SPRITE_FILE             = "Boss level2.png"
BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE  = "boss_level2_basic_attack_left.png"
BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE = "boss_level2_basic_attack_right.png"
BOSS_LEVEL2_SKILL_ATTACK_FILE       = "boss_level2_attack_skill.png"

# ── Derived asset/audio paths ─────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))   # angkor/ package dir
GAME_DIR   = os.path.dirname(SCRIPT_DIR)                  # Game/ folder
PROJECT_DIR = os.path.normpath(os.path.join(GAME_DIR, os.pardir))  # project root

ASSET_DIR  = os.path.normpath(os.path.join(PROJECT_DIR, "Image game"))
AUDIO_DIR  = os.path.normpath(os.path.join(PROJECT_DIR, "Audio"))

# ── Player stats & animation ──────────────────────────────────────────────────
PLAYER_SPEED              = 300       # px/s
PLAYER_SIZE               = (128, 128)
PLAYER_ACTION_SIZE        = (192, 192)
PLAYER_HITBOX_SIZE        = (48, 64)
PLAYER_SHADOW_SIZE        = (54, 18)
PLAYER_SHADOW_ALPHA       = 95
PLAYER_NAME               = "Jayavarman VII"
PLAYER_MAX_HP             = 250
PLAYER_BASE_DAMAGE        = 35
PLAYER_SKILL_DAMAGE       = 55
PLAYER_ARMOR_HP           = 0
PLAYER_DAMAGE_FLASH_TIME  = 0.18

PLAYER_WALK_COLS          = 7
PLAYER_WALK_ROWS          = 4
PLAYER_WALK_SPEED         = 0.12    # s/frame

PLAYER_SKILL_COLS         = 7
PLAYER_SKILL_ROWS         = 8
PLAYER_SKILL_SPEED        = 0.08

PLAYER_BASIC_ATTACK_COLS  = 7
PLAYER_BASIC_ATTACK_SPEED = 0.06

PLAYER_DIRECTIONS         = ["down", "left", "right", "up"]

# ── Minion stats ───────────────────────────────────────────────────────────────
MINION_SIZE             = (128, 128)
MINION_HITBOX_SIZE      = (66, 70)
MINION_SPEED            = 105
MINION_MAX_HP           = 80
MINION_TOUCH_DAMAGE     = 10
MINION_ABILITY_DAMAGE   = 16
MINION_ATTACK_RANGE     = 62
MINION_ABILITY_RANGE    = 190
MINION_ATTACK_COOLDOWN  = 1.25
MINION_ABILITY_COOLDOWN = 4.0

LEVEL3_MINION_MAX_HP        = 150
LEVEL3_MINION_TOUCH_DAMAGE  = 18
LEVEL3_MINION_ABILITY_DAMAGE= 28
LEVEL3_MINION_SPEED         = 125

# ── Boss Level 1 stats ─────────────────────────────────────────────────────────
BOSS_LEVEL1_SIZE         = (172, 172)
BOSS_LEVEL1_HITBOX_SIZE  = (64, 86)
BOSS_LEVEL1_SPEED        = 72

SUB_BOSS_LEVEL1_SIZE            = (128, 128)
SUB_BOSS_LEVEL1_HITBOX_SIZE     = (48, 64)
SUB_BOSS_LEVEL1_MAX_HP          = 520
SUB_BOSS_LEVEL1_SPEED           = 188
SUB_BOSS_LEVEL1_TOUCH_DAMAGE    = 36
SUB_BOSS_LEVEL1_ABILITY_DAMAGE  = 52
SUB_BOSS_LEVEL1_ATTACK_RANGE    = 70
SUB_BOSS_LEVEL1_ABILITY_RANGE   = 220
SUB_BOSS_LEVEL1_ATTACK_COOLDOWN = 0.75
SUB_BOSS_LEVEL1_ABILITY_COOLDOWN= 2.6
SUB_BOSS_LEVEL1_SUMMON_TIME     = 1.8

# ── Erawan boss stats ──────────────────────────────────────────────────────────
ERAWAN_BOSS_SIZE            = (280, 280)
ERAWAN_BOSS_HITBOX_SIZE     = (180, 90)
ERAWAN_BOSS_SPEED           = 45.0
ERAWAN_BOSS_MAX_HP          = 1500
ERAWAN_BOSS_TOUCH_DAMAGE    = 45
ERAWAN_BOSS_ATTACK_DAMAGE   = 65
ERAWAN_BOSS_ATTACK_RANGE    = 75
ERAWAN_BOSS_ATTACK_COOLDOWN = 0.85

# ── Boss Level 2 stats ─────────────────────────────────────────────────────────
BOSS_LEVEL2_SIZE        = (220, 220)
BOSS_LEVEL2_HITBOX_SIZE = (100, 80)
BOSS_LEVEL2_MAX_HP      = 2000
BOSS_LEVEL2_SPEED       = 140
BOSS_LEVEL2_DAMAGE      = 80

# ── Misc ───────────────────────────────────────────────────────────────────────
ITEM_SIZE                   = 34
LEVEL_COMPLETE_DISPLAY_TIME = 3.0

# ── Skills (keybind → metadata) ───────────────────────────────────────────────
# NOTE: pygame must be initialised before this dict is accessed so that
# pygame.K_* constants are available.  constants.py is imported after
# pygame.init() in main.py, so this is always safe.
def build_skills_dict() -> dict:
    """Return the skills keybind dict. Call after pygame.init()."""
    return {
        pygame.K_e: {"name": "Sword Slash",  "row": 0, "cooldown": 3.0, "key_label": "E"},
        pygame.K_q: {"name": "Spin Slash",   "row": 1, "cooldown": 3.0, "key_label": "Q"},
        pygame.K_x: {"name": "Healing Aura", "row": 6, "cooldown": 5.0, "key_label": "X"},
    }

# Module-level placeholder; populated by main.py after pygame.init().
SKILLS: dict = {}
