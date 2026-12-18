"""
Sistem Interaksi Fisika Termal Real-Time untuk Level 1:
1. Air (Water) <-> Es (Ice): Siklus 2 Arah (Cryo membekukan air, Ignis Heat Stance/Rage mencairkannya kembali!).
2. Tembok Sulur Beku (Frozen Barrier): Menutup lorong penuh dari lantai sampai atap.
3. Reaktor Termal Ganda (Thermal Crucible): Mengisi daya altar dengan menahan Heat Stance dan Frost Cast.
"""
import os
import pygame
import math
from engine.audio import get_audio
from engine.vfx import VFXSheet
from settings import (
    TILE_SIZE, COLOR_WATER, COLOR_ICE, 
    COLOR_IGNIS_GLOW, COLOR_CRYO_GLOW, COLOR_LAVA, COLOR_OBSIDIAN,
    WATER_FREEZE_DURATION,
)

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SPRITES_DIR = os.path.join(_ROOT_DIR, "assets", "sprites")
_ALTAR_SHEET_CACHE = {}


def _get_altar_sheets(crucible_type):
    """Memuat dan men-cache sprite sheet altar (idle, charging, full) per elemen."""
    if crucible_type in _ALTAR_SHEET_CACHE:
        return _ALTAR_SHEET_CACHE[crucible_type]

    sheets = {}
    for state in ("idle", "charging", "full"):
        path = os.path.join(_SPRITES_DIR, f"altar-{crucible_type}-{state}-sheet.png")
        sheet = VFXSheet(
            path,
            frame_size=(96, 96),
            total_frames=96,
            cols=10,
            fps=30,
            pivot=(48, 82),
        )
        if sheet.frames:
            sheets[state] = sheet

    _ALTAR_SHEET_CACHE[crucible_type] = sheets
    return sheets

class LavaTile:
    """Lava berbahaya yang dapat ditempatkan sebagai objek titik atau persegi panjang."""
    def __init__(self, x, y, width=TILE_SIZE, height=TILE_SIZE):
        self.rect = pygame.FRect(x, y, width, height)
        self.anim_time = 0.0

    def update(self, dt):
        self.anim_time += dt

    def draw(self, surface, camera_offset=(0, 0)):
        ox, oy = camera_offset
        draw_rect = pygame.Rect(
            self.rect.x - ox,
            self.rect.y - oy,
            self.rect.width,
            self.rect.height,
        )
        pygame.draw.rect(surface, COLOR_LAVA, draw_rect)

        wave_y = draw_rect.top + int(math.sin(self.anim_time * 5.0) * 2.0) + 3
        pygame.draw.line(
            surface,
            (255, 190, 60),
            (draw_rect.left, wave_y),
            (draw_rect.right, wave_y),
            2,
        )


