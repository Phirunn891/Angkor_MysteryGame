"""
angkor/entities/boss_erawan.py
BossElephantErawan (Level 5 boss) entity.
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


class BossElephantErawan:
    """Level 5 boss. Chases player and drops Erawan Tusk upon death."""
    def __init__(self, pos, walk_sheet=None, attack_sheet=None, dead_left_img=None, dead_right_img=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = C.ERAWAN_BOSS_MAX_HP
        self.hp = self.max_hp
        self.speed = C.ERAWAN_BOSS_SPEED
        self.direction_index = 1
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.35
        self.dead = False
        self.dead_timer = 0.0
        self.hit_actions = set()
        self.frames = self._load_walk_frames(walk_sheet)
        self.attack_frames = self._load_attack_frames(attack_sheet)
        
        self.dead_left_image = pygame.transform.smoothscale(dead_left_img, C.ERAWAN_BOSS_SIZE) if dead_left_img else None
        self.dead_right_image = pygame.transform.smoothscale(dead_right_img, C.ERAWAN_BOSS_SIZE) if dead_right_img else None
        
        if not self.dead_left_image:
            self.dead_left_image = pygame.Surface(C.ERAWAN_BOSS_SIZE, pygame.SRCALPHA)
            self.dead_left_image.fill((80, 80, 80, 255))
        if not self.dead_right_image:
            self.dead_right_image = pygame.transform.flip(self.dead_left_image, True, False)
            
        self.image = self.frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_folder_frames(self, folder_name):
        folder_path = os.path.join(C.ASSET_DIR, folder_name)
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
                        frame = clean_and_scale_sprite(frame, C.ERAWAN_BOSS_SIZE, crop=False)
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
            frame = pygame.Surface(C.ERAWAN_BOSS_SIZE, pygame.SRCALPHA)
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
                    extract_full_sprite_cell(sheet, rect, C.ERAWAN_BOSS_SIZE, bg_threshold=240)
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
                    extract_full_sprite_cell(sheet, rect, C.ERAWAN_BOSS_SIZE, bg_threshold=240)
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
        if distance > C.ERAWAN_BOSS_ATTACK_RANGE:
            self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
        elif self.attack_cooldown <= 0.0:
            player.take_damage(C.ERAWAN_BOSS_TOUCH_DAMAGE)
            self.attack_cooldown = C.ERAWAN_BOSS_ATTACK_COOLDOWN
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
        frame_rect = pygame.Rect(int(x), int(y), *C.ERAWAN_BOSS_SIZE)
        hitbox = pygame.Rect(0, 0, *C.ERAWAN_BOSS_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *C.ERAWAN_BOSS_SIZE)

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
            bar_x = (C.WIDTH - bar_w) // 2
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



