import math
import random
import pygame
import settings as stn
from enemy import BaseEnemy


# =====================================================================
# Boss projectile — flies along an arbitrary velocity vector.
# Lives in the same group as EnemyLaser (update(dt) signature matches).
# =====================================================================
class BossBullet(pygame.sprite.Sprite):
    # Rotation cache shared by all bullets (they all use the same surface).
    _rot_cache = {}

    def __init__(self, pos, velocity, image_surface):
        super().__init__()
        vel = pygame.math.Vector2(velocity)
        if vel.length_squared() == 0:
            vel = pygame.math.Vector2(0, 1)
        self.velocity = vel

        # The bolt art points UP; rotate it to face the travel direction.
        angle = int(round(-math.degrees(math.atan2(vel.x, -vel.y)))) % 360
        image = BossBullet._rot_cache.get(angle)
        if image is None:
            image = pygame.transform.rotate(image_surface, angle)
            BossBullet._rot_cache[angle] = image
        self.image = image
        self.rect = self.image.get_rect(center=pos)

        # Float center so slow/diagonal motion stays smooth
        self.pos_x = float(self.rect.centerx)
        self.pos_y = float(self.rect.centery)

    def update(self, dt):
        self.pos_x += self.velocity.x * dt
        self.pos_y += self.velocity.y * dt
        self.rect.center = (int(self.pos_x), int(self.pos_y))

        screen = pygame.display.get_surface()
        if screen:
            sw, sh = screen.get_size()
            m = 60
            if (self.rect.right < -m or self.rect.left > sw + m
                    or self.rect.bottom < -m or self.rect.top > sh + m):
                self.kill()


# =====================================================================
# Base boss — entry glide, sine patrol, contact-damage cooldown.
# Reuses BaseEnemy: float positions, hit flash, health, POINTS scoring.
# =====================================================================
class BaseBoss(BaseEnemy):
    BOSS_NAME     = "BOSS"
    PATROL_FREQ   = 0.6    # rad/s of the horizontal sine sweep
    PATROL_MARGIN = 30     # px kept clear of screen edges
    BOB_AMPLITUDE = 10.0   # gentle vertical bob while fighting
    BOB_FREQ      = 1.2

    def __init__(self, pos, image_surface, bullet_surface):
        super().__init__(pos, image_surface)
        self.bullet_surface = bullet_surface
        self.phase = "entry"            # "entry" -> "fight"
        self.elapsed = 0.0
        self.contact_timer = 0.0        # ram-damage cooldown (read by main.py)
        self.fire_timer = stn.BOSS_FIRST_SHOT_DELAY
        _, sh = self._screen_size()
        self.target_y = sh * stn.BOSS_TARGET_Y_FRAC

    def behave(self, dt, player, enemy_laser_group):
        if self.contact_timer > 0:
            self.contact_timer -= dt

        # --- glide in from the top ---
        if self.phase == "entry":
            self.pos_y += stn.BOSS_ENTRY_SPEED * dt
            if self.pos_y >= self.target_y:
                self.pos_y = self.target_y
                self.phase = "fight"
            return

        # --- fight: sweep side to side across the top of the screen ---
        self.elapsed += dt
        sw, _ = self._screen_size()
        amplitude = max(0.0, (sw - self.rect.width) / 2 - self.PATROL_MARGIN)
        center_x = sw / 2 + math.sin(self.elapsed * self.PATROL_FREQ) * amplitude
        self.pos_x = center_x - self.rect.width / 2
        self.pos_y = self.target_y + math.sin(self.elapsed * self.BOB_FREQ) * self.BOB_AMPLITUDE

        # --- fire on cooldown (fire() returns the next cooldown) ---
        if player is not None and enemy_laser_group is not None:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                self.fire_timer = self.fire(player, enemy_laser_group)

    def fire(self, player, bullet_group):
        """Spawn bullets; return seconds until the next volley."""
        raise NotImplementedError

    def _aim_at_player(self, player, jitter_deg=0.0):
        direction = (pygame.math.Vector2(player.rect.center)
                     - pygame.math.Vector2(self.rect.midbottom))
        if direction.length_squared() == 0:
            direction = pygame.math.Vector2(0, 1)
        direction = direction.normalize()
        if jitter_deg > 0:
            direction = direction.rotate(random.uniform(-jitter_deg, jitter_deg))
        return direction


# =====================================================================
# Stage 1 — Vanguard: 2 shots/sec aimed AROUND the player's position
# =====================================================================
class MiniBossOne(BaseBoss):
    BOSS_NAME   = "VANGUARD"
    MAX_HEALTH  = stn.MINIBOSS1_HEALTH
    POINTS      = stn.POINTS_MINIBOSS1
    PATROL_FREQ = 0.7

    def fire(self, player, bullet_group):
        direction = self._aim_at_player(player, stn.MINIBOSS1_AIM_JITTER)
        bullet_group.add(BossBullet(
            self.rect.midbottom,
            direction * stn.BOSS_BULLET_SPEED,
            self.bullet_surface,
        ))
        return stn.BOSS_FIRE_COOLDOWN   # 0.5 s -> exactly 2 shots/second


# =====================================================================
# Stage 2 — Sentinel: 2 twin-shot volleys/sec, faster bullets, tighter aim
# =====================================================================
class MiniBossTwo(BaseBoss):
    BOSS_NAME   = "SENTINEL"
    MAX_HEALTH  = stn.MINIBOSS2_HEALTH
    POINTS      = stn.POINTS_MINIBOSS2
    PATROL_FREQ = 1.0

    def fire(self, player, bullet_group):
        base = self._aim_at_player(player, stn.MINIBOSS2_AIM_JITTER)
        half = stn.MINIBOSS2_PAIR_SPREAD / 2
        for offset in (-half, half):
            bullet_group.add(BossBullet(
                self.rect.midbottom,
                base.rotate(offset) * stn.MINIBOSS2_BULLET_SPEED,
                self.bullet_surface,
            ))
        return stn.BOSS_FIRE_COOLDOWN   # still 2 volleys/second


# =====================================================================
# Stage 3 — Overlord: raycasts a fan of bullets toward the player.
# Enrages below half health: wider fan, more rays, faster fire.
# =====================================================================
class FinalBoss(BaseBoss):
    BOSS_NAME     = "OVERLORD"
    MAX_HEALTH    = stn.FINALBOSS_HEALTH
    POINTS        = stn.POINTS_FINALBOSS
    PATROL_FREQ   = 0.45
    BOB_AMPLITUDE = 14.0

    def fire(self, player, bullet_group):
        enraged  = self.health <= self.MAX_HEALTH * stn.BOSS_ENRAGE_HP_FRAC
        count    = stn.BOSS_ENRAGE_FAN_COUNT if enraged else stn.BOSS_FAN_COUNT
        span     = stn.BOSS_ENRAGE_FAN_ANGLE if enraged else stn.BOSS_FAN_ANGLE
        cooldown = stn.BOSS_ENRAGE_COOLDOWN  if enraged else stn.BOSS_FAN_COOLDOWN
        speed    = stn.BOSS_FAN_SPEED * (stn.BOSS_ENRAGE_SPEED_MULT if enraged else 1.0)

        base = self._aim_at_player(player)
        step = span / (count - 1) if count > 1 else 0.0
        origin = self.rect.midbottom
        # Evenly spaced rays across the fan — like a raycast sweep
        for i in range(count):
            offset = -span / 2 + i * step
            bullet_group.add(BossBullet(
                origin, base.rotate(offset) * speed, self.bullet_surface
            ))
        return cooldown