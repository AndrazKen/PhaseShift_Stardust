"""
Kelas entitas karakter Ignis & Cryo.
Mengelola state machine animasi, loading sprite pixel art, dan skill termal.
"""
import pygame
import os
import math
from engine.audio import get_audio
from engine.physics import PhysicsBody
from engine.sprite_animator import SpriteAnimator
from engine.vfx import VFXManager, VFXSheet
from settings import (
    COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW,
    COLOR_IGNIS_BODY, COLOR_CRYO_BODY,
    INITIAL_LIVES,
)

class CharacterType:
    IGNIS = "ignis"
    CRYO = "cryo"

class PlayerState:
    IDLE = "idle"
    WALK = "walk"
    JUMP = "jump"
    FALL = "fall"
    DASH = "dash"
    ACTION = "action"
    LAND = "land"


_STATE_TO_ANIM = {
    PlayerState.IDLE: "idle",
    PlayerState.WALK: "run",
    PlayerState.JUMP: "jump",
    PlayerState.FALL: "fall",
    PlayerState.DASH: "dash",
    PlayerState.ACTION: "special",
    PlayerState.LAND: "land",
}

class Player:
    def __init__(self, x, y, char_type=CharacterType.IGNIS):
        self.char_type = char_type
        
        # Hitbox fisik (lebar 24px, tinggi 40px)
        self.physics = PhysicsBody(x, y, 24, 40)
        
        # State animasi
        self.state = PlayerState.IDLE
        self.anim_time = 0.0
        self.was_on_ground = False
        self.landing_anim_active = False
        
        # Kemampuan Dash
        self.dash_timer = 0.0
        self.dash_duration = 0.22
        self.dash_cooldown_timer = 0.0
        self.dash_cooldown = 0.55
        self.dash_speed = 680.0
        self.dash_dir = 1
        self.dash_ghosts = []  # Efek bayangan jejak dash (motion blur)
        
        # Kemampuan Khusus (Heat Stance / Frost Cast)
        self.is_acting = False
        self.action_timer = 0.0
        self.action_duration = 0.40
        
        # Sistem Nyawa
        self.max_lives = INITIAL_LIVES
        self.lives = self.max_lives

        # Efek visual
        self.glow_color = COLOR_IGNIS_GLOW if char_type == CharacterType.IGNIS else COLOR_CRYO_GLOW
        self.body_color = COLOR_IGNIS_BODY if char_type == CharacterType.IGNIS else COLOR_CRYO_BODY
        
        # Memuat spritesheet animasi & efek dash trail
        self.animator = None
        self.dash_trails = VFXManager()
        self.load_sprites()

    def load_sprites(self):
        """Memuat spritesheet pixel-art dan metadata animasinya."""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sprites_dir = os.path.join(project_root, "assets", "sprites")
        sheet_path = os.path.join(sprites_dir, f"spritesheet_{self.char_type}.png")
        meta_path = os.path.join(sprites_dir, "animations.json")

        if os.path.exists(sheet_path) and os.path.exists(meta_path):
            self.animator = SpriteAnimator(sheet_path, meta_path, self.char_type, scale=1.5)
        else:
            self.animator = None

        trail_path = os.path.join(sprites_dir, f"dash-trail-{self.char_type}-sheet.png")
        self.dash_trails.register(
            "dash_trail",
            VFXSheet(
                trail_path,
                frame_size=(264, 88),
                total_frames=30,
                cols=4,
                fps=30,
                pivot=(84, 44),
                support_flip=True,
            ),
        )

    def lose_life(self):
        """Mengurangi 1 nyawa karakter dan mengembalikan sisa nyawa."""
        self.lives = max(0, self.lives - 1)
        return self.lives

    def reset_lives(self):
        """Mengembalikan nyawa karakter ke jumlah awal."""
        self.lives = self.max_lives

    def trigger_dash(self):
        """Memicu gerakan dash cepat ke arah karakter menghadap."""
        if self.dash_cooldown_timer <= 0.0 and self.dash_timer <= 0.0:
            self.dash_timer = self.dash_duration
            self.dash_cooldown_timer = self.dash_cooldown
            self.dash_dir = 1 if self.physics.facing_right else -1
            self.physics.vx = self.dash_dir * self.dash_speed
            self.physics.vy = 0.0
            dash_sfx = "dash_ignis" if self.char_type == CharacterType.IGNIS else "dash_cryo"
            get_audio().play(dash_sfx)
            self.dash_trails.spawn(
                "dash_trail",
                self.physics.rect.centerx,
                self.physics.rect.centery,
                flip_x=(self.dash_dir < 0),
            )
            return True
        return False

    def trigger_action(self):
        """Memicu Heat Stance (Ignis) atau Frost Cast (Cryo)."""
        if not self.is_acting and self.physics.on_ground:
            self.is_acting = True
            self.action_timer = self.action_duration
            self.physics.vx = 0.0
            return True
        return False

    def update(self, dt, move_input, jump_pressed, jump_released, dash_pressed, action_pressed, solid_tiles, ice_tiles, one_way_platforms=None):
        self.anim_time += dt
        
        # 1. Update cooldown dash & action
        if self.dash_cooldown_timer > 0.0:
            self.dash_cooldown_timer = max(0.0, self.dash_cooldown_timer - dt)
            
        if self.action_timer > 0.0:
            self.action_timer = max(0.0, self.action_timer - dt)
            if self.action_timer == 0.0:
                self.is_acting = False

        # 2. Proses Input Aksi
        if dash_pressed:
            self.trigger_dash()
            
        if action_pressed:
            self.trigger_action()

        is_dashing = (self.dash_timer > 0.0)
        if is_dashing:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.physics.vx = self.dash_dir * self.dash_speed
            self.physics.vy = 0.0  # Melayang di udara saat dash
            # Tambahkan jejak bayangan dash
            dash_sprite = None
            if self.animator:
                bank = self.animator.frames_flip if not self.physics.facing_right else self.animator.frames
                idx = self.animator.index if self.animator.name == "dash" else 0
                dash_sprite = bank["dash"][idx]
            self.dash_ghosts.append({
                "x": self.physics.rect.x,
                "y": self.physics.rect.y,
                "alpha": 180,
                "sprite": dash_sprite,
            })
        else:
            # Kontrol pergerakan normal jika tidak sedang Heat Stance / Frost Cast
            if self.is_acting:
                self.physics.vx = 0.0
            else:
                self.physics.update_horizontal(dt, move_input, is_dashing=False)

        # 3. Proses Lompat
        self.physics.update_timers(dt)
        if jump_pressed and not self.is_acting:
            self.physics.queue_jump()
        if self.physics.try_jump():
            get_audio().play("jump")
        
        if jump_released:
            self.physics.cut_jump()

        # 4. Terapkan Gravitasi & Tabrakan
        self.physics.apply_gravity(dt, is_dashing=is_dashing)
        self.physics.resolve_collisions(dt, solid_tiles, ice_tiles, one_way_platforms)

        # 5. Tentukan State Animasi
        just_landed = (not self.was_on_ground) and self.physics.on_ground
        self.was_on_ground = self.physics.on_ground
        if just_landed:
            get_audio().play("land", cooldown=0.08)

        if is_dashing:
            self.landing_anim_active = False
            self.state = PlayerState.DASH
        elif self.is_acting:
            self.landing_anim_active = False
            self.state = PlayerState.ACTION
        elif not self.physics.on_ground:
            self.landing_anim_active = False
            self.state = PlayerState.JUMP if self.physics.vy < 0 else PlayerState.FALL
        elif abs(self.physics.vx) > 20:
            self.landing_anim_active = False
            self.state = PlayerState.WALK
        else:
            if just_landed:
                self.landing_anim_active = True
            if self.landing_anim_active:
                self.state = PlayerState.LAND
            else:
                self.state = PlayerState.IDLE

        if self.animator:
            self.animator.play(_STATE_TO_ANIM.get(self.state, "idle"))
            self.animator.update(dt)
            if self.state == PlayerState.LAND and self.animator.finished:
                self.landing_anim_active = False
                self.state = PlayerState.IDLE
                self.animator.play("idle")

        # 5b. Efek suara langkah kaki & skill berdurasi
        if self.state == PlayerState.WALK and self.physics.on_ground:
            step_sfx = "step_ice" if self.physics.on_ice else "step"
            get_audio().play(step_sfx, cooldown=0.24)

        action_sfx = "heat_stance" if self.char_type == CharacterType.IGNIS else "frost_cast"
        get_audio().set_loop(f"action_{self.char_type}", self.is_acting, action_sfx)

        # 6. Update bayangan jejak dash & VFX dash trail
        self.dash_trails.update(dt)
        for ghost in self.dash_ghosts[:]:
            ghost["alpha"] -= 600 * dt
            if ghost["alpha"] <= 0:
                self.dash_ghosts.remove(ghost)

    def draw(self, surface, camera_offset=(0, 0)):
        ox, oy = camera_offset
        draw_x = self.physics.rect.x - ox
        draw_y = self.physics.rect.y - oy

        # 0. Gambar efek dash trail di lintasan
        self.dash_trails.draw(surface, camera_offset)

        # 1. Gambar jejak bayangan dash (ghosting effect)
        for ghost in self.dash_ghosts:
            sprite = ghost.get("sprite")
            if sprite and self.animator:
                g_img = sprite.copy()
                g_img.set_alpha(int(ghost["alpha"]))
                gx = ghost["x"] - ox
                gy = ghost["y"] - oy
                diff_w = (g_img.get_width() - self.physics.rect.width) // 2
                diff_h = self.animator.ground_y - self.physics.rect.height
                surface.blit(g_img, (gx - diff_w, gy - diff_h))

        # 2. Gambar Karakter Utama
        if self.animator:
            img = self.animator.image(flip=not self.physics.facing_right)
            # Posisi sprite: horizontal center & kaki menempel tepat di dasar hitbox (ground_y)
            diff_w = (img.get_width() - self.physics.rect.width) // 2
            diff_h = self.animator.ground_y - self.physics.rect.height
            surface.blit(img, (draw_x - diff_w, draw_y - diff_h))
        else:
            # Fallback jika spritesheet tidak ditemukan: kotak warna berpendar
            pygame.draw.rect(surface, self.body_color, (draw_x, draw_y, self.physics.rect.width, self.physics.rect.height), border_radius=4)

        # 3. Gambar Aura Partikel Kecil
        glow_alpha = int(120 + 40 * math.sin(self.anim_time * 6.0))
        glow_surf = pygame.Surface((self.physics.rect.width + 16, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (*self.glow_color, glow_alpha), glow_surf.get_rect())
        surface.blit(glow_surf, (draw_x - 8, draw_y + self.physics.rect.height - 4))
