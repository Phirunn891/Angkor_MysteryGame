"""
build_modules.py
Reads angkor_mystery_phase1.py and writes the entity/state modules.
Run from D:\Angkor Mystery\  with:  python Game/build_modules.py
"""
import re, os, sys

SRC = r'D:\Angkor Mystery\Game\angkor_mystery_phase1.py'
ENTITIES_DIR = r'D:\Angkor Mystery\Game\angkor\entities'
STATES_DIR   = r'D:\Angkor Mystery\Game\angkor\states'

src_lines = open(SRC, encoding='utf-8').read().split('\n')

def get_block(start_line, end_line):
    """Extract lines [start_line, end_line) (1-indexed)."""
    return '\n'.join(src_lines[start_line - 1 : end_line - 1])

COMMON_IMPORTS = """\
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
"""

GAMEPLAY_EXTRA_IMPORTS = """\
from angkor.entities.player      import Player
from angkor.entities.farm_item   import FarmItem
from angkor.entities.minion      import ElephantMinion
from angkor.entities.boss_level1 import BossLevel1, SubBossLevel1
from angkor.entities.boss_erawan import BossElephantErawan
from angkor.entities.boss_level2 import BossLevel2
"""

# Mapping: bare constant name -> C.CONSTANT_NAME
CONST_MAP = {
    'PLAYER_SIZE':               'C.PLAYER_SIZE',
    'PLAYER_ACTION_SIZE':        'C.PLAYER_ACTION_SIZE',
    'PLAYER_HITBOX_SIZE':        'C.PLAYER_HITBOX_SIZE',
    'PLAYER_SHADOW_SIZE':        'C.PLAYER_SHADOW_SIZE',
    'PLAYER_SHADOW_ALPHA':       'C.PLAYER_SHADOW_ALPHA',
    'PLAYER_NAME':               'C.PLAYER_NAME',
    'PLAYER_MAX_HP':             'C.PLAYER_MAX_HP',
    'PLAYER_BASE_DAMAGE':        'C.PLAYER_BASE_DAMAGE',
    'PLAYER_ARMOR_HP':           'C.PLAYER_ARMOR_HP',
    'PLAYER_DAMAGE_FLASH_TIME':  'C.PLAYER_DAMAGE_FLASH_TIME',
    'PLAYER_WALK_COLS':          'C.PLAYER_WALK_COLS',
    'PLAYER_WALK_ROWS':          'C.PLAYER_WALK_ROWS',
    'PLAYER_WALK_SPEED':         'C.PLAYER_WALK_SPEED',
    'PLAYER_SKILL_COLS':         'C.PLAYER_SKILL_COLS',
    'PLAYER_SKILL_ROWS':         'C.PLAYER_SKILL_ROWS',
    'PLAYER_SKILL_SPEED':        'C.PLAYER_SKILL_SPEED',
    'PLAYER_BASIC_ATTACK_COLS':  'C.PLAYER_BASIC_ATTACK_COLS',
    'PLAYER_BASIC_ATTACK_SPEED': 'C.PLAYER_BASIC_ATTACK_SPEED',
    'PLAYER_SPEED':              'C.PLAYER_SPEED',
    'MINION_SIZE':               'C.MINION_SIZE',
    'MINION_HITBOX_SIZE':        'C.MINION_HITBOX_SIZE',
    'MINION_SPEED':              'C.MINION_SPEED',
    'MINION_MAX_HP':             'C.MINION_MAX_HP',
    'MINION_TOUCH_DAMAGE':       'C.MINION_TOUCH_DAMAGE',
    'MINION_ABILITY_DAMAGE':     'C.MINION_ABILITY_DAMAGE',
    'MINION_ATTACK_RANGE':       'C.MINION_ATTACK_RANGE',
    'MINION_ABILITY_RANGE':      'C.MINION_ABILITY_RANGE',
    'MINION_ATTACK_COOLDOWN':    'C.MINION_ATTACK_COOLDOWN',
    'MINION_ABILITY_COOLDOWN':   'C.MINION_ABILITY_COOLDOWN',
    'LEVEL3_MINION_MAX_HP':             'C.LEVEL3_MINION_MAX_HP',
    'LEVEL3_MINION_TOUCH_DAMAGE':       'C.LEVEL3_MINION_TOUCH_DAMAGE',
    'LEVEL3_MINION_ABILITY_DAMAGE':     'C.LEVEL3_MINION_ABILITY_DAMAGE',
    'LEVEL3_MINION_SPEED':              'C.LEVEL3_MINION_SPEED',
    'BOSS_LEVEL1_SIZE':          'C.BOSS_LEVEL1_SIZE',
    'BOSS_LEVEL1_HITBOX_SIZE':   'C.BOSS_LEVEL1_HITBOX_SIZE',
    'BOSS_LEVEL1_SPEED':         'C.BOSS_LEVEL1_SPEED',
    'SUB_BOSS_LEVEL1_SIZE':              'C.SUB_BOSS_LEVEL1_SIZE',
    'SUB_BOSS_LEVEL1_HITBOX_SIZE':       'C.SUB_BOSS_LEVEL1_HITBOX_SIZE',
    'SUB_BOSS_LEVEL1_MAX_HP':            'C.SUB_BOSS_LEVEL1_MAX_HP',
    'SUB_BOSS_LEVEL1_SPEED':             'C.SUB_BOSS_LEVEL1_SPEED',
    'SUB_BOSS_LEVEL1_TOUCH_DAMAGE':      'C.SUB_BOSS_LEVEL1_TOUCH_DAMAGE',
    'SUB_BOSS_LEVEL1_ABILITY_DAMAGE':    'C.SUB_BOSS_LEVEL1_ABILITY_DAMAGE',
    'SUB_BOSS_LEVEL1_ATTACK_RANGE':      'C.SUB_BOSS_LEVEL1_ATTACK_RANGE',
    'SUB_BOSS_LEVEL1_ABILITY_RANGE':     'C.SUB_BOSS_LEVEL1_ABILITY_RANGE',
    'SUB_BOSS_LEVEL1_ATTACK_COOLDOWN':   'C.SUB_BOSS_LEVEL1_ATTACK_COOLDOWN',
    'SUB_BOSS_LEVEL1_ABILITY_COOLDOWN':  'C.SUB_BOSS_LEVEL1_ABILITY_COOLDOWN',
    'SUB_BOSS_LEVEL1_SUMMON_TIME':       'C.SUB_BOSS_LEVEL1_SUMMON_TIME',
    'ERAWAN_BOSS_SIZE':          'C.ERAWAN_BOSS_SIZE',
    'ERAWAN_BOSS_HITBOX_SIZE':   'C.ERAWAN_BOSS_HITBOX_SIZE',
    'ERAWAN_BOSS_SPEED':         'C.ERAWAN_BOSS_SPEED',
    'ERAWAN_BOSS_MAX_HP':        'C.ERAWAN_BOSS_MAX_HP',
    'ERAWAN_BOSS_TOUCH_DAMAGE':  'C.ERAWAN_BOSS_TOUCH_DAMAGE',
    'ERAWAN_BOSS_ATTACK_DAMAGE': 'C.ERAWAN_BOSS_ATTACK_DAMAGE',
    'ERAWAN_BOSS_ATTACK_RANGE':  'C.ERAWAN_BOSS_ATTACK_RANGE',
    'ERAWAN_BOSS_ATTACK_COOLDOWN': 'C.ERAWAN_BOSS_ATTACK_COOLDOWN',
    'BOSS_LEVEL2_SIZE':          'C.BOSS_LEVEL2_SIZE',
    'BOSS_LEVEL2_HITBOX_SIZE':   'C.BOSS_LEVEL2_HITBOX_SIZE',
    'BOSS_LEVEL2_MAX_HP':        'C.BOSS_LEVEL2_MAX_HP',
    'BOSS_LEVEL2_SPEED':         'C.BOSS_LEVEL2_SPEED',
    'BOSS_LEVEL2_DAMAGE':        'C.BOSS_LEVEL2_DAMAGE',
    'ITEM_SIZE':                 'C.ITEM_SIZE',
    'LEVEL_COMPLETE_DISPLAY_TIME': 'C.LEVEL_COMPLETE_DISPLAY_TIME',
    'PLAYER_SKILL_DAMAGE':       'C.PLAYER_SKILL_DAMAGE',
    'PLAYER_DIRECTIONS':         'C.PLAYER_DIRECTIONS',
    'WIDTH':                     'C.WIDTH',
    'HEIGHT':                    'C.HEIGHT',
    'SKILLS':                    'C.SKILLS',
    'ASSET_DIR':                 'C.ASSET_DIR',
    'AUDIO_DIR':                 'C.AUDIO_DIR',
    # asset filename constants
    'PLAYER_WALK_SPRITE_FILE':         'C.PLAYER_WALK_SPRITE_FILE',
    'PLAYER_SKILL_SPRITE_FILE':        'C.PLAYER_SKILL_SPRITE_FILE',
    'PLAYER_BASIC_ATTACK_SPRITE_FILE': 'C.PLAYER_BASIC_ATTACK_SPRITE_FILE',
    'MINION_ELEPHANT_SPRITE_FILE':     'C.MINION_ELEPHANT_SPRITE_FILE',
    'MINION_ELEPHANT_ABILITY_FILE':    'C.MINION_ELEPHANT_ABILITY_FILE',
    'MINION_ELEPHANT_FRAME_DIR':       'C.MINION_ELEPHANT_FRAME_DIR',
    'BOSS_LEVEL1_SPRITE_FILE':         'C.BOSS_LEVEL1_SPRITE_FILE',
    'SUB_BOSS_LEVEL1_SPRITE_FILE':     'C.SUB_BOSS_LEVEL1_SPRITE_FILE',
    'SUB_BOSS_LEVEL1_ATTACK_FILE':     'C.SUB_BOSS_LEVEL1_ATTACK_FILE',
    'SUB_BOSS_LEVEL1_ABILITY_FILE':    'C.SUB_BOSS_LEVEL1_ABILITY_FILE',
    'ERAWAN_BOSS_SPRITE_FILE':         'C.ERAWAN_BOSS_SPRITE_FILE',
    'ERAWAN_BOSS_ATTACK_FILE':         'C.ERAWAN_BOSS_ATTACK_FILE',
    'ERAWAN_BOSS_DEAD_LEFT_FILE':      'C.ERAWAN_BOSS_DEAD_LEFT_FILE',
    'ERAWAN_BOSS_DEAD_RIGHT_FILE':     'C.ERAWAN_BOSS_DEAD_RIGHT_FILE',
    'ERAWAN_TUSK_FILE':                'C.ERAWAN_TUSK_FILE',
    'BOSS_LEVEL2_SPRITE_FILE':             'C.BOSS_LEVEL2_SPRITE_FILE',
    'BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE':  'C.BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE',
    'BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE': 'C.BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE',
    'BOSS_LEVEL2_SKILL_ATTACK_FILE':       'C.BOSS_LEVEL2_SKILL_ATTACK_FILE',
    'BACKGROUND1_FILE': 'C.BACKGROUND1_FILE',
    'BACKGROUND2_FILE': 'C.BACKGROUND2_FILE',
    'BACKGROUND3_FILE': 'C.BACKGROUND3_FILE',
    'BACKGROUND4_FILE': 'C.BACKGROUND4_FILE',
    'BACKGROUND5_FILE': 'C.BACKGROUND5_FILE',
    'BACKGROUND6_FILE': 'C.BACKGROUND6_FILE',
    'STATE_MAIN_MENU':  'C.STATE_MAIN_MENU',
    'STATE_GAMEPLAY':   'C.STATE_GAMEPLAY',
}

