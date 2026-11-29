"""
Level 1: "The Awakening" (Edisi Termodinamika & Fisika Terukur)
Fitur:
1. Akses Altar Tanpa Hambatan:
   - Lantai dari pintu keluar terowongan sampai ke Altar R & B datar penuh!
   - Pemain cukup BERJALAN langsung menuju Altar R & B tanpa perlu melompat tebing!
2. Pijakan Batu Aman (Safe Shore) antara Danau dan Tembok Sulur:
   - Ignis berdiri kokoh di atas batu padat saat mencairkan tembok, tidak tercebur ke danau!
3. Siklus Fisika 2 Arah:
   - Cryo membekukan air dengan Frost Cast, Ignis mencairkannya kembali dengan Heat Stance.
4. Tangga One-Way (Jump-Through Platforms '='):
   - Bisa dilompati tembus dari bawah tanpa membentur kepala!
   - Jarak tinggi antar tangga dihitung tepat hanya 2 tile (80px), jauh di bawah daya lompat (125px).
"""
from pathlib import Path
import pygame
import math
from levels.thermal_system import WaterTile, FrozenBarrier, ThermalCrucible
from levels.tiled_map import TiledMap

# Peta Level 1 (32 x 18):
# ~ : Air (Danau 4 tile: cols 3-6)
# % : Tembok Sulur Beku (col 8, di bawah atap batu cols 4-8)
# R, B : Altar Termal (cols 22, 27) -> LANTAI DATAR TERBUKA!
# = : Platform One-Way (Bisa ditembus dari bawah, mendarat di atasnya)
# P : Portal Keluar
LEVEL_1_MAP_PATH = (
    Path(__file__).resolve().parent.parent
    / "assets"
    / "maps"
    / "level1.tmx"
)

