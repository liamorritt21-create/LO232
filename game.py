import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

WIDTH, HEIGHT = 1280, 720
FPS = 60
GRAVITY = 1800
GROUND_Y = HEIGHT - 120

ASSET_DIR = Path("assets")
BACKGROUND_PATH = ASSET_DIR / "background.png"
PLAYER_SHEET_PATH = ASSET_DIR / "player_sheet.png"
ZOMBIE_SHEET_PATH = ASSET_DIR / "zombie_sheet.png"
WEAPON_SHEET_PATH = ASSET_DIR / "weapon_sheet.png"


@dataclass
class Upgrade:
    name: str
    key: int
    cost: int
    level: int = 0


class SpriteSheet:
    def __init__(self, path: Path):
        self.image = pygame.image.load(path).convert_alpha()

    def extract_grid(self, cols: int, rows: int, alpha_from_bg: bool = True):
        frames = []
        w = self.image.get_width() // cols
        h = self.image.get_height() // rows
        bg = self.image.get_at((0, 0))

        for r in range(rows):
            for c in range(cols):
                rect = pygame.Rect(c * w, r * h, w, h)
                frame = pygame.Surface((w, h), pygame.SRCALPHA)
                frame.blit(self.image, (0, 0), rect)
                if alpha_from_bg:
                    frame = self._remove_background(frame, bg)
                frames.append(frame)
        return frames

    @staticmethod
    def _remove_background(frame: pygame.Surface, bg_color):
        # Remove flat backgrounds in sheets that lack alpha.
        out = pygame.Surface(frame.get_size(), pygame.SRCALPHA)
        tol = 16
        for y in range(frame.get_height()):
            for x in range(frame.get_width()):
                px = frame.get_at((x, y))
                if (
                    abs(px.r - bg_color.r) <= tol
                    and abs(px.g - bg_color.g) <= tol
                    and abs(px.b - bg_color.b) <= tol
                ):
                    out.set_at((x, y), (0, 0, 0, 0))
                else:
                    out.set_at((x, y), px)
        return out


def safe_load_background():
    if BACKGROUND_PATH.exists():
        return pygame.transform.smoothscale(pygame.image.load(BACKGROUND_PATH).convert(), (WIDTH, HEIGHT))
    surface = pygame.Surface((WIDTH, HEIGHT))
    surface.fill((18, 30, 38))
    for _ in range(130):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)
        color = random.choice([(35, 70, 80), (20, 40, 60), (44, 56, 66)])
        pygame.draw.circle(surface, color, (x, y), random.randint(6, 22))
    return surface


def load_frames(path: Path, cols: int, rows: int, limit: int):
    if not path.exists():
        return []
    frames = SpriteSheet(path).extract_grid(cols, rows, alpha_from_bg=True)
    cropped = []
    for frame in frames[:limit]:
        rect = frame.get_bounding_rect()
        if rect.width > 1 and rect.height > 1:
            frame = frame.subsurface(rect).copy()
        cropped.append(frame)
    return cropped


class Player:
    def __init__(self, frames):
        self.frames = frames
        self.idle = pygame.Surface((48, 72), pygame.SRCALPHA)
        pygame.draw.rect(self.idle, (220, 60, 45), self.idle.get_rect(), border_radius=12)
        self.pos = pygame.Vector2(200, GROUND_Y - 72)
        self.vel = pygame.Vector2(0, 0)
        self.speed = 320
        self.jump_strength = 700
        self.hp = 100
        self.max_hp = 100
        self.anim_t = 0
        self.facing = 1

    @property
    def rect(self):
        return pygame.Rect(self.pos.x, self.pos.y, 48, 72)

    def update(self, dt, keys):
        move = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            move -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            move += 1

        self.vel.x = move * self.speed
        if move != 0:
            self.facing = move

        self.vel.y += GRAVITY * dt
        self.pos += self.vel * dt

        if self.pos.y > GROUND_Y - 72:
            self.pos.y = GROUND_Y - 72
            self.vel.y = 0

        self.anim_t += dt * 10

    def jump(self):
        if abs(self.pos.y - (GROUND_Y - 72)) < 1:
            self.vel.y = -self.jump_strength

    def draw(self, screen):
        if self.frames:
            frame = self.frames[int(self.anim_t) % len(self.frames)]
            frame = pygame.transform.scale(frame, (64, 88))
        else:
            frame = self.idle
        if self.facing < 0:
            frame = pygame.transform.flip(frame, True, False)
        screen.blit(frame, (self.pos.x - 8, self.pos.y - 16))


