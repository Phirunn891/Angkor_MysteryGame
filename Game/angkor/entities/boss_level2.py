"""
angkor/entities/boss_level2.py
BossLevel2 (Naga boss) entity.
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


class BossLevel2:
    """Boss Level 2 (Naga Demon King)."""
    def __init__(self, pos, walk_sheet=None, basic_atk_left_sheet=None, basic_atk_right_sheet=None, skill_atk_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = C.BOSS_LEVEL2_MAX_HP
        self.hp = self.max_hp
        self.speed = C.BOSS_LEVEL2_SPEED
        self.damage = C.BOSS_LEVEL2_DAMAGE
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
                        frame = clean_and_scale_sprite(frame, C.BOSS_LEVEL2_SIZE, crop=False)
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
            frame = pygame.Surface(C.BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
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
                frames[direction].append(extract_full_sprite_cell(sheet, rect, C.BOSS_LEVEL2_SIZE, bg_threshold=240))
        return frames

    def _extract_12_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(C.BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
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
            frames.append(extract_full_sprite_cell(sheet, rect, C.BOSS_LEVEL2_SIZE, bg_threshold=240))
        # Row 2 (index 2)
        for col in range(cols):
            rect = pygame.Rect(col * cell_w, 2 * cell_h, cell_w, cell_h)
            rect.clamp_ip(sheet.get_rect())
            frames.append(extract_full_sprite_cell(sheet, rect, C.BOSS_LEVEL2_SIZE, bg_threshold=240))
            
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
        frame_rect = pygame.Rect(int(x), int(y), *C.BOSS_LEVEL2_SIZE)
        hitbox = pygame.Rect(0, 0, *C.BOSS_LEVEL2_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *C.BOSS_LEVEL2_SIZE)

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
