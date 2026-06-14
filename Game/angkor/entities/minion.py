"""
angkor/entities/minion.py
ElephantMinion enemy entity.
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


class ElephantMinion:
    """Weak level minion that tracks and attacks the player."""
    def __init__(
        self,
        pos,
        reward_type,
        walk_sheet=None,
        ability_sheet=None,
        max_hp=C.MINION_MAX_HP,
        speed=C.MINION_SPEED,
        touch_damage=C.MINION_TOUCH_DAMAGE,
        ability_damage=C.MINION_ABILITY_DAMAGE,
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
            frame = pygame.Surface(C.MINION_SIZE, pygame.SRCALPHA)
            frame.fill((70, 70, 70))
            pygame.draw.circle(frame, (180, 30, 30), (C.MINION_SIZE[0] // 2, C.MINION_SIZE[1] // 3), 8)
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
                frame = pygame.transform.smoothscale(frame, C.MINION_SIZE)
                frames[direction].append(frame)
        return frames

    def _load_extracted_walk_frames(self):
        frame_dir = os.path.join(C.ASSET_DIR, C.MINION_ELEPHANT_FRAME_DIR)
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
                if frame.get_size() != C.MINION_SIZE:
                    frame = pygame.transform.smoothscale(frame, C.MINION_SIZE)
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

        if distance > C.MINION_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(self.touch_damage)
            self.attack_cooldown = C.MINION_ATTACK_COOLDOWN
            AudioManager.get_instance().play_sfx("minion_attack.wav")

        if distance <= C.MINION_ABILITY_RANGE and self.ability_cooldown <= 0.0:
            player.take_damage(self.ability_damage)
            self.ability_cooldown = C.MINION_ABILITY_COOLDOWN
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
        frame_rect = pygame.Rect(int(x), int(y), *C.MINION_SIZE)
        hitbox = pygame.Rect(0, 0, *C.MINION_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 10)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *C.MINION_SIZE)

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


