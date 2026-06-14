"""
angkor/entities/player.py
Player entity — Jayavarman VII.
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


class Player:
    """
    Top-down player representing Jayavarman VII.
    Handles movement, animation (walking and skills), boundary collision, and rendering.
    """
    def __init__(self, pos, speed=C.PLAYER_SPEED, walk_sprite_sheet=None, skill_sprite_sheet=None, basic_attack_sprite_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.speed = float(speed)
        self.name = C.PLAYER_NAME
        self.max_hp = C.PLAYER_MAX_HP
        self.hp = C.PLAYER_MAX_HP
        self.damage = C.PLAYER_BASE_DAMAGE
        self.armor_hp = C.PLAYER_ARMOR_HP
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
        self.skill_cooldowns = {key: 0.0 for key in C.SKILLS}
        self.basic_attack_anim_timer = 0.0
        self.basic_attack_anim_frame = 0
        self.basic_attack_in_progress = False
        self.action_serial = 0
        self.damage_flash_timer = 0.0

        # Load walk animations (4 directions x 7 frames)
        if walk_sprite_sheet is not None and walk_sprite_sheet.get_width() > C.PLAYER_SIZE[0] and walk_sprite_sheet.get_height() > C.PLAYER_SIZE[1]:
            self.walk_frames = slice_spritesheet(walk_sprite_sheet, C.PLAYER_WALK_COLS, C.PLAYER_WALK_ROWS, target_size=C.PLAYER_SIZE)
        else:
            frame = pygame.Surface(C.PLAYER_SIZE, pygame.SRCALPHA)
            frame.fill((200, 180, 160))
            pygame.draw.rect(frame, (120, 60, 20), (6, 10, 36, 20))
            self.walk_frames = [frame] * (C.PLAYER_WALK_COLS * C.PLAYER_WALK_ROWS)

        # Load skill animations (8 skills x 7 frames)
        if skill_sprite_sheet is not None and skill_sprite_sheet.get_width() > C.PLAYER_SIZE[0] and skill_sprite_sheet.get_height() > C.PLAYER_SIZE[1]:
            self.skill_frames = slice_spritesheet(skill_sprite_sheet, C.PLAYER_SKILL_COLS, C.PLAYER_SKILL_ROWS, target_size=C.PLAYER_SIZE)
        else:
            frame = pygame.Surface(C.PLAYER_SIZE, pygame.SRCALPHA)
            frame.fill((200, 100, 100))
            pygame.draw.rect(frame, (120, 30, 30), (6, 10, 36, 20))
            self.skill_frames = [frame] * (C.PLAYER_SKILL_COLS * C.PLAYER_SKILL_ROWS)

        self.skill_direction_frames = {}
        for row in range(C.PLAYER_SKILL_ROWS):
            start = row * C.PLAYER_SKILL_COLS
            row_frames = self.skill_frames[start:start + C.PLAYER_SKILL_COLS]
            self.skill_direction_frames[row] = make_directional_action_frames(
                row_frames,
                directional=row in (0, 1),
            )

        # Load basic attack animation (1 action x 7 frames)
        if basic_attack_sprite_sheet is not None and basic_attack_sprite_sheet.get_width() > C.PLAYER_SIZE[0]:
            basic_attack_frames = slice_spritesheet(
                basic_attack_sprite_sheet,
                C.PLAYER_BASIC_ATTACK_COLS,
                1,
                target_size=C.PLAYER_SIZE,
            )
        else:
            basic_attack_frames = self.skill_frames[:C.PLAYER_BASIC_ATTACK_COLS]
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

            for key, skill_info in C.SKILLS.items():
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
            self.damage_flash_timer = C.PLAYER_DAMAGE_FLASH_TIME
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
        base_rect = pygame.Rect(int(self.x), int(self.y), *C.PLAYER_SIZE)
        dx = mouse_x - base_rect.centerx
        dy = mouse_y - base_rect.centery
        if dx != 0 or dy != 0:
            self._update_direction(dx, dy)

    def _update_animation(self, dt):
        # Handle basic attack animation
        if self.basic_attack_in_progress:
            self.basic_attack_anim_timer += dt
            if self.basic_attack_anim_timer >= C.PLAYER_BASIC_ATTACK_SPEED:
                self.basic_attack_anim_timer -= C.PLAYER_BASIC_ATTACK_SPEED
                self.basic_attack_anim_frame += 1

                if self.basic_attack_anim_frame >= C.PLAYER_BASIC_ATTACK_COLS:
                    self.basic_attack_in_progress = False
                    self.basic_attack_anim_frame = 0
                    self.image = self.walk_frames[self.direction_index * C.PLAYER_WALK_COLS]
                else:
                    self.image = self.basic_attack_frames[self.basic_attack_anim_frame]
            else:
                self.image = self.basic_attack_frames[self.basic_attack_anim_frame]

        # Handle skill animation
        elif self.skill_in_progress and self.current_skill is not None:
            self.skill_anim_timer += dt
            if self.skill_anim_timer >= C.PLAYER_SKILL_SPEED:
                self.skill_anim_timer -= C.PLAYER_SKILL_SPEED
                self.skill_anim_frame += 1
                
                # Check if skill animation is complete
                if self.skill_anim_frame >= C.PLAYER_SKILL_COLS:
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
                if self.walk_anim_timer >= C.PLAYER_WALK_SPEED:
                    self.walk_anim_timer -= C.PLAYER_WALK_SPEED
                    self.walk_anim_frame = (self.walk_anim_frame + 1) % C.PLAYER_WALK_COLS
            else:
                self.walk_anim_frame = 0
                self.walk_anim_timer = 0.0

            frame_index = self.direction_index * C.PLAYER_WALK_COLS + self.walk_anim_frame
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
        self.x = max(0, min(self.x, C.WIDTH - C.PLAYER_SIZE[0]))
        self.y = max(0, min(self.y, C.HEIGHT - C.PLAYER_SIZE[1]))
        self.rect = self._get_image_rect(self.image)
        self.collision_rect = self._get_collision_rect_at(self.x, self.y)

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *C.PLAYER_SIZE)
        hitbox = pygame.Rect(0, 0, *C.PLAYER_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_image_rect(self, image):
        base_rect = pygame.Rect(int(self.x), int(self.y), *C.PLAYER_SIZE)
        return image.get_rect(center=base_rect.center)

    def _create_shadow_surface(self):
        shadow = pygame.Surface(C.PLAYER_SHADOW_SIZE, pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, C.PLAYER_SHADOW_ALPHA), shadow.get_rect())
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
            alpha = int(175 * (self.damage_flash_timer / C.PLAYER_DAMAGE_FLASH_TIME))
            flash.set_alpha(alpha)
            surface.blit(flash, draw_rect.topleft)

