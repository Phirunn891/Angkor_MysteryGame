import sys
sys.path.insert(0, r'D:\Angkor Mystery\Game')

import pygame
pygame.init()

# exceptions
from angkor.exceptions import AngkorError, ImageLoadError, AudioError, InitError
print('[OK] exceptions')

# constants
from angkor import constants as C
C.SKILLS.update(C.build_skills_dict())
print('[OK] constants WIDTH=' + str(C.WIDTH))

# utils
from angkor.utils import load_image_safe, slice_spritesheet
print('[OK] utils')

# audio
from angkor.audio import AudioManager
am = AudioManager.get_instance()
print('[OK] AudioManager enabled=' + str(am.enabled))

# entities
from angkor.entities.player      import Player
from angkor.entities.farm_item   import FarmItem
from angkor.entities.minion      import ElephantMinion
from angkor.entities.boss_level1 import BossLevel1, SubBossLevel1
from angkor.entities.boss_erawan import BossElephantErawan
from angkor.entities.boss_level2 import BossLevel2
print('[OK] all entity imports')

# states
from angkor.states.main_menu import MainMenu
from angkor.states.gameplay  import Gameplay
print('[OK] all state imports')

pygame.quit()
print('')
print('=== All imports successful ===')
