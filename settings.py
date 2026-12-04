import pygame


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600

CAPTION = "Arcade Ship Shooter"

FPS = 60

COLOR_BG = (15, 15, 25)  

TOGGLE_FULLSCREEN_KEY = pygame.K_F11
EXIT_KEY = pygame.K_ESCAPE

#-----------------------------------------------------PLAYER
PLAYER_SPEED = 500.0  
PLAYER_SIZE = (50, 40) 
COLOR_PLAYER = (50, 200, 255) 
PLAYER_ACCEL_DELAY = 0.20
PLAYER_ACCEL_INTERVAL = 0.075
PLAYER_ACCEL_FACTOR = 0.03  

#-----------------------------------------------------PROJECTILE

LASER_SPEED = 600.0  
LASER_SIZE = (6, 18)   
COLOR_LASER = (255, 220, 50)  

#-----------------------------------------------------ENEMY

ENEMY_SPEED = 200.0   
ENEMY_SIZE = (40, 30)  
COLOR_ENEMY = (255, 70, 70)  
ENEMY_SPAWN_RATE = 1000  

#-----------------------------------------------------ASSET PATHS

PATH_PLAYER_IMG = "assets/player.png"
PATH_LASER_IMG = "assets/laser.png"

ENEMY_TEXTURES = [
    "assets/enemy1.png",
    "assets/enemy2.png",
    "assets/enemy3.png",
    "assets/enemy4.png",
    "assets/enemy5.png",
]

#-----------------------------------------------------UI
UI_FONT_SIZE = 28
UI_FONT_SIZE_BIG = 72
UI_PADDING = 15
COLOR_UI_TEXT = (240, 240, 240)
COLOR_UI_ACCENT = (255, 220, 50)
COLOR_UI_BAD = (255, 70, 70)
COLOR_OVERLAY = (0, 0, 0, 160)

#-----------------------------------------------------GAMEPLAY
PLAYER_MAX_HEALTH = 3

PAUSE_KEY = pygame.K_TAB
RESTART_KEYS = (pygame.K_r, pygame.K_RETURN)

#-----------------------------------------------------FONTS
PATH_FONT = "assets/fonts/Flottflott.ttf"  

#-----------------------------------------------------BACKGROUND
STAR_COUNT = 150

#-----------------------------------------------------ENEMY BEHAVIOR

# ZigZag
ZIGZAG_FREQUENCY = 4.0
ZIGZAG_AMPLITUDE = 80.0
ZIGZAG_SPEED_MULT = 0.9

# Fast
FAST_SIZE_SCALE   = 0.8
FAST_SPEED_MULT   = 1.75

# Tank
TANK_SIZE_SCALE   = 1.3
TANK_SPEED_MULT   = 0.5
TANK_MAX_HEALTH   = 4
TANK_HIT_FLASH    = 0.10   # seconds of white flash per hit

# Shooter
SHOOTER_SPEED_MULT    = 0.8
SHOOTER_MAX_HEALTH    = 2
SHOOTER_TARGET_Y_FRAC = 0.22   # descends to 22% of screen height
SHOOTER_HOVER_SPEED   = 120.0  # horizontal patrol speed
SHOOTER_FIRE_COOLDOWN = 1.6    # seconds between shots
SHOOTER_HIT_FLASH     = 0.10

#-----------------------------------------------------ENEMY LASER
ENEMY_LASER_SPEED = 420.0
ENEMY_LASER_SIZE  = (24, 24)                 # square, so rotation looks right
ENEMY_LASER_SPIN  = 720.0                    # degrees per second (2 full turns/sec)
PATH_ENEMY_LASER_IMG = "assets/enemy_laser.png"   # <-- your shuriken

# Points per enemy 
POINTS_STANDARD = 100
POINTS_ZIGZAG   = 150
POINTS_FAST     = 200
POINTS_TANK     = 400
POINTS_SHOOTER  = 300


# Stages & Bosses

# --- New assets: point these at the two new images -------------------
PATH_BOSS_IMG        = "assets/boss.png"          # big blue ship
PATH_BOSS_BULLET_IMG = "assets/boss_bullet.png"   # blue bolt
BOSS_BULLET_SIZE     = (16, 42)

# --- Stage flow ------------------------------------------------------
STAGE_COUNT       = 3
STAGE_KILL_QUOTAS = (15, 22, 30)        # laser-kills needed to summon each boss
STAGE_SPAWN_RATES = (1000, 800, 650)    # ms between enemy spawns, per stage
STAGE_SPEED_MULTS = (1.00, 1.15, 1.30)  # enemy speed scaling per stage
STAGE_WEIGHTS     = (                   # spawn weights per stage (harder mix later)
    (50, 20, 15,  8,  7),
    (38, 22, 18, 12, 10),
    (28, 22, 20, 16, 14),
)
STAGE_INTRO_TIME  = 2.0   # "STAGE N" banner before waves start
BOSS_WARNING_TIME = 2.2   # warning banner before the boss arrives
STAGE_CLEAR_TIME  = 2.5   # "STAGE CLEAR" banner before next stage

# --- Boss shared -----------------------------------------------------
BOSS_ENTRY_SPEED      = 130.0
BOSS_TARGET_Y_FRAC    = 0.09   # hover height (fraction of screen height)
BOSS_FIRST_SHOT_DELAY = 0.8
BOSS_CONTACT_COOLDOWN = 0.8    # min seconds between ram-damage ticks
MINIBOSS1_SCALE       = 2.0    # multiples of ENEMY_SIZE
MINIBOSS2_SCALE       = 2.4
FINALBOSS_SCALE       = 3.2

# --- Miniboss 1 (aimed shots) ----------------------------------------
MINIBOSS1_HEALTH     = 30
POINTS_MINIBOSS1     = 1500
MINIBOSS1_AIM_JITTER = 10.0    # degrees of spread "around" the player
BOSS_BULLET_SPEED    = 330.0
BOSS_FIRE_COOLDOWN   = 0.5     # 2 shots per second

# --- Miniboss 2 (twin aimed shots) -----------------------------------
MINIBOSS2_HEALTH       = 55
POINTS_MINIBOSS2       = 3000
MINIBOSS2_AIM_JITTER   = 5.0
MINIBOSS2_PAIR_SPREAD  = 6.0   # degrees between the twin shots
MINIBOSS2_BULLET_SPEED = 420.0

# --- Final boss (raycast fan) ----------------------------------------
FINALBOSS_HEALTH       = 90
POINTS_FINALBOSS       = 6000
BOSS_FAN_COUNT         = 9      # rays per fan
BOSS_FAN_ANGLE         = 110.0  # total fan width, degrees
BOSS_FAN_COOLDOWN      = 0.9
BOSS_FAN_SPEED         = 270.0
BOSS_ENRAGE_HP_FRAC    = 0.5    # enrage below this fraction of max HP
BOSS_ENRAGE_FAN_COUNT  = 12
BOSS_ENRAGE_FAN_ANGLE  = 150.0
BOSS_ENRAGE_COOLDOWN   = 0.6
BOSS_ENRAGE_SPEED_MULT = 1.2