import re

with open('angkor_mystery_phase1.py', 'r', encoding='utf-8') as f:
    content = f.read()

boss2_class = '''
class BossLevel2:
    """Boss Level 2 (Naga Demon King)."""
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
        self.using_skill = False
        self.dead = False
        self.hit_actions = set()
        
        self.walk_frames = self._load_walk_frames(walk_sheet)
        self.basic_attack_frames, self.skill_attack_frames = self._load_attack_frames(attack_sheet)
        
        self.image = self.walk_frames[self.direction_index][0]
        self.rect = self._get_image_rect()
        self.collision_rect = self._get_collision_rect()
        self.shadow = self._create_shadow_surface()

    def _load_walk_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            frame = pygame.Surface(BOSS_LEVEL2_SIZE, pygame.SRCALPHA)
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
                frames[direction].append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
        return frames

    def _load_attack_frames(self, sheet):
        if sheet is None or sheet.get_width() < 100:
            return self.walk_frames, self.walk_frames
            
        cols, rows = 14, 2
        cell_w = sheet.get_width() // cols
        cell_h = sheet.get_height() // rows
        
        basic_frames_original = []
        for col in range(cols):
            rect = pygame.Rect(col * cell_w, 0, cell_w, cell_h)
            rect.clamp_ip(sheet.get_rect())
            basic_frames_original.append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
            
        skill_frames_original = []
        for col in range(cols):
            rect = pygame.Rect(col * cell_w, cell_h, cell_w, cell_h)
            rect.clamp_ip(sheet.get_rect())
            skill_frames_original.append(extract_full_sprite_cell(sheet, rect, BOSS_LEVEL2_SIZE, bg_threshold=240))
            
        basic_frames = {}
        skill_frames = {}
        
        # Original faces LEFT
        for d in range(4):
            basic_frames[d] = []
            skill_frames[d] = []
            for i in range(cols):
                b_frame = basic_frames_original[i]
                s_frame = skill_frames_original[i]
                
                # Flip for RIGHT
                if d == 2:
                    b_frame = pygame.transform.flip(b_frame, True, False)
                    s_frame = pygame.transform.flip(s_frame, True, False)
                    
                basic_frames[d].append(b_frame)
                skill_frames[d].append(s_frame)
                
        return basic_frames, skill_frames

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
                
                if self.anim_frame == 7: # Deal damage halfway through the attack
                    if self.using_skill:
                        if distance <= 400.0: # Huge range for skill
                            player.take_damage(self.damage * 1.5)
                    else:
                        if distance <= 120.0:
                            player.take_damage(self.damage)
                            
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

# Find class BossLevel2 and replace it
class_start = content.find('class BossLevel2:')
class_end = content.find('\n# ---------------------------\n# Main Menu UI', class_start)

content = content[:class_start] + boss2_class + content[class_end:]

with open('angkor_mystery_phase1.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated angkor_mystery_phase1.py")
