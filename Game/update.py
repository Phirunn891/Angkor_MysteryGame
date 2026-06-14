import re

with open('angkor_mystery_phase1.py', 'r', encoding='utf-8') as f:
    content = f.read()

constants_insertion = '''
BOSS_LEVEL2_SIZE = (220, 220)
BOSS_LEVEL2_HITBOX_SIZE = (100, 80)
BOSS_LEVEL2_MAX_HP = 2000
BOSS_LEVEL2_SPEED = 140
BOSS_LEVEL2_DAMAGE = 80
BOSS_LEVEL2_SPRITE_FILE = "Boss level2.png"
BOSS_LEVEL2_ATTACK_FILE = "Boss level2 attack.png"
'''
content = content.replace('ERAWAN_BOSS_DEAD_FILE = "Elephant Boss Dead.png"', 'ERAWAN_BOSS_DEAD_FILE = "Elephant Boss Dead.png"' + constants_insertion)

boss2_class = '''
class BossLevel2:
    """Placeholder for the Level 6 Boss."""
    def __init__(self, pos, walk_sheet=None, attack_sheet=None):
        self.x, self.y = float(pos[0]), float(pos[1])
        self.max_hp = BOSS_LEVEL2_MAX_HP
        self.hp = self.max_hp
        self.speed = BOSS_LEVEL2_SPEED
        self.damage = BOSS_LEVEL2_DAMAGE
        self.direction_index = 0
        self.anim_timer = 0.0
        self.anim_frame = 0
        self.attack_cooldown = 0.0
        self.attacking = False
        self.dead = False
        self.hit_actions = set()
        
        self.walk_frames = self._load_walk_frames(walk_sheet)
        self.attack_frames = self._load_attack_frames(attack_sheet)
        
        self.image = self.walk_frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_walk_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
            frame.fill((80, 20, 100, 255))
            return {direction: [frame] for direction in range(4)}
        cols, rows = 4, 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = {}
        for direction in range(4):
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, direction * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
        return frames

    def _load_attack_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            return self.walk_frames
        cols, rows = 7, 4
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        frames = {}
        for direction in range(4):
            frames[direction] = []
            for col in range(cols):
                rect = pygame.Rect(col * cell_w, direction * cell_h, cell_w, cell_h)
                rect.clamp_ip(sheet.get_rect())
                frames[direction].append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
        return frames

    def update(self, dt, player, walkable_rects):
        if self.dead:
            return

        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        dx = player.collision_rect.centerx - self.collision_rect.centerx
        dy = player.collision_rect.centery - self.collision_rect.centery
        distance = max(1.0, math.hypot(dx, dy))

        if not self.attacking:
            self._update_direction(dx, dy)
            if distance > 100.0:
                self._move((dx / distance) * self.speed * dt, (dy / distance) * self.speed * dt, walkable_rects)
                
                self.anim_timer += dt
                if self.anim_timer >= 0.15:
                    self.anim_timer -= 0.15
                    self.anim_frame = (self.anim_frame + 1) % len(self.walk_frames[self.direction_index])
                self.image = self.walk_frames[self.direction_index][self.anim_frame]
            else:
                if self.attack_cooldown <= 0.0:
                    self.attacking = True
                    self.anim_frame = 0
                    self.anim_timer = 0.0
                else:
                    self.image = self.walk_frames[self.direction_index][0]
        else:
            self.anim_timer += dt
            if self.anim_timer >= 0.1:
                self.anim_timer -= 0.1
                self.anim_frame += 1
                if self.anim_frame == 3:
                    if distance <= 120.0:
                        player.take_damage(self.damage)
                if self.anim_frame >= len(self.attack_frames[self.direction_index]):
                    self.attacking = False
                    self.attack_cooldown = 1.5
                    self.anim_frame = 0
                else:
                    self.image = self.attack_frames[self.direction_index][self.anim_frame]

        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()

    def take_damage(self, amount, action_id):
        if self.dead or action_id in self.hit_actions:
            return False
        self.hit_actions.add(action_id)
        self.hp = max(0, self.hp - amount)
        if self.hp <= 0:
            self.dead = True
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
            self.direction_index = 1 if dx > 0 else 2
        else:
            self.direction_index = 0 if dy > 0 else 3

    def _get_collision_rect_at(self, x, y):
        frame_rect = pygame.Rect(int(x), int(y), *BOSS_LEVEL2_SIZE)
        hitbox = pygame.Rect(0, 0, *BOSS_LEVEL2_HITBOX_SIZE)
        hitbox.midbottom = (frame_rect.centerx, frame_rect.bottom - 8)
        return hitbox

    def _get_collision_rect(self):
        return self._get_collision_rect_at(self.x, self.y)

    def _get_image_rect(self):
        return pygame.Rect(int(self.x), int(self.y), *BOSS_LEVEL2_SIZE)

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
'''

content = content.replace('# ---------------------------\n# Main Menu UI\n# ---------------------------', boss2_class + '\n# ---------------------------\n# Main Menu UI\n# ---------------------------')

init_replacement = '''
        self.boss2_sheet = load_image_safe(BOSS_LEVEL2_SPRITE_FILE, fallback_size=BOSS_LEVEL2_SIZE, fallback_color=(80, 20, 100))
        self.boss2_attack_sheet = load_image_safe(BOSS_LEVEL2_ATTACK_FILE, fallback_size=BOSS_LEVEL2_SIZE, fallback_color=(100, 20, 80))
'''
content = content.replace('        self.reset_to_level1()', init_replacement + '        self.reset_to_level1()')

level6_update = '''
    def _update_level6(self, dt):
        if not self.level6_boss_spawned:
            self.level6_boss_spawned = True
            self.boss2 = BossLevel2((550, 200), self.boss2_sheet, self.boss2_attack_sheet)
            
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
                self.level_complete = True
                self.level_complete_timer = 3.0
'''
content = re.sub(r'    def _update_level6\(self, dt\):.*?def handle_keydown', level6_update + '\n    def handle_keydown', content, flags=re.DOTALL)

draw_replacement = '''
        if getattr(self, "erawan_boss", None) is not None:
            self.erawan_boss.draw(self.screen, self.font_ui)
        if getattr(self, "boss2", None) is not None:
            self.boss2.draw(self.screen, self.font_ui)
'''
content = content.replace('        if getattr(self, "erawan_boss", None) is not None:\n            self.erawan_boss.draw(self.screen, self.font_ui)', draw_replacement.strip('\n'))

with open('angkor_mystery_phase1.py', 'w', encoding='utf-8') as f:
    f.write(content)