class WaterTile:
    def __init__(self, x, y):
        self.rect = pygame.FRect(x, y, TILE_SIZE, TILE_SIZE)
        self.is_frozen = False
        self.anim_offset = (x // TILE_SIZE) * 0.8
        self.steam_timer = 0.0
        self.freeze_timer = 0.0
        self.freeze_zone_active = False

    def freeze(self):
        if not self.is_frozen:
            self.is_frozen = True
            self.freeze_timer = WATER_FREEZE_DURATION
            get_audio().play("freeze", cooldown=0.12)

    def melt(self):
        if self.is_frozen:
            self.is_frozen = False
            self.freeze_timer = 0.0
            self.steam_timer = 0.8
            get_audio().play("melt", cooldown=0.12)

    def update(self, dt):
        if self.is_frozen:
            self.freeze_timer = max(0.0, self.freeze_timer - dt)
            if self.freeze_timer <= 0.0:
                self.melt()

        if self.steam_timer > 0.0:
            self.steam_timer = max(0.0, self.steam_timer - dt)

    def draw(self, surface, camera_offset, anim_time):
        ox, oy = camera_offset
        draw_rect = pygame.Rect(self.rect.x - ox, self.rect.y - oy, self.rect.width, self.rect.height)

        if self.is_frozen:
            # Balok Es Kristal 
            ice_surf = pygame.Surface(
                (draw_rect.width, draw_rect.height)
                , pygame.SRCALPHA
            )
            pygame.draw.rect(
                ice_surf, 
                COLOR_ICE, 
                ice_surf.get_rect(), 
                border_radius=3
            )
            # Pola kristal es bergaris
            pygame.draw.line(
                ice_surf, 
                (255, 255, 255, 220), 
                (4, 4), 
                (16, 16), 2
            )
            pygame.draw.line(
                ice_surf, 
                (255, 255, 255, 180), 
                (draw_rect.width - 16, 4), 
                (draw_rect.width - 4, 16), 2
            )
            pygame.draw.rect(
                ice_surf, 
                (210, 245, 255), 
                ice_surf.get_rect(), 
                width=2, border_radius=3
            )
            surface.blit(ice_surf, draw_rect)
        else:
            # Rippling water
            water_surf = pygame.Surface(
                (draw_rect.width, draw_rect.height), 
                pygame.SRCALPHA
            )
            pygame.draw.rect(
                water_surf, 
                COLOR_WATER, 
                water_surf.get_rect()
            )
            
            # Gelombang air
            wave_y = int(
                math.sin (anim_time * 6.0 + self.anim_offset) * 3.0) + 3
            pygame.draw.line(
                water_surf, 
                (140, 200, 255, 240), 
                (0, wave_y), 
                (draw_rect.width, wave_y), 2
            )
            surface.blit(water_surf, draw_rect)

            # Efek uap saat mencair
            if self.steam_timer > 0.0:
                steam_alpha = int((self.steam_timer / 0.8) * 160)
                steam_surf = pygame.Surface((draw_rect.width, 16), pygame.SRCALPHA)
                pygame.draw.ellipse(steam_surf, (240, 240, 255, steam_alpha), steam_surf.get_rect())
                surface.blit(steam_surf, (draw_rect.x, draw_rect.top - 8))

class FrozenBarrier:
    """Tembok Es / Sulur Beku yang menutup penuh lorong (tinggi 2 tile) dari lantai hingga atap."""
    def __init__(self, x, y, tile_image):
        # menutup setinggi 2 tile.
        self.rect = pygame.FRect(x, y, TILE_SIZE, TILE_SIZE * 2)
        self.hp = 100.0
        self.is_destroyed = False
        self.tile_image = tile_image

    def apply_heat(self, amount):
        if not self.is_destroyed:
            self.hp = max(0.0, self.hp - amount)
            if self.hp <= 0.0:
                self.is_destroyed = True
                get_audio().play("barrier_break")
                return True
            get_audio().play("barrier_crack", cooldown=0.22)
        return False

    def draw(self, surface, camera_offset, anim_time):
        if self.is_destroyed:
            return

        ox, oy = camera_offset
        draw_rect = pygame.Rect(
            self.rect.x - ox,
            self.rect.y - oy,
            self.rect.width,
            self.rect.height,
        )

        tile_height = self.tile_image.get_height()
        for y in range(0, draw_rect.height, tile_height):
            surface.blit(
                self.tile_image,
                (draw_rect.x, draw_rect.y + y),
            )

        ice_surf = pygame.Surface(
            (draw_rect.width, draw_rect.height),
            pygame.SRCALPHA,
        )

        ratio = self.hp / 100.0
        ice_surf.fill((100, 190, 255, int(180 * ratio)))

        pygame.draw.rect(
            ice_surf,
            (180, 240, 255, 220),
            ice_surf.get_rect(),
            width=2,
            border_radius=3,
        )

        pygame.draw.line(
            ice_surf,
            (255, 255, 255, 200),
            (5, 5),
            (15, 15),
            2,
        )
        pygame.draw.line(
            ice_surf,
            (255, 255, 255, 180),
            (draw_rect.width - 15, 5),
            (draw_rect.width - 5, 15),
            2,
        )

        surface.blit(ice_surf, draw_rect)

class ThermalCrucible:
    """Altar Reaktor Termal: Ignis menahan Heat Stance, Cryo menahan Frost Cast."""
    def __init__(self, x, y, crucible_type):
        self.rect = pygame.FRect(x + 2, y + 16, TILE_SIZE - 4, TILE_SIZE - 16)
        self.type = crucible_type  # "ignis" atau "cryo"
        self.charge = 0.0
        self.is_fully_charged = False
        self.is_channeling = False
        self.sheets = _get_altar_sheets(crucible_type)

    def update(self, dt, player_channeling):
        self.is_channeling = player_channeling
        was_full = self.is_fully_charged
        if player_channeling:
            self.charge = min(100.0, self.charge + 55.0 * dt)
        else:
            if not self.is_fully_charged:
                self.charge = max(0.0, self.charge - 25.0 * dt)

        if self.charge >= 100.0:
            self.is_fully_charged = True

        charge_sfx = f"charge_{self.type}"
        get_audio().set_loop(
            charge_sfx,
            player_channeling and not self.is_fully_charged,
            charge_sfx,
        )
        if not was_full and self.is_fully_charged:
            get_audio().play("altar_full")

    def draw(self, surface, camera_offset, anim_time):
        ox, oy = camera_offset
        color = COLOR_IGNIS_GLOW if self.type == "ignis" else COLOR_CRYO_GLOW

        state = "full" if self.is_fully_charged else ("charging" if self.is_channeling else "idle")
        sheet = self.sheets.get(state)
        if sheet and sheet.frames:
            idx = int(anim_time * sheet.fps) % len(sheet.frames)
            frame = sheet.frames[idx]
            blit_x = self.rect.centerx - sheet.pivot[0] - ox
            blit_y = self.rect.bottom - sheet.pivot[1] - oy
            surface.blit(frame, (blit_x, blit_y))

            if 0.0 < self.charge < 100.0:
                bar_w = 36
                bar_x = int(self.rect.centerx - ox - bar_w // 2)
                bar_y = int(self.rect.bottom - oy + 2)
                pygame.draw.rect(surface, (15, 18, 25), (bar_x, bar_y, bar_w, 4))
                fill_w = int(bar_w * (self.charge / 100.0))
                if fill_w > 0:
                    pygame.draw.rect(surface, color, (bar_x, bar_y, fill_w, 4))
            return

        draw_rect = pygame.Rect(self.rect.x - ox, self.rect.y - oy, self.rect.width, self.rect.height)
        base_color = (45, 25, 20) if self.type == "ignis" else (20, 35, 50)

        pygame.draw.rect(surface, base_color, draw_rect, border_radius=3)
        pygame.draw.rect(surface, (70, 75, 90), draw_rect, width=2, border_radius=3)

        # Progress bar di bawah altar
        bar_w = draw_rect.width - 6
        fill_w = int(bar_w * (self.charge / 100.0))
        bar_rect = pygame.Rect(draw_rect.x + 3, draw_rect.bottom - 6, bar_w, 4)
        pygame.draw.rect(surface, (15, 18, 25), bar_rect)
        if fill_w > 0:
            pygame.draw.rect(surface, color, (bar_rect.x, bar_rect.y, fill_w, 4))

        # Kristal pilar melayang
        ratio = self.charge / 100.0
        crystal_y = draw_rect.top - 18 + int(math.sin(anim_time * 5.0) * 3.0)
        crystal_rect = pygame.Rect(draw_rect.centerx - 8, crystal_y, 16, 18)

        glow_alpha = int(80 + 175 * ratio)
        glow_surf = pygame.Surface((36, 36), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*color, glow_alpha), (18, 18), int(12 + 6 * ratio))
        surface.blit(glow_surf, (crystal_rect.centerx - 18, crystal_rect.centery - 18))

        pygame.draw.polygon(surface, color, [
            (crystal_rect.centerx, crystal_rect.top),
            (crystal_rect.right, crystal_rect.centery),
            (crystal_rect.centerx, crystal_rect.bottom),
            (crystal_rect.left, crystal_rect.centery),
        ])
        if self.is_fully_charged:
            pygame.draw.polygon(surface, (255, 255, 255), [
                (crystal_rect.centerx, crystal_rect.top + 3),
                (crystal_rect.right - 3, crystal_rect.centery),
                (crystal_rect.centerx, crystal_rect.bottom - 3),
                (crystal_rect.left + 3, crystal_rect.centery),
            ])

class ObsidianBarrier:
    def __init__(self, x, y, tile_image):
        self.rect = pygame.FRect(x, y, TILE_SIZE, TILE_SIZE * 2)
        self.is_destroyed = False
        self.tile_image = tile_image

    def destroy(self):
        if not self.is_destroyed:
            self.is_destroyed = True
            get_audio().play("barrier_break")

    def draw (self, surface, camera_offset=(0, 0)):
        if self.is_destroyed:
            return

        ox, oy = camera_offset
        draw_rect = pygame.Rect(
            self.rect.x - ox,
            self.rect.y - oy,
            self.rect.width,
            self.rect.height,
        )

        tile_height = self.tile_image.get_height()
        for y in range(0, draw_rect.height, tile_height):
            surface.blit(
                self.tile_image, 
                (draw_rect.x, draw_rect.y + y)
            )