def rename_consts(code):
    # Longest first to avoid partial matches
    for old, new in sorted(CONST_MAP.items(), key=lambda x: -len(x[0])):
        code = re.sub(r'(?<![.\w])' + re.escape(old) + r'(?!\w)', new, code)
    return code

def write_module(path, docstring, class_code, extra_imports=''):
    body = rename_consts(class_code)
    content = f'"""\n{docstring}\n"""\n\n{COMMON_IMPORTS}\n{extra_imports}\n{body}\n'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f'  [OK] {os.path.relpath(path, r"D:\\Angkor Mystery\\Game")}  ({len(content):,} bytes)')

print('Writing entity modules...')

write_module(
    os.path.join(ENTITIES_DIR, 'player.py'),
    'angkor/entities/player.py\nPlayer entity — Jayavarman VII.',
    get_block(500, 854),
)
write_module(
    os.path.join(ENTITIES_DIR, 'farm_item.py'),
    'angkor/entities/farm_item.py\nFarmItem pickup entity.',
    get_block(858, 907),
)
write_module(
    os.path.join(ENTITIES_DIR, 'minion.py'),
    'angkor/entities/minion.py\nElephantMinion enemy entity.',
    get_block(907, 1137),
)
write_module(
    os.path.join(ENTITIES_DIR, 'boss_level1.py'),
    'angkor/entities/boss_level1.py\nBossLevel1 and SubBossLevel1 entities.',
    get_block(1137, 1376),
)
write_module(
    os.path.join(ENTITIES_DIR, 'boss_erawan.py'),
    'angkor/entities/boss_erawan.py\nBossElephantErawan (Level 5 boss) entity.',
    get_block(1376, 1655),
)
write_module(
    os.path.join(ENTITIES_DIR, 'boss_level2.py'),
    'angkor/entities/boss_level2.py\nBossLevel2 (Naga boss) entity.',
    get_block(1655, 1970),
)

print('\nWriting state modules...')

write_module(
    os.path.join(STATES_DIR, 'main_menu.py'),
    'angkor/states/main_menu.py\nMainMenu game state.',
    get_block(1970, 2446),
)
# Strip trailing main() function from gameplay block (lines 3081 onward in original)
gameplay_code = get_block(2446, 3081)
# Cut at 'def main():' if still present
main_marker = '\ndef main():'
if main_marker in gameplay_code:
    gameplay_code = gameplay_code[:gameplay_code.index(main_marker)]

write_module(
    os.path.join(STATES_DIR, 'gameplay.py'),
    'angkor/states/gameplay.py\nGameplay game state (levels 1-6).',
    gameplay_code,
    extra_imports=GAMEPLAY_EXTRA_IMPORTS,
)

print('\nDone!')