class Zombie:
    def __init__(self, x, frames, hp_scale=1.0, speed_scale=1.0):
        self.pos = pygame.Vector2(x, GROUND_Y - 64)
        self.speed = random.uniform(80, 130) * speed_scale
        self.hp = int(40 * hp_scale)
        self.max_hp = self.hp
        self.damage = 8
        self.frames = frames
        self.anim_t = random.random() * 4

    @property
    def rect(self):
        return pygame.Rect(self.pos.x, self.pos.y, 52, 64)

    def update(self, dt, player_pos):
        direction = 1 if player_pos.x > self.pos.x else -1
        self.pos.x += direction * self.speed * dt
        self.anim_t += dt * 8

    def draw(self, screen):
        if self.frames:
            frame = self.frames[int(self.anim_t) % len(self.frames)]
            frame = pygame.transform.scale(frame, (60, 74))
        else:
            frame = pygame.Surface((52, 64), pygame.SRCALPHA)
            pygame.draw.rect(frame, (66, 182, 166), frame.get_rect(), border_radius=8)
        screen.blit(frame, self.pos)
        hp_ratio = max(0, self.hp / self.max_hp)
        pygame.draw.rect(screen, (50, 20, 20), (self.pos.x, self.pos.y - 10, 52, 6))
        pygame.draw.rect(screen, (220, 65, 65), (self.pos.x, self.pos.y - 10, 52 * hp_ratio, 6))


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Zombie Survival Platformer")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 24)

        self.bg = safe_load_background()
        self.player_frames = load_frames(PLAYER_SHEET_PATH, cols=11, rows=4, limit=22)
        self.zombie_frames = load_frames(ZOMBIE_SHEET_PATH, cols=10, rows=5, limit=20)

        self.player = Player(self.player_frames)
        self.zombies = []
        self.bullets = []

        self.round_num = 1
        self.spawn_timer = 0
        self.spawn_delay = 1.2

        self.damage = 22
        self.fire_delay = 0.22
        self.bullet_speed = 700
        self.cooldown = 0

        self.score = 0
        self.scrap = 0
        self.paused = False
        self.running = True

        self.upgrades = [
            Upgrade("Weapon Damage (+6)", pygame.K_1, 20),
            Upgrade("Move Speed (+30)", pygame.K_2, 18),
            Upgrade("Max Health (+20)", pygame.K_3, 25),
            Upgrade("Fire Rate (+12%)", pygame.K_4, 30),
        ]

        self.close_btn = pygame.Rect(WIDTH // 2 + 210, 190, 40, 40)

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            self.handle_events()
            if not self.paused:
                self.update(dt)
            self.draw()
        pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    self.paused = not self.paused
                if not self.paused and event.key in (pygame.K_w, pygame.K_SPACE, pygame.K_UP):
                    self.player.jump()
                if self.paused and event.key == pygame.K_x:
                    self.paused = False
                if self.paused:
                    self.buy_upgrade(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and self.paused:
                if self.close_btn.collidepoint(event.pos):
                    self.paused = False

    def buy_upgrade(self, key):
        for up in self.upgrades:
            if key == up.key and self.scrap >= up.cost:
                self.scrap -= up.cost
                up.level += 1
                up.cost = int(up.cost * 1.45)
                if up.key == pygame.K_1:
                    self.damage += 6
                elif up.key == pygame.K_2:
                    self.player.speed += 30
                elif up.key == pygame.K_3:
                    self.player.max_hp += 20
                    self.player.hp = min(self.player.max_hp, self.player.hp + 20)
                elif up.key == pygame.K_4:
                    self.fire_delay *= 0.88

    def update(self, dt):
        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)

        if self.cooldown > 0:
            self.cooldown -= dt

        if (keys[pygame.K_f] or pygame.mouse.get_pressed()[0]) and self.cooldown <= 0:
            self.shoot()
            self.cooldown = self.fire_delay

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_zombie()
            self.spawn_delay = max(0.32, self.spawn_delay * 0.995)
            self.spawn_timer = self.spawn_delay

        for z in self.zombies:
            z.update(dt, self.player.pos)
            if z.rect.colliderect(self.player.rect):
                self.player.hp -= z.damage * dt

        for b in self.bullets:
            b[0].x += b[1] * self.bullet_speed * dt

        self.resolve_collisions()
        self.cleanup_entities()

        self.round_num = 1 + self.score // 120
        if self.player.hp <= 0:
            self.running = False

    def shoot(self):
        direction = self.player.facing
        origin = pygame.Vector2(self.player.pos.x + 24, self.player.pos.y + 30)
        self.bullets.append([origin, direction])

    def spawn_zombie(self):
        side = random.choice([-100, WIDTH + 100])
        hp_scale = 1 + (self.round_num - 1) * 0.14
        speed_scale = 1 + (self.round_num - 1) * 0.05
        self.zombies.append(Zombie(side, self.zombie_frames, hp_scale, speed_scale))

    def resolve_collisions(self):
        for b in list(self.bullets):
            bullet_rect = pygame.Rect(b[0].x - 4, b[0].y - 2, 8, 4)
            for z in list(self.zombies):
                if z.rect.colliderect(bullet_rect):
                    z.hp -= self.damage
                    if z.hp <= 0:
                        self.score += 10
                        self.scrap += 6
                        self.zombies.remove(z)
                    if b in self.bullets:
                        self.bullets.remove(b)
                    break

    def cleanup_entities(self):
        self.bullets = [b for b in self.bullets if -20 < b[0].x < WIDTH + 20]

    def draw(self):
        self.screen.blit(self.bg, (0, 0))
        pygame.draw.rect(self.screen, (40, 48, 58), (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

        self.player.draw(self.screen)
        for z in self.zombies:
            z.draw(self.screen)

        for pos, _ in self.bullets:
            pygame.draw.circle(self.screen, (245, 220, 105), (int(pos.x), int(pos.y)), 4)

        self.draw_hud()
        if self.paused:
            self.draw_pause()

        pygame.display.flip()

    def draw_hud(self):
        hp_text = self.font.render(f"HP: {int(self.player.hp)}/{self.player.max_hp}", True, (230, 240, 240))
        score = self.font.render(f"Score: {self.score}", True, (230, 240, 240))
        scrap = self.font.render(f"Scrap: {self.scrap}", True, (255, 220, 110))
        round_t = self.font.render(f"Round: {self.round_num}", True, (255, 130, 130))
        control = self.font.render("WASD Move | Space Jump | F/Click Shoot | P Pause", True, (190, 205, 220))

        self.screen.blit(hp_text, (16, 12))
        self.screen.blit(score, (16, 42))
        self.screen.blit(scrap, (16, 72))
        self.screen.blit(round_t, (16, 102))
        self.screen.blit(control, (16, HEIGHT - 36))

    def draw_pause(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Rect(WIDTH // 2 - 280, 160, 560, 380)
        pygame.draw.rect(self.screen, (18, 28, 38), panel, border_radius=12)
        pygame.draw.rect(self.screen, (90, 155, 180), panel, width=3, border_radius=12)

        title = self.font.render("PAUSED - Upgrade Station", True, (220, 245, 255))
        self.screen.blit(title, (panel.x + 20, panel.y + 20))

        pygame.draw.rect(self.screen, (150, 48, 58), self.close_btn, border_radius=6)
        self.screen.blit(self.font.render("X", True, (255, 255, 255)), (self.close_btn.x + 12, self.close_btn.y + 8))

        y = panel.y + 84
        for up in self.upgrades:
            text = f"[{pygame.key.name(up.key)}] {up.name} | Lv {up.level} | Cost {up.cost}"
            surf = self.font.render(text, True, (233, 233, 215))
            self.screen.blit(surf, (panel.x + 24, y))
            y += 52

        tip = self.font.render("Press X or click the X button to unpause", True, (170, 210, 220))
        self.screen.blit(tip, (panel.x + 24, panel.y + panel.height - 50))


if __name__ == "__main__":
    Game().run()
