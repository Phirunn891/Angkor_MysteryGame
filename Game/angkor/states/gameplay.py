"""
angkor/states/gameplay.py
Gameplay game state (levels 1-6).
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

from angkor.entities.player      import Player
from angkor.entities.farm_item   import FarmItem
from angkor.entities.minion      import ElephantMinion
from angkor.entities.boss_level1 import BossLevel1, SubBossLevel1
from angkor.entities.boss_erawan import BossElephantErawan
from angkor.entities.boss_level2 import BossLevel2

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
        self.walk_sheet = load_image_safe(C.PLAYER_WALK_SPRITE_FILE, fallback_size=C.PLAYER_SIZE, fallback_color=(200, 180, 160))
        self.skill_sheet = load_image_safe(C.PLAYER_SKILL_SPRITE_FILE, fallback_size=C.PLAYER_SIZE, fallback_color=(200, 100, 100))
        self.basic_attack_sheet = load_image_safe(C.PLAYER_BASIC_ATTACK_SPRITE_FILE, fallback_size=C.PLAYER_SIZE, fallback_color=(200, 100, 100))
        self.minion_walk_sheet = load_image_safe(C.MINION_ELEPHANT_SPRITE_FILE, fallback_size=C.MINION_SIZE, fallback_color=(70, 70, 70))
        self.minion_ability_sheet = load_image_safe(C.MINION_ELEPHANT_ABILITY_FILE, fallback_size=C.MINION_SIZE, fallback_color=(90, 70, 110))
        self.boss_level1_sheet = load_image_safe(C.BOSS_LEVEL1_SPRITE_FILE, fallback_size=C.BOSS_LEVEL1_SIZE, fallback_color=(110, 35, 35))
        self.sub_boss_level1_sheet = load_image_safe(C.SUB_BOSS_LEVEL1_SPRITE_FILE, fallback_size=C.SUB_BOSS_LEVEL1_SIZE, fallback_color=(95, 78, 58))
        self.sub_boss_level1_attack_sheet = load_image_safe(C.SUB_BOSS_LEVEL1_ATTACK_FILE, fallback_size=C.SUB_BOSS_LEVEL1_SIZE, fallback_color=(120, 70, 70))
        self.sub_boss_level1_ability_sheet = load_image_safe(C.SUB_BOSS_LEVEL1_ABILITY_FILE, fallback_size=C.SUB_BOSS_LEVEL1_SIZE, fallback_color=(110, 70, 130))
        self.erawan_sheet = load_image_safe(C.ERAWAN_BOSS_SPRITE_FILE, fallback_size=C.ERAWAN_BOSS_SIZE, fallback_color=(100, 100, 100))
        self.erawan_attack_sheet = load_image_safe(C.ERAWAN_BOSS_ATTACK_FILE, fallback_size=C.ERAWAN_BOSS_SIZE, fallback_color=(120, 100, 100))
        # Load Erawan dead images safely (Left and Right)
        left_dead_path = os.path.join(C.ASSET_DIR, C.ERAWAN_BOSS_DEAD_LEFT_FILE)
        if os.path.exists(left_dead_path):
            self.erawan_dead_left_img = load_image_safe(C.ERAWAN_BOSS_DEAD_LEFT_FILE, fallback_size=C.ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
        else:
            # Fallback to the legacy Elephant Boss Dead.png if Left Dead is not present yet
            self.erawan_dead_left_img = load_image_safe("Elephant Boss Dead.png", fallback_size=C.ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
            
        right_dead_path = os.path.join(C.ASSET_DIR, C.ERAWAN_BOSS_DEAD_RIGHT_FILE)
        if os.path.exists(right_dead_path):
            self.erawan_dead_right_img = load_image_safe(C.ERAWAN_BOSS_DEAD_RIGHT_FILE, fallback_size=C.ERAWAN_BOSS_SIZE, fallback_color=(80, 80, 80))
        else:
            # Fallback to horizontal flip of the left dead image
            self.erawan_dead_right_img = pygame.transform.flip(self.erawan_dead_left_img, True, False)
        self.erawan_tusk_img = load_image_safe(C.ERAWAN_TUSK_FILE, fallback_size=(C.ITEM_SIZE, C.ITEM_SIZE), fallback_color=(255, 255, 255))
        if self.erawan_tusk_img.get_size() != (C.ITEM_SIZE, C.ITEM_SIZE):
            self.erawan_tusk_img = pygame.transform.smoothscale(self.erawan_tusk_img, (C.ITEM_SIZE, C.ITEM_SIZE))


        self.boss2_sheet = load_image_safe(C.BOSS_LEVEL2_SPRITE_FILE, fallback_size=C.BOSS_LEVEL2_SIZE, fallback_color=(80, 20, 100))
        self.boss2_basic_atk_left_sheet = load_image_safe(C.BOSS_LEVEL2_BASIC_ATTACK_LEFT_FILE, fallback_size=(1536, 1024), fallback_color=(100, 20, 80))
        self.boss2_basic_atk_right_sheet = load_image_safe(C.BOSS_LEVEL2_BASIC_ATTACK_RIGHT_FILE, fallback_size=(1536, 1024), fallback_color=(100, 20, 80))
        self.boss2_skill_atk_sheet = load_image_safe(C.BOSS_LEVEL2_SKILL_ATTACK_FILE, fallback_size=(1536, 1024), fallback_color=(80, 50, 100))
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

    def trigger_level_complete(self, timer=C.LEVEL_COMPLETE_DISPLAY_TIME):
        self.level_complete = True
        self.level_complete_timer = timer
        self._update_level_bgm()

    def _create_player(self):
        start_area = self.walkable_rects[0]
        start_pos = (start_area.centerx - C.PLAYER_SIZE[0] // 2, start_area.centery - C.PLAYER_SIZE[1] // 2)
        return Player(
            start_pos,
            speed=C.PLAYER_SPEED,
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
        self.background = self._load_background(C.BACKGROUND1_FILE)
        self.walkable_rects = [
            pygame.Rect(240, 140, 800, 380),
            pygame.Rect(470, 520, 340, 160),
        ]
        self.player = self._create_player()
        self._update_level_bgm()

    def _load_background(self, filename):
        background = load_image_safe(filename, fallback_size=(C.WIDTH, C.HEIGHT), fallback_color=(40, 80, 40))
        if background.get_size() != (C.WIDTH, C.HEIGHT):
            background = pygame.transform.smoothscale(background, (C.WIDTH, C.HEIGHT))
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
            self.background = self._load_background(C.BACKGROUND2_FILE)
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
            self.background = self._load_background(C.BACKGROUND3_FILE)
            self.walkable_rects = [self.level3_bridge_rect]
            self.bridge_only = True
            self.farm_items = []
            self.pickup_messages = []
            self.player.set_position(*self.level3_start_pos)
            self.player.direction_index = 2
            self.player.image = self.player.walk_frames[self.player.direction_index * C.PLAYER_WALK_COLS]
            self._spawn_level3_minions()
            self._update_level_bgm()

    def _check_transition_to_level4(self):
        if self.level3_exit_rect.colliderect(self.player.collision_rect):
            self.level = 4
            self.background = self._load_background(C.BACKGROUND4_FILE)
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
            self.player.image = self.player.walk_frames[self.player.direction_index * C.PLAYER_WALK_COLS]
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
                max_hp=C.LEVEL3_MINION_MAX_HP,
                speed=C.LEVEL3_MINION_SPEED,
                touch_damage=C.LEVEL3_MINION_TOUCH_DAMAGE,
                ability_damage=C.LEVEL3_MINION_ABILITY_DAMAGE,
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
        self.player.image = self.player.walk_frames[self.player.direction_index * C.PLAYER_WALK_COLS]
        self.boss_level1 = BossLevel1((870, 250), self.boss_level1_sheet)
        self.sub_boss_level1 = None
        self.level4_intro_timer = 2.0

    def _check_transition_to_level5(self):
        self.level4_exit_rect = pygame.Rect(1050, 480, 200, 200)
        if self.level4_exit_rect.colliderect(self.player.collision_rect):
            self.level = 5
            self.background = self._load_background(C.BACKGROUND5_FILE)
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
            self.background = self._load_background(C.BACKGROUND6_FILE)
            self.walkable_rects = [
                pygame.Rect(0, 290, 240, 140),     # Bridge temple on the left
                pygame.Rect(180, 120, 880, 480),   # Main stage
            ]
            self.level6_start_pos = (20, 280)      # Spawn player on the left bridge
            self.player.set_position(*self.level6_start_pos)
            self.player.set_render_scale(1.35)
            self.player.direction_index = 2        # Face right towards the stage
            self.player.image = self.player.walk_frames[self.player.direction_index * C.PLAYER_WALK_COLS]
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
            damage = max(damage, C.PLAYER_SKILL_DAMAGE + max(0, self.player.damage - C.PLAYER_BASE_DAMAGE))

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
        for key, skill_info in C.SKILLS.items():
            remaining = self.player.skill_cooldowns.get(key, 0.0)
            if remaining > 0.0:
                skill_parts.append(f"{skill_info['key_label']}:{remaining:.1f}s")
            else:
                skill_parts.append(f"{skill_info['key_label']}:Ready")
        skill_text = "Skills " + "  ".join(skill_parts)
        skill_surf = self.font_ui.render(skill_text, True, (255, 200, 100))
        self.screen.blit(skill_surf, (C.WIDTH - skill_surf.get_width() - 10, C.HEIGHT - 30))
        
        # Display active skill name if performing
        if self.player.skill_in_progress and self.player.current_skill:
            skill_name = self.player.current_skill["name"]
            skill_display = self.font_ui.render(f"Using: {skill_name}", True, (255, 150, 150))
            self.screen.blit(skill_display, (C.WIDTH // 2 - 80, 20))

        if self.level_complete:
            complete_text = f"Complete Level {max(1, self.level - 1)}"
            if self.level == 4 and self.level4_finished:
                complete_text = "Complete Boss Level 1"
            if getattr(self, "level5_finished", False):
                complete_text = "Complete Boss Elephant Erawan!"
            complete_surf = pygame.font.SysFont("arial", 54, bold=True).render(complete_text, True, (255, 240, 160))
            complete_shadow = pygame.font.SysFont("arial", 54, bold=True).render(complete_text, True, (30, 20, 10))
            complete_rect = complete_surf.get_rect(center=(C.WIDTH // 2, C.HEIGHT // 2))
            self.screen.blit(complete_shadow, (complete_rect.x + 3, complete_rect.y + 3))
            self.screen.blit(complete_surf, complete_rect.topleft)

        if self.game_over:
            overlay = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 145))
            self.screen.blit(overlay, (0, 0))

            game_over_surf = pygame.font.SysFont("arial", 64, bold=True).render("Game Over", True, (255, 85, 75))
            game_over_shadow = pygame.font.SysFont("arial", 64, bold=True).render("Game Over", True, (25, 0, 0))
            game_over_rect = game_over_surf.get_rect(center=(C.WIDTH // 2, C.HEIGHT // 2 - 28))
            self.screen.blit(game_over_shadow, (game_over_rect.x + 4, game_over_rect.y + 4))
            self.screen.blit(game_over_surf, game_over_rect.topleft)

            restart_surf = self.font_ui.render("Press ENTER to return to Background Level 1", True, (255, 235, 190))
            restart_rect = restart_surf.get_rect(center=(C.WIDTH // 2, C.HEIGHT // 2 + 44))
            self.screen.blit(restart_surf, restart_rect.topleft)

# ---------------------------
# Entrypoint: Main Game Loop
# ---------------------------
