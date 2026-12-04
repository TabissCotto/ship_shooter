import random
import pygame
import settings as stn
from player import Player
from projectile import Laser
from enemy import (
    StandardEnemy, ZigZagEnemy, FastEnemy, TankEnemy, ShooterEnemy,
)
from boss import BaseBoss, MiniBossOne, MiniBossTwo, FinalBoss
from background import Starfield

import sys, os
if getattr(sys, "frozen", False):         
    os.chdir(sys._MEIPASS)                 
else:                                      
    os.chdir(os.path.dirname(os.path.abspath(__file__)))


def load_scaled(path, scale):
    """Module-level helper — no `self` needed."""
    raw = pygame.image.load(path).convert_alpha()
    w = int(stn.ENEMY_SIZE[0] * scale)
    h = int(stn.ENEMY_SIZE[1] * scale)
    return pygame.transform.scale(raw, (w, h))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(
            (stn.SCREEN_WIDTH, stn.SCREEN_HEIGHT),
            pygame.FULLSCREEN | pygame.SCALED
        )
        pygame.display.set_caption(stn.CAPTION)
        self.clock = pygame.time.Clock()
        self.is_running = True

        # Starfield
        self.starfield = Starfield(
            self.screen.get_width(),
            self.screen.get_height(),
            stn.STAR_COUNT,
        )

        # Fonts
        self.font = pygame.font.Font(stn.PATH_FONT or None, stn.UI_FONT_SIZE)
        self.font_big = pygame.font.Font(stn.PATH_FONT or None, stn.UI_FONT_SIZE_BIG)

        # --- Enemy registry (class, surface) — weights are now per-stage ---
        self.enemy_defs = [
            (StandardEnemy, load_scaled(stn.ENEMY_TEXTURES[0], 1.0)),
            (ZigZagEnemy,   load_scaled(stn.ENEMY_TEXTURES[1], 1.0)),
            (FastEnemy,     load_scaled(stn.ENEMY_TEXTURES[2], stn.FAST_SIZE_SCALE)),
            (TankEnemy,     load_scaled(stn.ENEMY_TEXTURES[3], stn.TANK_SIZE_SCALE)),
            (ShooterEnemy,  load_scaled(stn.ENEMY_TEXTURES[4], 1.0)),
        ]
        self._enemy_classes  = [d[0] for d in self.enemy_defs]
        self._enemy_surfaces = [d[1] for d in self.enemy_defs]

        # --- Boss registry: one boss per stage, same art at growing scales.
        # Rotated 180° so the ship faces DOWN toward the player.
        self.boss_defs = [
            (MiniBossOne, pygame.transform.rotate(
                load_scaled(stn.PATH_BOSS_IMG, stn.MINIBOSS1_SCALE), 180)),
            (MiniBossTwo, pygame.transform.rotate(
                load_scaled(stn.PATH_BOSS_IMG, stn.MINIBOSS2_SCALE), 180)),
            (FinalBoss,   pygame.transform.rotate(
                load_scaled(stn.PATH_BOSS_IMG, stn.FINALBOSS_SCALE), 180)),
        ]
        raw_bullet = pygame.image.load(stn.PATH_BOSS_BULLET_IMG).convert_alpha()
        self.boss_bullet_surface = pygame.transform.scale(raw_bullet, stn.BOSS_BULLET_SIZE)

        # Custom event for spawning
        self.SPAWN_ENEMY = pygame.USEREVENT + 1
        self.reset_game()

    # ------------------------------------------------------------------
    # Setup / Reset
    # ------------------------------------------------------------------
    def reset_game(self):
        """(Re)initialize a fresh round."""
        start_pos = (self.screen.get_width() // 2, self.screen.get_height() - 60)
        self.player_sprite = Player(start_pos)
        self.player_group = pygame.sprite.GroupSingle(self.player_sprite)
        self.laser_group = pygame.sprite.Group()
        self.enemy_laser_group = pygame.sprite.Group()   # also holds boss bullets
        self.enemy_group = pygame.sprite.Group()
        self.score = 0
        self.paused = False
        self.game_over = False
        self.victory = False

        # --- Stage state machine ---
        # "intro" -> "waves" -> "boss_warning" -> "boss" -> "cleared" -> next/victory
        self.stage = 1
        self.stage_kills = 0
        self.stage_state = "intro"
        self.state_timer = stn.STAGE_INTRO_TIME
        self.boss_sprite = None

        # --- Announcement banner ---
        self.banner_text = ""
        self.banner_color = stn.COLOR_UI_TEXT
        self.banner_timer = 0.0
        self._show_banner("STAGE 1", stn.COLOR_UI_ACCENT, stn.STAGE_INTRO_TIME)

        # Spawning stays OFF until the intro banner finishes
        pygame.time.set_timer(self.SPAWN_ENEMY, 0)

    def _show_banner(self, text, color, duration):
        self.banner_text = text
        self.banner_color = color
        self.banner_timer = duration

    # ------------------------------------------------------------------
    # Stage progression
    # ------------------------------------------------------------------
    def update_stage(self, dt):
        if self.banner_timer > 0:
            self.banner_timer -= dt

        if self.stage_state == "intro":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.stage_state = "waves"
                pygame.time.set_timer(
                    self.SPAWN_ENEMY, stn.STAGE_SPAWN_RATES[self.stage - 1]
                )

        elif self.stage_state == "boss_warning":
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._spawn_boss()
                self.stage_state = "boss"

        elif self.stage_state == "cleared":
            self.state_timer -= dt
            if self.state_timer <= 0:
                if self.stage >= stn.STAGE_COUNT:
                    self.victory = True
                    pygame.time.set_timer(self.SPAWN_ENEMY, 0)
                else:
                    self.stage += 1
                    self.stage_kills = 0
                    self.stage_state = "intro"
                    self.state_timer = stn.STAGE_INTRO_TIME
                    self._show_banner(
                        f"STAGE {self.stage}", stn.COLOR_UI_ACCENT, stn.STAGE_INTRO_TIME
                    )

    def _begin_boss_warning(self):
        pygame.time.set_timer(self.SPAWN_ENEMY, 0)   # stop regular waves
        self.stage_state = "boss_warning"
        self.state_timer = stn.BOSS_WARNING_TIME
        boss_name = self.boss_defs[self.stage - 1][0].BOSS_NAME
        self._show_banner(f"WARNING — {boss_name}", stn.COLOR_UI_BAD, stn.BOSS_WARNING_TIME)

    def _spawn_boss(self):
        cls, surf = self.boss_defs[self.stage - 1]
        pos = (self.screen.get_width() // 2, -surf.get_height() // 2)
        self.boss_sprite = cls(pos, surf, self.boss_bullet_surface)
        self.enemy_group.add(self.boss_sprite)

    def _on_boss_defeated(self):
        self.boss_sprite = None
        self.enemy_laser_group.empty()   # clear incoming fire as a reward
        self.enemy_group.empty()         # wipe any leftover trash mobs
        self.stage_state = "cleared"
        self.state_timer = stn.STAGE_CLEAR_TIME
        if self.stage >= stn.STAGE_COUNT:
            self._show_banner("FINAL BOSS DESTROYED!", stn.COLOR_UI_ACCENT, stn.STAGE_CLEAR_TIME)
        else:
            self._show_banner(f"STAGE {self.stage} CLEAR", stn.COLOR_UI_ACCENT, stn.STAGE_CLEAR_TIME)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.is_running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == stn.EXIT_KEY:
                    self.is_running = False
                if event.key == stn.PAUSE_KEY and not self.game_over and not self.victory:
                    self.paused = not self.paused
                if (self.game_over or self.victory) and event.key in stn.RESTART_KEYS:
                    self.reset_game()
            elif event.type == self.SPAWN_ENEMY:
                if (not self.paused and not self.game_over and not self.victory
                        and self.stage_state == "waves"):
                    self.spawn_enemy()

    def spawn_enemy(self):
        cls, surf = random.choices(
            list(zip(self._enemy_classes, self._enemy_surfaces)),
            weights=stn.STAGE_WEIGHTS[self.stage - 1],
            k=1,
        )[0]
        # Leave some margin so big tanks don't clip off the edges at spawn
        half_w = surf.get_width() // 2 + 5
        random_x = random.randint(half_w, self.screen.get_width() - half_w)
        spawn_pos = (random_x, -surf.get_height())
        enemy = cls(spawn_pos, surf)
        enemy.speed *= stn.STAGE_SPEED_MULTS[self.stage - 1]   # stage difficulty
        self.enemy_group.add(enemy)

    # ------------------------------------------------------------------
    # Collisions
    # ------------------------------------------------------------------
    def check_collisions(self):
        # --- Player laser vs enemies / bosses ---------------------------
        hits = pygame.sprite.groupcollide(
            self.laser_group, self.enemy_group, True, False
        )
        for _laser, enemies_hit in hits.items():
            for enemy in enemies_hit:
                if not enemy.alive():      # already destroyed this frame
                    continue               # (prevents double score / double triggers)
                if enemy.hit(1):
                    self.score += enemy.POINTS
                    enemy.kill()
                    if enemy is self.boss_sprite:
                        self._on_boss_defeated()
                    elif self.stage_state == "waves":
                        self.stage_kills += 1
                        if self.stage_kills >= stn.STAGE_KILL_QUOTAS[self.stage - 1]:
                            self._begin_boss_warning()

        # --- Enemy / boss lasers vs player ------------------------------
        if self.player_group.sprite:
            player_laser_hits = pygame.sprite.spritecollide(
                self.player_group.sprite, self.enemy_laser_group, True
            )
            if player_laser_hits:
                self._damage_player(len(player_laser_hits))

        # --- Enemy body vs player (bosses survive ramming) --------------
        if self.player_group.sprite:
            ram_hits = pygame.sprite.spritecollide(
                self.player_group.sprite, self.enemy_group, False
            )
            damage = 0
            for enemy in ram_hits:
                if isinstance(enemy, BaseBoss):
                    # Boss takes no ram damage; player takes 1 hp per cooldown tick
                    if enemy.contact_timer <= 0:
                        enemy.contact_timer = stn.BOSS_CONTACT_COOLDOWN
                        damage += 1
                else:
                    enemy.kill()
                    damage += 1
            if damage:
                self._damage_player(damage)

    def _damage_player(self, amount):
        dead = self.player_group.sprite.take_damage(amount)
        if dead:
            self.game_over = True
            self.paused = False
            self.player_group.empty()

    # ------------------------------------------------------------------
    # Update
    # ------------------------------------------------------------------
    def update(self, dt):
        if self.paused or self.game_over or self.victory:
            return
        self.update_stage(dt)
        self.starfield.update(dt)
        if self.player_group.sprite:
            shot_fired = self.player_group.sprite.update(dt)
            if shot_fired:
                laser_pos = self.player_group.sprite.rect.midtop
                self.laser_group.add(Laser(laser_pos))
        player = self.player_group.sprite
        self.laser_group.update(dt)
        self.enemy_group.update(dt, player, self.enemy_laser_group)
        self.enemy_laser_group.update(dt)   # updates EnemyLaser AND BossBullet
        self.check_collisions()

    # ------------------------------------------------------------------
    # Draw
    # ------------------------------------------------------------------
    def draw_ui(self):
        sw = self.screen.get_width()

        # Score (top-left)
        score_surf = self.font.render(f"Score: {self.score}", True, stn.COLOR_UI_TEXT)
        self.screen.blit(score_surf, (stn.UI_PADDING, stn.UI_PADDING))

        # Stage indicator (top-center)
        stage_surf = self.font.render(
            f"STAGE {self.stage}/{stn.STAGE_COUNT}", True, stn.COLOR_UI_TEXT
        )
        self.screen.blit(stage_surf, stage_surf.get_rect(midtop=(sw // 2, stn.UI_PADDING)))
        below_stage_y = stn.UI_PADDING + stage_surf.get_height() + 6

        if self.boss_sprite and self.boss_sprite.alive():
            # Boss name + health bar (top-center, under the stage label)
            boss = self.boss_sprite
            name_surf = self.font.render(boss.BOSS_NAME, True, stn.COLOR_UI_BAD)
            self.screen.blit(name_surf, name_surf.get_rect(midtop=(sw // 2, below_stage_y)))
            bar_w, bar_h = int(sw * 0.46), 14
            bar_x = (sw - bar_w) // 2
            bar_y = below_stage_y + name_surf.get_height() + 4
            pygame.draw.rect(self.screen, (40, 40, 50),
                             (bar_x, bar_y, bar_w, bar_h), border_radius=6)
            frac = max(0.0, boss.health / boss.MAX_HEALTH)
            fill_w = int(bar_w * frac)
            if fill_w > 0:
                pygame.draw.rect(self.screen, stn.COLOR_UI_BAD,
                                 (bar_x, bar_y, fill_w, bar_h), border_radius=6)
            pygame.draw.rect(self.screen, stn.COLOR_UI_TEXT,
                             (bar_x, bar_y, bar_w, bar_h), 2, border_radius=6)
        elif self.stage_state == "waves":
            # Kill progress toward the boss
            quota = stn.STAGE_KILL_QUOTAS[self.stage - 1]
            prog_surf = self.font.render(
                f"{self.stage_kills}/{quota}", True, (140, 140, 150)
            )
            self.screen.blit(prog_surf, prog_surf.get_rect(midtop=(sw // 2, below_stage_y)))

        # Health (top-right)
        if self.player_group.sprite:
            hp = self.player_group.sprite.health
            max_hp = self.player_group.sprite.max_health
        else:
            hp, max_hp = 0, stn.PLAYER_MAX_HEALTH
        heart_size = 22
        gap = 6
        for i in range(max_hp):
            color = stn.COLOR_UI_BAD if i < hp else (70, 70, 80)
            rect = pygame.Rect(
                sw - stn.UI_PADDING - (max_hp - i) * (heart_size + gap),
                stn.UI_PADDING,
                heart_size, heart_size
            )
            pygame.draw.rect(self.screen, color, rect, border_radius=5)
            pygame.draw.rect(self.screen, stn.COLOR_UI_TEXT, rect, 2, border_radius=5)

        # Optional hint
        hint = self.font.render("Auto-fire | Tab: Pause", True, (140, 140, 150))
        self.screen.blit(
            hint,
            (stn.UI_PADDING, self.screen.get_height() - stn.UI_PADDING - hint.get_height())
        )

    def draw_banner(self):
        if self.banner_timer <= 0 or not self.banner_text:
            return
        surf = self.font_big.render(self.banner_text, True, self.banner_color)
        fade = 0.4
        if self.banner_timer < fade:
            surf.set_alpha(int(255 * self.banner_timer / fade))
        rect = surf.get_rect(center=(
            self.screen.get_width() // 2,
            int(self.screen.get_height() * 0.35)
        ))
        self.screen.blit(surf, rect)

    def draw_overlay(self, title, subtitle, color):
        overlay = pygame.Surface(self.screen.get_size(), pygame.SRCALPHA)
        overlay.fill(stn.COLOR_OVERLAY)
        self.screen.blit(overlay, (0, 0))
        title_surf = self.font_big.render(title, True, color)
        sub_surf = self.font.render(subtitle, True, stn.COLOR_UI_TEXT)
        cx = self.screen.get_width() // 2
        cy = self.screen.get_height() // 2
        self.screen.blit(title_surf, title_surf.get_rect(center=(cx, cy - 40)))
        self.screen.blit(sub_surf, sub_surf.get_rect(center=(cx, cy + 40)))

    def draw(self):
        self.screen.fill(stn.COLOR_BG)
        self.starfield.draw(self.screen)
        self.player_group.draw(self.screen)
        self.laser_group.draw(self.screen)
        self.enemy_group.draw(self.screen)
        self.enemy_laser_group.draw(self.screen)
        self.draw_ui()
        self.draw_banner()
        if self.paused and not self.game_over and not self.victory:
            self.draw_overlay("PAUSED", "Press Tab to resume", stn.COLOR_UI_ACCENT)
        if self.game_over:
            self.draw_overlay(
                "GAME OVER",
                f"Score: {self.score}   |   Press R or Enter to restart",
                stn.COLOR_UI_BAD
            )
        if self.victory:
            self.draw_overlay(
                "YOU WIN!",
                f"Final Score: {self.score}   |   Press R or Enter to restart",
                stn.COLOR_UI_ACCENT
            )
        pygame.display.flip()

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        while self.is_running:
            dt = self.clock.tick(stn.FPS) / 1000.0
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = Game()
    game.run()