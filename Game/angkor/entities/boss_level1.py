"""
angkor/entities/boss_level1.py
BossLevel1 and SubBossLevel1 entities.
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


class BossLevel1:
    """Remote boss presence that patrols on the right side during the sub-boss fight."""
    def __init__(self, pos, sprite_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.base_x = float(pos[0])
        self.min_y = 250
        self.max_y = 315
        self.speed = C.BOSS_LEVEL1_SPEED
        self.direction_y = 1
        
        if sprite_sheet is not None:
            self.original_image = pygame.transform.smoothscale(sprite_sheet, C.BOSS_LEVEL1_SIZE)
        else:
            self.original_image = pygame.Surface(C.BOSS_LEVEL1_SIZE, pygame.SRCALPHA)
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
        frame_rect = pygame.Rect(int(self.x), int(self.y), *C.BOSS_LEVEL1_SIZE)
        hitbox = pygame.Rect(0, 0, *C.BOSS_LEVEL1_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *C.BOSS_LEVEL1_SIZE)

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
        self.max_hp = C.SUB_BOSS_LEVEL1_MAX_HP
        self.hp = self.max_hp
        self.speed = C.SUB_BOSS_LEVEL1_SPEED
        self.direction_index = 1
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.35
        self.ability_cooldown = 1.2
        self.ability_flash = 0.0
        self.summon_timer = C.SUB_BOSS_LEVEL1_SUMMON_TIME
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
            frame = pygame.Surface(C.SUB_BOSS_LEVEL1_SIZE, pygame.SRCALPHA)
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
                    extract_full_sprite_cell(sheet, rect, C.SUB_BOSS_LEVEL1_SIZE, bg_threshold=240)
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
                    extract_full_sprite_cell(sheet, rect, C.SUB_BOSS_LEVEL1_SIZE, bg_threshold=246)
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

        if distance > C.SUB_BOSS_LEVEL1_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(C.SUB_BOSS_LEVEL1_TOUCH_DAMAGE)
            self.attack_cooldown = C.SUB_BOSS_LEVEL1_ATTACK_COOLDOWN
            self.ability_flash = 0.18
            AudioManager.get_instance().play_sfx("boss_attack.wav")

        if distance <= C.SUB_BOSS_LEVEL1_ABILITY_RANGE and self.ability_cooldown <= 0.0:
            player.take_damage(C.SUB_BOSS_LEVEL1_ABILITY_DAMAGE)
            self.ability_cooldown = C.SUB_BOSS_LEVEL1_ABILITY_COOLDOWN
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
        frame_rect = pygame.Rect(int(x), int(y), *C.SUB_BOSS_LEVEL1_SIZE)
        hitbox = pygame.Rect(0, 0, *C.SUB_BOSS_LEVEL1_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *C.SUB_BOSS_LEVEL1_SIZE)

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


