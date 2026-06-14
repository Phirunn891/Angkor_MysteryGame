"""
angkor/entities/farm_item.py
FarmItem pickup entity.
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
        self.rect = pygame.Rect(0, 0, C.ITEM_SIZE, C.ITEM_SIZE)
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
            pygame.draw.circle(surface, (15, 20, 20), draw_rect.center, C.ITEM_SIZE // 2 + 3)
            pygame.draw.circle(surface, color, draw_rect.center, C.ITEM_SIZE // 2)
            label = font.render(self.LABELS[self.reward_type], True, (15, 20, 20))
            label_rect = label.get_rect(center=draw_rect.center)
            surface.blit(label, label_rect.topleft)