class Level1:
    def __init__(self):
        self.tilemap = TiledMap(LEVEL_1_MAP_PATH)

        self.solid_tiles = []
        self.one_way_platforms = []
        self.spike_tiles = []
        self.water_tiles = []
        self.barriers = []
        
        self.crucible_ignis = None
        self.crucible_cryo = None
        self.portal_rect = None
        
        self.spawn_ignis = None
        self.spawn_cryo = None
        
        self.puzzle_solved = False
        self.level_completed = False
        self.anim_time = 0.0

        self.load_tiled_level()

    def load_tiled_level(self):
        self.solid_tiles = self.tilemap.tile_rectangles("Terrain")
        self.one_way_platforms = self.tilemap.tile_rectangles("Platform")

        for obj in self.tilemap.objects("Gameplay"):
            kind = obj.properties.get("kind")

            if kind == "water":
                self.water_tiles.append(WaterTile(obj.x, obj.y))

            elif kind == "spike":
                self.spike_tiles.append(
                    pygame.FRect(obj.x, obj.y, obj.width, obj.height)
                )

            elif kind == "barrier":
                self.barriers.append(FrozenBarrier(obj.x, obj.y))

            elif kind == "altar":
                element = obj.properties.get("element")
                if element == "ignis":
                    self.crucible_ignis = ThermalCrucible(
                        obj.x, obj.y, "ignis"
                    )
                elif element == "cryo":
                    self.crucible_cryo = ThermalCrucible(
                        obj.x, obj.y, "cryo"
                    )
                else:
                    raise ValueError(
                        f"Altar object {obj.name!r} needs "
                        "element='ignis' or element='cryo'"
                    )

            elif kind == "portal":
                self.portal_rect = pygame.FRect(
                    obj.x, obj.y, obj.width, obj.height
                )

            elif kind == "spawn_ignis":
                # Titik spawn Tiled adalah sudut kiri atas hitbox pemain.
                self.spawn_ignis = (obj.x, obj.y)

            elif kind == "spawn_cryo":
                self.spawn_cryo = (obj.x, obj.y)

            else:
                raise ValueError(
                    f"Unknown or missing kind on Tiled object {obj.name!r}"
                )

        required = {
            "Ignis spawn": self.spawn_ignis,
            "Cryo spawn": self.spawn_cryo,
            "Ignis altar": self.crucible_ignis,
            "Cryo altar": self.crucible_cryo,
            "Portal": self.portal_rect,
        }
        missing = [name for name, value in required.items() if value is None]
        if missing:
            raise ValueError(
                "Missing required Tiled map objects: " + ", ".join(missing)
            )

    def update(self, dt, ignis, cryo):
        self.anim_time += dt

        for water in self.water_tiles:
            water.update(dt)

        # -----------------------------------------------------------------
        # 1. PEMBEKUAN AIR OLEH CRYO (Frost Cast / Dash Berjarak)
        # -----------------------------------------------------------------
        if cryo.is_acting:
            freeze_zone = pygame.FRect(
                cryo.physics.rect.x - 100, cryo.physics.rect.y - 20,
                cryo.physics.rect.width + 260, cryo.physics.rect.height + 90
            )
        elif cryo.dash_timer > 0.0:
            freeze_zone = pygame.FRect(
                cryo.physics.rect.x - 30, cryo.physics.rect.y - 10,
                cryo.physics.rect.width + 60, cryo.physics.rect.height + 30
            )
        else:
            freeze_zone = None

        if freeze_zone is not None:
            for water in self.water_tiles:
                if freeze_zone.colliderect(water.rect):
                    water.freeze()

        # -----------------------------------------------------------------
        # 2. PANAS TERARAH IGNIS (Directional Heat Stance & Dash)
        # -----------------------------------------------------------------
        ignis_is_heating = (ignis.is_acting or ignis.dash_timer > 0.0)
        
        if ignis_is_heating:
            if ignis.physics.facing_right:
                ignis_heat_zone = pygame.FRect(
                    ignis.physics.rect.x - 8, ignis.physics.rect.y - 10,
                    ignis.physics.rect.width + 55, ignis.physics.rect.height + 25
                )
            else:
                ignis_heat_zone = pygame.FRect(
                    ignis.physics.rect.x - 55, ignis.physics.rect.y - 10,
                    ignis.physics.rect.width + 55, ignis.physics.rect.height + 25
                )

            # A. Mencairkan Es jika sengaja diarahkan ke danau
            for water in self.water_tiles:
                if water.is_frozen and ignis_heat_zone.colliderect(water.rect):
                    water.melt()

            # B. Melelehkan Tembok Sulur Beku
            for barrier in self.barriers:
                if not barrier.is_destroyed:
                    if ignis_heat_zone.colliderect(barrier.rect):
                        melt_speed = 190.0 if ignis.is_acting else 300.0
                        barrier.apply_heat(melt_speed * dt)

        # -----------------------------------------------------------------
        # 3. REAKTOR TERMAL GANDA (Altar Charging)
        # -----------------------------------------------------------------
        ignis_channeling = False
        if self.crucible_ignis:
            if ignis.physics.rect.colliderect(self.crucible_ignis.rect) and ignis.is_acting:
                ignis_channeling = True
            self.crucible_ignis.update(dt, ignis_channeling)

        cryo_channeling = False
        if self.crucible_cryo:
            if cryo.physics.rect.colliderect(self.crucible_cryo.rect) and cryo.is_acting:
                cryo_channeling = True
            self.crucible_cryo.update(dt, cryo_channeling)

        if not self.puzzle_solved and self.crucible_ignis and self.crucible_cryo:
            if self.crucible_ignis.is_fully_charged and self.crucible_cryo.is_fully_charged:
                self.puzzle_solved = True

        # -----------------------------------------------------------------
        # 4. KEMENANGAN (Keduanya masuk ke Portal)
        # -----------------------------------------------------------------
        if self.puzzle_solved and self.portal_rect:
            ignis_in = ignis.physics.rect.colliderect(self.portal_rect)
            cryo_in = cryo.physics.rect.colliderect(self.portal_rect)
            if ignis_in and cryo_in:
                self.level_completed = True

    def get_solid_tiles(self):
        solids = list(self.solid_tiles)

        for water in self.water_tiles:
            if water.is_frozen:
                solids.append(water.rect)

        for barrier in self.barriers:
            if not barrier.is_destroyed:
                solids.append(barrier.rect)

        return solids

    def get_ice_tiles(self):
        return [w.rect for w in self.water_tiles if w.is_frozen]

    def get_one_way_platforms(self):
        return self.one_way_platforms

    def draw(self, surface, camera_offset=(0, 0)):
        # Draw Tiled background and terrain layers.
        self.tilemap.draw(surface, camera_offset)

        # Keep the existing dynamic visuals.
        for water in self.water_tiles:
            water.draw(surface, camera_offset, self.anim_time)

        for barrier in self.barriers:
            barrier.draw(surface, camera_offset, self.anim_time)

        if self.crucible_ignis:
            self.crucible_ignis.draw(
                surface, camera_offset, self.anim_time
            )

        if self.crucible_cryo:
            self.crucible_cryo.draw(
                surface, camera_offset, self.anim_time
            )

        if self.portal_rect:
            ox, oy = camera_offset
            px = self.portal_rect.x - ox
            py = self.portal_rect.y - oy
            pw, ph = self.portal_rect.width, self.portal_rect.height
            portal_surf = pygame.Surface((pw + 24, ph + 24), pygame.SRCALPHA)

            if self.puzzle_solved:
                spin = self.anim_time * 4.0
                pygame.draw.ellipse(
                    portal_surf, (180, 80, 255, 180), (4, 4, pw + 16, ph + 16)
                )
                rx = math.cos(spin) * 8
                pygame.draw.ellipse(
                    portal_surf, (255, 230, 100, 240), (12 + rx, 8, pw, ph), width=3
                )
                pygame.draw.circle(
                    portal_surf,
                    (255, 255, 255),
                    (portal_surf.get_width() // 2, portal_surf.get_height() // 2),
                    8,
                )
            else:
                pygame.draw.ellipse(
                    portal_surf, (60, 50, 80, 120), (4, 4, pw + 16, ph + 16)
                )
                pygame.draw.ellipse(
                    portal_surf, (100, 90, 120, 160), (12, 8, pw, ph), width=2
                )

            surface.blit(portal_surf, (px - 12, py - 12))
